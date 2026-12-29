"""Probe the eight public Dust 2 inputs. This command cannot score pairs."""

import argparse
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import platform
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

from benchmarks.dust2 import adapter
from benchmarks.ob2 import score
from benchmarks.score import canonical, generate, require


MISSING = (
    "Missing or unverified Dust 2 commit, tree or reviewed sources.",
    "Restore the registered checkout and repeat --report --inputs DIR --output FRESH_DIR.",
)
BLOCKED = (
    "The room schedule requires measured area on CLI and worksheet. Both stop before "
    "seat validation for seat-only development inputs. All 12 pairs are blocked.",
    "Review a separate inventory path supporting counts without area on both interfaces. "
    "Recheck every mapping and preserve this run before any new evaluation.",
)


def check_admission(rooms, result, surface):
    """Distinguish an area prerequisite from seat validation or a missing reply."""
    if "fixed_seats" in rooms[0]:
        error = result.get("error", {})
        require(error.get("code") == "invalid_inputs" and "zones" not in result,
                "seat-only behavior changed")
        if surface == "cli":
            require("area" in error["message"] and result["exit"] == 1, "unknown CLI cause")
        else:
            require(result["field"] == "area", "unknown worksheet cause")
        return
    for room, observed in zip(rooms, result["zones"], strict=True):
        area, unit = room["area"].split()
        expected = Decimal(area) * (adapter.SQFT if unit == "ft2" else 1)
        shown = f"{expected.normalize():f}" + (" m²" if surface == "browser" else "")
        require(room["id"] == observed["id"] and room["use"] == observed["use"]
                and str(observed["area"]) == shown, "changed room")


def collect(peer, folder, output):
    try:
        with socket.socket() as probe:
            probe.connect(("127.0.0.1", 1))
    except PermissionError:
        pass
    else:
        raise ValueError("network denial required")
    require(not subprocess.check_output(["git", "status", "--porcelain"]), "dirty candidate")
    candidate = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    output.mkdir()
    cases = [json.loads(line) for line in generate(peer, "development")]
    # Separate diagnostic using the public commercial fixture's area magnitudes.
    mixed = {"offices_ft2": 100, "storage_m2": 1}
    for surface in ("cli", "browser"):
        cases.append({"id": f"diagnostic-{surface}", "inputs": {"surface": surface, "zones": mixed}})
    with TemporaryDirectory() as tmp, (output / "development.jsonl").open("x", encoding="utf-8") as log:
        root = Path(tmp).resolve()
        start = monotonic()
        subprocess.run([sys.executable, "scripts/build_web.py", "--out", root / "build"],
                       check=True, timeout=900)
        with ZipFile(root / "build.zip") as archive:
            archive.extractall(root / "extracted")
        print(canonical({"candidate": candidate, "peer": peer["version"],
                         "utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
                         "build_seconds": monotonic() - start}), file=log, flush=True)
        for case in cases:
            inputs = case["inputs"]
            surface = inputs["surface"]
            call = {"cli": adapter.cli, "browser": adapter.browser}[surface]
            rooms, rows = adapter.requests(inputs["zones"])
            for side, path, request in (("candidate", root / "extracted", rooms),
                                        ("baseline", folder, rows)):
                start = monotonic()
                reply = call(path, request, side == "baseline")
                seconds = monotonic() - start
                print(canonical({"id": case["id"], "inputs": inputs, "side": side,
                                 "request": request, "seconds": seconds, "reply": reply}),
                      file=log, flush=True)
                score.duration(seconds, 60)
                if side == "candidate":
                    check_admission(rooms, reply, surface)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", required=True)
    parser.add_argument("--inputs", type=Path, help="registered upstream checkout")
    parser.add_argument("--output", type=Path, help="new directory for diagnostics and report")
    args = parser.parse_args()
    manifest = score.corpus()
    peer = manifest["peers"]["dust2"]
    try:
        require(args.inputs is not None, "missing checkout")
        adapter.verify(args.inputs.resolve(), peer)
    except (OSError, ValueError, subprocess.SubprocessError):
        reason, retry = MISSING
    else:
        if not args.output:
            parser.error("a fresh --output directory is required for live diagnostics")
        collect(peer, args.inputs.resolve(), args.output)
        reason, retry = BLOCKED
    report = dict(revision="ob-2", peer="dust2", mode="blocked", reason=reason, retry=retry)
    score.replay(manifest, report)
    if (reason, retry) == BLOCKED:
        data = (canonical(report) + "\n").encode()
        with (args.output / "report.json").open("xb") as stream:
            stream.write(data)
        print("report sha256", sha256(data).hexdigest(), file=sys.stderr)
    print(canonical(report))


if __name__ == "__main__":
    main()
