"""PR 2: typography, sample spine, chart blocks, table headers, portrait-fill charts."""
from pathlib import Path
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "examples"))

import kindle_charts as kc
import kindle_epub as ep
import kindle_tables as kt
from render_charts import build, SOURCE


def test_chart_alt_and_figure_html():
    kc.OUT = tempfile.mkdtemp() + "/"
    r = kc.hbar([("North", 96)], "North leads December at 96.", "Thousands", "t.png",
                source="Source: Example", highlight="North")
    alt = kc.chart_alt(r)
    assert alt == "North leads December at 96."
    assert len(alt) < 120
    block = kc.figure_html(r, fallback=True)
    assert 'class="chart-bundle"' in block and 'class="takeaway"' in block
    assert "North leads" in block and "North: 96" in block
    assert kc.text_fallback(r) not in alt


def test_css_typography_and_tables():
    assert "chart-bundle" in ep.CSS and "break-inside: avoid" in ep.CSS
    assert "thead { display: table-header-group; }" in kt.TABLE_CSS
    assert "border-bottom: 1px solid #777" in kt.TABLE_CSS
    assert "#fff" not in kt.TABLE_CSS and "#ffffff" not in kt.TABLE_CSS.lower()


def test_portrait_fill_height():
    kc.OUT = tempfile.mkdtemp() + "/"
    prev = kc.CHART_PORTRAIT_FILL
    try:
        kc.CHART_PORTRAIT_FILL = True
        tall = kc.hbar([("A", 1)], "A wins.", "Units", "tall.png", source="Source: Example")
        kc.CHART_PORTRAIT_FILL = False
        wide = kc.hbar([("A", 1)], "A wins.", "Units", "plain.png", source="Source: Example")
        from PIL import Image
        assert Image.open(tall["path"]).height >= Image.open(wide["path"]).height
    finally:
        kc.CHART_PORTRAIT_FILL = prev


def test_sample_epub_structure():
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)
        charts = build(out / "charts")
        assert charts
        import build_sample
        build_sample.main(out)
        epub = out / "E-ink-Chart-Default-Sample.epub"
        assert epub.is_file()
        with zipfile.ZipFile(epub) as z:
            line = z.read("OEBPS/line.xhtml").decode("utf-8")
            slope = z.read("OEBPS/slope.xhtml").decode("utf-8")
            cover = z.read("OEBPS/cover.xhtml").decode("utf-8")
            data = z.read("OEBPS/data.xhtml").decode("utf-8")
            css = z.read("OEBPS/style.css").decode("utf-8")
            names = z.namelist()
        assert "trend.xhtml" not in names
        assert 'img/cover.jpg' in cover
        body = cover.split("<body>", 1)[-1].split("</body>", 1)[0]
        assert "<h1>" not in body and "img/cover.jpg" in body
        assert "<h1>" in line and 'class="sec-h"' in line
        assert line.count(SOURCE) <= 1
        assert 'class="next"' not in line and 'class="next"' not in slope
        assert 'alt="North rises from 52 to 96."' in line or "alt=" in line
        assert "North rises from 52 to 96." in line and "North:" in line
        assert 'aria-label="North, monthly shipments' in data
        assert "thead { display: table-header-group; }" in css


def main():
    test_chart_alt_and_figure_html()
    test_css_typography_and_tables()
    test_portrait_fill_height()
    test_sample_epub_structure()
    print("PASS: PR 2 chart alt/bundle, CSS, portrait fill, sample EPUB spine")


if __name__ == "__main__":
    main()