# Ontario discovery admission

Apply the [registration](protocol.md#independent-oracles-and-mappings)
and [ob-2](ob2/protocol.md) separately to [Canadian](canadian/README.md)
and [Chat](obc_chat/README.md). Both holds remain. The only shared code
is the [lookup harness](discovery.py). Each module verifies its own
artifact, emits a blocked report or prints a development request plan.
A missing or altered input gives a different blocker. No switch launches
either subject, pairs results or requests reserved records.

## Reproduce one admission check

Use a fresh folder for each attempt. From the root provision the locked
environment and follow the selected scorecard's provisioning steps.
On macOS use this shell function to deny networking even to child
processes.

```sh
set -eu
export WORK=$(mktemp -d)
git diff --exit-code e2f49ac HEAD -- benchmarks/manifest.json benchmarks/protocol.md benchmarks/score.py
uv sync --locked --extra mcp
uv run --locked --extra mcp python -m playwright install chromium
offline() {
    /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --locked --extra mcp python "$@"
}
```

After provisioning check the network restriction, then run the selected
scorecard's offline commands.

```sh
export UV_OFFLINE=1
offline -c 'import socket
try: socket.socket().connect(("127.0.0.1", 1))
except PermissionError: print("network denied")
else: raise SystemExit(1)'
offline benchmarks/score.py --check-manifest
offline benchmarks/score.py --self-test
```

Expect five peers, 39 cases,
12 reserved, both holds and passing synthetic checks. Integrity hashing
is the only use of reserved records. Replay each archive with its recorded
digest. For a negative control append whitespace to a disposable copy
and require a nonzero exit with that same digest.

## Measurement boundary

* Derive edition identity from the [dated registration](protocol.md#independent-oracles-and-mappings)
  and Ontario [history](https://www.ontario.ca/document/2024-building-code-compendium/preface).
  On 2026-12-28 the 2012 label maps to historical [332/12](https://www.ontario.ca/laws/regulation/120332)
  and 2024 to current [163/24](https://www.ontario.ca/laws/regulation/240163).
  These labels say nothing about today's law, a particular project or
  review of a snapshot. Contradictory labels require clarification and
  invented editions require unknown, each citing the edition problem.
* The plans preserve every query, including errors. A future reviewed
  adapter must pass only the input, capture the actual invocation and
  verify all six mappings before opening reserved cases. Never add an
  answer, edition hint, clarification or citation. Require visible evidence
  for status and detail separately. Preserve the entire ranked sequence,
  including contrary hits, and check only ranks 1–3 for authority accuracy.
  Retain all questions and original UTF-8 response size as diagnostics.
  The synthetic metadata checks in `diagnostics` exercise this shape only.
  Null means unmapped. Only a demonstrably wrong citation or different
  cause can become `other`. Ambiguous evidence blocks.
* Obtain separate rights clearance, interface equivalence and a reviewed
  amendment before any comparison. Keep the original registrations and
  runs. Require fresh isolated installs on the same host, 900 seconds
  setup per side, independent network denial after provisioning, one
  60-second attempt including startup per side per case, CAD 0, no
  credentials or models. Verify development first. Retain all gaps.
  Freeze clean SHA, adapters, environment, budgets, permissions, passing
  correctness and safety tests and independent review before generating
  both splits afresh. Reserved tuning requires new preregistration and
  fresh cases. No credit for missing responses, unsupported calls,
  errors, timeouts or unregistered failures on either side. Pair only
  with complete adjacent ob-2 evidence. No partial denominators.

Codex authored the harness, tests and records for internal review from
the frozen synthetic inputs and static inspection. See [rights](../docs/rights.md)
(`original-code`, `original-docs`, `ontario-law`, `ontario-guidance`,
`nbc`, `dependencies`) and [review gates](../docs/contributing.md).
Retain only original work, public locators, identifiers and findings.
No upstream code, maps, text, vectors, credentials or personal data in
the archive. No licence grant, publication, professional sign-off or
retrieval claim.
