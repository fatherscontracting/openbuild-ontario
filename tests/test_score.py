"""Exercise the frozen generator and scorer without running any subject."""

from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

# The installed pytest entry point need not put the checkout on sys.path.
script = Path(__file__).resolve().parents[1] / "benchmarks" / "score.py"
spec = spec_from_file_location("score", script)
score = module_from_spec(spec)
spec.loader.exec_module(score)


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.manifest = score.read_json(score.MANIFEST, score.MANIFEST_SHA)
        self.peers = self.manifest["peers"]
        self.report = score.synthetic(self.manifest)
        self.rows = self.report["rows"]
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(score.HERE / "score.py"), *args],
            capture_output=True, text=True, timeout=10,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("invalid evidence", result.stderr)
        return result.stdout

    def test_registration(self):
        summary = json.loads(self.cli("--check-manifest"))
        self.assertEqual((summary["peers"], summary["cases"], summary["reserved"]), (5, 39, 12))
        self.assertEqual(set(summary["holds"]), {"obc_chat", "canadian"})
        self.assertEqual([len(self.peers[name]["cases"]) for name in score.PEERS],
                         [8, 7, 6, 6, 12])

    def test_deterministic_generator_and_default_split(self):
        for peer in self.peers.values():
            for split in ("development", "reserved"):
                lines = list(score.generate(peer, split))
                self.assertEqual(lines, list(score.generate(peer, split)))
                self.assertEqual([sha256(line.encode()).hexdigest() for line in lines],
                                 [c["sha256"] for c in peer["cases"] if c["split"] == split])
        development = self.cli("--generate", "buildvision").splitlines()
        self.assertEqual(len(development), 6)
        self.assertTrue(all(json.loads(line)["split"] == "development" for line in development))

    def test_duplicate_split_edited_oracle_and_metadata(self):
        cases = self.peers["dust2"]["cases"]
        original = cases[-1]
        cases[-1] = cases[0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score.check_manifest(self.manifest, self.folder)
        cases[-1] = original
        cases[0]["expected"]["status"] = "reject"
        with self.assertRaisesRegex(ValueError, cases[0]["id"]):
            score.check_manifest(self.manifest, self.folder)
        path = self.folder / "edited.json"
        self.peers["canadian"]["hold"] = None
        path.write_text(json.dumps(self.manifest))
        with self.assertRaisesRegex(ValueError, "changed file"):
            score.read_json(path, score.MANIFEST_SHA)

    def test_reserved_fixture_leak(self):
        reserved = self.peers["construction"]["cases"][-1]
        for value in (reserved["id"], reserved["inputs"], {reserved["id"]: {}}):
            (self.folder / "nested.json").write_text(json.dumps([{"example": value}]))
            with self.assertRaisesRegex(ValueError, "reserved fixture"):
                score.check_manifest(self.manifest, self.folder)

    def test_reference_answers(self):
        def answer(peer, suffix):
            case = next(c for c in self.peers[peer]["cases"] if c["id"] == peer + "-" + suffix)
            self.assertEqual(case["split"], "development")
            return case["inputs"], case["expected"]

        slab, expected = answer("buildvision", "imperial")
        length, width = slab["ft"]
        self.assertEqual(expected["details"]["net_ft3"], length * width * slab["inch"] / 12)
        self.assertEqual(expected["details"]["net_ft3"], 80)
        self.assertEqual(answer("buildvision", "margin")[1]["details"]["price_cad"], 15000 / 0.8)
        length, expected = answer("construction", "length")
        self.assertEqual(expected["details"]["m"], length["ft"] * 12 * 25.4 / 1000)
        # Edition crosswalk from Ontario's compendium preface, linked in protocol.md.
        for peer, suffix, year, status, regulation in (
            ("canadian", "edition", "2024", "current", "163/24"),
            ("obc_chat", "paraphrase", "2024", "current", "163/24"),
            ("canadian", "typo", "2012", "historical", "332/12"),
        ):
            lookup, expected = answer(peer, suffix)
            self.assertIn(year, lookup["query"])
            self.assertEqual(expected, {"status": status, "details": regulation})
        for surface in ("browser", "cli"):
            zone, expected = answer("dust2", surface + "-fraction")
            self.assertNotEqual(zone["zones"]["seats"] % 1, 0)
            self.assertEqual(expected, {"status": "reject", "details": "seats"})

    def test_no_aggregation_or_incorrect_ties(self):
        self.assertEqual(score.replay(self.manifest, self.report)["verdict"], "tie")
        self.rows[0]["baseline"]["details"] = {"net_ft3": 0}
        self.assertEqual(score.replay(self.manifest, self.report)["verdict"], "win")
        self.rows[2]["candidate"].update(status="ok", details="accepted")
        result = score.replay(self.manifest, self.report)
        self.assertEqual(result["verdict"], "loss")
        self.assertEqual((len(result["gains"]), len(result["losses"])), (1, 2))
        self.rows[2]["baseline"].update(status="ok", details="accepted")
        self.assertEqual(score.replay(self.manifest, self.report)["verdict"], "loss")

    def test_gate_failure_overrides_improvement(self):
        self.rows[0]["baseline"]["details"] = {"net_ft3": 12}
        for gate in score.GATES:
            self.report["gates"][gate] = False
            result = score.replay(self.manifest, self.report)
            self.assertEqual(result["verdict"],
                             "loss" if gate in ("safety", "correctness") else "blocked")
            self.assertEqual(result["failed_gates"], [gate])
            self.report["gates"][gate] = True

    def test_missing_unshared_duplicate_or_changed_pair(self):
        for rows in ([], self.rows[:-1], self.rows + self.rows[:1], self.rows[:-1] + self.rows[:1]):
            with self.assertRaises(ValueError):
                score.replay(self.manifest, {**self.report, "rows": rows})
        for field, value in (("shared", False), ("shared", 1), ("baseline", None)):
            with self.assertRaises(ValueError):
                score.replay(self.manifest, {**self.report, "rows": [
                    {**self.rows[0], field: value}, *self.rows[1:]]})
        for side in ("candidate", "baseline"):
            for field, value in (("version", "other"), ("inputs", {}), ("status", "unsupported"),
                                 ("details", {}), ("details", {"net_ft3": True})):
                changed = deepcopy(self.report)
                changed["rows"][0][side][field] = value
                with self.assertRaises(ValueError):
                    score.replay(self.manifest, changed)

    def test_evidence_schema(self):
        for field, value in (("revision", "next"), ("digest", "wrong"), ("mode", "live"),
                             ("gates", {**self.report["gates"], "rights": 1}),
                             ("gates", {}), ("evidence_sha256", ""), ("candidate", "HEAD")):
            with self.assertRaises(ValueError):
                score.replay(self.manifest, {**self.report, field: value})

    def test_peers_are_independent(self):
        for name in score.PEERS:
            report = score.synthetic(self.manifest, name)
            if self.peers[name]["hold"]:
                with self.assertRaisesRegex(ValueError, "held"):
                    score.replay(self.manifest, report)
                report = dict(mode="blocked", revision="ob-1", peer=name,
                              reason=self.peers[name]["hold"], retry="Recheck pinned mode and rights")
                result = score.replay(self.manifest, report)
                self.assertEqual((result["paired"], result["verdict"]), (0, "blocked"))
                with self.assertRaises(ValueError):
                    score.replay(self.manifest, {**report, "reason": " "})
            else:
                result = score.replay(self.manifest, report)
                self.assertEqual(result["paired"], len(self.peers[name]["cases"]))
            self.assertEqual(result["peer"], name)
            self.assertEqual(result["required"], len(self.peers[name]["cases"]))

    def test_tolerances_and_counts(self):
        self.rows[4]["candidate"]["details"] = {"price_cad": 18750.005}
        self.rows[0]["candidate"]["details"] = {"net_ft3": 80.00009}
        self.assertEqual(score.replay(self.manifest, self.report)["verdict"], "tie")
        self.rows[0]["candidate"]["details"] = {"net_ft3": 80.00011}
        self.assertEqual(score.replay(self.manifest, self.report)["verdict"], "loss")
        self.rows[3]["candidate"]["details"] = {"gross_ft2": 100, "boxes": 5.01}
        self.assertEqual(len(score.replay(self.manifest, self.report)["losses"]), 2)

    def test_cli_rejects_precision_loss_before_scoring(self):
        run = self.folder / "paired.json"
        raw = self.folder / "paired.json.evidence"
        raw.write_bytes(b"synthetic evidence")
        self.report["evidence_sha256"] = sha256(raw.read_bytes()).hexdigest()
        self.rows[0]["baseline"]["details"] = {"net_ft3": 79}
        original = score.canonical(self.report)
        for token, altered in (
            ('"boxes":5', '"boxes":5.0000000000000001'),
            ('"price_cad":18750', '"price_cad":18750.005000000001'),
            ("6.096", "6.09600000000000001"),
        ):
            # Change the candidate occurrence only and record the new digest
            # so this exercises numeric validation beyond the file checksum.
            before, found, after = original.rpartition(token)
            self.assertTrue(found)
            data = (before + altered + after).encode()
            run.write_bytes(data)
            self.cli("--report", str(run), "--sha256", sha256(data).hexdigest(), success=False)

    def test_replay_is_read_only_and_tampering_fails_cli(self):
        run = self.folder / "run.json"
        raw = self.folder / "run.json.evidence"
        raw.write_bytes(b"synthetic log for replay tests")
        self.report["evidence_sha256"] = sha256(raw.read_bytes()).hexdigest()
        original = json.dumps(self.report).encode()
        run.write_bytes(original)
        digest = sha256(original).hexdigest()
        args = ("--report", str(run), "--sha256", digest)
        first = self.cli(*args)
        self.assertEqual(json.loads(first)["verdict"], "tie")
        self.assertEqual(self.cli(*args), first)
        self.assertEqual(run.read_bytes(), original)
        raw.write_bytes(b"changed")
        self.cli(*args, success=False)
        raw.write_bytes(b"synthetic log for replay tests")
        run.write_bytes(original + b" ")
        self.cli(*args, success=False)
        self.rows[0]["baseline"]["inputs"] = {"task": "changed"}
        for data in (json.dumps(self.report), '{"peer":1,"peer":2}', '{"value":1e999}'):
            run.write_bytes(data.encode())
            self.cli(*args[:-1], sha256(data.encode()).hexdigest(), success=False)
