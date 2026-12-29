---
name: plan-basement
description: "Plan research for an Ontario basement alteration with OpenBuild when use, drainage, plumbing or wiring may change."
---

# Plan a basement inquiry

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask what the basement is used for now and what is proposed. Is there
   a new unit, added floor area, changed access, structural work, a
   reverse-sloping driveway, new drains, fixture moves or wiring?
2. Call `route_project` with `as_of` plus known `event_date`,
   `municipality`, `building_use` and a distinct `scope` list. Map an
   interior alteration to `alteration`. Add confirmed `plumbing`,
   `move_fixture`, `drainage`, `reverse_driveway`, `electrical`,
   `change_use` or `added_area` separately. Never assume a house or city.
3. Group questions by local planning and building review, provincial
   adoption and separate ESA notification for wiring. Flag missing sources.
   Ask for qualified review of use, structure, exits and fire separation.
   Leave feasibility and permit decisions open.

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
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Toronto","building_use":"house","scope":["alteration","plumbing","electrical"]}' --json
openbuild route_project --inputs '{"as_of":"2026-12-28","municipality":"Other"}' --json
```

The Toronto house example needs `toronto-contact`, `toronto-house`,
`building-adoption` and `esa-notification`. The sources have gaps.
Evaluating on 2026-12-29 instead makes all four stale on this snapshot.
For Other, retain the questions and ask for the municipality. No city
or ESA link can be inferred from an empty route.
