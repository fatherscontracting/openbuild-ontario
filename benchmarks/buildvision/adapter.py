"""One isolated development call. Only the supplied inputs cross into this process."""

from dataclasses import asdict
from decimal import Decimal
from inspect import signature
from operator import call
import json
import sys


def slab(inputs):
    if "ft" in inputs:
        return (*inputs["ft"], inputs["inch"]), ("ft", "ft", "in"), "imperial"
    if "m" in inputs:
        return (*inputs["m"], inputs["cm"]), ("m", "m", "cm"), "metric"
    return inputs["dimensions"], (inputs["units"],) * 3, inputs["units"]


def baseline(inputs, invoke=call):
    from construction_calculators import concrete_slab, flooring, markup

    task = inputs["task"]
    if task == "slab":
        dimensions, _, system = slab(inputs)
        request = concrete_slab.ConcreteSlabInput(*dimensions, units=system)
        if "waste_pct" in inputs:
            # Capability only. Never apply waste to the subject's net value.
            return {"waste_supported": "waste_percent" in signature(type(request)).parameters}
        raw = asdict(invoke(concrete_slab.calculate_concrete_slab, request))
        details = {"net_ft3": raw["volume_cubic_yards"] * 27}
        if "units" in inputs:
            details = "accepted"
    elif task == "laminate":
        if flooring._FLOORING_DEFAULTS["laminate"]["box_coverage"] != inputs["box_ft2"]:
            raise ValueError("unshared laminate coverage")
        request = flooring.FlooringInput(
            *inputs["ft"], *inputs["plank_in"], inputs["waste_pct"], "laminate", "imperial"
        )
        raw = asdict(invoke(flooring.calculate_flooring, request))
        details = {"gross_ft2": raw["total_area_with_waste"], "boxes": raw["boxes_needed"]}
    else:
        if task == "margin":
            request = markup.MarkupFromMarginInput(inputs["cad"], inputs["pct"])
            raw = asdict(invoke(markup.calculate_markup_from_margin, request))
        elif task == "markup":
            request = markup.MarkupFromCostInput(inputs["cad"], inputs["pct"])
            raw = asdict(invoke(markup.calculate_markup, request))
        else:
            raise ValueError("unknown task")
        details = {"price_cad": raw["total_with_markup"]}
    fields = {"slab": ("volume_cubic_yards", "volume_cubic_meters"),
              "laminate": ("total_area_with_waste", "boxes_needed")}
    values = {k: raw[k] for k in fields.get(task, ("total_with_markup",))}
    return observation(asdict(request), raw, "ok", details, values)


def candidate(inputs, invoke=call):
    from openbuild_ontario import run

    task = inputs["task"]
    if task == "slab":
        dimensions, units, _ = slab(inputs)
        operation = "slab"
        request = {name: f"{value} {unit}" for name, value, unit in zip(
            ("length", "width", "thickness"), dimensions, units, strict=True
        )}
        if "waste_pct" in inputs:
            request["waste_percent"] = inputs["waste_pct"]
    elif task == "laminate":
        operation = "flooring"
        length, width = (Decimal(str(n)) for n in inputs["ft"])
        request = {"area": f"{length * width} ft2", "pack_area": f"{inputs['box_ft2']} ft2",
                   "waste_percent": inputs["waste_pct"]}
    elif task in ("markup", "margin"):
        operation = "markup_margin"
        request = {"cost": inputs["cad"], "currency": "CAD", task + "_percent": inputs["pct"]}
    else:
        raise ValueError("unknown task")

    raw = invoke(run, operation, request)
    result, units = raw["result"], raw["units"]
    if raw["error"] is not None:
        error = raw["error"]
        causes = {
            ("invalid_inputs", "Expected an explicit, supported unit."): "units",
            ("invalid_inputs", "Supply margin_percent below 100."): "margin",
        }
        return observation(request, raw, "reject", causes[(error["code"], error["message"])], error)

    values = {}

    def quantity(field, unit):
        if units[field] != unit:
            raise ValueError("unexpected unit")
        values[field] = {"value": result[field], "unit": unit}
        return result[field]

    if task == "slab":
        details = {"net_ft3": quantity("net_ft3", "ft3")}
        if "waste_pct" in inputs:
            gross = Decimal(str(quantity("gross", "m3"))) / Decimal("0.3048") ** 3
            details["gross_ft3"] = float(gross)
        if "units" in inputs:
            details = "accepted"
    elif task == "laminate":
        details = {"gross_ft2": quantity("gross", "ft2"), "boxes": quantity("packs", "1")}
    else:
        details = {"price_cad": float(quantity("price", "CAD"))}
    return observation(request, raw, "ok", details, values)


def observation(request, raw, status, details, values):
    payload = json.dumps(raw, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return {"request": request, "values": values, "response_bytes": len(payload),
            "status": status, "details": details}


if __name__ == "__main__":
    call = {"candidate": candidate, "baseline": baseline}[sys.argv[1]]
    print(json.dumps(call(json.load(sys.stdin)), allow_nan=False))
