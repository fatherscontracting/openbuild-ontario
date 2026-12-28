"""Shared material examples and independent stock accounting."""

from collections import Counter
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.results import encode
from openbuild_ontario.units import UNITS, parse_measurement


CASES = json.loads((Path(__file__).parent / "fixtures/materials.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES)
def test_materials(case, installed_cli, tmp_path):
    op, inputs = case["operation"], case["inputs"]
    assert op in operations() and op in operations(mcp_only=True)
    api = run(op, inputs)
    assert run(op, inputs) == api
    assert api["schema_version"] == 1 and api["operation"] == op
    assert api["units"] == case["units"] and api["warnings"] == []
    invalid = "error" in case
    if invalid:
        assert api["error"]["code"] == case["error"] and api["error"]["message"]
        assert api["result"] is None and api["assumptions"] == []
        assert api["inputs"] == api["provenance"] == {}
    else:
        assert api["error"] is None and api["inputs"] == inputs
        assert api["provenance"] == {"source": op, "version": "1"}
        assert api["assumptions"]
        expected = case["expected"]
        if case["tolerance"]:
            assert api["result"] == pytest.approx(expected, abs=case["tolerance"], rel=0)
        else:
            assert api["result"] == expected
        for count in ("positions", "stock_count"):
            if count in expected:
                assert type(api["result"][count]) is int
                assert api["result"][count] == expected[count]

    args = (op, "--inputs", json.dumps(inputs))
    for _ in range(2):
        cli = installed_cli(*args, "--json")
        assert cli.returncode == int(invalid) and cli.stderr == ""
        assert cli.stdout == encode(api) + "\n" and json.loads(cli.stdout) == api
    display = installed_cli(*args)
    assert display.returncode == int(invalid)
    assert not list(tmp_path.iterdir())
    if invalid:
        assert display.stdout == ""
        assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
        return
    assert display.stderr == ""
    if op == "cut_list":
        check_stock(inputs, api)
        lines = [f"stock_count: {expected['stock_count']}"]
        for i, row in enumerate(expected["boards"], 1):
            lines.append(f"Board {i} ({case['units']['boards']}): pieces {', '.join(row['pieces'])}"
                         f" | kerf loss {row['kerf_loss']} | offcut {row['offcut']}")
    else:
        lines = []
        for key, value in expected.items():
            unit = case["units"][key]
            # Formatting a large integer directly with .2f loses precision through float.
            shown = str(value) if unit == "1" else f"{Decimal(value):.2f} {unit}"
            lines.append(f"{key}: {shown}")
    assert display.stdout.splitlines() == lines


def check_stock(inputs, api):
    unit = UNITS[api["units"]["boards"]]

    def length(text):
        return parse_measurement(text).to(unit).value

    result = api["result"]
    assert result["stock_count"] == len(result["boards"])
    actual = []
    for board in result["boards"]:
        pieces = list(map(Fraction, board["pieces"]))
        actual.extend(pieces)
        loss, offcut = Fraction(board["kerf_loss"]), Fraction(board["offcut"])
        assert pieces and min(pieces) > 0 and offcut >= 0
        stock, kerf = length(inputs["stock_length"]), length(inputs["kerf"])
        assert sum(pieces) + loss + offcut == stock
        exact_end = sum(pieces) + (len(pieces) - 1) * kerf == stock
        assert loss == (len(pieces) - int(exact_end)) * kerf
    assert Counter(actual) == Counter(map(length, inputs["pieces"]))


@pytest.mark.parametrize("inputs", [
    {"stock_length": "1 m", "kerf": "1 mm", "pieces": ["0.999 m"] * 100},
    {"stock_length": "10 in", "kerf": "1/32 in", "pieces": ["1/3 in", "2 mm", "5/7 in"] * 20},
    {"stock_length": "1 ft", "kerf": "1/8 in", "pieces": ["6 in", "6 in"]},
    {"stock_length": "12 in", "kerf": "0 in", "pieces": ["6.00000000000000001 in", "6 in"]},
])
def test_stock_conservation(inputs):
    api = run("cut_list", inputs)
    check_stock(inputs, api)
    if len(inputs["pieces"]) == 2:
        assert api["result"]["stock_count"] == 2
    reversed_order = dict(inputs, pieces=inputs["pieces"][::-1])
    assert run("cut_list", reversed_order)["result"] == api["result"]


@pytest.mark.parametrize(("op", "inputs"), [
    ("board_feet", {"thickness": "2 in", "width": "6 in", "length": "1 m", "nominal": True}),
    ("member_count", {"span": "1 m", "spacing": False}),
    ("cut_list", {"stock_length": "1 m", "kerf": "0 in", "pieces": []}),
    ("cut_list", {"stock_length": "1 m", "kerf": "0 in", "pieces": ["1 m"] * 101}),
    ("cut_list", {"stock_length": "1 m", "kerf": "0 in", "pieces": [" " * 30 + "1 m"]}),
    ("cut_list", {"stock_length": "1 m", "kerf": "0 in", "pieces": ["0 m"]}),
    ("cut_list", {"stock_length": "1 m", "kerf": "-1 mm", "pieces": ["1 m"]}),
    ("cut_list", {"stock_length": "1 m", "pieces": ["1 m"]}),
    ("roof_area", {"projection": "2 m2", "rise": "3", "run": "4"}),
    ("roof_area", {"projection": "2 m2", "rise": "1 m", "run": "1 m", "pitch": 1}),
])
def test_invalid_inputs(op, inputs):
    api = run(op, inputs)
    assert api["error"]["code"] == "invalid_inputs" and api["result"] is None


def test_precise_counts_and_flat_roof():
    for span, expected in [("1 mm", 2), ("9007199254740992.1 m", 9007199254740994)]:
        assert run("member_count", {"span": span, "spacing": "1 m"})["result"] == {
            "positions": expected,
        }
    flat = {"projection": "9007199254740993 m2", "rise": "0 m", "run": "1 m", "overhang": "0 m2"}
    assert run("roof_area", flat)["result"] == {
        "horizontal_area": 9007199254740993, "slope_multiplier": 1, "roof_area": 9007199254740993,
    }


@pytest.mark.parametrize("case", [case for case in CASES if "expected" in case])
def test_named_flags(case, installed_cli):
    args = [case["operation"]]
    for name, value in case["inputs"].items():
        if name == "pieces":
            for piece in value:
                args.extend(["--piece", piece])
        else:
            args.extend(["--" + name.replace("_", "-"), value])
    cli = installed_cli(*args, "--json")
    assert cli.returncode == 0 and cli.stderr == ""
    assert cli.stdout == encode(run(case["operation"], case["inputs"])) + "\n"


@pytest.mark.parametrize("args", [
    ("slab", "--piece", "1 ft"), ("cut_list", "--width", "1 ft"),
    ("member_count", "--span", "1 ft", "--inputs", "{}"),
    ("roof_area", "--rise", "1 in", "--rise", "2 in"),
])
def test_conflicting_options(args, installed_cli):
    cli = installed_cli(*args, "--json")
    assert cli.returncode == 1 and cli.stderr == ""
    assert json.loads(cli.stdout)["error"]["code"] == "invalid_arguments"
