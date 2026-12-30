from fractions import Fraction
import json
from math import pi
from pathlib import Path

import pytest

from openbuild_ontario import run
from openbuild_ontario.results import encode


CASES = json.loads((Path(__file__).parent / "fixtures/concrete.json").read_text(encoding="utf-8"))
SLAB = {"length": "20 ft", "width": "12 ft", "thickness": "4 in", "waste_percent": 10}
FLAGS = ("slab", "--length", "20 ft", "--width", "12 ft", "--thickness", "4 in",
         "--waste-percent", "10")


@pytest.mark.parametrize("case", CASES)
def test_concrete_contract(case, check_estimate):
    check_estimate(case)


def test_four_litre_slab_display(installed_cli):
    args = ("slab", "--length", "20 cm", "--width", "20 cm", "--thickness", "10 cm",
            "--bag-yield", "4 L")
    text = installed_cli(*args)
    assert text.returncode == 0 and not text.stderr
    assert text.stdout.splitlines() == [
        "net: 0.004 m3", "allowance: 0.00 m3", "gross: 0.004 m3",
        "net_ft3: 0.14 ft3", "bags: 1", "purchase: 0.004 m3",
    ]
    result = json.loads(installed_cli(*args, "--json").stdout)["result"]
    assert result["net"] == result["gross"] == result["purchase"] == 4 / 1000
    assert result["bags"] == 1 and result["allowance"] == 0


def test_worked_slab(installed_cli):
    # Hand calculation from cubic feet and the exact international foot.
    feet = Fraction(20 * 12 * 4, 12)
    metres = feet * Fraction(3048, 10000)**3
    api = run("slab", SLAB)
    assert api["result"] == {
        "net_ft3": 80, "net": float(metres),
        "allowance": float(metres / 10), "gross": float(metres * 11 / 10),
    }
    metric = {"length": "6.096 m", "width": "3.6576 m", "thickness": "0.1016 m",
              "waste_percent": 10}
    assert run("slab", metric)["result"] == api["result"]
    command = installed_cli(*FLAGS, "--json")
    assert command.returncode == 0
    assert command.stderr == ""
    assert command.stdout == encode(api) + "\n"
    for flag, step, field, count in [
        ("--purchase-step", "0.1 m3", "increments", 25),
        ("--bag-yield", "25 L", "bags", 100),
    ]:
        command = installed_cli(*FLAGS, flag, step, "--json")
        assert command.returncode == 0
        assert json.loads(command.stdout)["result"] == {
            **api["result"], field: count, "purchase": 2.5,
        }


@pytest.mark.parametrize("args", [
    (*FLAGS, "--inputs", "{}"), (*FLAGS, "--length", "2 m"),
    (*FLAGS, "--to", "m"), ("fixture", "--width", "1 ft"),
    ("convert", "1 m", "--to", "ft", "--width", "2 ft"),
])
def test_invalid_arguments(installed_cli, args):
    command = installed_cli(*args, "--json")
    assert command.returncode == 1
    error = json.loads(command.stdout)
    assert error["error"]["code"] == "invalid_arguments"
    assert error["result"] is None


def test_cylinder():
    def cylinder(**size):
        return run("cylinder", {"height": "1 m", **size})["result"]
    assert cylinder(radius="1 m") == cylinder(diameter="2 m")
    assert cylinder(diameter="1 m")["net"] == pi / 4
    # True pi exceeds the shortest round-trip representation of binary64 pi.
    assert cylinder(radius="1 m", purchase_step="3.141592653589793 m3")["increments"] == 2


@pytest.mark.parametrize(("volume", "count"), [
    ("0.299999999999999999 m3", 3), ("300 L", 3), ("0.300000000000000001 m3", 4),
])
def test_bag_boundaries(volume, count):
    result = run("bags", {"volume": volume, "bag_yield": "1/10 m3"})["result"]
    assert result["allowance"] == 0
    assert result["bags"] == count
    assert result["purchase"] == count / 10


def test_mixed_pours_with_waste():
    inputs = {"volumes": [" 100 L ", "1/5 m³"], "bag_yield": "25 L", "waste_percent": 12.5}
    api = run("combined_pour", inputs)
    assert api["inputs"]["volumes"] == ["100 L", "1/5 m³"]
    assert inputs["volumes"][0] == " 100 L "
    assert api["result"]["gross"] == 0.3375
    assert api["result"]["bags"] == 14


@pytest.mark.parametrize(("operation", "inputs"), [
    ("slab", {**SLAB, "purchase_step": "1 L", "bag_yield": "1 L"}),
    ("slab", {**SLAB, "purchase_step": "0 m3"}),
    ("slab", {**SLAB, "width": "0 ft"}),
    ("slab", {**SLAB, "waste_percent": True}),
    ("slab", {**SLAB, "waste_percent": -1}),
    ("slab", {**SLAB, "waste_percent": float("inf")}),
    ("cylinder", {"height": "10 cm"}),
    ("combined_pour", {"volumes": []}),
    ("combined_pour", {"volumes": ["1 L"] * 101}),
    ("combined_pour", {"volumes": "1 L"}),
    ("bags", {"volume": "300 L"}),
    ("bags", {"volume": "1 m3", "bag_yield": "-20 L"}),
])
def test_invalid_estimate(operation, inputs):
    api = run(operation, inputs)
    assert api["result"] is None
    assert api["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("length", ["0." + "0" * 110 + "1 m", "9" * 110 + ".1 m"])
def test_out_of_range_geometry(length):
    api = run("slab", dict.fromkeys(("length", "width", "thickness"), length))
    assert api["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("raw", ["-1e-400", "10.000000000000000001", "1e999", "NaN"])
def test_lossy_or_nonfinite_waste(installed_cli, raw):
    payload = json.dumps(SLAB).replace('"waste_percent": 10', '"waste_percent": ' + raw)
    # Older argparse versions treat a separate negative exponent as an option.
    for args in [(*FLAGS[:-2], f"--waste-percent={raw}"), ("slab", "--inputs", payload)]:
        command = installed_cli(*args, "--json")
        assert command.returncode == 1
        api = json.loads(command.stdout)
        assert api["error"]["code"] == "invalid_inputs"
        assert api["result"] is None
