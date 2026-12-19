#!/usr/bin/env python3
"""Fast dependency and environment check for kindle-reading-kit.

Exits 0 when required pieces are present, 1 when something required is missing.
Optional tools are reported but do not fail the run unless --strict is set.
"""
from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 10)

REQUIRED = (
    ("matplotlib", "matplotlib"),
    ("PIL", "Pillow"),
)

OPTIONAL_PY = (
    ("bs4", "beautifulsoup4"),
    ("lxml", "lxml"),
    ("weasyprint", "weasyprint"),
    ("pypdf", "pypdf"),
)

OPTIONAL_BIN = (
    ("pdftoppm", "poppler-utils (preview)"),
    ("java", "Java runtime (epubcheck)"),
    ("epubcheck", "epubcheck CLI (optional jar on PATH)"),
    ("ebook-convert", "Calibre (optional conversion helper)"),
)


def _py_ok(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _version_line() -> str:
    v = sys.version_info
    return "%d.%d.%d" % (v.major, v.minor, v.micro)


def _find_epubcheck_jar() -> str | None:
    for cmd in ("epubcheck.jar", "epubcheck"):
        path = shutil.which(cmd)
        if path and path.endswith(".jar"):
            return path
    env = Path("/usr/local/bin/epubcheck.jar")
    return str(env) if env.is_file() else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat missing optional tools as failures",
    )
    args = parser.parse_args(argv)

    failures = 0
    print("kindle-reading-kit doctor")
    print("repo: %s" % ROOT)
    print("python: %s" % _version_line())

    if sys.version_info < MIN_PYTHON:
        print("FAIL  Python %d.%d+ required" % MIN_PYTHON)
        failures += 1
    else:
        print("OK    Python version")

    for mod, pip_name in REQUIRED:
        if _py_ok(mod):
            print("OK    import %s (%s)" % (mod, pip_name))
        else:
            print("FAIL  import %s (pip install %s)" % (mod, pip_name))
            failures += 1

    for mod, pip_name in OPTIONAL_PY:
        if _py_ok(mod):
            print("OK    import %s (%s)" % (mod, pip_name))
        elif args.strict:
            print("FAIL  import %s (pip install %s)" % (mod, pip_name))
            failures += 1
        else:
            print("SKIP  import %s (pip install %s)" % (mod, pip_name))

    for binary, hint in OPTIONAL_BIN:
        if binary == "epubcheck":
            jar = _find_epubcheck_jar()
            java = shutil.which("java")
            if jar and java:
                print("OK    epubcheck jar at %s" % jar)
            elif args.strict:
                print("FAIL  epubcheck (need java and epubcheck jar; %s)" % hint)
                failures += 1
            else:
                print("SKIP  epubcheck (need java and jar; %s)" % hint)
            continue
        if shutil.which(binary):
            print("OK    %s on PATH" % binary)
        elif args.strict:
            print("FAIL  %s not on PATH (%s)" % (binary, hint))
            failures += 1
        else:
            print("SKIP  %s not on PATH (%s)" % (binary, hint))

    req_file = ROOT / "requirements.txt"
    opt_file = ROOT / "requirements-optional.txt"
    for label, path in (("requirements.txt", req_file), ("requirements-optional.txt", opt_file)):
        if path.is_file():
            print("OK    %s present" % label)
        else:
            print("FAIL  missing %s" % label)
            failures += 1

    if failures:
        print("\n%d required check(s) failed. Fix the FAIL lines above." % failures)
        return 1
    print("\nCore environment looks ready. Run scripts/verify.py for a full build check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())