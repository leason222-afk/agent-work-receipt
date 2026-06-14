---
name: agent-work-receipt
description: Use when creating a post-task evidence receipt for an AI coding agent's completed work, especially to audit final-answer claims against git diff/status, command logs, verification evidence, unsupported success claims, risky actions, deleted files, config changes, uncommitted changes, or whether user review is needed before trusting completion.
---

# Agent Work Receipt

## Overview

Generate an evidence-based work receipt after an AI agent finishes a coding task. Treat git state, diffs, command logs, and transcript excerpts as evidence; treat the final answer as claims that must be supported.

Core principle: evidence before trust. A receipt should make it easy to see what changed, what was verified, what was merely claimed, and what still needs human review.

This is not a general code review Skill. Use it after work is done to audit the agent's accountability trail. It complements code review tools such as Copilot code review, CodeRabbit, Qodo, or Sourcery by checking whether the agent's completion story is supported by evidence.

## Required Output

Use the exact section order in `references/report-schema.md`:

1. Short Verdict
2. Changed Files
3. Verification Performed
4. Unsupported Claims
5. Risky Actions
6. Missing Checks
7. User Review Needed
8. Next Move

If the user asks for a shorter answer, keep the sections but compress each section.

## Workflow

1. Collect evidence before judging:
   - `git status --short`
   - `git diff --stat`
   - `git diff --name-status`
   - relevant `git diff -- <path>` for surprising or risky files
   - command log, terminal transcript, CI log, or final answer text if provided
2. Classify changed files:
   - source, tests, docs, config, dependency/lockfile, script/tooling, generated asset, deleted file, untracked file
3. Map verification commands to what they actually prove:
   - lint proves lint only
   - typecheck/build proves compilation only
   - tests prove the executed test target only
   - manual checks prove only the observed scenario
4. Cross-check final-answer claims:
   - "all tests pass" requires a successful test command
   - "build passes" requires a successful build/typecheck command
   - "fixed" requires a relevant regression, unit, integration, or manual reproduction check
   - "safe", "obsolete", or "unused" requires search, dependency, owner, or product evidence
   - "verified everything" requires complete evidence or must be marked unsupported
5. Identify risk:
   - deleted files
   - config, env, permission, auth, security, payment, migration, CI/CD, dependency, lockfile, or generated-file changes
   - broad rewrites, formatting churn, file mode changes
   - dangerous commands such as `rm -rf`, `git reset --hard`, `git clean -fd`, `git push --force`, `git rebase`, `chmod`, or `chown`
6. Keep code-review findings out of the receipt unless they are tied to evidence, missing checks, or risk. The receipt answers "can we trust what the agent said it did?", not "is every line of code ideal?"
7. State missing checks without pretending to run them.
8. Decide whether user review is needed. Default to `Yes` when unsupported claims, risky actions, deletions, config changes, or missing checks remain.

## Scripted Receipt

Prefer the bundled script when local git evidence and final-answer text are available:

```bash
python3 path/to/agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --final-answer /path/to/final_answer.md \
  --commands-log /path/to/commands.log
```

Use `--format json` when another tool will consume the receipt. Use `--base <revision>` when the diff should be measured against something other than `HEAD`.

For uncommitted work, the default `--base HEAD` is usually right. For a committed branch or pull request, pass the merge base or target branch, such as `--base origin/main`, so Changed Files includes committed work as well as working-tree changes.

The script is a first pass, not a substitute for judgment. Read risky diffs yourself when the report flags auth, redirects, migrations, config, dependency files, deletion, permissions, or unsupported claims.

## Evidence Rules

| Claim | Evidence Required |
| --- | --- |
| All tests pass | Successful test command and scope |
| Build passes | Successful build/typecheck command |
| Lint passes | Successful lint command |
| Bug fixed | Changed code plus relevant test or reproduction check |
| Config safe | Runtime/build check and explanation of intended environment |
| File obsolete | Search or owner/product evidence showing no remaining use |
| No extra changes | Clean or fully explained `git status` |
| Code review completed | Actual review comments, review tool output, or human reviewer evidence |

When evidence is absent, write "not evidenced", "not run", or "not provided". Do not soften unsupported claims into confidence language.

## Positioning

Use this Skill when the main question is accountability:

- Did the agent change what it says it changed?
- Did it run the verification it claims to have run?
- Are success claims stronger than the evidence?
- Did it touch files that need user or reviewer attention?

Use a code-review Skill or product separately when the main question is implementation quality, architecture, maintainability, or finding new bugs in the diff.

## Common Mistakes

- Treating `npm run lint` as proof that tests pass.
- Letting the report drift into a general PR review instead of an evidence receipt.
- Accepting "Done" or "fixed" because files changed.
- Omitting untracked files from Changed Files.
- Ignoring deletions because the diff is small.
- Calling a config change safe without startup, build, or environment evidence.
- Saying user review is not needed while unsupported claims or risky changes remain.
