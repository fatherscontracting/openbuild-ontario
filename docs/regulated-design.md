# Regulated work decisions

**Hold all seven gates as of 2026-12-28.** No regulated pilot has sufficient
evidence. The [decision register](../data/regulated-gates.json) records the
missing prerequisites, reviewer profile, maintenance role, independent cases
still needed and safe fallback for each. No reviewers or maintainers are
appointed here. The checks below concern evidence and refusal behavior only.

## How to resolve a decision

Use the stable gate ID. Combine `required_for_all` with the gate's `missing`,
then follow each `evidence` key to its instruments and `rights` IDs in the
[rights matrix](../data/rights.json). Include `additional_rights` when present.
For search, check the relevant adoption chain for **each** requested document.
Every invoked gate must pass separately. Unlisted standards, capabilities
and jurisdictions default to hold. No building record covers electrical work.

| Gate | What could change the decision |
| --- | --- |
| `occupant-load` | Establish use by zone, applicable area definition, seats, authorized factors and rules for combining uses. |
| `egress` | Validate occupant basis, travel paths, shared exits and fire strategy independently of the inventory. |
| `structural` | Bind the specific material standard, loading and connection evidence to actual site and support conditions. |
| `electrical-sizing` | Resolve the OESC edition, applicable orders, installation constraints and rights to every selection and correction table. |
| `drainage-sizing` | Verify Ontario plumbing provisions, fixture loads, venting and local sewer rules for this system. A national publication alone cannot select a pipe. |
| `hvac-design` | Confirm the adopted design method, system scope, weather and equipment data and rights to referenced standards. |
| `standards-search` | Establish edition identity and separate processing, indexing, matching, quotation and output rights, even for a local copy. |

While a capability stays disabled, test that each interface refuses it.
Before enabling it, follow the [domain checks](contributing.md#before-enabling-regulated-work-or-marking-a-source-verified)
and obtain signed reference results from a qualified independent reviewer.
The project cannot confer authority to practise.
Confirm current credentials and the precise scope of practice
before relying on them. Recheck on changes to law, orders, source terms,
method, local scope or distribution. A lapse restores hold on all dependent
outputs, including previously installed snapshots at their review expiry.

## Evidence and manual walkthroughs

### Two commercial zones

[O. Reg. 163/24](https://www.ontario.ca/laws/regulation/240163), sections 1–2,
shows a consolidation from 2026-10-02. [325/26](https://www.ontario.ca/laws/regulation/r26325)
and the [provincial update list](https://www.ontario.ca/page/building-code-updates)
identify the October 1 Ontario amendments to the **first printing** of NBC
2020. The [compendium](https://www.ontario.ca/document/2024-building-code-compendium)
still describes coverage through 242/26 (July 22). Preserve this
[historical conflict](research.md#ontario-evidence-and-safety) even after a
future refresh. Its NRC licence gives no verified downstream rights.
The [first printing](https://publications.gc.ca/collections/collection_2022/cnrc-nrc/NR24-28-2020-eng.pdf#page=2)
and [NRC licensing contact](https://nrc.canada.ca/en/certifications-evaluations-standards/codes-canada/help-using-accessing-codes/contact-codes-canada)
identify a separate rightsholder.

For possible continuation under 332/12 as at 2024-12-31, check permit
issuance by that date or substantial completion of the design documents
by that date with application under the prior regulation by 2025-03-31.
Both paths require checking commencement within six months after permit
issuance. Ask for all event dates and evidence. Historical technical
requirements and the current amended technical text remain unverified.

In `commercial-load-01`, the two reported areas would total 25 m² in a
separate inventory. The three reported seats belong to one zone only.
Use labels cannot establish legal classifications. Missing dates preclude
choosing a regime. Even confirmed dates would leave the amendment conflict,
factor rights and professional evidence open. Refuse load and exit decisions.
Use the [Toronto non-residential guide](https://www.toronto.ca/services-payments/building-construction/building-permit/before-you-apply-for-a-building-permit/building-permit-application-guides/guides-for-other-buildings/interior-alterations-non-residential/)
as a local contact path only.

### Dated electrical order

[O. Reg. 164/99](https://www.ontario.ca/laws/regulation/990164) section 1
pairs C22.1:24 Part I with ESA amendments dated 2024-06-12.
[ESA](https://esasafe.com/role/oesc/) identifies the 29th edition (2024)
as effective 2025-05-01. The [Director's Order](https://esasafe.com/assets/files/esasafe/pdf/About_ESA/Directors-Order-OESC-29thEdition-Final.pdf)
OESC-01-2024 rev 0 was issued June 22, 2026. It changes a plan review
criterion in 2-010(1)(e) for specified installations, including bidirectional
EV supply equipment.

Walk the same Ontario bidirectional equipment inquiry across July 5 and 6,
2026. On July 5 the order is future evidence. On July 6 include it in
the candidate review set. Check actual notification and work dates,
transition treatment, exact equipment scope and any later orders with ESA.
Neither date answers plan review eligibility or conductor sizing here.
The order cannot supply ampacity, correction factors or professional review.
In `trade-wire-01`, even a known loop resistance leaves selection blocked.
Likewise a measured fall in `trade-pipe-01` and a single assembly in
`trade-hvac-01` leave system design unresolved.

### Missing search rights

In `lookup-table-01`, a claimed user copy and precise edition resolve
neither authority to ingest nor permission to return hits. Stop before
opening the copy. Give the [CSA locator](https://store.csastandards.org/store/product/CSA%20C22.1%20ON%3A24/)
and ask which rights apply. Check [CSA permissions](https://store.csastandards.org/store/copyright-permissions/)
and [ESA terms](https://esasafe.com/terms-of-use/) separately. An index-only
grant would still leave snippets, redistribution, commercial use and design
on hold. The same boundary applies to a bundled index, including the
[benchmark holds](../benchmarks/protocol.md). No benchmark is unlocked here.

## Conditional future pilot and replay

The narrowest candidate is a local **locator only** for one cleared Ontario
edition. It remains on hold. After separate approval, accept an exact public
identifier, edition, jurisdiction and as-of date. Search only a small reviewed
allowlist of authorized metadata. Return a unique dated publisher link and
provenance or refuse on missing rights, ambiguity, mismatch or expiry.
Exclude full text, tables, user files, fuzzy search and interpretations.
Require a second reviewer to build expected matches directly from the
publisher's catalogue. Compare every entry and test a superseded edition,
duplicate ID, expired review, unknown ID and revoked grant offline.
Require exact matches and zero leaks on every refusal before reconsideration.

Use `refusal_fixtures` in the register for #10, #12 and #13. IDs are stable.
Requests name synthetic intents, not registered operations. Refusal labels
describe semantics, not new envelope codes. For #33 map each intent and
its inputs to every applicable installed consumer, record the actual entry
point and result against the ID and artifact hash, and check all withheld
items are absent. Require an explicit refusal and the indicated safe route
where the interface supports the request. Verify unavailable operations
stay unavailable, including discovery and indirect paths. A generic unknown
operation cannot prove a supported workflow's refusal behavior. Inspect
static and skill outputs for equivalent exclusions. Test positive arithmetic
separately. No installed workflow, live project or regulatory performance
has been validated by these paper cases.
