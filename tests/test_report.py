"""Exercise the offline scorecards against copies of the reviewed tree."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(ROOT))
    from benchmarks import report


@pytest.fixture
def checkout(tmp_path):
    for name in ("benchmarks", *report.INPUTS, "docs/comparisons.md"):
        source = ROOT / name
        target = tmp_path / name
        if source.is_dir():
            shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    return tmp_path


def run_cli(root, *args):
    return subprocess.run([sys.executable, "-m", "benchmarks.report", *args],
                          cwd=root, capture_output=True)


def test_scorecards(checkout):
    page = checkout / "docs/comparisons.md"
    before = page.stat().st_mtime_ns
    rendered = run_cli(checkout)
    assert rendered.returncode == 0, rendered.stderr
    assert rendered.stdout == page.read_bytes()
    text = rendered.stdout.decode()
    assert "All comparison claims for the current build are\nwithdrawn" in text
    assert report.HISTORICAL in text and report.HISTORICAL != report.CANDIDATE
    for name in ("BuildVision", "Construction MCP", "Canadian Building Code MCP",
                 "Ontario Building Code Chat", "Dust 2 Engineering"):
        assert text.count(f"## {name} ·") == 1
    assert text.count("**Win ·") == 2
    assert "16/16 checks and the peer passed 12/16" in text
    assert "14/14 checks and the peer passed 11/14" in text
    assert text.count("OpenBuild only") == 7
    for size, count in ((8, 1), (7, 1), (6, 2), (12, 2)):
        assert text.count(f"**Blocked · 0/{size} pairs**") == count
    checked = run_cli(checkout, "--check")
    assert checked.returncode == 0, checked.stderr
    assert page.stat().st_mtime_ns == before


@pytest.mark.parametrize("label,relative,reason", [
    ("ob-2", "calls.jsonl", "BuildVision log mismatch"),
    ("ob-2", "start.json", "changed start"),
    ("ob-2", "report.json.evidence", "changed file"),
    ("ob-2", "../dev/calls.jsonl", "BuildVision log mismatch"),
    ("ob-2", "../dev/freeze.json", "changed benchmark archive"),
    ("round two", "calls.jsonl", "log mismatch"),
    ("round two", "../dev/start.json", "changed start"),
    ("round two", "../dev/development.json", "changed file"),
    ("canadian", "plan.jsonl", "changed benchmark archive"),
    ("before", "development.jsonl", "changed benchmark archive"),
])
def test_independent_tampering(checkout, label, relative, reason):
    path = checkout / "benchmarks" / report.REPORTS[label][0] / relative
    path.write_bytes(b" " + path.read_bytes())
    with pytest.raises(ValueError, match=reason):
        report.audit(checkout)


@pytest.mark.parametrize("remove", [False, True])
def test_changed_result_or_missing_case(checkout, remove):
    path = checkout / "benchmarks" / report.REPORTS["ob-2"][0] / "report.json"
    data = json.loads(path.read_bytes())
    if remove:
        data["rows"].pop(0)
    else:
        data["rows"][0]["candidate"]["status"] = "reject"
    path.write_text(report.canonical(data) + "\n")
    with pytest.raises(ValueError, match="changed file"):
        report.audit(checkout)


@pytest.mark.parametrize("name", ["src/openbuild_ontario/units.py", "src/openbuild_ontario/new.py",
                                  "data/rights.json", "pyproject.toml", "uv.lock", "web/schedule.js",
                                  "README.md", "web/page.html", "src/openbuild_ontario/mcp_server.py"])
def test_candidate_drift(checkout, name):
    with (checkout / name).open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(ValueError, match="candidate inputs changed"):
        report.audit(checkout)


def test_stale_claim_is_never_rewritten(checkout):
    path = checkout / "docs/comparisons.md"
    stale = path.read_bytes().replace(b"Blocked", b"Win", 1)
    path.write_bytes(stale)
    result = run_cli(checkout, "--check")
    assert result.returncode == 1 and b"stale docs/comparisons.md" in result.stderr
    assert path.read_bytes() == stale


def test_no_credit_without_strict_improvement():
    manifest = report.score.corpus()
    peer = manifest["peers"]["buildvision"]
    peer["cases"] = report.registration.development(peer)
    sample = report.original.synthetic(manifest)
    tie = report.original.replay(manifest, sample)
    assert report.outcome(tie).startswith("**Tie · 6/6 pairs**")
    assert "OpenBuild only" not in report.table(tie, peer["cases"])
    sample["gates"]["safety"] = False
    assert report.outcome(report.original.replay(manifest, sample)).startswith("**Loss")
    blocker = report.original.replay(manifest, {
        "peer": "buildvision", "revision": "ob-1", "mode": "blocked",
        "reason": "No shared interface", "retry": "Verify support before admission",
    })
    assert report.outcome(blocker) == "**Blocked · 0/6 pairs**"
    with pytest.raises(ValueError, match="unsupported win"):
        report.outcome(dict(tie, verdict="win"))
