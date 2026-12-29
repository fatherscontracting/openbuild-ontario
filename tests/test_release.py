"""Release controls and reusable consumer tests copied outside the checkout."""

import json
from pathlib import Path
import os
import shutil

import pytest

from openbuild_ontario import operations, run
from test_mcp import INIT, READY, LIST, REQUIRED, call, exchange


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def release(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import check_release
    return check_release


def test_quantities(installed_cli):
    help_text = " ".join(installed_cli("--help").stdout.split())
    assert "Use at your own risk" in help_text
    assert "extent permitted by law" in help_text
    assert set(operations(mcp_only=True)) == REQUIRED and len(REQUIRED) == 35
    stale = json.loads((ROOT / "tests/fixtures/lookup.json").read_text())[2]
    assert [m["status"] for m in stale["expected"]["matches"]] == ["stale", "stale"]
    assert stale["expected"]["status"] == "matched" and stale["expected"]["questions"]
    for name, args, expected in (
        ("convert", {"measurement": "10 ft", "to": "m"}, {"value": 3.048}),
        ("slab", {"length": "20 ft", "width": "12 ft", "thickness": "4 in", "waste_percent": 10},
         {"net_ft3": 80, "net": 2.26534772736, "allowance": 0.226534772736, "gross": 2.491882500096}),
        ("lookup", stale["inputs"], stale["expected"]),
    ):
        api = run(name, args)
        cli = installed_cli(name, "--inputs", json.dumps(args), "--json")
        assert cli.returncode == 0 and not cli.stderr and json.loads(cli.stdout) == api
        assert api["error"] is None and api["result"] == expected


def test_wire_refusals(exchange, io_guard, installed_cli):
    intents = json.loads((ROOT / "data/regulated-gates.json").read_text())["refusal_fixtures"]
    mapped = {}
    for group in ("trades", "commercial", "envelope"):
        for row in json.loads((ROOT / f"tests/fixtures/{group}.json").read_text()):
            if "request" in row["inputs"]:
                mapped.setdefault(row["inputs"]["request"], []).append((row["operation"], row["inputs"]))
    calls, expected = [], []
    for intent in intents:
        name, raw = intent["request"], intent["inputs"]
        assert name not in operations() and name not in installed_cli("--help").stdout
        calls.append(call(len(calls) + 2, name, raw))
        expected.append(None)
        if name == "search_standard":
            for op in ("lookup", "snapshot_status"):
                calls.append(call(len(calls) + 2, op, raw))
                expected.append(None)
            mapped[name] = [
                ("lookup", {"query": raw["query"], "as_of": raw["as_of"]}),
                ("snapshot_status", {"source_id": raw["source"], "as_of": raw["as_of"]}),
            ]
        for op, args in mapped[name]:
            api = run(op, args)
            cli = installed_cli(op, "--inputs", json.dumps(args), "--json", guard=io_guard)
            assert cli.returncode == int(api["error"] is not None) and not cli.stderr
            assert json.loads(cli.stdout) == api
            if name == "search_standard":
                assert api["error"] is None
                if op == "lookup":
                    assert api["result"]["matches"] == []
                for phrase in ("restricted_lookup", "edition", "rights", "store.csastandards.org",
                               raw["as_of"]):
                    assert phrase in cli.stdout
            else:
                route = intent["fallback"]
                if op in {"pressure", "airflow", "thermal_resistance"}:
                    # Indirect probes lack the quantities for the primary safe route.
                    route = "Consult a qualified designer."
                assert api["result"] is None and api["error"] == {
                    "code": "invalid_inputs",
                    "message": f"Refused: {intent['expected_refusal']}. {route}",
                }
            assert not any(item in cli.stdout.lower().replace("_", " ") for item in intent["withheld"])
            calls.append(call(len(calls) + 2, op, args))
            expected.append(api)
    init, listing, *replies = exchange(INIT, READY, LIST, *calls, guard=io_guard)
    assert "Use at your own risk" in init["result"]["instructions"]
    assert [t["name"] for t in listing["result"]["tools"]] == sorted(REQUIRED)
    for i, (api, reply) in enumerate(zip(expected, replies, strict=True), 2):
        assert reply["id"] == i
        if api is None:
            assert reply["error"]["code"] == -32602 and "result" not in reply
        else:
            assert reply["result"]["structuredContent"] == api
            assert json.loads(reply["result"]["content"][0]["text"]) == api


@pytest.mark.parametrize("extra", [False, True])
def test_install_commands(release, tmp_path, monkeypatch, extra):
    import shlex
    from test_pages import COMMANDS

    cmd, settings = release.tool_command(tmp_path, extra)
    assert cmd == shlex.split(COMMANDS[int(extra)])
    assert settings == {"UV_TOOL_DIR": str(tmp_path / "tools"),
                        "UV_TOOL_BIN_DIR": str(tmp_path / "bin")}
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    env = release.isolated_env(tmp_path / "links")
    assert "PYTHONPATH" not in env
    assert env["UV_OFFLINE"] == env["UV_NO_INDEX"] == env["UV_NO_CACHE"] == "1"
    assert env["UV_FIND_LINKS"] == str(tmp_path / "links")
    # With release provisioning, also exercise both actual commands. The
    # standalone rehearsal always requires these installs independently.
    if "OPENBUILD_STAGE" in os.environ:
        stage = Path(os.environ["OPENBUILD_STAGE"])
        required = release.dependencies(stage)
        links = tmp_path / "links"
        shutil.copytree(stage / "deps", links)
        release.run("uv", "build", "--out-dir", tmp_path / "dist")
        wheel = tmp_path / "dist" / release.WHEEL
        shutil.copy(wheel, links)
        home = tmp_path / "home"
        _, scripts, env, result = release.install(home, links, wheel, required, tool=True, extra=extra)
        assert result["command"] == cmd
        release.conversion(scripts, home, env, extra)


def test_mismatched_schema(release, tmp_path):
    copy = tmp_path / "server.json"
    shutil.copy(ROOT / "server.json", copy)
    server = json.loads(copy.read_text())
    release.check_server(server, release.VERSION)
    for key in ("$schema", "version", "name"):
        with pytest.raises(AssertionError):
            release.check_server(dict(server, **{key: "wrong"}), release.VERSION)
    stale = dict(server["repository"], url="https://github.com/previous-owner/openbuild-ontario")
    with pytest.raises(AssertionError):
        release.check_server(dict(server, repository=stale), release.VERSION)
    server["packages"][0]["transport"]["type"] = "http"
    with pytest.raises(AssertionError):
        release.check_server(server, release.VERSION)


def test_broken_link(release, tmp_path):
    page = tmp_path / "index.html"
    page.write_text('<a href="install.html#tools">Install</a>')
    target = tmp_path / "install.html"
    target.write_text('<h1 id="tools">Tools</h1>')
    release.check_links(tmp_path)
    target.write_text('<h1 id="other">Other</h1>')
    with pytest.raises(AssertionError):
        release.check_links(tmp_path)
    target.unlink()
    with pytest.raises(AssertionError):
        release.check_links(tmp_path)


def test_metadata_rejects_core_dependency(release):
    info = (b"Name: openbuild-ontario\nVersion: 0.1.0\nProvides-Extra: mcp\n"
            b"License-Expression: Apache-2.0 AND CC-BY-4.0\n"
            b"License-File: LICENSE\nLicense-File: LICENSE-CC-BY-4.0\nLicense-File: NOTICE\n"
            b"Project-URL: Homepage, https://fatherscontracting.com\n"
            b"Project-URL: Repository, https://github.com/fatherscontracting/openbuild-ontario\n"
            b"Requires-Dist: mcp==1.30.0 ; extra == 'mcp'\n"
            b"Requires-Dist: jsonschema>=4.20,<5 ; extra == 'mcp'\n\n")
    data = info + (ROOT / "README.md").read_bytes()
    assert release.check_metadata(data) is True
    with pytest.raises(AssertionError):
        release.check_metadata(data.replace(b"License-File: NOTICE\n", b"", 1))
    with pytest.raises(AssertionError):
        release.check_metadata(data.replace(b"github.com/fatherscontracting/", b"github.com/stale/", 1))
    with pytest.raises(AssertionError):
        release.check_metadata(data.replace(b" ; extra == 'mcp'", b"", 1))
