"""Independent line client for the installed console script."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sysconfig

import pytest

from openbuild_ontario import __version__, operations, run
from openbuild_ontario.mcp_schemas import SCHEMAS
from openbuild_ontario.mcp_server import MAX_REQUEST, MAX_RESPONSE
from openbuild_ontario.results import encode


REQUIRED = {
    "convert", "slab", "footing", "cylinder", "combined_pour", "bags",
    "wall_area", "drywall", "paint", "tile", "flooring", "trim",
    "board_feet", "member_count", "cut_list", "roof_area",
    "flow", "slope", "pressure", "power", "energy", "energy_cost", "voltage_drop",
    "thermal_resistance", "airflow", "conduction", "insulation",
    "cost_estimate", "markup_margin", "compare_quotes", "snapshot_status",
    "route_project", "area_fee", "lookup", "room_schedule",
}
FIXTURES = Path(__file__).parent / "fixtures"
GROUPS = ("commercial", "concrete", "estimating", "fees", "finishes", "lookup", "materials",
          "references", "routing", "units", "trades", "envelope")
# Missing required fields and wrong JSON types fail before domain dispatch.
SCHEMA_ERRORS = {("concrete", 7), ("estimating", 3), ("fees", 7), ("routing", 5),
                 ("trades", 14)}


def test_reviewed_inventory():
    approved = set(operations(mcp_only=True))
    assert REQUIRED <= approved == SCHEMAS.keys()
    assert approved <= set(operations())
    assert approved.isdisjoint({"fixture", "search_standard", "fetch_data"})


def request(i, method, **params):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params}


def call(i, name, arguments):
    return request(i, "tools/call", name=name, arguments=arguments)


INIT = request(0, "initialize", protocolVersion="2025-11-25", capabilities={},
               clientInfo={"name": "wire-test", "version": "1"})
READY = {"jsonrpc": "2.0", "method": "notifications/initialized"}
LIST = request(1, "tools/list")


@pytest.fixture
def exchange(tmp_path):
    if importlib.util.find_spec("mcp") is None:
        pytest.skip("Install the mcp extra to exercise real stdio.")
    executable = Path(sysconfig.get_path("scripts")) / (
        "openbuild-mcp.exe" if os.name == "nt" else "openbuild-mcp"
    )
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(tmp_path)}
    env.pop("PYTHONPATH", None)

    def send(*messages, guard=None):
        wire = b"".join((m if isinstance(m, bytes) else json.dumps(m).encode()) + b"\n"
                        for m in messages)
        proc = subprocess.run([executable], input=wire, capture_output=True,
                              cwd=tmp_path, env={**env, **(guard or {})}, timeout=20, check=True)
        assert not proc.stderr
        assert not list(tmp_path.iterdir())
        lines = proc.stdout.split(b"\n")
        assert lines.pop() == b""
        assert all(len(line) < MAX_RESPONSE for line in lines)
        replies = list(map(json.loads, lines))
        assert all(r["jsonrpc"] == "2.0" and "id" in r for r in replies)
        return replies

    return send


def test_permits_inaccessible_over_stdio(exchange, io_guard):
    forbidden = ("permit_import", "permit_report", "permit_rows")
    calls = [
        call(2, "permit_import", {}), call(3, "permit_report", {}),
        call(4, "permit_rows", {"path": "private-canary"}),
        call(5, "lookup", {"query": "permit", "path": "private-canary"}),
        call(6, "lookup", {"query": "permit", "fetch": True}),
    ]
    _, listing, *replies = exchange(INIT, READY, LIST, *calls, guard=io_guard)
    assert {tool["name"] for tool in listing["result"]["tools"]}.isdisjoint(forbidden)
    assert "private-canary" not in json.dumps(replies)
    for request, reply in zip(calls, replies, strict=True):
        assert reply["id"] == request["id"] and "result" not in reply
        assert reply["error"]["code"] == -32602


def test_all_tools_over_stdio(exchange):
    from jsonschema import Draft202012Validator

    cases = []
    for group in GROUPS:
        rows = json.loads((FIXTURES / f"{group}.json").read_text(encoding="utf-8"))
        for i, row in enumerate(rows):
            cases.append((row["operation"], row["inputs"], (group, i) in SCHEMA_ERRORS))
        if group == "fees":
            fee = rows[1]["inputs"]
    for city in ("Brampton", "Vaughan", "Markham", "Richmond Hill", "Oakville", "Burlington",
                 "Pickering", "Ajax", "Whitby", "Oshawa"):
        project = {"municipality": city, "as_of": "2026-12-28", "building_use": "commercial"}
        cases.append(("route_project", dict(project, scope=["drainage"]), False))
        cases.append(("lookup", dict(project, query=f"{city} permt"), False))
    # The fixture for invalid footing lacks depth. Also exercise a domain failure.
    cases.append(("footing", {"length": "2 m", "width": "50 cm", "depth": "3 m2"}, False))
    cases.append(("cut_list", {"stock_length": "1 m", "kerf": "1 mm",
                               "pieces": ["0.999 m"] * 100}, False))
    cases.append(("area_fee", dict(fee, event_date=fee["valid_until"]), False))
    calls = [call(i, name, args) for i, (name, args, _) in enumerate(cases, 2)]
    init, listing, *responses = exchange(INIT, READY, LIST, *calls)
    assert init["id"] == 0 and init["result"]["protocolVersion"] == "2025-11-25"
    assert init["result"]["serverInfo"]["version"] == __version__
    assert init["result"]["capabilities"].keys() == {"tools"}
    assert listing["id"] == 1
    tools = listing["result"]["tools"]
    assert [tool["name"] for tool in tools] == operations(mcp_only=True)
    for tool in tools:
        assert tool["annotations"]["readOnlyHint"] is True
        assert tool["annotations"]["openWorldHint"] is False
        assert tool["inputSchema"] == SCHEMAS[tool["name"]][1]
        Draft202012Validator.check_schema(tool["inputSchema"])

    covered = set()
    for i, (case, response) in enumerate(zip(cases, responses, strict=True), 2):
        name, args, rejected = case
        assert response["id"] == i
        api = run(name, args)
        if rejected:
            assert api["error"]["code"] == "invalid_inputs"
            assert response["error"]["code"] == -32602 and "result" not in response
            continue
        error = api["error"] is not None
        assert response["result"] == {
            "structuredContent": api, "isError": error,
            "content": [{"type": "text", "text": encode(api)}],
        }
        covered.add((name, error))
    assert covered == {(name, error) for name in operations(mcp_only=True) for error in (True, False)}
    assert responses[-2]["result"]["structuredContent"]["result"]["stock_count"] == 100
    expired = responses[-1]["result"]["structuredContent"]["result"]
    assert expired["in_interval"] is expired["schedule_eligible"] is False
    assert expired["city_estimate"] is None and expired["generic_amount"] == "120.00"


def test_room_schedule_bounds(exchange):
    # A compact UTF-8 request expands both in escaped JSON and in group rows.
    label = "🔹" * 30
    area = "\u2000" * 124 + "1 m2"
    zones = [
        {"id": f"{label}{i:02}", "use": label + "AB", "area": area,
         "fixed_seats": 10**20, "plumbing_fixtures": 10**20,
         "finish": {"id": f"{label}{i:02}", "pack_area": area, "waste_percent": 10**20}}
        for i in range(20)
    ]
    args = {"zones": zones}
    wire = json.dumps(call(2, "room_schedule", args), ensure_ascii=False).encode()
    assert len(wire) < MAX_REQUEST
    _, response = exchange(INIT, READY, wire)
    api = run("room_schedule", args)
    assert api["result"]["fixed_seats"] == 20 * 10**20
    assert response["result"]["structuredContent"] == api
    assert response["result"]["content"][0]["text"] == encode(api)


def test_session_and_recovery(exchange):
    bad_notice = dict(READY, params={"_meta": "private"})
    replies = exchange(
        LIST, request(2, "initialize"), INIT, bad_notice, LIST, READY, INIT,
        request("bad-ping", "ping", _meta="private"),
        request("ping", "ping"), request(3, "resources/read", uri="file:///private"),
        b"{private", b"\xff", b"[]", b'{"id":1,"id":2}', b'{"n":NaN}', b'{"n":1e999}',
        b" " * MAX_REQUEST + json.dumps(LIST).encode(), LIST,
    )
    assert [r.get("error", {}).get("code") for r in replies] == [
        -32600, -32602, None, -32600, -32600, -32602, None, -32601,
        -32700, -32700, -32600, -32700, -32700, -32700, -32600, None,
    ]
    assert replies[5]["id"] == "bad-ping" and "result" not in replies[5]
    assert replies[6]["id"] == "ping" and replies[6]["result"] == {}
    assert replies[-1]["result"]["tools"]
    assert "private" not in json.dumps(replies)


def test_closed_inputs(exchange):
    zone = {"id": "A", "use": "office", "area": "1 m2"}
    bad = [
        ("room_schedule", {"zones": [zone] * 21}),
        ("room_schedule", {"zones": [dict(zone, use="file:///private")]}),
        ("room_schedule", {"zones": [dict(zone, fixed_seats="3")]}),
        ("room_schedule", {"zones": [dict(zone, factor=1)]}),
        ("room_schedule", {"zones": [dict(zone, finish={"id": "oak", "pack_area": "1 m2",
                                                       "url": "private"})]}),
        ("fixture", {"value": 1}), ("search_standard", {}), ("fetch_data", {}),
        ("private", {}), ("lookup", ["private"]), ("lookup", {"query": "x" * 257}),
        ("lookup", {"query": "permit", "path": "private"}),
        ("lookup", {"query": "permit", "url": "https://private.example"}),
        ("lookup", {"query": "../private"}), ("lookup", {"query": "read /private/data"}),
        ("lookup", {"query": "file:///private"}), ("lookup", {"query": "https://private.example"}),
        ("route_project", {"as_of": "2026-12-28", "scope": [r"C:\private"]}),
        ("combined_pour", {"volumes": ["1 m3"] * 101}),
        ("cut_list", {"stock_length": "8 ft", "kerf": "0 in", "pieces": ["1 ft"] * 101}),
        ("cut_list", {"stock_length": "8 ft", "kerf": "0 in", "pieces": ["1" * 31 + " in"]}),
        ("roof_area", {"projection": "4 m2", "rise": "1 m", "run": "1 m", "pitch": 1}),
        ("flow", {"time": "2 min", "flow": "1 L/s", "path": "private"}),
        ("power", {"system": "DC", "voltage": "12 V", "current": "0" * 127 + " A"}),
        ("insulation", {"area": "2 m2", "pack_area": "1 m2", "openings": ["1 m2"] * 101}),
        ("trim", {"length": "1 m", "waste_percent": 1e30}),
        ("compare_quotes", {"scopes": ["tile"], "a": {"currency": "CAD", "lines": []},
                            "b": {"currency": "CAD", "lines": [{"scope": "tile",
                                  "status": "unknown", "path": "private"}]}}),
    ]
    init, *replies = exchange(INIT, READY, *(call(i, *pair) for i, pair in enumerate(bad, 1)))
    assert "result" in init and len(replies) == len(bad)
    for i, reply in enumerate(replies, 1):
        assert reply["id"] == i and "result" not in reply
        assert reply["error"]["code"] == -32602
    assert "private" not in json.dumps(replies)
