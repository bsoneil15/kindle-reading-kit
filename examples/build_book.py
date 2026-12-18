"""Minimal starter: build a tiny Kindle EPUB with one chart and reflowable text."""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import kindle_charts as kc
import kindle_epub as ep
from epub_nav import build_nav

SOURCE = "Source: Fictional example data, 2025."


def main(out: Path) -> None:
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    kc.OUT = str(out / "charts") + "/"
    Path(kc.OUT).mkdir(parents=True, exist_ok=True)
    ep.notes_reset()

    chart = kc.hbar(
        [("North", 96), ("Central", 64), ("South", 40)],
        title="North leads December at 96 thousand shipments.",
        sub="Thousands · December 2025",
        name="december.png",
        source=SOURCE,
        highlight="North",
    )
    assert not kc.check_png(chart["path"])

    title = "Minimal Kindle Reading Kit Book"
    meta = dict(
        title=title,
        date="2026-12-18",
        desc="A tiny fictional sample built with kindle-reading-kit.",
    )
    ep.make_cover(
        str(out / "cover.jpg"),
        "STARTER",
        ["Minimal", "EPUB"],
        "One chart and reflowable text.",
        "FICTIONAL DATA",
    )

    escape = html.escape
    img_src = "img/december.png"
    fig = kc.figure_html(chart, alt=kc.chart_alt(chart), fallback=True)
    start_body = ep.chapter_head(
        "Getting started",
        "One chart and a short data table.",
        ["Values are fictional.", "North is the focal series.", "Text reflows on the device."],
    )
    start_body += '<p class="lede">Copy this script when you wire the kit into your own project.</p>'
    start_body += ep.section_head("December rankings", hid="dec")
    start_body += fig
    start_body += '<p class="small">%s</p>' % escape(SOURCE)
    start_body += ep.next_link("contents.xhtml", "Contents")

    docs = [
        ("cover.xhtml", "Cover", ep.cover_doc(title)),
        (
            "start.xhtml",
            "Getting started",
            ep.page("Getting started", start_body, "chapter"),
        ),
    ]
    nav = build_nav(docs)
    toc_body = '<div class="compact">' + ep.contents_html(nav) + "</div>"
    docs.insert(
        2,
        ("contents.xhtml", "Contents", ep.page("Contents", toc_body, "toc")),
    )

    epub_path = out / "Minimal-Starter-Book.epub"
    ep.write_epub(
        str(epub_path),
        meta,
        docs,
        [(chart["path"], img_src)],
        str(out / "cover.jpg"),
    )
    print("Wrote %s (%d spine documents)" % (epub_path, len(docs)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "output" / "minimal-book",
        help="output directory for charts, cover, and EPUB",
    )
    cli = parser.parse_args()
    try:
        main(cli.out)
    except ValueError as exc:
        parser.error(str(exc))