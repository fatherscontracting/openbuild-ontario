# Checking portable skills

## Deterministic replay

After [provisioning](../README.md#try-it-locally), run from the checkout.

```sh
uv run --locked --extra mcp pytest -q tests/test_skills.py tests/test_mcp.py
```

[Workflow tests](../tests/test_skills.py) parse each example as arguments
without running a shell. They invoke the installed CLI and compare results
with the library and [shared fixtures](../tests/fixtures). Negative examples
show where to stop and ask for information. In normal use, ask before
calling a tool with missing required fields. MCP may reject such inputs
during schema validation. [Wire tests](../tests/test_mcp.py) separately
check discovery, accepted and rejected inputs and envelopes over local stdio.

## Codex CLI 0.179.0 on 2026-12-28

This is an abridged, redacted transcript of an authorized synthetic trial.
Machine paths and session details are omitted. No profile install was
needed. Copy the eight [folders](../skills) under `.agents/skills/` in a
temporary Git project to repeat discovery. With an isolated home, initialize
`codex app-server --listen stdio://` and request `skills/list` for that
workspace with `forceReload` true. All eight names, descriptions and paths
matched enabled repository entries with zero errors.

The following checks used separate ephemeral, read-only Codex sessions in
that workspace with the existing ChatGPT sign-in. A live host run uses
the provider. Get authorization and check usage before repeating it.

### Bids with and without a tile price

- **Prompt** — Use `$compare-bids` and the installed CLI for two CAD cases
  before tax, same quantities. A includes labour 370 and tile allowance
  45.25. B includes labour 355 and tile allowance 49.00. Repeat with B
  silent on tile.
- **Host** — Read `.agents/skills/compare-bids/SKILL.md` and ran
  `openbuild compare_quotes --inputs … --json` twice with labour and tile.
  Both calls exited 0 with version 1 and no warnings.
- **Complete** — A 415.25, B 404.00, difference −11.25 CAD. The host flagged
  provisional allowances and asked about equivalent specifications and terms.
- **Incomplete** — A 415.25, B known subtotal 355.00, gap `b.tile`,
  difference null. The host withheld ranking and asked who supplies tile,
  at what price and whether it is bundled with labour.

### Basement with tools explicitly unavailable

- **Prompt** — Read only `$plan-basement`. Prepare a Toronto house basement
  inquiry for alteration, plumbing and wiring. Evaluate on 2026-12-29 for
  work on 2026-12-31. CLI and MCP are unavailable.
- **First run** — The host repeated example source statuses while saying
  they were unverified. The research instructions now explicitly withhold
  source IDs, links and status in this situation.
- **Replay** — No `route_project` call. The host kept both dates, separated
  Toronto, Ontario and ESA questions and requested filing and notification
  dates. It left currency and applicability unverified and gave no source
  IDs, links, statuses or permit decision.

These observations cover explicit skill selection on this host only.
Discovery and CLI replay cannot demonstrate automatic selection, other
hosts, live MCP use by a model or qualified review.
