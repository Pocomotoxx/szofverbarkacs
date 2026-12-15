import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "check_i18n", REPO_ROOT / "scripts" / "check_i18n.py"
)
assert _spec and _spec.loader
check_i18n = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_i18n)


def test_repo_translations_are_in_sync():
    assert check_i18n.check(REPO_ROOT) == []


def test_detects_missing_outdated_and_orphan_translations(tmp_path: Path):
    (tmp_path / "A.md").write_text("one\n", "utf-8")
    (tmp_path / "B.md").write_text("two\n", "utf-8")
    (tmp_path / "B.hu.md").write_text("kettő\n", "utf-8")
    (tmp_path / "C.hu.md").write_text("árva\n", "utf-8")

    problems = check_i18n.check(tmp_path)
    assert any("missing Hungarian translation: A.md" in p for p in problems)
    assert any("unstamped translation: B.hu.md" in p for p in problems)
    assert any("orphan Hungarian file" in p and "C.hu.md" in p for p in problems)

    check_i18n.stamp(tmp_path / "B.md")
    assert not any("B.hu.md" in p for p in check_i18n.check(tmp_path))

    (tmp_path / "B.md").write_text("two changed\n", "utf-8")
    assert any(
        "outdated or unstamped translation: B.hu.md" in p for p in check_i18n.check(tmp_path)
    )
