---
name: kindle-reading-kit
description: >
  Design or redraw charts for Kindle and other grayscale e-readers. Trigger
  phrases include "make this chart readable on Kindle", "e-ink friendly chart",
  "grayscale chart for e-reader", and "make this table readable on Kindle".
  Use for chart form, the focal series, gray values, tables and dense data
  next to charts, EPUB samples, covers, previews, and optional Send to Kindle.
  Also known as eink-chart-design.
---

# kindle-reading-kit

Grayscale charts, reflowable tables, and short EPUBs that stay legible on e-ink.
The default style is **Editorial Soft**. This file is the portable playbook you
bring into any agent environment. Repository commands are in `RUNBOOK.md`.

## Capability tiers

Pick a tier from the tools you have on this turn, not from a product name. The
same assistant can land in any tier. Report the tier and every check you skip.
A skip is not a pass. Never claim a file was rendered or checked unless you did it.

| Tier | Capability | What you do |
| --- | --- | --- |
| A | Shell, and installs are allowed | Render, package, check, and preview. Follow `RUNBOOK.md`. |
| B | Python, no pip, no network | Render with Matplotlib and Pillow. Run `check_png` when the kit imports. Package or check an EPUB only if `bs4` and `lxml` already import. Skip preview. Do not run pip. |
| C | No code execution | Return a chart spec and self-contained Matplotlib code. Do not claim a render or a check. |

Chart spec: form, focal series, title, subtitle, source line, gray values, label
positions. Tier C code imports Matplotlib and Pillow only and follows the table below.

## Outcome

Make the finding obvious at reading size. **Editorial Soft** is Tufte-style restraint,
thin gray comparison series, a black top rule, quiet horizontal guides, and **one
black thick focal series or bar with bold direct labels**. Softness is for context.
This recipe is independent. It is not an official template.

## Story and source

Prefer a table, CSV, or JSON. Record metric, unit, period, provenance, and caveats.
Mark synthetic data **fictional** on every source line. Do not invent an observation.
If the only input is an image, estimate, label the chart `Values approximated from image`,
show the estimates in a text table, and ask for the real series. One message per chart.
Choose the focal series before drawing and keep it black, heavy, and bold-labeled in
every style. Do not move the highlight, the values, or the axis limits so another style
looks better. Titles are full sentences, usually with a number. Bad: "Regional
performance." Good: "North gains 44 in 12 months." Highlight the series that proves
the claim. If the claim is that South is flat, highlight South even when North is
larger. Every chart has a metric/unit/period subtitle, a dated source line, and a
text fallback when the picture is dense. Do not publish, deliver, email, create a
repository, or change someone else's system unless that exact action was authorized.
Stop and ask. The kit works best when the user adds the agent's email address to
their Amazon Approved Personal Document E-mail List, so the agent can email the
EPUB to the user's Send to Kindle address; otherwise the user moves the file over
by hand, and the agent sends only when the user asks.

## Numeric spec

Asset target: 11th-generation 6.8-inch 300 ppi Paperwhite, portrait, 1236 x 1648,
nominal 16 gray levels. Later hardware differs. The 2024 12th-generation Paperwhite
is a 7-inch 300 ppi grayscale panel (reviewers report 1264 x 1680). Kindle Colorsoft
is a 7-inch color panel; Amazon lists 300 ppi in black and white, 150 ppi in color,
and 16 gray levels. Confirm the device. Keep the 1236 px grayscale asset unless
asked otherwise. Do not encode meaning in color. Device processing can still change
separation, so spaced grays are a target, not a guarantee.

| Item | Spec |
| --- | --- |
| Canvas | Mode `L`, 1236 px wide, height 1236-1606 (aspect 1.00-1.30), drawn at 4.12 in and 300 dpi. EPUB margins mean this is the file size, not a 1:1 display promise. |
| Strokes | Context and guides at least 1.5 pt (about 6.25 px at 1236, about 3.8 px at 758). Focal stroke 3.4 pt (about 14 px). Softness comes from light gray, not from a hairline. |
| Grays | 0 / 85 / 153 / 221 / 255 (`#000` / `#555` / `#999` / `#DDD` / white), steps 0 / 5 / 9 / 13 / 15. Guides 221. Context 85 or 153. Focus and primary text 0. Do not encode categories with adjacent steps. |
| Type | Headlines 13-14 pt (about 54-58 px), labels 11 pt (about 46 px), subtitles 10.5 pt (about 44 px), sources and ticks at least 9.5 pt (about 40 px). At 758 px the minimum em is about 24 px. |
| EPUB text | Relative `em` only. No font-family lock and no absolute font size. Raster chart fonts stay fixed. |

