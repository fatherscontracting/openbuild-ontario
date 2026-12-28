"""Municipal permit navigation in Durham, without inferring service boundaries."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import references, run


DIRECTORIES = {
    "Pickering": "https://www.pickering.ca/business-building-development/"
                 "building-and-renovating/building-permits/",
    "Ajax": "https://ajax.ca/life-in-ajax/town-services/construction-permits-inspections/",
    "Whitby": "https://www.whitby.ca/services-and-payments/building-and-renovating/building-permits/",
    "Oshawa": "https://www.oshawa.ca/living-here/building-and-renovating/building-permits/",
}
CHECK = "2026-12-28"
EXPIRY = "2026-12-29"


@pytest.mark.parametrize("city,url", DIRECTORIES.items())
def test_directory(city, url, check_municipality):
    topics = {"inspections": "oshawa-inspections"} if city == "Oshawa" else {}
    check_municipality(city, url, topics=topics)


@pytest.mark.parametrize("city,query,key,url", [
    ("Ajax", "zoning", "ajax-zoning",
     "https://ajax.ca/build-invest/for-developers-builders/zoning-land-use/"),
    ("Oshawa", "inspections", "oshawa-inspections",
     "https://www.oshawa.ca/living-here/building-and-renovating/building-inspections/"),
])
def test_specialist_directory(city, query, key, url):
    result = run("lookup", {"query": query, "municipality": city, "building_use": "commercial",
                            "as_of": CHECK, "event_date": CHECK})["result"]
    assert (key, url) in {(hit["source_id"], hit["url"]) for hit in result["matches"]}
    assert result["questions"]


@pytest.mark.parametrize("city", DIRECTORIES)
def test_conflicting_or_missing_municipality(city, installed_cli):
    neighbour = "Whitby" if city == "Ajax" else "Ajax"
    for query, place in [(city, None), (city, neighbour), (city[:-1], city),
                         (f"{city} {neighbour}", city), ("Clarington", city)]:
        args = ["lookup", f"{query} permt", "--json"]
        if place:
            args.extend(["--municipality", place])
        cli = installed_cli(*args)
        assert cli.returncode == 0
        result = json.loads(cli.stdout)["result"]
        assert not result["matches"] and result["questions"]


@pytest.mark.parametrize("city", DIRECTORIES)
def test_check_and_event_windows(city, monkeypatch):
    def lookup(clock, event):
        return run("lookup", {"municipality": city, "query": "permt", "as_of": clock,
                              "event_date": event})["result"]

    assert not lookup("2026-12-27", CHECK)["matches"]
    current, = lookup(CHECK, EXPIRY)["matches"]
    assert current["url"] == DIRECTORIES[city] and current["status"] == "unknown"
    expired = lookup(EXPIRY, CHECK)
    stale, = expired["matches"]
    assert stale["status"] == "stale" and stale["checked_on"] == CHECK
    assert "Has the authority been checked again?" in expired["questions"]

    # Only this synthetic copy has a known effective interval.
    read = references._read
    path = f"sources/{city.lower()}.json"
    snapshot = read(path)
    snapshot["sources"][city.lower() + "-permits"].update(
        effective_from=EXPIRY, effective_until="2026-12-31",
    )
    monkeypatch.setattr(references, "_read", lambda name: snapshot if name == path else read(name))
    assert not lookup(CHECK, CHECK)["matches"]
    assert lookup(CHECK, EXPIRY)["matches"][0]["status"] == "link-only"
    assert not lookup(CHECK, "2026-12-31")["matches"]


def test_static_expiry_and_local_rights(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from web_guides import locators

    keys = {city.lower() + "-permits" for city in DIRECTORIES} | {"ajax-zoning", "oshawa-inspections"}
    assert keys <= locators(CHECK).keys()
    assert keys.isdisjoint(locators(EXPIRY))

    read = references._read
    rights = read("rights.json")
    rights["sources"]["ajax-guidance"]["uses"]["link"] = "hold"
    monkeypatch.setattr(references, "_read", lambda name: rights if name == "rights.json" else read(name))
    assert keys - locators(CHECK).keys() == {"ajax-permits", "ajax-zoning"}
    for op, fields in [("route_project", {"as_of": CHECK}), ("lookup", {"query": "zoning"})]:
        blocked = run(op, {"municipality": "Ajax", **fields})
        assert blocked["error"]["code"] == "invalid_snapshot" and blocked["result"] is None
        assert run(op, {"municipality": "Whitby", **fields})["error"] is None
