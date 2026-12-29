"""Run fresh ob-2 development probes or one admitted BuildVision evaluation."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from benchmarks import score as original
from benchmarks.buildvision import __main__ as runner
from benchmarks.ob2 import score
from benchmarks.score import canonical, read_json, require


WORKER = Path(__file__).with_name("worker.py")
PEER = "buildvision"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def environment():
    return {"python": platform.python_version(), "platform": platform.platform(),
            "uv": subprocess.check_output(["uv", "--version"], text=True).strip(),
            "isolation": "sandbox-exec deny network*, env={}, python -I -B"}


def save(path, data):
    payload = (canonical(data) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(payload)
    return sha256(payload).hexdigest()


def admission(path, version, host, manifest):
    record = read_json(path)
    require(record["candidate"] == version and record["registration"] == score.REGISTRATION,
            "wrong frozen revision")
    require(record["environment"] == host, "changed environment")
    require(all(isinstance(record[k], str) and record[k].strip()
                for k in ("permissions", "checks", "review", "development_sha256")),
            "missing admission evidence")
    require(canonical(record["gates"]) == canonical(dict.fromkeys(original.GATES, True)),
            "unmet prerequisite")
    development = read_json(path.with_name("development.json"), record["development_sha256"])
    for key in ("candidate", "registration", "environment"):
        require(development["run"][key] == record[key], "development run mismatch")
    peer = manifest["peers"][PEER]
    cases = [json.loads(line) for line in original.generate(peer, "development")]
    original.fields(development["events"], [c["id"] for c in cases], "development split")
    for case in cases:
        pair = development["events"][case["id"]]
        for side in score.SIDES:
            event = pair[side]
            revision = peer["version"] if side == "baseline" else version
            score.cells(event["observation"], event, revision, case, manifest, side)
    return record


def collect(folder, manifest, run, wheel, cases, development):
    limits = manifest["limits"]
    peer = manifest["peers"][PEER]
    evidence = {"run": run, "setup": {}, "events": {c["id"]: {} for c in cases}}
    with TemporaryDirectory() as tmp, (folder / "calls.jsonl").open("x") as log:
        def setup(line, **kwargs):
            entry = json.loads(line)
            entry["artifact"] = "sha256:" + entry.pop("wheel_sha256")
            evidence["setup"][entry["side"]] = entry
            print(canonical(entry), file=log, flush=True)

        for side in score.SIDES:
            python = runner.install(side, wheel, Path(tmp), limits, log=setup)
            version = peer["version"] if side == "baseline" else run["candidate"]
            for case in cases:
                key, inputs = case["id"], case["inputs"]
                print(canonical({"side": side, "id": key, "inputs": inputs}), file=log, flush=True)
                result, elapsed = runner.probe(python, side, inputs, limits["case_seconds"], WORKER)
                record = {"version": version, "inputs": inputs, "status": result.pop("status"),
                          "details": result.pop("details")}
                event = dict(result, seconds=elapsed, observation=record)
                print(canonical(event), file=log, flush=True)
                cells = score.cells(record, event, version, case, manifest, side)
                evidence["events"][key][side] = event
                if development:
                    print(key, side, cells)
            if development:
                slab = next(c for c in cases if c["id"] == "buildvision-imperial")
                inputs = dict(slab["inputs"], waste_pct=10)
                result, elapsed = runner.probe(python, side, inputs, limits["case_seconds"], WORKER)
                print(canonical({"probe": "waste", "side": side, "inputs": inputs,
                                 "seconds": elapsed, **result}), file=log, flush=True)
    return evidence


def execute(folder, version, manifest, freeze):
    peer = manifest["peers"][PEER]
    wheel = runner.verify(Path(os.environ["BUILDVISION_DIR"]).resolve(), peer)
    host = environment()
    run = {"candidate": version, "registration": score.REGISTRATION, "environment": host}
    if freeze:
        run.update(admission(freeze, version, host, manifest))
    run.update(peer=PEER, limits=manifest["limits"], clock=datetime.now(timezone.utc).isoformat(),
               command="python -m benchmarks.ob2.buildvision " +
                       ("--evaluate FREEZE" if freeze else "--development") + " --output DIR")
    save(folder / "start.json", run)
    splits = ("development", "reserved") if freeze else ("development",)
    cases = [json.loads(line) for split in splits for line in original.generate(peer, split)]
    evidence = collect(folder, manifest, run, wheel, cases, not freeze)
    require(git("rev-parse", "HEAD") == version and not git("status", "--porcelain"),
            "checkout changed during run")
    if not freeze:
        print("development", save(folder / "development.json", evidence))
        return
    digest = save(folder / "report.json.evidence", evidence)
    rows = [{"id": key, "shared": True,
             **{side: item["observation"] for side, item in events.items()}}
            for key, events in evidence["events"].items()]
    report = {"revision": "ob-2", "peer": PEER, "mode": "paired", "candidate": version,
              "digest": peer["digest"], "registration": score.REGISTRATION,
              "gates": run["gates"], "evidence_sha256": digest, "rows": rows}
    score.replay(manifest, report, evidence)
    print("report", save(folder / "report.json", report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--evaluate", type=Path, metavar="FREEZE")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest = score.corpus()
    require(not git("status", "--porcelain"), "clean checkout required")
    version = git("rev-parse", "HEAD")
    args.output.mkdir()
    try:
        execute(args.output, version, manifest, args.evaluate)
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        report = {"revision": "ob-2", "peer": PEER, "mode": "blocked",
                  "reason": f"{type(exc).__name__} during setup or observation. All eight pairs blocked.",
                  "retry": "Review the last recorded step, restore verified conditions and "
                           "obtain review before any fresh run. Preserve this attempt."}
        print("blocked", save(args.output / "report.json", report), file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
