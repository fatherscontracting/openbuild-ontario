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
