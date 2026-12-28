"""Project questions, isolated city inventories and offline locator checks."""

import json
from pathlib import Path

import pytest

from openbuild_ontario import references, run


CASES = json.loads((Path(__file__).parent / "fixtures/routing.json").read_text(encoding="utf-8"))
HOUSE = CASES[0]["inputs"]


@pytest.mark.parametrize("case", CASES)
def test_contract(case, check_project):
    check_project(case, "Questions and dated links only. No permit decision.")


def route(**changes):
    api = run("route_project", {**HOUSE, **changes})
    assert api["error"] is None
    return api["result"]


def test_mixed_and_expired():
    result = route(municipality="Mississauga", building_use="mixed", as_of="2026-12-29",
                   scope=["move_fixture", "electrical", "change_use", "added_area"])
    assert set(result["sources"]) == {
        "mississauga-projects", "mississauga-permits", "building-adoption", "esa-notification",
    }
    assert "toronto" not in json.dumps(result).lower()
    questions = " ".join(result["questions"])
    for term in ("small house", "fixture move", "ESA", "proposed uses", "addition guide"):
        assert term in questions
    for record in result["sources"].values():
        assert record["status"] == "stale" and "checked again" in record["gaps"][0]
        assert set(record) == {"status", "authority", "edition", "url", "checked_on",
                               "version", "gaps"}


def test_no_unsupported_guide_or_default():
    for city in ("Other", "Toronto/Mississauga", "Toronto, ON"):
        result = route(municipality=city)
        assert not result["sources"] and "municipality" in result["questions"][0]
        assert "ESA" not in json.dumps(result)
    assert not run("route_project", {"as_of": HOUSE["as_of"]})["result"]["sources"]
    for change, question in [
        ({"scope": []}, "What work"), ({"scope": ["unknown"]}, "What work"),
        ({"building_use": "tower"}, "small house"), ({"scope": ["added_area"]}, "addition"),
    ]:
        result = route(**change)
        assert question in " ".join(result["questions"])
        assert not {"toronto-house", "toronto-commercial"} & result["sources"].keys()


def test_plumbing_and_driveway():
    result = route(scope=["plumbing", "reverse_driveway"])
    assert "toronto-house" in result["sources"]
    assert "esa-notification" not in result["sources"]
    assert "water connections" in result["questions"][0]
    assert "reverse-sloping" in result["questions"][1]


@pytest.mark.parametrize("change", [
    {"as_of": None}, {"municipality": []}, {"building_use": " "}, {"scope": [1]},
    {"scope": ["bathroom"] * 2}, {"scope": [[]]}, {"user_copy": "no"},
])
def test_invalid(change):
    assert run("route_project", {**HOUSE, **change})["error"]["code"] == "invalid_inputs"


@pytest.mark.parametrize("damage", [
    "wrong_city", "wrong_use", "wrong_operation", "missing", "unlisted", "hold", "schema",
])
def test_inventory_isolation(monkeypatch, damage):
    read = references._read
    snapshot, rights = read("sources/toronto.json"), read("rights.json")
    record = snapshot["sources"]["toronto-house"]
    if damage == "wrong_city":
        record["jurisdiction"] = "Mississauga"
    elif damage == "wrong_use":
        record["building_use"] = "commercial"
    elif damage == "wrong_operation":
        record["dependent_outputs"] = ["area_fee"]
    elif damage == "missing":
        del snapshot["sources"]["toronto-contact"]
    elif damage == "unlisted":
        record["url"] = "https://example.org/"
    elif damage == "hold":
        rights["sources"]["toronto-guidance"]["uses"]["link"] = "hold"
    else:
        snapshot["schema_version"] = 2
    data = {"sources/toronto.json": snapshot, "rights.json": rights}
    monkeypatch.setattr(references, "_read", lambda name: data[name] if name in data else read(name))
    result = run("route_project", HOUSE)
    assert result["result"] is None
    expected = "incompatible_snapshot" if damage == "schema" else "invalid_snapshot"
    assert result["error"]["code"] == expected
    assert "mississauga-projects" in route(municipality="Mississauga")["sources"]
