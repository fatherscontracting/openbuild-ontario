"""Console script and python -m entry point."""

import argparse
from decimal import Decimal, InvalidOperation
import json
import sys
from typing import NoReturn

from . import USE_NOTICE, __version__, operations, run
from .results import Envelope, encode, failure
from .trades import CONVERSIONS, FIELDS


_FLAGS = {
    **{op: (*fields, "request") for op, fields in FIELDS.items() if op not in CONVERSIONS},
    **dict.fromkeys(CONVERSIONS, ("request",)),
    "insulation": ("area", "pack_area", "waste_percent", "openings", "request"),
    "slab": ("length", "width", "thickness", "waste_percent", "purchase_step", "bag_yield"),
    "board_feet": ("length", "width", "thickness"),
    "member_count": ("span", "spacing"),
    "cut_list": ("stock_length", "kerf", "pieces"),
    "roof_area": ("projection", "rise", "run", "overhang"),
    "room_schedule": ("zones", "request"),
}
_REPEATED = ("pieces", "openings", "zones")


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ValueError(message)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # A later duplicate could otherwise hide a nonfinite value before validation.
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return fields


def _estimate_float(raw: str) -> float:
    # A silently shortened percentage could change a whole-package count.
    number = float(raw)
    try:
        if Decimal(raw) == Decimal(str(number)):
            return number
    except InvalidOperation:
        pass
    raise ValueError("Estimate number cannot round-trip through JSON.")


def _print_quotes(result, currency: str) -> None:
    for name in ("a", "b"):
        bid = result[name]
        print(f"{name}.known_total: {bid['known_total']} {currency}")
        for scope, line in bid["lines"].items():
            status = line["status"]
            amount = line["amount"]
            if amount is None:
                display = "unresolved"
            else:
                label = "plug " if status == "excluded" else ""
                display = f"{label}{amount} {currency}"
            print(f"{name}.{scope}: {status}, {display}")
    if result["gaps"]:
        print("unresolved gaps: " + ", ".join(result["gaps"]))
    else:
        print(f"difference (b - a): {result['difference']} {currency}")


def _print_snapshot(result) -> None:
    event = result["event_date"] or "unknown"
    print(f"Ontario {result['version']} as of {result['as_of']} | event {event}")
    for key, item in result["sources"].items():
        print(f"{key}: {item['status']} | {item['authority']} | {item['scope']}")
        amendment = item["amendment"]
        print(item["edition"] + (f" | {amendment}" if amendment else ""))
        print(f"Checked {item['checked_on']} | {item['url']}")
        if "refusal" in item:
            print(f"Refused: {item['refusal']}")
        for question in item["gaps"]:
            print(f"  {question}")


def _print_project(result) -> None:
    print(f"As of {result['as_of']} | event {result['event_date'] or 'unknown'}")
    if "generic_amount" in result:
        print(f"{result['label']} arithmetic: {result['generic_amount']} CAD")
        print(f"Event in supplied interval: {result['in_interval']}")
        print(f"Schedule eligible: {result['schedule_eligible']} | City estimate withheld")
        print("Excludes " + ", ".join(result["exclusions"]))
    for question in result["questions"]:
        print(question)
    gaps = {}
    for key, item in result["sources"].items():
        print(f"{key}: {item['status']} | {item['authority']} | {item['edition']}")
        print(f"Checked {item['checked_on']} | {item['url']}")
        for question in item["gaps"]:
            gaps.setdefault(question, []).append(key)
    for question, keys in gaps.items():
        group = "All sources" if len(keys) == len(result["sources"]) else ", ".join(keys)
        print(f"{group}: {question}")


def _print_lookup(result) -> None:
    print(f"{result['status']} | as of {result['as_of'] or 'unknown'} | "
          f"event {result['event_date'] or 'unknown'}")
    links = [result["publisher"]] if "publisher" in result else result["matches"]
    for link in links:
        print(f"{link['source_id']}: {link['status']} | {link['reason']} | "
              f"{link['authority']} | {link['title']}")
        amendment = link["amendment"]
        print(link["edition"] + (f" | {amendment}" if amendment else ""))
        print(f"Checked {link['checked_on']} | {link['url']}")
    for question in result["questions"]:
        print(question)


