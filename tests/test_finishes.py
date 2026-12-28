import json
from pathlib import Path

import pytest

from openbuild_ontario import run


CASES = json.loads((Path(__file__).parent / "fixtures/finishes.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES)
def test_finishes_contract(case, check_estimate):
    check_estimate(case)


@pytest.mark.parametrize("operation", ["tile", "flooring"])
def test_equivalent_areas(operation):
    imperial = {"area": "100 ft2", "openings": ["20 ft2"], "pack_area": "20 ft2"}
    metric = {"area": "9.290304 m2", "openings": ["1.8580608 m2"], "pack_area": "1.8580608 m2"}
    for waste, count in [(0, 4), (10, 5)]:
        a, b = [run(operation, {**fields, "waste_percent": waste})["result"]
                for fields in [imperial, metric]]
        assert a["packs"] == b["packs"] == count
        for key in ("net", "allowance", "gross", "purchase"):
            assert b[key] == pytest.approx(a[key] * 0.3048**2, abs=1e-12)


@pytest.mark.parametrize(("operation", "options", "count"), [
    ("drywall", {"sheet_area": "1 m2"}, "sheets"),
    ("paint", {"coats": 2, "coverage_per_litre": "10 m2", "can_size": "2 L"}, "cans"),
    ("flooring", {"pack_area": "5 m2"}, "packs"),
    ("tile", {"pack_area": "3 m2"}, "packs"),
])
def test_zero_net(operation, options, count):
    inputs = {"area": "1 m2", "openings": ["5000 cm2", "0.5 m2"], "waste_percent": 25}
    result = run(operation, {**inputs, **options})["result"]
    assert result[count] == result["net"] == result["allowance"] == 0
    assert result["gross"] == result["purchase"] == 0


def test_paint_before_packaging():
    inputs = {"area": "9.290304 m2", "openings": ["20 ft2"], "coats": 2,
              "coverage_per_litre": "100 ft2", "waste_percent": 10}
    result = run("paint", inputs)["result"]
    assert result == {"net_area": 7.4322432, "net": 1.6, "allowance": 0.16, "gross": 1.76}
    packed = run("paint", {**inputs, "can_size": "880 cm3"})["result"]
    assert packed == {**result, "cans": 2, "purchase": 1.76}


def test_fractional_waste_on_pack_boundary():
    inputs = {"area": "1 m2", "pack_area": "1001 cm2", "waste_percent": 0.1}
    assert run("tile", inputs)["result"]["packs"] == 10
    assert run("tile", {**inputs, "area": "1.00000000000000001 m2"})["result"]["packs"] == 11


@pytest.mark.parametrize("coats", [False, 1.5, 0, -1, "2", None])
def test_invalid_coats(coats):
    api = run("paint", {"area": "4 m2", "coverage_per_litre": "1 m2", "coats": coats})
    assert api["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize(("operation", "inputs", "code"), [
    ("trim", {"length": "4 ft", "piece_length": "0 ft"}, "invalid_inputs"),
    ("drywall", {"area": "4 ft2", "pack_area": "1 ft2"}, "invalid_inputs"),
    ("wall_area", {"area": "1 m2", "openings": ["1 m"]}, "dimension_mismatch"),
    ("wall_area", {"area": "1 m2", "openings": [None]}, "invalid_inputs"),
    ("paint", {"area": "1 m2", "coats": 1, "coverage_per_litre": "1 L"}, "dimension_mismatch"),
    ("paint", {"area": "1 m2", "coats": 1, "coverage_per_litre": "1 m2", "can_size": "0 L"},
     "invalid_inputs"),
])
def test_invalid_finish(operation, inputs, code):
    api = run(operation, inputs)
    assert api["error"]["code"] == code
    assert api["result"] is None


def test_no_openings_or_purchase_requested():
    assert run("wall_area", {"area": "3 m2", "openings": []})["result"] == {
        "net": 3, "allowance": 0, "gross": 3,
    }
    assert run("trim", {"length": "5 ft 3 in"})["result"] == {
        "net": 63, "allowance": 0, "gross": 63,
    }
