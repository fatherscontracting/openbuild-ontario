"""Local units and bounded single-result arithmetic for the trade calculators."""

from fractions import Fraction
from functools import wraps

from .estimates import estimate_number
from .results import Envelope, failure
from .units import DimensionError, Quantity, UNITS, Unit, parse_measurement, resolve_unit


CONVERSIONS = ("pressure", "airflow", "thermal_resistance")
FIELDS = {
    "flow": ("flow", "volume", "time"),  # Any two determine the third.
    "slope": ("fall", "run"),
    "power": ("system", "voltage", "current"),
    "energy": ("power", "time"),
    "energy_cost": ("energy", "rate"),
    "voltage_drop": ("system", "current", "loop_resistance"),
    "conduction": ("area", "delta", "total_rsi"),
    **dict.fromkeys(CONVERSIONS, ("measurement", "to")),
}

# Scales within each dimension. Keep these out of general-purpose convert.
# International Table Btu, international foot and standard gravity.
_POUND_KG = Fraction("0.45359237")
_BTU_J = _POUND_KG * Fraction("4186.8") * 5 / 9
RSI = Unit("RSI", "thermal resistance", Fraction(1))
_UNITS = (
    Unit("s", "time", Fraction(1, 60)),
    Unit("min", "time", Fraction(1)),
    Unit("h", "time", Fraction(60)),
    Unit("L/min", "flow", Fraction(1)),
    Unit("L/s", "flow", Fraction(60)),
    Unit("m3/s", "flow", Fraction(60000)),
    Unit("m3/h", "flow", Fraction(1000, 60)),
    Unit("ft3/min", "flow", UNITS["ft3"].factor * 1000),
    Unit("Pa", "pressure", Fraction(1)),
    Unit("kPa", "pressure", Fraction(1000)),
    Unit("psi", "pressure", _POUND_KG * Fraction("9.80665") / UNITS["in2"].factor),
    Unit("V", "voltage", Fraction(1)),
    Unit("A", "current", Fraction(1)),
    Unit("mA", "current", Fraction(1, 1000)),
    Unit("Ω", "resistance", Fraction(1)),
    Unit("ohm", "resistance", Fraction(1)),
    Unit("W", "power", Fraction(1)),
    Unit("kW", "power", Fraction(1000)),
    Unit("Wh", "energy", Fraction(1)),
    Unit("kWh", "energy", Fraction(1000)),
    Unit("CAD/kWh", "energy rate", Fraction(1)),
    Unit("K", "temperature difference", Fraction(1)),
    RSI,
    Unit("m2·K/W", "thermal resistance", Fraction(1)),
    Unit("R", "thermal resistance", UNITS["ft2"].factor * 3600 * 5 / 9 / _BTU_J),
)


def measurement(text: str) -> Quantity:
    return parse_measurement(text, extra_units=_UNITS)


def amount(text: str, symbol: str, *, positive: bool = False) -> Fraction:
    value = measurement(text).to(resolve_unit(symbol, _UNITS)).value
    if positive and not value:
        raise ValueError(f"Expected a positive quantity in {symbol}.")
    return value


def conversion(inputs: dict[str, str], base: str, *, positive: bool = False):
    source = measurement(inputs["measurement"]).to(resolve_unit(base, _UNITS))
    if positive and not source.value:
        raise ValueError(f"Expected a positive quantity in {base}.")
    target = resolve_unit(inputs["to"], _UNITS)
    converted = source.to(target)
    return "value", converted.value, target.symbol


def refusal(operation: str) -> Envelope:
    fallback = {
        "voltage_drop": "Refer selection to an electrical designer.",
        "slope": "Offer separate measured slope arithmetic.",
        "conduction": "Offer separate single-assembly conduction arithmetic.",
    }.get(operation, "Consult a qualified designer.")
    return failure(operation, "invalid_inputs", f"Refused: unsupported_design. {fallback}")


def calculation(formula):
    """Validate the closed string inputs before evaluating a scalar formula."""
    @wraps(formula)
    def calculate(operation: str, inputs: dict[str, object]) -> Envelope:
        if "request" in inputs:
            return refusal(operation)
        fields = FIELDS[operation]
        count = 2 if operation == "flow" else len(fields)
        if len(inputs) != count or inputs.keys() - set(fields):
            return failure(operation, "invalid_inputs",
                           f"Supply {count} fields from {', '.join(fields)}.")
        if any(not isinstance(v, str) or len(v) > 128 for v in inputs.values()):
            return failure(operation, "invalid_inputs", "Expected strings of up to 128 characters.")
        normalized = {k: v.strip() for k, v in inputs.items()}
        try:
            name, value, unit, explanation = formula(operation, normalized)
            number = estimate_number(value)
        except DimensionError as exc:
            return failure(operation, "dimension_mismatch", str(exc))
        except ValueError as exc:
            return failure(operation, "invalid_inputs", str(exc))
        return {
            "schema_version": 1, "operation": operation, "inputs": normalized,
            "result": {name: number}, "units": {name: unit},
            "assumptions": [explanation, "Supplied values only. No sizing or installation advice."],
            "provenance": {"source": operation, "version": "1"},
            "warnings": [], "error": None,
        }

    return calculate
