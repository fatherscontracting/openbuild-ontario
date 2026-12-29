"""Development-only mappings and fail-closed replay for the offline stdio benchmark."""

from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys

import pytest

from openbuild_ontario import run


with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from benchmarks.construction import adapter, __main__ as runner
    from benchmarks.ob2 import score
    from benchmarks.score import canonical


MANIFEST = score.corpus()
PEER = MANIFEST["peers"]["construction"]
DEV = {case["id"]: case for case in runner.cases(PEER, "development")}


def result(data):
    return {"structuredContent": data, "isError": False,
            "content": [{"type": "text", "text": canonical(data)}]}


@pytest.mark.parametrize("case", DEV.values(), ids=DEV.keys())
def test_candidate_development(case):
    inputs = case["inputs"]
    name, args = adapter.call("candidate", inputs)
    data = run(name, args)
    reply = dict(result(data), isError=data["error"] is not None)
    status, details, values = adapter.observe("candidate", inputs, reply)
    assert values and {"status": status, "details": details} == case["expected"]


def test_conversions_and_tool_errors():
    length = DEV["construction-length"]["inputs"]
    tool, args = adapter.call("baseline", length)
    assert tool == "convert_units" and args == dict(value=10, from_unit="FT", to_unit="M")
    assert Decimal(length["ft"]) * Decimal("0.3048") == Decimal("3.048")
    mismatch = DEV["construction-dimension"]["inputs"]
    assert adapter.call("baseline", mismatch)[1] == dict(value=7, from_unit="LF", to_unit="SF")
    reply = {"isError": True, "content": [{"type": "text", "text": "unverified exception"}]}
    with pytest.raises(ValueError, match="unattributed"):
        adapter.observe("baseline", mismatch, reply)
    reply["content"][0]["text"] = "LF cannot be converted to SF without width"
    assert adapter.observe("baseline", mismatch, reply)[:2] == ("reject", "dimension")


@pytest.mark.parametrize("task", ["markup", "margin"])
def test_synthetic_cad_prices(task):
    inputs = dict(task=task, cad=45, pct=8)
    name, args = adapter.call("baseline", inputs)
    assert name == "markup_margin" and args == {"cost": 45, task + "_percent": 8}
    assert adapter.call("candidate", inputs) == (name, dict(args, currency="CAD"))
    rate = Decimal(8) / 100
    price = 45 * (1 + rate) if task == "markup" else 45 / (1 - rate)
    assert run(name, dict(args, currency="CAD"))["result"]["price"] == str(price.quantize(Decimal(".01")))
    reply = result(dict(cost=45, price=51.23, profit=6.23, markup_percent=14, margin_percent=12))
    assert adapter.observe("baseline", inputs, reply)[1] == {"price_cad": 51.23}
    reply["content"][0]["text"] = "{}"
    with pytest.raises(ValueError, match="disagree"):
        adapter.observe("baseline", inputs, reply)


def test_included_paint_is_never_a_source_for_a_plug():
    gap = DEV["construction-gap"]["inputs"]
    plugged = DEV["construction-plug"]["inputs"]
    _, args = adapter.call("baseline", gap)
    assert args == {"bids": [{"bidder": "a", "items": {"base": 800, "paint": "excluded"}},
                             {"bidder": "b", "items": {"base": 950, "paint": "included"}}]}
    assert adapter.call("baseline", plugged) == ("bid_level", dict(args, plugs={"paint": 170}))
    assert "plug" not in adapter.call("candidate", gap)[1]["a"]["lines"][1]
    assert adapter.call("candidate", plugged)[1]["a"]["lines"][1]["plug"] == 170

    a = dict(bidder="a", quoted=800, plugs_added=0, leveled_total=800,
             gaps=["paint"], still_unpriced=["paint"])
    b = dict(bidder="b", quoted=950, plugs_added=0, leveled_total=950, gaps=[], still_unpriced=[])
    paint = {"a": dict(amount=None, status="excluded"), "b": dict(amount=0, status="included")}
    data = dict(ranking=[b, a], table=[dict(item="paint", bids=paint)],
                headline="b is lowest after leveling.")
    status, details, values = adapter.bids("baseline", data)
    assert (status, details) == ("ok", "accepted")
    assert values["lowest"] == "b" and values["rows"]["a"]["still_unpriced"] == ["paint"]
    a.update(still_unpriced=[], plugs_added=340, leveled_total=1140)
    assert adapter.bids("baseline", data)[1] == {"adjusted_cad": 1140, "complete_cad": 950}
    data["headline"] = ""
    with pytest.raises(ValueError, match="headline"):
        adapter.bids("baseline", data)


@pytest.mark.parametrize("wire", [b"", b"{}\n", b'{"jsonrpc":"2.0","id":0,"error":{"code":-32602}}\n{}\n{}'])
def test_missing_response_and_rpc_errors_block(wire):
    with pytest.raises(ValueError):
        adapter.check_session("baseline", [], wire)


def test_missing_checkout_cannot_admit_or_score(tmp_path, monkeypatch):
    monkeypatch.delenv("CONSTRUCTION_DIR", raising=False)
    folder = tmp_path / "run"
    command = [sys.executable, "-m", "benchmarks.construction", "--report", "--output", folder]
    process = subprocess.run(command, capture_output=True, text=True)
    assert process.returncode
    digest = process.stderr.splitlines()[0].split()[-1]
    report = folder / "report.json"
    assert json.loads(report.read_bytes())["mode"] == "blocked"
    verdict = score.verify(report, digest)
    assert verdict["verdict"] == "blocked" and verdict["paired"] == 0 and verdict["required"] == 7
    assert subprocess.run(command, capture_output=True).returncode
    report.write_bytes(report.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed file"):
        score.verify(report, digest)


def test_freeze_required_before_reserved(tmp_path):
    with pytest.raises(ValueError, match="missing freeze"):
        runner.admission(None, {}, MANIFEST)
    path = tmp_path / "freeze.json"
    path.write_text('{"candidate":"old"}')
    with pytest.raises(ValueError, match="changed candidate"):
        runner.admission(path, {"candidate": "new"}, MANIFEST)


def test_archived_incomplete_run_has_no_score():
    folder = Path(runner.__file__).parent / "runs/2026-12-29-e3be672"
    report = folder / "evaluation/report.json"
    digest = "6fd6241aba933647a8db82ec36d15eac7931406f644de8802a1219ddade1be2d"
    verdict = score.verify(report, digest)
    assert verdict == score.read_json(folder / "verdict.json")
    assert verdict["verdict"] == "blocked" and verdict["paired"] == 0 and verdict["required"] == 7
    assert not report.with_suffix(".json.evidence").exists()
    freeze = folder / "dev/freeze.json"
    run_record = score.read_json(folder / "evaluation/start.json")
    score.read_json(freeze, "9b838220c98f1ab1b1b36f3dac66fadc6b0caf2cd0ac08452880e392ab7afb32")
    runner.admission(freeze, run_record.copy(), MANIFEST)
    log = folder / "evaluation/calls.jsonl"
    assert runner.sha256(log.read_bytes()).hexdigest() == (
        "157968d9cc4d7a8f052dbffa2a337bd8ed20333437dbac322457bcda7d186162")
    entries = [json.loads(line) for line in log.read_bytes().splitlines()]
    assert len([entry for entry in entries if "observation" in entry]) == 12
    assert set(entries[-1]) == {"side", "inputs", "id"}
