# Five offline comparisons · ob-1

Freeze this revision at the first main commit containing these three benchmark
files, before implementing or tuning compared operations. The starting tree
`c669892` has only the private contract probe. No candidate has demonstrated
overlap yet. Every intersection in [the manifest](manifest.json) is intended.
This registration supplies no measurements or claims.

## Reproduction and separation

Run with Python 3.11+ from the repository root. No package install is needed.

```sh
python3 benchmarks/score.py --check-manifest
python3 benchmarks/score.py --self-test
python3 benchmarks/score.py --generate buildvision
```

The read-only generator expands one peer and split to JSON Lines in manifest
order. Each line contains the ID, split, kind, input and independent answer.
Its SHA-256 excludes the final newline. Canonical JSON uses Python's sorted
keys, ASCII escapes, compact separators and finite numbers. Each commitment
covers the full record including its split. The scorer also pins the exact
manifest and protocol bytes. Compare all three files with the registered Git
revision before replay. Never update commitments to accept changed evidence.

Use only development lines for development, debugging and tuning. Public
inputs cannot provide blind evaluation. Keep reserved IDs, inputs, variants
and answers out of development fixtures, prompts and candidate work. The
checker scans JSON under `tests/fixtures` for identical IDs and objects.
Review other formats and semantic duplicates manually. Integrity checks may
hash both splits. Only after recording a clean candidate commit, adapters,
environment, evidence permissions and budgets, use `--generate PEER --split
reserved` for evaluation. Pass only inputs to subjects. Rerun *both* splits
on the frozen candidate. Retain the original result including every failure.
Any tuning prompted by reserved evidence requires a fresh preregistered
reserved set and revision before a new claim.

## Admission and budgets

Start each peer in a fresh isolated install. Verify the artifact before
executing anything. On 2026-12-28 the two PyPI release JSON records and
downloaded universal wheels agreed on SHA-256. Recheck the
`py3-none-any.whl` for each exact version against both its release record
and the manifest. Inspect the wheel licence and entry point. For GitHub,
check out the linked commit, verify `git rev-parse HEAD` against the URL
and `git rev-parse 'HEAD^{tree}'` against the recorded Git tree object ID.
These pairs were checked through GitHub's Git commit metadata. Inspect
Construction's pyproject and NOTICE, and each other repository's LICENSE
and README. Verify the exact dependencies and mode again at setup.

For every peer, each side gets the same host, 900 seconds for clean setup,
one attempt and 60 seconds wall time per case including startup. Zero CAD,
zero model calls, no secrets or real projects. Provision permitted dependencies
first, then disable networking. Log environment, versions, clock, setup,
commands, isolation, matched input mappings, raw evidence where authorized,
normalized responses, uncertainties, gate decisions and errors. Keep diagnostic
capabilities, setup and payload sizes (UTF-8 bytes of the unmodified response)
separate from primaries. No paid, live or simulated baseline answers.

Before opening reserved cases, prove lawful use, equivalent semantics and
support for **all** frozen tasks on both sides from source, interface checks
and development probes. Recheck every candidate safety and correctness test.
Treat no common operation, inaccessible pins, unverified rights, unsupported
modes, missing evidence, budget exhaustion or missing responses as blockers.
Record the first blocker, affected IDs, evidence and exact retry. Never convert
absence to a wrong answer. Retry after obtaining the exact artifact, permission
or missing interface and confirming parity under the same budget. A manifest
hold requires a reviewed amendment recording clearance before execution.
Preserve the original registration and all cases, splits, metrics and limits.
If unsupported at the pin, keep the blocked scorecard.

## Independent oracles and mappings

All supplied quantities are synthetic. Use exact decimal arithmetic to derive
references. Compare unrounded values after unit conversion. The manifest gives
absolute tolerances in each output unit, inclusive, with no relative allowance.
Counts, labels, IDs and all other fields are exact. Never supply a missing
term from the oracle, convert a partial response to a complete one, or add
adapter-side validation to a subject.

