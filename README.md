# Agent Work Receipt

Agent Work Receipt is a Codex Skill that creates a clear, evidence-based receipt after an AI coding agent says a task is finished.

It answers a simple question:

> What did the agent actually do, what evidence proves it, and what still needs review?

This is useful when an agent says things like "fixed", "verified", "all tests pass", or "safe to remove" and you want to check whether those claims are backed by git changes, command logs, and real verification.

## What It Produces

The Skill produces a structured report with these sections:

- Short Verdict
- Changed Files
- Verification Performed
- Unsupported Claims
- Risky Actions
- Missing Checks
- User Review Needed
- Next Move

Example:

```markdown
## Short Verdict

UNSUPPORTED: the final answer claims all tests pass, but only lint was run.

## Verification Performed

- `npm run lint (exit 0)`: lint passed. This does not prove tests, build, or runtime behavior.

## Unsupported Claims

- "All tests pass" is not supported because no test command was recorded.
```

## Why This Exists

AI coding agents often move quickly, and their final answer can sound more certain than the evidence allows. A diff shows what changed, but it does not prove the work was tested. A lint command proves lint, but not that tests passed. A deleted file may be fine, but only if there is evidence that it was unused or intentionally removed.

Agent Work Receipt gives reviewers a small accountability layer:

- It lists changed files.
- It explains roughly what each file change means.
- It records which checks actually ran.
- It flags claims that are stronger than the evidence.
- It calls out risky actions such as deleted files, config changes, lockfile churn, permission changes, and destructive commands.
- It tells you whether user or human reviewer attention is still needed.

## What It Is Not

This is not a replacement for code review.

Code review asks: "Is this implementation good?"

Agent Work Receipt asks: "Can we trust the agent's story about what it did?"

It complements tools such as GitHub Copilot code review, CodeRabbit, Qodo, Sourcery, and human review. Use the receipt first to check evidence; use code review next to inspect design, correctness, maintainability, and security in depth.

## Install

Copy the Skill directory into your Codex skills folder:

```bash
cp -R agent-work-receipt ~/.codex/skills/
```

Then invoke it in Codex:

```text
Use $agent-work-receipt to create a post-task evidence receipt for this completed coding task.
```

## Basic Usage

The easiest way is to ask Codex to use the Skill after an agent finishes work:

```text
Use $agent-work-receipt to audit the final answer, changed files, and verification commands from this task.
```

For deterministic local evidence gathering, use the included Python helper:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --final-answer /path/to/final_answer.md \
  --commands-log /path/to/commands.log
```

The script uses only the Python standard library plus `git`.

## Common Workflows

### Uncommitted Agent Work

If the agent changed files in the working tree but did not commit them:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --final-answer final_answer.md \
  --commands-log commands.log
```

The default base is `HEAD`, which is usually right for uncommitted work.

### Committed Branch Or Pull Request

If the agent committed changes on a branch, compare against the target branch:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --base origin/main \
  --final-answer final_answer.md \
  --commands-log commands.log
```

This includes committed branch changes as well as any remaining working-tree changes.

### JSON Output

For automation:

```bash
python3 agent-work-receipt/scripts/work_receipt.py \
  --repo /path/to/repo \
  --final-answer final_answer.md \
  --commands-log commands.log \
  --format json
```

## What Counts As Evidence

| Claim | Evidence needed |
| --- | --- |
| "All tests pass" | A successful test command and its scope |
| "Build passes" | A successful build or typecheck command |
| "Lint passes" | A successful lint command |
| "Bug fixed" | Relevant test, reproduction, or manual behavior check |
| "Config is safe" | Runtime/build/startup evidence and intended environment |
| "File is obsolete" | Search, owner, dependency, product, or usage evidence |
| "No extra changes" | Clean or fully explained `git status` |

The Skill deliberately avoids treating one check as proof of another. Lint is not tests. Tests are not build. Build is not runtime behavior.

## Validation

Run:

```bash
bash scripts/validate.sh
```

The validation script checks:

- Skill metadata.
- Python syntax.
- English unsupported-claim detection.
- Chinese unsupported-claim detection.
- Uncommitted working-tree receipts.
- Committed branch receipts with `--base`.
- JSON output.
- A simulated fresh install into a temporary `$HOME/.codex/skills/agent-work-receipt` directory.

It uses the official Codex Skill validator when available. If the validator is not installed, it falls back to minimal metadata checks so the repository can still validate in GitHub Actions.

## Package

Run:

```bash
bash scripts/package.sh
```

This writes `agent-work-receipt-skill.zip` with:

- the Skill directory
- README
- MIT license
- validation and packaging scripts
- fixtures
- GitHub Actions workflow

## Repository Layout

```text
agent-work-receipt/
  SKILL.md
  agents/openai.yaml
  references/report-schema.md
  scripts/work_receipt.py
.github/workflows/validate.yml
scripts/package.sh
scripts/validate.sh
tests/fixtures/
LICENSE
README.md
```

## Limitations

- The script can only inspect git evidence that exists locally.
- It does not know which commands were run unless you provide a command log or transcript.
- It does not prove code correctness; it checks whether completion claims are supported.
- It uses heuristics for risky files and unsupported claims. Human review is still needed for high-risk changes.

## Release Checklist

Before publishing a release:

- Run `bash scripts/validate.sh`.
- Run `bash scripts/package.sh`.
- Inspect `unzip -l agent-work-receipt-skill.zip`.
- Push to GitHub and confirm the `Validate Agent Work Receipt` workflow passes.
- Clone the repository into a fresh temporary directory and run `bash scripts/validate.sh`.
- Install `agent-work-receipt/` into `~/.codex/skills/` and use `$agent-work-receipt` on a real completed coding task.

## License

MIT. See [LICENSE](LICENSE).
