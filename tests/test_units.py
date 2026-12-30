from fractions import Fraction
import json
from pathlib import Path
import sys

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.cli import main
from openbuild_ontario.results import encode
from openbuild_ontario.units import DimensionError, Quantity, Unit, UNITS, parse_measurement


CASES = json.loads((Path(__file__).parent / "fixtures/units.json").read_text(encoding="utf-8"))


def test_registration(installed_cli):
    assert "convert" in operations()
    assert "convert" in installed_cli("--help").stdout
    assert "convert" in operations(mcp_only=True)


@pytest.mark.parametrize("case", CASES)
def test_conversion_contract(case, installed_cli, tmp_path):
    inputs = case["inputs"]
    api = run(case["operation"], inputs)
    assert api == run(case["operation"], inputs)
    assert api["schema_version"] == 1
    assert api["operation"] == "convert"
    assert api["units"] == case["units"]
    assert api["warnings"] == []
    if "error" in case:
        assert api["result"] is None
        assert api["error"]["code"] == case["error"]
        assert api["error"]["message"]
        assert api["assumptions"] == []
        assert api["inputs"] == api["provenance"] == {}
    else:
        assert api["error"] is None
        assert api["inputs"] == inputs
        assert api["assumptions"]
        assert api["provenance"] == {"source": "unit_factors", "version": "1"}
        assert api["result"] == pytest.approx(case["expected"], abs=case["tolerance"])

    for args in (
        ("--inputs", json.dumps(inputs)),
        (inputs["measurement"], "--to", inputs["to"]),
    ):
        command = installed_cli("convert", *args, "--json")
        assert command.returncode == (1 if "error" in case else 0)
        assert command.stderr == ""
        assert command.stdout == encode(api) + "\n"
        assert json.loads(command.stdout) == api
        assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("text", "target", "expected"), [
    ("1 in", "mm", "25.4"),
    ("5 ft 3 1/2 in", "mm", "1612.9"),
    ("5'3 1/2\"", "ft", "127/24"),
    ("5′ 3.5″", "in", "127/2"),
    ("1/3 ft", "in", "4"),
    (".125in", "mm", "3.175"),
    ("0 yd", "cm", "0"),
    ("1 ft²", "m2", "0.09290304"),
    ("1 yd3", "ft3", "27"),
    ("1 m³", "L", "1000"),
    ("1 L", "cm3", "1000"),
    ("1 bf", "ft3", "1/12"),
    ("1 bf", "m3", "0.002359737216"),
])
def test_exact_factors_and_roundtrip(text, target, expected):
    original = parse_measurement(text)
    converted = original.to(UNITS[target])
    assert converted == Quantity(Fraction(expected), UNITS[target])
    assert converted.to(original.unit) == original


def test_local_units():
    minute = Unit("min", "time", Fraction(60))
    second = Unit("s", "time", Fraction(1))
    duration = parse_measurement("1/2 min", extra_units=(minute,))
    assert duration.to(second).value == 30
    with pytest.raises(DimensionError):
        duration.to(UNITS["m"])
    with pytest.raises(ValueError):
        parse_measurement("1 min")
    with pytest.raises(ValueError):
        Unit("bad", "length", Fraction(0))
    with pytest.raises(TypeError):
        Quantity(0.1, UNITS["m"])


@pytest.mark.parametrize("text", [
    "", "ft", "1", "1 f", "1 gal", "-1 in", "+1 in", "1. in", "1.2.3 m",
    "1e3 ft", "NaN ft", "Infinity m", "-inf ft", "3 2/2 in", "1 /2 in",
    "1/0 in", "1 1/0 in", "5 ft 1/0 in", "1//2 ft", "1/2/3 in", "1 ft -2 in",
    "5 3 in", "5.5 ft 3 in", "5 ft 12 in", "1 ft 2 ft", "1 m 2 cm",
    "3 ft 2 in extra", "9" * 128 + "ft",
])
def test_malformed_measurement(text):
    with pytest.raises(ValueError):
        parse_measurement(text)
    api = run("convert", {"measurement": text, "to": "ft"})
    assert api["error"]["code"] == "invalid_inputs"
    assert api["result"] is None


@pytest.mark.parametrize("inputs", [
    {}, {"measurement": "1 ft"}, {"measurement": False, "to": "in"},
    {"measurement": "1 ft", "to": None}, {"measurement": "1 ft", "to": "f"},
    {"measurement": "1 ft", "to": "in", "width": "1 ft"},
    {"measurement": float("nan"), "to": "ft"},
    {"measurement": "1 ft", "to": float("inf")},
])
def test_invalid_fields(inputs):
    api = run("convert", inputs)
    assert api["error"]["code"] == "invalid_inputs"
    assert api["result"] is None


