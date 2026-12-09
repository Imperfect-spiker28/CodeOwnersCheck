# CodeOwnersCheck

Zero-dependency `CODEOWNERS` syntax validator, unowned-path coverage auditor, and reviewer-mapping tester for CI/CD.

## Features
- **Syntax Validation (`CO001`, `CO002`):** Verifies `@user`, `@org/team`, and email owners, empty owner lists, and duplicate path rules.
- **Unowned Path Audit (`CO003`):** Walks repository files and flags paths without an owner rule (with `--strict` mode for CI gates).
- **Last-Match-Wins Lookup (`match`):** Resolves which `CODEOWNERS` line and owners apply to any file path.
- **JSON & Text Reports:** Machine-readable JSON output for pull-request automation.

## Quick Start

```bash
pip install -e .
codeownerscheck check . --format text
codeownerscheck check . --strict --format json
codeownerscheck match . src/api/users.py
```

## Example `CODEOWNERS`

```text
* @org/platform
/src/api/ @alice @org/backend
*.md docs@example.com
```
