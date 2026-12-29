"""Exact construction quantities. Conversion never supplies missing geometry."""

from dataclasses import dataclass
from fractions import Fraction
import re
from types import MappingProxyType

from .results import Envelope, failure


class DimensionError(ValueError):
    """Source and target describe different kinds of quantities."""


@dataclass(frozen=True)
class Unit:
    symbol: str
    dimension: str
    factor: Fraction  # Base units per unit, e.g. metres per foot

    def __post_init__(self) -> None:
        if not self.symbol or not self.dimension:
            raise ValueError("A unit needs a symbol and dimension.")
        if not isinstance(self.factor, Fraction) or self.factor <= 0:
            raise ValueError("Expected a positive Fraction scale.")


@dataclass(frozen=True)
class Quantity:
    value: Fraction
    unit: Unit

    def __post_init__(self) -> None:
        if not isinstance(self.value, Fraction) or not isinstance(self.unit, Unit):
            raise TypeError("Expected a Fraction and a Unit.")

    def to(self, target: Unit) -> "Quantity":
        if self.unit.dimension != target.dimension:
            raise DimensionError(f"Cannot convert {self.unit.dimension} to {target.dimension}.")
        return Quantity(self.value * self.unit.factor / target.factor, target)


_INCH = Fraction(254, 10000)
_METRES = {
    "mm": Fraction(1, 1000), "cm": Fraction(1, 100), "m": Fraction(1),
    "in": _INCH, "ft": 12 * _INCH, "yd": 36 * _INCH,
}
_POWERS = [("", "length", 1), ("2", "area", 2), ("3", "volume", 3)]
UNITS = MappingProxyType({
    **{
        name + suffix: Unit(name + suffix, dimension, scale ** power)
        for name, scale in _METRES.items()
        for suffix, dimension, power in _POWERS
    },
    "L": Unit("L", "volume", Fraction(1, 1000)),
    "bf": Unit("bf", "volume", 144 * _INCH ** 3),
})

_ALIASES = {"'": "ft", "′": "ft", '"': "in", "″": "in"}
_NUMBER = r"(?:[0-9]+(?:[ \t]+[0-9]+)?/[0-9]+|[0-9]*\.[0-9]+|[0-9]+)"
_SINGLE = re.compile(rf"({_NUMBER})[ \t]*([^\s0-9]\S*)")
_COMPOUND = re.compile(rf"""([0-9]+)[ \t]*(?:ft|'|′)[ \t]*({_NUMBER})[ \t]*(?:in|"|″)""")


def resolve_unit(symbol: str, extra_units: tuple[Unit, ...] = ()) -> Unit:
    name = symbol.replace("²", "2").replace("³", "3")
    name = _ALIASES.get(name, name)
    if name in UNITS:
        return UNITS[name]
    for unit in extra_units:
        if unit.symbol == name:
            return unit
    raise ValueError("Expected an explicit, supported unit.")


def _amount(text: str) -> Fraction:
    *whole, part = text.split()
    try:
        amount = Fraction(part)
    except ZeroDivisionError:
        raise ValueError("Fraction denominator must be positive.") from None
    if whole:
        if amount >= 1:
            raise ValueError("Expected a proper fraction after the whole number.")
        amount += int(whole[0])
    return amount


def parse_measurement(text: str, *, extra_units: tuple[Unit, ...] = ()) -> Quantity:
    """Parse one unsigned quantity. Additional units are local to this call."""
    if not isinstance(text, str) or len(text) > 128:
        raise ValueError("Expected a measurement of at most 128 characters.")
    text = text.strip()
    if match := _COMPOUND.fullmatch(text):
        feet, part = match.groups()
        inches = _amount(part)
        if inches >= 12:
            raise ValueError("Inches following feet must be less than 12.")
        return Quantity(12 * int(feet) + inches, UNITS["in"])
    if match := _SINGLE.fullmatch(text):
        amount, symbol = match.groups()
        return Quantity(_amount(amount), resolve_unit(symbol, extra_units))
    raise ValueError("Expected an unsigned measurement with explicit units.")


def convert(operation: str, inputs: dict[str, object]) -> Envelope:
    measurement, target = inputs.get("measurement"), inputs.get("to")
    if (inputs.keys() != {"measurement", "to"} or not isinstance(measurement, str)
            or not isinstance(target, str) or len(target) > 128):
        return failure(operation, "invalid_inputs", "Expected strings 'measurement' and 'to'.")
    try:
        source = parse_measurement(measurement)
        destination = resolve_unit(target.strip())
        result = source.to(destination)
    except DimensionError as exc:
        if source.unit.dimension == "length" and destination.dimension == "area":
            return failure(operation, "dimension_mismatch", (
                f"{exc} Choose a length unit for 'to' or supply an area for 'measurement'. "
                "For a rectangle, multiply length by width first."
            ))
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))

    # The bounded input and built-in scales keep even fractional results
    # within binary64 range. Preserve integers beyond binary64 precision.
    value = result.value
    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": {"measurement": measurement.strip(), "to": result.unit.symbol},
        "result": {"value": value.numerator if value.denominator == 1 else float(value)},
        "units": {"value": result.unit.symbol},
        "assumptions": ["1 in = 25.4 mm exactly.", "1 bf = 144 in3."],
        "provenance": {"source": "unit_factors", "version": "1"},
        "warnings": [],
        "error": None,
    }
