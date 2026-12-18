"""Kindle EPUB toolkit: e-ink CSS, per-section tap-to-open source notes, print-HTML -> Kindle-HTML
transform (print tables -> stacked records, small kt tables kept, figures swapped or dropped), EPUB3 + NCX packaging, cover art.

Import from a build script (do not depend on the current directory):
  from pathlib import Path
  import sys
  sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
  from kindle_epub import *
Call set_sources({key: (label, url)}) once if content uses [[key]] citation markers.
"""
import re, html, uuid, zipfile, datetime, sys, os, hashlib, warnings
from bs4 import BeautifulSoup, NavigableString
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kindle_tables import TABLE_CSS
from epub_nav import build_nav, nav_depth, MAX_DEPTH

DEFAULT_AUTHOR = "kindle-reading-kit"

CSS = """
body { margin: 0; padding: 0; }
a { text-decoration: underline; }
p { margin: 0 0 0.55em 0; text-indent: 0; line-height: 1.4; }
.label { font-size: 0.78em; font-weight: bold; letter-spacing: 0.1em; text-transform: uppercase; margin: 0 0 0.15em 0; }
h1, h2, h3 { text-align: left; }
h1 .label { display: block; font-size: 0.54em; margin: 0 0 0.35em 0; }
.sec-h { font-size: 0.8em; font-weight: bold; letter-spacing: 0.06em; text-transform: uppercase; margin: 0 0 0.4em 0; }
.toc1 { margin: 0.55em 0 0.15em 0; font-weight: bold; }
.toc2 { margin: 0 0 0.15em 1.2em; }
h1 { font-size: 1.45em; line-height: 1.2; margin: 0 0 0.7em 0; page-break-after: avoid; }
h2 { font-size: 1.2em; line-height: 1.25; margin: 1.5em 0 0.45em 0; page-break-after: avoid; }
h3 { font-size: 1.05em; line-height: 1.25; margin: 1.3em 0 0.25em 0; page-break-after: avoid; }
.lede { font-size: 1.05em; margin-bottom: 1em; }
.short { border: 2px solid #000; padding: 0.5em 0.7em 0.2em 0.7em; margin: 0 0 1.1em 0; }
.short-t { font-weight: bold; font-size: 0.85em; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 0.3em; }
.short ul { margin: 0 0 0.3em 1.1em; }
.inthis { font-size: 0.9em; margin: 0 0 1.2em 0; }
.inthis p { margin: 0 0 0.25em 0; }
.rec { margin: 0 0 1.15em 0; padding: 0.05em 0 0.35em 0.65em; border-left: 3px solid #555; page-break-inside: avoid; break-inside: avoid; }
.rec-h { font-weight: bold; margin-bottom: 0.25em; }
.rec p { margin-bottom: 0.35em; line-height: 1.42; }
.chart-bundle { page-break-inside: avoid; break-inside: avoid; margin: 0 0 0.9em 0; }
.chart-bundle .fig { margin: 0.5em 0 0.25em 0; page-break-inside: avoid; break-inside: avoid; }
.takeaway { font-size: 1em; font-weight: bold; line-height: 1.35; margin: 0.35em 0 0.5em 0; page-break-before: avoid; break-before: avoid; }
.k { font-weight: bold; }
.box { border: 1px solid #000; padding: 0.5em 0.7em 0.2em 0.7em; margin: 0.9em 0 1em 0; }
.box h3 { margin-top: 0.1em; }
.ask, .say { border-left: 4px solid #000; padding: 0.1em 0 0.1em 0.6em; margin: 0.4em 0 0.6em 0; }
.say p { margin-bottom: 0.25em; }
.say { font-size: 1.15em; line-height: 1.45; }
.role { font-size: 0.9em; font-weight: bold; margin: 0 0 0.35em 0; }
.note, .cap { font-size: 0.85em; }
.fig { margin: 0.8em 0 0.4em 0; text-align: center; page-break-inside: avoid; break-inside: avoid; }
.fig img { width: 100%; max-width: 100%; }
.cap { page-break-before: avoid; break-before: avoid; }
ul, ol { margin: 0.2em 0 0.8em 1.2em; padding: 0; }
li { margin: 0 0 0.4em 0; line-height: 1.38; }
sup { font-size: 0.7em; line-height: 0; }
a.nref { text-decoration: none; }
.notes h2 { font-size: 1em; }
.notes p { font-size: 0.8em; margin-bottom: 0.45em; }
.next { margin-top: 1.6em; font-weight: bold; }
.pick { border: 2px solid #000; padding: 0.45em 0.6em 0.1em 0.6em; margin: 0.3em 0 0.7em 0; }
.sess { margin: 0 0 0.6em 0; padding-left: 0.55em; border-left: 3px solid #999; }
.sess p, .pick p { margin-bottom: 0.15em; }
.where { font-size: 0.85em; font-weight: bold; letter-spacing: 0.04em; text-transform: uppercase; }
.small { font-size: 0.85em; }
.tier { font-size: 0.8em; font-weight: bold; letter-spacing: 0.06em; text-transform: uppercase; }
.cover { text-align: center; margin: 0; padding: 0; }
.cover img { width: 100%; }
""" + TABLE_CSS

