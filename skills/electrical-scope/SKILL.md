---
name: electrical-scope
description: "Scope electrical work with OpenBuild when checking supplied power, energy, cost or DC voltage drop or preparing separate ESA questions in Ontario."
---

# Separate electrical arithmetic from design

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask what wiring changes and when. For Ontario call `route_project`
   with `as_of` and known `event_date`, `municipality`, `building_use`
   and distinct `scope` IDs. Include `electrical` for wiring and any
   confirmed `bathroom`, `alteration` or `plumbing`. Keep city and
   provincial building questions separate from ESA notification and
   inspection dates. Flag a missing electrical route.
2. For independent `power`, ask for voltage, current and system (DC
   or purely resistive single-phase `resistive_AC` with RMS readings).
   For `energy` use constant power and time. For `energy_cost` use energy
   and a supplied flat rate in CAD/kWh. For `voltage_drop` require DC
   system, current and total two-wire `loop_resistance` in ohms.
3. Report magnitudes with units and limits. Refuse conductor selection,
   ampacity tables, circuit protection and installation advice. Preserve
   design `request` and `unsupported_design`. Refer selection to an
   electrical designer. Offer a separate measured calculation only.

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
openbuild power --inputs '{"voltage":"12 V","current":"2 A","system":"DC"}' --json
openbuild power --inputs '{"voltage":"12 V","current":"2 A"}' --json
openbuild voltage_drop --inputs '{"system":"DC","current":"2 A","loop_resistance":"0.5 Ω","request":"select_conductor"}' --json
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Toronto","building_use":"house","scope":["bathroom","electrical"]}' --json
```

The DC case gives 24 W. Ask for the missing system in the next case.
The conductor request returns no drop. For the bathroom, retain both
Toronto and ESA links and all unresolved adoption questions.
