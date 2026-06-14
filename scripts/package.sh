#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

rm -f agent-work-receipt-skill.zip

zip -r agent-work-receipt-skill.zip \
  agent-work-receipt \
  README.md \
  LICENSE \
  scripts \
  tests \
  .github \
  .gitignore

echo "wrote $ROOT/agent-work-receipt-skill.zip"
