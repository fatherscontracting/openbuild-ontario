---
name: plumbing-scope
description: "Scope plumbing changes with OpenBuild when measuring flow, slope or pressure or preparing Ontario fixture and drainage questions."
---

# Separate plumbing measurements from design

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask which fixtures stay, move or change connections and which drains
   are affected. For Ontario routing call `route_project` with `as_of`
   and known `event_date`, `municipality`, `building_use` and distinct
   `scope` IDs such as `plumbing`, `replace_fixture`, `move_fixture`,
   `drainage` and `electrical` for wiring. Separate city, Ontario and
   any ESA questions. Never substitute another city's instructions.
2. For independent arithmetic ask for units and exactly two of flow,
   volume and time for constant `flow`. For `slope` ask for measured
   fall and horizontal run. For `pressure` use `measurement` and `to`
   (Pa, kPa or psi) with unchanged pressure reference.
3. Report measured quantities only. Refuse drain or pipe sizing, required
   slopes, pressure limits and installation advice. Preserve any design
   `request` and `unsupported_design`. Offer separate measured arithmetic
   and refer sizing to a qualified plumbing designer.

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
openbuild flow --inputs '{"flow":"10 L/min","time":"6 min"}' --json
openbuild flow --inputs '{"flow":"10 L/min"}' --json
openbuild slope --inputs '{"fall":"20 mm","run":"2 m","request":"size_drain"}' --json
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Mississauga","building_use":"house","scope":["move_fixture","drainage"]}' --json
```

The flow case gives 60 L. For just a rate, ask for time or volume.
The sizing request yields no slope. Keep the fixture move in Mississauga
with its local drainage questions and provincial evidence gaps.
