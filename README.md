# kindle-reading-kit

A complete **Kindle reading kit** you copy into your own AI environment: a portable
playbook plus Python helpers for grayscale e-reader charts, reflowable tables,
EPUB packaging, cover art, local previews, and optional Send to Kindle delivery.
It is not a hosted service. You run the scripts on your machine and keep the files.

The skill id is `kindle-reading-kit` (also recognized as `eink-chart-design`).
**Editorial Soft** is the default chart style: thin gray context, a quiet editorial
top rule, estimation guides, and one black focal mark with bold direct labels.
Five styles stay selectable. Use the kit for short books, design reviews, chart
collections, and nonfiction samples where readability on a 300 ppi panel matters.

Trigger phrases include "make this chart readable on Kindle", "e-ink friendly
chart", "grayscale chart for e-reader", and "make this table readable on Kindle".
No accounts, network calls, proprietary fonts, or email delivery are required unless
you choose Send to Kindle. Capability tiers (full shell, offline Python without
pip or network, and no code) are in `SKILL.md`.

![Editorial Soft preview: six chart forms (line, ranked bar, slope, sparkline table, small multiples, observed range) on fictional data, each with one bold black focal series and thin gray context](assets/preview-editorial-soft.svg)

*Editorial Soft on fictional example data. Vector preview of the 1236 px grayscale chart PNGs the kit renders for a 6.8-inch Paperwhite.*

## Quick start

Python 3.10+ recommended. Paths below are relative to this folder. Scripts resolve
files from `__file__`, so they also run from another working directory when you
pass absolute paths.

```sh
python -m pip install -r requirements.txt
python -m pip install -r requirements-optional.txt
python scripts/doctor.py
python examples/build_book.py --out output/minimal
python scripts/verify.py --out output/verify
```

`requirements.txt` is Matplotlib and Pillow, enough to draw charts.
`requirements-optional.txt` adds EPUB packaging (`bs4`, `lxml`) and preview
(`weasyprint`, `pypdf`). Preview also needs Poppler `pdftoppm` on `PATH`
(Debian/Ubuntu package `poppler-utils`) and WeasyPrint system libraries.
If those are missing, preview exits non-zero with `preview skipped:` and does
not claim success. A skip is not a pass.

See `RUNBOOK.md` for packaging, preview safety, Send to Kindle limits, dark mode
notes, and XHTML guardrails.

## What is in the kit

| Piece | Role |
| --- | --- |
| `SKILL.md` | Portable recipe: tiers, charts, tables, styles, chapters, delivery notes |
| `RUNBOOK.md` | Install, paths, builds, checks, preview, devices |
| `scripts/kindle_charts.py` | Bars, lines, slopes, ranges, palette checks, figure HTML |
| `scripts/kindle_tables.py` | Table ladder: prose, lists, small tables, record cards |
| `scripts/kindle_epub.py` | EPUB3 and NCX, cover, contents, tap notes |
| `scripts/check_epub.py`, `preview_kindle.py` | Structural checks and simulated reading |
| `scripts/doctor.py`, `scripts/verify.py` | Onboarding health check and full verify run |
| `examples/` | Sample EPUB, table ladder, chart renders, `build_book.py` starter |
| `evals/prompts.md` | Behavior prompts for agents using the skill |

## Send to Kindle (optional)

The kit works best when you add your agent's email address to your Amazon
Approved Personal Document E-mail List. The agent can then email the EPUB to
your Send to Kindle address when you ask. Without that, you sideload or transfer
the file yourself. Size, format, and delivery caveats are in `SKILL.md` and
`RUNBOOK.md`.

## Design contract

Reference screen for the asset grid: **11th-generation 6.8-inch Paperwhite,
300 ppi, 1236 x 1648**, nominal 16 gray levels. The 2024 12th-generation
Paperwhite is a 7-inch 300 ppi panel (reviewers report 1264 x 1680). Kindle
Colorsoft is a 7-inch color panel; Amazon lists 300 ppi in black and white,
150 ppi in color, and 16 gray levels, and does not publish a pixel grid here.
Confirm the device. Assets stay 1236 px wide unless you ask for another size.
Strokes are at least 1.5 pt at 4.12 inches wide. Small raster text is
intentional (9.5 pt minimum); native text stays reflowable.

Data are fictional unless you supply real series. Sample observed ranges are
min-max spans, not confidence intervals. Titles are illustrative action headlines.
See `SKILL.md` for chart selection, numeric guardrails, and a review checklist.

## Provenance

This recipe draws on Tufte-style restraint, consulting-style answer-first titles,
and an editorial top-rule grammar. These are design inspirations, not endorsements.
Dependencies retain their own licenses; no external typeface is bundled (Matplotlib
resolves DejaVu).

A simulated preview cannot guarantee physical e-ink legibility or Amazon's
conversion. Recheck on target hardware after conversion.

License: MIT; see `LICENSE`. Release history: `CHANGELOG.md`.