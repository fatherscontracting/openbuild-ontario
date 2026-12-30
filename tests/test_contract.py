import json
from pathlib import Path
import subprocess
import sys

import pytest

import openbuild_ontario as package
from openbuild_ontario.results import encode


CASES = json.loads((Path(__file__).parent / "fixtures/contract.json").read_text())


def test_version(installed_cli, tmp_path):
    command = installed_cli("--version")
    module = subprocess.run(
        [sys.executable, "-I", "-m", "openbuild_ontario", "--version"],
        cwd=tmp_path, capture_output=True, text=True, check=True, timeout=10,
    )
    assert command.returncode == 0
    assert command.stdout == module.stdout == package.__version__ + "\n"
    assert command.stderr == module.stderr == ""


def test_dimensionless_fixture_keeps_two_places(installed_cli):
    command = installed_cli("fixture", "--inputs", '{"value":0.001}')
    assert command.returncode == 0 and not command.stderr
    assert command.stdout == "0.00\n"


def test_fixture_is_private(installed_cli):
    assert "fixture" not in package.operations()
    assert "fixture" not in package.operations(mcp_only=True)
    assert "fixture" not in installed_cli("--help").stdout


@pytest.mark.parametrize("case", CASES)
def test_contract(case, installed_cli, tmp_path):
    operation = case["operation"]
    inputs = case["inputs"]
    args = (operation, "--inputs", json.dumps(inputs, allow_nan=False), "--json")
    api = package.run(operation, inputs)
    assert package.run(operation, inputs) == api
    for _ in range(2):
        command = installed_cli(*args)
        assert command.returncode == (1 if "error" in case else 0)
        assert command.stderr == ""
        assert command.stdout == encode(api) + "\n"
        assert json.loads(command.stdout) == api
        assert not list(tmp_path.iterdir())

    assert api["schema_version"] == 1
    assert api["operation"] == operation
    assert api["units"] == case["units"]
    assert api["warnings"] == []
    if "error" in case:
        assert api["error"]["code"] == case["error"]
        assert api["error"]["message"]
        assert api["result"] is None
        assert api["inputs"] == api["provenance"] == {}
        assert api["assumptions"] == []
    else:
        assert api["error"] is None
        assert api["inputs"] == inputs
        assert api["assumptions"] == ["Dimensionless test value."]
        assert api["provenance"] == {"source": "fixture", "version": "1"}
        assert api["result"] == pytest.approx(case["expected"], abs=case["tolerance"])


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_nonfinite(number, installed_cli):
    api = package.run("fixture", {"value": float(number)})
    assert api["error"]["code"] == "invalid_inputs"
    assert api["inputs"] == {}
    assert api["result"] is None
    command = installed_cli("fixture", "--inputs", '{"value":' + number + '}', "--json")
    assert command.returncode == 1
    assert command.stderr == ""
    assert command.stdout == encode(api) + "\n"


@pytest.mark.parametrize("first", ["NaN", "Infinity", "-Infinity", "1e999", "2"])
def test_duplicate_keys_cannot_mask_inputs(first, installed_cli):
    raw = '{"value":' + first + ',"value":1}'
    command = installed_cli("fixture", "--inputs", raw, "--json")
    assert command.returncode == 1
    assert command.stderr == ""
    assert json.loads(command.stdout)["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("raw", ["{", "[]", "{}", '{"value":1,"extra":2}'])
def test_invalid_object(raw, installed_cli):
    command = installed_cli("fixture", "--inputs", raw, "--json")
    assert command.returncode == 1
    assert command.stderr == ""
    assert json.loads(command.stdout)["error"]["code"] == "invalid_inputs"


def test_unknown_without_inputs(installed_cli, tmp_path):
    command = installed_cli("unknown", "--json")
    assert command.returncode == 1
    assert command.stderr == ""
    assert json.loads(command.stdout) == package.run("unknown", {})
    assert not list(tmp_path.iterdir())


def test_display_only_rounding(installed_cli):
    args = ("fixture", "--inputs", '{"value":1.23456}')
    display = installed_cli(*args)
    assert display.returncode == 0
    assert display.stdout == "1.23\n"
    assert json.loads(installed_cli(*args, "--json").stdout)["result"]["value"] == 1.23456


def test_integer_display_preserves_precision(installed_cli):
    value = 2**53 + 1
    command = installed_cli("fixture", "--inputs", json.dumps({"value": value}))
    assert command.returncode == 0
    assert command.stdout == f"{value}.00\n"


def test_missing_argument(installed_cli):
    command = installed_cli("fixture", "--json", "--inputs")
    assert command.returncode == 1
    assert command.stderr == ""
    assert json.loads(command.stdout)["error"]["code"] == "invalid_arguments"
