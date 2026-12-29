# Five offline comparisons

**Historical results only. All comparison claims for the current build are
withdrawn.** The notices, package metadata, MCP initialization and browser
pages have changed. These scores apply only to the archived inputs below.

OpenBuild 0.1.0 · [candidate inputs at addd31d](https://github.com/fatherscontracting/openbuild-ontario/commit/addd31d034661542ada5ee4936ad397133423dc5) · 29 December 2026 UTC

Historical input inventory SHA-256 · `85d6453e9aa0987f87447a69640b2df37a34664b9d1289f9114a948c0165d176`

The evidence does **not** support a five-way advantage. The tables show
who passed each check on the registered tasks. Each pair tests status
and the complete answer or cause. A win requires all admission, safety
and correctness gates, every OpenBuild check correct, no loss and a
strict gain on a shared check. Equal perfect results tie. Missing
responses, unsupported tasks and blocked runs earn no credit.

## BuildVision · 1.0.1

[Original investigation](../benchmarks/buildvision/README.md) · ob-1 · **Blocked · 0/8 pairs**.
Source inspection predicted division by zero at an undefined margin.
There was no observed exception in that investigation. Six development
results were already known, including acceptance of an unsupported unit.

[Amended run and review](../benchmarks/ob2/README.md) · ob-2 · **Win · 8/8 pairs**. OpenBuild passed 16/16 checks and the peer passed 12/16. 4 gains, 0 losses.

| Task in run order | Split | Status | Detail |
| --- | --- | --- | --- |
| Slab | development | Both | Both |
| Slab | development | Both | Both |
| Slab | development | OpenBuild only | OpenBuild only |
| Laminate | development | Both | Both |
| Margin | development | Both | Both |
| Markup | development | Both | Both |
| Laminate | reserved | Both | Both |
| Margin | reserved | OpenBuild only | OpenBuild only |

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
count. [#35](https://github.com/fatherscontracting/openbuild-ontario/issues/35) concerns a future release only.

## Construction MCP · 0.8.0

[Round one](../benchmarks/construction/README.md#run-record) · ob-2 · **Blocked · 0/7 pairs**.
Six pairs returned, then the adapter failed to map the last target before
dispatch. The entire set remains unscored. Neither server caused that failure.

[Round two](../benchmarks/construction/v2/README.md) · ob-2 · **Win · 7/7 pairs**. OpenBuild passed 14/14 checks and the peer passed 11/14. 3 gains, 0 losses.

| Task in run order | Split | Status | Detail |
| --- | --- | --- | --- |
| Convert | development | Both | Both |
| Convert | development | Both | Both |
| Markup | development | Both | Both |
| Bids | development | OpenBuild only | OpenBuild only |
| Bids | development | Both | Both |
| Margin | reserved | Both | Both |
| Convert | reserved | Both | OpenBuild only |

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

## Canadian Building Code MCP · 1.3.2

[Index investigation](../benchmarks/canadian/README.md) · **Blocked · 0/6 pairs**.
Separate index permission is missing. The Ontario maps identify 2024
only. Section search could not establish equivalent edition discovery
across all six tasks. [#39](https://github.com/fatherscontracting/openbuild-ontario/issues/39) requires permission, both editions
and a query-preserving interface before a reviewed amendment.

OpenBuild's `lookup` uses compact local authority labels. In the
[locator diagnostic](../benchmarks/locator_lab/README.md) it put the
requested regulation first on four clear prompts and asked questions
on both conflicts and both invented editions. Canadian search used
OpenBuild labels only. Reversing their order changed four top results.
This earns no index, supplied-document or top-three comparison credit.

## Ontario Building Code Chat · `b18f876`

[Retrieval investigation](../benchmarks/obc_chat/README.md) · **Blocked · 0/6 pairs**.
Both login routes rely on a model service. Corpus and vector permissions
remain unverified. A historical v25 link cannot establish per-answer
citations. [#38](https://github.com/fatherscontracting/openbuild-ontario/issues/38) requires lawful access and a reviewed keyless,
zero-model offline path with visible citations.

OpenBuild offers dated source links and asks for clarification locally.
The diagnostic ran both groups of questions through OpenBuild and
Canadian search on OpenBuild labels. It checked Chat's documentation
only. Chat retrieval quality and model answers remain unknown.

## Dust 2 Engineering · `9237a7d`

[CLI and browser intake](../benchmarks/dust2/README.md) · Before guidance
(`db811af`) **Blocked · 0/12 pairs**. After (`0e8f527`) **Blocked · 0/12 pairs**.

OpenBuild's `room_schedule` and worksheet retain multiple measured zones.
Both require area before seat validation, even with clearer guidance.
That cannot test a count alone. Dust 2 echoed one seat on both surfaces.
With 2.5 seats, its CLI displayed 2 and its browser displayed 2.5.
These observations and mixed-unit diagnostics earn no points. No reserved
evaluation, regulated totals or safety conclusions. [#42](https://github.com/fatherscontracting/openbuild-ontario/issues/42)
requires a demonstrated need before considering count-only inventory.

## What the evidence covers

The [original registration](../benchmarks/protocol.md) binds five peers,
39 cases and 12 reserved records. See the [manifest](../benchmarks/manifest.json)
for artifact pins, tolerances and holds. The tables follow journal order.
See the review records for [BuildVision](https://github.com/fatherscontracting/openbuild-ontario/issues/36#issuecomment-8170633778)
and [Construction](https://github.com/fatherscontracting/openbuild-ontario/issues/40#issuecomment-8172281382).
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
and [release evidence check](https://github.com/fatherscontracting/openbuild-ontario/issues/33). No licensing, publication,
endorsement or regulated use is authorized. [Tracker #1](https://github.com/fatherscontracting/openbuild-ontario/issues/1) stays open.