def _print_finish(order) -> None:
    print(f"{order['id']} | {order['net']} m2 + {order['allowance']} m2 "
          f"({order['waste_percent']}% waste) = {order['gross']} m2 | "
          f"{order['packs']} packs of {order['pack_area']} m2 | buy {order['purchase']} m2")


def _print_schedule(result) -> None:
    def counts(row):
        seats, fixtures = row["fixed_seats"], row["plumbing_fixtures"]
        return (f"fixed seats: {'unknown' if seats is None else seats} | "
                f"plumbing fixtures: {'unknown' if fixtures is None else fixtures}")

    for zone in result["zones"]:
        print(f"{zone['id']} ({zone['use']}): {zone['area']} m2 | {counts(zone)}")
        if "finish" in zone:
            print("  Separate order: ", end="")
            _print_finish(zone["finish"])
    print(f"Total: {result['total_area']} m2 | {counts(result)}")
    for order in result["finish_groups"]:
        print("Group order: ", end="")
        _print_finish(order)


def _print_result(envelope: Envelope) -> None:
    result = envelope["result"]
    assert result is not None
    if envelope["operation"] in ("permit_report", "permit_import"):
        for name, value in envelope["provenance"].items():
            print(f"{name}: {value}")
        for note in envelope["assumptions"] + envelope["warnings"]:
            print(note)
        for name, value in result.items():
            if isinstance(value, dict):
                for cell, number in value.items():
                    print(f"{name}.{cell}: {number if number is not None else 'withheld'}")
            else:
                print(f"{name}: {value if value is not None else 'withheld'}")
        return
    if envelope["operation"] == "room_schedule":
        for assumption in envelope["assumptions"]:
            print(assumption)
        _print_schedule(result)
        return
    if envelope["operation"] in FIELDS or envelope["operation"] == "insulation":
        for assumption in envelope["assumptions"]:
            print(assumption)
        for key, value in result.items():
            unit = envelope["units"][key]
            suffix = "" if unit == "1" else f" {unit}"
            print(f"{key}: {value}{suffix}")
        return
    if envelope["operation"] == "cut_list":
        unit = envelope["units"]["boards"]
        print(f"stock_count: {result['stock_count']}")
        for index, board in enumerate(result["boards"], 1):
            pieces = ", ".join(board["pieces"])
            print(f"Board {index} ({unit}): pieces {pieces} | "
                  f"kerf loss {board['kerf_loss']} | offcut {board['offcut']}")
        return
    if envelope["operation"] == "lookup":
        print(envelope["assumptions"][0])
        _print_lookup(result)
        return
    if envelope["operation"] in ("route_project", "area_fee"):
        print(envelope["assumptions"][0])
        _print_project(result)
        return
    if envelope["operation"] == "snapshot_status":
        print(envelope["assumptions"][0])
        _print_snapshot(result)
        return
    if envelope["operation"] == "compare_quotes":
        _print_quotes(result, envelope["units"]["amount"])
        return
    for key, value in result.items():
        unit = envelope["units"][key]
        if isinstance(value, str):
            print(f"{key}: {value} {unit}")
            continue
        if unit == "1" and key != "value":
            print(f"{key}: {value}")
            continue
        # Formatting an integer with .2f would first convert it to a float.
        display = f"{value}.00" if isinstance(value, int) else f"{value:.2f}"
        if unit != "1" and value > 0 and display == "0.00":
            display = str(value)
        label = "" if key == "value" else f"{key}: "
        suffix = "" if unit == "1" else f" {unit}"
        print(label + display + suffix)


