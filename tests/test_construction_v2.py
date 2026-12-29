"""Public synthetic controls and aggregate round two admission checks."""

from copy import deepcopy
from pathlib import Path
import subprocess

import pytest

with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from benchmarks.construction.v2 import adapter, registration, run, score
    from benchmarks.ob2 import score as ob2


def test_commitments_and_coverage():
    manifest = registration.corpus()
    peer = manifest["peers"]["construction"]
    assert len(peer["cases"]) == 7
    assert len(registration.development(peer)) == 5
    assert len(registration.probes(peer)) == 10
    assert len(registration.SHAPES) == 10


@pytest.mark.parametrize("target,source,label", [
    ("m", "FT", "M"), ("ft2", "LF", "SF"), ("ft3", "FT", "CF"),
])
def test_unit_labels_and_missing_mapping(target, source, label, monkeypatch):
    x = {"task": "convert", "ft": 53, "to": target}
    baseline, candidate = [adapter.messages(side, x)[-1]["params"] for side in ob2.SIDES]
    assert baseline == {"name": "convert_units", "arguments": {
        "value": 53, "from_unit": source, "to_unit": label}}
    assert candidate == {"name": "convert", "arguments": {"measurement": "53 ft", "to": target}}
    monkeypatch.delitem(adapter.UNITS, target)
    monkeypatch.setattr(registration, "read_json", lambda *args: pytest.fail("opened reserved file"))
    with pytest.raises(ValueError, match="unmapped target"):
        registration.corpus()


@pytest.mark.parametrize("x", [
    {"task": "convert", "ft": 53},
    {"task": "convert", "ft": 53, "to": "kg"},
    {"task": "markup", "cad": True, "pct": 12},
    {"task": "margin", "cad": 42, "pct": 100},
    {"task": "bids", "excluded": "paint", "base_cad": 200, "complete_cad": 210},
])
def test_undeclared_inputs(x):
    with pytest.raises(ValueError):
        adapter.messages("baseline", x)


def test_rejection_requires_evidence():
    def reply(text):
        return {"isError": True, "content": [{"type": "text", "text": text}]}

    x = adapter.CONTROLS[0]
    for text in ("unknown error", "no conversion from FT to M", "unexpected exception"):
        with pytest.raises(ValueError, match="unattributed"):
            adapter.observe("baseline", x, reply(text))
    obs = adapter.observe("baseline", x, reply("no conversion from FT to CF. Units available: CF, FT"))
    assert obs[:2] == ("reject", "other")
    assert obs[2]["cause"] == "unavailable pair"


def test_public_controls_are_required(monkeypatch):
    monkeypatch.setattr(adapter, "CONTROLS", adapter.CONTROLS[1:])
    with pytest.raises(ValueError, match="incomplete coverage"):
        registration.corpus()


def test_overlap_rejected():
    peer = ob2.corpus()["peers"]["construction"]
    case = deepcopy(registration.development(peer)[0])
    case["split"] = "reserved"
    case["id"] = "construction-synthetic"
    with pytest.raises(ValueError, match="overlapping"):
        registration.replace_reserved(peer, [case, case])


@pytest.mark.parametrize("failure", ["timeout", "exit", "empty"])
def test_transport_never_scores(failure, tmp_path, monkeypatch):
    calls = []

    def failed(command, **kwargs):
        calls.append(command)
        assert command[:3] == run.prior.SANDBOX
        assert command[-2:] == ["--edition", "offline"]
        assert kwargs["env"] == {} and kwargs["timeout"] == 60
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, 60)
        return subprocess.CompletedProcess(command, int(failure == "exit"), b"",
                                           b"construction-reference: call convert_units\n")

    monkeypatch.setattr(subprocess, "run", failed)
    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        run.probe("baseline", tmp_path, adapter.CONTROLS[0], "test", 60)
    assert len(calls) == 1


def test_missing_checkout_and_report_integrity(tmp_path, monkeypatch):
    manifest = registration.corpus()
    monkeypatch.setenv("CONSTRUCTION_DIR", str(tmp_path / "missing"))
    with pytest.raises(ValueError, match="missing Construction checkout"):
        run.collect(tmp_path, {}, manifest, {})
    path = tmp_path / "report.json"
    report = {"revision": "ob-2", "round": registration.ROUND, "peer": "construction",
              "mode": "blocked", "reason": "missing pin", "retry": "restore verified checkout"}
    digest = run.prior.save(path, report)
    verdict = score.verify(path, digest)
    assert verdict["verdict"] == "blocked" and verdict["paired"] == 0
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(path, digest)
    monkeypatch.setattr(registration, "RESERVED", "0" * 64)
    with pytest.raises(ValueError, match="changed file"):
        registration.corpus()


