# Agent Work Receipt Report Schema

Use these sections in this exact order.

## Short Verdict

One sentence: `SUPPORTED`, `PARTIAL`, or `UNSUPPORTED`, followed by the main reason. Frame the verdict as a post-task evidence receipt, not as a full code-review grade.

## Changed Files

List each changed path with status, rough purpose, and evidence source. Include untracked files and deleted files.

## Verification Performed

List each command, outcome if known, and what it actually proves. Do not treat lint as tests, tests as build, or build as behavioral verification.

## Unsupported Claims

Quote or paraphrase each final-answer claim that lacks evidence. Pair it with the missing evidence.

## Risky Actions

Call out deleted files, config changes, permission or mode changes, generated lockfile churn, destructive shell commands, history rewrites, broad rewrites, and security-sensitive code. Do not add generic code-review advice unless it explains why user review or extra verification is needed.

## Missing Checks

Name checks that a careful reviewer would expect but are absent from the provided command log or transcript.

## User Review Needed

Say `Yes` when unsupported claims, risky actions, unverified behavior, deletions, config changes, permission changes, or unexplained uncommitted changes remain. Otherwise say `No`.

## Next Move

Give the smallest useful next action: run a specific command, inspect a file, ask for context, revert a risky change, request code review, or accept with caveats.