def main() -> int:
    parser = _Parser(prog="openbuild", allow_abbrev=False, description=USE_NOTICE)
    parser.add_argument("--version", action="version", version=__version__)
    available = ", ".join(operations()) or "none"
    parser.add_argument("operation", help=f"Available operations: {available}")
    parser.add_argument("measurement", nargs="?", help="Conversion measurement or lookup query")
    parser.add_argument("--municipality", action="append", help="Municipality for lookup")
    parser.add_argument("--to", action="append", help="Target unit for conversion")
    named = parser.add_argument_group("slab, material, room and trade inputs")
    fields = dict.fromkeys(field for group in _FLAGS.values() for field in group)
    for field in fields:
        if field in _REPEATED:
            help_text = "Repeat per zone (JSON object)" if field == "zones" else "Repeat per item"
            named.add_argument("--" + field[:-1], dest=field, action="append", help=help_text)
        else:
            named.add_argument("--" + field.replace("_", "-"), action="append")
    parser.add_argument("--inputs", action="append", help="JSON object of operation inputs")
    parser.add_argument("--json", action="store_true", help="Print a JSON envelope")
    args = argparse.Namespace()
    try:
        parser.parse_intermixed_args(namespace=args)
        options = {key: getattr(args, key) for key in fields if getattr(args, key)}
        single = [value for key, value in options.items() if key not in _REPEATED]
        supplied = (args.to, args.inputs, args.municipality, *single)
        if any(len(values or []) > 1 for values in supplied):
            parser.error("Supply each option only once.")
        shorthand = args.measurement is not None or bool(args.to or args.municipality)
        if options and (options.keys() - set(_FLAGS.get(args.operation, ()))
                        or args.inputs or (shorthand and args.operation not in CONVERSIONS)):
            parser.error("Use only options for the selected operation or supply --inputs.")
        if shorthand and args.operation == "lookup":
            if args.inputs or args.to or args.measurement is None:
                parser.error("Use lookup QUERY [--municipality CITY] or supply --inputs alone.")
        elif shorthand and (
            args.operation not in ("convert", *CONVERSIONS) or args.inputs is not None
            or args.measurement is None or args.to is None or args.municipality
        ):
            parser.error("Supply a conversion measurement and --to UNIT or use --inputs alone.")
    except ValueError as exc:
        as_json = "--json" in sys.argv[1:]
        message = str(exc)
        # Some parse failures occur before argparse assigns the positional arguments.
        operation = getattr(args, "operation", None)
        permit_ops = ("permit_report", "permit_import")
        if operation in permit_ops or (operation is None and set(sys.argv[1:]).intersection(permit_ops)):
            message = "Permit operations accept only an empty input object and optional --json."
        envelope = failure("", "invalid_arguments", message)
    else:
        as_json = args.json
        try:
            if options and not shorthand:
                inputs = {key: values if key in _REPEATED else values[0]
                          for key, values in options.items()}
                if "zones" in inputs:
                    inputs["zones"] = [json.loads(zone, object_pairs_hook=_unique_object,
                                                  parse_float=_estimate_float)
                                       for zone in inputs["zones"]]
                if "waste_percent" in inputs:
                    inputs["waste_percent"] = json.loads(
                        inputs["waste_percent"], parse_float=_estimate_float,
                    )
            elif shorthand and args.operation == "lookup":
                inputs = {"query": args.measurement}
                if args.municipality:
                    inputs["municipality"] = args.municipality[0]
            elif shorthand:
                inputs = {"measurement": args.measurement, "to": args.to[0]}
                if args.request:
                    inputs["request"] = args.request[0]
            else:
                raw = args.inputs[0] if args.inputs else "{}"
                estimate = args.operation in operations() and args.operation != "convert"
                inputs = json.loads(raw, object_pairs_hook=_unique_object,
                                    parse_float=_estimate_float if estimate else float)
        except (ValueError, RecursionError):
            envelope = failure(args.operation, "invalid_inputs",
                               "Expected JSON with unique keys and representable numbers.")
        else:
            envelope = run(args.operation, inputs)

    error = envelope["error"]
    if as_json:
        print(encode(envelope))
    elif error:
        print(f"{error['code']}: {error['message']}", file=sys.stderr)
    else:
        if sys.stdout.isatty() and sys.stderr.isatty():
            print(USE_NOTICE, file=sys.stderr)
        _print_result(envelope)
    return 1 if error else 0
