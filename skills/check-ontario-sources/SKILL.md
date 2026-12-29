---
name: check-ontario-sources
description: "Check dated Ontario building or electrical source metadata with OpenBuild when someone asks which authority, edition or public link to verify."
---

# Check an Ontario source

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask which discipline, topic or edition is at issue. For discovery use
   `lookup` with a short public topic in `query` and known project fields.
   A match identifies a lead. Keep its reason. Ask for clarification on
   ambiguous or empty matches. Never substitute another municipality.
2. For provincial records use `snapshot_status` with required `as_of`,
   optional `event_date` and exact `source_id` (omit the ID for the list).
   Check building adoption separately from electrical orders. Keep local
   records in lookup. For standards requests use only publisher metadata
   (`csa`). Preserve `restricted_lookup` even on a successful call.
3. Return a dated source list grouped by authority. Ask what amendment,
   transition, local exception and qualified review evidence is missing.
   Do not quote standards or select a governing code.

## Check source currency

Ask for municipality, building use, work, evaluation date (`as_of`) and
the relevant work, filing or notification date (`event_date`), both YYYY-MM-DD.
Keep the clocks separate. Omit unknown optional fields and ask for them.
Never backdate a check to make evidence look current. Without tool results,
omit source IDs, links and status entirely, even for a project that matches
an example. Give only the supplied facts and questions for the authorities.

Cite each returned source ID, authority, edition, URL, version, `checked_on`
and status alongside the question it informs. Preserve amendments, gaps,
questions and refusals. Check review expiry at evaluation and effective
coverage at the event. Ask the issuing authority to confirm current editions,
changes and transitions. Missing, stale, future, conflicting, unreviewed or
mixed-jurisdiction evidence blocks conclusions. Even verified metadata
cannot establish applicability. Give dated leads and open questions only.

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
openbuild lookup --inputs '{"query":"pluming permit","municipality":"Mississauga","building_use":"house","as_of":"2026-12-28","event_date":"2026-12-28"}' --json
openbuild snapshot_status --inputs '{"as_of":"2026-12-28","event_date":"2026-07-06","source_id":"esa-order"}' --json
openbuild snapshot_status --inputs '{"as_of":"2026-12-28","source_id":"csa"}' --json
```

The deliberate typo in “pluming permit” still gives Mississauga leads
only. In the independent order check,
`esa-order` is link-only. The last check lacks an event date and returns
a publisher locator with a refusal. Ask for the date and documented rights.
