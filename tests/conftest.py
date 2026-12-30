"""Shared runner for the console script installed in the test environment."""

from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sysconfig

import pytest

from openbuild_ontario import operations, run
from openbuild_ontario.results import encode


@pytest.fixture
def installed_cli(tmp_path):
    executable = Path(sysconfig.get_path("scripts")) / (
        "openbuild.exe" if os.name == "nt" else "openbuild"
    )
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)

    def invoke(*args, guard=None):
        return subprocess.run(
            [executable, *args], cwd=tmp_path, env={**env, **(guard or {})}, capture_output=True,
            text=True, timeout=10,
        )

    return invoke


@pytest.fixture
def quantity_text():
    """Expected text from fixture values, keeping large integers exact."""
    def format_quantity(value, unit):
        if unit == "1":
            return str(value)
        number = Decimal(value)
        if 0 < number < Decimal("0.005"):
            return f"{value} {unit}"
        return f"{number:.2f} {unit}"

    return format_quantity


@pytest.fixture
def check_estimate(installed_cli, tmp_path, quantity_text):
    """Replay an estimate fixture through both public entry points."""
    def check(case):
        operation = case["operation"]
        inputs = case["inputs"]
        assert operation in operations()
        assert operation in operations(mcp_only=True)
        api = run(operation, inputs)
        assert run(operation, inputs) == api
        assert api["schema_version"] == 1
        assert api["operation"] == operation
        assert api["units"] == case["units"]
        assert api["warnings"] == []
        if "error" in case:
            assert api["error"]["code"] == case["error"]
            assert api["error"]["message"]
            assert api["inputs"] == api["provenance"] == {}
            assert api["assumptions"] == []
            assert api["result"] is None
        else:
            assert api["error"] is None
            assert api["inputs"] == {"waste_percent": 0, **inputs}
            assert api["provenance"] == {"source": operation, "version": "1"}
            assert api["assumptions"]
            assert api["result"] == pytest.approx(case["expected"], abs=case["tolerance"])
            for name, unit in case["units"].items():
                if unit == "1":
                    assert type(api["result"][name]) is int
                    assert api["result"][name] == case["expected"][name]

        args = (operation, "--inputs", json.dumps(inputs))
        for _ in range(2):
            command = installed_cli(*args, "--json")
            assert command.returncode == (1 if "error" in case else 0)
            assert command.stderr == ""
            assert command.stdout == encode(api) + "\n"
            assert json.loads(command.stdout) == api
        display = installed_cli(*args)
        if "error" in case:
            assert display.returncode == 1
            assert display.stdout == ""
            assert display.stderr.startswith(case["error"] + ":")
        else:
            assert display.returncode == 0
            assert display.stderr == ""
            lines = display.stdout.splitlines()
            assert len(lines) == len(case["expected"])
            for name, value in case["expected"].items():
                unit = case["units"][name]
                shown = quantity_text(value, unit)
                assert f"{name}: {shown}" in lines
        assert not list(tmp_path.iterdir())

    return check


@pytest.fixture
def check_project(installed_cli, tmp_path):
    """Exact fixture replay for municipal questions and caller-supplied fees."""
    def check(case, assumption):
        op, inputs = case["operation"], case["inputs"]
        assert op in operations() and op in operations(mcp_only=True)
        assert case["tolerance"] == 0
        invalid = "error" in case
        api = run(op, inputs)
        assert run(op, inputs) == api
        if invalid:
            assert api["error"]["code"] == case["error"] and api["error"]["message"]
        assert api == {
            "schema_version": 1, "operation": op, "inputs": {} if invalid else inputs,
            "result": case.get("expected"), "units": case["units"], "warnings": [],
            "assumptions": [] if invalid else [assumption],
            "provenance": {} if invalid else {"source": op, "version": "1"},
            "error": api["error"] if invalid else None,
        }
        args = (op, "--inputs", json.dumps(inputs))
        for _ in range(2):
            cli = installed_cli(*args, "--json")
            assert cli.returncode == int(invalid) and cli.stderr == ""
            assert cli.stdout == encode(api) + "\n"
            assert json.loads(cli.stdout) == api
        display = installed_cli(*args)
        assert display.returncode == int(invalid)
        assert not list(tmp_path.iterdir())
        if invalid:
            assert display.stdout == ""
            assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
        else:
            expected = case["expected"]
            assert display.stderr == ""
            assert display.stdout.startswith(assumption + "\n")
            assert expected["as_of"] in display.stdout
            assert (expected["event_date"] or "unknown") in display.stdout
            assert all(question in display.stdout for question in expected["questions"])
            for key, item in expected["sources"].items():
                assert f"{key}: {item['status']}" in display.stdout
                for field in ("authority", "edition", "url", "checked_on"):
                    assert item[field] in display.stdout
                assert all(gap in display.stdout for gap in item["gaps"])
        return display.stdout

    return check


