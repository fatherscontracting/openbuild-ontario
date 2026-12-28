"""Permit and contact checks for Brampton and three York municipalities."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import references, run


def test_brampton(check_municipality):
    check_municipality(
        "Brampton", "https://www.brampton.ca/EN/residents/Building-Permits",
        house=("brampton-house",), drainage=("brampton-house",),
        topics=dict.fromkeys(("building permit", "application", "pluming", "alterations"),
                             "brampton-house"),
    )


def test_vaughan(check_municipality):
    check_municipality(
        "Vaughan", "https://www.vaughan.ca/residential/building-and-construction/building-permits",
        drainage=("vaughan-plumbing",), commercial=("vaughan-commercial",),
        topics={"pluming": "vaughan-plumbing"},
    )


def test_markham(check_municipality):
    check_municipality(
        "Markham", "https://www.markham.ca/economic-development-business/building-permits",
        general=("markham-projects",),
        topics={"building permit": "markham-projects", "application": "markham-projects",
                "pluming": "markham-projects", "alterations": "markham-projects",
                "fees": "markham-fees"},
    )


def test_richmond_hill(check_municipality):
    check_municipality(
        "Richmond Hill", "https://www.richmondhill.ca/home-property/building-and-renovating/"
        "building-permits/", commercial=("richmond-hill-commercial",), topics={},
    )


@pytest.mark.parametrize("query,city", [
    ("Richmond Hill permt", None), ("Richmond Hill permit", "Markham"),
    ("Toronto Richmond Hill permit", "Richmond Hill"), ("Vaughan permit", "Richmond Hill"),
    ("Richmond permit", "Richmond Hill"), ("Richmon Hill permit", "Richmond Hill"),
    ("Richmond Hill Milton permit", "Richmond Hill"), ("Hill Richmond permit", "Richmond Hill"),
    ("Richmond Hill permit", "RichmondHill"), ("Richmond Hill permit", "Richmond Hill/Toronto"),
])
def test_no_inference_or_conflict(query, city, installed_cli):
    args = ["lookup", query, "--json"]
    if city:
        args.extend(["--municipality", city])
    cli = installed_cli(*args)
    assert cli.returncode == 0
    result = json.loads(cli.stdout)["result"]
    assert not result["matches"] and result["questions"]
    assert result["status"] in ("unknown", "clarify")


@pytest.mark.parametrize("city,guide", [
    ("Vaughan", "vaughan-commercial"), ("Richmond Hill", "richmond-hill-commercial"),
])
def test_business_guide_requires_use(city, guide):
    for use in ("mixed", "house", "commercial"):
        result = run("lookup", {"query": city + " permt", "municipality": city,
                                "building_use": use})["result"]
        ids = [hit["source_id"] for hit in result["matches"]]
        assert ids and (guide in ids) == (use == "commercial")


def test_two_clocks_and_static_expiry(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from web_guides import locators

    start, end = "2026-12-28", "2026-12-29"
    keys = {f"{slug}-permits" for slug in (
        "richmond-hill", "brampton", "vaughan", "markham", "oakville", "burlington",
    )}
    assert keys <= locators(start).keys()
    assert keys.isdisjoint(locators(end))

    def lookup(clock, event):
        return run("lookup", {"municipality": "Richmond Hill", "query": "contact",
                              "as_of": clock, "event_date": event})["result"]["matches"]

    assert not lookup("2026-12-27", start)
    assert lookup(start, end)[0]["status"] == "unknown"
    expired = lookup(end, start)[0]
    assert expired["status"] == "stale" and expired["checked_on"] == start

    # Synthetic applicability window independent of the actual one-day check.
    read = references._read
    path = "sources/richmond hill.json"
    data = read(path)
    data["sources"]["richmond-hill-permits"].update(
        effective_from=end, effective_until="2026-12-31",
    )
    monkeypatch.setattr(references, "_read", lambda name: data if name == path else read(name))
    assert not lookup(start, start)
    assert lookup(start, end)[0]["status"] == "link-only"
    assert not lookup(start, "2026-12-31")
    assert keys - locators(start).keys() == {"richmond-hill-permits"}
