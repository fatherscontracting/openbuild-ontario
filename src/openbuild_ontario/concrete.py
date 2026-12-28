"""Volume estimates only, using supplied geometry or compatible net pours."""

from fractions import Fraction

from .estimates import check_fields, estimate, measurements, positive
from .results import Envelope, failure
from .units import DimensionError, Quantity, UNITS


_PI = Fraction("3.141592653589793238462643383279502884")
_VOLUME = UNITS["m3"]


def _volume(operation: str, inputs: dict[str, object]) -> tuple[Fraction, str]:
    def metres(field: str) -> Fraction:
        return positive(inputs[field]).to(UNITS["m"]).value

    options = ("purchase_step", "bag_yield")
    if operation in ("slab", "footing"):
        depth = "thickness" if operation == "slab" else "depth"
        check_fields(inputs, {"length", "width", depth}, *options)
        return metres("length") * metres("width") * metres(depth), "Uniform rectangular section."
    if operation == "cylinder":
        size = "radius" if "radius" in inputs else "diameter"
        check_fields(inputs, {"height", size}, *options)
        radius = metres(size) if size == "radius" else metres(size) / 2
        return _PI * radius**2 * metres("height"), "Solid cylinder. Pi to 36 decimal places."
    if operation == "combined_pour":
        check_fields(inputs, {"volumes"}, *options)
        if not inputs["volumes"]:
            raise ValueError("Expected at least one pour.")
        return measurements(inputs["volumes"], _VOLUME), "One order for compatible net pours."

    check_fields(inputs, {"volume", "bag_yield"})
    return positive(inputs["volume"]).to(_VOLUME).value, "Use supplied net volume and bag yield."


def concrete(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        if "purchase_step" in inputs and "bag_yield" in inputs:
            raise ValueError("Choose either purchase_step or bag_yield.")
        net, shape = _volume(operation, inputs)
        bags = "bag_yield" in inputs
        key = "bag_yield" if bags else "purchase_step"
        increment = positive(inputs[key]).to(_VOLUME).value if key in inputs else None
        return estimate(
            operation, inputs, net, _VOLUME,
            [shape, "Volume only. No design, reinforcement, strength or order minimum."],
            increment=increment, count_name="bags" if bags else "increments",
            details={"net_ft3": Quantity(net, _VOLUME).to(UNITS["ft3"])},
        )
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))
