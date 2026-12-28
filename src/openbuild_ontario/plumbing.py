"""Constant flow, measured slope and pressure units."""

from .trades import amount, calculation, conversion


@calculation
def plumbing(operation: str, inputs: dict[str, str]):
    if operation == "pressure":
        return (*conversion(inputs, "Pa"), "Unit conversion only. Pressure reference unchanged.")
    if operation == "slope":
        run = amount(inputs["run"], "m", positive=True)
        fall = amount(inputs["fall"], "m")
        return "slope", 100 * fall / run, "%", "Measured slope = 100 × fall / horizontal run."

    assumption = "Constant flow. Volume = flow × time."
    if "time" not in inputs:
        flow = amount(inputs["flow"], "L/min", positive=True)
        return "time", amount(inputs["volume"], "L") / flow, "min", assumption
    time = amount(inputs["time"], "min", positive=True)
    if "flow" not in inputs:
        return "flow", amount(inputs["volume"], "L") / time, "L/min", assumption
    return "volume", amount(inputs["flow"], "L/min") * time, "L", assumption
