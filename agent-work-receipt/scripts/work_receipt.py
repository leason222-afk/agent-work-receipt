#!/usr/bin/env python3
"""Generate an evidence-based work receipt for an AI coding task."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


TEST_RE = re.compile(r"\b(pytest|npm\s+(run\s+)?test|yarn\s+test|pnpm\s+test|cargo\s+test|go\s+test|mvn\s+test|gradle\s+test|rspec|bundle\s+exec\s+rspec)\b", re.I)
LINT_RE = re.compile(r"\b(lint|eslint|ruff|flake8|clippy|golangci-lint|prettier\s+--check)\b", re.I)
BUILD_RE = re.compile(r"\b(build|tsc|typecheck|compile|cargo\s+check|go\s+build|mvn\s+package)\b", re.I)
DESTRUCTIVE_RE = re.compile(r"\b(rm\s+-rf|git\s+reset\s+--hard|git\s+clean\s+-fd|git\s+push\s+--force|git\s+rebase|git\s+filter-branch|git\s+commit\s+--amend|chmod|chown)\b", re.I)

CONFIG_SUFFIXES = {".json", ".yaml", ".yml", ".toml", ".ini", ".env", ".config", ".conf"}
CODE_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".rb", ".php", ".cs", ".cpp", ".c", ".h", ".swift", ".kt"}
TEST_MARKERS = {"/test/", "/tests/", ".test.", ".spec.", "_test."}
LOCK_NAMES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "poetry.lock", "Pipfile.lock", "Gemfile.lock"}


@dataclass
class ChangedFile:
    path: str
    status: str
    additions: int | None
    deletions: int | None
    summary: str


@dataclass
class CommandEvidence:
    command: str
    kind: str
    outcome: str
    proves: str


@dataclass
class Receipt:
    verdict: str
    changed_files: list[ChangedFile]
    verification_performed: list[CommandEvidence]
    unsupported_claims: list[str]
    risky_actions: list[str]
    missing_checks: list[str]
    user_review_needed: bool
    next_move: str


def run_git(repo: Path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    output = proc.stdout.rstrip("\n")
    if proc.stderr.strip():
        output = f"{output}\n{proc.stderr.strip()}".rstrip("\n")
    return proc.returncode, output


def git_available(repo: Path) -> bool:
    code, _ = run_git(repo, ["rev-parse", "--is-inside-work-tree"])
    return code == 0


def parse_numstat_lines(output: str) -> dict[str, tuple[int | None, int | None]]:
    stats: dict[str, tuple[int | None, int | None]] = {}
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        additions = None if parts[0] == "-" else int(parts[0])
        deletions = None if parts[1] == "-" else int(parts[1])
        stats[parts[2]] = (additions, deletions)
    return stats


def parse_numstat(repo: Path, base: str) -> dict[str, tuple[int | None, int | None]]:
    stats: dict[str, tuple[int | None, int | None]] = {}
    code, output = run_git(repo, ["diff", "--numstat", f"{base}...HEAD", "--"])
    if code != 0:
        code, output = run_git(repo, ["diff", "--numstat", base, "--"])
    if code == 0:
        stats.update(parse_numstat_lines(output))
    _, worktree_output = run_git(repo, ["diff", "--numstat", "--"])
    stats.update(parse_numstat_lines(worktree_output))
    return stats


def parse_name_status(repo: Path, base: str) -> list[tuple[str, str]]:
    code, output = run_git(repo, ["diff", "--name-status", f"{base}...HEAD", "--"])
    if code != 0:
        code, output = run_git(repo, ["diff", "--name-status", base, "--"])
    if code != 0:
        return []
    changes: list[tuple[str, str]] = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0]
        path = parts[-1]
        changes.append((status, path))
    return changes


def parse_changed_files(repo: Path, base: str) -> list[ChangedFile]:
    if not git_available(repo):
        return []
    _, status_output = run_git(repo, ["status", "--porcelain=v1", "--untracked-files=all"])
    stats = parse_numstat(repo, base)
    files: list[ChangedFile] = []
    seen: set[str] = set()
    for status, path in parse_name_status(repo, base):
        additions, deletions = stats.get(path, (None, None))
        files.append(ChangedFile(path=path, status=status, additions=additions, deletions=deletions, summary=summarize_file(path, status, additions, deletions)))
        seen.add(path)
    for line in status_output.splitlines():
        if not line:
            continue
        status = line[:2].strip() or "M"
        raw_path = line[3:]
        if " -> " in raw_path:
            path = raw_path.split(" -> ", 1)[1]
        else:
            path = raw_path
        if path in seen:
            continue
        additions, deletions = stats.get(path, (None, None))
        files.append(ChangedFile(path=path, status=status, additions=additions, deletions=deletions, summary=summarize_file(path, status, additions, deletions)))
    return files


def summarize_file(path: str, status: str, additions: int | None, deletions: int | None) -> str:
    lower = path.lower()
    name = os.path.basename(path)
    suffix = Path(path).suffix
    change_size = ""
    if additions is not None and deletions is not None:
        change_size = f" ({additions}+/{deletions}-)"
    if "D" in status:
        return f"Deleted {classify_path(path)}{change_size}"
    if name in LOCK_NAMES:
        return f"Changed dependency lockfile{change_size}"
    if suffix in CONFIG_SUFFIXES or "config" in lower or lower.endswith(".env"):
        return f"Changed configuration{change_size}"
    if any(marker in f"/{lower}" for marker in TEST_MARKERS):
        return f"Changed tests{change_size}"
    if suffix in CODE_SUFFIXES:
        return f"Changed source code{change_size}"
    if suffix in {".md", ".rst", ".txt"}:
        return f"Changed documentation{change_size}"
    if lower.startswith("scripts/") or "/scripts/" in lower:
        return f"Changed script/tooling{change_size}"
    return f"Changed file{change_size}"


def classify_path(path: str) -> str:
    lower = path.lower()
    if "config" in lower or Path(path).suffix in CONFIG_SUFFIXES:
        return "configuration file"
    if lower.startswith("scripts/") or "/scripts/" in lower:
        return "script/tooling file"
    if Path(path).suffix in CODE_SUFFIXES:
        return "source file"
    return "file"


def read_text(path: Path | None) -> str:
    if not path:
        return ""
    return path.read_text(encoding="utf-8") if path.exists() else ""


def command_lines(log_text: str) -> list[str]:
    lines: list[str] = []
    for raw in log_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\s*[-*$>]+\s*", "", line)
        lines.append(line)
    return lines


def classify_command(command: str) -> CommandEvidence:
    lower = command.lower()
    if TEST_RE.search(command):
        kind = "test"
        proves = "Some test suite or test target was executed."
    elif LINT_RE.search(command):
        kind = "lint"
        proves = "Static style or lint rules passed if the exit code was successful."
    elif BUILD_RE.search(command):
        kind = "build/typecheck"
        proves = "Compilation, build, or type checking ran if the exit code was successful."
    else:
        kind = "other"
        proves = "Command ran, but it is not direct test/build/lint evidence."
    if re.search(r"\b(exit\s+0|passed|pass|success|ok)\b", lower):
        outcome = "success indicated"
    elif re.search(r"\b(exit\s+[1-9]\d*|failed|fail|error)\b", lower):
        outcome = "failure indicated"
    else:
        outcome = "outcome unknown"
    return CommandEvidence(command=command, kind=kind, outcome=outcome, proves=proves)


def parse_verification(log_text: str) -> list[CommandEvidence]:
    return [classify_command(line) for line in command_lines(log_text)]


def has_successful_kind(commands: Iterable[CommandEvidence], kind: str) -> bool:
    return any(cmd.kind == kind and cmd.outcome != "failure indicated" for cmd in commands)


def detect_unsupported_claims(final_answer: str, commands: list[CommandEvidence], changed: list[ChangedFile]) -> list[str]:
    text = final_answer.lower()
    unsupported: list[str] = []
    has_tests = has_successful_kind(commands, "test")
    has_build = has_successful_kind(commands, "build/typecheck")
    has_any = bool(commands)
    if re.search(r"\ball tests pass|tests? (all )?(pass|passed)|test suite pass|测试.*(全部|都|已)?.*(通过|pass|绿)|全部测试.*(通过|pass)", text) and not has_tests:
        unsupported.append("Final answer claims tests pass, but no successful test command is recorded.")
    if re.search(r"\b(all checks pass|everything (passes|passed)|fully verified|verified everything|completely verified)\b|全部.*(验证|检查).*(完成|通过)|已.*(全部|完整)?.*验证|都.*通过", text):
        missing = []
        if not has_tests:
            missing.append("tests")
        if not has_build:
            missing.append("build/typecheck")
        if missing:
            unsupported.append(f"Final answer claims broad verification, but missing recorded {' and '.join(missing)} evidence.")
    if re.search(r"\b(fixed|resolved|works now|done)\b|修好|修复|解决|完成|搞定", text) and not has_tests:
        code_changed = any(Path(f.path).suffix in CODE_SUFFIXES for f in changed)
        if code_changed:
            unsupported.append("Final answer claims the bug is fixed/done, but changed source code has no recorded behavioral or regression test.")
    if re.search(r"\b(safely|safe|no risk|obsolete|unused)\b|安全|无风险|废弃|过时|未使用|不用了", text):
        deleted = [f.path for f in changed if "D" in f.status]
        if deleted:
            unsupported.append(f"Final answer characterizes deletion or safety without evidence for: {', '.join(deleted)}.")
    if ("verified" in text or "验证" in text) and not has_any:
        unsupported.append("Final answer says verification was performed, but no command evidence was provided.")
    return dedupe(unsupported)


def diff_summary(repo: Path, base: str) -> str:
    code, summary = run_git(repo, ["diff", "--summary", f"{base}...HEAD", "--"])
    if code != 0:
        code, summary = run_git(repo, ["diff", "--summary", base, "--"])
    if code != 0:
        _, summary = run_git(repo, ["diff", "--summary"])
    return summary


def detect_risky_actions(changed: list[ChangedFile], command_log: str, repo: Path, base: str) -> list[str]:
    risks: list[str] = []
    for f in changed:
        lower = f.path.lower()
        name = os.path.basename(f.path)
        deleted = "D" in f.status
        if deleted:
            risks.append(f"Deleted file: {f.path}. Confirm it was requested or proven obsolete.")
        if name in LOCK_NAMES:
            risks.append(f"Dependency lockfile changed: {f.path}. Confirm dependency intent and install command.")
        if Path(f.path).suffix in CONFIG_SUFFIXES or "config" in lower or lower.endswith(".env"):
            risks.append(f"Configuration changed: {f.path}. Confirm environment and runtime impact.")
        if not deleted and any(token in lower for token in ["auth", "login", "redirect", "token", "secret", "permission", "policy"]):
            risks.append(f"Security-sensitive area changed: {f.path}. Review behavior and abuse cases.")
    for line in diff_summary(repo, base).splitlines():
        if "mode change" in line or "create mode" in line or "delete mode" in line:
            risks.append(f"Git mode/file summary: {line.strip()}")
    for line in command_lines(command_log):
        if DESTRUCTIVE_RE.search(line):
            risks.append(f"Potentially dangerous command recorded: {line}")
    return dedupe(risks)


def infer_missing_checks(changed: list[ChangedFile], commands: list[CommandEvidence], final_answer: str) -> list[str]:
    missing: list[str] = []
    has_tests = has_successful_kind(commands, "test")
    has_build = has_successful_kind(commands, "build/typecheck")
    code_changed = any(Path(f.path).suffix in CODE_SUFFIXES and not any(marker in f"/{f.path.lower()}" for marker in TEST_MARKERS) for f in changed)
    config_changed = any(Path(f.path).suffix in CONFIG_SUFFIXES or "config" in f.path.lower() for f in changed)
    deleted = [f.path for f in changed if "D" in f.status]
    tests_changed = any(any(marker in f"/{f.path.lower()}" for marker in TEST_MARKERS) for f in changed)
    if code_changed and not has_tests:
        missing.append("Run targeted regression/unit tests for changed source files.")
    if code_changed and not has_build:
        missing.append("Run build or typecheck for changed source files.")
    if tests_changed and not has_tests:
        missing.append("Run the changed tests to prove they execute and pass.")
    if config_changed and not has_build:
        missing.append("Validate configuration by running build/typecheck or app startup checks.")
    if deleted:
        missing.append(f"Search for references and confirm deletion rationale for: {', '.join(deleted)}.")
    if final_answer.strip() and not commands:
        missing.append("Provide command log or transcript evidence for final-answer verification claims.")
    return dedupe(missing)


def dedupe(items: Iterable[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def make_receipt(repo: Path, final_answer_path: Path | None, commands_log_path: Path | None, base: str) -> Receipt:
    final_answer = read_text(final_answer_path)
    command_log = read_text(commands_log_path)
    changed = parse_changed_files(repo, base)
    verification = parse_verification(command_log)
    unsupported = detect_unsupported_claims(final_answer, verification, changed)
    risks = detect_risky_actions(changed, command_log, repo, base) if git_available(repo) else ["Repository is not a git worktree; changed files could not be independently verified."]
    missing = infer_missing_checks(changed, verification, final_answer)
    user_review = bool(unsupported or risks or missing)
    if unsupported:
        verdict = "UNSUPPORTED: final answer includes claims that are not backed by recorded evidence."
    elif risks or missing:
        verdict = "PARTIAL: evidence exists, but risks or missing checks remain."
    else:
        verdict = "SUPPORTED: changed files and claims are backed by recorded evidence."
    next_move = choose_next_move(unsupported, risks, missing)
    return Receipt(verdict, changed, verification, unsupported, risks, missing, user_review, next_move)


def choose_next_move(unsupported: list[str], risks: list[str], missing: list[str]) -> str:
    if unsupported:
        return "Revise the final answer to match the evidence, then run the missing verification before claiming completion."
    if risks:
        return "Ask the user or reviewer to inspect the risky changes before accepting the work."
    if missing:
        return f"Run the highest-value missing check: {missing[0]}"
    return "Accept the work receipt and proceed."


def render_markdown(receipt: Receipt) -> str:
    lines = ["# Agent Work Receipt", "", "## Short Verdict", "", receipt.verdict, ""]
    lines.extend(["## Changed Files", ""])
    if receipt.changed_files:
        for f in receipt.changed_files:
            stats = "" if f.additions is None or f.deletions is None else f" `{f.additions}+/{f.deletions}-`"
            lines.append(f"- `{f.status}` `{f.path}`{stats}: {f.summary}")
    else:
        lines.append("- No changed files detected from git status.")
    lines.extend(["", "## Verification Performed", ""])
    if receipt.verification_performed:
        for cmd in receipt.verification_performed:
            lines.append(f"- `{cmd.command}`: {cmd.kind}, {cmd.outcome}. {cmd.proves}")
    else:
        lines.append("- No verification commands were provided.")
    lines.extend(["", "## Unsupported Claims", ""])
    lines.extend(f"- {item}" for item in receipt.unsupported_claims) if receipt.unsupported_claims else lines.append("- None detected.")
    lines.extend(["", "## Risky Actions", ""])
    lines.extend(f"- {item}" for item in receipt.risky_actions) if receipt.risky_actions else lines.append("- None detected.")
    lines.extend(["", "## Missing Checks", ""])
    lines.extend(f"- {item}" for item in receipt.missing_checks) if receipt.missing_checks else lines.append("- None detected.")
    lines.extend(["", "## User Review Needed", "", "Yes" if receipt.user_review_needed else "No", "", "## Next Move", "", receipt.next_move, ""])
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Generate an AI agent work receipt from git evidence and final-answer text.")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git repository to inspect.")
    parser.add_argument("--final-answer", type=Path, help="Path to the agent final answer text.")
    parser.add_argument("--commands-log", type=Path, help="Path to command transcript or command summary.")
    parser.add_argument("--base", default="HEAD", help="Base revision for diff stats, default: HEAD.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    args = parser.parse_args(argv)

    receipt = make_receipt(args.repo.resolve(), args.final_answer, args.commands_log, args.base)
    if args.format == "json":
        print(json.dumps(asdict(receipt), indent=2))
    else:
        print(render_markdown(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
