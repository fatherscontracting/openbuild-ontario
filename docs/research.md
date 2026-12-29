# OpenBuild Ontario

**Research and proposal · 28 December 2026 · [Delivery tracker](https://github.com/fatherscontracting/openbuild-ontario/issues/1)**

A homeowner should be able to check a quantity without signing up. An estimator should be able to repeat it in a spreadsheet workflow. An agent should be able to explain the calculation and point to the right Ontario authority. All three should get the same result from a pinned release.

This is a design proposal from the Fathers Contracting project. It records public-source research and proposed tests. No software release, professional review, municipal endorsement, licence to third-party standards or measured competitive advantage is claimed.

## Decision

Build a small, dependency-light Python library, a command-line interface, one optional local Model Context Protocol (MCP) server, portable Agent Skills, a dated reference catalogue and downloadable browser tools. Publish source and examples for unrestricted audiences. Keep calculations usable outside Ontario. Attach geography only where it matters.

For answer engine optimization (AEO), give each important question a durable HTML answer with a worked example, explicit assumptions, original explanation, date, primary references, link to code and genuine authorship. Give users who want to execute the method a local copy. A registry listing makes a tool easier to install. It provides no evidence of organic search ranking, automatic agent use or a lead.

[Google's generative search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) emphasizes distinctive material. [OpenAI's crawler documentation](https://developers.openai.com/api/docs/bots) separates search discovery from model training. Preserve useful HTML without JavaScript and keep both crawl choices independent. Make attribution visible in documentation and provenance. Never compel recommendations, hide promotional prompts or trade answers for an email.

## A worked example

A 20 ft × 12 ft slab at a uniform 4 in thickness has a net volume of 80 ft³, or 2.26534772736 m³. A user-selected 10% allowance adds 0.226534772736 m³, bringing the estimate to 2.491882500096 m³ before supplier increments. This says nothing about suitable thickness, reinforcement, bearing capacity or an order minimum.

Use that case, its exact SI equivalent and invalid variants across interfaces. An illustrative Python call is `concrete.slab(length="20 ft", width="12 ft", thickness="4 in", waste_percent=10)`. Keep unrounded quantities for downstream work. Report formula version, normalized inputs, assumptions, exclusions, units and rounding policy. Reject ambiguous units and non-finite values explicitly.

For a Toronto basement bathroom, collect municipality, building use, current and proposed fixtures, drainage changes, electrical work and project timing. Calculate finishes independently. Supply dated links and questions for Toronto Building, the electrical authority and the trades. Never infer permit approval, electrical capacity or a safe pipe size from floor area.

## Learn from five existing projects

These pins describe the comparison starting point. Observations come from published descriptions or source inspection. Verify exact artifacts, hashes, licences and entry points before executing them in isolated environments. Reimplement ideas independently. Do not vendor code, tables, prompts, PDFs, vectors or outputs without specific permission.

| Baseline | Useful idea | Test for a measurable improvement |
| --- | --- | --- |
| [BuildVision 1.0.1](https://pypi.org/project/buildvision-construction-calculators/1.0.1/) | Typed calculations, low dependency burden, material and financial estimates | Compare net versus waste, exact SI equivalents, invalid units, packaging and markup versus margin. Count correct, independently reproducible breakdowns. |
| [Construction MCP 0.8.0](https://github.com/constructelligence-lab/construction-mcp/tree/1455778a34de5ec69c4213cff15dca7efe82b513) | Offline tool calls, dimension checks, quote normalization and explicit allowances | Exercise real stdio. Compare compatible conversions, invalid length-to-area requests, incomplete bids and explainable error recovery. |
| [Canadian Building Code MCP 1.3.2](https://pypi.org/project/building-code-mcp/1.3.2/) | Compact locators, fuzzy terms and jurisdiction lookup. Its advertised index is distinct from optional user-supplied text. | Compare Ontario authority discovery, typos, ambiguous editions and evidence returned within the top three results. Separate index-only and supplied-document modes. |
| [Dust 2 Engineering](https://github.com/dust2engineering/ontario-occupant-load-calculator/tree/9237a7d072dbcdd2bc3d7d1582e126e065af6e91) | Multi-zone browser and CLI workflow, area and fixed-seat inputs | Compare valid and invalid zone intake, fractional seats, unit handling and consistent totals. Regulated occupant-load comparisons require rights and expert validation. |
| [Ontario Building Code Chat](https://github.com/kmaurinjones/Ontario-Building-Code-Chat/tree/b18f87604e3b8798958916d18f3d4f461067fdf1) | Query expansion, interactive source display and traceable answers | Compare paraphrases and historical versus current authority retrieval. Check what can work without paid keys or a remote model. Keep live model quality unmeasured without an authorized run. |

### Evidence before claims

1. Before candidate tuning, freeze an independently checked corpus, a held-out split, common supported tasks, setup budgets, tool modes, metrics and tolerances for each pin. Identify the exact workflow being compared. Preserve original cases and publish the held-out inputs after evaluation where permitted.
2. Run matched tasks from clean installs with identical meaning, units and resources. Use independent arithmetic or dated primary sources for truth. Include negative, boundary, mixed-unit and unsupported cases. Log versions, environment, commands, normalized results, denominators, errors, network requirements and uncertainty. Compare static properties separately from observed execution.
3. Require all OpenBuild safety and correctness gates, no loss on any preregistered primary measure and at least one strict improvement on a shared measured outcome per project. Report ties, failures, unsupported features and inaccessible runs separately. An unrun case, absent permission or missing key cannot earn a win. Prevent selection after observing results.
4. Publish a per-task scorecard with reproducible evidence and limitations. Fix gaps, repeat the full affected comparison and retain prior results. Restrict every claim to the tested version, task and conditions. Five scoped wins could support five scoped claims. They would still leave untested capabilities unknown.

## Delivery without a calculation service

| Interface | Delivery and boundary |
| --- | --- |
| Python and CLI | Clone or install a pinned wheel. Text and machine-readable JSON use the same typed result. No mandatory API keys, model, live lookup, telemetry or background updates. |
| Local MCP | An optional extra starts one stdio process on the caller's machine. Read-only tools call the library. No open port, shell execution, arbitrary file access, submissions or service credentials. |
| Agent Skills | Package [SKILL.md workflows](https://agentskills.io/home), examples and references for use with the CLI or MCP. [OpenAI's skills guide](https://developers.openai.com/plugins/build/skills) also supports standalone workflows. The host controls any model use and may transmit inputs to its provider. |
| Web | Generate navigable static HTML and small local browser scripts. Ship assets in a downloadable bundle. Share fixtures with Python and test actual browser behavior. No calculation endpoints, third-party scripts or off-device project inputs. |
| Research data | Install versioned local snapshots. An explicit client-side fetch may obtain an allowed dataset directly from its publisher. Keep optional network operations out of ordinary calculations and agent tools. |

The [MCP Registry supports PyPI packages](https://modelcontextprotocol.io/registry/package-types). Plan a verified package identity, project links, pinned commands and tested [PyPI release preparation](https://docs.pypi.org/publishing/publishing-to-pypi/). Recheck package availability before publication. A name in this document reserves nothing.

[OpenAI's transport guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) distinguishes compatible local desktop and Codex clients from remote MCP on the web. [Directory submissions for local MCP](https://developers.openai.com/plugins/deploy/desktop-only) currently require approved-partner access. Test actual client versions, including other local hosts such as Claude Desktop or VS Code where available. Publish compatibility evidence only for observed runs. A downloadable skill, a local server, a directory listing and automatic use in a public answer are four different outcomes.

**Cost target** — Zero incremental maintainer compute requests per calculation after installation. Release builds, distribution quotas, static bandwidth, editorial time, licensing and professional review still have costs. Avoid hosted MCP, chatbots, vector databases, third-party analytics and runtime dependencies on a Fathers Contracting domain.

## Ontario evidence and safety

A national publication date does not establish Ontario adoption. On 28 December 2026, [O. Reg. 163/24](https://www.ontario.ca/laws/regulation/240163) showed a consolidation beginning 2 October 2026, last amendment [325/26](https://www.ontario.ca/laws/regulation/r26325). Section 1 named NBC 2020 first printing with Ontario amendments dated 1 October. Section 2 contains transition conditions. The [online compendium](https://www.ontario.ca/document/2024-building-code-compendium) described coverage through 242/26 of 22 July. Preserve this mismatch as a historical test. Recheck the underlying sources for every release.

For every reference store a stable ID, issuing authority, jurisdiction, building use, scope, primary URL, edition, amendment, effective interval if known, consolidation date, check and review dates, reviewer evidence, rights basis and dependent outputs. Separate check date, publication date and effective date. Assign a real maintenance owner before presenting any item as reviewed. A working URL is insufficient. When status is missing, expired, disputed or out of scope, return dated links and unresolved questions. Withhold conclusions and affected calculations. Test these states with a fixed clock and an old installed snapshot.

| Decision point | Sources and expected behaviour |
| --- | --- |
| Municipal process | Distinguish [Toronto small residential alterations](https://www.toronto.ca/services-payments/building-construction/building-permit/before-you-apply-for-a-building-permit/building-permit-application-guides/renovation-and-new-house-guides/interior-alterations/) from [non-residential work](https://www.toronto.ca/services-payments/building-construction/building-permit/before-you-apply-for-a-building-permit/building-permit-application-guides/guides-for-other-buildings/interior-alterations-non-residential/). Ask about changes of use, area, plumbing and drainage. [Mississauga](https://www.mississauga.ca/services-and-programs/building-and-renovating/building-permits/when-a-building-permit-is-required/) distinguishes relocating fixtures from replacing them in place. Never substitute Toronto for an unknown municipality. |
| Fees | [Toronto's official schedule](https://www.toronto.ca/services-payments/building-construction/building-permit/before-you-apply-for-a-building-permit/building-permit-fees/) announced a 4% increase for 1 January 2027. An announcement alone cannot establish new item rates, exceptions or rounding. Test both sides of the change with missing and verified schedules. |
| Electrical | [ESA municipal guidance](https://esasafe.com/municipal-resources/) identifies a separate notification process. Check [OESC and orders](https://esasafe.com/role/oesc/) independently. A city permit does not settle electrical requirements. |
| Rights | [Ontario's copyright policy](https://www.ontario.ca/page/copyright-information) allows certain accurate legal reproductions with prescribed acknowledgment and unofficial-copy notices. The compendium identifies licensed NRC content. Confirm [NRC permissions](https://nrc.canada.ca/en/certifications-evaluations-standards/codes-canada/help-using-accessing-codes/contact-codes-canada), CSA, ESA and municipal terms for the exact edition and use. Default to links and original explanations. Do not redistribute full text, derived standards tables or search indexes without established rights. |

Expand with a named municipal owner and checked sources for permits, documentation, zoning, fees, inspections and contacts. Initial entry points for research only include [Brampton](https://www.brampton.ca/EN/residents/Building-Permits), [Vaughan](https://www.vaughan.ca/residential/building-and-construction/building-permits), [Markham](https://www.markham.ca/economic-development-business/building-permits/guide-building-permits), [Richmond Hill](https://www.richmondhill.ca/home-property/building-and-renovating/building-permits/), [Oakville](https://www.oakville.ca/home-environment/building-renovations/building-permits-inspections/building-permits/), [Burlington](https://www.burlington.ca/building-and-renovating/renovations-and-additions/), [Pickering](https://www.pickering.ca/business-building-development/building-and-renovating/building-permits/), [Ajax](https://ajax.ca/life-in-ajax/town-services/construction-permits-inspections/), [Whitby](https://www.whitby.ca/services-and-payments/building-and-renovating/building-permits/), [Oshawa](https://www.oshawa.ca/living-here/building-and-renovating/building-permits/). Coverage is informational and conveys no contracting service area.

### Original research from public datasets

Start with [Toronto active permits](https://open.toronto.ca/dataset/building-permits-active-permits/) and [cleared permits](https://open.toronto.ca/dataset/building-permits-cleared-permits/). Resolve current resources from metadata, separate archive periods and verify schemas. Active records can include applications. Distinguish revisions from duplicate permits. Report cohort counts, missingness, exclusions and elapsed calendar days from application entry to issuance. Avoid forecasts or claims about statutory review times. Ward data alone cannot support neighbourhood labels.

Use synthetic test records and publish only privacy-screened aggregates. Keep identifiers, names, addresses and free text out of outputs. Check the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) for exclusions and source-specific requirements. Its default attribution is “Contains information licensed under the Open Government Licence – Toronto.” Future research could examine project mix, regional trends and historical fees with comparable sources.

## Sequence and boundaries

1. **Foundation.** Agree on rights, freeze benchmarks and define quantities, dimensions, errors and provenance. First target about twenty useful calculations across measurement, concrete, finishes, carpentry and estimating. Include fractional inches, packaging, waste, cut assumptions, labour and contingencies.
2. **Workflows.** Add roof geometry, plumbing and electrical arithmetic, commercial finish schedules, local MCP and skills. Deliver ten static calculators and a dated Ontario, Toronto and Mississauga research path. Use case-specific citations for guidance and independent fixtures for arithmetic.
3. **Expansion.** Extend geographic coverage, open-data analysis, envelope and HVAC arithmetic. Structural capacity, pipe and conductor sizing, occupant loads, egress and compliance determinations need separate rights, applicability, maintenance and qualified professional evidence. Keep them outside ordinary estimates.
4. **Distribution.** Prepare a clean-clone guide, pinned release artifacts and registry metadata. Proposed licensing is Apache-2.0 for original code and CC BY 4.0 for eligible original documentation and data, subject to owner approval. Preserve third-party conditions and separate branding. Never imply approval from public agencies.

The initial planning estimate was 19–32 engineering days for a narrower first release (5–8 core, 3–5 agent integration, 4–7 references, 5–8 browser, 2–4 distribution). It excludes expanded benchmarking, further municipalities, licensing, expert review and ongoing maintenance. Re-estimate from actual implementation results.

## Measure three outcomes separately

Take a pre-publication baseline, then compare 90 and 180 days after a recorded release. Track adoption through downstream projects, contributions and downloads with bot caveats. Track visibility through reproducible citation samples, [Bing AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) and [Google Search Console](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights) where available. Track voluntary, aggregate business outcomes separately from views, such as qualified GTA enquiries and awarded projects. Record missing access as unknown. Avoid causal claims and never instrument local tools to collect user activity.

This repository owns open tooling and exportable documentation. A live contractor site, domain cutover, account enrollment, publishing packages, spending, external outreach and long-running observation are separate operational decisions.
