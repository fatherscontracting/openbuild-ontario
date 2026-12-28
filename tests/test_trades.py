"""Supplied quantities, electrical magnitudes and held design requests."""

from decimal import Decimal
import json
from pathlib import Path

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.results import encode


HERE = Path(__file__).parent
CASES = json.loads((HERE / "fixtures/trades.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES)
def test_trades(case, check_trade):
    api = check_trade(case)
    if api["result"]:
        assert "No sizing or installation advice" in api["assumptions"][-1]
        if case["operation"] == "energy_cost":
            assert Decimal(str(api["result"]["cost"])) == Decimal("0.012")


@pytest.mark.parametrize(("op", "inputs"), [
    ("flow", {"flow": "2 L/s"}),
    ("flow", {"flow": "2 L/s", "volume": "1 L", "time": "1 s"}),
    ("flow", {"flow": "2 L/s", "time": "-1 s"}),
    ("slope", {"fall": "20 mm"}),
    ("slope", {"fall": "1 m", "run": "2 m", "diameter": "1 in"}),
    ("pressure", {"measurement": "10 ft", "to": "in"}),
    ("power", {"system": "DC", "voltage": "12 V", "current": True}),
    ("power", {"system": "DC", "voltage": "12 V", "current": " " * 126 + "2 A"}),
    ("energy", {"power": "1 kW"}),
    ("energy", {"power": "1 kW", "time": "0 h"}),
    ("energy_cost", {"energy": "48 Wh", "rate": "0.25 USD/kWh"}),
    ("voltage_drop", {"system": "DC", "current": "2 A"}),
    ("voltage_drop", {"system": "DC", "current": "2 A", "loop_resistance": "0 ohm"}),
])
def test_no_inference(op, inputs):
    api = run(op, inputs)
    code = "dimension_mismatch" if op == "pressure" else "invalid_inputs"
    assert api["result"] is None and api["error"]["code"] == code


def test_held_design_cases(installed_cli):
    gates = json.loads((HERE.parent / "data/regulated-gates.json").read_text(encoding="utf-8"))
    intents = {f["id"]: f for f in gates["refusal_fixtures"] if f["issue"] == 10}
    assert intents.keys() == {"trade-wire-01", "trade-pipe-01", "trade-hvac-01"}
    rows = CASES + json.loads((HERE / "fixtures/envelope.json").read_text(encoding="utf-8"))
    for key, intent in intents.items():
        raw, request = intent["inputs"], intent["request"]
        assert raw["province"] == "ON" and gates["gates"][intent["gate"]]["decision"] == "hold"
        assert request not in operations() and request not in operations(mcp_only=True)
        assert request not in installed_cli("--help").stdout
        assert run(request, raw)["error"]["code"] == "unknown_operation"
        if key == "trade-wire-01":
            op = "voltage_drop"
            inputs = {"system": raw["system"], "current": f"{raw['current_A']} A",
                      "loop_resistance": f"{raw['loop_resistance_ohm']} Ω"}
        elif key == "trade-pipe-01":
            op = "slope"
            inputs = {"fall": f"{raw['fall_mm']} mm", "run": f"{raw['run_m']} m"}
        else:
            op = "conduction"
            inputs = {"area": f"{raw['area_m2']} m²", "delta": f"{raw['delta_K']} K",
                      "total_rsi": f"{raw['total_RSI']} RSI"}
        # These same projected requests go over installed stdio in test_mcp.
        inputs["request"] = request
        assert any(row["operation"] == op and row["inputs"] == inputs for row in rows)
        api = run(op, inputs)
        assert api["result"] is None and api["inputs"] == {}
        assert api["error"] == {
            "code": "invalid_inputs",
            "message": f"Refused: {intent['expected_refusal']}. {intent['fallback']}",
        }
        text = installed_cli(op, "--inputs", json.dumps(inputs))
        assert text.returncode == 1 and text.stdout == ""
        for output in (encode(api), text.stderr):
            assert intent["expected_refusal"] in output and intent["fallback"] in output
            for withheld in intent["withheld"]:
                assert withheld not in output.lower()


@pytest.mark.parametrize("args", [
    ("pressure", "1 kPa", "--to", "Pa", "--time", "1 h"),
    ("airflow", "1 L/s", "--to", "m3/s", "--request", "size_heater", "--inputs", "{}"),
    ("thermal_resistance", "1 R", "--to", "RSI", "--request", "a", "--request", "b"),
    ("convert", "1 m", "--to", "ft", "--request", "size_drain"),
])
def test_conversion_option_conflicts(args, installed_cli):
    cli = installed_cli(*args, "--json")
    assert cli.returncode == 1 and cli.stderr == ""
    assert json.loads(cli.stdout)["error"]["code"] == "invalid_arguments"