* **BuildVision (#27, 8 pairs).** Use the typed slab, flooring and markup
  modules. Multiply plan dimensions by depth, using 12 inches per foot and
  0.3048 m per foot. Both development slabs give 80 ft³. Convert yd³ by 27.
  Probe 10% slab waste (88 ft³ gross) separately because the pinned slab call
  has no waste parameter. For laminate, check matching pack coverage before
  use. Multiply area by one plus waste fraction and round the box quotient up.
  Multiply cost by one plus markup or divide by one minus margin.
  CAD 15,000 at 20% margin gives CAD 18,750. Reject invalid unit systems and
  undefined margins. Preserve different rounding rules in the evidence.
* **Construction (#28, 7 pairs).** Capture real stdio initialize, list and
  call. Multiply feet by 0.3048 to get metres. Reject a change in dimension
  without the missing measurements. Use the same price identities as above.
  Level two otherwise identical bids covering base work and paint. Add the
  supplied paint plug once to the excluding bid. Without a plug require a
  visible unresolved gap and no unconditional ranking. Record the offending
  field and recovery request. A corrected call is diagnostic only.
* **Canadian (#29, 6 pairs)** uses the local index only. **Chat (#29, 6
  different pairs)** requires visible citations. Check model requirements
  first. Its pinned README identifies [a historical consolidation](https://www.ontario.ca/laws/regulation/120332/v25).
  Never infer current coverage from that source. Keep adapters, reports and
  denominators independent. A blocked Chat run leaves Canadian unaffected.
  For both, use [Ontario's edition history](https://www.ontario.ca/document/2024-building-code-compendium/preface),
  [332/12](https://www.ontario.ca/laws/regulation/120332) and
  [163/24](https://www.ontario.ca/laws/regulation/240163) as checked on
  2026-12-28. The 2012 edition maps to historical 332/12 and the 2024 edition
  to current 163/24. Check edition identity only, never project applicability.
  Normalize a verified equivalent authority ID, edition-specific code ID or
  official URL in the first three results to its regulation number. Use
  `other` for observed wrong citations. Preserve rank and all contrary evidence.
  Require clarification for contradictory labels and unknown for fictitious
  editions, each identifying the edition problem. Keep optional documents,
  full-text retrieval and model quality unmeasured.
* **Dust 2 (#30, 12 pairs).** Exercise each zone set in actual CLI and
  local browser. Supplied areas must be positive and fixed seats positive
  whole counts. One seat is valid. Accept only when all supplied zones and
  units survive intake. Silently changing a fractional count is acceptance
  of invalid input. Use the global `--sqft` switch for ft² and preserve seat
  counts. For diagnostic mixed-area inputs normalize to m² using 0.3048².
  Record CLI/browser disagreement. Do not score regulated totals or reproduce
  factors. Keep regulated comparisons held for rights and expert validation.

## Replay contract

Archive each run under a new immutable path with its original inputs and
logs. Record the SHA-256 of the exact UTF-8 JSON report bytes independently
in the reviewed run record. Never derive a replacement digest from the file
under test. Replay only reads files and prints JSON to stdout.

```sh
python3 benchmarks/score.py --report run.json --sha256 "$RECORDED_SHA256"
```

A documented hold needs no fabricated rows. For example,

```json
{"revision":"ob-1","peer":"obc_chat","mode":"blocked","reason":"No verified offline model path","retry":"Check the pinned app for an authorized keyless local mode"}
```

For paired reports, use exactly these fields.

| Field | Required content |
| --- | --- |
| revision, peer, mode | `ob-1`, one manifest key, `paired` |
| digest, candidate | Exact manifest artifact digest and full lowercase candidate Git SHA |
| evidence_sha256 | Lowercase SHA-256 of the nonempty evidence bundle beside the report, e.g. `run.json.evidence` |
| gates | Boolean fields `pin`, `rights`, `offline`, `budget`, `frozen`, `safety`, `correctness` with reviewed support in that bundle |
| rows | One object per frozen ID with `id`, `shared` (true only with demonstrated support), `baseline` and `candidate` |

Each observation has exactly `version` (peer version or candidate SHA),
`inputs` (actual matched canonical inputs), `status` and `details`.
Use `ok` with the complete quantity object in the specified units or
`accepted` for intake and observed acceptance of invalid input. Use `reject`
or `clarify` with the machine-visible cause. Lookup status is `current`,
`historical`, `unknown` or `clarify`. Use the normalized regulation or
reason as detailed above. Reason labels are the manifest's error fields or
`other` for a demonstrably different cause. Unmappable observations block
comparison. Never infer an error from a crash or a missing tool.

Two binary primaries per pair measure correct status and correct detail
(the entire breakdown, intake outcome, authority hit or identified cause).
Report every differing cell. A win requires every gate, a complete paired
denominator, every candidate cell correct, no primary loss and at least one
strict cell gain. Equal perfect results tie. Any candidate error or failed
safety or correctness gate loses even with gains. Failed admission blocks.
Invalid or altered evidence exits nonzero. No averaging across rows or peers.

Hashes check integrity against an independent record. They cannot authenticate
observations. Adapters and independent reviewers must verify provenance,
normalization and gate evidence against the raw logs before any claim (#32).
The self-test uses synthetic data only. Preserve all five outcomes, including
ties, losses and blocked investigations.
