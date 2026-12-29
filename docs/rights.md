# What may go into an artifact?

Use the [rights matrix](../data/rights.json) before introducing any input,
including a test fixture, benchmark corpus, generated page or search index.
The 0.1.0 grant applies only to covered original work under [NOTICE](../NOTICE).
No third-party content is cleared for bundling.

1. Identify the publisher, **exact edition** and every upstream component.
   Record the source IDs with the dependent output. The matrix check date
   applies to every row. It does not establish effective dates or human review.
2. Read `uses` for **all** intended actions on **all** components. A link
   means an ordinary public locator with original identifying metadata.
   No embedding, previews or automatic fetches. Check commercial use in
   addition to each underlying action for any business or promotional path.
3. A hold, unknown ID, unsupported schema or missing field stops that use.
   Conditional also stops it until the accountable role documents the
   required evidence and the [release checks](contributing.md#before-publishing)
   pass. A hold on a use such as standards retrieval does not block a
   release that excludes the restricted material and refuses that use.
   Follow the strictest decision. Apply [safety checks](safety.md) separately.

## Licence choices for release

The following licences apply to the original contributions authorized for 0.1.0.
The release authorization covers this version only. Review later versions separately.

| Material | Selected licence |
| --- | --- |
| Original Python, JavaScript, CSS, templates and code examples | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| Original README and guide prose, skill instructions, diagrams and synthetic examples, excluding embedded code | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

Both allow commercial reuse. Check copyright and patent authority before
applying Apache-2.0. Map mixed files by component. Include the Apache licence
text and required notices. For CC material, credit OpenBuild Ontario
contributors, retain existing credits, link to the source and licence,
identify changes and impose no additional restrictions. Confirm owners
accept the continuing effect of the grants. Keep the liability notice
visible in our distributions.

Exclude upstream packages, public records, standards, user material, benchmark
subjects and marks. Neither licence applies by default to incoming work or
package metadata. The approved credit is “A free resource by
[Fathers Contracting](https://fatherscontracting.com)”. The website link
is for credit only. No logo rights, service-area claim, professional
endorsement or approval follows from it.

## Dependency boundary at e2f49ac

[Project metadata](../pyproject.toml) declares no runtime distributions.
The [lock](../uv.lock) pins development versions. Local distribution metadata
identified MIT for pytest 9.2.0, pluggy 1.7.0 and iniconfig 2.3.1, BSD-2-Clause
for Pygments 2.21.1 and Apache-2.0 OR BSD-2-Clause for packaging 26.4.
The Windows conditional dependency [colorama 0.4.6](https://github.com/tartley/colorama/blob/0.4.6/LICENSE.txt)
has BSD three-clause terms. The build range allows multiple uv_build versions.
[0.14.0](https://pypi.org/project/uv-build/0.14.0/) lists MIT OR Apache-2.0.
Verify the actual build resolution separately, including any bundled components.

Keep tools separately installed. For any future inclusion record the selected
licence branch, preserve upstream copyright, permission and disclaimer texts,
respect non-endorsement and carry applicable notices into distributions.
A lock entry is insufficient. In a trial review, a copied pytest helper labelled
as project code failed provenance and notice checks even with an MIT upstream.
Exclude it pending separate clearance. Apply the same check to generated bundles
and transitive dependencies. No automated licence enforcement exists here.

## Four manual traces on 2026-12-28

| Candidate | Decision and exact acknowledgment | What stays out |
| --- | --- | --- |
| Independently written rectangular area formula | `original-code` allows internal drafting. No third-party acknowledgment. Record author and derivation. | Public licensing, copied implementations and any claim of regulatory adequacy. |
| Accurate reproduction of [O. Reg. 325/26](https://www.ontario.ca/laws/regulation/r26325) alone | `ontario-law` conditional under the [King's Printer policy](https://www.ontario.ca/page/copyright-information). First published in 2026. Use “© King's Printer for Ontario, 2026.” and “This is not an official version.” The second sentence is our wording. Link only in this cycle. | Altered text, assumed rights to the incorporated NBC and unverified consolidation dates. Recheck first publication for each instrument. |
| Table from a purchased 2024 OESC | `csa` and `esa` hold. No approved acknowledgment exists. Identify CSA Group and ESA, edition and dated links only. | Quotation, transcription, interpolated or encoded tables, embeddings and query results. A receipt or citation cannot clear them. |
| Active and cleared Toronto permit cohort counts | `toronto-permits` conditional. Check resource-specific credit first. In its absence use “Contains information licensed under the Open Government Licence – Toronto.” Link the [licence](https://open.toronto.ca/open-data-licence/) wherever possible. | Raw rows, names, addresses, identifiers, narrative fields, identifying small cells, city marks and rebranding as CC BY. No real aggregate approved. |

The [active](https://open.toronto.ca/dataset/building-permits-active-permits/)
and [cleared](https://open.toronto.ca/dataset/building-permits-cleared-permits/)
pages point to the city licence. Only a future explicit local import may
resolve resources. Record separate vintages, access-time terms and any custom
attribution. Screen exclusions before use and test suppression including
reconstruction by differencing. Revert to synthetic data on uncertainty or
breach. The city licence terminates on noncompliance. It does not cover
ordinary [city web pages](https://www.toronto.ca/home/copyright-information/)
by default. [Mississauga](https://www.mississauga.ca/home/privacy-and-terms/)
has separate terms. Keep other municipal entry points as research links.
