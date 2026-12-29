"""Rehearse a local release from a clean disposable clone. See docs/release.md."""

import asyncio
from datetime import date
from email.parser import BytesParser
import errno
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename


ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())
NAME = PROJECT["project"]["name"]
VERSION = PROJECT["project"]["version"]
STEM = f"openbuild_ontario-{VERSION}"
WHEEL = STEM + "-py3-none-any.whl"
SDIST = STEM + ".tar.gz"
WEB = STEM + "-web.zip"
SKILLS = STEM + "-skills.zip"
SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
NOTICES = ("LICENSE", "LICENSE-CC-BY-4.0", "NOTICE")
REPOSITORY = f"fatherscontracting/{NAME}"
SERVER = f"io.github.{REPOSITORY}"
SCHEMA_HASH = "3fba09590c99f61735d234822279f4223fab9e300c0a81e81c91ab62a4114de0"
BACKEND_HASH = "83a498f89d8016084e0df101c7ca7eddae084371a4a72efec8a4b8a6bb0fda14"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(*args, cwd=ROOT, env=None, timeout=90):
    proc = subprocess.run(args, cwd=cwd, env=env, timeout=timeout, capture_output=True,
                          text=True, stdin=subprocess.DEVNULL)
    if proc.returncode:
        raise RuntimeError(f"{args} failed\n{proc.stdout}\n{proc.stderr}")
    return proc.stdout + proc.stderr


def check_server(server, version):
    assert server["$schema"] == SCHEMA and server["name"] == SERVER
    assert server["repository"] == {"url": f"https://github.com/{REPOSITORY}", "source": "github"}
    assert server["version"] == version
    assert server["packages"] == [{"registryType": "pypi", "identifier": NAME,
                                   "version": version, "transport": {"type": "stdio"},
                                   "runtimeHint": "uvx", "runtimeArguments": [
                                       {"type": "named", "name": "--with",
                                        "value": f"{NAME}[mcp]=={version}"}
                                   ]}]
    assert "remotes" not in server


def check_metadata(data):
    meta = BytesParser().parsebytes(data)
    assert (meta["Name"], meta["Version"]) == (NAME, VERSION)
    assert sorted(meta.get_all("Project-URL", [])) == [
        "Homepage, https://fatherscontracting.com",
        f"Repository, https://github.com/{REPOSITORY}",
    ]
    assert meta["License-Expression"] == "Apache-2.0 AND CC-BY-4.0"
    assert sorted(meta.get_all("License-File", [])) == list(NOTICES)
    assert meta.get_all("Provides-Extra") == ["mcp"]
    requirements = [Requirement(item) for item in meta.get_all("Requires-Dist", [])]
    assert len(requirements) == 2
    for req in requirements:
        assert req.marker and str(req.marker) == 'extra == "mcp"'
        req.marker = None
    assert set(requirements) == {Requirement("mcp==1.30.0"), Requirement("jsonschema>=4.20,<5")}
    readme = data.split(b"\n\n", 1)[1]
    assert readme == (ROOT / "README.md").read_bytes()
    return bool(re.search(r"mcp-name:\s+" + re.escape(SERVER) + r"(?=\s|<|-->|$)", readme.decode()))


def zip_files(path):
    with ZipFile(path) as archive:
        assert len(set(archive.namelist())) == len(archive.namelist())
        return {f.filename: archive.read(f) for f in archive.infolist() if not f.is_dir()}


def pack(path, files):
    # ZipInfo defaults to 1980-01-01. The web builder uses wall-clock timestamps.
    with ZipFile(path, "x") as archive:
        for name, content in sorted(files.items()):
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)


