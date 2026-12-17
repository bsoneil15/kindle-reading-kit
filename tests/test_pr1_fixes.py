"""PR 1: Dark Mode charts, table sort/format, EPUB builder, checker, preview, determinism."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "examples"))

import kindle_charts as kc
import kindle_epub as ep
import kindle_tables as kt
import preview_kindle


def raises(msg_part, fn):
    try:
        fn()
        return False
    except ValueError as exc:
        return msg_part in str(exc)


def test_chart_transparent():
    kc.OUT = tempfile.mkdtemp() + "/"
    r = kc.hbar([("North", 96), ("South", 40)], "North leads.", "Thousands",
                "t.png", source="Source: Example", highlight="North")
    im = __import__("PIL.Image").Image.open(r["path"])
    assert im.mode == "RGBA"
    assert any(px[3] == 0 for px in im.getdata())
    assert kc.check_png(r["path"]) == []


def test_table_sort_and_format():
    rows = [
        dict(Region="A", Val="10%"),
        dict(Region="B", Val="2%"),
        dict(Region="C", Val="9%"),
    ]
    ordered = kt._sort(rows, "Val", True)
    assert [r["Region"] for r in ordered] == ["A", "C", "B"]
    assert raises("mixes numbers and text", lambda: kt._sort(
        [dict(Region="A", Val="1"), dict(Region="B", Val="x")], "Val", True))
    nums = [
        dict(Region="A", Q=1.25),
        dict(Region="B", Q=1.0),
    ]
    h = kt.text_table_html(["Region", "Q"], nums)
    assert "1.25" in h and "1.0" in h


def test_epub_builder(tmp_path):
    ep.notes_reset()
    ep.set_sources(dict(x=("Label", "https://example.com")))
    meta = dict(title="T", date="2026-01-15", desc="d", lang="en")
    doc = ep.page("T", "<h1>T</h1><p>Hi</p>", "chapter", lang="en")
    cover = tmp_path / "cover.jpg"
    ep.make_cover(str(cover), "Kick", ["Long title " * 3], "Subtitle fits.", "Foot")
    imgs = []
    png = tmp_path / "c.png"
    kc.OUT = str(tmp_path) + "/"
    chart = kc.hbar([("A", 1)], "Title", "sub", "c.png", source="Source: x")
    imgs.append((chart["path"], "img/" + Path(chart["path"]).name))
    docs = [
        ("cover.xhtml", "Cover", ep.cover_doc("T")),
        ("start.xhtml", "Start", doc),
    ]
    out = tmp_path / "a.epub"
    ep.write_epub(str(out), meta, docs, imgs, str(cover))
    with zipfile.ZipFile(out) as z:
        opf = z.read("OEBPS/content.opf").decode()
        assert "2026-01-15T00:00:00Z" in opf and "dcterms:modified" in opf
        assert "color: #000" not in z.read("OEBPS/style.css").decode()
    assert raises("missing source", lambda: ep.Notes("a").ref("missing"))


def test_deterministic_epub(tmp_path):
    meta = dict(title="Det", date="2026-03-01", desc="d")
    cover = tmp_path / "cover.jpg"
    ep.make_cover(str(cover), "K", ["Det"], "Sub", "Foot")
    docs = [
        ("cover.xhtml", "Cover", ep.cover_doc("Det")),
        ("start.xhtml", "Start", ep.page("Det", "<h1>Det</h1><p>Same</p>", "chapter")),
    ]
    a, b = tmp_path / "a.epub", tmp_path / "b.epub"
    ep.write_epub(str(a), meta, docs, [], str(cover))
    ep.write_epub(str(b), meta, docs, [], str(cover))
    assert hashlib.sha256(a.read_bytes()).hexdigest() == hashlib.sha256(b.read_bytes()).hexdigest()


def test_preview_spine_order(tmp_path):
    """Manifest item before id must not break spine order."""
    import zipfile as zf
    opf = '''<?xml version="1.0"?>
<package xmlns="http://www.w3.org/2007/opf" version="3.0">
<manifest>
<item href="b.xhtml" id="b" media-type="application/xhtml+xml"/>
<item id="a" href="a.xhtml" media-type="application/xhtml+xml"/>
</manifest>
<spine><itemref idref="a"/><itemref idref="b"/></spine>
</package>'''
    epub = tmp_path / "order.epub"
    body = '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><p>x</p></body></html>'
    with zf.ZipFile(epub, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '''<?xml version="1.0"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>
<rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>''')
        z.writestr("content.opf", opf)
        z.writestr("a.xhtml", body)
        z.writestr("b.xhtml", body)
    with zf.ZipFile(epub) as z:
        from epub_paths import package_opf_path
        spine = preview_kindle._spine(z, package_opf_path(z))
    assert spine == ["a.xhtml", "b.xhtml"]


def main():
    test_chart_transparent()
    test_table_sort_and_format()
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        test_epub_builder(tmp)
        test_deterministic_epub(tmp)
        test_preview_spine_order(tmp)
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_epub.py")], capture_output=True, text=True)
    assert proc.returncode == 2 and "usage:" in proc.stderr
    print("PASS: PR 1 dark charts, table sort/format, meta/errors, deterministic zip, spine parse, check_epub CLI")


if __name__ == "__main__":
    main()