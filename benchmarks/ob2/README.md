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
