---
name: compare-bids
description: "Compare two construction bids by scope with OpenBuild when allowances, exclusions or missing prices could change the difference."
---

# Compare two bids on the same scope

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask which items both quotes should cover, even if both omit them.
   Confirm quantities, taxes and bundling on the same basis. Ask for each
   currency (same three-letter uppercase code, hundredths). Stop on mismatch.
2. Call `compare_quotes` with 1–100 unique `scopes` (lowercase IDs like
   `floor_tile`) and bids `a` and `b`, each with `currency` and `lines`.
   Use at most one line per scope per bid. Never duplicate a bundled amount.
   Use decimal strings for exact prices. Each line takes a `scope` and
   `status`. For `included` or `allowance`, require an `amount`. For
   `excluded`, use a `plug` only for an explicit replacement cost.
   Mark unknowns `unknown` without amounts or leave their lines absent.
3. Show each line's status, provisional amounts, plugs and known totals
   in currency. For every gap, ask who supplies it and at what price.
   A missing price stays unknown even if another line is explicitly zero.
   Withhold rankings and difference while gaps remain. Otherwise report
   the returned difference (B minus A). Avoid contractor recommendations.

## Run locally

Use the installed OpenBuild CLI as below, passing JSON as one argument,
or call the same operation by name over local MCP with that object as
arguments. Read the JSON envelope or MCP `structuredContent`. Cite the
operation and provenance version with inputs, units, assumptions and warnings.
On error, preserve the reason and ask for corrections. Never bypass a refusal.
If tools are unavailable, stay read-only. Say what could not be checked,
list supplied facts and questions, and withhold unverified values and links.
Do no arithmetic yourself. These synthetic examples are never defaults.

```sh
openbuild compare_quotes --inputs '{"scopes":["labour","fixtures"],"a":{"currency":"CAD","lines":[{"scope":"labour","status":"included","amount":540},{"scope":"fixtures","status":"allowance","amount":"80.20"}]},"b":{"currency":"CAD","lines":[{"scope":"fixtures","status":"allowance","amount":"90.10"},{"scope":"labour","status":"included","amount":515}]}}' --json
openbuild compare_quotes --inputs '{"scopes":["labour","fixtures"],"a":{"currency":"CAD","lines":[{"scope":"labour","status":"included","amount":540},{"scope":"fixtures","status":"allowance","amount":"80.20"}]},"b":{"currency":"CAD","lines":[{"scope":"labour","status":"included","amount":515}]}}' --json
```

The first pair has a CAD −15.10 difference with two provisional fixture
amounts. The second leaves `b.fixtures` open. CAD 515.00 is B's known
subtotal and the difference is null. Ask for B's fixture terms.
