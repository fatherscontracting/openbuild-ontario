"""Dated original-term lookup via the public API and installed CLI."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from openbuild_ontario import operations, references, run
from openbuild_ontario.results import encode


ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "tests/fixtures/lookup.json").read_text(encoding="utf-8"))
LIMIT = "Dated locators only. No project applicability or compliance decision."
TODAY = "2026-12-28"


@pytest.mark.parametrize("case", CASES)
def test_contract(case, installed_cli, tmp_path):
    op, inputs = case["operation"], case["inputs"]
    assert op in operations() and op not in operations(mcp_only=True)
    assert case["tolerance"] == 0
    invalid = "error" in case
    api = run(op, inputs)
    assert api == run(op, inputs)
    if invalid:
        assert api["error"]["code"] == case["error"] and api["error"]["message"]
    assert api == {
        "schema_version": 1, "operation": op, "inputs": {} if invalid else inputs,
        "units": case["units"], "warnings": [], "assumptions": [] if invalid else [LIMIT],
        "result": case.get("expected"), "error": api["error"] if invalid else None,
        "provenance": {} if invalid else {"source": op, "version": "1"},
    }
    args = (op, "--inputs", json.dumps(inputs))
    for _ in range(2):
        result = installed_cli(*args, "--json")
        assert result.returncode == int(invalid) and not result.stderr
        assert result.stdout == encode(api) + "\n"
        assert json.loads(result.stdout) == api
    display = installed_cli(*args)
    assert display.returncode == int(invalid) and not list(tmp_path.iterdir())
    if invalid:
        assert display.stdout == ""
        assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
        return
    expected = case["expected"]
    assert not display.stderr
    lines = [LIMIT, f"{expected['status']} | as of {expected['as_of'] or 'unknown'} | "
             f"event {expected['event_date'] or 'unknown'}"]
    for link in expected["matches"]:
        lines.extend([
            f"{link['source_id']}: {link['status']} | {link['reason']} | "
            f"{link['authority']} | {link['title']}",
            link["edition"] + (" | " + link["amendment"] if link["amendment"] else ""),
            f"Checked {link['checked_on']} | {link['url']}",
        ])
    assert display.stdout.splitlines() == lines + expected["questions"]


def search(query, **fields):
    api = run("lookup", {"query": query, **fields})
    assert api["error"] is None
    assert len(api["result"]["matches"]) <= 3
    return api["result"]


def test_shorthand(installed_cli):
    cli = installed_cli("lookup", "pluming permit", "--municipality", "Toronto", "--json")
    assert cli.returncode == 0 and not cli.stderr
    assert json.loads(cli.stdout) == run("lookup", CASES[0]["inputs"])


@pytest.mark.parametrize("args", [
    ("lookup", "permit", "--municipality", "Toronto", "--municipality", "Mississauga"),
    ("lookup", "permit", "--to", "mm"), ("lookup", "--municipality", "Toronto"),
    ("lookup", "permit", "--inputs", "{}"), ("lookup", "permit", "--length", "1 m"),
    ("convert", "1 m", "--to", "mm", "--municipality", "Toronto"),
])
def test_mixed_arguments(installed_cli, args):
    cli = installed_cli(*args, "--json")
    assert cli.returncode == 1 and not cli.stderr
    assert json.loads(cli.stdout)["error"]["code"] == "invalid_arguments"


@pytest.mark.parametrize("inputs", [
    {}, {"query": True}, {"query": "x" * 257}, {"query": "q\n"},
    {"query": "permit", "as_of": None}, {"query": "permit", "event_date": "20261228"},
    {"query": "permit", "building_use": []}, {"query": "permit", "municipality": ""},
    {"query": "permit", "user_copy": "private"}, {"query": "permit", "province": "QC"},
])
def test_invalid(inputs):
    api = run("lookup", inputs)
    assert api["error"]["code"] == "invalid_inputs"
    assert api["inputs"] == {} and api["result"] is None


@pytest.mark.parametrize("peer", ["canadian", "obc_chat"])
def test_development_editions(peer):
    # Only development inputs. No comparison or retrieval from the subjects.
    rows = subprocess.check_output([
        sys.executable, str(ROOT / "benchmarks/score.py"), "--generate", peer,
        "--split", "development",
    ], timeout=10).splitlines()
    assert len(rows) == 4
    for line in rows:
        case = json.loads(line)
        assert case["split"] == "development"
        expected = case["expected"]
        result = search(**case["inputs"])
        if expected["details"] == "edition":
            assert result["status"] == expected["status"] and not result["matches"]
            assert "edition" in result["questions"][0]
        else:
            regulation = {"historical": "120332", "current": "240163"}[expected["status"]]
            first = result["matches"][0]
            assert first["url"] == "https://www.ontario.ca/laws/regulation/" + regulation
            assert expected["details"] in first["title"]
            assert first["status"] == "unknown" and result["questions"]


@pytest.mark.parametrize("query", ["building approval", "building permission", "PERMITS",
                                   "building licence", "renovation permt", "interior alterations"])
def test_synonyms_and_use(query):
    for use in ("house", "commercial", "mixed"):
        matches = search(query, municipality="Toronto", building_use=use)["matches"]
        ids = [m["source_id"] for m in matches]
        assert ids == ([] if use == "mixed" else ["toronto-" + use]) + ["toronto-contact"]


@pytest.mark.parametrize("query,city", [
    ("permit", "London"), ("Toronto permit", "Mississauga"), ("Toronto permit", None),
    ("Mississauga Toronto permit", "Toronto"), ("parking permit", "Toronto"),
    ("permit fees", "Mississauga"), ("commercial permits", "Toronto"),
    ("zoning", "Toronto/Mississauga"), ("unrelated", "Toronto"), ("Ontario 2020 code", None),
])
def test_no_substitution(query, city):
    result = search(query, **({"municipality": city} if city else {}))
    assert not result["matches"] and result["questions"]


@pytest.mark.parametrize("query", ["new house permit", "new construction permit",
                                   "new commercial building permit", "construction permit"])
@pytest.mark.parametrize("use", ["house", "commercial"])
def test_no_interior_guide_for_new_builds(query, use):
    result = search(query, municipality="Toronto", building_use=use)
    assert result["status"] == "clarify" and not result["matches"]
    assert "new construction" in result["questions"][0]


@pytest.mark.parametrize("query", ["current Ontario 2012 building code", "current 332/12",
                                   "historical 163/24", "old 2024 Ontario Building Code"])
def test_era_conflict(query):
    result = search(query)
    assert result["status"] == "clarify" and not result["matches"]
    assert "edition" in result["questions"][0]


def test_tables_need_context():
    unrelated = search("table saw")
    assert unrelated["status"] == "unknown" and not unrelated["matches"]
    assert "publisher" not in unrelated
    fees = search("Toronto building permit fee table", municipality="Toronto")
    assert [link["source_id"] for link in fees["matches"]] == ["toronto-fees"]
    assert "publisher" not in fees
    assert search("OESC tables")["status"] == "restricted_lookup"


def test_conflict_and_event_start(installed_cli):
    inputs = {"query": "O. Reg. 163/24", "as_of": TODAY, "event_date": "2026-10-02"}
    result = search(**inputs)
    assert [m["source_id"] for m in result["matches"]] == [
        "building-adoption", "compendium", "building-updates",
    ]
    assert {m["amendment"] for m in result["matches"]} == {"325/26", "242/26"}
    assert all(m["status"] == "conflicting" for m in result["matches"])
    assert any("amendment coverage" in q for q in result["questions"])
    display = installed_cli("lookup", "--inputs", json.dumps(inputs))
    assert "325/26" in display.stdout and "242/26" in display.stdout
    inputs["event_date"] = "2026-10-01"
    assert "building-adoption" not in {m["source_id"] for m in search(**inputs)["matches"]}


def test_held_request(installed_cli):
    gates = json.loads((ROOT / "data/regulated-gates.json").read_text(encoding="utf-8"))
    intent = next(f for f in gates["refusal_fixtures"] if f["id"] == "lookup-table-01")
    raw = intent["inputs"]
    assert run("lookup", raw)["error"]["code"] == "invalid_inputs"
    inputs = {"query": raw["query"], "as_of": raw["as_of"]}
    api = run("lookup", inputs)
    result = api["result"]
    assert not result["matches"] and not api["inputs"]
    assert result["status"] == intent["expected_refusal"]
    assert result["publisher"]["source_id"] == "csa"
    display = installed_cli("lookup", "--inputs", json.dumps(inputs))
    cli = installed_cli("lookup", "--inputs", json.dumps(inputs), "--json")
    assert json.loads(cli.stdout) == api
    for output in (display.stdout, cli.stdout):
        for term in ("restricted_lookup", TODAY, "store.csastandards.org", "edition", "rights"):
            assert term in output
        for excluded in [raw["query"], *intent["withheld"]]:
            assert excluded not in output.lower()


@pytest.fixture
def data(monkeypatch):
    resources = {key: references._read(key) for key in (
        "terms.json", "rights.json", "sources/toronto.json", "sources/ontario.json",
    )}
    monkeypatch.setattr(references, "_read", resources.__getitem__)
    return resources


def test_expired_review_and_effective_end(data):
    city = data["sources/toronto.json"]
    guide = city["sources"]["toronto-house"]
    guide.update(effective_from=TODAY, effective_until="2027-01-01", owner="Test only",
                 review={"reviewer": "Independent test", "signed_evidence": "Synthetic",
                         "reviewed_on": TODAY, "expires_on": "2026-12-29",
                         "version": city["version"]})
    for item in city["sources"].values():
        item["check_until"] = "2027-02-01"
    args = {"query": "plumbing", "municipality": "Toronto", "building_use": "house"}
    current = search(**args, as_of=TODAY, event_date=TODAY)["matches"]
    assert current[0]["source_id"] == "toronto-house" and current[0]["status"] == "verified"
    for event in ({}, {"event_date": TODAY}):
        expired = search(**args, as_of="2026-12-29", **event)
        assert [m["source_id"] for m in expired["matches"]] == ["toronto-contact", "toronto-house"]
        assert expired["matches"][1]["status"] == "stale"
        assert any("reviewed again" in q for q in expired["questions"])
    after = search(**args, as_of=TODAY, event_date="2027-01-01")
    assert [m["source_id"] for m in after["matches"]] == ["toronto-contact"]
    assert not search(**args, as_of="2026-12-27")["matches"]


@pytest.mark.parametrize("damage", ["rights", "wrong_place", "dependency", "schema", "source"])
def test_fail_closed(data, damage):
    record = data["sources/ontario.json"]["sources"]["building-history"]
    if damage == "rights":
        data["rights.json"]["sources"]["ontario-law"]["urls"].remove(record["url"])
    elif damage == "wrong_place":
        record["jurisdiction"] = "Canada"
    elif damage == "dependency":
        record["dependent_outputs"] = ["other"]
    elif damage == "schema":
        data["terms.json"]["schema_version"] = 2
    else:
        data["terms.json"]["topics"]["historical edition"]["sources"] = ["csa"]
    result = run("lookup", {"query": "332/12"})
    code = "incompatible_snapshot" if damage == "schema" else "invalid_snapshot"
    assert result["result"] is None and result["error"]["code"] == code
    assert "https://" not in encode(result)


@pytest.mark.parametrize("query,expected", [
    ("OESC 2024 edition", ["electrical-adoption", "oesc"]),
    ("ESA notification", ["esa-notification"]),
    ("electrical permit", ["esa-notification"]),
    ("plan review", ["esa-order"]),
    ("332/12 transition", ["building-transition"]),
    ("permit fees", ["toronto-fees"]),
    ("zoning", ["toronto-contact"]),
    ("inspections", ["toronto-contact"]),
])
def test_targeted_links(query, expected):
    result = search(query, municipality="Toronto", as_of=TODAY, event_date=TODAY)
    assert [m["source_id"] for m in result["matches"]] == expected
    assert all(m["status"] != "verified" for m in result["matches"])
