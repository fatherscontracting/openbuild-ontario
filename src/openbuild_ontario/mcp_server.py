"""One local, synchronous MCP session. No listeners or input logging."""

import json
import sys

from . import USE_NOTICE, __version__, operations, run
from .cli import _estimate_float, _unique_object
from .mcp_schemas import SCHEMAS
from .results import Envelope, encode, failure


MAX_REQUEST = 64 * 1024
MAX_RESPONSE = 512 * 1024
PROTOCOL = "2025-11-25"


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _call(name, arguments) -> Envelope:
    envelope = run(name, arguments)
    # Leave room for both structured data and the escaped text representation.
    if len(encode(envelope)) > MAX_RESPONSE // 4:
        return failure(name, "invalid_result", "Tool result exceeds the local limit.")
    return envelope


class Session:
    def __init__(self):
        from jsonschema import Draft202012Validator
        from mcp import types

        self.state = "new"
        self.tools = []
        self.validators = {}
        for name in operations(mcp_only=True):
            description, schema = SCHEMAS[name]
            self.tools.append(types.Tool(
                name=name, description=description, inputSchema=schema,
                annotations=types.ToolAnnotations(
                    readOnlyHint=True, destructiveHint=False, openWorldHint=False,
                ),
            ))
            self.validators[name] = Draft202012Validator(schema)

    def handle(self, message):
        from mcp import types

        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _error(None, types.INVALID_REQUEST, "Invalid request.")
        method = message.get("method")
        request_id = message.get("id")
        if (not isinstance(method, str) or message.keys() - {"jsonrpc", "id", "method", "params"}
                or ("id" in message and type(request_id) not in (int, str))):
            return _error(None, types.INVALID_REQUEST, "Invalid request.")
        params = message.get("params", {})
        if "id" not in message:
            if (method == "notifications/initialized" and self.state == "initializing"
                    and isinstance(params, dict)):
                try:
                    types.InitializedNotification.model_validate(message, strict=True)
                except ValueError:
                    return None
                self.state = "ready"
            return None

        invalid = _error(request_id, types.INVALID_PARAMS, "Invalid parameters.")
        if not isinstance(params, dict):
            return invalid
        try:
            if method == "initialize" and self.state == "new":
                if not isinstance(params.get("protocolVersion"), str):
                    return invalid
                types.InitializeRequest.model_validate(message, strict=True)
                # Offer just the revision exercised with the external client.
                result = types.InitializeResult(
                    protocolVersion=PROTOCOL,
                    instructions=USE_NOTICE,
                    capabilities=types.ServerCapabilities(tools=types.ToolsCapability()),
                    serverInfo=types.Implementation(name="openbuild-ontario", version=__version__),
                )
                self.state = "initializing"
            elif method == "ping":
                types.PingRequest.model_validate(message, strict=True)
                result = types.EmptyResult()
            elif self.state != "ready" or method == "initialize":
                return _error(request_id, types.INVALID_REQUEST, "Invalid session state.")
            elif method == "tools/list":
                if params.keys() - {"_meta"}:
                    return invalid
                types.ListToolsRequest.model_validate(message, strict=True)
                result = types.ListToolsResult(tools=self.tools)
            elif method == "tools/call":
                if params.keys() - {"name", "arguments", "_meta"}:
                    return invalid
                call = types.CallToolRequest.model_validate(message, strict=True).params
                validator = self.validators.get(call.name)
                if validator is None or not validator.is_valid(call.arguments):
                    return invalid
                envelope = _call(call.name, call.arguments)
                result = types.CallToolResult(
                    content=[types.TextContent(type="text", text=encode(envelope))],
                    structuredContent=envelope, isError=envelope["error"] is not None,
                )
            else:
                return _error(request_id, types.METHOD_NOT_FOUND, "Unknown method.")
        except ValueError:
            return invalid
        return {"jsonrpc": "2.0", "id": request_id,
                "result": result.model_dump(by_alias=True, exclude_none=True)}


def _respond(session, line):
    try:
        message = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_float=_estimate_float)
        # Reject non-finite constants and unpaired surrogates before SDK validation.
        json.dumps(message, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError):
        return _error(None, -32700, "Invalid JSON.")
    return session.handle(message)


def main() -> int:
    try:
        session = Session()
    except ModuleNotFoundError as exc:
        if exc.name not in ("mcp", "jsonschema"):
            raise
        print("Install openbuild-ontario[mcp] to use openbuild-mcp.", file=sys.stderr)
        return 1

    # Bound reads before decoding. Drain an overlong line without treating its
    # suffix as another request. Never print SDK or parsing errors with inputs.
    stream = sys.stdin.buffer
    while line := stream.readline(MAX_REQUEST + 1):
        if len(line) > MAX_REQUEST:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_REQUEST + 1)
            reply = _error(None, -32600, "Request too large.")
        else:
            reply = _respond(session, line)
        if reply is None:
            continue
        wire = json.dumps(reply, allow_nan=False, separators=(",", ":"))
        if len(wire) + 1 > MAX_RESPONSE:
            wire = json.dumps(_error(reply["id"], -32603, "Response too large."))
        sys.stdout.buffer.write(wire.encode("ascii") + b"\n")
        sys.stdout.buffer.flush()
    return 0
