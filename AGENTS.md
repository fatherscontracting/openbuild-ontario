# OpenBuild Ontario

Use the repository [LFG cycle](.agents/skills/lfg-cycle/SKILL.md) for issue work. [Tracker #1](https://github.com/orlyprofili/openbuild-ontario/issues/1) coordinates the work. Run one child per LFG cycle.

## Tracker handoff

After closing a completed child **#2 through #33**, run the skill’s `issue check <next>` before ending the cycle. Follow the delivery order in #1, currently #2 → #3 → … → #34. The next issue is the next open child in that order. For example, #2 normally checks #3 and #33 checks #34. **#34 is terminal**. Do not wrap to #1, pick an unrelated issue, or start implementation. This order assigns checks and leaves independent work unblocked.

1. **Confirm the shipped state.** Verify the reviewed commit reached both remote refs. Fetch origin, switch to main with a clean worktree, fast-forward only and verify `git rev-parse HEAD` equals `git rev-parse origin/main` and `git status --porcelain` is empty. Record the shipped SHA and the synchronized base SHA if different. Never overwrite local work.
2. **Resolve the successor.** Read the live tracker, successor body, comments, state and native blockers. Skip completed children and record why. If the intended successor is blocked, check it anyway. If no later child remains, record that outcome. Resolve contradictory ordering or cancellation explicitly before changing scope.
3. **Run the full readiness check.** Compare all eight skill criteria to the synchronized tree and the work just shipped. Check continued relevance, overlap with completed work, prerequisites, one-cycle scope, actual paths, symbols, links and line anchors. Distinguish planned files from existing ones. Check tool versions, flags, extras, fixtures, consumer checks, expected results and regression coverage. Use cheap read-only probes where possible. Preserve historical evidence pins.
4. **Repair and verify.** Re-read the issue before editing. Apply objectively supported repairs directly to the successor body, retaining acceptance criteria, review gates, contributor edits and its own handoff. Re-read the result and verify changed references and commands. Never relax a test to obtain readiness. Leave uncertain product choices, superseded scope or dependency conflicts explicit for resolution.
5. **Leave a durable result.** Record the checked main SHA, evidence, repairs or no-change finding, and any remaining action on the successor. Use `READY` only for immediately executable work, `BLOCKED` for unmet prerequisites and `NEEDS WORK` for unresolved scope or evidence. Update existing check evidence on a retry. Report both issue links and the result. If access, sync or edits fail, report the incomplete handoff and exact retry step separately from the shipped work. Finish clean on synchronized main.

A handoff is a readiness check only. It does not authorize another implementation, merge, publication or closure. Recheck readiness at the start of each LFG cycle, particularly if main or the issue has changed.
