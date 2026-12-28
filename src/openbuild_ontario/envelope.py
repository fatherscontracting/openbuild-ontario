"""Single-assembly heat flow, coverage and unit conversions."""

from .finishes import finishes
from .results import Envelope
from .trades import RSI, amount, calculation, conversion, measurement, refusal


def insulation(operation: str, inputs: dict[str, object]) -> Envelope:
    if "request" in inputs:
        return refusal(operation)
    result = finishes(operation, inputs)
    if not result["error"]:
        result["assumptions"].append("Coverage only. No required insulation or assembly design.")
    return result


@calculation
def envelope(operation: str, inputs: dict[str, str]):
    if operation == "airflow":
        return (*conversion(inputs, "L/s"), "Volumetric flow only. No ventilation design.")
    if operation == "thermal_resistance":
        return (*conversion(inputs, "RSI", positive=True), "R uses ft²·h·°F/Btu (IT).")

    area = amount(inputs["area"], "m2", positive=True)
    delta = inputs["delta"]
    sign = -1 if delta.startswith("-") else 1
    difference = sign * amount(delta[1:] if delta.startswith(("-", "+")) else delta, "K")
    resistance = measurement(inputs["total_rsi"])
    if resistance.unit.symbol == "R":
        raise ValueError("Convert R to total RSI before calculating heat flow.")
    rsi = resistance.to(RSI).value
    if not rsi:
        raise ValueError("Expected a positive total RSI.")
    return (
        "heat_flow", area * difference / rsi, "W",
        "Steady outward heat flow = area × (inside − outside in K) / total RSI. "
        "One assembly only. Omits infiltration, thermal bridges, solar and latent loads.",
    )
