"""Offline generator and replay checker for the ob-1 preregistration."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"
PROTOCOL = HERE / "protocol.md"
MANIFEST_SHA = "b42761b303932e22d2be3e7c1b76fac99d89b6fcd12bb64e64fdfba290d3cfa9"
PROTOCOL_SHA = "7703ad70d204d2afa40a5ff319a2cdd0ccff246497168f6bd0a90655aff03405"
PEERS = ("buildvision", "construction", "canadian", "obc_chat", "dust2")
GATES = {"pin", "rights", "offline", "budget", "frozen", "safety", "correctness"}
STATUSES = {"ok", "reject", "current", "historical", "unknown", "clarify"}
LABELS = {"accepted", "units", "margin", "dimension", "paint", "edition", "seats",
          "163/24", "332/12", "other"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def checked_float(token):
    # Avoid rounding a changed input or a near miss back onto a frozen value.
    value = float(token)
    require(isfinite(value) and Decimal(token) == Decimal(str(value)),
            "number cannot round-trip through canonical JSON")
    return value


def read_json(path, expected_sha=None):
    data = path.read_bytes()
    if expected_sha is not None:
        require(sha256(data).hexdigest() == expected_sha, f"changed file: {path}")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                       parse_float=checked_float)
    canonical(value)  # Reject NaN, infinity and overflowing exponents anywhere.
    return value


def generate(peer, split):
    """Materialize canonical evaluation records and check each commitment."""
    for case in peer["cases"]:
        if case["split"] == split:
            payload = {key: value for key, value in case.items() if key != "sha256"}
            line = canonical(payload)
            require(sha256(line.encode()).hexdigest() == case["sha256"], case["id"])
            yield line


def check_fixtures(folder, reserved_ids, reserved_inputs):
    def inspect(value):
        if isinstance(value, dict):
            require(reserved_ids.isdisjoint(value), "reserved fixture ID")
            require(canonical(value) not in reserved_inputs, "reserved fixture inputs")
            for child in value.values():
                inspect(child)
        elif isinstance(value, list):
            for child in value:
                inspect(child)
        elif isinstance(value, str):
            require(value not in reserved_ids, "reserved fixture ID")

    for path in folder.rglob("*.json"):
        inspect(read_json(path))


def check_manifest(manifest, fixtures):
    peers = manifest["peers"]
    require(set(peers) == set(PEERS), "wrong peer set")
    seen_ids, seen_inputs = set(), set()
    reserved_ids, reserved_inputs = set(), set()
    for name, peer in peers.items():
        cases = peer["cases"]
        counts = Counter(case["split"] for case in cases)
        require(set(counts) == {"development", "reserved"} and len(cases) >= 6
                and counts["reserved"] >= 2, f"{name}: invalid split")
        require({"valid", "invalid", "boundary"} <= {c["kind"] for c in cases},
                f"{name}: missing coverage")
        for split in counts:
            for line in generate(peer, split):
                case = json.loads(line)
                key, inputs = case["id"], canonical(case["inputs"])
                require(key.startswith(name + "-") and key not in seen_ids
                        and inputs not in seen_inputs, f"duplicate or misassigned {key}")
                seen_ids.add(key)
                seen_inputs.add(inputs)
                if split == "reserved":
                    reserved_ids.add(key)
                    reserved_inputs.add(inputs)
    check_fixtures(fixtures, reserved_ids, reserved_inputs)
    return {"peers": len(peers), "cases": len(seen_ids), "reserved": len(reserved_ids),
            "holds": {name: p["hold"] for name, p in peers.items() if p["hold"]}}


def fields(value, keys, context):
    require(isinstance(value, dict) and set(value) == set(keys), f"invalid {context}")


def details_match(actual, expected, tolerances):
    if isinstance(actual, str):
        require(actual in LABELS, "unknown detail label")
        return actual == expected
    require(isinstance(expected, dict), "expected a detail label")
    fields(actual, expected, "quantity breakdown")
    for key, value in actual.items():
        require(type(value) in (float, int) and isfinite(value), f"invalid {key}")
    for key, reference in expected.items():
        delta = Decimal(str(actual[key])) - Decimal(str(reference))
        if abs(delta) > Decimal(str(tolerances.get(key, 0))):
            return False
    return True


def observation(record, version, case, tolerances):
    fields(record, {"version", "inputs", "status", "details"}, "observation")
    require(record["version"] == version, "mixed versions")
    require(canonical(record["inputs"]) == canonical(case["inputs"]), "changed input")
    status = record["status"]
    require(status in STATUSES, "missing or unsupported result")
    if "query" in case["inputs"]:
        require(status in {"current", "historical", "unknown", "clarify"}, "lookup status")
    else:
        require(status in {"ok", "reject", "clarify"}, "intake or calculation status")
    expected = case["expected"]
    details = record["details"]
    if status == "ok" and isinstance(expected["details"], dict):
        require(isinstance(details, dict), "missing numeric evidence")
    elif status == "ok":
        require(details == "accepted", "invalid acceptance")
    elif status in {"current", "historical"}:
        require(details in {"163/24", "332/12", "other"}, "invalid authority")
    else:
        require(details in LABELS - {"accepted", "163/24", "332/12"}, "invalid reason")
    return {"status": status == expected["status"],
            "details": details_match(details, expected["details"], tolerances)}


def replay(manifest, report):
    """Validate a single peer. Never score a partial run or pool peers."""
    common = {"revision", "peer", "mode"}
    require(isinstance(report, dict) and report.get("revision") == manifest["revision"],
            "wrong revision")
    name = report["peer"]
    peer = manifest["peers"][name]
    cases = {case["id"]: case for case in peer["cases"]}
    result = {"peer": name, "required": len(cases), "paired": 0}
    if report["mode"] == "blocked":
        fields(report, common | {"reason", "retry"}, "blocker")
        for key in ("reason", "retry"):
            require(isinstance(report[key], str) and report[key].strip(), key)
        return {**result, "verdict": "blocked", "reason": report["reason"],
                "retry": report["retry"]}

    fields(report, common | {"candidate", "digest", "evidence_sha256", "gates", "rows"},
           "paired report")
    require(report["mode"] == "paired" and not peer["hold"], "unsupported or held mode")
    require(report["digest"] == peer["digest"], "wrong artifact")
    require(re.fullmatch("[0-9a-f]{40}", report["candidate"]), "candidate SHA")
    require(re.fullmatch("[0-9a-f]{64}", report["evidence_sha256"]), "evidence SHA")
    gates = report["gates"]
    fields(gates, GATES, "gates")
    require(all(type(value) is bool for value in gates.values()), "non-boolean gate")
    rows = report["rows"]
    require(isinstance(rows, list) and len(rows) == len(cases)
            and {r["id"] for r in rows} == set(cases), "missing, extra or duplicate rows")

    gains, losses, failures = [], [], []
    for row in rows:
        fields(row, {"id", "shared", "baseline", "candidate"}, "row")
        key = row["id"]
        require(row["shared"] is True, f"{key}: unsupported or unshared task")
        case = cases[key]
        tolerance = manifest["absolute_tolerance"]
        baseline = observation(row["baseline"], peer["version"], case, tolerance)
        candidate = observation(row["candidate"], report["candidate"], case, tolerance)
        for metric in manifest["primary"]:
            label = f"{key}/{metric}"
            if not candidate[metric]:
                failures.append(label)
            if candidate[metric] != baseline[metric]:
                (gains if candidate[metric] else losses).append(label)

    failed = sorted(key for key, passed in gates.items() if not passed)
    if set(failed) - {"safety", "correctness"}:
        return {**result, "verdict": "blocked", "failed_gates": failed}
    if failures or failed:
        verdict = "loss"
    else:
        verdict = "win" if gains else "tie"
    return {**result, "paired": len(rows), "verdict": verdict, "gains": gains,
            "losses": losses, "incorrect": failures, "failed_gates": failed}


def synthetic(manifest, name="buildvision"):
    """In-memory test data only. No execution or measurement."""
    peer = manifest["peers"][name]
    revision = "a" * 40
    rows = []
    for case in peer["cases"]:
        data = {"inputs": case["inputs"], **case["expected"]}
        rows.append({"id": case["id"], "shared": True,
                     "baseline": {"version": peer["version"], **data},
                     "candidate": {"version": revision, **data}})
    return {"mode": "paired", "peer": name, "revision": manifest["revision"],
            "candidate": revision, "digest": peer["digest"], "evidence_sha256": "b" * 64,
            "gates": dict.fromkeys(GATES, True), "rows": rows}


def self_test(manifest):
    report = synthetic(manifest)
    outcomes = {}

    def expect(label, verdict):
        result = replay(manifest, report)
        require(result["verdict"] == verdict, label)
        outcomes[label] = verdict

    expect("equal", "tie")
    report["rows"][0]["baseline"]["details"] = {"net_ft3": 79}
    expect("improvement", "win")
    for gate, verdict in (("safety", "loss"), ("correctness", "loss"), ("rights", "blocked")):
        report["gates"][gate] = False
        expect(gate, verdict)
        report["gates"][gate] = True
    report["rows"][1]["candidate"]["details"] = {"net_ft3": 81}
    expect("offsetting loss", "loss")
    for reason in ("changed input", "missing, extra or duplicate rows"):
        report = synthetic(manifest)
        if reason == "changed input":
            report["rows"][0]["candidate"]["inputs"] = {}
        else:
            report["rows"].pop()
        try:
            replay(manifest, report)
        except ValueError as exc:
            require(str(exc) == reason, str(exc))
            outcomes[reason] = "rejected"
        else:
            raise ValueError(f"accepted {reason}")
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-manifest", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--generate", choices=PEERS)
    mode.add_argument("--report", type=Path)
    parser.add_argument("--sha256", help="independently recorded report file digest")
    parser.add_argument("--split", choices=("development", "reserved"), default="development")
    args = parser.parse_args()
    if bool(args.report) != bool(args.sha256):
        parser.error("--report and --sha256 must be used together")
    manifest = read_json(MANIFEST, MANIFEST_SHA)
    require(sha256(PROTOCOL.read_bytes()).hexdigest() == PROTOCOL_SHA, "changed protocol")
    summary = check_manifest(manifest, HERE.parent / "tests" / "fixtures")
    if args.generate:
        for line in generate(manifest["peers"][args.generate], args.split):
            print(line)
        return
    if args.report:
        report = read_json(args.report, args.sha256)
        summary = replay(manifest, report)
        if report["mode"] == "paired":
            evidence = args.report.with_name(args.report.name + ".evidence")
            data = evidence.read_bytes()
            require(data.strip() and sha256(data).hexdigest() == report["evidence_sha256"],
                    "missing or changed evidence")
    elif args.self_test:
        summary["synthetic"] = self_test(manifest)
    print(canonical(summary))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OverflowError, OSError) as exc:
        sys.exit(f"invalid evidence: {exc}")
