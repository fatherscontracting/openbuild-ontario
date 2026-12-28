import json
from pathlib import Path

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.results import encode


CASES = json.loads((Path(__file__).parent / "fixtures/estimating.json").read_text(encoding="utf-8"))


def replay(operation, inputs, installed_cli):
    api = run(operation, inputs)
    command = installed_cli(operation, "--inputs", json.dumps(inputs), "--json")
    assert command.returncode == (1 if api["error"] else 0)
    assert command.stderr == ""
    assert command.stdout == encode(api) + "\n"
    assert json.loads(command.stdout) == api
    return api


@pytest.mark.parametrize("case", CASES)
def test_estimating_contract(case, installed_cli, tmp_path):
    operation, inputs = case["operation"], case["inputs"]
    assert operation in operations()
    assert operation not in operations(mcp_only=True)
    api = replay(operation, inputs, installed_cli)
    assert api == replay(operation, inputs, installed_cli)
    assert api["schema_version"] == 1
    assert api["operation"] == operation
    assert api["units"] == case["units"]
    assert api["warnings"] == []
    assert case["tolerance"] == 0
    text = installed_cli(operation, "--inputs", json.dumps(inputs))
    assert not list(tmp_path.iterdir())
    if "error" in case:
        assert api["error"]["code"] == case["error"]
        assert api["error"]["message"]
        assert api["result"] is None
        assert api["inputs"] == api["provenance"] == {}
        assert api["assumptions"] == []
        assert text.returncode == 1
        assert text.stdout == ""
        assert text.stderr.startswith(case["error"] + ":")
        return

    expected = case["expected"]
    assert api["error"] is None
    assert api["inputs"] == inputs
    assert api["result"] == expected
    assert api["provenance"] == {"source": operation, "version": "1"}
    assert api["assumptions"]
    assert text.returncode == 0
    assert text.stderr == ""
    lines = text.stdout.splitlines()
    if operation != "compare_quotes":
        assert lines == [f"{key}: {value} {case['units'][key]}" for key, value in expected.items()]
        return
    for name in ("a", "b"):
        bid = expected[name]
        assert f"{name}.known_total: {bid['known_total']} CAD" in lines
        for scope, line in bid["lines"].items():
            prefix = f"{name}.{scope}: {line['status']}, "
            if line["amount"] is None:
                assert prefix + "unresolved" in lines
            else:
                plug = "plug " if line["status"] == "excluded" else ""
                assert prefix + plug + line["amount"] + " CAD" in lines
    if expected["gaps"]:
        assert lines[-1] == "unresolved gaps: " + ", ".join(expected["gaps"])
        assert "difference" not in text.stdout
    else:
        assert lines[-1] == f"difference (b - a): {expected['difference']} CAD"


def test_plug_once_and_only_on_excluded_scope(installed_cli):
    base = {"scope": "prep", "status": "included", "amount": "75.41"}
    delivery = {"scope": "delivery", "status": "excluded"}
    inputs = {
        "scopes": ["prep", "delivery"],
        "a": {"currency": "USD", "lines": [base, delivery]},
        "b": {"currency": "USD", "lines": [base, {"scope": "delivery", "status": "included", "amount": 0}]},
    }
    before = replay("compare_quotes", inputs, installed_cli)["result"]
    assert before["gaps"] == ["a.delivery"]
    assert before["difference"] is None
    assert before["a"]["known_total"] == "75.41"
    delivery["plug"] = "1.01"
    after = replay("compare_quotes", inputs, installed_cli)["result"]
    assert after["a"]["known_total"] == "76.42"
    assert after["b"] == before["b"]
    assert after["difference"] == "-1.01"
    assert after["gaps"] == []
    delivery["status"] = "included"
    delivery["amount"] = "1.01"
    assert replay("compare_quotes", inputs, installed_cli)["error"]["code"] == "invalid_inputs"


