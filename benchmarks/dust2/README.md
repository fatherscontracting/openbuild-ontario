# Dust 2 Engineering · commercial intake

**Blocked, 0/12 pairs.** OpenBuild needs a measured area for each room.
The registered one-seat and 2.5-seat inputs have none. On both surfaces
validation stopped at area before reaching the count. Scoring that as
a seat rejection would reward the wrong behaviour. All IDs in
`peers.dust2.cases` are blocked together under [ob-1](../protocol.md)
and [ob-2](../ob2/protocol.md). Eight public probes, four unopened
reserved cases, no paired cells or advantage. No regulated comparisons.

## What a user sees

| Supplied input | OpenBuild CLI and worksheet | Dust 2 CLI and local page |
| --- | --- | --- |
| Office, 93 m² | One room, 93 m² | Both echo 93.00 m² |
| Office and storage, 81 and 11 m² | Both rooms retained | Both echo 81.00 and 11.00 m² |
| One seat alone | Missing area | Both echo one seat |
| 2.5 seats alone | Same missing area | CLI accepts and displays 2. Browser accepts and displays 2.5. |
| Separate diagnostic, 100 ft² and 1 m² | Both show 9.290304 and 1 m² | Both echo 9.29 and 1.00 m² |

* [Before](runs/2026-12-29-db811af/development.jsonl), the CLI listed
  required fields and the worksheet requested an unsigned measurement.
  [After](runs/2026-12-29-0e8f527/development.jsonl), both ask for a
  positive measured area with units even when reporting seats. They
  return `invalid_inputs` with no schedule. The CLI exits 1. The worksheet
  focuses area. No second example room or default field remains.
  The independent [recovery tests](../../tests/test_web_more.py) then
  enter 10 m². One seat succeeds and 2.5 focuses the count. Existing
  [commercial fixtures](../../tests/fixtures/commercial.json) also reject
  negative seats with measured area on Python, CLI, MCP and worksheet.
  These controls never supply a missing measurement to a benchmark case.
* The [pinned CLI](https://github.com/dust2engineering/ontario-occupant-load-calculator/blob/9237a7d072dbcdd2bc3d7d1582e126e065af6e91/occupant_load.py#L34)
  converts the count to an integer. The [browser handler](https://github.com/dust2engineering/ontario-occupant-load-calculator/blob/9237a7d072dbcdd2bc3d7d1582e126e065af6e91/web/index.html#L31)
  floors the value internally but displays the input. The table records
  visible echoes only. Reproduce with `fixed-seats=2.5` or a single
  fixed-seats row set to 2.5 and count. Both would need to reject
  nonpositive or fractional seats before conversion and ask for a positive
  whole count. No upstream change, negative-seat measurement or design claim.
* The upstream CLI has a global `--sqft` flag for areas. Its browser
  accepts units per row. In the mixed diagnostic only, the adapter sends
  the CLI 100 × 0.3048² m² for the first area. Display rounding cannot
  establish internal precision. This diagnostic earns no points.

[Corrective work #42](https://github.com/fatherscontracting/openbuild-ontario/issues/42)
requires an independent use for count-only inventory before considering
a separate path. Preserve the [room contract](../../README.md#commercial-room-schedules).
Retry only after both surfaces can represent the original inputs. Recheck
rights and all mappings by contract and development first. Require clean
candidate, reviewed adapters, permissions, environment, budgets, passing
safety and correctness gates and independent review before any new
evaluation of both splits. Preserve these runs. Never credit missing
replies, timeouts, unsupported calls or unregistered failures.

## Reproduce the investigation

2026-12-29 UTC, macOS 26.7.3 arm64, uv 0.14.0, CPython 3.15.3,
Playwright 1.66.1, Chromium 161.0.8219.4. Use a clean checkout of
one candidate below, with a fresh directory and environment each time.
Provision the pinned peer separately. Verify the commit and tree, inspect
LICENSE, README and the two entry points before execution. The Python
script uses only the standard library and the page has local inline
assets. Neither subject requires an account, model or paid service.

```sh
set -eu
WORK=$(mktemp -d)
export UV_PROJECT_ENVIRONMENT="$WORK/env"
git clone --no-checkout https://github.com/dust2engineering/ontario-occupant-load-calculator.git "$WORK/dust"
git -C "$WORK/dust" checkout --detach 9237a7d072dbcdd2bc3d7d1582e126e065af6e91
git -C "$WORK/dust" rev-parse HEAD 'HEAD^{tree}'
uv sync --locked --extra mcp
uv run --locked --extra mcp python -m playwright install chromium
```

Expect the checkout SHA above and tree `ba88da765be7051f5460437fe2626ceb0908b1b0`.
The [adapter](adapter.py) verifies both and working file bytes. From
the root after provisioning, deny networking for all descendants.

```sh
export UV_OFFLINE=1
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' \
  uv run --locked --extra mcp python -m benchmarks.dust2 --report \
  --inputs "$WORK/dust" --output "$WORK/run"
```

The [runner](__main__.py) checks network denial, drives the installed
`openbuild room_schedule --zone JSON --json` and extracted worksheet,
then the peer's positional CLI or actual local row controls. Each entry
includes the request, elapsed seconds and unmodified UTF-8 byte count of
stdout, worksheet result or alert text, or peer output element text.
Only sanitized input echoes and OpenBuild intake fields are retained.
The CLI peer runs with `-I -B` and an empty environment. Each browser
case starts offline in a fresh process. Failure leaves the journal for
inspection. Missing or changed peer files give a separate blocked report.
No reserved generation or scoring mode exists here.

Both fresh installs took under one second each with provisioned caches.
The separate peer checkout took under five seconds with no package install.
Setup limit 900 s per side, one attempt per side per input, each under
four seconds including startup against a 60 s limit. CAD 0, no model
calls. The two clean candidates differ only in missing-area guidance and
its tests. The [first report](runs/2026-12-29-db811af/report.json)
and [second report](runs/2026-12-29-0e8f527/report.json) have identical
bytes. Use the independent recorded digests below.

| Clean candidate | development.jsonl SHA-256 |
| --- | --- |
| `db811af5fe32795b1143128e62a06d0363bd5d04` | `1d29fe30d2676e966460408d7179d2a04a068b7a0e5160bdaf24e30374d89763` |
| `0e8f5272cd2f7212d7c8a204659267ad189c3283` | `e88a52302a8e6a057b6fa41c83181122ae3d8009cc97d17e297f97ac76670d3c` |

Replay on the completed checkout. Require blocked 0/12 twice, nonzero
exit after appending a space to a disposable copy, and passing log checks.

```sh
export UV_OFFLINE=1
RECORDED_SHA256=36f92d5106bcde2952b4f7617055d3bdd6a85ee48bfa348a04a32a0811c3661c
for run in db811af 0e8f527; do
  REPORT=benchmarks/dust2/runs/2026-12-29-$run/report.json
  uv run --locked --extra mcp python -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
done
uv run --locked --extra mcp pytest -q tests/test_bench_dust2.py
```

Codex authored the adapter, tests and internal record from synthetic
inputs and reviewed interface behaviour. Apply [rights](../../docs/rights.md)
(`original-code`, `original-docs`, `dependencies`, `ontario-law`, `nbc`),
[review gates](../../docs/contributing.md) and the [design hold](../../docs/regulated-design.md#two-commercial-zones).
The peer's MIT software notice establishes no clearance for tables.
No upstream payloads, factors, regulated totals, professional approval,
licensing or publication.