def test_missing_and_stale_freeze_stop_before_execution(tmp_path, monkeypatch):
    manifest = registration.corpus()
    monkeypatch.setattr(run, "start", lambda *_: {"candidate": "new"})
    monkeypatch.setattr(run, "collect", lambda *_: pytest.fail("started evaluation"))
    path = tmp_path / "freeze.json"
    with pytest.raises(FileNotFoundError):
        run.evaluate(tmp_path, path, manifest)
    run.prior.save(path, {"candidate": "old"})
    with pytest.raises(ValueError, match="stale freeze"):
        run.evaluate(tmp_path, path, manifest)


def test_registered_development_log_and_missing_control(tmp_path):
    folder = registration.HERE / "runs/2026-12-29-cc7c30c/dev"
    digest = "2969d61dbeb4c5df1be23e9c449613e5cd6cf8cb3d07a28fe6b1a90f055c190f"
    evidence = run.read_json(folder / "development.json", digest)
    manifest = registration.corpus()
    keys = registration.probes(manifest["peers"]["construction"])
    run.validate(evidence, manifest, development=True)
    run.check_log(folder, evidence, keys)
    run.prior.save(tmp_path / "start.json", evidence["run"])
    (tmp_path / "calls.jsonl").write_bytes((folder / "calls.jsonl").read_bytes() + b" ")
    with pytest.raises(ValueError, match="log mismatch"):
        run.check_log(tmp_path, evidence, keys)
    del evidence["events"]["control-0"]
    with pytest.raises(ValueError, match="invalid events"):
        run.validate(evidence, manifest, development=True)


@pytest.mark.parametrize("side", ob2.SIDES)
@pytest.mark.parametrize("target", ["m", "ft2", "ft3"])
def test_only_observed_numeric_conversions_can_be_accepted(side, target):
    x = {"task": "convert", "ft": 53, "to": target}

    def observe(value):
        if side == "candidate":
            data = {"operation": "convert", "error": None,
                    "units": {"value": target}, "result": {"value": value}}
        else:
            source, label = adapter.UNITS[target]
            data = {"from_unit": source, "to_unit": label, "value": 53, "result": value}
        reply = {"isError": False, "structuredContent": data,
                 "content": [{"type": "text", "text": run.canonical(data)}]}
        return adapter.observe(side, x, reply)

    for value in (None, False, True, "0"):
        with pytest.raises(ValueError, match="missing conversion result"):
            observe(value)
    for value in (0, 16.1544):
        assert observe(value)[:2] == ("ok", {"m": value} if target == "m" else "accepted")


def test_paired_archive_and_independent_tampering(tmp_path):
    import shutil

    archive = registration.HERE / "runs/2026-12-29-3e03ffb"
    digest = "c560a52e803cefcca8ba179c59e0195ff1e5db6f4cfe76a75ad43c58b2764559"
    report = archive / "evaluation/report.json"
    verdict = score.verify(report, digest)
    assert verdict == run.read_json(archive / "verdict.json")
    assert verdict["verdict"] == "win" and verdict["paired"] == verdict["required"] == 7
    assert len(verdict["gains"]) == 3 and not verdict["losses"] and not verdict["incorrect"]
    freeze = archive / "dev/freeze.json"
    run.read_json(freeze, "128a6ff15494659ae5838d66122651490a81ee5b72b5b7759ae0462ed7a737d0")
    start = run.read_json(report.parent / "start.json")
    run.admit(freeze, start.copy(), registration.corpus())
    with pytest.raises(ValueError):
        ob2.verify(report, digest)
    for name in ("report.json", "report.json.evidence", "calls.jsonl", "start.json"):
        folder = tmp_path / ("copy-" + name)
        shutil.copytree(report.parent, folder)
        path = folder / name
        path.write_bytes(path.read_bytes() + b" ")
        with pytest.raises(ValueError):
            score.verify(folder / "report.json", digest)
