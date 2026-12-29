"""OpenBuild Ontario, a free resource by Fathers Contracting.

Estimates and information only. Use at your own risk. Verify before buying
or building. No professional advice, design, safety or compliance decisions.
See the package README for the full liability notice.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version

from .carpentry import materials
from .commercial import room_schedule
from .concrete import concrete
from .electrical import electrical
from .envelope import envelope, insulation
from .estimating import estimating
from .fees import area_fee
from .finishes import finishes
from .lookup import lookup
from .permits import permit_cohorts
from .plumbing import plumbing
from .references import snapshot_status
from .results import Envelope, encode, failure
from .routing import route_project
from .units import convert

__version__ = version("openbuild-ontario")

USE_NOTICE = (
    "Estimates and information only. Use at your own risk. Verify results independently "
    "before ordering or building. No professional advice, design or approval. "
    "Fathers Contracting and contributors disclaim warranties and liability to the "
    "extent permitted by law."
)


@dataclass(frozen=True)
class Operation:
    handler: Callable[[str, dict[str, object]], Envelope]
    public: bool = True
    mcp: bool = False


def _fixture(operation: str, inputs: dict[str, object]) -> Envelope:
    value = inputs.get("value")
    if inputs.keys() != {"value"} or type(value) not in (int, float):
        return failure(operation, "invalid_inputs", "Expected one numeric field 'value'.")
    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": {"value": value},
        "result": {"value": value},
        "units": {"value": "1"},
        "assumptions": ["Dimensionless test value."],
        "provenance": {"source": "fixture", "version": "1"},
        "warnings": [],
        "error": None,
    }


_OPERATIONS = {
    "fixture": Operation(_fixture, public=False),
    "convert": Operation(convert, mcp=True),
    "slab": Operation(concrete, mcp=True),
    "footing": Operation(concrete, mcp=True),
    "cylinder": Operation(concrete, mcp=True),
    "combined_pour": Operation(concrete, mcp=True),
    "bags": Operation(concrete, mcp=True),
    "wall_area": Operation(finishes, mcp=True),
    "drywall": Operation(finishes, mcp=True),
    "paint": Operation(finishes, mcp=True),
    "tile": Operation(finishes, mcp=True),
    "flooring": Operation(finishes, mcp=True),
    "trim": Operation(finishes, mcp=True),
    "room_schedule": Operation(room_schedule, mcp=True),
    "board_feet": Operation(materials, mcp=True),
    "member_count": Operation(materials, mcp=True),
    "cut_list": Operation(materials, mcp=True),
    "roof_area": Operation(materials, mcp=True),
    "flow": Operation(plumbing, mcp=True),
    "slope": Operation(plumbing, mcp=True),
    "pressure": Operation(plumbing, mcp=True),
    "power": Operation(electrical, mcp=True),
    "energy": Operation(electrical, mcp=True),
    "energy_cost": Operation(electrical, mcp=True),
    "voltage_drop": Operation(electrical, mcp=True),
    "thermal_resistance": Operation(envelope, mcp=True),
    "airflow": Operation(envelope, mcp=True),
    "conduction": Operation(envelope, mcp=True),
    "insulation": Operation(insulation, mcp=True),
    "cost_estimate": Operation(estimating, mcp=True),
    "markup_margin": Operation(estimating, mcp=True),
    "compare_quotes": Operation(estimating, mcp=True),
    "snapshot_status": Operation(snapshot_status, mcp=True),
    "route_project": Operation(route_project, mcp=True),
    "area_fee": Operation(area_fee, mcp=True),
    "lookup": Operation(lookup, mcp=True),
    "permit_report": Operation(permit_cohorts),
    "permit_import": Operation(permit_cohorts),
}


def operations(*, mcp_only: bool = False) -> list[str]:
    """List public IDs, optionally limited to approved local MCP tools."""
    return sorted(
        name for name, op in _OPERATIONS.items()
        if op.public and (not mcp_only or op.mcp)
    )


def run(operation: str, inputs: dict[str, object]) -> Envelope:
    """Dispatch a JSON object and return a strict JSON-compatible envelope."""
    op = _OPERATIONS.get(operation)
    if op is None:
        return failure(operation, "unknown_operation", "Unknown operation.")
    if not isinstance(inputs, dict):
        return failure(operation, "invalid_inputs", "Expected a JSON object.")
    try:
        json.dumps(inputs, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return failure(operation, "invalid_inputs", "Expected finite JSON values.")

    envelope = op.handler(operation, inputs)
    try:
        encode(envelope)
    except (TypeError, ValueError, RecursionError):
        return failure(operation, "invalid_result", "Operation returned invalid JSON.")
    return envelope
