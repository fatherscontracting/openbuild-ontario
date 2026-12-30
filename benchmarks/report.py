"""Replay the eight reviewed archives and render the five offline scorecards."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from benchmarks import score as original
from benchmarks.construction.v2 import registration, run, score as round_two
from benchmarks.ob2 import buildvision, score
from benchmarks.score import canonical, read_json, require


ROOT = Path(__file__).resolve().parents[1]
BASE = "addd31d034661542ada5ee4936ad397133423dc5"
# Independent inventories from git archive of BASE. Include paths, link targets
# and content, even for records (e.g. blocked probes) outside scorer coverage.
INPUTS = ("src", "data", "web", "scripts/build_web.py", "scripts/web_guides.py",
          "pyproject.toml", "uv.lock", "README.md", "LICENSE", "LICENSE-CC-BY-4.0", "NOTICE")
HISTORICAL = "85d6453e9aa0987f87447a69640b2df37a34664b9d1289f9114a948c0165d176"
# Notices, repository links and CLI quantity display have changed. Detect
# drift, but do not attribute the archived scores to this build.
CANDIDATE = "6a7cac6ba66fd288e2d7029d63d426c0e24b77eefc7d849a1f98ac148dfb98d3"
# The transfer changed README links only. Individual run digests remain pinned.
ARCHIVE = "f18ef4341cf9b33e5251caae39cbec8d7655a5c032201f18931b8bd8ff011626"
ISSUES = "https://github.com/fatherscontracting/openbuild-ontario/issues"

# Digests from the independent run records linked on each card.
REPORTS = {
    "ob-1": ("buildvision/runs/2026-12-29-1ada6e4",
             "08022d75479bae1fcf4a9927d4a3cc5272c42083623fb736f20fb1f31747713e"),
    "ob-2": ("ob2/runs/2026-12-29-ab561d3/evaluation",
             "8677ad899bf51aafd176fe8a82a5e8d1f2138ffe68b364c42028b17aa9a2bbda"),
    "round one": ("construction/runs/2026-12-29-e3be672/evaluation",
                  "6fd6241aba933647a8db82ec36d15eac7931406f644de8802a1219ddade1be2d"),
    "round two": ("construction/v2/runs/2026-12-29-3e03ffb/evaluation",
                  "c560a52e803cefcca8ba179c59e0195ff1e5db6f4cfe76a75ad43c58b2764559"),
    "canadian": ("canadian/runs/2026-12-29-0ee9626",
                 "640639766027557400efe9c22592ce2a718831b2c1e6c9a7a372403892720eb3"),
    "chat": ("obc_chat/runs/2026-12-29-0ee9626",
             "997f6f16016cfd09e392949c4600e42071c33fbd6c9d8537a9bd3114b281d450"),
    "before": ("dust2/runs/2026-12-29-db811af",
               "36f92d5106bcde2952b4f7617055d3bdd6a85ee48bfa348a04a32a0811c3661c"),
    "after": ("dust2/runs/2026-12-29-0e8f527",
              "36f92d5106bcde2952b4f7617055d3bdd6a85ee48bfa348a04a32a0811c3661c"),
}


def inventory(root, names):
    files = {}

    def visit(path):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            files[name] = "link:" + str(path.readlink())
        elif path.is_dir():
            for child in path.iterdir():
                if child.name != "__pycache__":
                    visit(child)
        elif name != "benchmarks/report.py":
            files[name] = sha256(path.read_bytes()).hexdigest()

    for name in names:
        visit(root / name)
    return sha256(canonical(files).encode()).hexdigest()


def check_buildvision_log(folder, evidence, cases, limits, development):
    """Reconstruct the side-major journal, including the separate waste probes."""
    lines = iter((folder / "calls.jsonl").read_bytes().splitlines(keepends=True))

    def expect(record):
        require(next(lines, None) == (canonical(record) + "\n").encode(), "BuildVision log mismatch")

    for side in score.SIDES:
        setup = evidence["setup"][side]
        score.duration(setup["setup_seconds"], limits["setup_seconds"])
        require(setup["side"] == side, "wrong setup side")
        expect(setup)
        for case in cases:
            key = case["id"]
            expect({"id": key, "side": side, "inputs": case["inputs"]})
            expect(evidence["events"][key][side])
        if development:
            # Only in the independently pinned journal, never a scored event.
            probe = json.loads(next(lines, b""))
            require(probe["probe"] == "waste" and probe["side"] == side
                    and probe["inputs"]["waste_pct"] == 10, "missing waste probe")
            score.duration(probe["seconds"], limits["case_seconds"])
    require(next(lines, None) is None, "extra BuildVision call")


def reconcile(folder, result, manifest):
    dev = folder.parent / "dev"
    freeze_path = dev / "freeze.json"
    evidence = read_json(folder / "report.json.evidence")
    current = evidence["run"]
    peer = result["peer"]
    cases = manifest["peers"][peer]["cases"]
    public = registration.development(manifest["peers"][peer])
    if peer == "buildvision":
        freeze = buildvision.admission(freeze_path, current["candidate"],
                                      current["environment"], manifest)
        require(all(current[k] == v for k, v in freeze.items()), "different freeze")
        check_buildvision_log(folder, evidence, public + [
            case for case in cases if case["split"] == "reserved"
        ], manifest["limits"], False)
    else:
        # Reuse the registration's development, session and journal checks.
        admitted = current.copy()
        run.admit(freeze_path, admitted, manifest)
        require(admitted == current, "different freeze")

    prior = read_json(dev / "development.json", current["development_sha256"])
    if peer == "buildvision":
        check_buildvision_log(dev, prior, public, manifest["limits"], True)
    for directory, record in ((dev, prior), (folder, evidence)):
        require((directory / "start.json").read_bytes() ==
                (canonical(record["run"]) + "\n").encode(), "changed start bytes")

    def response(bundle, key, side):
        event = bundle["events"][key][side]
        return canonical({k: v for k, v in event.items() if k != "seconds"})

    for side in score.SIDES:
        setup = evidence["setup"][side]
        # The setuptools baseline wheel bytes vary. Its Git tree, backend,
        # installed packages and command must all reproduce.
        for key, value in setup.items():
            if key == "setup_seconds" or (side == "baseline" and key == "wheel"):
                continue
            require(value == prior["setup"][side][key], "installation changed")
        for case in public:
            key = case["id"]
            require(response(prior, key, side) == response(evidence, key, side),
                    "development response changed")
    require(read_json(folder.parent / "verdict.json") == result, "verdict changed")


def audit(root):
    require(inventory(root, INPUTS) == CANDIDATE, "candidate inputs changed, reassess claims")
    manifest = score.corpus()
    replacement = registration.corpus()
    results = {}
    for label, (name, digest) in REPORTS.items():
        path = root / "benchmarks" / name / "report.json"
        if label == "ob-1":
            result = original.replay(manifest, read_json(path, digest))
        elif label == "round two":
            result = round_two.verify(path, digest)
            reconcile(path.parent, result, replacement)
        else:
            result = score.verify(path, digest)
            if label == "ob-2":
                reconcile(path.parent, result, manifest)
        results[label] = result
    require(inventory(root, ("benchmarks",)) == ARCHIVE, "changed benchmark archive")
    return manifest, replacement, results


def outcome(result):
    paired, required = result["paired"], result["required"]
    verdict = result["verdict"]
    if verdict == "blocked":
        return f"**Blocked · {paired}/{required} pairs**"
    gains, losses = result["gains"], result["losses"]
    if verdict == "win":
        require(0 < paired == required and gains and not losses and not result["incorrect"]
                and not result["failed_gates"], "unsupported win")
    total = paired * 2
    correct = total - len(result["incorrect"])
    baseline = correct - len(gains) + len(losses)
    return (f"**{verdict.capitalize()} · {paired}/{required} pairs**. "
            f"OpenBuild passed {correct}/{total} checks and the peer passed {baseline}/{total}. "
            f"{len(gains)} gains, {len(losses)} losses.")


def table(result, cases):
    lines = ["| Task in run order | Split | Status | Detail |",
             "| --- | --- | --- | --- |"]
    for case in cases:
        row = [case["inputs"]["task"].capitalize(), case["split"]]
        for metric in ("status", "details"):
            cell = f'{case["id"]}/{metric}'
            if cell in result["gains"]:
                row.append("OpenBuild only")
            elif cell in result["losses"]:
                row.append("Peer only")
            else:
                row.append("Neither" if cell in result["incorrect"] else "Both")
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def render(manifest, replacement, results):
    peers = manifest["peers"]
    cards = {key: outcome(result) for key, result in results.items()}
    return f"""# Five offline comparisons

