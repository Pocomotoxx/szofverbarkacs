#!/usr/bin/env python3
"""Check that every canonical English doc has an up-to-date Hungarian translation.

Convention: English `X.md` is canonical, Hungarian is `X.hu.md`. The last line of a
Hungarian file records the SHA-256 (first 16 hex chars) of the English source it was
translated from:

    <!-- i18n-source-sha256: 0123456789abcdef -->

Usage:
    python scripts/check_i18n.py            # verify, exit 1 on problems
    python scripts/check_i18n.py --stamp    # after translating: refresh all stamps
    python scripts/check_i18n.py --stamp path/to/X.md   # refresh one file only

`--stamp` only records that the translation is in sync; review the translation first.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
}
STAMP_RE = re.compile(r"\n?<!-- i18n-source-sha256: ([0-9a-f]{16}) -->\s*\Z")


def digest(path: Path) -> str:
    text = path.read_text("utf-8").replace("\r\n", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def english_docs(root: Path) -> list[Path]:
    return sorted(
        p
        for p in root.rglob("*.md")
        if not p.name.endswith(".hu.md")
        and not SKIP_DIRS.intersection(p.relative_to(root).parts)
    )


def hungarian_docs(root: Path) -> list[Path]:
    return sorted(
        p
        for p in root.rglob("*.hu.md")
        if not SKIP_DIRS.intersection(p.relative_to(root).parts)
    )


def hu_path(en: Path) -> Path:
    return en.with_name(en.name[: -len(".md")] + ".hu.md")


def en_path(hu: Path) -> Path:
    return hu.with_name(hu.name[: -len(".hu.md")] + ".md")


def read_stamp(hu: Path) -> str | None:
    match = STAMP_RE.search(hu.read_text("utf-8"))
    return match.group(1) if match else None


def stamp(en: Path) -> None:
    hu = hu_path(en)
    body = STAMP_RE.sub("", hu.read_text("utf-8")).rstrip("\n")
    hu.write_text(
        f"{body}\n\n<!-- i18n-source-sha256: {digest(en)} -->\n", "utf-8", newline="\n"
    )


def check(root: Path) -> list[str]:
    problems: list[str] = []
    for en in english_docs(root):
        hu = hu_path(en)
        rel = en.relative_to(root).as_posix()
        if not hu.exists():
            problems.append(f"missing Hungarian translation: {rel}")
        elif read_stamp(hu) != digest(en):
            problems.append(
                f"outdated or unstamped translation: {hu.relative_to(root).as_posix()}"
            )
    for hu in hungarian_docs(root):
        if not en_path(hu).exists():
            problems.append(
                f"orphan Hungarian file (no English source): {hu.relative_to(root).as_posix()}"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "--stamp",
        nargs="*",
        metavar="FILE",
        help="refresh stamps (all, or the given English files)",
    )
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root: Path = args.root

    if args.stamp is not None:
        targets = (
            [Path(f).resolve() for f in args.stamp]
            if args.stamp
            else english_docs(root)
        )
        for en in targets:
            if hu_path(en).exists():
                stamp(en)
                print(f"stamped {hu_path(en).relative_to(root).as_posix()}")
        return 0

    problems = check(root)
    for line in problems:
        print(f"i18n: {line}")
    if problems:
        return 1
    print(f"i18n: OK ({len(english_docs(root))} documents in sync)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
