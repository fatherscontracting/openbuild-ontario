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
    parser.add_argument("--inputs", default="{}", help="JSON object of operation inputs")
    parser.add_argument("--json", action="store_true", help="Print a JSON envelope")
    try:
        args = parser.parse_args()
    except ValueError as exc:
        as_json = "--json" in sys.argv[1:]
        envelope = failure("", "invalid_arguments", str(exc))
    else:
        as_json = args.json
        try:
            inputs = json.loads(args.inputs, object_pairs_hook=_unique_object)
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
        print(f"{value}.00" if isinstance(value, int) else f"{value:.2f}")
    return 1 if error else 0
