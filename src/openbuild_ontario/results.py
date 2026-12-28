"""Version 1 of the shared JSON contract."""

import json
from typing import TypedDict


class Error(TypedDict):
    code: str
    message: str


class Envelope(TypedDict):
    schema_version: int
    operation: str
    inputs: dict[str, object]
    result: dict[str, object] | None
    units: dict[str, str]
    assumptions: list[str]
    provenance: dict[str, str]
    warnings: list[str]
    error: Error | None


def encode(envelope: Envelope) -> str:
    return json.dumps(envelope, sort_keys=True, allow_nan=False, separators=(",", ":"))


def failure(operation: str, code: str, message: str) -> Envelope:
    # Do not echo unvalidated inputs, which may themselves be invalid JSON.
    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": {},
        "result": None,
        "units": {},
        "assumptions": [],
        "provenance": {},
        "warnings": [],
        "error": {"code": code, "message": message},
    }
