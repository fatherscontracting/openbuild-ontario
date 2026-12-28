"""Separate municipal contacts and evidence limits in Halton."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import references, run


def test_oakville(check_municipality):
    check_municipality(
        "Oakville", "https://www.oakville.ca/home-environment/building-renovations/"
        "building-permits-inspections/building-permits/",
        drainage=("oakville-house",),
        topics={"pluming": "oakville-house", "inspections": "oakville-house"},
    )


def test_burlington(check_municipality):
    check_municipality(
        "Burlington", "https://www.burlington.ca/building-and-renovating/building-permits/",
        general=("burlington-applications",),
        topics=dict.fromkeys(("building permit", "application", "fees", "inspections", "alterations"),
                             "burlington-applications"),
    )


@pytest.mark.parametrize("use", ["commercial", "mixed"])
def test_no_home_inspections_for_other_uses(use):
    result = run("lookup", {"query": "plumbing", "municipality": "Oakville",
                            "building_use": use})["result"]
    assert [m["source_id"] for m in result["matches"]] == ["oakville-permits"]


@pytest.mark.parametrize("damage", ["publisher", "url", "hold"])
def test_no_neighbour_fallback(monkeypatch, damage):
    read = references._read
    rights = read("rights.json")
    rule = rights["sources"]["oakville-guidance"]
    if damage == "publisher":
        rule["publisher"] = "City of Burlington"
    elif damage == "url":
        rule["urls"] = rights["sources"]["burlington-guidance"]["urls"]
    else:
        rule["uses"]["link"] = "hold"
    monkeypatch.setattr(references, "_read", lambda name: rights if name == "rights.json" else read(name))
    for op, fields in [("route_project", {"as_of": "2026-12-28"}), ("lookup", {"query": "permit"})]:
        blocked = run(op, {"municipality": "Oakville", **fields})
        assert blocked["error"]["code"] == "invalid_snapshot" and blocked["result"] is None
        assert run(op, {"municipality": "Burlington", **fields})["error"] is None


def test_fee_navigation_cannot_authorize_a_price():
    line = json.loads((Path(__file__).parent / "fixtures/fees.json").read_text())[1]["inputs"]
    for city in ("Oakville", "Burlington", "Markham"):
        result = run("area_fee", {**line, "municipality": city})["result"]
        assert not result["sources"] and not result["schedule_eligible"]
        assert result["generic_amount"] == "120.00" and result["city_estimate"] is None
