"""Replay ob-2 reports against the unchanged ob-1 corpus."""

import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys

from benchmarks import score as original
from benchmarks.ob2.worker import PACKAGES
from benchmarks.score import canonical, fields, read_json, require


REGISTRATION = "f60a2e3726f0385db68b3b0efce7f6ddd147aa99f8b1280d89f5039f1a0bb3dd"
SCORER = "01893cc9e87a82d5be22f70080b9da82e352a8bcbb1581d15fbeb224d5895dfa"
SIDES = ("baseline", "candidate")


def corpus():
    for path, digest in (
        (Path(__file__).with_name("protocol.md"), REGISTRATION),
        (original.PROTOCOL, original.PROTOCOL_SHA),
        (Path(original.__file__), SCORER),
    ):
        require(sha256(path.read_bytes()).hexdigest() == digest, f"changed file: {path}")
    manifest = read_json(original.MANIFEST, original.MANIFEST_SHA)
    original.check_manifest(manifest, original.HERE.parent / "tests" / "fixtures")
    return manifest


def duration(value, limit):
    require(type(value) in (float, int) and 0 < value <= limit, "duration outside budget")


def cells(record, event, version, case, manifest, side):
    require(canonical(event["observation"]) == canonical(record), "log mismatch")
    duration(event["seconds"], manifest["limits"]["case_seconds"])
    require(event["request"] and event["values"], "missing call evidence")
    if record["status"] != "failure":
        return original.observation(record, version, case, manifest["absolute_tolerance"])

    fields(record, {"version", "inputs", "status", "details"}, "observation")
    require(record["version"] == version, "mixed versions")
    require(canonical(record["inputs"]) == canonical(case["inputs"]), "changed input")
    require(record["details"] == "execution", "invalid failure")
    values = event["values"]
    fields(values, {"exception", "trace"}, "failure evidence")
    require(isinstance(values["exception"], str) and values["exception"].isidentifier(),
            "invalid exception")
    trace = values["trace"]
    require(isinstance(trace, list) and trace, "missing subject trace")
    for frame in trace:
        fields(frame, {"module", "function", "line"}, "frame")
        require(all(isinstance(frame[k], str) and frame[k].strip() for k in ("module", "function"))
                and type(frame["line"]) is int and frame["line"] > 0, "invalid frame")
    # A new transport needs its own reviewed evidence policy before evaluation.
    # No unregistered interface can turn a process/transport exception into a gain.
    require(case["id"].partition("-")[0] == "buildvision", "unregistered failure evidence")
    require(values["exception"] in {"ArithmeticError", "ZeroDivisionError", "OverflowError",
                                    "FloatingPointError"}, "unexpected exception")
    require(all(f["module"].split(".")[0] == PACKAGES[side] for f in trace),
            "foreign trace")
    if side == "baseline":
        entry = {
            "slab": ("construction_calculators.concrete_slab", "calculate_concrete_slab"),
            "laminate": ("construction_calculators.flooring", "calculate_flooring"),
            "margin": ("construction_calculators.markup", "calculate_markup_from_margin"),
            "markup": ("construction_calculators.markup", "calculate_markup"),
        }[case["inputs"]["task"]]
    else:
        entry = ("openbuild_ontario", "run")
    require((trace[0]["module"], trace[0]["function"]) == entry, "wrong call boundary")
    return {"status": False, "details": False}


def replay(manifest, report, evidence=None):
    require(report["revision"] == "ob-2", "wrong revision")
    name = report["peer"]
    peer = manifest["peers"][name]
    if report["mode"] == "blocked":
        return original.replay(manifest, dict(report, revision=manifest["revision"]))

    fields(report, {"revision", "peer", "mode", "digest", "candidate", "registration",
                    "gates", "rows", "evidence_sha256"}, "paired report")
    require(report["mode"] == "paired" and not peer["hold"], "unsupported or held mode")
    require(report["registration"] == REGISTRATION, "wrong registration")
    require(report["digest"] == peer["digest"], "wrong artifact")
    candidate = report["candidate"]
    require(re.fullmatch("[0-9a-f]{40}", candidate), "candidate SHA")
    gates = report["gates"]
    fields(gates, original.GATES, "gates")
    require(all(type(value) is bool for value in gates.values()), "non-boolean gate")

    fields(evidence, {"run", "setup", "events"}, "evidence")
    run = evidence["run"]
    for key in ("candidate", "peer", "registration", "gates"):
        require(canonical(run[key]) == canonical(report[key]), "run mismatch")
    require(canonical(run["limits"]) == canonical(manifest["limits"]), "changed limits")
    require(all(run[key] for key in ("environment", "command", "clock", "permissions", "checks")),
            "missing run evidence")
    fields(evidence["setup"], SIDES, "setup")
    for setup in evidence["setup"].values():
        duration(setup["setup_seconds"], manifest["limits"]["setup_seconds"])
        require(setup["artifact"], "missing artifact")
    require(evidence["setup"]["baseline"]["artifact"] == peer["digest"], "baseline mismatch")

    cases = {case["id"]: case for case in peer["cases"]}
    rows = report["rows"]
    fields(evidence["events"], cases, "events")
    require(isinstance(rows, list) and len(rows) == len(cases)
            and {r["id"] for r in rows} == set(cases), "missing, extra or duplicate rows")
    gains, losses, incorrect = [], [], []
    for row in rows:
        fields(row, {"id", "shared", *SIDES}, "row")
        key = row["id"]
        require(row["shared"] is True, "unsupported or unshared task")
        events = evidence["events"][key]
        fields(events, SIDES, "pair")
        baseline = cells(row["baseline"], events["baseline"], peer["version"], cases[key], manifest, "baseline")
        current = cells(row["candidate"], events["candidate"], candidate, cases[key], manifest, "candidate")
        for metric in manifest["primary"]:
            if not current[metric]:
                incorrect.append(f"{key}/{metric}")
            if current[metric] != baseline[metric]:
                (gains if current[metric] else losses).append(f"{key}/{metric}")
    failed = sorted(k for k, passed in gates.items() if not passed)
    result = {"peer": name, "required": len(cases), "failed_gates": failed}
    if set(failed) - {"safety", "correctness"}:
        return dict(result, paired=0, verdict="blocked")
    verdict = "loss" if failed or incorrect else "win" if gains else "tie"
    return dict(result, paired=len(rows), verdict=verdict, gains=gains,
                losses=losses, incorrect=incorrect)


def verify(path, digest):
    manifest = corpus()
    report = read_json(path, digest)
    evidence = None
    if report["mode"] == "paired":
        expected = report["evidence_sha256"]
        require(re.fullmatch("[0-9a-f]{64}", expected), "evidence SHA")
        evidence = read_json(path.with_name(path.name + ".evidence"), expected)
    return replay(manifest, report, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        print(canonical(verify(args.report, args.sha256)))
    except (KeyError, ValueError, TypeError, OverflowError, OSError) as exc:
        sys.exit(f"invalid evidence: {exc}")


if __name__ == "__main__":
    main()
