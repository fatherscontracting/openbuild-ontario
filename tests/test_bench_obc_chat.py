"""Local Git metadata, proposed Chat inputs and the held evidence boundary."""

import json
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(ROOT))
    from benchmarks import discovery
    from benchmarks.obc_chat import adapter
    from benchmarks.ob2 import score
    from benchmarks.score import generate


PEER = score.corpus()["peers"]["obc_chat"]


def test_chat_plan():
    rows = list(discovery.plan(PEER, adapter.request))
    assert len(rows) == 4
    for row, line in zip(rows, generate(PEER, "development"), strict=True):
        case = json.loads(line)
        assert row == {
            "id": case["id"],
            "candidate": {"operation": "lookup", "inputs": case["inputs"]},
            "baseline": {"chat_input": case["inputs"]["query"]},
        }


def test_chat_pin_and_files(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True, env={}).strip()

    git("init", "-q")
    (tmp_path / "src").mkdir()
    for name in adapter.FILES:
        (tmp_path / name).write_text(name)
    git("add", *adapter.FILES)
    git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture")
    peer = dict(PEER, version=git("rev-parse", "HEAD"),
                digest="git-tree:" + git("rev-parse", "HEAD^{tree}"))

    def reason(**changes):
        return discovery.report(adapter, dict(peer, **changes), tmp_path)["reason"]

    assert reason() == adapter.BLOCKED[0]
    assert reason(version="wrong") == reason(digest="wrong") == adapter.MISSING[0]
    (tmp_path / "src/embeddings.py").write_text("changed")
    assert reason() == adapter.MISSING[0]
    (tmp_path / "src/embeddings.py").write_text("src/embeddings.py")
    assert reason() == adapter.BLOCKED[0]
    (tmp_path / "app.py").unlink()
    assert reason() == adapter.MISSING[0]


@pytest.mark.parametrize("status", ["unknown", "clarify"])
def test_explicit_cause_only(status):
    with pytest.raises(ValueError, match="cause"):
        discovery.diagnostics("x", [], ["?"], status=status)
    for cause in ("other", "edition"):
        data = discovery.diagnostics("x", [], ["?"], status=status, cause=cause)
        assert data["cause"] == cause and data["hits"] == []


def test_visible_citation_metadata_only():
    with pytest.raises(ValueError, match="citation"):
        discovery.diagnostics("x", [], [], status="historical")
    with pytest.raises(ValueError, match="missing reply"):
        discovery.diagnostics("", ["163/24"], [], status="current")
    with pytest.raises(ValueError, match="unsupported status"):
        discovery.diagnostics("x", ["163/24"], [], status="failure")
    ids = ["https://www.ontario.ca/laws/regulation/120332/v25", "OBC_Vol1", "163/24"]
    data = discovery.diagnostics("x", ids, [], status="historical")
    assert [h["regulation"] for h in data["hits"]] == ["332/12", None, "163/24"]