SRC = {}
def set_sources(d):
    SRC.clear(); SRC.update(d)

class Notes:
    """Per-chapter source notes: each source gets one number per chapter; repeats reuse it."""
    def __init__(self, cid):
        if cid in _NOTES_CIDS:
            raise ValueError("duplicate Notes chapter id %r across spine documents" % cid)
        _NOTES_CIDS.add(cid)
        self.cid = cid; self.order = []; self.idx = {}; self.refs = {}
    def ref(self, key):
        if key not in SRC:
            raise ValueError("missing source %r (call set_sources first)" % key)
        if key not in self.idx:
            self.order.append(key); self.idx[key] = len(self.order)
        n = self.idx[key]; occ = self.refs.get(key, 0) + 1; self.refs[key] = occ
        rid = "r_%s_%d_%d" % (self.cid, n, occ)
        return '<sup><a class="nref" epub:type="noteref" id="%s" href="#n_%s_%d">%d</a></sup>' % (rid, self.cid, n, n)
    def sub(self, s):
        s = re.sub(r"(\[\[[a-z0-9_]+\]\])(\s*\1)+", r"\1", s)  # collapse adjacent duplicates
        def f(m):
            keys = re.findall(r"\[\[([a-z0-9_]+)\]\]", m.group(0)); seen = []; out = []
            for k in keys:
                if k in seen: continue
                seen.append(k); out.append(self.ref(k))
            return '<sup>,</sup>'.join(out)
        return re.sub(r"(?:\[\[[a-z0-9_]+\]\])+", f, s)
    def html(self):
        if not self.order: return ""
        h = '<section class="notes" epub:type="endnotes"><h2>Sources for this section</h2>'
        for k in self.order:
            n = self.idx[k]; lab, url = SRC[k]
            h += ('<aside epub:type="footnote" id="n_%s_%d"><p><a href="#r_%s_%d_1">%d.</a> %s. <a href="%s">%s</a></p></aside>'
                  % (self.cid, n, self.cid, n, n, html.escape(lab), html.escape(url), html.escape(url)))
        return h + "</section>"

def slug(t, used=None):
    """ASCII id fragment; disambiguate 40-char collisions and duplicate slugs in one document."""
    base = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "x"
    if len(base) > 40:
        digest = hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]
        base = "%s-%s" % (base[:31].rstrip("-"), digest)
    if used is not None:
        cand = base
        n = 2
        while cand in used:
            cand = "%s-%d" % (base[:36], n)
            n += 1
        used.add(cand)
        return cand
    return base


class UnknownFigure(ValueError):
    """A div.fig or figure had no figmap entry."""