@pytest.fixture
def check_trade(installed_cli, tmp_path):
    """Replay scalar and pack calculations, including text and named arguments."""
    def check(case):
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
            normalized = {"waste_percent": 0, **inputs} if op == "insulation" else inputs
            assert api["inputs"] == normalized and api["error"] is None
            assert api["assumptions"] and api["provenance"] == {"source": op, "version": "1"}
            expected = case["expected"]
            if case["tolerance"]:
                assert api["result"] == pytest.approx(expected, abs=case["tolerance"], rel=0)
            else:
                assert api["result"] == expected
            if "packs" in expected:
                assert type(api["result"]["packs"]) is int
                assert api["result"]["packs"] == expected["packs"]

        args = (op, "--inputs", json.dumps(inputs))
        if "measurement" in inputs:
            named = [op, inputs["measurement"], "--to", inputs["to"]]
            if "request" in inputs:
                named.extend(["--request", inputs["request"]])
        else:
            named = [op]
            for field, value in inputs.items():
                if field == "openings":
                    for opening in value:
                        named.extend(["--opening", opening])
                else:
                    named.extend(["--" + field.replace("_", "-"), str(value)])
        for options in (args, args, named):
            cli = installed_cli(*options, "--json")
            assert cli.returncode == int(invalid) and cli.stderr == ""
            assert cli.stdout == encode(api) + "\n" and json.loads(cli.stdout) == api
        display = installed_cli(*args)
        assert display.returncode == int(invalid)
        assert not list(tmp_path.iterdir())
        if invalid:
            assert display.stdout == ""
            assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
        else:
            assert display.stderr == ""
            lines = list(api["assumptions"])
            for key, unit in case["units"].items():
                suffix = "" if unit == "1" else f" {unit}"
                lines.append(f"{key}: {api['result'][key]}{suffix}")
            assert display.stdout.splitlines() == lines
        if "request" in inputs:
            assert "Refused: unsupported_design." in display.stderr
            refusal = installed_cli(*named)
            assert refusal.returncode == 1 and refusal.stdout == ""
            assert refusal.stderr == display.stderr
        return api

    return check


@pytest.fixture
def check_municipality(installed_cli):
    """Check a city's permit/contact directory, targeted links and fallback paths."""
    def invoke(operation, **inputs):
        api = run(operation, inputs)
        assert api["error"] is None
        cli = installed_cli(operation, "--inputs", json.dumps(inputs), "--json")
        assert cli.returncode == 0 and not cli.stderr
        assert json.loads(cli.stdout) == api
        return api["result"]

    def check(city, url, *, topics, house=(), commercial=(), drainage=(), general=()):
        slug = city.lower().replace(" ", "-")
        directory = slug + "-permits"
        authority = ("Town" if city in ("Oakville", "Ajax", "Whitby") else "City") + " of " + city
        dates = {"as_of": "2026-12-28", "event_date": "2026-12-31"}
        for use, work, extra in [
            ("house", "alteration", house), ("commercial", "change_use", commercial),
            ("house", "drainage", drainage), ("mixed", "unresolved", ()),
        ]:
            route = invoke("route_project", municipality=city, building_use=use,
                           scope=[work], **dates)
            local = {directory, *general, *extra}
            assert route["sources"].keys() == local | {"building-adoption"}
            assert route["sources"][directory]["url"] == url
            for key in local:
                item = route["sources"][key]
                assert item["authority"] == authority and item["status"] == "unknown"
                assert item["checked_on"] == dates["as_of"]
                gaps = " ".join(item["gaps"])
                assert all(q in gaps for q in ("signed independent", "maintains", "take effect"))
            questions = " ".join(route["questions"])
            if work == "drainage":
                assert "Which authority" in questions and "service connection" in questions
            if use == "mixed":
                assert "small house" in questions and "What work" in questions

        for query in ("building permit", "contact", "application", "pluming", "alterations",
                      "fees", "zoning", "inspections"):
            result = invoke("lookup", query=f"{city.upper()} {query}", municipality=city,
                            building_use="house", **dates)
            assert result["status"] == "matched"
            hits = result["matches"]
            assert 1 <= len(hits) <= 3
            assert len({hit["url"] for hit in hits}) == len(hits)
            assert all(hit["authority"] == authority and hit["status"] == "unknown" for hit in hits)
            assert hits[0]["source_id"] == topics.get(query, directory)
            if query in ("building permit", "contact"):
                assert url in {hit["url"] for hit in hits}
            assert result["questions"] and len(set(result["questions"])) == len(result["questions"])

        for place in (city[:-1], "Milton", f"{city}/Toronto"):
            route = invoke("route_project", municipality=place, **dates)
            assert not route["sources"] and "municipality" in route["questions"][0]
            result = invoke("lookup", query="permit", municipality=place)
            assert not result["matches"] and result["status"] == "clarify"

    return check


@pytest.fixture
def io_guard(tmp_path_factory):
    """Abort a real console process on network access or a read of the test canary."""
    directory = tmp_path_factory.mktemp("guard")
    (directory / "sitecustomize.py").write_text("""
import os
import sys

def audit(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto", "http.client.connect"):
        os._exit(90)
    if event == "open" and "private-canary" in str(args[0]):
        os._exit(91)

sys.addaudithook(audit)
""")
    return {"PYTHONPATH": str(directory), "PYTHONDONTWRITEBYTECODE": "1"}
