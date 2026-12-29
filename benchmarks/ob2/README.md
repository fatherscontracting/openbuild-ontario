# Run the amended comparison

Read [the amendment](protocol.md) and [original protocol](../protocol.md)
first. Reuse the [BuildVision preparation and rights checks](../buildvision/README.md)
through the wheel and licence inspection. The historical blocked report
still applies to ob-1. Keep both revisions. Run from a clean checkout using
the same macOS host with Chromium provisioned and the locked MCP extra.
Keep `BUILDVISION_DIR` outside the checkout. Choose a new directory each
time. The runner will refuse existing output paths.

```sh
export UV_OFFLINE=1
git diff --exit-code e2f49ac HEAD -- benchmarks/manifest.json benchmarks/protocol.md benchmarks/score.py
uv run --locked --extra mcp pytest -q tests/test_ob2.py tests/test_score.py tests/test_bench_buildvision.py
uv run --locked --extra mcp python -m benchmarks.ob2.buildvision --development --output "$BUILDVISION_DIR/dev"
uv run --locked --extra mcp pytest -q
```

Require no diff, both test runs passing without skips and two fresh installs.
Review the six development observations per side and separate waste probes
in `dev/calls.jsonl`. Confirm provenance, rights, semantic support and
identical budgets. The original mappings are reused with a narrow hook at
the public call. Only the parent sees references. The worker inherits
neither credentials nor network access.

Before any reserved run, record independent review on the exact clean SHA
and freeze a JSON object as `dev/freeze.json` beside `development.json`.
Use the candidate, registration and environment fields from `dev/start.json`.
Add the printed `development_sha256`, specific `permissions`, `checks`
and `review` evidence strings and the seven original boolean `gates`.
Stop unless all are verified. File checks cannot establish permission
or authenticate an assertion. Record the decision outside the checkout
before proceeding. Do not reuse a freeze after any relevant change.

```sh
uv run --locked --extra mcp python -m benchmarks.ob2.buildvision \
  --evaluate "$BUILDVISION_DIR/dev/freeze.json" --output "$BUILDVISION_DIR/evaluation"
```

The command runs both splits and prints the report digest. Record it
independently. Preserve both complete directories including any failed
attempt. On an exception review the last step and record the exact blocker
and retry procedure. Never rerun a failed case to improve a score. For a
paired report, keep `report.json.evidence` adjacent and review the raw
observations and any failure attribution against the exact artifact.

```sh
uv run --locked --extra mcp python -m benchmarks.ob2.score \
  --report "$BUILDVISION_DIR/evaluation/report.json" --sha256 "$RECORDED_SHA256"
```

Code, protocol, tests and synthetic records were prepared by Codex for #36
under [original-code and original-docs](../../docs/rights.md). Use separate
local installs only. Keep the [review gates](../../docs/contributing.md)
and #27 evidence exclusions in force. No licensing, release, endorsement
or regulated use is authorized.

## BuildVision 1.0.1 · 2026-12-29 UTC

**OpenBuild met all 16 checks across the eight registered cases.** Both
implementations matched the reference on six cases. The other two
differed on both status and detail. There were four gains and no losses,
giving a win under ob-2 for this task set.

| Difference | BuildVision | OpenBuild |
| --- | --- | --- |
| Unsupported slab units | Returned a volume for kg | Rejected the unsupported unit |
| Undefined margin | Raised `ZeroDivisionError` in the typed price calculation | Rejected the margin and named the field |

The margin result is an observed Python exception, caught at the public
call boundary. The process remained available to log the failure. The
trace identifies `construction_calculators.markup.calculate_markup_from_margin`
at line 93 of the verified 1.0.1 wheel. The argument mapping and zero
denominator were checked independently. No exception was inferred from
an absent result. Validating the unit system before choosing geometry
and the target margin before division would address these two gaps.
[#35](https://github.com/fatherscontracting/openbuild-ontario/issues/35) remains
a separate watch for a future release.

We adopted the rule **after** the [ob-1 investigation](../buildvision/README.md)
had identified the source issue and measured six development cases. Its
blocked verdict remains 0/8. The [prospective registration](https://github.com/fatherscontracting/openbuild-ontario/issues/36#issuecomment-8170578568)
locked the unchanged set and the new rule before the first reserved run.
No calculator changed. This is a comparison of these eight public tasks
and exact versions only. It does not establish superiority on unseen tasks.
The separate slab waste capability and small metric residual from #27 did
not contribute to the result.

### Independent run record

* Candidate and adapters at clean `ab561d37111aa74145a39aad406e097754b3c1e1`.
  Registration SHA-256 `f60a2e3726f0385db68b3b0efce7f6ddd147aa99f8b1280d89f5039f1a0bb3dd`.
  Original ob-1 files matched `e2f49ac`. All 32 focused and 762 full
  tests passed with no skips before evaluation. The network profile
  returned EPERM on a loopback check.
* [First development run](runs/2026-12-29-ab561d3/a255ed1-dev/)
  at `a255ed1` preceded the review fix for unregistered traces.
  [Reviewed development run](runs/2026-12-29-ab561d3/dev/) reproduced
  all 12 prior observations and the separate waste probes.
  [Freeze](runs/2026-12-29-ab561d3/dev/freeze.json) SHA-256
  `354a988829b790600178a878babeb508624c7642fc1b3ad412b9f8c13f8ec91f`.
* The commands above ran on macOS 26.7.3 arm64, uv 0.14.0, CPython
  3.15.3. The [evaluation log](runs/2026-12-29-ab561d3/evaluation/calls.jsonl)
  records two fresh setups under 0.09 s each and exactly 16 calls,
  each under 0.09 s including startup. The wheel digests match #27.
  Each request and observed value was checked against the corresponding
  mapping, report and [evidence](runs/2026-12-29-ab561d3/evaluation/report.json.evidence).
  The six development pairs reproduced again. No retries.
* [Report](runs/2026-12-29-ab561d3/evaluation/report.json) SHA-256
  `8677ad899bf51aafd176fe8a82a5e8d1f2138ffe68b364c42028b17aa9a2bbda`.
  Two replays gave the identical [verdict and cell list](runs/2026-12-29-ab561d3/verdict.json).
  Modifying the report and the evidence separately in temporary copies
  made each replay exit 1.

```sh
REPORT=benchmarks/ob2/runs/2026-12-29-ab561d3/evaluation/report.json
RECORDED_SHA256=8677ad899bf51aafd176fe8a82a5e8d1f2138ffe68b364c42028b17aa9a2bbda
UV_OFFLINE=1 uv run --locked --extra mcp python -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```
