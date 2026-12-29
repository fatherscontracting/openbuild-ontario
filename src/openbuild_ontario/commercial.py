"""Room inventory and caller-specified floor finish orders."""

from dataclasses import dataclass
from fractions import Fraction

from .estimates import estimate, estimate_number, positive
from .results import Envelope, failure
from .units import DimensionError, UNITS


MAX_ZONES = 20
MAX_LABEL = 32
_AREA = UNITS["m2"]
_COUNTS = ("fixed_seats", "plumbing_fixtures")
_ALLOWED = {"id", "use", "area", *_COUNTS, "finish"}


def _label(value: object) -> str:
    if (not isinstance(value, str) or not 1 <= len(value) <= MAX_LABEL
            or value != value.strip() or not value.isprintable()):
        raise ValueError(f"Supply a nonblank, trimmed label of up to {MAX_LABEL} printable characters.")
    return value


def _count(zone: dict, field: str) -> int | None:
    if field not in zone:
        return None
    value = zone[field]
    minimum = 1 if field == "fixed_seats" else 0
    if type(value) is not int or not minimum <= value <= 10**20:
        raise ValueError(f"Expected an integer from {minimum} to 10^20 for {field}.")
    return value


@dataclass(frozen=True, order=True)
class _Finish:
    id: str
    pack_area: Fraction
    waste_percent: int | float

    @classmethod
    def parse(cls, item: object) -> "_Finish":
        if (not isinstance(item, dict)
                or not {"id", "pack_area"} <= item.keys() <= {"id", "pack_area", "waste_percent"}):
            raise ValueError("Supply finish id, pack_area and optional waste_percent.")
        waste = item.get("waste_percent", 0)
        if type(waste) not in (int, float) or not 0 <= waste <= 10**20:
            raise ValueError("Expected a numeric waste_percent from 0 to 10^20.")
        # Equivalent 10 and 10.0 must give identical group keys and output
        # regardless of input order. Match estimate's JSON decimal arithmetic.
        if isinstance(waste, float) and waste.is_integer():
            waste = int(Fraction(str(waste)))
        return cls(_label(item["id"]), positive(item["pack_area"]).to(_AREA).value, waste)

    def order(self, area: Fraction) -> dict:
        # Use the same allowance and ceiling as flooring, before serializing areas.
        quantities = estimate("flooring", {"waste_percent": self.waste_percent}, area,
                              _AREA, [], increment=self.pack_area, count_name="packs")
        return {"id": self.id, "pack_area": estimate_number(self.pack_area),
                "waste_percent": self.waste_percent, **quantities["result"]}


def _schedule(zones: object) -> dict:
    if not isinstance(zones, list) or not 1 <= len(zones) <= MAX_ZONES:
        raise ValueError(f"Supply 1 to {MAX_ZONES} zones.")
    rooms = {}
    groups: dict[_Finish, Fraction] = {}
    total = Fraction()
    for zone in zones:
        if not isinstance(zone, dict) or not {"id", "use"} <= zone.keys() <= _ALLOWED:
            raise ValueError("Supply id, use and area with only optional counts and finish.")
        key = _label(zone["id"])
        if key in rooms:
            raise ValueError("Zone IDs must be unique.")
        if "area" not in zone or (isinstance(zone["area"], str) and not zone["area"].strip()):
            raise ValueError("Enter a positive measured area with units (m2 or ft2) for each zone, "
                             "even when reporting seats.")
        area = positive(zone["area"]).to(_AREA).value
        total += area
        room = {"id": key, "use": _label(zone["use"]), "area": estimate_number(area),
                **{field: _count(zone, field) for field in _COUNTS}}
        if "finish" in zone:
            finish = _Finish.parse(zone["finish"])
            room["finish"] = finish.order(area)
            groups[finish] = groups.get(finish, Fraction()) + area
        rooms[key] = room

    result = {
        "zones": [rooms[key] for key in sorted(rooms)],
        "total_area": estimate_number(total),
        "finish_groups": [finish.order(groups[finish]) for finish in sorted(groups)],
    }
    for field in _COUNTS:
        counts = [room[field] for room in rooms.values()]
        result[field] = None if None in counts else sum(counts)
    return result


def room_schedule(operation: str, inputs: dict[str, object]) -> Envelope:
    if "request" in inputs:
        return failure(operation, "invalid_inputs", "Refused: unsupported_design. "
                       "Offer separate area and seat inventories and ask for use review.")
    if inputs.keys() != {"zones"}:
        return failure(operation, "invalid_inputs", "Expected only a zones list.")
    try:
        result = _schedule(inputs["zones"])
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except ValueError as exc:
        return failure(operation, "invalid_inputs", str(exc))

    return {
        "schema_version": 1, "operation": operation, "inputs": inputs, "result": result,
        "units": {"area": "m2", "total_area": "m2", "fixed_seats": "1",
                  "plumbing_fixtures": "1", "pack_area": "m2", "waste_percent": "%",
                  "net": "m2", "allowance": "m2", "gross": "m2", "packs": "1", "purchase": "m2"},
        "assumptions": [
            "Inventory only. Have each reported use reviewed. Missing counts prevent totals.",
            "Finish covers the full zone. Group by finish ID, pack area and waste percent. "
            "Round up once per group. Zone orders show separate purchases.",
        ],
        "provenance": {"source": operation, "version": "1"}, "warnings": [], "error": None,
    }
