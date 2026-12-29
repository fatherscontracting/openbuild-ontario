"""Check commitments and public shape coverage without printing reserved records."""

from hashlib import sha256
from pathlib import Path

from benchmarks import score as original
from benchmarks.ob2 import score
from benchmarks.score import canonical, read_json, require
from . import adapter


HERE = Path(__file__).resolve().parent
RESERVED = "e9b9744ea7492ed87a39f108088426b0950568f81603fede8936624071193e93"
RULES = "440ad2421d39ba83a52bb34b48de884d87561bf3b969d6b8bcdcdea2926ee073"
ROUND = sha256((original.MANIFEST_SHA + score.REGISTRATION + RULES + RESERVED).encode()).hexdigest()
SHAPES = {
    ("convert", "m"), ("convert", "ft2"), ("convert", "ft3"),
    ("markup", "zero"), ("markup", "rate"), ("margin", "zero"), ("margin", "rate"),
    ("bids", "gap"), ("bids", "plug"), ("bids", "zero plug"),
}


def development(peer):
    return [c for c in peer["cases"] if c["split"] == "development"]


def probes(peer):
    return {**{c["id"]: c["inputs"] for c in development(peer)},
            **{f"control-{n}": x for n, x in enumerate(adapter.CONTROLS)}}


def check_public(peer):
    examples = probes(peer)
    require({adapter.shape(x) for x in examples.values()} == SHAPES, "incomplete coverage")
    for x in examples.values():
        for side in score.SIDES:
            adapter.messages(side, x)


def replace_reserved(peer, fresh):
    previous = [c for c in peer["cases"] if c["split"] == "reserved"]
    old_inputs = {canonical(x) for x in adapter.CONTROLS}
    old_inputs.update(canonical(c["inputs"]) for c in peer["cases"])
    old_ids = {c["id"] for c in peer["cases"]}
    require(len(fresh) == len(previous) == 2, "incomplete registration")
    for c, old in zip(fresh, previous):
        require(c["id"] not in old_ids and canonical(c["inputs"]) not in old_inputs,
                "overlapping registration")
        require(c["split"] == "reserved" and c["kind"] == old["kind"]
                and adapter.shape(c["inputs"]) == adapter.shape(old["inputs"]),
                "changed coverage")
        for side in score.SIDES:
            adapter.messages(side, c["inputs"])
    peer["cases"] = development(peer) + fresh


def corpus():
    manifest = score.corpus()
    require(sha256((HERE / "protocol.md").read_bytes()).hexdigest() == RULES, "changed protocol")
    peer = manifest["peers"]["construction"]
    check_public(peer)
    replace_reserved(peer, read_json(HERE / "reserved.json", RESERVED))
    original.check_manifest(manifest, original.HERE.parent / "tests/fixtures")
    return manifest