def test_canonical_target():
    api = run("convert", {"measurement": " 2 ft ", "to": "″"})
    assert api["inputs"] == {"measurement": "2 ft", "to": "in"}
    assert api["units"] == {"value": "in"}
    assert api["result"] == {"value": 24}
    assert run("convert", {"measurement": "1 yd2", "to": "ft²"})["units"] == {"value": "ft2"}


def test_length_to_area_recovery(installed_cli):
    api = run("convert", {"measurement": "7 ft", "to": "ft2"})
    assert api["result"] is None and api["error"]["code"] == "dimension_mismatch"
    assert all(term in api["error"]["message"] for term in ("'to'", "'measurement'", "width"))
    cli = installed_cli("convert", "7 ft", "--to", "ft2", "--json")
    assert cli.returncode == 1 and json.loads(cli.stdout) == api
    assert run("convert", {"measurement": "7 ft", "to": "m"})["result"]["value"] == 2.1336
    reverse = run("convert", {"measurement": "7 ft2", "to": "ft"})
    assert "width" not in reverse["error"]["message"]


@pytest.mark.parametrize("args", [
    ("convert", "1 ft"), ("convert", "--to", "mm"),
    ("convert", "1 ft", "--to", "mm", "--inputs", "{}"),
    ("convert", "1 ft", "--to", "ft2", "--to", "mm"),
    ("convert", "--inputs", "{}", "--inputs", '{"measurement":"1 ft","to":"mm"}'),
    ("fixture", "1 ft", "--to", "mm"),
])
def test_invalid_arguments(installed_cli, args):
    command = installed_cli(*args, "--json")
    assert command.returncode == 1
    assert json.loads(command.stdout)["error"]["code"] == "invalid_arguments"


def test_duplicate_measurements(installed_cli):
    raw = '{"measurement":NaN,"measurement":"1 ft","to":"in"}'
    command = installed_cli("convert", "--inputs", raw, "--json")
    assert command.returncode == 1
    assert json.loads(command.stdout)["error"]["code"] == "invalid_inputs"


def test_signed_input_validation(installed_cli):
    inputs = {"measurement": "-1ft", "to": "mm"}
    command = installed_cli("convert", "--inputs", json.dumps(inputs), "--json")
    assert command.returncode == 1
    assert command.stderr == ""
    assert command.stdout == encode(run("convert", inputs)) + "\n"
    assert json.loads(command.stdout)["error"]["code"] == "invalid_inputs"


def test_one_unit_display_across_compatible_pairs(monkeypatch, capsys, quantity_text):
    for source in UNITS.values():
        for target in UNITS.values():
            if source.dimension != target.dimension:
                continue
            args = ["openbuild", "convert", f"1 {source.symbol}", "--to", target.symbol]
            monkeypatch.setattr(sys, "argv", args)
            assert main() == 0
            output = capsys.readouterr()
            ratio = source.factor / target.factor
            value = ratio.numerator if ratio.denominator == 1 else float(ratio)
            assert not output.err
            assert output.out == quantity_text(value, target.symbol) + "\n", args
            assert float(output.out.split()[0]) > 0, args


@pytest.mark.parametrize(("measurement", "expected"), [
    ("0 mm", "0.00"), ("1 mm", "0.001"), ("1/8 in", "0.003175"),
    ("4.999 mm", "0.004999"), ("5 mm", "0.01"), ("0.001 mm", "1e-06"),
])
def test_small_conversion_display(installed_cli, measurement, expected):
    command = installed_cli("convert", measurement, "--to", "m")
    assert command.returncode == 0 and not command.stderr
    assert command.stdout == f"{expected} m\n"


def test_text_display(installed_cli):
    args = ("convert", "1 m", "--to", "ft")
    display = installed_cli(*args)
    assert display.returncode == 0
    assert display.stdout == "3.28 ft\n"
    assert display.stderr == ""
    assert json.loads(installed_cli(*args, "--json").stdout)["result"]["value"] == 1250 / 381
    big = installed_cli("convert", "9007199254740993 mm", "--to", "mm")
    assert big.stdout == "9007199254740993.00 mm\n"
    error = installed_cli("convert", "1 ft", "--to", "ft2")
    assert error.returncode == 1
    assert error.stdout == ""
    assert error.stderr.startswith("dimension_mismatch:")
