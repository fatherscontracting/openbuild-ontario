"""Offline operation registry and Python entry point."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version

from .concrete import concrete
from .estimating import estimating
from .fees import area_fee
from .finishes import finishes
from .lookup import lookup
from .references import snapshot_status
from .results import Envelope, encode, failure
from .routing import route_project
from .units import convert

__version__ = version("openbuild-ontario")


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
    "convert": Operation(convert),
    "slab": Operation(concrete),
    "footing": Operation(concrete),
    "cylinder": Operation(concrete),
    "combined_pour": Operation(concrete),
    "bags": Operation(concrete),
    "wall_area": Operation(finishes),
    "drywall": Operation(finishes),
    "paint": Operation(finishes),
    "tile": Operation(finishes),
    "flooring": Operation(finishes),
    "trim": Operation(finishes),
    "cost_estimate": Operation(estimating),
    "markup_margin": Operation(estimating),
    "compare_quotes": Operation(estimating),
    "snapshot_status": Operation(snapshot_status),
    "route_project": Operation(route_project),
    "area_fee": Operation(area_fee),
    "lookup": Operation(lookup),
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
