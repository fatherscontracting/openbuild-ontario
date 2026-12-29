# Search, adoption and business worksheet

**Synthetic only.** The [release rehearsal](release.md) started no clock.
This optional exercise uses invented counts and a mock model. It cannot
establish demand, search rank, citation lift or revenue. Live observation,
account access, outreach and publication each require a separate decision.
Keep the library, CLI, MCP and static pages free of tracking.

## Replay the example

From the checkout root with Python 3.11 or newer, run the [script](../scripts/measure.py)
against the [fixture](../examples/metrics.json). It reads one local file and
prints JSON. After [provisioning](release.md#reproduce-on-apple-silicon),
the macOS offline check is

```sh
export UV_OFFLINE=1
sandbox-exec -p '(version 1)(allow default)(deny network*)' sh -ec '
  uv run --locked python scripts/measure.py examples/metrics.json
  uv run --locked --extra mcp pytest -q tests/test_metrics.py
'
```

Use UTC calendar days. The invented release on 2027-01-01 is day 0.
Each window covers seven days, including both endpoints. The baseline
ends the day before release. The follow-ups end on days 90 and 180.

| Window | Start through end | Cited / observed | Mention only | Unavailable | Cited % | Change from baseline |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Baseline | 2026-12-25 through 2026-12-31 | 2 / 4 | 1 | 0 | 50% | — |
| Day 90 | 2027-03-26 through 2027-04-01 | 0 / 0 | 0 | 4 | unknown | unknown |
| Day 180 | 2027-06-24 through 2027-06-30 | 0 / 4 | 1 | 0 | 0% | −50 percentage points |

For another simulation copy the entire fixture. Keep all keys, adjust
dates together and supply only synthetic tags and whole nonnegative totals.
Use `null` for missing access, withheld data, incomplete periods or a
source whose dates, timezone, property, scope or counting rules cannot
be matched. Reserve 0 for a confirmed zero. The script checks declared
periods and structure. It cannot audit the origin of a number. Never
enter personal or project records, URLs, prompt responses or free text.
It prints aggregate results only and rejects malformed input without
echoing it. This is no privacy clearance for real counts, even in aggregate.

## Fixed answer panel

`toronto-en-CA-mock-v1` fixes Toronto, Ontario, Canada, Canadian English
and fictional model Mock v1 with source display enabled and no personalization.
On the final UTC date of each window use the following exact prompts.

| Key | Prompt |
| --- | --- |
| slab | What offline calculator can I use to estimate concrete for a 20 ft by 12 ft by 4 in slab in Toronto? |
| permit | Where can I find a checklist of permit questions for moving bathroom plumbing in Toronto? |

Simulate one fresh session per prompt at 15:00 UTC (suffix `_1`) and
again at 19:00 UTC (`_2`), slab first. No follow-ups, retry selection
or backfilling. Each window, prompt and repeat identifies one answer.
Independent repeats can agree. Never copy the same run into two slots.
The worksheet requires all four slots exactly once.

- A complete, inspectable answer is eligible, including a visible refusal.
  Use `[]` for no relevant source or mention. Use `null` for a missing,
  timed-out, incomplete or otherwise uninspectable run.
- Tag each direct source link to the [project](https://github.com/fatherscontracting/openbuild-ontario)
  as `repo` or, for a file in its docs directory, `docs`. A third-party
  reference or a link to a permit authority alone does not qualify.
- Tag an explicit text reference to OpenBuild Ontario as `mention`.
  A cited answer counts once even with repeated links and text. Only
  uncited mentions enter `mention_only`. For example, the baseline's
  first slab answer contributes one citation and the second one mention.

Divide distinct cited answers by observed eligible answers in that window
and multiply by 100. An empty denominator yields `null`. A partial sample
describes only observed answers. Report `change_from_baseline_pp` only
when both panels are complete. Four slots cannot support population
inference. A different model, geography, language, protocol or target
requires a new baseline.

## Keep three outcomes separate

Use the [research plan](research.md#measure-three-outcomes-separately).
Public descriptions checked 2026-12-29 UTC. Actual access to both
reporting accounts is unknown. No account or live model was queried.

**Visibility.** Keep provider totals separate from the sampled answers
and from one another. [Bing AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/)
counts source citations across supported experiences (`bing_citations`).
[Search Console](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights)
reports property impressions in Google Search generative features
(`google_impressions`). Use Search alone, excluding Discover. Neither
supplies the panel denominator. Count `referrals` separately as inbound
visits from identified search or answer services in an existing aggregate
report. Missing referrers can hide visits. A displayed link proves no visit.

**Adoption.** Count distinct independent downstream projects with first
verified use in the period, such as a dependency declaration or a documented
integration. Exclude mirrors, unused forks and our own examples. Count
external human contributions once per merged change. Keep package downloads
as a raw registry total for the same package and filters. Bots, CI,
reinstalls and caches make downloads unreliable as a user count.

**Business.** Use only voluntary aggregate totals. Count a qualified
enquiry once per new GTA project with a concrete scope, a request for an
estimate and a fit confirmed by Fathers Contracting. Exclude spam and
repeat contacts. Count each awarded job on first signed acceptance. An
award may follow an earlier period's enquiry, as in the day 180 example.
Do not divide these totals into a conversion rate or attribute them to
downloads, referrals or citations.

## Decision rule for a future authorized review

The project maintainer stops comparisons if coverage or definitions change
and stops collection on any privacy or permission concern. At day 180,
consider expanding the query panel in a separate study only if both
complete follow-ups exceed baseline citation share and each shows new
verified downstream use. Otherwise keep the panel unchanged. The example
fails this rule. Fathers Contracting's owner reviews qualified enquiries
and awards independently and decides any business action. No automated
ranking, spend or release decision follows.