## Chart forms

Caps are limits, not targets. Direct-label the focal mark. Comparisons use a dash
or a marker as well as a gray. With more than 3 series, patterns are required and
small multiples are preferred. Split series that cross or land on the same label.

- **Line:** change over time, at most 4 series, sparse ticks, endpoint labels, honest scales.
- **Ranked horizontal bar:** size, at most 8 bars, zero baseline, values at the ends. Descend unless order is meaningful (time, rank the user asked for).
- **Small multiples:** shared units, period, and y limits. One black panel. Prefer 3-4.
- **Sparkline table:** aligned trends plus end values, at most 4 rows, shared scales. An image, not an HTML table.
- **Slope:** start versus end, ideally at most 4 entities, both ends labeled. Do not move a label without keeping its pairing obvious.
- **Dot/range:** less ink, or an observed min-max. Say which. A range is not a confidence interval. The `dot_range` helper draws ranges, not a statistical estimate.
- **Otherwise:** histogram or ECDF with bins and sample size, sparse labeled scatter, or a short waterfall. Dense matrices and maps belong in native text. Do not invent a helper the kit does not have.

No 3-D, dual axes, fine gradients, transparency-as-meaning, or decorative grids.
Guides must help estimation. Push back on pies. If one is unavoidable, use at most
3 directly labeled slices and say a ranked bar is usually clearer.

## Tables and dense data

Native text reflows when the reader changes the font size. Images do not. A table
drawn as a picture stays the size it was drawn, cannot paginate, and cannot be
read aloud, so values live in text and images carry patterns. Amazon's Kindle
table guidance agrees: HTML over images, no paragraphs in cells, and single
columns of text read best across font sizes. With Enhanced Typesetting, a table
of more than 3 columns can open in a pan and zoom viewer, and wide tables can shrink.

Ask what the reader does with the data: take one number, compare a ranking, look
up one item, or see a pattern. Then walk this ladder and use the first rung that fits.

1. **Prose.** At most 3 numbers in total. Write the sentence.
2. **Ranked list.** One value per item. Ordered list sorted by the claim, focal item bold: `East: 1,702 (+9.1%)`.
3. **Text table.** A label column plus at most 2 short value columns. Values at most 10 characters, labels at most 24, headers at most 14. Each row must still fit one line at 2x the default font size. Widths in % only. At most 12 rows per table; split longer ones and repeat the header.
4. **Record cards.** Anything wider or wordier. One block per item: label and key value on the head line, then `Field: value` pairs that wrap as whole units. Cards reflow at every size.
5. **Chart image.** Only when the pattern is the point, using the forms above. It is fixed, so keep its caps (8 bars, 4 sparkline rows), 9.5 pt minimum raster type, full width, and aspect at most 1.30. Alt text states the takeaway, and the values follow in rung 1 to 4 text. Never ship a screenshot of a grid.

Rules for every rung:

- Chart first, then the values behind it, at full width. Never set a table beside a chart. No floats.
- Show only the columns the claim needs. Extra fields drop to record cards below the table.
- Sort rows by the claim: descending on the focal metric, or time order for time. Bold the focal row, the same entity that is black in the chart.
- Right-align numbers. Same decimals in a column, thousands separators, a sign on changes. Units go in the header (`Q3, k`) or the table title, not in every cell.
- Abbreviate headers, then define every abbreviation in a key line directly under the table. Fields that appear only in the cards get their key line under the cards. Notes and footnotes go below the grid, never in a cell. The source line closes the section.
- Grayscale only. Black rules under the header and at the bottom. No zebra fills, light gray rules, or color.
- Preview at 1x and 2x font size. Text should reflow; the chart should stay one page.

Repo helper: `scripts/kindle_tables.py` (`plan`, `render`, and the three HTML
builders). Tier C writes the same HTML by hand and says it was not rendered.
Width checks are estimates from average glyph widths, not a device measurement.

## Styles

One default plus four alternatives. Keep all five available.

