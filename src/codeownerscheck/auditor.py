"""Core CODEOWNERS parser, syntax validator, and unowned-path coverage auditor."""

from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
import re

OWNER_USER_OR_TEAM_RE = re.compile(r"^@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:/[A-Za-z0-9_.-]+)?$")
OWNER_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
IGNORED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


@dataclass(frozen=True)
class CodeOwnersRule:
    line: int
    pattern: str
    owners: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    path: str = ""


@dataclass
class Report:
    codeowners_path: str
    rules_count: int
    files_scanned: int
    unowned_files: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)


def is_valid_owner(token: str) -> bool:
    return bool(OWNER_USER_OR_TEAM_RE.match(token) or OWNER_EMAIL_RE.match(token))


def find_codeowners_file(repo_root: Path, explicit: Path | None = None) -> Path | None:
    if explicit is not None:
        return explicit if explicit.is_file() else None
    for candidate in (
        repo_root / ".github" / "CODEOWNERS",
        repo_root / "CODEOWNERS",
        repo_root / "docs" / "CODEOWNERS",
    ):
        if candidate.is_file():
            return candidate
    return None


def _matches_pattern(rel_posix: str, pattern: str) -> bool:
    norm = pattern.lstrip("/")
    if not norm:
        return False
    if pattern == "*":
        return True
    if norm.endswith("/"):
        return rel_posix.startswith(norm) or ("/" + norm) in ("/" + rel_posix)
    if "/" not in norm:
        name = rel_posix.rsplit("/", 1)[-1]
        return fnmatch(name, norm) or fnmatch(rel_posix, norm)
    if norm.startswith("**/"):
        sub = norm[3:]
        return fnmatch(rel_posix, sub) or fnmatch(rel_posix, norm)
    return fnmatch(rel_posix, norm)


def parse_codeowners(content: str) -> tuple[list[CodeOwnersRule], list[Finding]]:
    rules: list[CodeOwnersRule] = []
    findings: list[Finding] = []
    seen_patterns: dict[str, int] = {}

    for idx, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Strip inline comment unless escaped
        parts = stripped.split()
        if "#" in parts:
            parts = parts[: parts.index("#")]
        if not parts:
            continue
        pattern = parts[0]
        owners = tuple(parts[1:])

        if not owners:
            findings.append(
                Finding(
                    rule_id="CO002",
                    severity="error",
                    line=idx,
                    message=f"Pattern '{pattern}' has no assigned owners.",
                )
            )
            continue

        invalid_owners = [o for o in owners if not is_valid_owner(o)]
        if invalid_owners:
            findings.append(
                Finding(
                    rule_id="CO001",
                    severity="error",
                    line=idx,
                    message=f"Invalid owner syntax: {', '.join(invalid_owners)}.",
                )
            )

        if pattern in seen_patterns:
            findings.append(
                Finding(
                    rule_id="CO002",
                    severity="warning",
                    line=idx,
                    message=f"Duplicate pattern '{pattern}' (previously defined on line {seen_patterns[pattern]}).",
                )
            )
        seen_patterns[pattern] = idx
        rules.append(CodeOwnersRule(line=idx, pattern=pattern, owners=owners))

    return rules, findings


def match_owners(rel_path: str, rules: list[CodeOwnersRule]) -> CodeOwnersRule | None:
    rel_posix = rel_path.replace("\\", "/").lstrip("./")
    matched: CodeOwnersRule | None = None
    for rule in rules:
        if _matches_pattern(rel_posix, rule.pattern):
            matched = rule
    return matched


def audit_codeowners(
    repo_root: Path,
    codeowners_file: Path | None = None,
    check_unowned: bool = True,
) -> Report:
    resolved = find_codeowners_file(repo_root, codeowners_file)
    if resolved is None:
        return Report(
            codeowners_path="missing",
            rules_count=0,
            files_scanned=0,
            findings=[
                Finding(
                    rule_id="CO000",
                    severity="error",
                    line=0,
                    message="No CODEOWNERS file found in .github/CODEOWNERS, CODEOWNERS, or docs/CODEOWNERS.",
                )
            ],
        )

    content = resolved.read_text(encoding="utf-8", errors="replace")
    rules, findings = parse_codeowners(content)

    files_scanned = 0
    unowned: list[str] = []
    if check_unowned:
        for item in sorted(repo_root.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(repo_root)
            if any(part in IGNORED_DIRS for part in rel.parts):
                continue
            rel_posix = rel.as_posix()
            files_scanned += 1
            if match_owners(rel_posix, rules) is None:
                unowned.append(rel_posix)
                findings.append(
                    Finding(
                        rule_id="CO003",
                        severity="warning",
                        line=0,
                        path=rel_posix,
                        message=f"Unowned file: {rel_posix}",
                    )
                )

    return Report(
        codeowners_path=str(resolved),
        rules_count=len(rules),
        files_scanned=files_scanned,
        unowned_files=unowned,
        findings=findings,
    )
