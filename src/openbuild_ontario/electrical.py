"""Electrical magnitudes and flat-rate energy cost from supplied values."""

from .trades import amount, calculation


@calculation
def electrical(operation: str, inputs: dict[str, str]):
    if operation == "energy_cost":
        cost = amount(inputs["energy"], "kWh") * amount(inputs["rate"], "CAD/kWh")
        return "cost", cost, "CAD", "Energy × flat rate. Excludes taxes and other charges."
    if operation == "energy":
        energy = amount(inputs["power"], "W") * amount(inputs["time"], "h", positive=True)
        return "energy", energy, "Wh", "Constant real power × elapsed time."

    current = amount(inputs["current"], "A")
    if operation == "voltage_drop":
        if inputs["system"] != "DC":
            raise ValueError("Two-wire drop requires DC.")
        loop = amount(inputs["loop_resistance"], "Ω", positive=True)
        return "drop", current * loop, "V", "DC current × total resistance of both wires together."
    if inputs["system"] not in ("DC", "resistive_AC"):
        raise ValueError("Supply DC or resistive_AC with RMS values.")
    power = amount(inputs["voltage"], "V") * current
    return "power", power, "W", "Voltage × current. DC or purely resistive single-phase AC (RMS)."
