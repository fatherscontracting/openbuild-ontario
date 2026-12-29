"""Replay the commands a host actually reads in each portable skill."""

import json
from pathlib import Path
import re
import shlex

import pytest

from openbuild_ontario import operations, run


HERE = Path(__file__).parent
SKILLS = HERE.parent / "skills"


def case(group, index):
    return json.loads((HERE / "fixtures" / f"{group}.json").read_text(encoding="utf-8"))[index]


BATHROOM = case("routing", 0)
BASEMENT = {
    "operation": "route_project",
    "inputs": {**BATHROOM["inputs"], "scope": ["alteration", "plumbing", "electrical"]},
}
CITY_ONLY = {
    "operation": "route_project",
    "inputs": {"municipality": "Toronto", "as_of": "2026-12-28"},
}
RATE_ONLY = {
    "operation": "flow", "inputs": {"flow": "10 L/min"}, "error": "invalid_inputs", "units": {},
}

# Include negative examples and successful calls with incomplete evidence.
EXAMPLES = {
    "estimate-materials": [case("concrete", 12), case("finishes", 3), case("materials", 0),
                           case("concrete", 7)],
    "compare-bids": [case("estimating", 10), case("estimating", 9)],
    "check-ontario-sources": [case("lookup", 1), case("references", 0), case("references", 1)],
    "prepare-toronto-permit": [BATHROOM, CITY_ONLY],
    "plan-basement": [BASEMENT, case("routing", 4)],
    "commercial-fit-out": [case("commercial", i) for i in (1, 0, 3, 4)] + [case("routing", 1)],
    "plumbing-scope": [case("trades", 0), RATE_ONLY, case("trades", 7), case("routing", 2)],
    "electrical-scope": [case("trades", i) for i in (11, 14, 21)] + [BATHROOM],
}


def test_skill_inventory():
    assert {path.name for path in SKILLS.iterdir()} == EXAMPLES.keys()
    readme = (HERE.parent / "README.md").read_text(encoding="utf-8")
    for slug in EXAMPLES:
        assert f"](skills/{slug}/SKILL.md)" in readme


@pytest.mark.parametrize("slug", EXAMPLES)
def test_portable_skill(slug):
    folder = SKILLS / slug
    path = folder / "SKILL.md"
    assert list(folder.iterdir()) == [path] and not path.is_symlink()
    # A narrow YAML subset for these standalone files. No parser dependency.
    start, name, description, end, body = path.read_text(encoding="utf-8").split("\n", 4)
    assert start == end == "---"
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug) and len(slug) <= 64
    assert name == f"name: {slug}"
    assert description.startswith('description: "')
    summary = json.loads(description.removeprefix("description: "))
    assert summary.strip() and len(summary) <= 1024
    assert body.lstrip().startswith("# ") and re.search(r"^1\. \S", body, re.MULTILINE)
    # No external dependencies or paths that break when copying just one folder.
    assert "](" not in body and "../" not in body
    for term in ("Use at your own risk", "to the extent permitted by law",
                 "local MCP", "structuredContent", "provenance", "read-only",
                 "withhold unverified", "Never bypass a refusal", "restricted text"):
        assert term in body
    if any(row["operation"] in {"snapshot_status", "lookup", "route_project"}
           for row in EXAMPLES[slug]):
        for term in ("as_of", "event_date", "checked_on", "stale", "gaps",
                     "omit source IDs, links and status"):
            assert term in body


def invoke(installed_cli, op, raw):
    assert op in operations(mcp_only=True)
    command = installed_cli(op, "--inputs", raw, "--json")
    envelope = json.loads(command.stdout)
    assert envelope == run(op, json.loads(raw))
    assert command.returncode == int(envelope["error"] is not None)
    assert not command.stderr
    return envelope


@pytest.mark.parametrize("slug", EXAMPLES)
def test_skill_examples(slug, installed_cli):
    text = (SKILLS / slug / "SKILL.md").read_text(encoding="utf-8")
    block, = re.findall(r"```sh\n(.*?)\n```", text, re.DOTALL)
    for line, row in zip(block.splitlines(), EXAMPLES[slug], strict=True):
        program, op, flag, raw, output = shlex.split(line)
        assert (program, op, flag, output) == ("openbuild", row["operation"], "--inputs", "--json")
        assert json.loads(raw) == row["inputs"]
        envelope = invoke(installed_cli, op, raw)
        result = envelope["result"]
        if row is BASEMENT:
            assert result["sources"] == BATHROOM["expected"]["sources"]
            assert any("water connections" in q for q in result["questions"])
            assert any("ESA" in q for q in result["questions"])
        elif row is CITY_ONLY:
            assert result["sources"].keys() == {"toronto-contact", "building-adoption"}
            assert result["event_date"] is None and "What is the event date?" in result["questions"]
        elif "error" in row:
            assert result is None and envelope["error"]["code"] == row["error"]
            if "request" in row["inputs"]:
                assert "unsupported_design" in envelope["error"]["message"]
                assert "unsupported_design" in text
        else:
            assert envelope["error"] is None and envelope["units"] == row["units"]
            assert result == row["expected"]


def test_basement_source_expiry(installed_cli):
    args = dict(BASEMENT["inputs"], as_of="2026-12-29")
    result = invoke(installed_cli, "route_project", json.dumps(args))["result"]
    assert result["event_date"] == "2026-12-31"
    assert result["sources"].keys() == {
        "toronto-contact", "toronto-house", "esa-notification", "building-adoption",
    }
    for item in result["sources"].values():
        assert item["status"] == "stale" and item["gaps"] and item["url"].startswith("https://")
