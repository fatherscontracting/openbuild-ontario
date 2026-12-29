"""Development-only mapping checks. No peer package or reserved inputs required."""

from dataclasses import make_dataclass
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def bench(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from benchmarks.buildvision import __main__ as module, adapter

    manifest = module.score.read_json(module.score.MANIFEST, module.score.MANIFEST_SHA)
    peer = manifest["peers"]["buildvision"]
    cases = [json.loads(line) for line in module.score.generate(peer, "development")]
    return SimpleNamespace(module=module, adapter=adapter, peer=peer, manifest=manifest,
                           cases={c["id"]: c for c in cases})


def test_independent_development_answers_and_candidate(bench):
    foot = Decimal("0.3048")
    net = Decimal(20 * 12 * 4) / 12
    assert Decimal("6.096") * Decimal("3.6576") * Decimal("0.1016") / foot**3 == net == 80
    assert 15000 / (1 - Decimal("0.20")) == 18750
    assert 15000 * (1 + Decimal("0.20")) == 18000
    assert 10 * 10 / 20 == 5
    assert len(bench.cases) == 6
    for case in bench.cases.values():
        result = bench.adapter.candidate(case["inputs"])
        assert {k: result[k] for k in ("status", "details")} == case["expected"]
        assert result["response_bytes"] > 0
    slab = bench.cases["buildvision-imperial"]["inputs"]
    gross = bench.adapter.candidate(dict(slab, waste_pct=10))
    assert gross["details"] == {"net_ft3": net, "gross_ft3": net * Decimal("1.1")}


@pytest.fixture
def typed(monkeypatch):
    # Deliberately off-oracle results expose answer substitution and rounding.
    concrete = SimpleNamespace(
        ConcreteSlabInput=make_dataclass("Slab", ["length", "width", "thickness", "units"]),
        calculate_concrete_slab=lambda req: make_dataclass(
            "Volume", ["volume_cubic_yards", "volume_cubic_meters"])(3.012345, 2.3),
    )
    flooring = SimpleNamespace(
        _FLOORING_DEFAULTS={"laminate": {"box_coverage": 20}},
        FlooringInput=make_dataclass("Floor", ["l", "w", "pw", "pl", "waste", "kind", "units"]),
        calculate_flooring=lambda req: make_dataclass(
            "Area", ["total_area_with_waste", "boxes_needed"])(101.25, 6),
    )
    price = make_dataclass("Price", ["total_with_markup"])
    markup = SimpleNamespace(
        MarkupFromCostInput=make_dataclass("Markup", ["costs", "markup_percent"]),
        MarkupFromMarginInput=make_dataclass("Margin", ["costs", "desired_margin"]),
        calculate_markup=lambda req: price(41.12345),
        calculate_markup_from_margin=lambda req: price(53.98765),
    )
    modules = SimpleNamespace(concrete_slab=concrete, flooring=flooring, markup=markup)
    monkeypatch.setitem(sys.modules, "construction_calculators", modules)
    return modules


def test_typed_calls_and_capability(bench, typed):
    call = bench.adapter.baseline
    results = {key: call(case["inputs"]) for key, case in bench.cases.items()}
    metric = results["buildvision-metric"]
    assert metric["request"] == {"length": 6.096, "width": 3.6576, "thickness": 10.16,
                                 "units": "metric"}
    assert metric["details"] == {"net_ft3": 3.012345 * 27}
    assert results["buildvision-units"]["request"]["units"] == "kg"
    assert results["buildvision-units"]["details"] == "accepted"
    assert results["buildvision-boxes"]["details"] == {"gross_ft2": 101.25, "boxes": 6}
    assert results["buildvision-margin"]["details"] == {"price_cad": 53.98765}
    assert results["buildvision-markup"]["details"] == {"price_cad": 41.12345}
    slab = bench.cases["buildvision-imperial"]["inputs"]
    assert call(dict(slab, waste_pct=10)) == {"waste_supported": False}
    typed.flooring._FLOORING_DEFAULTS["laminate"]["box_coverage"] = 21
    with pytest.raises(ValueError, match="coverage"):
        call(bench.cases["buildvision-boxes"]["inputs"])


def test_crashes_and_incomplete_outputs_never_become_rejections(bench, typed):
    margin = bench.cases["buildvision-margin"]["inputs"]
    typed.markup.calculate_markup_from_margin = lambda req: 1 / 0
    with pytest.raises(ZeroDivisionError):
        bench.adapter.baseline(margin)
    typed.markup.calculate_markup_from_margin = lambda req: make_dataclass("Empty", [])()
    with pytest.raises(KeyError):
        bench.adapter.baseline(margin)


def test_missing_or_changed_pin_blocks_before_execution(bench, tmp_path, monkeypatch):
    module = bench.module
    data = b"synthetic test pin"
    digest = sha256(data).hexdigest()
    monkeypatch.setattr(module, "PIN", digest)
    peer = dict(bench.peer, digest="sha256:" + digest)
    info = {"name": "buildvision-construction-calculators", "version": "1.0.1",
            "requires_python": ">=3.9", "requires_dist": None}
    for mode in ("missing", "wrong bytes", "wrong metadata", "yanked", "match"):
        if mode != "missing":
            (tmp_path / module.WHEEL).write_bytes(b"changed" if mode == "wrong bytes" else data)
            file = {"filename": module.WHEEL, "yanked": mode == "yanked",
                    "digests": {"sha256": "0" * 64 if mode == "wrong metadata" else digest}}
            (tmp_path / "release.json").write_text(json.dumps({"info": info, "urls": [file]}))
        report = module.report(tmp_path, peer)
        assert ("markup.py:93" if mode == "match" else "lack a verified") in report["reason"]
        result = module.score.replay(bench.manifest, report)
        assert (result["verdict"], result["paired"], result["required"]) == ("blocked", 0, 8)
    assert "lack a verified" in module.report(tmp_path, bench.peer)["reason"]


def test_blocked_cli_replay_and_tamper(tmp_path):
    command = [sys.executable, "-m", "benchmarks.buildvision", "--report"]
    data = subprocess.check_output(command, cwd=ROOT, env={"BUILDVISION_DIR": str(tmp_path)})
    path = tmp_path / "report.json"
    recorded = sha256(data).hexdigest()
    path.write_bytes(data)
    replay = [sys.executable, str(ROOT / "benchmarks/score.py"), "--report", str(path),
              "--sha256", recorded]
    first = subprocess.check_output(replay)
    assert first == subprocess.check_output(replay)
    assert json.loads(first)["verdict"] == "blocked"
    path.write_bytes(data + b" ")
    result = subprocess.run(replay, capture_output=True)
    assert result.returncode != 0 and b"changed file" in result.stderr


def test_archived_admission_and_development_cells(bench):
    folder = ROOT / "benchmarks/buildvision/runs/2026-12-29-1ada6e4"
    score = bench.module.score
    report = score.read_json(folder / "report.json",
                             "08022d75479bae1fcf4a9927d4a3cc5272c42083623fb736f20fb1f31747713e")
    verdict = score.replay(bench.manifest, report)
    assert (verdict["verdict"], verdict["paired"], verdict["required"]) == ("blocked", 0, 8)
    assert "markup.py:93" in verdict["reason"]
    data = (folder / "development.jsonl").read_bytes()
    assert sha256(data).hexdigest() == "c36c861486d3c45d36991e317afff6eb76bf467a227483a09b7905cb430ce9fa"
    records = iter(map(json.loads, data.splitlines()))
    header = next(records)
    assert header["baseline"] == bench.peer["version"]
    assert header["limits"] == bench.manifest["limits"]
    for side in ("baseline", "candidate"):
        setup = next(records)
        assert setup["side"] == side and setup["setup_seconds"] <= header["limits"]["setup_seconds"]
        if side == "baseline":
            assert setup["wheel_sha256"] == bench.module.PIN
        for key, case in bench.cases.items():
            row = next(records)
            assert (row["id"], row["side"]) == (key, side)
            assert row["seconds"] <= header["limits"]["case_seconds"]
            observed = {field: row[field] for field in ("inputs", "status", "details")}
            cells = score.observation(dict(observed, version=header[side]), header[side], case,
                                      bench.manifest["absolute_tolerance"])
            match = (side, key) != ("baseline", "buildvision-units")
            assert cells == row["cells"] == {"status": match, "details": match}
        probe = next(records)
        assert (probe["side"], probe["probe"]) == (side, "waste")
        if side == "baseline":
            assert probe["waste_supported"] is False
        else:
            assert probe["details"] == {"net_ft3": 80, "gross_ft3": 88}
    assert not list(records)
