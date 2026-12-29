# BuildVision 1.0.1 admission

**Blocked · 0 of 8 pairs.** The [ob-1 protocol](../protocol.md) requires a
machine-visible cause for rejecting an undefined margin. At the verified
wheel digest, inspect `construction_calculators/markup.py` lines 29–35 and
75–103. The typed input has no guard. At line 93 the denominator vanishes
when the desired margin consumes the entire selling price. For ordinary
Python numeric arguments this raises `ZeroDivisionError` before a result
can be returned. There is no margin-specific error. The scorer cannot
encode a crash as a rejection, an acceptance or a wrong answer.

This is a source proof for the required capability. No reserved example
was needed. It blocks the entire BuildVision ID set in the frozen manifest,
including the six development IDs below and both unopened reserved IDs.
The report command verifies the pin and emits this manual finding only
for those exact bytes. It never launches subjects or produces paired rows.
Missing or inconsistent provisioning gets a separate blocked reason.

## Reproduce from the repository root

Use a clean checkout, Python 3.11+ and uv. For the development probes use
macOS with `/usr/bin/sandbox-exec`. Keep external packages outside the
checkout. Provision [Chromium](../../README.md#verify-the-browser-bundle)
and run the locked tests with the MCP extra. Fetch the
[release record](https://pypi.org/pypi/buildvision-construction-calculators/1.0.1/json)
and universal wheel into a fresh directory before disconnecting.

```sh
export BUILDVISION_DIR=$(mktemp -d)
WHEEL=buildvision_construction_calculators-1.0.1-py3-none-any.whl
curl -fsS https://pypi.org/pypi/buildvision-construction-calculators/1.0.1/json \
  -o "$BUILDVISION_DIR/release.json"
curl -fsS "https://files.pythonhosted.org/packages/4f/c6/f5c9288eb9a1b90de3a3314328f617f58cb33687308de70b1b0a09a0ba4c/$WHEEL" \
  -o "$BUILDVISION_DIR/$WHEEL"
git diff --exit-code e2f49ac HEAD -- benchmarks/manifest.json benchmarks/protocol.md benchmarks/score.py
export UV_OFFLINE=1
uv run --locked --extra mcp python benchmarks/score.py --check-manifest
uv run --locked --extra mcp python benchmarks/score.py --self-test
uv run --locked --extra mcp python benchmarks/score.py --generate buildvision --split development
uv run --locked --extra mcp python -m benchmarks.buildvision --report > "$BUILDVISION_DIR/report.json"
cat "$BUILDVISION_DIR/report.json"
```

Expect the margin blocker. Stop on any other outcome. Compare the wheel
SHA-256 with both the release record and the [manifest](../manifest.json).
Inspect the installed-use terms, module signatures, coverage and division
above before any execution. Keep the licence intact. Use fresh paths for
all subsequent runs. For development only, run

```sh
uv run --locked --extra mcp python -m benchmarks.buildvision --development > "$BUILDVISION_DIR/development.jsonl"
```

This rechecks the pin, builds the local wheel, and uses separate temporary
uv environments with no dependencies. Each call starts a fresh isolated
interpreter under a network-denying profile with an empty environment.
Only inputs reach the worker. The parent applies the frozen observation
checker to the two development cells per response. Abort on a missing
response, unexpected cause, unsupported coverage, timeout or process error.
Never retry a failed case in the same run. No reserved evaluation path is
enabled here.

## Mappings and independent checks

* `buildvision-imperial` and `buildvision-metric` use typed
  `calculate_concrete_slab` and `run("slab", ...)`. Multiply 20 × 12 × 4 / 12
  or 6.096 × 3.6576 × 0.1016 / 0.3048³ for 80 ft³. Pass metric thickness
  in cm. Use the returned yd³ × 27 without display rounding and retain the
  separate m³ reading. OpenBuild reports net ft³ directly.
* `buildvision-units` sends the supplied system unchanged to the typed
  input and as the suffix on all three OpenBuild lengths. An answer means
  acceptance. Only an observed unsupported-unit error identifies the cause.
* `buildvision-boxes` uses `calculate_flooring` after checking the pinned
  laminate default. Pass the plank dimensions through. OpenBuild
  `flooring` takes area and pack coverage directly. Apply zero waste to
  10 × 10 ft² and round 100 / 20 up once for five boxes.
* `buildvision-margin` and `buildvision-markup` use
  `calculate_markup_from_margin` and `calculate_markup` against
  `markup_margin`. Treat the same synthetic cost as CAD on both sides.
  15,000 / 0.8 gives 18,750 and 15,000 × 1.2 gives 18,000. Retain the
  floating price and OpenBuild's half-up cent string before normalization.
* Separately, 80 × 1.10 gives 88 ft³. Check the typed signature for waste
  support and convert the candidate gross m³ back using the exact foot.
  Never synthesize the missing gross volume.

## Evidence boundary

On 2026-12-29 the unyanked [1.0.1 wheel](https://pypi.org/project/buildvision-construction-calculators/1.0.1/)
matched SHA-256 `44ee32f79d87f353e107d6ebb9cdbb0e11b5392b9fd7addea1a4ba38a881d1c2`.
METADATA declares Python ≥3.9 and no runtime distributions. Use the three
Python modules directly. There is no console entry point. The wheel's
MIT licence (© 2024 BuildVision) stays with the separate local install.
Use only for these internal synthetic calculations. Retain our own
measurements and numeric observations, excluding upstream code, prose,
packages, logos and unrelated outputs. No redistribution or other use of
peer material is cleared by this check.

Codex prepared the adapter and tests (`original-code`) and instructions,
synthetic examples and records (`original-docs`) for issue #27 from the
frozen protocol, arithmetic above and interface inspection. Follow the
[internal work limits](../../docs/rights.md) for separate tooling
(`dependencies`) and factual identification (`marks`). No regulated
decision, professional approval, external claim, commercial permission,
licence grant or [release approval](../../docs/contributing.md) follows.

## Run record · 2026-12-29 UTC

[Report](runs/2026-12-29-1ada6e4/report.json) ·
[Development log](runs/2026-12-29-1ada6e4/development.jsonl) ·
[Corrective work #35](https://github.com/fatherscontracting/openbuild-ontario/issues/35)

Independent report SHA-256
`08022d75479bae1fcf4a9927d4a3cc5272c42083623fb736f20fb1f31747713e`.
Development JSONL SHA-256
`c36c861486d3c45d36991e317afff6eb76bf467a227483a09b7905cb430ce9fa`.
The log is diagnostic only. A blocked report has no paired evidence attachment.

```sh
REPORT=benchmarks/buildvision/runs/2026-12-29-1ada6e4/report.json
RECORDED_SHA256=08022d75479bae1fcf4a9927d4a3cc5272c42083623fb736f20fb1f31747713e
UV_OFFLINE=1 uv run --locked --extra mcp python benchmarks/score.py --report "$REPORT" --sha256 "$RECORDED_SHA256"
```

The commands above ran on macOS 26.7.3 arm64, CPython 3.15.3, uv 0.14.0,
clean candidate and adapters `1ada6e4e8cd4f9f9af4b39a31021341d08df928d`
based on `257b792`. The frozen files matched `e2f49ac`. Integrity and
synthetic checks passed for five peers and 39 cases with 12 reserved.
Provisioned using `uv sync --locked --extra mcp` and
`uv run --locked --extra mcp python -m playwright install chromium`.
With that same locked extra, the five focused tests and 168 scorer,
concrete, finishes, estimating and MCP regressions passed offline.
`uv run --locked --extra mcp pytest -q` passed 748 with no skips.

Source admission at 00:54 UTC failed on undefined margin. Two independent
replays returned blocked (0/8). Changing one phrase in a temporary copy
exited 1 with a changed-file error. Development diagnostics at 00:55 UTC
used one attempt each. Both fresh setups took under 0.11 s of 900 s.
Every worker took under 0.10 s of 60 s including startup, timed with the
monotonic clock. The sandbox profile denied a loopback connect with
EPERM. No spend, model calls, secrets or real projects. The log records
the wheel digests, mapped calls, selected raw values, normalized cells
and UTF-8 sizes of compact JSON for the complete returned objects before
selection (dataclasses as dictionaries). Sizes and timings are diagnostic.

| Development ID suffix | BuildVision | OpenBuild | Status and detail against reference |
| --- | --- | --- | --- |
| imperial | 80 ft³ | 80 ft³ | Both match both |
| metric | 80.00000768000024 ft³ | 80 ft³ | Both match within 0.0001 ft³ |
| units | Accepted kg | Rejected unsupported unit | Both cells differ, only OpenBuild matches |
| boxes | 100 ft², 5 boxes | 100 ft², 5 packs | Both match both |
| margin | 18750.0 | 18750.00 | Both match both |
| markup | 18000.0 | 18000.00 | Both match both |

To reproduce each discrepancy, use the corresponding input and request
in the log with the development command. In `calculate_concrete_slab`,
an exact foot conversion would remove the small metric residual, and
checking the unit system before branching would prevent the unsupported
system from taking the imperial geometry path. The separate waste probe
found no slab waste argument. A separate explicit allowance and gross
output would be needed there. OpenBuild returned 88 ft³ gross. These
are observations about this pin and these interfaces only. Packaging
defaults, price precision on other inputs and broader validation remain
unmeasured. No candidate gap surfaced in development and no calculator
was changed.

For the decisive margin gap, inspect the division above. The upstream
typed operation would have to reject undefined margin before division
with an identifiable cause. Keep this pin blocked. Follow #35 for a
separate reviewed registration before attempting a new comparison.
No reserved inputs opened, no paired score and no comparative claim.
