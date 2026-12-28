"""One explicit line, with test-only evidence spanning the event boundary."""

from fractions import Fraction
import json
from pathlib import Path

import pytest

from openbuild_ontario import fees, references, run


CASES = json.loads((Path(__file__).parent / "fixtures/fees.json").read_text(encoding="utf-8"))
BASE = CASES[1]["inputs"]


@pytest.mark.parametrize("case", CASES)
def test_contract(case, check_project):
    display = check_project(case, "Generic arithmetic only. Take the greater of area × rate "
                            "and the CAD minimum, then round half up to cents. No municipal invoice.")
    if "expected" in case:
        expected = case["expected"]
        assert f"{expected['label']} arithmetic: {expected['generic_amount']} CAD" in display
        assert "Schedule eligible: False | City estimate withheld" in display
        assert all(item in display for item in expected["exclusions"])


def fee(**changes):
    api = run("area_fee", {**BASE, **changes})
    assert api["error"] is None
    assert api["result"]["city_estimate"] is None
    return api["result"]


@pytest.fixture
def synthetic(monkeypatch):
    read = references._read
    data = read("sources/toronto.json")
    data["version"] = "synthetic"
    item = data["sources"]["toronto-fees"]
    item.update(owner="Test only", building_use="house", check_until="2028-02-01",
                effective_from="2027-01-01", effective_until="2028-01-01",
                review={"version": "synthetic", "reviewer": "Test only",
                        "signed_evidence": "Test fixture", "reviewed_on": "2026-12-28",
                        "expires_on": "2028-02-01"})
    monkeypatch.setattr(references, "_read",
                        lambda name: data if name == "sources/toronto.json" else read(name))
    line = fees.AreaLine(Fraction(2), Fraction(120), "2027-01-01", "2028-01-01")
    monkeypatch.setattr(fees, "_ITEM", fees.ReviewedItem("synthetic", "house", line))
    return item


@pytest.mark.parametrize(("event", "status", "eligible"), [
    ("2026-12-31", "future", False), ("2027-01-01", "verified", True),
    ("2027-12-31", "verified", True), ("2028-01-01", "stale", False),
])
def test_separate_clock(synthetic, event, status, eligible):
    for clock in ("2026-12-31", "2027-01-01"):
        result = fee(event_date=event, as_of=clock)
        assert result["sources"]["toronto-fees"]["status"] == status
        assert result["schedule_eligible"] is eligible
        assert result["generic_amount"] == "120.00" and result["label"] == "synthetic"


@pytest.mark.parametrize("change", [
    {"check_until": "2027-01-01"}, {"effective_from": "2027-01-02"},
    {"effective_until": "2027-01-01", "effective_from": "2026-12-31"},
    {"owner": None}, {"review": None}, {"accessible": False}, {"building_use": "commercial"},
])
def test_evidence_blocks_with_valid_input(synthetic, change):
    synthetic.update(change)
    result = fee()
    assert result["in_interval"] and not result["schedule_eligible"]
    assert result["questions"] and result["generic_amount"] == "120.00"


def test_review_and_item_independent(synthetic, monkeypatch):
    synthetic["review"]["expires_on"] = "2027-01-01"
    assert not fee()["schedule_eligible"]
    assert fee(as_of="2026-12-31")["schedule_eligible"]
    monkeypatch.setattr(fees, "_ITEM", None)
    result = fee(as_of="2026-12-31")
    assert result["sources"]["toronto-fees"]["status"] == "verified"
    assert not result["schedule_eligible"]


@pytest.mark.parametrize("change", [
    {"municipality": "Mississauga"}, {"municipality": "Other"}, {"building_use": "mixed"},
    {"building_use": "commercial"}, {"exceptions": True}, {"rate": "2.08"},
    {"minimum_cad": "121"}, {"valid_from": "2026-12-31"}, {"valid_until": "2027-01-02"},
])
def test_scope_and_item_must_match(synthetic, change):
    result = fee(**change)
    assert result["questions"] and not result["schedule_eligible"]
    if "municipality" in change:
        assert not result["sources"] and "Toronto" not in json.dumps(result)


def test_arithmetic_without_snapshot(monkeypatch):
    def missing(name):
        raise FileNotFoundError(name)
    monkeypatch.setattr(references, "_read", missing)
    result = fee(area="1 ft2", rate="100", minimum_cad=0)
    assert result["generic_amount"] == "9.29"
    assert not result["sources"] and not result["schedule_eligible"]


@pytest.mark.parametrize("change", [
    {"minimum_cad": -1}, {"rate": True}, {"rate": "1.0000001"}, {"rounding": "up"},
    {"rate_unit": "CAD"}, {"valid_until": "2027-01-01"}, {"valid_from": "2026-02-29"},
    {"exceptions": 0}, {"label": "official"}, {"review": True}, {"line_id": None},
])
def test_bad_terms(change):
    assert run("area_fee", {**BASE, **change})["error"]["code"] == "invalid_inputs"
