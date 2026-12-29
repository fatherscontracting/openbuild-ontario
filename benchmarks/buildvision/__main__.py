"""Verify the ob-1 BuildVision pin and reproduce its source admission check."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from benchmarks import score


HERE = Path(__file__).resolve().parent
WHEEL = "buildvision_construction_calculators-1.0.1-py3-none-any.whl"
PIN = "44ee32f79d87f353e107d6ebb9cdbb0e11b5392b9fd7addea1a4ba38a881d1c2"


def verify(folder, peer):
    release = score.read_json(folder / "release.json")
    wheel = folder / WHEEL
    matches = [f for f in release["urls"] if f["filename"] == WHEEL]
    score.require(len(matches) == 1 and matches[0]["yanked"] is False, "missing or yanked wheel")
    info = release["info"]
    score.require(info["name"] == "buildvision-construction-calculators"
                  and info["version"] == peer["version"] == "1.0.1"
                  and info["requires_python"] == ">=3.9" and not info["requires_dist"]
                  and peer["digest"] == "sha256:" + PIN
                  and matches[0]["digests"]["sha256"] == sha256(wheel.read_bytes()).hexdigest() == PIN,
                  "unverified wheel")
    return wheel


def report(folder, peer):
    blocked = {"revision": "ob-1", "peer": "buildvision", "mode": "blocked"}
    try:
        verify(folder, peer)
    except (OSError, ValueError, KeyError, TypeError):
        return dict(blocked, reason="All eight pairs lack a verified BuildVision wheel.",
                    retry="Provision release.json and the unyanked 1.0.1 universal wheel in "
                          "BUILDVISION_DIR and repeat --report against the ob-1 digest.")
    # Manual source finding specific to the exact bytes above. See README.md.
    return dict(blocked, reason="BuildVision 1.0.1 markup.py:93 divides by zero at undefined "
                "margin. No cause-bearing rejection is available. All eight pairs are blocked.",
                retry="Keep ob-1 blocked. Verify an upstream typed margin rejection with an "
                "explicit cause at a newly reviewed pin, preregister and rerun both splits.")


def install(side, wheel, root, limits, log=print):
    start = monotonic()
    env = root / side
    python = env / "bin/python"

    def uv(*args):
        remaining = limits["setup_seconds"] - (monotonic() - start)
        subprocess.run(["uv", "--offline", "--no-config", *args], check=True,
                       timeout=remaining, stdout=subprocess.DEVNULL)

    uv("venv", "--python", sys.executable, str(env))
    if side == "candidate":
        uv("build", "--wheel", "--out-dir", str(root))
        wheel, = root.glob("openbuild_ontario-*.whl")
    uv("pip", "install", "--python", str(python), "--no-deps", str(wheel))
    elapsed = monotonic() - start
    score.require(elapsed <= limits["setup_seconds"], "setup timeout")
    log(score.canonical({"side": side, "setup_seconds": elapsed,
                           "wheel_sha256": sha256(wheel.read_bytes()).hexdigest()}), flush=True)
    return python


def probe(python, side, inputs, seconds, worker=HERE / "adapter.py"):
    command = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)",
               str(python), "-I", "-B", str(worker), side]
    start = monotonic()
    result = subprocess.run(command, input=score.canonical(inputs), text=True, env={},
                            capture_output=True, timeout=seconds)
    elapsed = monotonic() - start
    if elapsed > seconds or result.returncode or result.stderr:
        raise RuntimeError(f"{side} failed after {elapsed}s, exit {result.returncode}")
    return json.loads(result.stdout), elapsed


def development(manifest, peer, wheel):
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    score.require(not git("status", "--porcelain"), "development requires a clean tree")
    version = git("rev-parse", "HEAD")
    limits = manifest["limits"]
    cases = [json.loads(line) for line in score.generate(peer, "development")]
    print(score.canonical({"candidate": version, "baseline": peer["version"],
                           "python": platform.python_version(), "limits": limits}), flush=True)
    with TemporaryDirectory() as tmp:
        for side in ("baseline", "candidate"):
            python = install(side, wheel, Path(tmp), limits)
            revision = version if side == "candidate" else peer["version"]
            for case in cases:
                inputs = case["inputs"]
                result, elapsed = probe(python, side, inputs, limits["case_seconds"])
                observed = {key: result[key] for key in ("status", "details")}
                cells = score.observation(
                    dict(observed, inputs=inputs, version=revision), revision, case,
                    manifest["absolute_tolerance"],
                )
                print(score.canonical({"side": side, "id": case["id"], "inputs": inputs,
                                       **result, "cells": cells, "seconds": elapsed}), flush=True)
            waste = dict(next(c["inputs"] for c in cases if c["id"] == "buildvision-imperial"),
                         waste_pct=10)
            result, elapsed = probe(python, side, waste, limits["case_seconds"])
            print(score.canonical({"side": side, "probe": "waste", "inputs": waste,
                                   **result, "seconds": elapsed}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--report", action="store_true")
    modes.add_argument("--development", action="store_true")
    args = parser.parse_args()
    manifest = score.read_json(score.MANIFEST, score.MANIFEST_SHA)
    score.require(sha256(score.PROTOCOL.read_bytes()).hexdigest() == score.PROTOCOL_SHA,
                  "changed protocol")
    peer = manifest["peers"]["buildvision"]
    folder = Path(os.environ.get("BUILDVISION_DIR", ".")).resolve()
    if args.report:
        print(score.canonical(report(folder, peer)))
    else:
        development(manifest, peer, verify(folder, peer))


if __name__ == "__main__":
    main()
