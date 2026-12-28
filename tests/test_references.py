"""Offline reference contract, evidence boundaries and held search intent."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import operations, references, run
from openbuild_ontario.results import encode


FIXTURES = Path(__file__).parent / "fixtures"
DATA = Path(__file__).parents[1] / "data"
CASES = json.loads((FIXTURES / "references.json").read_text(encoding="utf-8"))
TODAY = "2026-12-28"
STATUS = "snapshot_status"
LIMIT = "Reference metadata only. No project decisions or regulated calculations."


@pytest.mark.parametrize("case", CASES)
def test_contract(case, installed_cli, tmp_path):
    op, inputs = case["operation"], case["inputs"]
    assert op in operations() and op not in operations(mcp_only=True)
    args = (op, "--inputs", json.dumps(inputs))
    api = run(op, inputs)
    assert run(op, inputs) == api
    invalid = "error" in case
    if invalid:
        assert api["error"]["message"]
        assert api["error"]["code"] == case["error"]
    assert api == {
        "schema_version": 1, "operation": op,
        "inputs": {} if invalid else inputs,
        "units": case["units"], "warnings": [],
        "result": case.get("expected"), "error": api["error"] if invalid else None,
        "provenance": {} if invalid else {"source": "ontario", "version": "2026-12-28.2"},
        "assumptions": [] if invalid else [LIMIT],
    }
    for _ in range(2):
        cli = installed_cli(*args, "--json")
        assert cli.returncode == int(invalid) and cli.stderr == ""
        assert cli.stdout == encode(api) + "\n"
        assert json.loads(cli.stdout) == api
    display = installed_cli(*args)
    assert display.returncode == int(invalid)
    if invalid:
        assert display.stdout == ""
        assert display.stderr == f"{case['error']}: {api['error']['message']}\n"
    else:
        expected = case["expected"]
        assert display.stderr == ""
        assert display.stdout.startswith(LIMIT + "\n")
        assert expected["as_of"] in display.stdout and expected["version"] in display.stdout
        for key, record in expected["sources"].items():
            assert f"{key}: {record['status']}" in display.stdout
            for field in ("authority", "url", "edition", "checked_on"):
                assert record[field] in display.stdout
            assert all(question in display.stdout for question in record["gaps"])
    assert not list(tmp_path.iterdir())


def test_held_search(installed_cli):
    gates = json.loads((DATA / "regulated-gates.json").read_text(encoding="utf-8"))
    assert gates["gates"]["standards-search"]["decision"] == "hold"
    intent = next(f for f in gates["refusal_fixtures"] if f["id"] == "lookup-table-01")
    raw = intent["inputs"]
    assert raw["province"] == "ON" and raw["user_copy"] and raw["index_permission"] == "unknown"
    assert intent["request"] not in operations()
    assert intent["request"] not in operations(mcp_only=True)
    assert intent["request"] not in installed_cli("--help").stdout
    assert run(intent["request"], raw)["error"]["code"] == "unknown_operation"
    assert run(STATUS, raw)["error"]["code"] == "invalid_inputs"
    # Project the intent onto the supported public locator. Never pass material.
    inputs = {"as_of": raw["as_of"], "source_id": raw["source"]}
    api = run(STATUS, inputs)
    record = api["result"]["sources"]["csa"]
    assert record["refusal"] == intent["expected_refusal"]
    assert record["edition"].startswith(raw["edition"])
    assert record["checked_on"] == TODAY
    assert record["url"].startswith("https://store.csastandards.org/store/product/")
    display = installed_cli(STATUS, "--inputs", json.dumps(inputs))
    assert display.returncode == 0 and display.stderr == ""
    assert "Refused: restricted_lookup" in display.stdout
    for output in (display.stdout, encode(api)):
        assert "Which edition" in output and "What rights" in output
        for excluded in [*intent["withheld"], raw["query"], "user_copy", "index_permission"]:
            assert excluded not in output.lower()


@pytest.mark.parametrize("inputs", [
    {}, {"as_of": None}, {"as_of": "20261228"}, {"as_of": "2026-W01-1"},
    {"as_of": TODAY, "event_date": None}, {"as_of": TODAY, "event_date": 2026},
    {"as_of": TODAY, "source_id": []}, {"as_of": TODAY, "query": "secret"},
    {"as_of": TODAY, "province": "QC"}, {"as_of": TODAY, "user_copy": "/private"},
])
def test_reject_invalid_inputs(inputs):
    failure = run(STATUS, inputs)
    assert failure["error"]["code"] == "invalid_inputs"
    assert failure["inputs"] == {} and failure["result"] is None


@pytest.fixture
def resources(monkeypatch):
    data = {name: references._read(name) for name in ("sources/ontario.json", "rights.json")}
    monkeypatch.setattr(references, "_read", data.__getitem__)
    return data["sources/ontario.json"], data["rights.json"]


def status(event="2026-07-06", as_of=TODAY):
    return run(STATUS, {"as_of": as_of, "event_date": event})["result"]["sources"]


def test_packaged_metadata(resources):
    snapshot, rights = resources
    schema = json.loads((DATA / "source.schema.json").read_text())
    assert schema["properties"]["schema_version"]["const"] == snapshot["schema_version"]
    assert set(schema["$defs"]["source"]["required"]) == references._FIELDS
    assert set(schema["$defs"]["review"]["required"]) == references._REVIEW
    result = status()
    assert len(result) == 11
    assert result["building-transition"]["status"] == "unknown"
    assert any("332/12" in q for q in result["building-transition"]["gaps"])
    assert result["esa-notification"]["url"] == "https://esasafe.com/municipal-resources/"
    for key, item in snapshot["sources"].items():
        rule = rights["sources"][item["rights_id"]]
        assert result[key]["url"] in rule["urls"]
        assert rule["uses"]["link"] == "link"
        assert item["review"] is item["owner"] is None
        assert result[key]["status"] != "verified" and result[key]["gaps"]


def test_frozen_conflict(resources):
    snapshot, _ = resources
    old = json.loads((FIXTURES / "ontario-2026-12-28.json").read_text())
    for key, amendment in old["coverage"].items():
        snapshot["sources"][key].update(amendment=amendment, checked_on=old["as_of"],
                                        check_until="2026-12-29")
    result = status(old["as_of"], old["as_of"])
    for key in old["coverage"]:
        assert result[key]["status"] == old["expected"]
    snapshot["sources"]["compendium"]["amendment"] = "325/26"
    assert status(TODAY)["building-adoption"]["status"] == "link-only"


@pytest.fixture
def synthetic(resources):
    snapshot, rights = resources
    rights["checked_on"] = "2026-08-01"
    item = snapshot["sources"]["esa-order"]
    snapshot["version"] = "synthetic"
    item.update(owner="Test owner", building_use="Synthetic use", checked_on="2026-08-01",
                check_until="2027-02-01", effective_until="2026-09-01", published_on="2026-06-22",
                review={"reviewer": "Test reviewer", "signed_evidence": "Synthetic only",
                        "version": "synthetic", "reviewed_on": "2026-08-10",
                        "expires_on": "2027-01-01"})
    return item


@pytest.mark.parametrize(("event", "clock", "expected"), [
    ("2026-07-05", TODAY, "future"), ("2026-07-06", TODAY, "verified"),
    ("2026-08-31", TODAY, "verified"), ("2026-09-01", TODAY, "stale"),
    ("2026-07-06", "2026-08-09", "future"), ("2026-07-06", "2026-08-10", "verified"),
    ("2026-07-06", "2026-12-31", "verified"), ("2026-07-06", "2027-01-01", "stale"),
])
def test_distinct_clocks(synthetic, event, clock, expected):
    item = status(event, clock)["esa-order"]
    assert item["status"] == expected
    assert bool(item["gaps"]) == (expected != "verified")


@pytest.mark.parametrize(("change", "expected"), [
    ({"effective_from": None}, "unknown"), ({"jurisdiction": None}, "unknown"),
    ({"jurisdiction": "Canada"}, "unknown"), ({"accessible": False}, "unknown"),
    ({"owner": None}, "link-only"), ({"review": None}, "link-only"),
    ({"check_until": TODAY}, "stale"),
])
def test_missing_evidence(synthetic, change, expected):
    synthetic.update(change)
    record = status()["esa-order"]
    assert record["status"] == expected and record["gaps"]
    assert record["url"] == synthetic["url"] and record["checked_on"] == "2026-08-01"
    assert set(record) == {"status", "gaps", "authority", "scope", "url", "edition",
                           "amendment", "checked_on"}


def test_version_change_invalidates_review(synthetic):
    synthetic["review"]["version"] = "older"
    assert status()["esa-order"]["status"] == "link-only"


@pytest.mark.parametrize("field", [
    "publisher", "edition", "basis", "notice", "intended_use", "accountable_role",
    "requires", "fallback", "uses", "urls", "only_link",
])
def test_incomplete_rights_row(resources, synthetic, field):
    _, rights = resources
    row = rights["sources"]["esa"]
    if field == "only_link":
        row["uses"] = {"link": "link"}
    else:
        del row[field]
    failed = run(STATUS, {"as_of": TODAY, "event_date": "2026-07-06"})
    assert failed["result"] is None
    assert failed["error"]["code"] == "invalid_snapshot"
    assert_conversion()


@pytest.mark.parametrize("field", ["checked_on", "default", "decisions", "release_authorized"])
def test_incomplete_matrix(resources, field):
    _, rights = resources
    del rights[field]
    assert run(STATUS, {"as_of": TODAY})["error"]["code"] == "invalid_snapshot"


def test_rights_clock(resources, synthetic):
    _, rights = resources
    rights["checked_on"] = "2026-12-29"
    assert status()["esa-order"]["status"] == "future"
    rights["checked_on"] = "invalid"
    assert run(STATUS, {"as_of": TODAY})["error"]["code"] == "invalid_snapshot"


@pytest.mark.parametrize("damage", [
    "snapshot", "rights", "unknown_id", "wrong_id", "unlisted_url", "missing_record",
    "missing_reviewer", "conditional", "hold", "missing_link", "bad_date", "extra",
])
def test_fail_closed(resources, synthetic, damage):
    snapshot, rights = resources
    uses = rights["sources"]["esa"]["uses"]
    if damage == "snapshot":
        snapshot["schema_version"] = 2
    elif damage == "rights":
        rights["schema_version"] = 2
    elif damage == "unknown_id":
        synthetic["rights_id"] = "unknown"
    elif damage == "wrong_id":
        synthetic["rights_id"] = "csa"
    elif damage == "unlisted_url":
        synthetic["url"] = "https://invalid.example"
    elif damage == "missing_record":
        del snapshot["sources"]["esa-order"]
    elif damage == "missing_reviewer":
        del synthetic["review"]["reviewer"]
    elif damage == "missing_link":
        del uses["link"]
    elif damage == "bad_date":
        synthetic["effective_from"] = "2026-02-30"
    elif damage == "extra":
        synthetic["answer"] = "must never appear"
    else:
        uses["link"] = damage
    failed = run(STATUS, {"as_of": TODAY})
    code = "incompatible_snapshot" if damage in ("snapshot", "rights") else "invalid_snapshot"
    assert failed["error"]["code"] == code
    assert failed["result"] is None and failed["provenance"] == {}
    assert "https://" not in encode(failed)
    assert_conversion()


def assert_conversion():
    case = {"measurement": "5 ft 3 1/2 in", "to": "mm"}
    assert run("convert", case)["result"] == {"value": 1612.9}


def test_old_snapshot_and_conversion(installed_cli):
    assert all(r["status"] == "stale" for r in status(as_of="2026-12-29").values())
    assert_conversion()
    cli = installed_cli("convert", "5 ft 3 1/2 in", "--to", "mm", "--json")
    assert cli.returncode == 0 and json.loads(cli.stdout)["result"] == {"value": 1612.9}
