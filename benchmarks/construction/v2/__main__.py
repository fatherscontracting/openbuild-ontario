"""Verify the registration, run public probes, or evaluate after independent admission."""

import argparse
from pathlib import Path
import subprocess
import sys

from . import registration, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--evaluate", type=Path, metavar="FREEZE")
    parser.add_argument("--output", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    manifest = registration.corpus()
    if args.check:
        print("verified", registration.ROUND, "7 pairs, 5 development, 2 reserved")
        return
    if not args.output:
        parser.error("--output required for runs")
    args.output.mkdir()
    try:
        if args.development:
            print("development", run.develop(args.output, manifest))
        else:
            print("report", run.evaluate(args.output, args.evaluate, manifest))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError,
            IndexError, AttributeError, ImportError, OverflowError) as exc:
        report = {"revision": "ob-2", "round": registration.ROUND, "peer": "construction",
                  "mode": "blocked", "reason": f"{type(exc).__name__} in setup, admission or call",
                  "retry": "Preserve logs. Review last step and pin. Recheck development and gates. "
                           "Require fresh preregistration for any tuning after reserved exposure."}
        print("blocked", run.prior.save(args.output / "report.json", report), file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