def tables_to_records(soup, on_span=True):
    """Turn print tables into stacked records. Tables from kindle_tables.text_table_html
    (class "kt") already meet the e-ink caps and are kept as tables."""
    for t in soup.find_all("table"):
        if "kt" in (t.get("class") or []): continue
        spans = t.find_all(["td", "th"], attrs={"rowspan": True}) + t.find_all(["td", "th"], attrs={"colspan": True})
        for cell in spans:
            if int(cell.get("rowspan", "1") or "1") > 1 or int(cell.get("colspan", "1") or "1") > 1:
                msg = "print table uses rowspan/colspan; flatten it before generic() or keep a kt table"
                if on_span == "raise":
                    raise ValueError(msg)
                warnings.warn(msg)
                break
        rows = t.find_all("tr")
        if not rows: t.decompose(); continue
        head = [c.get_text(" ", strip=True) for c in rows[0].find_all("th")]
        body = rows[1:] if head else rows
        out = soup.new_tag("div")
        for r in body:
            cells = r.find_all(["td", "th"])
            if len(cells) == 1:  # section break row
                p = soup.new_tag("h3"); p.append(BeautifulSoup(cells[0].decode_contents(), "html.parser")); out.append(p); continue
            rec = soup.new_tag("div", attrs={"class": "rec"})
            h = soup.new_tag("p", attrs={"class": "rec-h"}); h.append(BeautifulSoup(cells[0].decode_contents(), "html.parser")); rec.append(h)
            for i, c in enumerate(cells[1:], start=1):
                inner = c.decode_contents().strip()
                if not inner: continue
                p = soup.new_tag("p")
                if head and len(cells) > 2 and i < len(head):
                    lab = soup.new_tag("span", attrs={"class": "k"}); lab.string = head[i] + ": "; p.append(lab)
                p.append(BeautifulSoup(inner, "html.parser")); rec.append(p)
            out.append(rec)
        t.replace_with(out)

CAPTION_FIXES = []  # (old, new) pairs: rewrite print captions that mention color, e.g. ("Teal bars are X.", "X names are in bold with black bars.")

def _fig_blocks(soup):
    blocks = list(soup.find_all("div", class_="fig"))
    for fig in soup.find_all("figure"):
        if fig not in blocks:
            blocks.append(fig)
    return blocks


def generic(html_in, notes, figmap=None, strict_figures=False):
    """Transform print HTML into Kindle HTML. figmap: img src -> replacement HTML (or None to drop)."""
    s = notes.sub(html_in)
    soup = BeautifulSoup(s, "html.parser")
    for el in soup.find_all(style=True): del el["style"]
    mapping = figmap or {}
    for f in _fig_blocks(soup):
        img = f.find("img"); src = img.get("src", "") if img else ""
        cap = f.find("p", class_="cap") or f.find("figcaption")
        rep = mapping.get(src, "DROP")
        if rep == "DROP":
            if src and src not in mapping:
                msg = "unregistered figure %r; add it to figmap or set strict_figures=False to drop" % src
                if strict_figures:
                    raise UnknownFigure(msg)
                warnings.warn(msg)
            f.decompose(); continue
        new = BeautifulSoup(rep, "html.parser")
        if cap:
            if cap.name == "figcaption":
                cap.name = "p"
            cap["class"] = "cap"
            capt = cap.decode_contents()
            for a, b in CAPTION_FIXES: capt = capt.replace(a, b)
            new.append(BeautifulSoup('<p class="cap">%s</p>' % capt, "html.parser"))
        f.replace_with(new)
    for kn in soup.find_all("div", class_="keynums"):
        ul = soup.new_tag("ul")
        for k in kn.find_all("div", class_="kn"):
            n = k.find(class_="kn-n").get_text(strip=True); l = k.find(class_="kn-l").decode_contents()
            ul.append(BeautifulSoup("<li><b>%s</b>: %s</li>" % (n, l), "html.parser"))
        kn.replace_with(ul)
    for c in soup.find_all("div", class_="callout"): c["class"] = "box"
    for c in soup.find_all("div", class_="card"):
        hdr = c.find("div", class_="card-h")
        if hdr:
            n = hdr.find(class_="card-n"); t = hdr.find(class_="card-t")
            h3 = BeautifulSoup('<h3 id="%s">%s</h3>%s' % (html.escape("c-" + slug(n.get_text())), n.decode_contents(),
                 ('<p class="role">%s</p>' % t.decode_contents()) if t else ""), "html.parser")
            hdr.replace_with(h3)
        c.name = "section"; c["class"] = "card"
    for p in soup.find_all("p", class_="ask"):
        if p.get_text(strip=True).startswith("Ask"): p["class"] = "ask"
    tables_to_records(soup)
    for ol in soup.find_all(["ol", "ul"]):
        if ol.get("class"): del ol["class"]
    return soup

