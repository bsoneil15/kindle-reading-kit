#!/usr/bin/env python3
"""One-command build and verification runner for kindle-reading-kit.

Runs unit suites, sample and table-ladder builds, check_epub.py, epubcheck when
available, and 1x/2x preview sanity checks. Exits non-zero on any failure.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SAMPLE_EPUB = "E-ink-Chart-Default-Sample.epub"
LADDER_AFTER = "Table-Ladder-After.epub"


def run_step(label: str, args: list[str], cwd: Path | None = None) -> None:
    print("\n== %s ==" % label)
    print("$", " ".join(args))
    proc = subprocess.run(args, cwd=cwd or ROOT, text=True)
    if proc.returncode:
        raise SystemExit("%s failed (exit %d)" % (label, proc.returncode))


def epubcheck(path: Path) -> None:
    java = shutil.which("java")
    jar = shutil.which("epubcheck.jar")
    if jar is None:
        tool = shutil.which("epubcheck")
        if tool and tool.endswith(".jar"):
            jar = tool
    if not java or not jar:
        print("\n== epubcheck ==\nSKIP  java or epubcheck jar not found")
        return
    run_step("epubcheck", [java, "-jar", jar, str(path)])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "output" / "verify",
        help="output directory for builds and previews",
    )
    parser.add_argument(
        "--skip-preview",
        action="store_true",
        help="skip WeasyPrint preview steps",
    )
    args = parser.parse_args(argv)

    out = args.out.resolve()
    sample_dir = out / "sample"
    ladder_dir = out / "table-ladder"
    preview_1x = out / "preview-1x"
    preview_2x = out / "preview-2x"

    suites = [
        ROOT / "scripts" / "test_kit.py",
        ROOT / "tests" / "test_styles.py",
        ROOT / "tests" / "test_portability.py",
        ROOT / "tests" / "test_tables.py",
        ROOT / "tests" / "test_nav.py",
        ROOT / "tests" / "test_pr1_fixes.py",
        ROOT / "tests" / "test_pr2_fixes.py",
        ROOT / "tests" / "test_pr3_onboarding.py",
    ]
    for path in suites:
        if not path.is_file():
            raise SystemExit("missing test file %s" % path)
        run_step(path.name, [PY, str(path)])

    run_step("build_sample", [PY, str(ROOT / "examples" / "build_sample.py"), "--out", str(sample_dir)])
    run_step(
        "table_ladder",
        [PY, str(ROOT / "examples" / "table_ladder.py"), "--out", str(ladder_dir)],
    )
    run_step(
        "build_book example",
        [PY, str(ROOT / "examples" / "build_book.py"), "--out", str(out / "minimal-book")],
    )

    sample_epub = sample_dir / SAMPLE_EPUB
    ladder_epub = ladder_dir / LADDER_AFTER
    run_step(
        "check_epub",
        [
            PY,
            str(ROOT / "scripts" / "check_epub.py"),
            str(sample_epub),
            str(ladder_epub),
        ],
    )
    epubcheck(sample_epub)

    if args.skip_preview:
        print("\n== preview ==\nSKIP  --skip-preview")
    else:
        preview = ROOT / "scripts" / "preview_kindle.py"
        run_step(
            "preview 1x",
            [PY, str(preview), str(sample_epub), str(preview_1x), "--force"],
        )
        run_step(
            "preview 2x",
            [PY, str(preview), str(sample_epub), str(preview_2x), "--force", "--font-scale", "2"],
        )
        for folder in (preview_1x, preview_2x):
            sheets = sorted(folder.glob("sheet_*.png"))
            if not sheets:
                raise SystemExit("preview produced no sheet_*.png in %s" % folder)

    print("\nAll verify steps passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())