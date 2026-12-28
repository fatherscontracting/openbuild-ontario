"""Common validation, allowance and whole-increment purchasing for estimates."""

from fractions import Fraction
from math import ceil

from .results import Envelope
from .units import Quantity, Unit, parse_measurement


def check_fields(inputs: dict[str, object], required: set[str], *optional: str) -> None:
    allowed = required.union(optional, {"waste_percent"})
    if not required <= inputs.keys() <= allowed:
        raise ValueError("Missing or unexpected estimate fields.")


def positive(text: object) -> Quantity:
    if not isinstance(text, str):
        raise ValueError("Expected a measurement string.")
    quantity = parse_measurement(text)
    if quantity.value <= 0:
        raise ValueError("Expected a positive measurement.")
    return quantity


def measurements(items: object, unit: Unit) -> Fraction:
    """Total a caller's list of compatible measurements before rounding."""
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError("Expected a list of up to 100 measurements.")
    return sum((positive(item).to(unit).value for item in items), Fraction())


def estimate_number(value: Fraction) -> int | float:
    if value.denominator == 1:
        return value.numerator
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("Estimate exceeds numeric range.") from None
    if number == 0:
        raise ValueError("Estimate below numeric range.")
    return number


def estimate(
    operation: str,
    inputs: dict[str, object],
    net: Fraction,
    unit: Unit,
    assumptions: list[str],
    *,
    increment: Fraction | None = None,
    count_name: str = "increments",
    details: dict[str, Quantity] | None = None,
) -> Envelope:
    waste = inputs.get("waste_percent", 0)
    if type(waste) not in (int, float) or waste < 0:
        raise ValueError("Expected a nonnegative numeric waste_percent.")
    # Use the JSON decimal representation, never the binary float ratio.
    allowance = net * Fraction(str(waste)) / 100
    gross = net + allowance
    result = {
        "net": estimate_number(net), "allowance": estimate_number(allowance),
        "gross": estimate_number(gross),
    }
    units = dict.fromkeys(result, unit.symbol)
    for name, quantity in (details or {}).items():
        result[name] = estimate_number(quantity.value)
        units[name] = quantity.unit.symbol

    if increment is not None:
        if increment <= 0:
            raise ValueError("Expected a positive purchase increment.")
        count = ceil(gross / increment)
        result[count_name] = count
        units[count_name] = "1"
        result["purchase"] = estimate_number(count * increment)
        units["purchase"] = unit.symbol
        rounding = f"Round gross up once to whole {count_name}."
    else:
        rounding = "No purchase rounding requested."

    normalized = {"waste_percent": 0, **inputs}
    for key, value in normalized.items():
        if isinstance(value, str):
            normalized[key] = value.strip()
        elif isinstance(value, list):
            normalized[key] = [item.strip() for item in value]
    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": normalized,
        "result": result,
        "units": units,
        "assumptions": [*assumptions, f"Add {waste}% waste to net.", rounding],
        "provenance": {"source": operation, "version": "1"},
        "warnings": [],
        "error": None,
    }
