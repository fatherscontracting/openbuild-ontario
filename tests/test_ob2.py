"""Synthetic task results for the prospective protocol. No held-out inputs."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def modules(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from benchmarks.ob2 import buildvision, score, worker

    return buildvision, score, worker


@pytest.fixture
def sample(modules):
    _, score, _ = modules
    manifest = score.corpus()
    peer = manifest["peers"]["buildvision"]
    peer["cases"] = [case for case in peer["cases"] if case["split"] == "development"]
    report = score.original.synthetic(manifest)
    report.update(revision="ob-2", registration=score.REGISTRATION)
    run = {key: report[key] for key in ("registration", "peer", "candidate", "gates")}
    run.update(limits=manifest["limits"], permissions="synthetic", checks="unit tests",
               clock="test", command="synthetic", environment="test")
    evidence = {"run": run, "setup": {}, "events": {}}
    for side in score.SIDES:
        evidence["setup"][side] = {"setup_seconds": 1, "artifact": peer["digest"]}
    for row in report["rows"]:
        evidence["events"][row["id"]] = {
            side: {"observation": row[side], "request": row[side]["inputs"], "seconds": 1,
                   "values": {"synthetic": True}} for side in score.SIDES
        }
    return manifest, report, evidence


def fail_call(sample, side):
    _, report, evidence = sample
    row = report["rows"][0]
    row[side].update(status="failure", details="execution")
    module = "construction_calculators.concrete_slab" if side == "baseline" else "openbuild_ontario"
    function = "calculate_concrete_slab" if side == "baseline" else "run"
    trace = [{"module": module, "function": function, "line": 7}]
    event = evidence["events"][row["id"]][side]
    event["values"] = {"exception": "ArithmeticError", "trace": trace}
    return event


@pytest.mark.parametrize("sides,verdict", [
    ([], "tie"), (["baseline"], "win"), (["candidate"], "loss"),
    (["baseline", "candidate"], "loss"),
])
def test_failure_symmetry(modules, sample, sides, verdict):
    _, score, _ = modules
    for side in sides:
        fail_call(sample, side)
    result = score.replay(*sample)
    assert result["verdict"] == verdict
    assert result["required"] == result["paired"] == 6
    assert len(result["incorrect"]) == (2 if "candidate" in sides else 0)
    assert len(result["gains"]) == (2 if sides == ["baseline"] else 0)
    assert len(result["losses"]) == (2 if sides == ["candidate"] else 0)


def test_no_win_on_incomplete_or_held_evidence(modules, sample):
    _, score, _ = modules
    manifest, report, evidence = sample
    event = fail_call(sample, "baseline")
    for patch in ({"seconds": 61}, {"request": {}}, {"observation": {}},
                  {"values": {"exception": "OverflowError", "trace": []}}):
        with pytest.raises(ValueError):
            score.cells(report["rows"][0]["baseline"], {**event, **patch}, "1.0.1",
                        manifest["peers"]["buildvision"]["cases"][0], manifest, "baseline")
    for gate in score.original.GATES:
        report["gates"][gate] = False
        expected = "loss" if gate in ("safety", "correctness") else "blocked"
        assert score.replay(*sample)["verdict"] == expected
        report["gates"][gate] = True
    event["values"]["trace"][0]["module"] = "adapter"
    with pytest.raises(ValueError, match="foreign trace"):
        score.replay(*sample)
    report["rows"].pop()
    with pytest.raises(ValueError, match="missing, extra"):
        score.replay(*sample)
    for peer in ("canadian", "obc_chat"):
        with pytest.raises(ValueError, match="held"):
            score.replay(manifest, dict(report, peer=peer), evidence)


def test_only_subject_frames_count(modules, monkeypatch):
    _, _, worker = modules

    def calculate(*args):
        return 1 / 0

    with pytest.raises(ZeroDivisionError):
        worker.observe("candidate", calculate, "test", {})
    monkeypatch.setitem(worker.PACKAGES, "candidate", __name__)
    with pytest.raises(worker.SubjectFailure) as caught:
        worker.observe("candidate", calculate, "test", {"amount": 5})
    event, = caught.value.args
    assert event["status"] == "failure"
    assert event["request"] == {"amount": 5}
    assert event["values"]["exception"] == "ZeroDivisionError"
    assert event["values"]["trace"][0]["function"] == "calculate"
    with pytest.raises(ValueError):
        worker.observe("candidate", int, "invalid")


def test_isolation_nonzero_and_deadline_block(modules, monkeypatch):
    runner, _, _ = modules
    attempts = []

    def failed(command, **kwargs):
        attempts.append(command)
        assert "(deny network*)" in command[2]
        assert "-I" in command and kwargs["env"] == {}
        assert kwargs["timeout"] == 60 and kwargs["input"] == '{"test":true}'
        return subprocess.CompletedProcess(command, 1, "", "broken")

    monkeypatch.setattr(subprocess, "run", failed)
    with pytest.raises(RuntimeError):
        runner.runner.probe("python", "candidate", {"test": True}, 60, runner.WORKER)
    assert len(attempts) == 1


def test_freeze_and_replay_digests(modules, sample, tmp_path, monkeypatch):
    runner, score, _ = modules
    manifest, report, evidence = sample
    path = tmp_path / "report.json"
    log = tmp_path / "report.json.evidence"
    report["evidence_sha256"] = runner.save(log, evidence)
    digest = runner.save(path, report)
    monkeypatch.setattr(score, "corpus", lambda: manifest)
    assert score.verify(path, digest)["verdict"] == "tie"
    with pytest.raises(FileExistsError):
        runner.save(path, report)
    log.write_bytes(log.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(path, digest)
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(path, digest)
    record = dict(evidence["run"], review="synthetic",
                  development_sha256=runner.save(tmp_path / "development.json", evidence))
    freeze = tmp_path / "freeze.json"
    runner.save(freeze, record)
    version = report["candidate"]
    assert runner.admission(freeze, version, "test", manifest) == record
    with pytest.raises(ValueError, match="wrong frozen"):
        runner.admission(freeze, "b" * 40, "test", manifest)
    with pytest.raises(ValueError, match="environment"):
        runner.admission(freeze, version, "changed", manifest)
    with pytest.raises(ValueError, match="changed file"):
        (tmp_path / "development.json").write_text("{}")
        runner.admission(freeze, version, "test", manifest)


def test_blocked_replay_both_revisions(modules, tmp_path):
    runner, score, _ = modules
    path = tmp_path / "blocked.json"
    report = {"revision": "ob-2", "peer": "buildvision", "mode": "blocked",
              "reason": "unverified", "retry": "verify release"}
    digest = runner.save(path, report)
    cmd = [sys.executable, "-m", "benchmarks.ob2.score", "--report", str(path), "--sha256", digest]
    assert json.loads(subprocess.check_output(cmd, cwd=ROOT))["paired"] == 0
    with pytest.raises(ValueError, match="wrong revision"):
        score.original.replay(score.corpus(), report)
    with pytest.raises(ValueError, match="wrong revision"):
        score.replay(score.corpus(), dict(report, revision="ob-1"))


@pytest.mark.parametrize("side", ["baseline", "candidate"])
def test_failure_requires_registered_call_boundary(modules, sample, side):
    _, score, _ = modules
    event = fail_call(sample, side)
    event["values"]["exception"] = "TimeoutExpired"
    with pytest.raises(ValueError, match="unexpected exception"):
        score.replay(*sample)
    event["values"]["exception"] = "ZeroDivisionError"
    event["values"]["trace"][0]["function"] = "unrelated"
    with pytest.raises(ValueError, match="wrong call boundary"):
        score.replay(*sample)


@pytest.mark.parametrize("side", ["baseline", "candidate"])
def test_unregistered_transport_cannot_score_a_timeout(modules, sample, side):
    _, score, _ = modules
    manifest, report, evidence = sample
    peer = manifest["peers"]["construction"]
    case = next(c for c in peer["cases"] if c["split"] == "development")
    peer["cases"] = [case]
    report.update(peer="construction", digest=peer["digest"],
                  rows=score.original.synthetic(manifest, "construction")["rows"])
    evidence["run"]["peer"] = report["peer"]
    evidence["setup"]["baseline"]["artifact"] = peer["digest"]
    pair = {s: {"observation": report["rows"][0][s], "request": case["inputs"],
                "seconds": 1, "values": {"synthetic": True}} for s in score.SIDES}
    evidence["events"] = {case["id"]: pair}
    assert score.replay(*sample)["verdict"] == "tie"
    pair[side]["observation"].update(status="failure", details="execution")
    pair[side]["values"] = {"exception": "TimeoutExpired", "trace": [
        {"module": "subprocess", "function": "run", "line": 570}]}
    with pytest.raises(ValueError, match="unregistered failure evidence"):
        score.replay(*sample)
    pair[side]["values"]["exception"] = "ArithmeticError"
    with pytest.raises(ValueError, match="unregistered failure evidence"):
        score.replay(*sample)


def test_archived_reviewed_evaluation(modules):
    _, score, _ = modules
    folder = ROOT / "benchmarks/ob2/runs/2026-12-29-ab561d3"
    path = folder / "evaluation/report.json"
    recorded = "8677ad899bf51aafd176fe8a82a5e8d1f2138ffe68b364c42028b17aa9a2bbda"
    result = score.verify(path, recorded)
    assert result == score.read_json(folder / "verdict.json")
    assert result["paired"] == result["required"] == 8
    assert result["verdict"] == "win" and len(result["gains"]) == 4
    assert not result["losses"] and not result["incorrect"] and not result["failed_gates"]
