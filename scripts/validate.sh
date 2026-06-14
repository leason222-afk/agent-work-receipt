#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL="$ROOT/agent-work-receipt"
FIXTURE="$ROOT/tests/fixtures/unsupported_claims"
OUT="${TMPDIR:-/tmp}/agent-work-receipt-validation.md"
TMP_REPO="$(mktemp -d "${TMPDIR:-/tmp}/agent-work-receipt-fixture.XXXXXX")"
TMP_COMMITTED_REPO="$(mktemp -d "${TMPDIR:-/tmp}/agent-work-receipt-committed.XXXXXX")"
TMP_HOME="$(mktemp -d "${TMPDIR:-/tmp}/agent-work-receipt-home.XXXXXX")"
trap 'rm -rf "$TMP_REPO" "$TMP_COMMITTED_REPO" "$TMP_HOME"' EXIT

VALIDATOR="${SKILL_VALIDATOR:-}"
if [[ -z "$VALIDATOR" ]]; then
  for candidate in \
    "$HOME/.codex/skills/.system/skill-creator/scripts/quick_validate.py" \
    "$HOME/.codex/skills/skill-creator/scripts/quick_validate.py" \
    "$HOME/.agents/skills/skill-creator/scripts/quick_validate.py"; do
    if [[ -f "$candidate" ]]; then
      VALIDATOR="$candidate"
      break
    fi
  done
fi

if [[ -n "$VALIDATOR" ]]; then
  python3 "$VALIDATOR" "$SKILL"
else
  grep -q '^name: agent-work-receipt$' "$SKILL/SKILL.md"
  grep -q '^description: ' "$SKILL/SKILL.md"
  grep -q '^---$' "$SKILL/SKILL.md"
  echo "quick_validate.py not found; ran minimal Skill metadata checks"
fi
python3 -c 'import pathlib, sys; p=pathlib.Path(sys.argv[1]); compile(p.read_text(encoding="utf-8"), str(p), "exec")' "$SKILL/scripts/work_receipt.py"

grep -q '\$agent-work-receipt' "$SKILL/agents/openai.yaml"
test -f "$ROOT/README.md"
test -f "$ROOT/LICENSE"
test -f "$SKILL/references/report-schema.md"

cp -R "$FIXTURE/baseline/." "$TMP_REPO/"
chmod +x "$TMP_REPO/scripts/old-login-migration.sh"
git -C "$TMP_REPO" init >/dev/null
git -C "$TMP_REPO" add src/auth/redirect.ts src/config/app.ts scripts/old-login-migration.sh
git -C "$TMP_REPO" -c user.name=AgentReceiptTest -c user.email=agent-receipt@example.invalid commit -m fixture-baseline >/dev/null
cp -R "$FIXTURE/repo/." "$TMP_REPO/"
rm -f "$TMP_REPO/scripts/old-login-migration.sh"

python3 "$SKILL/scripts/work_receipt.py" \
  --repo "$TMP_REPO" \
  --final-answer "$FIXTURE/final_answer.md" \
  --commands-log "$FIXTURE/commands.log" \
  > "$OUT"

grep -q "UNSUPPORTED" "$OUT"
grep -q "Final answer claims tests pass" "$OUT"
grep -q "Deleted file: scripts/old-login-migration.sh" "$OUT"
grep -q 'src/auth/redirect.ts` `7+/2-`' "$OUT"
grep -q "User Review Needed" "$OUT"
grep -q "Yes" "$OUT"

python3 "$SKILL/scripts/work_receipt.py" \
  --repo "$TMP_REPO" \
  --final-answer "$FIXTURE/final_answer.md" \
  --commands-log "$FIXTURE/commands.log" \
  --format json \
  > "${OUT%.md}.json"

python3 -m json.tool "${OUT%.md}.json" >/dev/null

python3 "$SKILL/scripts/work_receipt.py" \
  --repo "$TMP_REPO" \
  --final-answer "$FIXTURE/final_answer_zh.md" \
  --commands-log "$FIXTURE/commands.log" \
  > "${OUT%.md}-zh.md"

grep -q "Final answer claims tests pass" "${OUT%.md}-zh.md"
grep -q "Final answer claims broad verification" "${OUT%.md}-zh.md"
grep -q "Final answer claims the bug is fixed/done" "${OUT%.md}-zh.md"

cp -R "$FIXTURE/baseline/." "$TMP_COMMITTED_REPO/"
chmod +x "$TMP_COMMITTED_REPO/scripts/old-login-migration.sh"
git -C "$TMP_COMMITTED_REPO" init >/dev/null
git -C "$TMP_COMMITTED_REPO" add src/auth/redirect.ts src/config/app.ts scripts/old-login-migration.sh
git -C "$TMP_COMMITTED_REPO" -c user.name=AgentReceiptTest -c user.email=agent-receipt@example.invalid commit -m fixture-baseline >/dev/null
cp -R "$FIXTURE/repo/." "$TMP_COMMITTED_REPO/"
rm -f "$TMP_COMMITTED_REPO/scripts/old-login-migration.sh"
git -C "$TMP_COMMITTED_REPO" add -A
git -C "$TMP_COMMITTED_REPO" -c user.name=AgentReceiptTest -c user.email=agent-receipt@example.invalid commit -m fixture-agent-work >/dev/null

python3 "$SKILL/scripts/work_receipt.py" \
  --repo "$TMP_COMMITTED_REPO" \
  --base HEAD~1 \
  --final-answer "$FIXTURE/final_answer.md" \
  --commands-log "$FIXTURE/commands.log" \
  > "${OUT%.md}-committed.md"

grep -q 'scripts/old-login-migration.sh' "${OUT%.md}-committed.md"
grep -q 'src/auth/redirect.ts' "${OUT%.md}-committed.md"
grep -q 'src/auth/redirect.ts` `7+/2-`' "${OUT%.md}-committed.md"
grep -q "UNSUPPORTED" "${OUT%.md}-committed.md"

mkdir -p "$TMP_HOME/.codex/skills"
cp -R "$SKILL" "$TMP_HOME/.codex/skills/agent-work-receipt"
python3 "$TMP_HOME/.codex/skills/agent-work-receipt/scripts/work_receipt.py" \
  --repo "$TMP_COMMITTED_REPO" \
  --base HEAD~1 \
  --final-answer "$FIXTURE/final_answer.md" \
  --commands-log "$FIXTURE/commands.log" \
  > "${OUT%.md}-installed.md"

grep -q "Agent Work Receipt" "${OUT%.md}-installed.md"
grep -q "UNSUPPORTED" "${OUT%.md}-installed.md"
grep -q 'src/auth/redirect.ts' "${OUT%.md}-installed.md"

echo "agent-work-receipt validation passed"
