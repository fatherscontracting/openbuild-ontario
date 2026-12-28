# Review before including material

Record the following checks against a commit and the specific files and
outputs it affects. A role below names a responsibility. Nobody has signed
off through this checklist. Missing evidence leaves the use on hold.

## Editor

- [ ] Record authorship, derivation and authority to contribute. Separate
  original work, third-party material, marks and user inputs. Reject an
  unclassified file or a blanket licence header over mixed content.
- [ ] Map each item to [rights IDs](../data/rights.json), intended actions,
  primary links, exact revision, check date, terms, restrictions, notices
  and affected outputs. Preserve history when an edition changes.
- [ ] Document jurisdiction, use, dates, uncertainty and fallback. Add
  independent examples and negative cases. Keep private records and
  restricted material out of samples, logs and issue reports.

## Independent qualified domain reviewer

- [ ] Record real identity, relevant qualifications, jurisdiction, authority
  for the scope, independence, review date and expiry. Refer unresolved
  licensing questions to a qualified rights reviewer.
- [ ] Check adoption, transitions, changes, local exceptions and applicability
  against primary evidence. Reproduce reference cases independently and
  test boundary, expired, conflicting, unsupported and missing-input cases.
- [ ] Sign the exact scope, sources, version, results and exclusions or
  record rejection. A software review cannot supply this approval.

## Release owner

- [ ] Assign a named maintainer and next review date for each source and
  [gate](../data/regulated-gates.json). Require re-review on relevant changes.
  Withdraw affected outputs on lapse, reported error or loss of permission.
- [ ] Reconcile the source inventory with wheel, source archive, dependency
  tree, browser assets, documentation and generated metadata. Compare
  licences and notices to the upstream files. Block unknown payloads,
  relicensed dependencies, unapproved marks or missing credits.
- [ ] Verify [refusals](regulated-design.md) across applicable interfaces
  and inspect outputs and claims. Preserve the [comparison protocol](../benchmarks/protocol.md)
  and all existing holds.
- [ ] Obtain written rights-owner approval for the exact file map, licence
  versions, outbound terms and exclusions **before** open licensing. Record
  separate owner authorization for the exact artifacts and channel before
  public package release. Retain the dated decision and artifact hashes.
  Neither a merge nor a successful rehearsal provides these approvals.