**Historical results only. All comparison claims for the current build are
withdrawn.** The notices, package metadata, MCP initialization and browser
pages have changed. These scores apply only to the archived inputs below.

OpenBuild 0.1.0 · [candidate inputs at {BASE[:7]}](https://github.com/fatherscontracting/openbuild-ontario/commit/{BASE}) · 29 December 2026 UTC

Historical input inventory SHA-256 · `{HISTORICAL}`

The evidence does **not** support a five-way advantage. The tables show
who passed each check on the registered tasks. Each pair tests status
and the complete answer or cause. A win requires all admission, safety
and correctness gates, every OpenBuild check correct, no loss and a
strict gain on a shared check. Equal perfect results tie. Missing
responses, unsupported tasks and blocked runs earn no credit.

## BuildVision · {peers['buildvision']['version']}

[Original investigation](../benchmarks/buildvision/README.md) · ob-1 · {cards['ob-1']}.
Source inspection predicted division by zero at an undefined margin.
There was no observed exception in that investigation. Six development
results were already known, including acceptance of an unsupported unit.

[Amended run and review](../benchmarks/ob2/README.md) · ob-2 · {cards['ob-2']}

{table(results['ob-2'], peers['buildvision']['cases'])}

The [amendment](../benchmarks/ob2/protocol.md) followed the source finding
and preceded reserved execution. It scores an observed arithmetic exception
traced to either subject at the registered call boundary as two failed
checks. It gives no credit for silence or a timeout. On the same
eight public tasks the typed slab call returned a volume for kg. The
margin call raised `ZeroDivisionError` in `calculate_markup_from_margin`
at line 93 of the verified wheel. OpenBuild rejected both inputs and
identified each cause. The metric slab residual was within tolerance.

OpenBuild uses typed quantities in `slab` and `flooring` and separates
markup from margin in `markup_margin`. The explicit 10% slab waste probe
was outside the shared interface. Neither it nor default prices or labour
count. [#35]({ISSUES}/35) concerns a future release only.

## Construction MCP · {peers['construction']['version']}

[Round one](../benchmarks/construction/README.md#run-record) · ob-2 · {cards['round one']}.
Six pairs returned, then the adapter failed to map the last target before
dispatch. The entire set remains unscored. Neither server caused that failure.

[Round two](../benchmarks/construction/v2/README.md) · ob-2 · {cards['round two']}

{table(results['round two'], replacement['peers']['construction']['cases'])}

The [separate registration](../benchmarks/construction/v2/protocol.md)
kept five known development cases and replaced both exposed reserved cases.
Development cases and controls exercised all ten request shapes,
including the volume error class, before evaluation. No results cross
registrations.

In real offline stdio sessions, Construction reported the unpriced paint
row but named a lowest bidder. OpenBuild's `compare_quotes` identified
the gap and withheld the difference. Both applied a supplied plug once.
Both rejected length to volume. Only `convert` explained the dimension
conflict. Price checks excluded rounding differences in derived rates.
No conclusions about document ingestion, connectors or real bids.

## Canadian Building Code MCP · {peers['canadian']['version']}

[Index investigation](../benchmarks/canadian/README.md) · {cards['canadian']}.
Separate index permission is missing. The Ontario maps identify 2024
only. Section search could not establish equivalent edition discovery
across all six tasks. [#39]({ISSUES}/39) requires permission, both editions
and a query-preserving interface before a reviewed amendment.

OpenBuild's `lookup` uses compact local authority labels. In the
[locator diagnostic](../benchmarks/locator_lab/README.md) it put the
requested regulation first on four clear prompts and asked questions
on both conflicts and both invented editions. Canadian search used
OpenBuild labels only. Reversing their order changed four top results.
This earns no index, supplied-document or top-three comparison credit.

## Ontario Building Code Chat · `{peers['obc_chat']['version'][:7]}`

[Retrieval investigation](../benchmarks/obc_chat/README.md) · {cards['chat']}.
Both login routes rely on a model service. Corpus and vector permissions
remain unverified. A historical v25 link cannot establish per-answer
citations. [#38]({ISSUES}/38) requires lawful access and a reviewed keyless,
zero-model offline path with visible citations.

OpenBuild offers dated source links and asks for clarification locally.
The diagnostic ran both groups of questions through OpenBuild and
Canadian search on OpenBuild labels. It checked Chat's documentation
only. Chat retrieval quality and model answers remain unknown.

## Dust 2 Engineering · `{peers['dust2']['version'][:7]}`

[CLI and browser intake](../benchmarks/dust2/README.md) · Before guidance
(`db811af`) {cards['before']}. After (`0e8f527`) {cards['after']}.

OpenBuild's `room_schedule` and worksheet retain multiple measured zones.
Both require area before seat validation, even with clearer guidance.
That cannot test a count alone. Dust 2 echoed one seat on both surfaces.
With 2.5 seats, its CLI displayed 2 and its browser displayed 2.5.
These observations and mixed-unit diagnostics earn no points. No reserved
evaluation, regulated totals or safety conclusions. [#42]({ISSUES}/42)
requires a demonstrated need before considering count-only inventory.

## What the evidence covers

The [original registration](../benchmarks/protocol.md) binds five peers,
39 cases and 12 reserved records. See the [manifest](../benchmarks/manifest.json)
for artifact pins, tolerances and holds. The tables follow journal order.
See the review records for [BuildVision]({ISSUES}/36#issuecomment-8170633778)
and [Construction]({ISSUES}/40#issuecomment-8172281382).
The tasks are public and cannot establish performance on unseen work.

Both paired evaluations used separate installs on macOS 26.7.3 arm64,
CPython 3.15.3 and uv 0.14.0 with network denied, empty worker environments,
no credentials, models or spend. Each side had 900 seconds for setup and
one 60-second call per case including startup. BuildVision setups and calls
each took under 0.09 s. Construction setups took under 0.66 s and its
sessions under 1.39 s. Times and payload sizes are diagnostics.

These are archived measurements, reused only for unchanged call paths.

* From `ab561d3`, the new length-to-area message in `units.convert`
  cannot affect the [typed task mappings](../benchmarks/buildvision/adapter.py).
  The slab and flooring paths use unchanged quantity operations.
  Pricing uses neither the conversion handler nor the room schedule.
* From `3e03ffb`, that message was already present. The [stdio mappings](../benchmarks/construction/v2/adapter.py)
  call conversion, pricing and quote comparison. The room validation and
  worksheet changes reach neither comparison. Dispatch and schemas stayed
  fixed. Round two's later replay fix checks start bytes only.
* Data and runtime dependencies stayed fixed. README edits affect metadata,
  and pytest-xdist, execnet and runner flags affect tests only. The core
  still requires no runtime packages. The stdio run used MCP 1.30.0.
  The baseline Construction wheel bytes differed between installs, with
  matching Git tree, backend, command, package versions and repeated replies.

## Check this report offline

After [provisioning](../README.md#build-and-verify) with the MCP extra
and Chromium, run from the repository root.

```sh
export UV_OFFLINE=1
uv run --locked --extra mcp python -m benchmarks.report --check
uv run --locked --extra mcp pytest -q
```

The [checker](../benchmarks/report.py) compares exact Markdown bytes.
Omit `--check` to print the rendering. It binds the archived registrations,
adapters, reviews, reports and logs to the reviewed snapshot and checks
source, data, web inputs, package metadata and lockfile. A changed input
requires reassessment. Withhold affected claims until a fresh evaluation
passes the original gates. Hashes verify integrity. Independent review
establishes provenance, permissions and interpretation.

Codex prepared this internal audit from project records under
[original-code and original-docs](rights.md). Keep the [review gates](contributing.md)
and [release evidence check]({ISSUES}/33). No licensing, publication,
endorsement or regulated use is authorized. [Tracker #1]({ISSUES}/1) stays open.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the committed scorecards")
    args = parser.parse_args()
    try:
        output = render(*audit(ROOT)).encode()
        if args.check:
            require((ROOT / "docs/comparisons.md").read_bytes() == output,
                    "stale docs/comparisons.md")
            print("Verified five scorecards and eight archived reports.")
        else:
            sys.stdout.buffer.write(output)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        sys.exit(f"comparison audit failed: {exc}")


if __name__ == "__main__":
    main()
