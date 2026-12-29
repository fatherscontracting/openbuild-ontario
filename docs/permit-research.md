# Toronto permit cohorts

Use the [installed CLI](../README.md#try-it-locally) from any directory.
After `uv sync --locked --extra mcp`, activate the environment with
`source .venv/bin/activate` on macOS or Linux.

```sh
openbuild permit_report
openbuild permit_report --json
```

Both commands run the same **synthetic** example offline. Ten issued
observations take 1 through 10 days. The median is (5 + 6) / 2 = 5.5.
The completed cell and its median are withheld. Twelve applications
remain unissued. Eleven observations lack an application date and are
excluded. The two overall counts are withheld. The JSON
[result schema](../data/permits.schema.json) describes the aggregate
inside the [shared envelope](../README.md#adding-operations-and-tests).

Only the following explicit operation contacts Toronto. It requests
package descriptions and zero-row metadata. **Real imports are on hold.**
Expect exit 1 with `import_unavailable` and no result. Use the synthetic
command above on failure. No partial report or automatic retry is made.

```sh
openbuild permit_import --json
```

Python equivalents are `run("permit_report", {})` and `run("permit_import", {})`
from `openbuild_ontario`. Neither operation accepts records, paths, URLs,
filters or dates. Keep private material out of arguments and shell history.
Neither operation is available through MCP. They have no role in routing,
fees, lookup, service areas or neighbourhood estimates.

## Publisher evidence

Checked 2026-12-29 UTC. These identifiers document the check. The importer
resolves the named active datastore in each package on each request.

| Toronto Building package | Selected resource and zero-row field evidence | Vintage at check |
| --- | --- | --- |
| [Active](https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=building-permits-active-permits) | [building-permits-active-permits](https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/datastore_search?resource_id=6d0229af-bc54-46de-9c2b-26759b01dd05&limit=0) includes applications and permits | 2026-12-28 10:21:35 |
| [Cleared](https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=building-permits-cleared-permits) | [Cleared Building Permits since 2017](https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/datastore_search?resource_id=a96c0ba4-3026-402b-b09d-5b1268b8f810&limit=0) includes closures. Exclude the separate 2000–16 archive. | 2026-12-28 11:22:56 |

Each daily feed returned 32 fields and zero records at `limit=0`.
The seven-field projection also returned zero rows with the requested
types and accepted ascending `_id` order. That integer is for paging
only. The three text fields are `PERMIT_NUM`, `REVISION_NUM` and `STATUS`.
The revision field describes two-digit post-issuance revisions.
The date fields describe application receipt and entry in IBMS
(`APPLICATION_DATE`), issuance (`ISSUED_DATE`) and completion with
clearance (`COMPLETED_DATE`). Metadata does not enumerate status codes,
establish the date serialization or confirm how original revision numbers
are encoded. No live rows were retrieved. The following rules are tested
on synthetic data only and require confirmation before any real use.

## Counting rules

1. Pool both feeds. Key by trimmed permit number and exact two-digit
   revision. Count distinct revisions separately. Collapse identical
   observations within and across feeds. If status or dates disagree for
   a key, exclude the key once as `conflicting` regardless of order.
   Count each unkeyable row as `missing` for absent keys or `uncertain`
   for malformed revisions. Such rows cannot establish distinct permits.
2. Require a status and application date. Accept canonical YYYY-MM-DD
   calendar dates only. Null and empty dates are absent. Exclude required
   omissions as `missing`, and malformed, inverted, future or pre-1999-10-01
   dates as `invalid_dates`. Toronto warns of incomplete legacy entries
   before that cutoff. The upper bound is the UTC access day.
3. Use mutually exclusive stages. `Application Received` requires both
   later dates absent. `Issued` requires issuance and no completion.
   `Completed` requires all three dates. Other statuses or inconsistent
   evidence are `uncertain`. A cleared feed alone never proves completion.
4. Count those stages as included and all four exclusion categories as
   excluded. Only issued and completed observations contribute elapsed
   days, separately by stage. Subtract application entry from issuance,
   allowing zero. Average the two middle spans for an even sample.
   Revisions, unresolved applications, incomplete history and differing
   refresh times limit comparisons. These spans measure neither statutory
   review time nor future performance.

## Disclosure and review

A count and any associated median require **at least ten distinct permit
numbers** in that cell. Hide zeros the same way as small counts. When only
one cell fails, also hide the smallest remaining count and its median.
Withhold both margins whenever any cell is hidden. Never export raw
totals, overlap counts, pooled medians, individual feeds or alternate
slices. Null and `withheld` have the same meaning. The synthetic report
is fixed. A real report could use only one reviewed pair, including the
exact projected contents. Repeated calls cannot select another vintage.
Before any change, check differences against all previous releases and
other available totals. Suppression alone cannot protect against arbitrary
outside knowledge.

Both packages identified the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/).
No specific credit was identified in the checked package and resource
metadata. Check again at access, including both landing pages listed in
[toronto-permits](../data/rights.json). Record any required statement
separately per resource. Only if none is specified use “Contains information
licensed under the Open Government Licence – Toronto.” Link the licence.
Exclude personal and inaccessible information, third-party material without
permission, city identifiers and marks, and other protected IP. Never imply
endorsement. No addresses, narratives or identifying output.

The [rights decision](rights.md) and [review checklist](contributing.md)
remain in force. No real resource, aggregate or publication is approved.
A future reviewed change would need to document screening of the projected
fields, terms, exclusions, status and date semantics, and reconstruction
risk. The private `_Review` in [permits.py](../src/openbuild_ontario/permits.py)
binds one UTC access date and vetted credits to the digests of both complete
package and zero-row responses and the ordered projected rows. It is unset.
Metadata changes stop row retrieval. A content mismatch invalidates the
whole report. Only the fixed Toronto CKAN HTTPS host is used. Redirects,
changed fields, repeated page IDs and incomplete pagination fail closed.
No row files or request logs are written. The software tests and review
do not confer domain, privacy or release approval.