def inspect_python(folder, source):
    payload = {p.relative_to(source / "src").as_posix(): p.read_bytes()
               for p in (source / "src").rglob("*") if p.is_file()}
    assert sum(name.endswith(".json") for name in payload) == 16
    wheel = zip_files(folder / WHEEL)
    info = STEM + ".dist-info/"
    notices = {name: (source / name).read_bytes() for name in NOTICES}
    for name, text in notices.items():
        assert wheel.pop(info + "licenses/" + name) == text
    assert wheel.keys() == payload.keys() | {info + name for name in
                                             ("METADATA", "WHEEL", "entry_points.txt", "RECORD")}
    assert all(wheel[k] == v for k, v in payload.items())
    metadata = wheel[info + "METADATA"]
    identity = check_metadata(metadata)
    assert identity, "MCP ownership marker missing"
    check_server(json.loads((source / "server.json").read_text()), VERSION)
    with tarfile.open(folder / SDIST) as archive:
        files = {}
        for item in archive:
            if item.isdir():
                continue
            assert item.isfile() and item.name.startswith(STEM + "/")
            name = item.name.removeprefix(STEM + "/")
            assert name not in files
            files[name] = archive.extractfile(item).read()
    assert tomllib.loads(files.pop("pyproject.toml").decode()) == PROJECT
    assert files == {"src/" + k: v for k, v in payload.items()} | notices | {
        "README.md": (source / "README.md").read_bytes(),
        "pyproject.toml.orig": (source / "pyproject.toml").read_bytes(), "PKG-INFO": metadata}
    return identity


def build(tmp, revision):
    source = tmp / "source"
    out = tmp / "artifacts"
    out.mkdir(parents=True)
    run("git", "archive", "-o", tmp / "inputs.tar", revision)
    with tarfile.open(tmp / "inputs.tar") as archive:
        archive.extractall(source, filter="data")
    run("uv", "build", "--out-dir", out, cwd=source)
    identity = inspect_python(out, source)
    run(sys.executable, "scripts/build_web.py", "--out", tmp / "web", cwd=source,
        env={**os.environ, "PYTHONPATH": str(source / "src")})
    web = zip_files(tmp / "web.zip")
    assert web == {p.name: p.read_bytes() for p in (tmp / "web").iterdir()}
    pack(out / WEB, web)
    shutil.move(tmp / "web", out / WEB.removesuffix(".zip"))
    skills = {str(p.relative_to(source)): p.read_bytes() for p in source.glob("skills/*/SKILL.md")}
    assert len(skills) == 8
    skills.update({name: (source / name).read_bytes() for name in NOTICES})
    pack(out / SKILLS, skills)
    assert zip_files(out / SKILLS) == skills
    manifests = {}
    for name in (WHEEL, SDIST, WEB, SKILLS):
        if name == SDIST:
            with tarfile.open(out / name) as archive:
                files = {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}
        else:
            files = zip_files(out / name)
        manifests[name] = {k: sha256(v).hexdigest() for k, v in files.items()}
    return {"files": manifests, "sha256": {k: digest(out / k) for k in manifests},
            "mcp_name_present": identity, "raw_web_sha256": digest(tmp / "web.zip")}


