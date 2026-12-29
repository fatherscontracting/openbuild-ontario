"""Synthetic admission metadata and request plans only, never a peer answer."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(ROOT))
    from benchmarks import discovery
    from benchmarks.canadian import adapter
    from benchmarks.ob2 import score
    from benchmarks.score import generate


MANIFEST = score.corpus()
PEER = MANIFEST["peers"]["canadian"]


def test_canadian_plan():
    rows = list(discovery.plan(PEER, adapter.request))
    assert len(rows) == 4
    for row, line in zip(rows, generate(PEER, "development"), strict=True):
        case = json.loads(line)
        assert row == {
            "id": case["id"],
            "candidate": {"operation": "lookup", "inputs": case["inputs"]},
            "baseline": {"name": "search_code", "arguments": {**case["inputs"], "limit": 3}},
        }


def test_independent_wheel_checks(tmp_path):
    payload = b"synthetic pin"
    digest = sha256(payload).hexdigest()
    peer = dict(PEER, digest="sha256:" + digest)
    wheel = tmp_path / adapter.WHEEL
    wheel.write_bytes(payload)
    entry = {"filename": adapter.WHEEL, "digests": {"sha256": digest},
             "packagetype": "bdist_wheel", "yanked": False}
    info = {"name": "building-code-mcp", "version": "1.3.2", "requires_python": ">=3.10"}

    def reason(*entries):
        (tmp_path / "release.json").write_text(json.dumps({"info": info, "urls": entries}))
        return discovery.report(adapter, peer, tmp_path)["reason"]

    assert reason(entry) == adapter.BLOCKED[0]
    for entries in ((), (entry, entry), (dict(entry, yanked=True),),
                    (dict(entry, digests={"sha256": "wrong"}),)):
        assert reason(*entries) == adapter.MISSING[0]
    wheel.write_bytes(payload + b"!")
    assert reason(entry) == adapter.MISSING[0]


def test_rank_and_payload_metadata():
    ids = ["OBC", "OBC_Vol2", "building-history", "OBC_Vol1"]
    data = discovery.diagnostics(" é\n", ids, ["?"], status="historical", aliases=adapter.ALIASES)
    assert data["utf8_bytes"] == 4 and data["questions"] == ["?"]
    assert data["status"] == "historical"
    assert [h["id"] for h in data["hits"]] == ids
    assert [h["rank"] for h in data["hits"]] == [1, 2, 3, 4]
    assert [h["top_three"] for h in data["hits"]] == [True, True, True, False]
    assert [h["regulation"] for h in data["hits"]] == [None, "163/24", "332/12", "163/24"]


@pytest.mark.parametrize("name", ["canadian", "obc_chat"])
def test_missing_peer_and_pairing_hold(name):
    result = subprocess.check_output(
        [sys.executable, "-m", "benchmarks." + name, "--report"], cwd=ROOT, timeout=10,
    )
    report = json.loads(result)
    assert report["peer"] == name and report["reason"].startswith("Missing or unverified")
    verdict = score.replay(MANIFEST, report)
    assert verdict["verdict"] == "blocked" and verdict["paired"] == 0 and verdict["required"] == 6
    with pytest.raises(ValueError, match="held mode"):
        score.replay(MANIFEST, dict(revision="ob-2", peer=name, mode="paired", digest="",
                                   candidate="", registration="", gates={}, rows=[], evidence_sha256=""))


@pytest.mark.parametrize("name, digest", [
    ("canadian", "640639766027557400efe9c22592ce2a718831b2c1e6c9a7a372403892720eb3"),
    ("obc_chat", "997f6f16016cfd09e392949c4600e42071c33fbd6c9d8537a9bd3114b281d450"),
])
def test_archived_admission_and_tamper(name, digest, tmp_path):
    folder = ROOT / "benchmarks" / name / "runs/2026-12-29-0ee9626"
    report = folder / "report.json"
    verdict = score.verify(report, digest)
    assert verdict["peer"] == name and verdict["verdict"] == "blocked"
    assert verdict["paired"] == 0 and verdict["required"] == 6
    assert not verdict["reason"].startswith("Missing")
    plan = subprocess.check_output(
        [sys.executable, "-m", "benchmarks." + name, "--plan"], cwd=ROOT, timeout=10,
    )
    assert plan == (folder / "plan.jsonl").read_bytes()
    altered = tmp_path / "report.json"
    altered.write_bytes(report.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(altered, digest)