def add_h2_ids(soup):
    used = set()
    items = []
    for h in soup.find_all("h2"):
        if h.get("id"):
            i = h["id"]
            if i in used:
                i = slug(h.get_text(), used=used)
            else:
                used.add(i)
        else:
            i = slug(h.get_text(), used=used)
        h["id"] = i
        items.append((i, h.get_text(" ", strip=True)))
    return items

def _css_href(doc_path):
    """Relative path from doc_path to the shared style.css at the OPF root."""
    import posixpath
    depth = len([p for p in posixpath.dirname(doc_path).split("/") if p])
    return "../" * depth + "style.css" if depth else "style.css"


def page(title, body, kind=None, lang="en", css_href="style.css"):
    """XHTML document. kind: "chapter" wraps the body in <section epub:type="chapter">,
    "section" in a plain <section>, "cover" in <section epub:type="cover">, "toc" in
    <section epub:type="toc">. None leaves the body as is."""
    wrap = {"chapter": '<section epub:type="chapter" role="doc-chapter">',
            "section": "<section>",
            "cover": '<section epub:type="cover">',
            "toc": '<section epub:type="toc" role="doc-toc">'}
    if kind is not None:
        if kind not in wrap: raise ValueError("unknown page kind %r" % kind)
        body = wrap[kind] + body + "</section>"
    lang = html.escape(str(lang), quote=True)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops" lang="%s" xml:lang="%s"><head><meta charset="utf-8"/>'
            '<title>%s</title><link rel="stylesheet" type="text/css" href="%s"/></head><body>%s</body></html>'
            % (lang, lang, html.escape(title), html.escape(css_href, quote=True), body))

def to_xhtml(soup_or_str):
    s = soup_or_str.decode(formatter="minimal") if hasattr(soup_or_str, "decode") else soup_or_str
    for t in ["br", "img", "hr", "meta", "link"]:
        s = re.sub(r"<%s(\s[^>]*?)?\s*/?>" % t, lambda m: "<%s%s/>" % (t, (m.group(1) or "").rstrip()), s)
    s = s.replace("&nbsp;", "&#160;")
    return s

def _require_meta(meta):
    if not isinstance(meta, dict):
        raise ValueError("meta must be a dict")
    for key in ("title", "date", "desc"):
        if key not in meta or not str(meta[key]).strip():
            raise ValueError("meta[%r] is required" % key)


def book_id(meta):
    """Stable per edition: title + author + date (or meta["identifier"] when given).
    Two books with the same title but a different author or date get different ids."""
    if not isinstance(meta, dict):
        raise ValueError("meta must be a dict")
    if meta.get("identifier"):
        return meta["identifier"]
    _require_meta(meta)
    key = "|".join([meta["title"], meta.get("author") or DEFAULT_AUTHOR, meta.get("date", "")])
    return "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "kindle-reading-kit:" + key))


def _modified_iso(meta):
    if meta.get("modified"):
        return str(meta["modified"])
    date = meta.get("date")
    if date:
        return "%sT00:00:00Z" % date
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        ts = datetime.datetime.fromtimestamp(int(epoch), tz=datetime.timezone.utc)
        return ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    return "2000-01-01T00:00:00Z"


def _zip_date(meta):
    y, m, d = [int(x) for x in _modified_iso(meta)[:10].split("-")]
    return (y, m, d, 0, 0, 0)


