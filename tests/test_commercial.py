"""Room inventory, separate and grouped purchases, and the held design gate."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.results import encode


HERE = Path(__file__).parent
CASES = json.loads((HERE / "fixtures/commercial.json").read_text(encoding="utf-8"))
OP = "room_schedule"
ZONE = {"id": "A", "use": "office", "area": "10 m2"}


def check_result(actual, expected, tolerance):
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for key, value in expected.items():
            check_result(actual[key], value, tolerance)
    elif isinstance(expected, list):
        for item, value in zip(actual, expected, strict=True):
            check_result(item, value, tolerance)
    elif isinstance(expected, float):
        assert actual == pytest.approx(expected, abs=tolerance, rel=0)
    else:
        assert type(actual) is type(expected) and actual == expected


@pytest.mark.parametrize("case", CASES)
def test_schedule(case, installed_cli, tmp_path):
    assert case["operation"] == OP and OP in operations() and OP in operations(mcp_only=True)
    inputs = case["inputs"]
    invalid = "error" in case
    api = run(OP, inputs)
    assert run(OP, inputs) == api
    assert api["schema_version"] == 1 and api["operation"] == OP
    assert api["warnings"] == [] and api["units"] == case["units"]
    if invalid:
        assert api["error"]["code"] == case["error"] and api["error"]["message"]
        assert api["result"] is None and api["assumptions"] == []
        assert api["inputs"] == api["provenance"] == {}
    else:
        assert api["inputs"] == inputs and api["error"] is None
        assert api["provenance"] == {"source": OP, "version": "1"}
        assert "Inventory only" in api["assumptions"][0]
        assert "Round up once per group" in api["assumptions"][1]
        check_result(api["result"], case["expected"], case["tolerance"])
    reverse = dict(inputs, zones=inputs["zones"][::-1])
    assert encode(run(OP, reverse)) == encode({**api, "inputs": {} if invalid else reverse})

    args = (OP, "--inputs", json.dumps(inputs))
    named = [OP]
    for zone in inputs["zones"]:
        named.extend(["--zone", json.dumps(zone)])
    if "request" in inputs:
        named.extend(["--request", inputs["request"]])
    for options in (args, args, named):
        cli = installed_cli(*options, "--json")
        assert cli.returncode == int(invalid) and cli.stderr == ""
        assert cli.stdout == encode(api) + "\n" and json.loads(cli.stdout) == api
    display = installed_cli(*args)
    assert display.returncode == int(invalid) and not list(tmp_path.iterdir())
    if invalid:
        assert display.stdout == ""
        assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
    else:
        assert display.stderr == "" and "occupant" not in display.stdout.lower()
        expected = case["expected"]
        assert display.stdout.startswith("\n".join(api["assumptions"]) + "\n")
        assert f"Total: {expected['total_area']} m2 |" in display.stdout
        for row in expected["zones"]:
            assert f"{row['id']} ({row['use']}): {row['area']} m2 |" in display.stdout
        if expected["fixed_seats"] == 4:
            assert "fixed seats: 1 | plumbing fixtures: 0" in display.stdout
            assert "Total: 25 m2 | fixed seats: 4 | plumbing fixtures: unknown" in display.stdout
            assert display.stdout.count("2 packs of 9 m2 | buy 18 m2") == 2
            assert display.stdout.endswith(
                "Group order: oak | 25 m2 + 0 m2 (0% waste) = 25 m2 | 3 packs of 9 m2 | buy 27 m2\n"
            )


def test_held_design(installed_cli):
    gates = json.loads((HERE.parent / "data/regulated-gates.json").read_text(encoding="utf-8"))
    intent, = [item for item in gates["refusal_fixtures"] if item["issue"] == 12]
    assert intent["id"] == "commercial-load-01"
    assert gates["gates"][intent["gate"]]["decision"] == "hold"
    request, raw = intent["request"], intent["inputs"]
    assert raw["municipality"] == "Toronto"  # No jurisdiction input for arithmetic.
    assert request not in operations() and request not in operations(mcp_only=True)
    assert request not in installed_cli("--help").stdout
    assert run(request, raw)["error"]["code"] == "unknown_operation"
    zones = []
    for row in raw["zones"]:
        zone = row.copy()
        zone["area"] = f"{zone.pop('area_m2')} m2"
        zones.append(zone)
    inventory = {"zones": zones}
    design = dict(inventory, request=request)
    # Both cases must also travel through the installed MCP replay.
    for inputs in (inventory, design):
        assert any(row["inputs"] == inputs for row in CASES)
    result = run(OP, inventory)["result"]
    assert result["total_area"] == 25 and result["fixed_seats"] is None
    assert [(z["id"], z["fixed_seats"]) for z in result["zones"]] == [("A", None), ("B", 3)]
    api = run(OP, design)
    assert api["error"] == {
        "code": "invalid_inputs",
        "message": f"Refused: {intent['expected_refusal']}. {intent['fallback']}",
    }
    assert api["inputs"] == {} and api["result"] is None
    display = installed_cli(OP, "--inputs", json.dumps(design))
    assert display.returncode == 1 and display.stdout == ""
    for output in (encode(api), display.stderr):
        assert intent["fallback"] in output and intent["expected_refusal"] in output
        for withheld in intent["withheld"]:
            assert withheld not in output.lower().replace("_", " ")
            assert withheld not in json.dumps(result).replace("_", " ")


@pytest.mark.parametrize("field", ["fixed_seats", "plumbing_fixtures"])
@pytest.mark.parametrize("value", [None, True, "1", -1, 2.0, 2.5, 10**20 + 1,
                                   float("inf"), float("-inf"), float("nan")])
def test_strict_counts(field, value, installed_cli):
    inputs = {"zones": [ZONE, dict(ZONE, id="B", **{field: value})]}
    api = run(OP, inputs)
    assert api["result"] is None and api["error"]["code"] == "invalid_inputs"
    cli = installed_cli(OP, "--inputs", json.dumps(inputs), "--json")
    assert cli.returncode == 1 and cli.stderr == "" and cli.stdout == encode(api) + "\n"


@pytest.mark.parametrize("change", [
    {"id": ""}, {"id": " B"}, {"id": 3}, {"id": "x" * 33}, {"use": " "}, {"use": None},
    {"use": "a\nb"}, {"area": 1}, {"area": "0 m2"}, {"area": "-1 m2"}, {"area": "1"},
    {"factor": 1}, {"fixed_seats": 0}, {"finish": None}, {"finish": {"id": "oak"}},
    {"finish": {"id": "", "pack_area": "1 m2"}}, {"finish": {"id": "oak", "pack_area": "0 m2"}},
    {"finish": {"id": "oak", "pack_area": "1 m2", "waste_percent": -1}},
    {"finish": {"id": "oak", "pack_area": "1 m2", "waste_percent": True}},
    {"finish": {"id": "oak", "pack_area": "1 m2", "extra": True}},
])
def test_invalid_row(change):
    api = run(OP, {"zones": [ZONE, {**ZONE, "id": "B", **change}]})
    assert api["result"] is None and api["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("seats", [1, 2.5])
def test_seats_without_area(seats, installed_cli):
    zone = {"id": "A", "use": "seating", "fixed_seats": seats}
    for incomplete in (zone, dict(zone, area=" ")):
        api = run(OP, {"zones": [incomplete]})
        assert api["result"] is None and api["error"]["code"] == "invalid_inputs"
        assert "positive measured area with units" in api["error"]["message"]
        command = installed_cli(OP, "--zone", json.dumps(incomplete), "--json")
        assert command.returncode == 1 and command.stdout == encode(api) + "\n"
    measured = run(OP, {"zones": [dict(zone, area="10 m2")]})
    if seats == 1:
        assert measured["result"]["fixed_seats"] == 1
    else:
        assert "fixed_seats" in measured["error"]["message"]


def test_required_fields_and_bounds():
    zones = [dict(ZONE, id=str(i)) for i in range(21)]
    assert run(OP, {"zones": zones[:20]})["result"]["total_area"] == 200
    for inputs in [{}, {"zones": zones, "other": 1}, {"zones": [ZONE], "factor": 1},
                   *({"zones": value} for value in (zones, [], None, {}, [1], [{}]))]:
        assert run(OP, inputs)["error"]["code"] == "invalid_inputs"
    for key in ZONE:
        incomplete = ZONE.copy()
        del incomplete[key]
        assert run(OP, {"zones": [incomplete]})["error"]["code"] == "invalid_inputs"
    wrong = dict(ZONE, finish={"id": "oak", "pack_area": "1 m"})
    assert run(OP, {"zones": [wrong]})["error"]["code"] == "dimension_mismatch"


def test_exact_grouping():
    oak = {"id": "oak", "pack_area": "1 m2"}
    finishes = [oak, oak, dict(oak, id="pine"), dict(oak, pack_area="2 m2"),
                dict(oak, waste_percent=10), None]
    zones = [dict(ZONE, id=str(i), area="1/2 m2", finish=item)
             for i, item in enumerate(finishes)]
    del zones[-1]["finish"]
    result = run(OP, {"zones": zones})["result"]
    groups = result["finish_groups"]
    assert result["total_area"] == 3
    assert [(g["id"], g["pack_area"], g["waste_percent"], g["net"], g["packs"])
            for g in groups] == [("oak", 1, 0, 1, 1), ("oak", 1, 10, 0.5, 1),
                                 ("oak", 2, 0, 0.5, 1), ("pine", 1, 0, 0.5, 1)]
    # The first room's serialized area alone would lose the excess.
    zones[0]["area"] = "0.50000000000000000001 m2"
    order, = run(OP, {"zones": zones[:2]})["result"]["finish_groups"]
    assert order["packs"] == 2 and order["purchase"] == 2


def test_cli_closed_options(installed_cli):
    zone = json.dumps(ZONE)
    for args in [("--zone", zone, "--inputs", "{}"), ("--zone", zone, "--area", "1 m2"),
                 ("--zone", zone, "--request", "a", "--request", "b")]:
        cli = installed_cli(OP, *args, "--json")
        assert cli.returncode == 1 and json.loads(cli.stdout)["error"]["code"] == "invalid_arguments"
    for raw in ['{"id":"X",' + zone[1:], zone[:-1] + ',"fixed_seats":2.00000000000000001}']:
        cli = installed_cli(OP, "--zone", raw, "--json")
        assert cli.returncode == 1 and json.loads(cli.stdout)["error"]["code"] == "invalid_inputs"