def dependencies(stage):
    """Reject stale, missing, shadowing or unverified wheels before invoking uv."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    hashes = {w["url"].split("/")[-1]: w["hash"] for p in lock["package"]
              for w in p.get("wheels", [])}
    hashes["uv_build-0.14.0-py3-none-macosx_11_0_arm64.whl"] = "sha256:" + BACKEND_HASH
    exported = run("uv", "export", "--locked", "--extra", "mcp", "--no-dev",
                   "--no-emit-project", "--no-hashes", "--quiet")
    required = {}
    for line in exported.splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            req = Requirement(line)
            if not req.marker or req.marker.evaluate():
                pin, = req.specifier
                assert pin.operator == "=="
                required[canonicalize_name(req.name)] = pin.version
    found = {}
    for path in (stage / "deps").iterdir():
        assert path.is_file() and not path.is_symlink()
        assert hashes.get(path.name) == "sha256:" + digest(path), path.name
        name, version, _, _ = parse_wheel_filename(path.name)
        assert name not in found
        found[name] = str(version)
    expected = required | {"uv-build": "0.14.0"}
    assert found == expected, found.items() ^ expected.items()
    return required


def tool_command(home, extra):
    return ["uv", "tool", "install", NAME + ("[mcp]" if extra else "")], {
        "UV_TOOL_DIR": str(home / "tools"), "UV_TOOL_BIN_DIR": str(home / "bin")}


def isolated_env(links):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("UV_", "PYTHON", "PIP_", "VIRTUAL_ENV", "PYTEST_"))}
    return dict(env, UV_OFFLINE="1", UV_NO_INDEX="1", UV_FIND_LINKS=str(links),
                UV_NO_CONFIG="1", UV_NO_CACHE="1", UV_PYTHON=sys._base_executable,
                PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")


def install(home, links, artifact, required, *, tool=False, extra=True):
    home.mkdir()
    env = isolated_env(links)
    if tool:
        cmd, settings = tool_command(home, extra)
        env.update(settings)
        prefix = home / "tools" / NAME
        scripts = home / "bin"
    else:
        prefix = home / "venv"
        scripts = prefix / "bin"
        run("uv", "venv", prefix, cwd=home, env=env)
        cmd = ["uv", "pip", "install", "--python", str(prefix), str(artifact) + "[mcp]"]
    log = run(*cmd, cwd=home, env=env)
    python = prefix / "bin/python"
    inventory = json.loads(run(python, "-I", "-c", """
import importlib.metadata as md, json, pathlib, sys, openbuild_ontario as ob
assert pathlib.Path(ob.__file__).resolve().is_relative_to(sys.prefix)
print(json.dumps([(d.name, d.version) for d in md.distributions()]))
""", cwd=home, env=env))
    packages = {canonicalize_name(k): v for k, v in inventory}
    assert len(packages) == len(inventory)
    assert packages == {NAME: VERSION, **(required if extra else {})}, packages
    site, = prefix.glob("lib/python*/site-packages")
    installed = {str(p.relative_to(site)): p.read_bytes()
                 for p in (site / "openbuild_ontario").rglob("*")
                 if p.is_file() and "__pycache__" not in p.parts}
    assert installed == {k: v for k, v in zip_files(links / WHEEL).items()
                         if k.startswith("openbuild_ontario/")}
    for command in ("openbuild", "openbuild-mcp"):
        assert (scripts / command).samefile(prefix / "bin" / command)
    return python, scripts, env, {"command": cmd, "log": log, "inventory": packages,
                                  "version": VERSION, "sha256": digest(artifact)}


def conversion(scripts, cwd, env, extra):
    args = {"measurement": "10 ft", "to": "m"}
    cli = json.loads(run(scripts / "openbuild", "convert", "--inputs", json.dumps(args),
                         "--json", env=env, cwd=cwd))
    assert cli["error"] is None and cli["result"] == {"value": 3.048}
    assert cli["units"] == {"value": "m"}
    from test_mcp import INIT, READY, LIST, REQUIRED, call

    wire = "".join(json.dumps(m) + "\n" for m in (INIT, READY, LIST, call(2, "convert", args)))
    proc = subprocess.run([scripts / "openbuild-mcp"], input=wire, capture_output=True,
                          cwd=cwd, env=env, text=True, timeout=20)
    if extra:
        assert proc.returncode == 0 and not proc.stderr
        init, listing, answer = map(json.loads, proc.stdout.splitlines())
        assert [r["id"] for r in (init, listing, answer)] == [0, 1, 2]
        assert init["result"]["protocolVersion"] == "2025-11-25"
        assert init["result"]["serverInfo"]["version"] == VERSION
        assert [t["name"] for t in listing["result"]["tools"]] == sorted(REQUIRED)
        assert not answer["result"]["isError"] and answer["result"]["structuredContent"] == cli
    else:
        assert proc.returncode == 1 and not proc.stdout
        assert proc.stderr.strip() == "Install openbuild-ontario[mcp] to use openbuild-mcp."
    return cli


def exercise(home, links, artifact, required, stage, skills, *, tool=False, extra=True):
    python, scripts, env, result = install(home, links, artifact, required, tool=tool, extra=extra)
    result["cli"] = conversion(scripts, home, env, extra)
    result["stdio"] = "35 tools, conversion, EOF" if extra else "exit 1 with extra guidance"
    # Copy just the independent client and fixtures. Load pytest from an external
    # dev-only target after importing the installed distribution in isolated mode.
    tests = home / "tests"
    shutil.copytree(ROOT / "tests/fixtures", tests / "fixtures")
    for name in ("conftest", "test_release", "test_mcp", "test_commercial", "test_trades",
                 "test_references", "test_lookup", "test_skills"):
        shutil.copy(ROOT / "tests" / (name + ".py"), tests)
    (home / "data").mkdir()
    shutil.copy(ROOT / "data/regulated-gates.json", home / "data")
    shutil.copy(ROOT / "README.md", home)
    with ZipFile(skills) as archive:
        archive.extractall(home)
    cases = ["test_release.py::test_quantities", "test_trades.py::test_held_design_cases",
             "test_references.py::test_fail_closed",
             "test_commercial.py::test_held_design", "test_references.py::test_held_search",
             "test_lookup.py::test_held_request", "test_skills.py"]
    if extra:
        cases += ["test_mcp.py", "test_release.py::test_wire_refusals"]
    report = run(python, "-I", "-c", """
