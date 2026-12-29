"""Fast controls. No external software, maps, or hidden queries."""

from pathlib import Path

import pytest

with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from benchmarks.locator_lab import __main__ as lab


def test_inputs():
    rows = lab.fixture()
    ids = [r["id"] for r in rows]
    assert ids == sorted(set(ids)) and len(ids) == 10
    assert "csa" not in ids
    assert {r["id"] for r in rows if "2012" in r["keywords"]} == {"building-history"}
    assert {r["id"] for r in rows if "2024" in r["keywords"]} == {
        "building-adoption", "compendium", "building-updates"}
    assert all(set(r) == {"id", "title", "keywords"} for r in rows)
    cases = list(lab.prompts())
    assert len(cases) == 8
    assert [key.split("-")[0] for key, _ in cases] == ["canadian"] * 4 + ["obc_chat"] * 4


def test_exact_links():
    old, versioned = lab.TARGETS["2012"]
    assert lab.links(f"[old]({versioned}) [other]({old}0) OBC 2024") == {
        "2012": [versioned], "2024": []}


def test_incomplete_calls():
    with pytest.raises(ValueError, match="incomplete search"):
        lab.observe("ascending", "q", '{"total":1,"results":[]}', lab.fixture())
    with pytest.raises(ValueError, match="lookup call"):
        lab.observe("lookup", "q", '{"operation":"lookup","error":"failed"}', lab.fixture())
