# Reproduce the Construction MCP repair

Read [the registration](protocol.md) and [round one](../README.md)
before using the CLI. Follow round one's provisioning steps through the
hash-checked dependency install. Use a clean checkout and a new WORK
directory outside Git. Retain CONSTRUCTION_DIR pointing to the verified
Construction MCP checkout. The registration cycle runs only public
development and synthetic controls. Do not open reserved files or logs
in development prompts.

An independent registrar used system randomness to choose fresh whole
quantities and prices uniformly among eligible values with exact-cent
and overlap exclusions, preserving the two historical task shapes.
The registrar calculated the expected results independently without
running either subject. The SHA-256 of the canonical file, including
its trailing newline, is
`e9b9744ea7492ed87a39f108088426b0950568f81603fede8936624071193e93`.
The round digest binds the original manifest, ob-2 protocol, round two
protocol and replacement file digests in that order. The integrity check
reads both splits mechanically and prints only aggregate information.

```sh
export UV_OFFLINE=1
git diff --exit-code e0e8264 HEAD -- benchmarks/manifest.json benchmarks/protocol.md benchmarks/score.py benchmarks/ob2
uv run --locked --extra mcp python benchmarks/score.py --check-manifest
uv run --locked --extra mcp python -m benchmarks.construction.v2 --check
uv run --locked --extra mcp pytest -q tests/test_construction_v2.py tests/test_bench_construction.py tests/test_score.py tests/test_ob2.py tests/test_bench_buildvision.py tests/test_units.py tests/test_estimating.py tests/test_mcp.py
uv run --locked --extra mcp pytest -q
uv run --locked --extra mcp python -m benchmarks.construction.v2 --development --output "$WORK/dev"
```

Require five historical peers, 39 original cases, 12 reserved overall,
no diff, no skipped tests, and exactly ten public probes on both sides.
Review all 20 calls, including each wire fingerprint and the selected
values, against the pinned interfaces. The development probes include
a positive and zero percentage for each price formula, a plug, a zero
plug, an unresolved gap, and all three conversion target classes.
The synthetic controls have no score. Repeat the independent digest
replays in [#27](../../buildvision/README.md), [#36](../../ob2/README.md)
and [#28](../README.md#run-record). Preserve all logs.

## Separate evaluation cycle

Require an independent review of the registration and clean development
run before any evaluation. Recheck all gates on the evaluation candidate.
In dev/freeze.json copy candidate, round, registration, limits, environment
and peer from dev/start.json. Add development_sha256 from the independent
run record, gates with the seven original boolean keys, and specific
checks, review and permissions strings. Review authenticates those
assertions. File checks alone cannot. Run once in fresh directories.

```sh
uv run --locked --extra mcp python -m benchmarks.construction.v2 --evaluate "$WORK/dev/freeze.json" --output "$WORK/evaluation"
uv run --locked --extra mcp python -m benchmarks.construction.v2.score --report "$WORK/evaluation/report.json" --sha256 "$RECORDED_SHA256"
```

Set RECORDED_SHA256 from the independently recorded first command
output. Replay requires start.json, calls.jsonl and report.json.evidence
next to a paired report. A blocked report scores zero pairs. Preserve
any failed directory. A provisional score requires independent review
of the evidence before making any claim.

## Registration record

Clean `cc7c30c2c6d1adc14d92c7040eef06fe0a0907e3` includes #29 at
`432b5cb`. The [development evidence](runs/2026-12-29-cc7c30c/dev/development.json)
has independent SHA-256
`2969d61dbeb4c5df1be23e9c449613e5cd6cf8cb3d07a28fe6b1a90f055c190f`.
The [exact log](runs/2026-12-29-cc7c30c/dev/calls.jsonl) covers all
ten public shapes on each installed server. Both installs took under
0.72 s each and each process completed in under 1.45 s. No retries.
No reserved case was executed during registration.

The original five development pairs reproduced. In particular, the
unconditional winner disagreed with the unresolved paint row. On the
synthetic volume control both rejected the conversion. Construction
reported no conversion for the named pair. OpenBuild identified the
dimension conflict. A zero plug left the original quotes unchanged.
Both prices matched the independent CAD 45 arithmetic at 8% (48.60
markup, 48.91 margin) and zero margin left 45 unchanged. These are
diagnostics only. No calculator changed.
