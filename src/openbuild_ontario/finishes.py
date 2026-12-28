"""Surface and linear estimates using caller-supplied coverage and packaging."""

from .estimates import check_fields, estimate, measurements, positive
from .results import Envelope, failure
from .units import DimensionError, Quantity, UNITS


def _surface(operation: str, inputs: dict[str, object]) -> Quantity:
    if operation == "paint":
        check_fields(inputs, {"area", "coats", "coverage_per_litre"}, "openings", "can_size")
    elif operation == "wall_area":
        check_fields(inputs, {"area"}, "openings")
    elif operation == "drywall":
        check_fields(inputs, {"area", "sheet_area"}, "openings")
    else:
        check_fields(inputs, {"area", "pack_area"}, "openings")

    area = positive(inputs["area"])
    area.to(UNITS["m2"])  # Validate dimension, retain the caller's unit.
    openings = measurements(inputs.get("openings", []), area.unit)
    if openings > area.value:
        raise ValueError("Openings exceed the supplied area.")
    return Quantity(area.value - openings, area.unit)


def _paint(operation: str, inputs: dict[str, object], area: Quantity,
           assumptions: list[str]) -> Envelope:
    coats = inputs["coats"]
    if type(coats) is not int or coats <= 0:
        raise ValueError("Expected a positive whole coat count.")
    coverage = positive(inputs["coverage_per_litre"]).to(area.unit).value
    litres = UNITS["L"]
    step = positive(inputs["can_size"]).to(litres).value if "can_size" in inputs else None
    assumptions.append("Multiply net area by coats and divide by coverage per litre.")
    return estimate(operation, inputs, area.value * coats / coverage, litres, assumptions,
                    increment=step, count_name="cans", details={"net_area": area})


def finishes(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        assumptions = ["No layout, cuts or inferred product coverage."]
        if operation == "trim":
            check_fields(inputs, {"length"}, "piece_length")
            length = positive(inputs["length"])
            length.to(UNITS["m"])
            step = None
            if "piece_length" in inputs:
                step = positive(inputs["piece_length"]).to(length.unit).value
            return estimate(operation, inputs, length.value, length.unit, assumptions,
                            increment=step, count_name="pieces")

        area = _surface(operation, inputs)
        assumptions.append("Subtract supplied opening areas once.")
        if operation == "paint":
            return _paint(operation, inputs, area, assumptions)
        if operation == "wall_area":
            return estimate(operation, inputs, area.value, area.unit, assumptions)
        sheets = operation == "drywall"
        size = positive(inputs["sheet_area" if sheets else "pack_area"])
        return estimate(operation, inputs, area.value, area.unit, assumptions,
                        increment=size.to(area.unit).value,
                        count_name="sheets" if sheets else "packs")
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))
