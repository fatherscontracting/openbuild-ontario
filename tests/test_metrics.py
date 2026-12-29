"""Exercise the standalone worksheet through its guarded file interface."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/metrics.json"


@pytest.fixture
def data():
    return json.loads(EXAMPLE.read_text())


@pytest.fixture
def replay(tmp_path, io_guard):
    def invoke(source=EXAMPLE, *, invalid=False):
        if not isinstance(source, Path):
            path = tmp_path / "worksheet.json"
            path.write_text(source if isinstance(source, str) else json.dumps(source))
            source = path
        result = subprocess.run(
            [sys.executable, ROOT / "scripts/measure.py", source], cwd=tmp_path,
            env={**os.environ, **io_guard}, capture_output=True, text=True, timeout=10,
        )
        if invalid:
            assert result.returncode == 1 and result.stdout == ""
            assert result.stderr == "Invalid worksheet. Check fields, panel and periods in docs/measurement.md.\n"
            return
        assert result.returncode == 0 and result.stderr == ""
        return json.loads(result.stdout)

    return invoke


def test_example(replay, data):
    report = replay()
    assert report["synthetic_release"] == "2027-01-01"
    assert report["panel"] == "toronto-en-CA-mock-v1"
    assert report["baseline"]["sample"] == {
        "observed": 4, "unavailable": 0, "cited": 2, "mention_only": 1, "citation_percent": 50,
    }
    assert report["day90"]["sample"] == {
        "observed": 0, "unavailable": 4, "cited": 0, "mention_only": 0,
        "citation_percent": None, "change_from_baseline_pp": None,
    }
    assert report["day180"]["sample"] == {
        "observed": 4, "unavailable": 0, "cited": 0, "mention_only": 1,
        "citation_percent": 0, "change_from_baseline_pp": -50,
    }
    for name in ("baseline", "day90", "day180"):
        assert report[name].keys() == {"start", "end", "sample", "visibility", "adoption", "business"}
        for field in ("start", "end", "visibility", "adoption", "business"):
            assert report[name][field] == data[name][field]
    assert report["day90"]["business"]["qualified_enquiries"] is None
    assert report["day180"]["business"] == {"qualified_enquiries": 0, "awarded_jobs": 1}
    assert report["baseline"]["visibility"]["google_impressions"] is None
    assert report["day180"]["visibility"]["google_impressions"] == 0


@pytest.mark.parametrize("name", ["baseline", "day180"])
def test_partial_panel_is_descriptive_only(replay, data, name):
    data[name]["answers"] = {
        "slab_1": ["repo", "repo"], "slab_2": None, "permit_1": [], "permit_2": ["mention"],
    }
    report = replay(data)
    sample = report[name]["sample"]
    assert sample["cited"] == 1 and sample["observed"] == 3 and sample["unavailable"] == 1
    assert sample["citation_percent"] == 33.33
    assert report["day180"]["sample"]["change_from_baseline_pp"] is None


def test_leap_day_baseline(replay, data):
    data["synthetic_release"] = "2028-03-01"
    data["baseline"].update(start="2028-02-23", end="2028-02-29")
    data["day90"].update(start="2028-05-24", end="2028-05-30")
    data["day180"].update(start="2028-08-22", end="2028-08-28")
    assert replay(data)["baseline"]["end"] == "2028-02-29"


@pytest.mark.parametrize("name, field, wrong", [
    ("baseline", "start", "2026-12-24"),
    ("baseline", "end", "2027-01-01"),
    ("day90", "start", "2027-03-27"),
    ("day90", "end", "2027-03-31"),
    ("day180", "start", "2027-06-23"),
    ("day180", "end", "2027-07-01"),
])
def test_incompatible_period(replay, data, name, field, wrong):
    data[name][field] = wrong
    replay(data, invalid=True)


@pytest.mark.parametrize("key, value", [
    ("synthetic_release", "2027-02-29"), ("synthetic_release", "20270101"),
    ("synthetic_release", "9999-12-31"), ("panel", "different-model"), ("name", "private-canary"),
])
def test_invalid_metadata(replay, data, key, value):
    data[key] = value
    replay(data, invalid=True)


@pytest.mark.parametrize("value", [-1, False, 0.5, "0", ["private-canary"], {"address": "private-canary"}])
def test_aggregate_counts_only(replay, data, value):
    data["day90"]["business"]["awarded_jobs"] = value
    replay(data, invalid=True)


def test_reject_free_text_and_extra_fields(replay, data):
    data["baseline"]["answers"]["slab_1"].append("private-canary")
    replay(data, invalid=True)
    data["baseline"]["answers"]["slab_1"] = []
    data["day180"]["business"]["contact"] = "private-canary"
    replay(data, invalid=True)


def test_require_each_slot_once(replay, data):
    source = json.dumps(data)
    replay(source.replace('"slab_1":', '"slab_1": [], "slab_1":', 1), invalid=True)
    del data["baseline"]["answers"]["slab_1"]
    replay(data, invalid=True)
    data["baseline"]["answers"]["slab_3"] = []
    replay(data, invalid=True)
