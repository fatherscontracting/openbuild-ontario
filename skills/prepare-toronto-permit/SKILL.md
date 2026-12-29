---
name: prepare-toronto-permit
description: "Prepare a Toronto permit inquiry with OpenBuild when a project needs municipal contacts, forms, zoning or inspection questions."
---

# Prepare questions for Toronto Building

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Confirm Toronto explicitly. Stop the Toronto workflow for another or
   uncertain municipality. Ask about current and proposed use, additions,
   drainage, fixture moves and wiring. Keep different sites separate.
2. Call `route_project` with `as_of`, `municipality` Toronto, and known
   `event_date`, `building_use` (house or commercial when confirmed) and
   `scope` list. Include each applicable ID once, such as `bathroom`,
   `alteration`, `plumbing`, `move_fixture`, `drainage`, `change_use`,
   `added_area` and `electrical`. Leave unsupported work open for review.
3. Draft a scope summary and a checklist for the city covering zoning,
   drawings, current forms, fees and inspections. Separate Ontario adoption
   questions and ESA notification for wiring. Flag missing routes. Never
   declare an exemption, price a permit or file an application.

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
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Toronto","building_use":"house","scope":["bathroom","electrical"]}' --json
openbuild route_project --inputs '{"as_of":"2026-12-28","municipality":"Toronto"}' --json
```

For the bathroom, keep Toronto contact and house guidance, Ontario
adoption and ESA questions distinct. With only the city and evaluation
date, ask for use, work and event date before selecting a project guide.
