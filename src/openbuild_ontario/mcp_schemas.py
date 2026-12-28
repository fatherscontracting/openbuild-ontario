"""Closed input shapes for reviewed operations. Domain rules stay in run()."""

from .commercial import MAX_LABEL, MAX_ZONES
from .trades import FIELDS


def _object(required, **optional):
    return {
        "type": "object", "properties": {**required, **optional},
        "required": list(required), "additionalProperties": False,
    }


def _array(items, limit=100):
    return {"type": "array", "items": items, "maxItems": limit}


def _text(limit=64):
    return {"type": "string", "maxLength": limit}


# Free-form labels and queries must not become file or URL requests. Allow
# numeric references such as O. Reg. 332/12. No tool resolves input locators.
_LABEL = {
    **_text(),
    "not": {"pattern": r"\\|(^|[^0-9])/|/([^0-9]|$)|:|[a-zA-Z0-9_-]\.[a-zA-Z]{2,}\b"},
}
_MEASURE = {**_text(128), "description": "Measurement with explicit unit, e.g. 4 ft or 5 m2."}
_CUT = {**_text(32), "description": "Length with explicit unit, e.g. 3/8 in."}
_NUMBER = {"type": "number", "minimum": -1e20, "maximum": 1e20}
_DECIMAL = {"anyOf": [_NUMBER, _text(32)], "description": "Use a decimal string for exact values."}
_DATE = {**_text(10), "description": "Calendar date YYYY-MM-DD."}
_PROJECT = {"municipality": _LABEL, "building_use": _LABEL, "event_date": _DATE}
_ORDER = {"purchase_step": _MEASURE, "bag_yield": _MEASURE}
_LINE = _object(
    {"scope": _text(), "status": _text(16)}, amount=_DECIMAL, plug=_DECIMAL,
)
_BID = _object({"currency": _text(3), "lines": _array(_LINE)})
_ROOM_LABEL = {**_LABEL, "maxLength": MAX_LABEL}
_ZONE = _object(
    {"id": _ROOM_LABEL, "use": _ROOM_LABEL, "area": _MEASURE},
    fixed_seats=_NUMBER, plumbing_fixtures=_NUMBER,
    finish=_object({"id": _ROOM_LABEL, "pack_area": _MEASURE}, waste_percent=_NUMBER),
)


def _estimate(*fields, **options):
    return _object(dict.fromkeys(fields, _MEASURE), waste_percent=_NUMBER, **options)


def _surface(*fields):
    return _estimate("area", *fields, openings=_array(_MEASURE))


# All scalar trade inputs are bounded strings. An explicit design request
# always refuses, even if accompanied by a valid set of measurements.
def _trade(operation):
    fields = dict.fromkeys(FIELDS[operation], _text(128))
    if operation == "flow":
        return _object({}, **fields, request=_text(128))
    return _object(fields, request=_text(128))


