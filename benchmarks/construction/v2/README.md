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

## Seven-pair evaluation · 2026-12-29 UTC

**OpenBuild passed 14 of 14 checks and Construction MCP 0.8.0 passed
11 of 14.** All seven pairs returned. Three checks differed in favour
of OpenBuild, with no losses or failed gates. This meets the registered
win rule on these tasks at these pins. Five pairs agreed on both
measures. [Round one](../README.md#run-record) remains blocked at 0/7.

| Differing check | Construction MCP | OpenBuild |
| --- | --- | --- |
| Unresolved paint, status | Declared a lowest bidder | Withheld the difference |
| Unresolved paint, detail | Accepted the comparison despite an unpriced exclusion | Identified the unresolved paint scope |
| Length to volume, detail | Rejected the named unit pair without a dimension explanation | Identified the conflicting dimensions |

Both servers rejected the incompatible volume conversion. Only the
reason differed. Construction's convert_units could distinguish a
dimension conflict from unavailable conversion data and request the
missing geometry. Its bid_level rows and general warning still identify
the need to check gaps. The headline nevertheless ranks the bids. It
could withhold that ranking until the exclusion is priced. Supplying
the plug once gave CAD 970 against CAD 950 on both sides. The
[exact list of differing cells](runs/2026-12-29-3e03ffb/verdict.json)
indexes the [recorded requests](runs/2026-12-29-3e03ffb/evaluation/calls.jsonl)
for diagnosis. Use the replay below to reproduce the verdict.

The five development cases and prior observed behaviour were known.
The two fresh cases retained the prior shapes and changed numerical
parameters. The volume error class was also exercised by a public
control before the freeze. These are narrow checks of a known interface.
They establish no advantage on other tasks, releases or real estimates.
Rounding of the derived rates differed in public controls and did not
affect the primary price check.

### Independent run record

* Candidate and adapters at clean `3e03ffb6127abbb656fafe9bf6bd7e1a5d3acefb`.
  The admission reviewer caught a missing numeric result check on
  conversion successes. The repair excludes nulls and Booleans on both
  sides. All 20 public responses reproduced, including wire hashes.
  Review passed after the fix, with 209 focused and 815 full tests
  passing without skips. No subject changes.
* [Reviewed development](runs/2026-12-29-3e03ffb/dev/development.json)
  SHA-256 `7c09a4cde3786a3726220edbab49ab53f03eddcc59d45c10cbab4cfed2dadef7`.
  [Freeze](runs/2026-12-29-3e03ffb/dev/freeze.json) SHA-256
  `128a6ff15494659ae5838d66122651490a81ee5b72b5b7759ae0462ed7a737d0`.
* macOS 26.7.3 arm64, CPython 3.15.3, uv 0.14.0. The
  [evidence](runs/2026-12-29-3e03ffb/evaluation/report.json.evidence)
  records the installed distributions, sandbox and requests. Two fresh
  setups took under 0.66 s each. All 14 sessions took under 1.39 s
  each. No retries or spend. All ten repeated development responses
  matched the freeze, including unmodified response hashes.
* [Report](runs/2026-12-29-3e03ffb/evaluation/report.json) replayed
  identically twice with the digest below. The initial replay detected
  changed report, evidence and log bytes. An extra test found that the
  auxiliary start file allowed whitespace changes. Replay now checks
  that file's exact canonical bytes too. All four modified copies exited
  1. The original files, observations, gates and scores stayed unchanged.

```sh
REPORT=benchmarks/construction/v2/runs/2026-12-29-3e03ffb/evaluation/report.json
RECORDED_SHA256=c560a52e803cefcca8ba179c59e0195ff1e5db6f4cfe76a75ad43c58b2764559
UV_OFFLINE=1 uv run --locked --extra mcp python -m benchmarks.construction.v2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```