def _image_media(path):
    with open(path, "rb") as fh:
        head = fh.read(16)
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if head[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    raise ValueError("unknown image type for %s (expected PNG or JPEG)" % path)


def _zip_write(z, name, data, compress_type=zipfile.ZIP_DEFLATED, date_time=None):
    info = zipfile.ZipInfo(name)
    info.compress_type = compress_type
    if date_time:
        info.date_time = date_time
    z.writestr(info, data)


_NOTES_CIDS = set()


def notes_reset():
    """Clear the per-build Notes chapter id registry (call at the start of each EPUB)."""
    _NOTES_CIDS.clear()

def write_epub(path, meta, docs, images, cover_img, nav=None):
    """meta: title, date (YYYY-MM-DD), desc, optional author (default DEFAULT_AUTHOR), lang,
    identifier. docs: ordered (fname, title, xhtml); docs[0] must be cover.xhtml, docs[1] is the
    start page. Add contents.xhtml for a visible TOC (contents_html builds its body).
    images: (local_path, "img/name.png"). nav: omit to build the contents from the h1/h2
    headings (epub_nav.build_nav), or pass (title, href, [children]) at most 2 levels deep."""
    from lxml import etree
    notes_reset()
    _require_meta(meta)
    for fn, t, x in docs:
        try: etree.fromstring(x.encode("utf-8"))
        except Exception as e: raise ValueError("XHTML error in %s: %s" % (fn, e))
    if nav is None: nav = build_nav(docs)
    depth = nav_depth(nav)
    if depth > MAX_DEPTH: raise ValueError("contents are %d levels deep; Kindle supports %d" % (depth, MAX_DEPTH))
    uid = book_id(meta)
    mod = _modified_iso(meta)
    lang = html.escape(str(meta.get("lang", "en")), quote=True)
    zdt = _zip_date(meta)

    def navol(items):
        h = "<ol>"
        for t, href, ch in items:
            h += '<li><a href="%s">%s</a>%s</li>' % (
                html.escape(href, quote=True), html.escape(t), navol(ch) if ch else "")
        return h + "</ol>"
    first_body = docs[1][0]
    has_toc_page = any(d[0] == "contents.xhtml" for d in docs)
    toc_lm = '<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>' if has_toc_page else ""
    toc_guide = '<reference type="toc" title="Contents" href="contents.xhtml"/>' if has_toc_page else ""
    navx = page("Contents", '<nav epub:type="toc" id="toc"><h1>Contents</h1>%s</nav>'
                '<nav epub:type="landmarks" hidden="hidden"><ol><li><a epub:type="cover" href="cover.xhtml">Cover</a></li>'
                '%s<li><a epub:type="bodymatter" href="%s">Start</a></li></ol></nav>' % (
                    navol(nav), toc_lm, html.escape(first_body, quote=True)),
                lang=meta.get("lang", "en"))
    cnt = [0]
    def ncxp(items):
        h = ""
        for t, href, ch in items:
            cnt[0] += 1
            h += ('<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
                  '<content src="%s"/>%s</navPoint>' % (
                      cnt[0], cnt[0], html.escape(t), html.escape(href, quote=True), ncxp(ch) if ch else ""))
        return h
    ncx = ('<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
           '<head><meta name="dtb:uid" content="%s"/><meta name="dtb:depth" content="%d"/></head><docTitle><text>%s</text></docTitle>'
           '<navMap>%s</navMap></ncx>' % (html.escape(uid, quote=True), depth, html.escape(meta["title"]), ncxp(nav)))
    man = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
           '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
           '<item id="css" href="style.css" media-type="text/css"/>',
           '<item id="cover-img" href="img/cover.jpg" media-type="image/jpeg" properties="cover-image"/>']
    spine = []
    for i, (fn, t, x) in enumerate(docs):
        man.append('<item id="d%d" href="%s" media-type="application/xhtml+xml"/>' % (i, html.escape(fn, quote=True)))
        spine.append('<itemref idref="d%d"%s/>' % (i, ' linear="yes"'))
    unique_images = []
    seen_arc = set()
    for src, arc in images:
        if arc in seen_arc:
            continue
        seen_arc.add(arc)
        unique_images.append((src, arc))
    for im_index, (src, arc) in enumerate(unique_images):
        man.append('<item id="im%d" href="%s" media-type="%s"/>' % (
            im_index, html.escape(arc, quote=True), _image_media(src)))
    opf = ('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="%s">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">%s</dc:identifier><dc:title>%s</dc:title>'
           '<dc:creator>%s</dc:creator><dc:language>%s</dc:language><dc:date>%s</dc:date><dc:description>%s</dc:description>'
           '<meta property="dcterms:modified">%s</meta><meta name="cover" content="cover-img"/></metadata>'
           '<manifest>%s</manifest><spine toc="ncx">%s</spine>'
           '<guide><reference type="cover" title="Cover" href="cover.xhtml"/>TOCGUIDE'
           '<reference type="text" title="Start" href="%s"/></guide></package>'
           % (lang, html.escape(uid, quote=True), html.escape(meta["title"]), html.escape(meta.get("author") or DEFAULT_AUTHOR),
              lang, html.escape(meta["date"]), html.escape(meta["desc"]), html.escape(mod),
              "".join(man), "".join(spine), html.escape(first_body, quote=True))).replace("TOCGUIDE", toc_guide)
    with zipfile.ZipFile(path, "w") as z:
        _zip_write(z, "mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED, date_time=zdt)
        container = ('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                     '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        _zip_write(z, "META-INF/container.xml", container.encode("utf-8"), date_time=zdt)
        _zip_write(z, "OEBPS/content.opf", opf.encode("utf-8"), date_time=zdt)
        _zip_write(z, "OEBPS/nav.xhtml", navx.encode("utf-8"), date_time=zdt)
        _zip_write(z, "OEBPS/toc.ncx", ncx.encode("utf-8"), date_time=zdt)
        _zip_write(z, "OEBPS/style.css", CSS.encode("utf-8"), date_time=zdt)
        cover_data = open(cover_img, "rb").read()
        _zip_write(z, "OEBPS/img/cover.jpg", cover_data, compress_type=zipfile.ZIP_STORED, date_time=zdt)
        for src, arc in unique_images:
            _zip_write(z, "OEBPS/" + arc, open(src, "rb").read(), date_time=zdt)
        for fn, t, x in docs:
            _zip_write(z, "OEBPS/" + fn, x.encode("utf-8"), date_time=zdt)

def cover_doc(title):
    return page(title, '<div class="cover"><img src="img/cover.jpg" alt="%s"/></div>' % html.escape(title))

def _font(weight, size):
    """Lato when installed, else DejaVu (Pillow's search path, then Matplotlib's bundled copy)."""
    from PIL import ImageFont
    lato = "/usr/share/fonts/truetype/sand-box/google/Lato/Lato-%s.ttf" % weight
    dejavu = "DejaVuSans.ttf" if weight == "Regular" else "DejaVuSans-Bold.ttf"
    for cand in (lato, dejavu):
        try: return ImageFont.truetype(cand, size)
        except OSError: pass
    import matplotlib
    return ImageFont.truetype(os.path.join(matplotlib.get_data_path(), "fonts", "ttf", dejavu), size)

def _cover_wrap(d, text, font, max_w):
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if line and d.textlength(trial, font=font) > max_w:
            lines.append(line); line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def _cover_fit_lines(d, lines, font_factory, max_w, start_size, min_size, line_gap):
    size = start_size
    while size >= min_size:
        font = font_factory(size)
        wrapped = []
        for ln in lines:
            wrapped.extend(_cover_wrap(d, ln, font, max_w))
        if all(d.textlength(w, font=font) <= max_w for w in wrapped):
            return font, wrapped, line_gap
        size -= 4
    font = font_factory(min_size)
    wrapped = []
    for ln in lines:
        wrapped.extend(_cover_wrap(d, ln, font, max_w))
    if any(d.textlength(w, font=font) > max_w for w in wrapped):
        raise ValueError("cover title still overflows at %d pt; shorten the title or subtitle" % min_size)
    return font, wrapped, int(line_gap * min_size / start_size)


def make_cover(path, kicker, title_lines, sub, foot, band="#000000", rule="#555555"):
    """1600x2560 JPEG. title_lines: 2-3 short lines; long text wraps or shrinks instead of clipping."""
    from PIL import Image, ImageDraw
    W, H = 1600, 2560
    margin, max_w = 120, W - 240
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 900], fill=band)
    kfont = _font("Bold", 52)
    if d.textlength(kicker, font=kfont) > max_w:
        kicker_lines = _cover_wrap(d, kicker, kfont, max_w)
        yk = 220
        for kl in kicker_lines:
            d.text((margin, yk), kl, font=kfont, fill="white"); yk += 62
    else:
        d.text((margin, 260), kicker, font=kfont, fill="white")
    tbold, title_wrapped, tg = _cover_fit_lines(
        d, list(title_lines), lambda s: _font("Black", s), max_w, 150, 72, 180)
    y = 1020
    for ln in title_wrapped:
        d.text((margin, y), ln, font=tbold, fill="#111111"); y += tg
    y += 50; d.rectangle([margin, y, margin + 180, y + 14], fill=rule); y += 70
    subfont, sub_lines, sg = _cover_fit_lines(d, [sub], lambda s: _font("Regular", s), max_w, 64, 40, 88)
    for ln in sub_lines:
        d.text((margin, y), ln, font=subfont, fill="#222222"); y += sg
    ffont = _font("Bold", 54)
    foot_lines = _cover_wrap(d, foot, ffont, max_w) if d.textlength(foot, font=ffont) > max_w else [foot]
    yf = H - 240 - (len(foot_lines) - 1) * 60
    for fl in foot_lines:
        d.text((margin, yf), fl, font=ffont, fill=band); yf += 60
    im.save(path, "JPEG", quality=90)


