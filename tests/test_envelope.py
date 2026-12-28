"""Assembly arithmetic, independent conversion references and exact ordering."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import run


CASES = json.loads((Path(__file__).parent / "fixtures/envelope.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES)
def test_envelope(case, check_trade):
    api = check_trade(case)
    if case["operation"] == "conduction" and api["result"]:
        for term in ("area", "inside − outside", "total RSI", "One assembly",
                     "infiltration", "thermal bridges", "solar", "latent"):
            assert term in api["assumptions"][0]


@pytest.mark.parametrize(("op", "source", "target"), [
    ("thermal_resistance", "R", "RSI"),
    ("thermal_resistance", "m²·K/W", "R"),
    ("airflow", "m3/s", "L/s"),
    ("airflow", "ft³/min", "m3/h"),
    ("pressure", "kPa", "psi"),
])
def test_round_trip(op, source, target):
    first = run(op, {"measurement": f"17.25 {source}", "to": target})["result"]["value"]
    back = run(op, {"measurement": f"{first} {target}", "to": source})
    assert back["result"]["value"] == pytest.approx(17.25, abs=1e-12, rel=0)


@pytest.mark.parametrize(("field", "value", "code"), [
    ("area", "0 m2", "invalid_inputs"),
    ("area", "1 m", "dimension_mismatch"),
    ("delta", "20", "invalid_inputs"),
    ("delta", "20 °F", "invalid_inputs"),
    ("delta", "--20 K", "invalid_inputs"),
    ("delta", "-" + " " * 125 + "2 K", "invalid_inputs"),
    ("delta", "-20 kPa", "dimension_mismatch"),
    ("total_rsi", "2 R", "invalid_inputs"),
    ("total_rsi", "2 ohm", "dimension_mismatch"),
])
def test_conduction_inputs(field, value, code):
    inputs = {"area": "10 m2", "delta": "20 K", "total_rsi": "2 RSI"}
    inputs[field] = value
    api = run("conduction", inputs)
    assert api["error"]["code"] == code and api["result"] is None


def test_pack_boundary_after_openings():
    for area, count in [("11 m²", 4), ("11.00000000000000001 m²", 5)]:
        inputs = {"area": area, "pack_area": "25000 cm2", "openings": ["1 m²"]}
        result = run("insulation", inputs)["result"]
        assert result == run("flooring", inputs)["result"]
        assert result["packs"] == count
