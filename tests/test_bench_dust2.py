"""Dust 2 intake diagnostics. No external software or reserved probes."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(ROOT))
    from benchmarks.dust2 import adapter
    from benchmarks.dust2.__main__ import check_admission
    from benchmarks.ob2 import score
    from benchmarks.score import canonical, generate


MANIFEST = score.corpus()
PEER = MANIFEST["peers"]["dust2"]


def test_missing_checkout():
    raw = subprocess.check_output([sys.executable, "-m", "benchmarks.dust2", "--report"],
                                  cwd=ROOT, timeout=10)
    result = score.replay(MANIFEST, json.loads(raw))
    assert result["reason"].startswith("Missing") and result["verdict"] == "blocked"
    assert result["paired"] == 0 and result["required"] == 12


def test_reviewed_sources(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True, env={}).strip()

    git("init", "-q")
    (tmp_path / "web").mkdir()
    for name in adapter.FILES:
        (tmp_path / name).write_text(name)
    git("add", *adapter.FILES)
    git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture")
    peer = dict(PEER, version=git("rev-parse", "HEAD"),
                digest="git-tree:" + git("rev-parse", "HEAD^{tree}"))
    adapter.verify(tmp_path, peer)
    for change in ({"digest": "wrong"}, {"version": "wrong"}):
        with pytest.raises(ValueError, match="wrong pin"):
            adapter.verify(tmp_path, {**peer, **change})
    (tmp_path / "web/index.html").write_text("changed")
    with pytest.raises(ValueError, match="modified sources"):
        adapter.verify(tmp_path, peer)


def test_mixed_area_and_counts():
    rooms, rows = adapter.requests({"offices_ft2": 100, "storage_m2": 1, "seats": -1})
    assert rooms == [{"id": "A", "use": "office", "area": "100 ft2"},
                     {"id": "B", "use": "storage", "area": "1 m2"},
                     {"id": "C", "use": "seating", "fixed_seats": -1}]
    assert rows == [("offices", "100", "sqft"), ("storage", "1", "m2"), ("fixed-seats", "-1", "count")]
    assert adapter.peer_args(rows) == ["offices=9.29030400", "storage=1", "fixed-seats=-1"]
    assert adapter.peer_args(rows[::2]) == ["--sqft", "offices=100", "fixed-seats=-1"]
    with pytest.raises(ValueError, match="unknown zone"):
        adapter.requests({"other_ft2": 1})


def test_only_input_echoes_survive():
    _, rows = adapter.requests({"offices_m2": 4, "seats": 2.5})
    raw = "Offices: 4.00 sq m / private\nFixed seats: 2 fixed seats → private\n"
    assert adapter.echoes(raw, rows) == {"utf8_bytes": len(raw.encode()), "echoes": ["4.00", "2"]}
    for reply in ("", raw.splitlines()[0], raw.replace("Offices", "Storage")):
        with pytest.raises(ValueError):
            adapter.echoes(reply, rows)


def test_area_prerequisite_needs_observed_cause():
    rooms, rows = adapter.requests({"seats": 2.5})
    assert rooms == [{"id": "A", "use": "seating", "fixed_seats": 2.5}]
    assert adapter.peer_args(rows) == ["fixed-seats=2.5"]
    error = {"code": "invalid_inputs", "message": "Enter a whole count."}
    for reply, surface in (({"error": error, "exit": 1}, "cli"),
                           ({"error": error, "field": "fixed_seats"}, "browser"),
                           ({}, "cli"), ({"zones": rooms}, "browser")):
        with pytest.raises(ValueError):
            check_admission(rooms, reply, surface)


@pytest.mark.parametrize("candidate,digest", [
    ("db811af5fe32795b1143128e62a06d0363bd5d04",
     "1d29fe30d2676e966460408d7179d2a04a068b7a0e5160bdaf24e30374d89763"),
    ("0e8f5272cd2f7212d7c8a204659267ad189c3283",
     "e88a52302a8e6a057b6fa41c83181122ae3d8009cc97d17e297f97ac76670d3c"),
])
def test_archived_intake(candidate, digest, tmp_path):
    from hashlib import sha256

    folder = ROOT / "benchmarks/dust2/runs" / ("2026-12-29-" + candidate[:7])
    report = folder / "report.json"
    expected = "36f92d5106bcde2952b4f7617055d3bdd6a85ee48bfa348a04a32a0811c3661c"
    result = score.verify(report, expected)
    assert result["verdict"] == "blocked" and result["peer"] == "dust2"
    assert result["paired"] == 0 and result["required"] == 12
    assert "measured area" in result["reason"]
    changed = tmp_path / "copy.json"
    changed.write_bytes(report.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(changed, expected)

    raw = (folder / "development.jsonl").read_bytes()
    assert sha256(raw).hexdigest() == digest
    header, *events = map(json.loads, raw.splitlines())
    assert header["candidate"] == candidate and header["peer"] == PEER["version"]
    cases = [json.loads(line) for line in generate(PEER, "development")]
    assert len(cases) == 8
    for surface in ("cli", "browser"):
        cases.append({"id": "diagnostic-" + surface,
                      "inputs": {"surface": surface, "zones": {"offices_ft2": 100, "storage_m2": 1}}})
    assert len(events) == 2 * len(cases)
    for case, current, baseline in zip(cases, events[::2], events[1::2], strict=True):
        inputs = case["inputs"]
        rooms, rows = adapter.requests(inputs["zones"])
        for event, side, request in ((current, "candidate", rooms), (baseline, "baseline", rows)):
            assert event["side"] == side and event["id"] == case["id"] and event["inputs"] == inputs
            assert canonical(event["request"]) == canonical(request)
            assert event["reply"]["utf8_bytes"] > 0
            score.duration(event["seconds"], 60)
        surface = inputs["surface"]
        check_admission(rooms, current["reply"], surface)
        if surface == "cli":
            assert baseline["reply"]["args"] == adapter.peer_args(rows)
        if inputs["zones"].get("seats") == 2.5:
            assert baseline["reply"]["echoes"] == (["2"] if surface == "cli" else ["2.5"])