def chapter_head(label, title, short=None, sections=None, short_title="The short version"):
    """Standard chapter opener: h1 holding the kicker label (the menu name) and the action title,
    3-bullet summary box, and jump links. sections: (id or "file.xhtml", text) pairs."""
    # The kicker sits inside the h1 so it is the chapter's menu name (epub_nav.heading_label).
    kick = '<span class="label">%s</span>' % html.escape(label) if label else ""
    h = "<h1>%s%s</h1>" % (kick, html.escape(title))
    if short:
        h += '<div class="short"><p class="short-t">%s</p><ul>%s</ul></div>' % (html.escape(short_title), "".join("<li>%s</li>" % html.escape(x) for x in short))
    if sections and len(sections) >= 2:
        h += '<div class="inthis"><p><b>In this chapter</b></p>%s</div>' % "".join(
            '<p><a href="%s">%s</a></p>' % (
                html.escape(a if (".xhtml" in a or a.startswith("#")) else "#" + a, quote=True),
                html.escape(t)) for a, t in sections)
    return h

def next_link(href, title): return '<p class="next"><a href="%s">Next: %s</a></p>' % (href, html.escape(title))

def section_head(label, hid=None):
    """Short visible h2 for a section file (for example a chart page). It is the menu label."""
    return '<h2 class="sec-h"%s>%s</h2>' % (
        (' id="%s"' % html.escape(hid, quote=True)) if hid else "", html.escape(label))

def contents_html(nav, label="Contents", title=None):
    """Visible contents page body from a nav tree: chapters in bold, sections indented.
    Do not list the contents page itself; the landmarks nav already links it."""
    h = chapter_head(label if title else None, title or label)
    for t, href, ch in nav:
        h += '<p class="toc1"><a href="%s">%s</a></p>' % (href, html.escape(t))
        for t2, href2, _ in ch:
            h += '<p class="toc2"><a href="%s">%s</a></p>' % (href2, html.escape(t2))
    return h

