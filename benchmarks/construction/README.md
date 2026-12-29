# Offline estimating over MCP stdio

**Blocked · 0 of 7 pairs on 2026-12-29 UTC.** The frozen adapter failed
before dispatching the last request. [Replay the archived result](#run-record).
Do not rerun this exposed set for credit. The procedure below records
the original attempt. [#37](https://github.com/fatherscontracting/openbuild-ontario/issues/37)
tracks a new registration and coverage check.

This comparison uses the [ob-1 registration](../protocol.md) with the
[ob-2 amendment](../ob2/protocol.md). Keep the same seven pairs, two
binary checks per pair and original tolerances. Five development pairs
are available for testing. Reserve the other two for a reviewed freeze.
The corpus is public. No inference about unseen cases is justified.

## Admission and evidence boundary

On 2026-12-29 we inspected Constructelligence's
[Construction MCP 0.8.0](https://github.com/constructelligence-lab/construction-mcp/tree/1455778a34de5ec69c4213cff15dca7efe82b513)
at the Git commit and tree below. Inspect pyproject.toml, LICENSE,
NOTICE.md, LICENSES/CC-BY-4.0.txt and construction_mcp/data/SOURCE.md
again before provisioning. Code is MIT, © 2026 Constructelligence.
Data (including construction-data ad328b1), schemas and documentation
are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Keep the checkout, notices, build tools and installed packages separate.
The offline entry requires Python ≥3.9 with no extras or runtime packages.
OpenBuild uses the locked MCP extra. Inspect versions in each setup log.

Codex prepared original adapter code, tests, synthetic inputs and factual
observations for internal work under [original-code and original-docs](../../docs/rights.md).
Keep only requests, response fingerprints and sizes, inventory facts,
numerical readings, short field identifiers and diagnostic classifications.
OpenBuild's own error message is retained. Exclude third-party packages,
source, descriptions, reference rows, schemas, documents and prose.
No project paths, credentials, HTTP, integrations, paid services, model
calls or external publication. No rights grant, release authorization,
professional advice or endorsement. All [review holds](../../docs/contributing.md)
continue to apply.

## Reproduction

Use a clean candidate checkout on macOS with uv 0.14.0 and CPython
3.15.3. Provision before disconnecting. Keep all outputs outside Git.
Stop on a pin mismatch or uncertain rights. The initial build below
warms the build cache from verified source. Check that the wheel includes
the conversion resource and retains LICENSE. Setuptools warns about
package discovery for resource directories. Verify installed access.

```sh
set -e
export WORK=$(mktemp -d)
export CONSTRUCTION_DIR="$WORK/peer"
git clone --no-checkout https://github.com/constructelligence-lab/construction-mcp.git "$CONSTRUCTION_DIR"
git -C "$CONSTRUCTION_DIR" checkout --detach 1455778a34de5ec69c4213cff15dca7efe82b513
test "$(git -C "$CONSTRUCTION_DIR" rev-parse HEAD)" = 1455778a34de5ec69c4213cff15dca7efe82b513
test "$(git -C "$CONSTRUCTION_DIR" rev-parse 'HEAD^{tree}')" = 02e243b84e1330568606aae024b9369d4f444f1a
test -z "$(git -C "$CONSTRUCTION_DIR" status --porcelain)"
git diff --exit-code e2f49ac HEAD -- benchmarks/manifest.json benchmarks/protocol.md benchmarks/score.py
uv sync --locked --extra mcp
uv run --locked --extra mcp python -m playwright install chromium
mkdir "$WORK/source"
git -C "$CONSTRUCTION_DIR" archive HEAD | tar -x -C "$WORK/source"
echo setuptools==84.2.1 > "$WORK/backend.txt"
uv build --build-constraints "$WORK/backend.txt" --wheel --out-dir "$WORK/prep" "$WORK/source"
unzip -l "$WORK"/prep/*.whl | grep -E 'LICENSE|unit-conversions.csv'
uv export --locked --extra mcp --no-dev --no-emit-project --output-file "$WORK/deps.txt"
uv venv --python .venv/bin/python "$WORK/warm"
uv --no-config pip install --python "$WORK/warm/bin/python" --require-hashes -r "$WORK/deps.txt"
export UV_OFFLINE=1
uv run --locked --extra mcp python benchmarks/score.py --check-manifest
uv run --locked --extra mcp python benchmarks/score.py --self-test
uv run --locked --extra mcp python benchmarks/score.py --generate construction --split development
uv run --locked --extra mcp pytest -q tests/test_bench_construction.py
uv run --locked --extra mcp pytest -q tests/test_score.py tests/test_units.py tests/test_estimating.py tests/test_mcp.py tests/test_bench_buildvision.py tests/test_ob2.py
uv run --locked --extra mcp pytest -q
uv run --locked --extra mcp python -m benchmarks.construction --development --output "$WORK/dev"
```

Expect five peers, 39 records, 12 reserved overall, passing synthetic
checks, five development lines, no test skips and ten development replies.
Review all of them. Each run starts two fresh virtual environments. The
runner uses sandbox-exec to deny networking for installation and execution.
It clears the server environment, times setup and each process with a
monotonic clock and allows 900 s per install and one 60 s attempt per
side and case including startup. Check denial independently with a loopback
probe. UV_OFFLINE alone only controls uv.

Each process receives initialize (2025-11-25), notifications/initialized,
tools/list and tools/call as lines. Confirm the three required tools
among 56 and 35 respectively. Check each invocation against its installed
schema and compare text with structured data when present. Response
bytes exclude the newline delimiter. A missing response, unexpected exit,
RPC error, unsupported tool or unrecognized error blocks all seven pairs.
Neither interface supplies registered execution traces. Never count a
transport fault or a generic error as a wrong answer.

## Matched inputs and independent answers

* Convert 10 ft using 10 × 0.3048 = 3.048 m. Use FT to M and LF to SF
  on Construction, ft to m and ft to ft2 on OpenBuild. The 7 ft request
  lacks an area measurement. Check the tool error for the cause, missing
  width and recovery, with no implied geometry. Corrected calls are
  diagnostic only. The absolute tolerance is 0.000001 m.
* Treat both sides' money as CAD. Construction takes bare amounts.
  Independently multiply cost by 1 + percent/100 for markup and divide
  cost by 1 − percent/100 for margin. Zero markup leaves CAD 110
  unchanged. Preserve both rate displays and reported prices. Apply
  CAD 0.005 absolute tolerance without extra rounding.
* Compare identical base and paint scopes. A excludes paint. B includes
  paint in its CAD 950 total. Construction takes an inclusion marker.
  OpenBuild requires an amount for each included line, so B has zero
  incremental charge. No separate paint price is available to fill A.
  With the caller's plug, A totals 800 + 170 = 970. Without one,
  require a paint gap and no unconditional ranking. A definitive winner
  accepts the incomplete comparison even if the rows flag paint.
  Under ob-1 an accepted invalid input maps to ok/accepted. Retain
  contrary row evidence separately. A withheld difference and identified
  paint gap map to clarify/paint. No synthesized prices or corrections.

## Freeze and replay

Before evaluation require independent review of the clean code, both
interfaces and all seven tasks, evidence permissions, safety, correctness
and budgets. Put a reviewed JSON record at dev/freeze.json next to
development.json outside Git. Copy candidate, registration, peer,
environment and limits from start.json. Add the printed development_sha256,
permissions, checks and review strings, and gates with the seven original
booleans. File validation cannot authenticate these decisions. Preserve
every attempt. Only after passing admission run both splits afresh.

```sh
export CONSTRUCTION_FREEZE="$WORK/dev/freeze.json"
export CONSTRUCTION_OUTPUT="$WORK/evaluation"
uv run --locked --extra mcp python -m benchmarks.construction --report
REPORT="$CONSTRUCTION_OUTPUT/report.json"
uv run --locked --extra mcp python -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```

Record the printed report digest independently as RECORDED_SHA256 before
the replay step. Retain adjacent report.json.evidence for paired runs.
For a failed run preserve the blocked report and last logged step. Resolve
the exact blocker under the separation rule before new admission. Never retry
a case within a run. Reserved-driven tuning needs a fresh preregistration.

## Run record

The [freeze](runs/2026-12-29-e3be672/dev/freeze.json) overestimated
adapter coverage. Both tools expose unit conversion. The adapter mapped
only the two development target labels. On the last of the seven tasks,
the [target lookup](adapter.py#L24) raised KeyError before the baseline
request was built. No process ran for either side of that pair. The
[log](runs/2026-12-29-e3be672/evaluation/calls.jsonl#L29) ends with
that attempted input. Line 29 identifies the affected ID. All seven
Construction IDs in the frozen manifest are ineligible together.

This was a harness error. It tells us nothing about how either tool would
have responded. Six pairs returned, including both replies for the first
reserved case. All ten development replies reproduced including the
wire hashes. Both checks matched the reference on both sides for the
completed reserved pair. No failed attempt was retried. There is no
paired score, comparative gain, tie or loss to claim. Retain the original
freeze, failed attempt and blocked result. The generic provisioning retry
in the emitted report cannot resolve this mapping fault. For an exact
diagnosis follow the last logged input through messages to call at
`e3be672` without dispatching it again. A corrected mapping now requires
[#37](https://github.com/fatherscontracting/openbuild-ontario/issues/37), a
new preregistered reserved set and independent review before a new
two-split run. Neither scorer nor adapter changed after exposure.

### Development observations

Use each development ID suffix with the requests in the
[reviewed log](runs/2026-12-29-e3be672/dev/calls.jsonl). The following
checks are diagnostic only.

| Case | Construction MCP | OpenBuild | Status and detail |
| --- | --- | --- | --- |
| length | 3.048 m | 3.048 m | Both match both |
| dimension | Rejected LF to SF, identified missing width | Rejected length to area, named fields and rectangle width | Both match both |
| zero | CAD 110 | CAD 110.00 | Both match both |
| gap | Unpriced paint on A, B declared lowest | a.paint unresolved, no difference | Only OpenBuild matches both |
| plug | A 970, B 950 | A 970.00, B 950.00 | Both match both |

For the gap, Construction's ranking places B above A. Its headline
identifies B as lowest after leveling and suggests A's lower quote
would cease to be lower once gaps were filled. The rows still report
800 and 950 with no paint plug. A general caution recommends confirming
gaps before award. It does not qualify the winner. To reproduce, compare
the gap and plug calls. In construction_mcp/money.py lines 438–456,
withhold a winner while any price is unresolved and request a paint
amount. Supplying 170 once makes the comparison determinate.

In the [first run](runs/2026-12-29-e3be672/350003d-dev/) at
`350003df3a67973daf7f112e1bda68c977c1b5a1`, OpenBuild's convert
identified the dimension conflict without saying how to recover.
Repeat `openbuild convert '7 ft' --to ft2 --json` on both commits.
The reviewed revision names measurement and to, suggests a length
target or area input and explains the rectangle width requirement.
The error code and both scores stayed unchanged. All five development
pairs ran again before the freeze. This was the only product change.

[Separate synthetic pricing diagnostics](runs/2026-12-29-e3be672/pricing-diagnostics.jsonl)
after the stop used the existing test's CAD 45 and 8% on two fresh
installs. Run install and probe in [the runner](__main__.py) for each
side with tasks markup and margin, cad 45 and pct 8. Both returned
45 × 1.08 = 48.60 and 45 / 0.92 rounded to 48.91. The respective
derived percentages were 7.41 and 8.70 versus 7.407407 and 8.695652.
These display differences earn no points. No reserved call was repeated.

### Independent digests and checks

* Clean candidate and adapters `e3be672460d0e143efe69e179d4154c64923d64d`.
  macOS 26.7.3 arm64, CPython 3.15.3, uv 0.14.0. No ob-1 diff from
  e2f49ac. Manifest and synthetic checks passed. Before evaluation,
  14 focused, 170 regression and 778 full tests passed without skips.
  A separate read-only reviewer passed the development packet. That
  review missed the incomplete target mapping.
* The initial synthetic provisioning probe needed a cache refresh for
  cffi. The hash-checked preparation above resolved it before development.
  Network denial returned EPERM on loopback. Evaluation setups took
  under 0.71 s each. All 12 calls took under 1.44 s each. Zero spend.
* Reviewed development SHA-256
  `d340dc5a4cc811631ee1843f97540f4d271a8fb500236702061b75cbaa897b46`.
  Freeze SHA-256
  `9b838220c98f1ab1b1b36f3dac66fadc6b0caf2cd0ac08452880e392ab7afb32`.
  Evaluation log SHA-256
  `157968d9cc4d7a8f052dbffa2a337bd8ed20333437dbac322457bcda7d186162`.
* [Blocked report](runs/2026-12-29-e3be672/evaluation/report.json).
  No paired evidence attachment. Two replays gave the same
  [verdict](runs/2026-12-29-e3be672/verdict.json). Appending a space
  to a temporary copy caused exit 1.

```sh
REPORT=benchmarks/construction/runs/2026-12-29-e3be672/evaluation/report.json
RECORDED_SHA256=6fd6241aba933647a8db82ec36d15eac7931406f644de8802a1219ddade1be2d
UV_OFFLINE=1 uv run --locked --extra mcp python -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```