def test_estimate_then_price_once(installed_cli):
    inputs = {"currency": "CAD", "hours": "2 h", "hourly_rate": 50, "allowance": 20,
              "contingency_base": "allowance", "contingency_percent": 10}
    cost = replay("cost_estimate", inputs, installed_cli)["result"]["cost"]
    assert cost == "122.00"
    price = replay("markup_margin", {"currency": "CAD", "cost": cost, "margin_percent": 25},
                   installed_cli)["result"]
    assert price == {"cost": "122.00", "price": "162.67", "profit": "40.67",
                     "markup_percent": "33.333333", "margin_percent": "25.000000"}
    zero = {**inputs, "hours": "0 h", "allowance": 0}
    assert replay("cost_estimate", zero, installed_cli)["result"]["cost"] == "0.00"


def test_precise_decimal_string(installed_cli):
    inputs = {"currency": "CAD", "cost": "9007199254740993.01", "markup_percent": 0}
    assert replay("markup_margin", inputs, installed_cli)["result"]["price"] == inputs["cost"]


def test_margin_precision_boundary():
    inputs = {"currency": "CAD", "cost": 1, "margin_percent": "99.999999"}
    assert run("markup_margin", inputs)["result"]["price"] == "100000000.00"
    high = {"currency": "CAD", "cost": 1, "markup_percent": 20_000_000_000}
    assert run("markup_margin", high)["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("changes", [
    {"currency": "cad"}, {"cost": -1}, {"cost": "1.005"}, {"cost": True},
    {"cost": "NaN"}, {"cost": "1e3"}, {"cost": None}, {"margin_percent": 100.01},
    {"margin_percent": -5}, {"markup_percent": 0}, {"margin_percent": 0.0000001},
])
def test_invalid_pricing(changes):
    inputs = {"currency": "CAD", "cost": 10, "margin_percent": 20, **changes}
    assert run("markup_margin", inputs)["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("changes", [
    {"hours": 1}, {"hourly_rate": False}, {"allowance": -2}, {"contingency_percent": None},
    {"contingency_base": "cost"}, {"contingency_base": []}, {"waste_percent": 2},
])
def test_invalid_estimate(changes):
    inputs = {"currency": "CAD", "hours": "2 h", "hourly_rate": 50, "allowance": 20,
              "contingency_base": "subtotal", "contingency_percent": 10, **changes}
    assert run("cost_estimate", inputs)["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("line", [
    {"status": "unknown", "amount": 0}, {"status": "excluded", "amount": 1},
    {"status": "allowance"}, {"status": "included", "amount": None},
    {"status": "excluded", "plug": -1}, {"status": []}, {"scope": "other", "status": "unknown"},
    {"scope": " trim ", "status": "unknown"}, {"status": "unknown", "currency": "USD"},
])
def test_invalid_lines(line):
    bid = {"currency": "CAD", "lines": [{"scope": "trim", **line}]}
    assert run("compare_quotes", {"scopes": ["trim"], "a": bid, "b": bid})["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("scopes", [[], ["trim", "trim"], ["Trim"], [None], ["a"] * 101])
def test_invalid_scope_list(scopes):
    bid = {"currency": "CAD", "lines": []}
    assert run("compare_quotes", {"scopes": scopes, "a": bid, "b": bid})["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("amount", ['1,"amount":2', "2.0000000000000001", "1e-400"])
def test_cli_rejects_duplicate_or_lossy_nested_amount(amount, installed_cli):
    raw = ('{"scopes":["trim"],"a":{"currency":"CAD","lines":[]},'
           '"b":{"currency":"CAD","lines":[{"scope":"trim","status":"included","amount":'
           + amount + '}]}}')
    command = installed_cli("compare_quotes", "--inputs", raw, "--json")
    assert command.returncode == 1
    error = json.loads(command.stdout)
    assert error["result"] is None
    assert error["error"]["code"] == "invalid_inputs"
