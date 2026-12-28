"""Uniform roof slope applied to a supplied horizontal projection."""

from fractions import Fraction
from math import hypot, isqrt

from .estimates import estimate_number, positive
from .units import UNITS, parse_measurement


def _multiplier(slope: Fraction) -> Fraction:
    # Preserve exact area for rational triangles, even above float precision.
    squared = 1 + slope**2
    root = Fraction(isqrt(squared.numerator), isqrt(squared.denominator))
    if root**2 == squared:
        return root
    return Fraction(hypot(1, float(slope)))


def roof_area(inputs):
    required = {"projection", "rise", "run"}
    if not required <= inputs.keys() <= required | {"overhang"}:
        raise ValueError("Supply projection, rise, run and optional overhang.")
    projection = positive(inputs["projection"])
    projection.to(UNITS["m2"])
    area = projection.value
    if "overhang" in inputs:
        area += parse_measurement(inputs["overhang"]).to(projection.unit).value
    rise = parse_measurement(inputs["rise"]).to(UNITS["m"]).value
    run = positive(inputs["run"]).to(UNITS["m"]).value
    factor = _multiplier(rise / run)
    result = {
        "horizontal_area": estimate_number(area),
        "slope_multiplier": estimate_number(factor),
        "roof_area": estimate_number(area * factor),
    }
    units = {
        "horizontal_area": projection.unit.symbol, "slope_multiplier": "1",
        "roof_area": projection.unit.symbol,
    }
    return result, units, [
        "Add supplied horizontal overhang area once to the projection.",
        "Uniform slope. Multiply horizontal area by sqrt(1 + (rise/run)^2).",
    ]
