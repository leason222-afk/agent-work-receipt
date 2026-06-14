# Agent Work Receipt Skill

Agent Work Receipt is a Codex Skill for creating a post-task evidence receipt for completed AI coding work. It compares changed files, command evidence, risky actions, and the agent's final answer so reviewers can see what is supported and what still needs verification.

## Why It Exists

Existing verification workflows remind agents to run checks before claiming success. This Skill produces a structured after-the-fact receipt: what changed, what was actually verified, which claims are unsupported, and whether the user should review the work.

It complements code review tools such as GitHub Copilot code review, CodeRabbit, Qodo, and Sourcery. Those tools review code quality; Agent Work Receipt audits the accountability trail after an agent says the task is done.

## Positioning

Use this Skill when you want to know:

- Did the agent change what it says it changed?
- Did it actually run the tests, build, lint, or manual checks it claims?
- Are there deleted files, config edits, permissions changes, lockfile churn, or other risky actions?
- Does the final answer need to be corrected before the user trusts it?

Do not use it as a replacement for a human or automated code review. Use both when the work matters: receipt first to check evidence, review next to inspect code quality.

## Install

Copy the `agent-work-receipt/` directory into your Codex skills directory, for example:

```bash
cp -R agent-work-receipt ~/.codex/skills/
```

Then invoke it with:

```text
Use $agent-work-receipt to create a post-task evidence receipt for this completed coding task.
```

## Quick Smoke Test

From a repository checkout, run:

```bash
bash scripts/validate.sh
```

The validation script creates temporary git repositories for both uncommitted and committed-branch scenarios, then simulates installing the Skill into a temporary `$HOME/.codex/skills/agent-work-receipt` directory.

## Script Usage

The Skill includes a standard-library Python helper:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --final-answer /path/to/final_answer.md \
  --commands-log /path/to/commands.log
```

For a committed branch or pull request, compare against the branch point:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --base origin/main \
  --final-answer /path/to/final_answer.md \
  --commands-log /path/to/commands.log
```

The output uses these sections: Short Verdict, Changed Files, Verification Performed, Unsupported Claims, Risky Actions, Missing Checks, User Review Needed, and Next Move.

## Validate

Run:

```bash
bash scripts/validate.sh
```

The validation script checks Skill metadata, Python syntax, fixture behavior, and package metadata.

It also simulates a fresh user-level install into a temporary `$HOME/.codex/skills/agent-work-receipt` directory, then runs the bundled script from that installed path.

## Package

Run:

```bash
bash scripts/package.sh
```

This writes `agent-work-receipt-skill.zip` with the Skill, fixtures, validation script, GitHub Actions workflow, README, and license.

## Release Checklist

Before publishing a release:

- Run `bash scripts/validate.sh` locally.
- Run `bash scripts/package.sh` and inspect `unzip -l agent-work-receipt-skill.zip`.
- Push to GitHub and confirm the `Validate Agent Work Receipt` workflow passes.
- Clone the repository into a fresh temporary directory and run `bash scripts/validate.sh`.
- Create a tag or GitHub release after CI is green.
- Install the `agent-work-receipt/` directory into `~/.codex/skills/` and invoke `$agent-work-receipt` on a real completed coding task.

## Repository Layout

```text
agent-work-receipt/
  SKILL.md
  agents/openai.yaml
  references/report-schema.md
  scripts/work_receipt.py
.github/workflows/validate.yml
scripts/validate.sh
tests/fixtures/
```

## License

MIT
