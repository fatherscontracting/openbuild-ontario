# Release checklist

The current calculators, estimates and dated source links can ship without
an independent domain reviewer. A disabled feature can stay on hold across
releases. Check what the package includes, what it claims and what it refuses.

## Before publishing

- [ ] Check the files in each artifact against the [rights matrix](rights.md).
  Record authorship, source revision, permitted uses, notices and exclusions.
  Check dependencies, generated metadata and embedded assets. Exclude
  unclassified material, private records, unapproved marks and third-party
  content without permission.
- [ ] Obtain written rights-owner approval for the files, licence versions,
  terms and exclusions before applying open licences.
- [ ] Test the [release artifacts](release.md). Verify calculations, dated
  links, stale warnings and [refusals](regulated-design.md) on each supported
  interface. Keep withdrawn guidance out of the release. Check public claims
  against the results and the [comparison protocol](../benchmarks/protocol.md).
- [ ] Obtain separate owner approval to publish the exact artifacts to the
  intended channel. Record the date, commit and artifact hashes. A successful
  build or merge grants neither approval.

## Before enabling regulated work or marking a source verified

Apply these checks only to the affected [capability](../data/regulated-gates.json)
or [source record](../README.md#maintaining-the-snapshot). For example, a
release can calculate voltage drop from supplied inputs while continuing to
refuse wire selection.

- [ ] Document the jurisdiction, intended use, primary sources, editions,
  effective dates, local exceptions and applicable rights. Resolve conflicting
  evidence and check transitions against the relevant project dates.
- [ ] Have an independent qualified reviewer verify the evidence and reproduce
  reference cases, including boundary, expired, conflicting and missing inputs.
  Record their identity, qualifications, independence, authority, scope,
  sources, version, results, exclusions, review date and expiry. Require
  signed evidence for the exact decision. Software tests cannot supply it.
- [ ] Name a maintainer and set a review date for the affected records.
  Recheck relevant changes. Withdraw affected conclusions on expiry,
  reported error or loss of permission.

Until those checks pass, keep regulated decisions and restricted retrieval
disabled. Unverified links may identify sources and open questions only.
