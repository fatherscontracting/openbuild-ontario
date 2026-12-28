"""Console script and python -m entry point."""

import argparse
import json
import sys
from typing import NoReturn

from . import __version__, operations, run
from .results import encode, failure


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ValueError(message)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # A later duplicate could otherwise hide a nonfinite value before validation.
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return fields


def main() -> int:
    parser = _Parser(prog="openbuild", allow_abbrev=False)
    parser.add_argument("--version", action="version", version=__version__)
    available = ", ".join(operations()) or "none"
    parser.add_argument("operation", help=f"Available operations: {available}")
    parser.add_argument("measurement", nargs="?", help="For convert, e.g. '5 ft 3 1/2 in'")
    parser.add_argument("--to", action="append", help="Target unit for convert")
    parser.add_argument("--inputs", action="append", help="JSON object of operation inputs")
    parser.add_argument("--json", action="store_true", help="Print a JSON envelope")
    try:
        args = parser.parse_intermixed_args()
        if len(args.to or []) > 1 or len(args.inputs or []) > 1:
            parser.error("Supply --to or --inputs only once.")
        shorthand = args.measurement is not None or args.to is not None
        if shorthand and (
            args.operation != "convert" or args.inputs is not None
            or args.measurement is None or args.to is None
        ):
            parser.error("Use convert MEASUREMENT --to UNIT or supply --inputs alone.")
    except ValueError as exc:
        as_json = "--json" in sys.argv[1:]
        envelope = failure("", "invalid_arguments", str(exc))
    else:
        as_json = args.json
        try:
            if shorthand:
                inputs = {"measurement": args.measurement, "to": args.to[0]}
            else:
                raw = args.inputs[0] if args.inputs else "{}"
                inputs = json.loads(raw, object_pairs_hook=_unique_object)
        except (ValueError, RecursionError):
            envelope = failure(args.operation, "invalid_inputs", "Expected JSON with unique keys.")
        else:
            envelope = run(args.operation, inputs)

    error = envelope["error"]
    if as_json:
        print(encode(envelope))
    elif error:
        print(f"{error['code']}: {error['message']}", file=sys.stderr)
    else:
        result = envelope["result"]
        assert result is not None
        value = result["value"]
        # Formatting an integer with .2f would first convert it to a float.
        display = f"{value}.00" if isinstance(value, int) else f"{value:.2f}"
        if envelope["operation"] == "convert":
            display += " " + envelope["units"]["value"]
        print(display)
    return 1 if error else 0