# Descriptions and schemas do not grant access. Only the registry can do so.
SCHEMAS = {
    "convert": ("Convert compatible units.", _object({"measurement": _MEASURE, "to": _text(128)})),
    "slab": ("Estimate rectangular slab volume.",
             _estimate("length", "width", "thickness", **_ORDER)),
    "footing": ("Estimate rectangular footing volume. No sizing.",
                _estimate("length", "width", "depth", **_ORDER)),
    "cylinder": ("Estimate solid volume using either radius or diameter.",
                 _estimate("height", radius=_MEASURE, diameter=_MEASURE, **_ORDER)),
    "combined_pour": ("Combine net volumes before rounding.",
                      _object({"volumes": _array(_MEASURE)}, waste_percent=_NUMBER, **_ORDER)),
    "bags": ("Round up using supplied yield.", _estimate("volume", "bag_yield")),
    "wall_area": ("Subtract opening areas.", _surface()),
    "drywall": ("Estimate sheets after openings.", _surface("sheet_area")),
    "paint": ("Estimate litres using coverage area per litre.",
              _object({"area": _MEASURE, "coverage_per_litre": _MEASURE,
                       "coats": {**_NUMBER, "type": "integer"}},
                      openings=_array(_MEASURE), can_size=_MEASURE, waste_percent=_NUMBER)),
    "tile": ("Estimate tile packs.", _surface("pack_area")),
    "flooring": ("Estimate flooring packs.", _surface("pack_area")),
    "room_schedule": (
        "Inventory zone areas, positive whole fixed seats and nonnegative whole plumbing "
        "fixture counts. Group full-zone finish orders. No regulatory decisions.",
        _object({"zones": _array(_ZONE, MAX_ZONES)}, request=_text(128)),
    ),
    "trim": ("Estimate trim length and optional pieces.",
             _estimate("length", piece_length=_MEASURE)),
    "board_feet": (
        "Calculate board feet for one board from actual lengths.",
        _object({"thickness": _MEASURE, "width": _MEASURE, "length": _MEASURE}),
    ),
    "member_count": (
        "Count positions including both ends using supplied spacing. No sizing.",
        _object({"span": _MEASURE, "spacing": _MEASURE}),
    ),
    "cut_list": (
        "Allocate repeated lengths to identical stock, longest first. Supply kerf per cut.",
        _object({"stock_length": _CUT, "kerf": _CUT, "pieces": _array(_CUT)}),
    ),
    "roof_area": (
        "Apply rise and run lengths to horizontal projection plus optional overhang area.",
        _object({"projection": _MEASURE, "rise": _MEASURE, "run": _MEASURE}, overhang=_MEASURE),
    ),
    "cost_estimate": (
        "Apply contingency to labour, allowance or subtotal. Supply hours in h.",
        _object({"currency": _text(3), "hours": _MEASURE, "hourly_rate": _DECIMAL,
                 "allowance": _DECIMAL, "contingency_base": _text(),
                 "contingency_percent": _DECIMAL}),
    ),
    "markup_margin": (
        "Price a cost using either markup_percent or margin_percent.",
        _object({"currency": _text(3), "cost": _DECIMAL},
                markup_percent=_DECIMAL, margin_percent=_DECIMAL),
    ),
    "compare_quotes": (
        "Compare included and allowance amounts, excluded plugs and unknown gaps by scope.",
        _object({"scopes": _array(_text()), "a": _BID, "b": _BID}),
    ),
    "snapshot_status": (
        "Check dated Ontario source gaps and refusals offline.",
        _object({"as_of": _DATE}, event_date=_DATE, source_id=_LABEL),
    ),
    "route_project": (
        "Find municipal questions and public contacts. No permit decision.",
        _object({"as_of": _DATE}, scope=_array(_LABEL, 32), **_PROJECT),
    ),
    "area_fee": (
        "Generic supplied or synthetic area_rate arithmetic in CAD/m2 using half_up_cent. "
        "No official fee.",
        _object({"as_of": _DATE, "line_id": _text(), "rate": _DECIMAL, "rate_unit": _text(),
                 "area": _MEASURE, "minimum_cad": _DECIMAL, "valid_from": _DATE,
                 "valid_until": _DATE, "rounding": _text(), "label": _text(),
                 "exceptions": {"type": "boolean"}}, **_PROJECT),
    ),
    "lookup": (
        "Find dated public authority links and questions offline. No approval or standards text.",
        _object({"query": {**_LABEL, "maxLength": 256}}, as_of=_DATE, **_PROJECT),
    ),
}

for _name, _description in {
    "flow": "Supply two of flow (L/min), volume (L) and time (min) to find the third.",
    "slope": "Calculate measured fall as a percentage of horizontal run. No sizing.",
    "pressure": "Convert Pa, kPa or psi. No pressure recommendations.",
    "power": "Multiply V by A for system DC or resistive_AC (single-phase RMS).",
    "energy": "Multiply constant real power (W) by time (h).",
    "energy_cost": "Apply a flat CAD/kWh rate to energy (Wh or kWh).",
    "voltage_drop": "Supply system DC, current (A) and total two-wire loop resistance (ohm).",
    "thermal_resistance": "Convert R (IT) and RSI (m²·K/W).",
    "airflow": "Convert L/min, L/s, m3/s, m3/h or ft3/min. No ventilation design.",
    "conduction": "Supply area, signed inside minus outside delta (K) and total RSI. One assembly.",
}.items():
    SCHEMAS[_name] = (_description, _trade(_name))

SCHEMAS["insulation"] = (
    "Estimate packs from supplied area and pack area. No required insulation.",
    _estimate("area", "pack_area", openings=_array(_MEASURE), request=_text(128)),
)
