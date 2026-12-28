---
name: lfg-cycle
description: Project-agnostic issue workflow for issue create, issue check, issue fix, lfg, or rev. Covers readiness, implementation, independent review, validation, fast-forward merge, branch preservation, and closure.
---

# LFG Cycle

Read repository and user-level agent instructions first. Keep this workflow project-agnostic; discover build, test, flash, run, and monitoring procedures from local skills, scripts, and docs.

## Commands

- `issue create`: create an agent-ready tracker issue from the discussion.
- `issue check <id>`: audit and objectively repair cold-start readiness.
- `issue fix <id>`: implement, verify, and commit on the topic branch; no merge or closure.
- `lfg <id>`: run readiness through closure.
- `rev [make|peer|resp]`: use the review protocol below. Bare `rev` runs `make` then fresh `peer` review of the current scoped diff.

Accept equivalent command spellings with or without a leading slash.

## Rules

- Use one durable tracker issue per scoped deliverable; large trackers may have independently executable children.
- Readiness requires a scope that fits one LFG cycle. Otherwise stop before implementation and report the required split.
- Prefer no PR. Open one only when repository policy or the operator explicitly requires it.
- Preserve a linear graph: branch from the configured base, commit normally, and merge with `--ff-only`. No squash, rebase, merge commits, or topic-branch deletion unless explicitly required. After merge, preserve local and remote topic refs at the completion commit.
- Require a fresh independent reviewer before merge. Self-review is not a substitute.
- Resolve every in-scope finding: fix agreed findings; disputes require concrete evidence and reviewer acceptance.
- Split out work only for a validated major derailment; create its agent-ready issue before proceeding.

## Issue Readiness

`issue create`: reconstruct the problem and solution, verify repository references, self-audit as a cold agent, and create the durable tracker issue—not merely draft prose. Report URL/ID and `READY`, `NEEDS WORK`, or `BLOCKED`.

Keep issues compact and self-contained. Combine related items and link shared procedures once. Preserve every explicit acceptance requirement.

1. **Problem and scope** — State the outcome, inclusions and exclusions.
2. **Evidence and context** — Source facts, label hypotheses and unknowns, and identify prior or conflicting work and the relevant base revision when available.
3. **Artifact references** — Give concrete paths and stable identifiers such as symbols, component IDs or drawing features. Add line anchors when helpful.
4. **Done criteria** — Define observable pass/fail conditions.
5. **Approach** — Order the implementation steps.
6. **Verification** — Specify exact checks and expected evidence. When acceptance depends on integration or actual use, include a bounded check through the relevant consumer or operating path with project tools. Identify any operational or user acceptance it cannot establish.
7. **Dependencies** — List prerequisites and dependencies.
8. **Regression surface** — Identify affected consumers, interfaces, shared components and prior fixes to recheck.

For `issue check <id>`, verify these items, references and planned checks against the current base. Repair only objectively inferable gaps. Stop for operator judgment on unresolved scope or acceptance decisions. Report `READY`, `NEEDS WORK` or `BLOCKED` and any gaps.

Resolve uncertain feasibility prerequisites with the cheapest check that could rule out the approach before expensive work: during readiness when practical, otherwise as a bounded first implementation probe. Reuse evidence that answers the question.

## Operator Verification

The agent owns verification by default. Exhaust available tools, fixtures, emulators, logs, screenshots, hardware, credentials, and reasonable-duration runs before involving the operator.

Use `Operator verification required: <reason>` only for a decisive check the agent cannot perform or would perform inefficiently: e.g. physical interaction, inaccessible hardware, or a long experiment, training job, soak, or scheduled observation better run by the operator.

First run and record the strongest practical smoke, shortened, simulated, or partial check. Provide the operator's exact full command/action, expected evidence, and pass/fail condition. Pending operator verification blocks merge and closure.

## `issue fix` Workflow

1. Read the issue and pass the readiness gate.
2. Create or switch to `<issue-id>-<short-kebab-scope>` from the configured base branch.
3. Implement only the scope. Root owns integration; delegate only disjoint work with explicit ownership.
4. Follow project skills/instructions for cheap iterative and focused pre-commit checks. Use project-enabled autofix; inspect and include intended edits.
5. Run practical additional issue-specific verification.
6. Commit in repository style; leave a clean tree containing only intended changes.
7. Report branch, commits, verification, and blockers. No merge or closure.

