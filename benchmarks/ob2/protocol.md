# ob-2 · Observed execution failures

Applies prospectively to OpenBuild and all five peers before any ob-2
evaluation, regardless of result. Keep [ob-1](../protocol.md), its exact
[manifest](../manifest.json), scorer and reports intact. Inherit every
case, split, mapping, tolerance, primary, hold, prerequisite, denominator,
budget, win condition and evidence rule. This amendment changes how we
admit and record **observed failures of a shared operation**. Use the
[ob-2 scorer](score.py) for every new comparison. Never mix revisions.

## Why change

In [#27](../buildvision/README.md), code inspection predicted an escaping
arithmetic exception on an undefined margin. No such invocation or process
crash was observed. We already knew the outcomes of six development cases,
including acceptance of an unsupported unit system. We had no reserved
measurements and did no reserved tuning. Retain that blocked report (0/8).
The same inputs and pin allow a transparent comparison under the new rule.
This is a known, public test set. Report only results for those versions,
tasks and conditions. Any claim about unseen tasks needs new evidence.

## Decision before evaluation

1. Require a supported operation with equivalent semantics and a matched,
   admissible invocation of the interface, including specified negative
   probes. Verify this from contracts, source and development calls. A
   correct answer or graceful rejection is a performance question. A source
   prediction alone cannot earn or lose points.
2. Record returned answers and explicit validation rejections as before.
   A documented validation exception can be a rejection if the observed
   exception identifies the cause. Map only what the caller can observe.
3. An unexpected exception escaping **inside the subject** during the
   actual call, with direct evidence of its origin, is an execution
   failure. Score both status and details false for that side. Keep both
   observations and the pair. Never infer the intended rejection or a
   missing value. This applies equally to valid and invalid inputs. A
   candidate failure loses even if both sides fail.
4. Block on uncertain attribution or missing evidence. This includes
   timeouts, bare process exits, missing tools, absent replies, budget or
   setup failures, unsupported modes, bad calls, adapter errors and
   environment faults. All existing rights and safety gates remain.
   Keep one attempt per side and case. Independent review must check the
   call, input mapping and trace against the pin before accepting a failure.
   An unsupported or ambiguous observation cannot become a win.

## Evidence and replay

Use the ob-1 report shape with revision `ob-2`. Keep the original fields
for blocked reports. A paired report adds `registration`, the SHA-256 of
these protocol bytes. The adjacent UTF-8 JSON evidence file has these keys.

* `run` records candidate, peer, registration, versions, command, clock,
  environment, gate evidence and limits. `setup` contains per-side setup
  seconds and artifact identities. Preserve other authorized diagnostics
  alongside the run. Use independent review for provenance and decisions.
* `events` maps every frozen ID to baseline and candidate records. Each
  includes the actual invocation (`request`), elapsed `seconds`, observed
  `values` and normalized `observation`. Retain the full mapped inputs in
  the latter. Link original evidence where authorized. For an execution
  failure use status `failure`, details `execution`, and values with the
  exact exception type and a nonempty trace of subject frames in call
  order (module, function and positive line number). Omit paths, source
  text and arbitrary messages. No trace means no failure credit.

For BuildVision and OpenBuild the worker captures only escaping Python
arithmetic exceptions whose frames from the public function through the
origin belong to that subject. All other unexpected exceptions block.
Keep the #27 mappings, including checking laminate coverage. Use exact
input units and retain unrounded readings. Run the separate 10% probe
during development. No change to any calculator. For other interfaces
require equally attributable runtime evidence under this same rule.
Until a peer adapter and its narrow trace policy are reviewed and frozen
before execution, no execution failure is admissible for either side of
that comparison. No guessing from a transport error.

Freeze clean code, adapters, environment, budgets, rights, tests and review
before unlocking the reserved split. Generate both splits again for the
actual run. Preserve every result. No tuning on reserved evidence without
fresh preregistration and new reserved cases. Use an independently recorded
digest to replay, e.g.

```sh
python -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```

The printed verdict is subject to independent evidence review. Report all
differing cells. Keep original blocked, tied, failed and adverse results.
