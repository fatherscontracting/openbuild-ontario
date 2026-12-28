# Municipal questions and a single area fee

Use `openbuild OPERATION --inputs '…'` or `openbuild_ontario.run(operation, inputs)`.
Append `--json` for the same v1 envelope. Both operations are read-only and
work offline. Neither decides permits, service territory, filing or payment.

## Find the right questions

```sh
openbuild route_project --inputs '{"as_of":"2026-12-28","event_date":"2026-12-31","municipality":"Toronto","building_use":"house","scope":["bathroom","electrical"]}'
openbuild route_project --inputs '{"as_of":"2026-12-28","municipality":"Mississauga","building_use":"house","scope":["move_fixture","drainage"]}' --json
```

Both operations require `as_of`, the evaluation date. Supply `event_date`
for the work or fee event. Dates use YYYY-MM-DD. Starts are inclusive and
ends exclusive. Missing context produces questions. Use exact municipality
and building-use IDs. Omit unknown fields. Avoid addresses and private data.

For `route_project`, combine distinct scope IDs in a list (up to 32).
Municipality, use and scope IDs are printable strings of 1–64 characters.

| Input | Question or dated locator |
| --- | --- |
| `Toronto` | `toronto-contact` for city contacts, zoning and inspection questions |
| `house` or `commercial` in Toronto | `toronto-house` or `toronto-commercial` for interior work and forms when scope is recognized and no `added_area` is reported |
| `Mississauga` | `mississauga-projects` for local project, fixture, zoning and contact questions, `mississauga-permits` for forms and inspections |
| [`Brampton`](../data/sources/brampton.json) | `brampton-permits` for the Building Division and home and commercial projects, `brampton-house` for homeowner alterations and plumbing |
| [`Vaughan`](../data/sources/vaughan.json) | `vaughan-permits` for Building Standards and home projects, `vaughan-commercial` for business projects, `vaughan-plumbing` for fixtures and connections |
| [`Markham`](../data/sources/markham.json) | `markham-permits` for Building Standards, `markham-projects` for housing, commercial and plumbing forms, `markham-fees` for fee lookup only |
| [`Richmond Hill`](../data/sources/richmond%20hill.json) | `richmond-hill-permits` for applications, houses, plumbing and city contact, `richmond-hill-commercial` for tenant changes |
| [`Oakville`](../data/sources/oakville.json) | `oakville-permits` for residential and non-residential guides and town contact, `oakville-house` for residential plumbing inspections |
| [`Burlington`](../data/sources/burlington.json) | `burlington-permits` for the Building Department and fixtures, `burlington-applications` for residential and commercial submissions, grading and drainage |
| [`Pickering`](../data/sources/pickering.json) | `pickering-permits` for Building Services, residential and non-residential submissions, plumbing forms and inspection requests |
| [`Ajax`](../data/sources/ajax.json) | `ajax-permits` for Building Services, home and commercial guides and inspections. Zoning and contact lookups also include `ajax-zoning` for Planning Services. |
| [`Whitby`](../data/sources/whitby.json) | `whitby-permits` for home and commercial applications, plumbing, inspection booking and Building Services contact under “Before you apply” |
| [`Oshawa`](../data/sources/oshawa.json) | `oshawa-permits` for application types, plumbing, connections and Service Oshawa. Inspection lookup uses `oshawa-inspections` for inspector contact. |
| Any listed municipality | `building-adoption` for Ontario evidence including any amendment conflict |
| `electrical` | Separate `esa-notification` questions, including wiring in a bathroom |
| `alteration`, `bathroom`, `plumbing` | Rooms, services, wiring and fixture changes |
| `replace_fixture`, `move_fixture` | Confirm unchanged location and connections or ask about new ones |
| `drainage`, `reverse_driveway` | Drain connections, reverse slope and drawing questions |
| `change_use`, `added_area` | Existing and proposed uses, added floor area and the applicable guide |

A missing or unknown municipality selects no authority. Unsupported or
mixed uses and incomplete scopes leave questions open. Check the project
`questions` and each source's `gaps`. A stale link identifies where to
ask for updated information. It cannot supply current instructions.

For Brampton through Oshawa the permit directories also serve as
contact pages. Use `lookup` with `application`, `zoning`, `fees`, `inspections`
or `plumbing` and the same municipality. Follow the local directory for
topics without a dedicated guide. For example, ask Oakville or Brampton
which plumbing guide covers a commercial site. Ask who handles interior
drains, lot grading and the service connection separately. No regional
responsibility, current forms, fees or portal availability are established.

## Check one supplied fee line

```sh
openbuild area_fee --inputs '{"as_of":"2027-01-01","event_date":"2027-01-01","municipality":"Toronto","building_use":"house","line_id":"area_rate","area":"50 m2","rate":"2","rate_unit":"CAD/m2","minimum_cad":"120","rounding":"half_up_cent","valid_from":"2027-01-01","valid_until":"2028-01-01","label":"synthetic","exceptions":false}' --json
```

Use the project fields above without the scope list. Supply every other
field shown. Only `area_rate`, `CAD/m2` and `half_up_cent` are supported.
Choose `synthetic` for examples or `supplied` for your own inputs. Use a
boolean for `exceptions`. Enter an unsigned [area with units](../README.md#convert-measurements).
Rate and minimum are nonnegative decimals with at most 16 whole digits
and respectively six and two fractional digits. Prefer decimal strings.

Convert exactly to m², multiply by the rate, take the greater of that
product and the minimum, then round half up once to cents. Here 50 × 2
gives CAD 100, so `generic_amount` is `"120.00"` CAD. This single line
excludes mixed uses, exceptions, other charges and taxes.

- `in_interval` checks `valid_from ≤ event_date < valid_until`. December 31,
  2026 falls outside this example and January 1, 2027 falls inside. The
  arithmetic is available on both dates, even without usable reference data.
- `schedule_eligible` also needs Toronto, a supported single use, no
  exceptions, a verified `toronto-fees` record and an independently
  reviewed matching item for that snapshot, use, rate, minimum and interval.
  The [Toronto fee page](https://www.toronto.ca/services-payments/building-construction/building-permit/before-you-apply-for-a-building-permit/building-permit-fees/)
  announces a January change. It supplies no reviewed item here.
- `city_estimate` stays null. No official rates, automatic classifications,
  exception rules or invoices are bundled. Only [tests](../tests/test_fees.py)
  inject synthetic review evidence across the boundary. Changing a caller
  label, price or date cannot confer review.

## Evidence limits

The [Toronto](../data/sources/toronto.json),
[Mississauga](../data/sources/mississauga.json) and ten inventories linked
above record official pages checked on 2026-12-28. The [rights matrix](../data/rights.json)
limits each municipality's `-guidance` record, `ontario-law` and `esa`
here to dated links and identifying metadata. Questions, arithmetic and
fixtures are original. No owner or qualified review is recorded. Real
checks expire on 2026-12-29. Follow the [snapshot procedure](../README.md#maintaining-the-snapshot)
and [review checklist](contributing.md) before updating the evidence.
