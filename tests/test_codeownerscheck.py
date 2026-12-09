from pathlib import Path

from codeownerscheck.auditor import audit_codeowners, match_owners, parse_codeowners


def test_valid_codeowners_and_last_match_wins(tmp_path: Path) -> None:
    gh_dir = tmp_path / ".github"
    gh_dir.mkdir()
    (gh_dir / "CODEOWNERS").write_text(
        "* @org/platform\n/src/api/ @alice @org/backend\n*.md docs@example.com\n",
        encoding="utf-8",
    )
    (tmp_path / "src" / "api").mkdir(parents=True)
    (tmp_path / "src" / "api" / "users.py").write_text("print(1)\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Demo\n", encoding="utf-8")

    report = audit_codeowners(tmp_path)
    assert report.passed
    assert report.unowned_files == []
    assert report.rules_count == 3

    rules, _ = parse_codeowners((gh_dir / "CODEOWNERS").read_text(encoding="utf-8"))
    matched_api = match_owners("src/api/users.py", rules)
    assert matched_api is not None
    assert matched_api.owners == ("@alice", "@org/backend")


def test_detects_invalid_owner_and_unowned_files(tmp_path: Path) -> None:
    (tmp_path / "CODEOWNERS").write_text(
        "/src/ bad_owner\n/docs/ @docs-team\n/empty/\n",
        encoding="utf-8",
    )
    (tmp_path / "orphan.py").write_text("x = 1\n", encoding="utf-8")

    report = audit_codeowners(tmp_path)
    rule_ids = {f.rule_id for f in report.findings}
    assert not report.passed
    assert "CO001" in rule_ids
    assert "CO002" in rule_ids
    assert "CO003" in rule_ids
    assert "orphan.py" in report.unowned_files
