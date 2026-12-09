"""CLI entrypoint for CodeOwnersCheck."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .auditor import audit_codeowners, find_codeowners_file, match_owners, parse_codeowners


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codeownerscheck",
        description="Validate CODEOWNERS syntax and audit unowned repository paths.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Validate CODEOWNERS and scan for unowned files.")
    check_p.add_argument("repo_root", nargs="?", default=".", help="Repository root directory.")
    check_p.add_argument("--codeowners", default=None, help="Explicit path to CODEOWNERS file.")
    check_p.add_argument("--no-coverage", action="store_true", help="Skip unowned file scan.")
    check_p.add_argument("--strict", action="store_true", help="Fail on warnings (including unowned files).")
    check_p.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")

    match_p = sub.add_parser("match", help="Show which CODEOWNERS rule matches a file path.")
    match_p.add_argument("repo_root", help="Repository root directory.")
    match_p.add_argument("file_path", help="Relative file path to test.")
    match_p.add_argument("--codeowners", default=None, help="Explicit path to CODEOWNERS file.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.repo_root).resolve()
    explicit = Path(args.codeowners).resolve() if args.codeowners else None

    if args.command == "match":
        resolved = find_codeowners_file(root, explicit)
        if resolved is None:
            print("No CODEOWNERS file found.", file=sys.stderr)
            return 2
        rules, _ = parse_codeowners(resolved.read_text(encoding="utf-8", errors="replace"))
        matched = match_owners(args.file_path, rules)
        if matched is None:
            print(f"UNOWNED: {args.file_path}")
            return 1
        print(f"{args.file_path} -> line {matched.line} ({matched.pattern}): {' '.join(matched.owners)}")
        return 0

    report = audit_codeowners(root, codeowners_file=explicit, check_unowned=not args.no_coverage)
    has_warnings = any(f.severity == "warning" for f in report.findings)
    passed = report.passed and (not args.strict or not has_warnings)

    if args.format == "json":
        payload = {
            "codeowners_path": report.codeowners_path,
            "rules_count": report.rules_count,
            "files_scanned": report.files_scanned,
            "unowned_files": report.unowned_files,
            "findings": [asdict(f) for f in report.findings],
            "passed": passed,
        }
        print(json.dumps(payload, indent=2))
    else:
        print(f"CODEOWNERS: {report.codeowners_path} ({report.rules_count} rules, {report.files_scanned} files scanned)")
        for f in report.findings:
            loc = f"line {f.line}" if f.line else (f.path or "-")
            print(f"[{f.severity.upper()}] {f.rule_id} ({loc}): {f.message}")
        print(f"Result: {'PASS' if passed else 'FAIL'}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
