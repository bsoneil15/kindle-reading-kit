# Changelog

All notable changes to kindle-reading-kit are summarized here. This project uses
semantic-style version tags starting at v0.1.0.

## Unreleased

### Added

- `scripts/doctor.py` for a fast Python and dependency check.
- `scripts/verify.py` for a one-command build and verification run.
- `examples/build_book.py` as a minimal EPUB starter.
- Onboarding sections in `SKILL.md` and `RUNBOOK.md` for Send to Kindle limits,
  dark mode on e-ink, and XHTML or EPUB ID guardrails.
- `CHANGELOG.md` and README positioning for the full reading kit playbook.

### Changed

- Documentation positions the repo as a portable kit for charts, tables, EPUB
  samples, previews, and optional Send to Kindle delivery, not a hosted service.
- Removed references to an external book-conversion handoff skill.

## v0.2.0 (2026-12, main at 6527df0)

### Added

- PR 2: typography polish, chart bundles, portrait-fill option, table header
  rules, and expanded sample spine layout.
- Unit tests in `tests/test_pr2_fixes.py`.

### Fixed

- Sample EPUB structure and chart block HTML for Kindle-friendly reading flow.

## v0.1.0 (2026-12)

### Added

- Portable `kindle-reading-kit` skill with Editorial Soft default and four
  alternate chart styles.
- Grayscale chart helpers, table ladder, EPUB packaging, `check_epub.py`, and
  safe `preview_kindle.py` simulation.
- CI on GitHub Actions: full test matrix, sample builds, epubcheck, and 1x/2x
  previews.