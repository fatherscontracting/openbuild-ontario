---
name: commercial-fit-out
description: "Inventory commercial fit-out rooms, reported seats, fixtures and grouped flooring orders with OpenBuild and prepare use-review questions."
---

# Build a commercial fit-out inventory

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask for 1–20 zones, each with unique anonymous `id`, reported `use`
   and measured `area` with units. Which counts were actually recorded?
   Optional `fixed_seats` must be positive integers. `plumbing_fixtures`
   may be zero. Omit unknown counts. Ask for finish product `id`,
   `pack_area` and `waste_percent` (default 0) for each covered room.
2. Call `room_schedule` with `zones`. Report room rows, totals and
   missing counts. A null total stays unknown. Compare separate whole packs
   with `finish_groups` for shared orders. Keep different products, pack
   sizes or waste rates separate. Never add both order options together.
3. For Ontario use questions call `route_project` separately with `as_of`,
   known `event_date`, `municipality`, `building_use` and distinct `scope`
   IDs such as `alteration`, `change_use`, `plumbing` and `electrical`.
   Keep city, provincial and ESA questions separate. Refuse occupant load,
   required fixtures and exit design. Preserve design `request` and
   `unsupported_design`. Offer a separate inventory and qualified use review.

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
openbuild room_schedule --inputs '{"zones":[{"id":"B","use":"retail","area":"15 m²","fixed_seats":3,"finish":{"id":"oak","pack_area":"90000 cm2","waste_percent":0.0}},{"id":"A","use":"office","area":"10 m2","fixed_seats":1,"plumbing_fixtures":0,"finish":{"id":"oak","pack_area":"9 m2"}}]}' --json
openbuild room_schedule --inputs '{"zones":[{"id":"A","use":"office","area":"10 m2"},{"id":"B","use":"retail","area":"15 m2","fixed_seats":3}]}' --json
openbuild room_schedule --inputs '{"zones":[{"id":"A","use":"office","area":"10 m2"},{"id":"B","use":"retail","area":"15 m2","fixed_seats":2.5}]}' --json
openbuild room_schedule --inputs '{"request":"determine_occupant_load","zones":[{"id":"A","use":"office","area":"10 m2"},{"id":"B","use":"retail","area":"15 m2","fixed_seats":3}]}' --json
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Toronto","building_use":"commercial","scope":["alteration","change_use"]}' --json
```

The oak order uses three shared packs or two per room. The fixture total
is unknown. The second inventory also lacks a seat total. The next two
negative examples produce no schedule. Ask for a corrected count for
2.5 seats and keep the design refusal intact. The final call prepares
Toronto commercial and change-of-use questions only.