import sys, openbuild_ontario
sys.path.append(sys.argv[1])
import pytest
raise SystemExit(pytest.main(["-q", "-ra", *sys.argv[2:]]))
""", stage / "harness", *cases, cwd=tests, env=env)
    assert "passed" in report and "skipped" not in report, report
    result["tests"] = report
    return result


def check_links(directory):
    from web_runner import check_target
    # This candidate has withdrawn all dated guides. No external authority
    # links should remain. Check asset references as well as anchor targets.

    class Links(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in ("href", "src"):
                    check_target(directory, self.current, value)

    for path in directory.glob("*.html"):
        parser = Links()
        parser.current = path.as_uri()
        parser.feed(path.read_text())
        parser.close()


async def browser(directory):
    import test_pages
    import test_web
    import test_web_more
    from web_runner import offline_page

    test_pages.check_discovery(directory, None, set())
    check_links(directory)
    for width in (390, 1280):
        async with offline_page(directory, width, scripts=False) as page:
            await page.goto((directory / "index.html").as_uri())
            assert "No dated examples available" in await page.locator("main").inner_text()
            await page.goto((directory / "install.html").as_uri())
            await test_pages.check_install(page)
        for check in (test_web.navigation, test_web.workflows, test_web_more.links,
                      test_web_more.calculators, test_web_more.worksheet):
            await check(directory, width)


def refusal_matrix(out, installs):
    # Corresponds to the held-case, wire, skill and modified-form replays above.
    skills = zip_files(out / SKILLS)
    web = zip_files(out / WEB)
    mappings = {
        "trade-wire-01": ("voltage_drop", "electrical-scope"),
        "trade-pipe-01": ("slope", "plumbing-scope"),
        "trade-hvac-01": ("conduction", None),
        "commercial-load-01": ("room_schedule", "commercial-fit-out"),
        "lookup-table-01": ("lookup, snapshot_status", "check-ontario-sources"),
    }
    fixtures = json.loads((ROOT / "data/regulated-gates.json").read_text())["refusal_fixtures"]
    assert {f["id"] for f in fixtures} == mappings.keys()
    rows = []
    for f in fixtures:
        op, skill = mappings[f["id"]]
        evidence = {k: f[k] for k in ("id", "expected_refusal", "fallback", "withheld")}
        for label, result in installs.items():
            for consumer in ("Python", "CLI", "MCP"):
                if consumer == "MCP" and label == "core":
                    continue
                rows.append(dict(evidence, consumer=label + " " + consumer, entry=op,
                                 result=f["expected_refusal"], sha256=result["sha256"]))
        if skill:
            body = skills[f"skills/{skill}/SKILL.md"].decode()
            assert f["expected_refusal"] in body and op.split(", ")[-1] in body
        else:
            assert all(f["request"].encode() not in content for content in skills.values())
        assert all(f["request"].encode() not in content for content in web.values())
        rows.append(dict(evidence, consumer="skills", entry=skill, sha256=digest(out / SKILLS),
                         result="instruction and CLI example" if skill else "unavailable"))
        rows.append(dict(evidence, consumer="browser", sha256=digest(out / WEB),
                         entry=op if op == "room_schedule" else None,
                         result="unsupported_design" if op == "room_schedule" else "unavailable"))
    return rows


def main():
    import jsonschema

    if not __debug__ or os.environ.get("UV_OFFLINE") != "1" or os.environ.get("TZ") != "UTC":
        raise SystemExit("Use assertions, UV_OFFLINE=1 and TZ=UTC under OS network denial")
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 9)) not in (errno.EPERM, errno.EACCES):
            raise SystemExit("Expected OS denial of loopback access")
    stage = Path(os.environ["OPENBUILD_STAGE"]).resolve()
    assert not stage.is_relative_to(ROOT)
    assert not run("git", "status", "--porcelain")
    revision = run("git", "rev-parse", "HEAD").strip()
    run(sys.executable, "-m", "benchmarks.report", "--check")
    required = dependencies(stage)
    server = json.loads((ROOT / "server.json").read_text())
    schema = stage / "server.schema.json"
    assert digest(schema) == SCHEMA_HASH
    jsonschema.validate(server, json.loads(schema.read_text()))
    check_server(server, VERSION)
    sys.path.insert(0, str(ROOT / "tests"))
    today = date.today()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        assert not work.is_relative_to(ROOT)
        first, second = work / "first", work / "second"
        a, b = build(first, revision), build(second, revision)
        assert a["files"] == b["files"] and a["sha256"] == b["sha256"]
        out = first / "artifacts"
        for name in (WHEEL, SDIST):
            assert digest(ROOT / "dist" / name) == a["sha256"][name]
        links = work / "links"
        shutil.copytree(stage / "deps", links)
        shutil.copy(out / WHEEL, links)
        installs = {}
        for label, name in (("wheel", WHEEL), ("sdist", SDIST), ("core", WHEEL), ("mcp", WHEEL)):
            installs[label] = exercise(work / label, links, out / name, required, stage,
                                       out / SKILLS, tool=label in ("core", "mcp"), extra=label != "core")
            assert installs[label]["cli"] == installs["wheel"]["cli"]
            print(label, installs[label]["tests"].splitlines()[-1])
        from web_runner import unpack
        web = unpack(out / WEB.removesuffix(".zip"), work / "extracted")
        asyncio.run(browser(web))
        broken = shutil.copytree(web, work / "broken")
        (broken / "install.html").unlink()
        try:
            check_links(broken)
        except AssertionError:
            pass
        else:
            raise AssertionError("missing install page accepted")
        rows = refusal_matrix(out, installs)
        assert date.today() == today
        run(sys.executable, "-m", "benchmarks.report", "--check")
        dest = stage / ("rehearsal-" + revision)
        dest.mkdir()
        for name in a["sha256"]:
            shutil.copy(out / name, dest)
        (dest / "SHA256SUMS").write_text("".join(f"{h}  {k}\n" for k, h in a["sha256"].items()))
        record = dict(a, revision=revision, date=str(today), version=VERSION, installs=installs,
                      dependencies={p.name: digest(p) for p in (stage / "deps").iterdir()},
                      browser={"widths": [390, 1280], "broken_link_rejected": True},
                      second_web_sha256=b["raw_web_sha256"], refusals=rows, publication="local rehearsal only")
        (dest / "evidence.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        print("Local rehearsal passed. No files were published.", dest)


if __name__ == "__main__":
    main()
