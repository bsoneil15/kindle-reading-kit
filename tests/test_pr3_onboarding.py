"""PR 3: onboarding scripts, minimal example, and documentation hygiene."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SCRIPTS = ROOT / "scripts"
DOCS = (
    ROOT / "README.md",
    ROOT / "SKILL.md",
    ROOT / "RUNBOOK.md",
    ROOT / "CHANGELOG.md",
    SCRIPTS / "doctor.py",
    SCRIPTS / "verify.py",
    ROOT / "examples" / "build_book.py",
)


HANDOFF_SKILL = "kindle" + "-" + "edition"


def test_no_kindle_edition_handoff():
    here = Path(__file__).resolve()
    for path in ROOT.rglob("*"):
        if path.suffix not in {".md", ".py", ".yml"}:
            continue
        if ".git" in path.parts or path.resolve() == here:
            continue
        text = path.read_text(encoding="utf-8")
        assert HANDOFF_SKILL not in text, "dangling external handoff reference in %s" % path


def test_no_em_dash_in_docs_and_scripts():
    pattern = re.compile(r"\u2014|—|&mdash;|&#8212;")
    for path in DOCS:
        assert path.is_file(), "missing %s" % path
        text = path.read_text(encoding="utf-8")
        assert not pattern.search(text), "em dash in %s" % path


def test_doctor_exits_zero():
    proc = subprocess.run([PY, str(SCRIPTS / "doctor.py")], cwd=ROOT, text=True, capture_output=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "OK" in proc.stdout


def test_build_book_writes_epub():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "book"
        proc = subprocess.run(
            [PY, str(ROOT / "examples" / "build_book.py"), "--out", str(out)],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        epub = out / "Minimal-Starter-Book.epub"
        assert epub.is_file()
        with zipfile.ZipFile(epub) as zf:
            assert zf.read("mimetype").decode() == "application/epub+zip"


def test_verify_help():
    proc = subprocess.run(
        [PY, str(SCRIPTS / "verify.py"), "--help"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert proc.returncode == 0
    assert "build_sample" in proc.stdout or "verification" in proc.stdout.lower()


def main():
    test_no_kindle_edition_handoff()
    test_no_em_dash_in_docs_and_scripts()
    test_doctor_exits_zero()
    test_build_book_writes_epub()
    test_verify_help()
    print("PASS: PR 3 onboarding, docs hygiene, doctor, build_book")


if __name__ == "__main__":
    main()