## Review Protocol

For `rev make`, assemble the compact packet below without opening a PR. Record exact commands or procedures, results and any pending checks with reasons.

`rev peer`: give the initial packet and prompt below to a fresh read-only reviewer.

`rev resp`: author validates every finding:

- `fixed`: agree, fix, verify, and commit;
- `disputed`: cite concrete file/line or command evidence;
- `derailment`: confirm it cannot be fixed correctly in scope, create an agent-ready issue, and stop scope expansion.

Return every response and updated packet to the same reviewer to check evidence, fixes, and delta. Author disputes are never self-resolving. Follow the prompt's follow-up rules until that reviewer returns `PASS` for the current behavior.

After three response rounds without `PASS`, stop and report an impasse for operator resolution. Never rotate reviewers to obtain a pass. Restart with a fresh reviewer only if the original is unavailable or implementation materially replaces the reviewed approach.

Reviewer prompt:

```text
Review this scoped diff as a blocking quality gate. Do not edit files.

Review the issue or scoped prompt, base and current branches, revision, implementation summary, diff, verification results, pending checks and operator-only validation.
Validate scope and done criteria. Check affected call sites, interfaces and adjacent behavior. Confirm verification covers the regression risk and exercised the intended cases.
For LFG, explicitly accept each deferred check only if project rules allow it and existing evidence demonstrates the changed behavior. Otherwise request the evidence before PASS.
Check that assertions and assumptions reflect the intended behavior; flag passing results obtained by weakening checks, excluding relevant cases, or removing required functionality.
Report major, minor and nit findings with concrete artifact references or verification evidence. Avoid generic praise and speculative follow-ups.
For a follow-up review, evaluate the author's responses and changed delta first. Reopen unchanged areas only when the response, delta, or concrete new evidence makes that necessary.
End with REVIEW STATUS: PASS or REVIEW STATUS: CHANGES REQUESTED.
```

## LFG Workflow

1. Fetch `origin` before starting or resuming work and before expensive runs. Stop unless the local base equals or can fast-forward to the fetched base. If the issue's topic exists, it must contain the fetched base. Pass readiness against the synchronized base and create new topics from it.
2. Follow `issue fix`. Verify changed behavior with focused checks, including a representative operating path when relevant. Confirm the intended cases ran. Resolve failures and inspect autofixes. Complete project merge checks and remaining done criteria before review by default.
3. Only during LFG, propose deferring expensive checks when project rules permit. Never defer the only proof of a changed requirement. Long runs may start early. Run `rev make` → `rev peer` → `rev resp`/follow-ups until `PASS`, verifying fixes before resubmission.
4. Finish deferred checks before merge. Failures, contrary evidence or changes after review block merge. Inspect autofixes, commit intended fixes, verify affected behavior and return the evidence and delta to the same reviewer within the original three-response limit.
5. Require a clean, scoped tree, `PASS` on the final diff, all required checks passed and no pending operator verification. Reuse evidence while inputs, configuration, assumptions and criteria remain applicable. Repeat only invalidated or project-required checks, honoring exact-commit requirements. Successful deferred checks alone require no further review or rerun.
6. After the final fetch, confirm the local base equals or can fast-forward to the fetched base. The topic must contain the fetched base and still point to the reviewed commit. Stop on any failure. Use the push output to confirm both refs reached the reviewed commit. Query the remote only if the result is unclear.

```bash
git fetch origin
git switch <base>
git merge --ff-only origin/<base>
git merge --ff-only <branch>
git push origin <base> <branch>
```

7. Comment with shipped summary, verification evidence, reviewer outcome, and merge SHA; close as completed. Close multi-phase trackers only at the final deliverable.
8. Before ending the cycle, follow any repository or issue instructions for a successor readiness check. Run `issue check <id>` and report the result without starting another implementation.

If merge, push, or tracker access is unavailable, leave the topic branch committed, issue open, and report exact remaining commands. Incomplete work, review, validation, or operator verification also keeps the issue open; comment with the precise reason.

## Stop Conditions

Stop rather than guess on contradictory issues, undocumented acceptance decisions, overwriting unrelated changes, unavailable independent review, review-round exhaustion without `PASS`, pending operator verification, impossible fast-forward merge, or out-of-scope derailments.