1. **Editorial Soft** (`editorial-soft`, default): 3.4 pt black focus, 1.5 pt gray context, 1.5 pt light guides, black top rule, compact sans titles.
2. **Tufte Minimal** (`tufte-minimal`): serif raster type, fewer rules, no guides, same strong black focal mark.
3. **Bold Highlight** (`bold-highlight`): 3.8 pt focal stroke, 14 pt titles, no top rule or guides.
4. **Pattern & Texture** (`pattern-texture`): hatches on comparison bars and open markers on comparison trends. Focus stays solid black. Avoid moiré.
5. **Economist-style Editorial** (`economist-editorial`): top rule, guides, 2 pt context strokes. Grammar only: no logo, trade dress, or claim of affiliation.

## Chapters and contents

Kindle builds its Go To menu and the chapter part of its progress display from the
book's contents (the toc nav, or the NCX), and it shows two levels at most.

- One chapter per topic, not one per chart. A chapter opens with an `h1`; each chart is a section with its own short visible `h2` (for example "Line") above the image.
- Contents have two levels: chapters, then sections. Never deeper. `h3` stays out of the menu.
- Every menu label is the heading text on that page. A chapter's short name is the kicker inside its `h1`.
- A visible contents page sits near the front, after the opening page, with sections indented under chapters. It does not list itself; the landmarks nav links it for Go To.
- The cover, the contents page, and the opening page are set as landmarks. Amazon may still choose where "Go to Beginning" lands.
- Each chapter and section is its own file, so each starts on a new page.

## Send to Kindle limits

Personal documents sent by email are subject to Amazon size and format rules.
Treat the numbers below as practical guardrails; confirm the current Amazon help
page before you promise delivery.

| Topic | Guardrail |
| --- | --- |
| File size | Stay well under the personal-document email limit (commonly cited near 50 MB). Prefer smaller EPUBs with compressed JPEG covers and modest image counts. |
| Format | EPUB is the usual choice from this kit. PDF is supported but reflow behavior differs. |
| EPUB shape | Valid EPUB3, UTF-8 XHTML, unique ids, manifest paths that match bytes on disk, and `mimetype` first in the zip. |
| Cover | JPEG cover in the package; device may crop or letterbox. Do not rely on text outside the safe center band. |
| Email | Sender must be on the user's Approved Personal Document E-mail List. Wrong sender bounces or silently fails. |
| Conversion | Amazon may reprocess fonts, margins, and tables. A passing local check or preview is not a guarantee on hardware. |

Stop before sending. Send only when the user asks.

## Dark mode on e-ink

Many Kindles offer dark mode (light text on a dark page). Hardcoded pure white
fills (`#fff`, `fill="white"`) and pure black regions in raster charts can invert
awkwardly or crush contrast when the device theme flips.

- Chart PNGs stay mode `L` with the five palette grays (0, 85, 153, 221, 255).
  Do not encode categories with color on Colorsoft; grayscale rules still apply to
  the focal mark.
- EPUB CSS uses black rules and gray borders, not zebra stripes or pale cell fills.
  Avoid `background: white` on large blocks; let the reader skin supply the page color.
- Hairlines must stay at least 1.5 pt in raster work. On dark mode, faint 221 guides
  may disappear: keep the black focal series and bold labels dominant.
- Preview in `RUNBOOK.md` is grayscale simulation only; it does not render Amazon
  dark mode. Spot-check on a device when the user cares about theme switching.

## XHTML, escaping, and EPUB ids

User-facing strings and data values belong in escaped text nodes, not raw HTML paste.

- Wrap titles, labels, table cells, and source lines with `html.escape` in Python
  builders, or equivalent in your language. Attribute values need `quote=True`.
- `kindle_epub.page()` escapes document titles and `lang`. Chart `figure_html` and
  table builders escape user content; follow that pattern in custom sections.
- Section anchors use `slug()` and `add_h2_ids()` so every `h2` has a unique `id`
  within the document. Do not duplicate `id` values across a spine file.
- Each `Notes` chapter id must be unique (`notes_reset()` before a new book build).
- `to_xhtml()` emits well-formed void tags. Parse with lxml or BeautifulSoup before
  zip packaging; malformed XML fails `check_epub.py` and epubcheck.
- Internal links must resolve to manifest hrefs. Percent-encode spaces in paths.

## Handoff

Tier A and tier B follow `RUNBOOK.md`, run `scripts/doctor.py` when helpful, and
use `scripts/verify.py` before handoff when the full environment is available.
List checks that ran and checks that were skipped. A preview is a simulation, not a
device test, and it does not certify store conversion. Tier C stops after the spec
and the code.
