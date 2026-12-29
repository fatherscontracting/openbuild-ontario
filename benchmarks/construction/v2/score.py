"""Replay only the separate Construction round two registration."""

import argparse
from pathlib import Path
import sys

from benchmarks.ob2 import score
from benchmarks.score import canonical, read_json, require
from . import registration, run


def verify(path, digest):
    manifest = registration.corpus()
    report = read_json(path, digest)
    require(report.pop("round") == registration.ROUND and report["peer"] == "construction",
            "wrong round")
    evidence = None
    if report["mode"] == "paired":
        evidence = read_json(path.with_name(path.name + ".evidence"), report["evidence_sha256"])
        run.validate(evidence, manifest, development=False)
        keys = [c["id"] for c in manifest["peers"]["construction"]["cases"]]
        run.check_log(path.parent, evidence, keys)
        expected_start = (canonical(evidence["run"]) + "\n").encode()
        require((path.parent / "start.json").read_bytes() == expected_start, "changed start bytes")
    return dict(score.replay(manifest, report, evidence), round=registration.ROUND)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        print(canonical(verify(args.report, args.sha256)))
    except (KeyError, ValueError, TypeError, OSError, OverflowError):
        sys.exit("invalid round two evidence")


if __name__ == "__main__":
    main()
