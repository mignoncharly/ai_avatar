#!/usr/bin/env python3
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {
    ".git",
    ".next",
    ".pip-audit-cache",
    ".pytest_cache",
    ".tmp",
    ".venv",
    "__pycache__",
    "node_modules",
    "venv",
}
SKIP_SUFFIXES = {
    ".gif",
    ".ico",
    ".jpg",
    ".jpeg",
    ".lock",
    ".mp3",
    ".mp4",
    ".png",
    ".pyc",
    ".tsbuildinfo",
    ".webp",
    ".zip",
}
ALLOWED_ENV_FILES = {
    ".env.example",
    "backend/.env.production.template",
}
SENSITIVE_KEY = re.compile(r"(SECRET|TOKEN|PASSWORD|API_KEY|ACCESS_KEY|PRIVATE_KEY|DATABASE_URL|REDIS_URL|DSN)", re.I)
PLACEHOLDER = re.compile(r"^(|0|false|true|none|null|local|test|example|placeholder|change[_-]?me|replace|your_|x{4,}|sk-\.\.\.|sk_\.\.\.|https://\.\.\.)", re.I)
ASSIGNMENT = re.compile(r"^\s*([A-Z][A-Z0-9_]{2,})\s*=\s*(.+?)\s*$")
HIGH_CONFIDENCE_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bwhsec_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b"),
]


def main() -> int:
    findings: list[str] = []
    for path in iter_files(ROOT):
        rel_path = path.relative_to(ROOT).as_posix()
        if is_forbidden_env_file(rel_path):
            findings.append(f"{rel_path}: real env files must not be kept in the repo/workspace")
            continue
        findings.extend(scan_file(path, rel_path))

    if findings:
        print("Secret scan failed:")
        for finding in findings:
            print(f"  - {finding}")
        return 1
    print("Secret scan passed.")
    return 0


def iter_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        parts = set(path.relative_to(root).parts)
        if parts & SKIP_DIRS:
            continue
        if any(part.startswith("pytest-cache-files-") for part in parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        yield path


def is_forbidden_env_file(rel_path: str) -> bool:
    name = Path(rel_path).name
    return name.startswith(".env") and rel_path not in ALLOWED_ENV_FILES


def scan_file(path: Path, rel_path: str) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []

    findings: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        for pattern in HIGH_CONFIDENCE_PATTERNS:
            if pattern.search(stripped) and not is_placeholder_line(stripped):
                findings.append(f"{rel_path}:{line_number}: high-confidence secret pattern")
                break
        assignment = ASSIGNMENT.match(stripped)
        if assignment and SENSITIVE_KEY.search(assignment.group(1)):
            value = assignment.group(2).strip().strip("'\"")
            if rel_path not in ALLOWED_ENV_FILES and looks_like_secret(value):
                findings.append(f"{rel_path}:{line_number}: sensitive assignment with secret-like value")
    return findings


def is_placeholder_line(line: str) -> bool:
    return any(marker in line.lower() for marker in ("change_me", "replace-with", "xxxxxxxx", "sk-...", "sk_..."))


def looks_like_secret(value: str) -> bool:
    if PLACEHOLDER.search(value):
        return False
    if len(value) < 16:
        return False
    return entropy(value) >= 3.5 or any(char in value for char in ":/@+=")


def entropy(value: str) -> float:
    counts = {char: value.count(char) for char in set(value)}
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


if __name__ == "__main__":
    sys.exit(main())
