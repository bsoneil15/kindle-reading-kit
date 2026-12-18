"""Structural check for EPUBs (use when epubcheck/Java is unavailable).

Usage: python3 check_epub.py a.epub [b.epub ...]. Exits 1 on any problem.
Exits 2 when lxml is missing or no path was given. A skip is not a pass.

The package document path comes from META-INF/container.xml (full-path).
Checks: mimetype first and uncompressed, package and content XML parse, duplicate
manifest hrefs and duplicate ids, media type vs magic bytes, stylesheet links,
percent-encoded hrefs, valid dc:language, internal links (javascript: is OK),
nav rules from epub_nav.lint_nav, and table caps from kindle_tables.lint_table_html.
Runs epubcheck when Java and the epubcheck jar are available.
"""
import os
import posixpath
import re
import shutil
import subprocess
import sys
import zipfile
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_paths import join_zip, package_opf_path
from kindle_tables import lint_table_html
from epub_nav import lint_nav

XHTML = "http://www.w3.org/1999/xhtml"
OPS = "http://www.idpf.org/2007/ops"
LANG_RE = re.compile(r"^[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*$")
_SKIP_HREF = frozenset({"http://", "https://", "mailto:", "javascript:", "data:"})


def _load_lxml():
    try:
        from lxml import etree
    except ImportError as exc:
        print("check_epub skipped: lxml is not installed (%s). The EPUB was not checked." % exc)
        return None
    return etree


def _local(el):
    return el.tag.split("}")[-1] if isinstance(el.tag, str) else ""


def _magic_media(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data.lstrip().startswith(b"<?xml") or b"<html" in data[:200].lower():
        return "application/xhtml+xml"
    if data.strip().startswith(b"{"):
        return "application/json"
    return None


def _epubcheck(path):
    java = shutil.which("java")
    if not java:
        return []
    jar = shutil.which("epubcheck.jar")
    if jar is None:
        tool = shutil.which("epubcheck")
        if tool and tool.endswith(".jar"):
            jar = tool
    if jar is None:
        return []
    cmd = [java, "-jar", jar, path]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ["epubcheck failed to run: %s" % exc]
    if proc.returncode:
        out = (proc.stdout or "") + (proc.stderr or "")
        line = out.strip().splitlines()[-1] if out.strip() else "epubcheck exited %d" % proc.returncode
        return ["epubcheck: %s" % line[:240]]
    return []


def _check_one(etree, path):
    probs = []
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        return ["not a zip/EPUB: %s" % exc]
    names = z.namelist()
    if not names or names[0] != "mimetype":
        probs.append("mimetype is not first entry")
    else:
        info = z.getinfo("mimetype")
        if info.compress_type != zipfile.ZIP_STORED:
            probs.append("mimetype must be stored uncompressed")
        if z.read("mimetype").decode("utf-8", errors="replace").strip() != "application/epub+zip":
            probs.append("mimetype content is not application/epub+zip")
    dup_zip = {n for n in names if names.count(n) > 1}
    if dup_zip:
        probs.append("duplicate zip entries: %s" % ", ".join(sorted(dup_zip)[:5]))
    try:
        opf_path = package_opf_path(z)
    except ValueError as exc:
        probs.append(str(exc))
        return probs
    opf_dir = posixpath.dirname(opf_path)
    try:
        opf_root = etree.fromstring(z.read(opf_path))
    except Exception as exc:
        probs.append("package document: %s" % exc)
        return probs
    manifest = {}
    manifest_hrefs = []
    seen_ids = set()
    for it in opf_root.iter():
        if _local(it) != "item":
            continue
        href = it.get("href")
        iid = it.get("id")
        if iid:
            if iid in seen_ids:
                probs.append("duplicate manifest id %r" % iid)
            seen_ids.add(iid)
        if href:
            manifest_hrefs.append(href)
            manifest[iid] = dict(href=href, media=it.get("media-type") or "")
    if len(manifest_hrefs) != len(set(manifest_hrefs)):
        probs.append("duplicate manifest href entries")
    lang_el = next((e for e in opf_root.iter() if _local(e) == "language"), None)
    if lang_el is not None and lang_el.text:
        if not LANG_RE.match(lang_el.text.strip()):
            probs.append("dc:language %r is not a valid BCP 47 tag" % lang_el.text.strip())
    pkg_lang = opf_root.get("{http://www.w3.org/XML/1998/namespace}lang") or opf_root.get("xml:lang")
    if pkg_lang and not LANG_RE.match(pkg_lang.strip()):
        probs.append("package xml:lang %r is not a valid BCP 47 tag" % pkg_lang.strip())
    for href in manifest_hrefs:
        if href.startswith(tuple(_SKIP_HREF)):
            continue
        target = join_zip(opf_dir, unquote(href.split("#", 1)[0]))
        if target is None or target not in names:
            probs.append("manifest missing %s" % href)
    html_paths = [n for n in names if n.endswith((".xhtml", ".html"))]
    ids = {}
    for name in html_paths:
        raw = z.read(name)
        try:
            root = etree.fromstring(raw)
        except Exception as exc:
            probs.append("parse %s: %s" % (name, exc))
            continue
        file_ids = set()
        for el in root.iter():
            i = el.get("id")
            if i:
                if i in file_ids:
                    probs.append("%s: duplicate id %r" % (name.split("/")[-1], i))
                file_ids.add(i)
        ids[name] = file_ids
        if name.endswith((".xhtml", ".html")):
            probs.extend("%s: %s" % (name.split("/")[-1], p) for p in lint_table_html(raw.decode("utf-8", errors="replace")))
        for link in root.xpath("//*[local-name()='link' and @rel='stylesheet']"):
            sh = link.get("href")
            if not sh:
                continue
            st = join_zip(posixpath.dirname(name), unquote(sh.split("#", 1)[0]))
            if st is None or st not in names:
                probs.append("%s: broken stylesheet %s" % (name.split("/")[-1], sh))
    for iid, meta in manifest.items():
        href = meta.get("href")
        if not href or href.startswith(tuple(_SKIP_HREF)):
            continue
        target = join_zip(opf_dir, unquote(href.split("#", 1)[0]))
        if target is None or target not in names:
            continue
        blob = z.read(target)
        guessed = _magic_media(blob)
        declared = meta.get("media") or ""
        if guessed and declared and not declared.startswith(guessed.split("/")[0]):
            if not (declared == "application/xhtml+xml" and guessed == "application/xhtml+xml"):
                if declared != guessed:
                    probs.append("manifest %s declares %s but bytes look like %s" % (href, declared, guessed))
    for name in html_paths:
        raw = z.read(name).decode("utf-8", errors="replace")
        base = posixpath.dirname(name)
        label = name.split("/")[-1]
        for href in re.findall(r'(?:href|src)="([^"]+)"', raw):
            if href.startswith(tuple(_SKIP_HREF)):
                continue
            if href.endswith(".css"):
                continue
            target_href, _, anchor = href.partition("#")
            target_href = unquote(target_href)
            if not target_href:
                target = name
            else:
                target = join_zip(base, target_href)
            if target is None or target not in names:
                probs.append("%s: broken link %s" % (label, href))
                continue
            if anchor and target in ids and anchor not in ids[target]:
                probs.append("%s: broken link %s" % (label, href))
    try:
        probs.extend(lint_nav(z, opf_path, join_zip))
    except Exception as exc:
        probs.append("nav check failed: %s" % exc)
    probs.extend(_epubcheck(path))
    return probs


def main(argv=None):
    if argv is None:
        argv = sys.argv
    etree = _load_lxml()
    if etree is None:
        return 2
    if len(argv) < 2:
        print("usage: python3 check_epub.py file.epub [more.epub ...]", file=sys.stderr)
        return 2
    bad_any = False
    for path in argv[1:]:
        probs = _check_one(etree, path)
        print(path, "OK" if not probs else "%d problems" % len(probs))
        for problem in probs[:40]:
            print("  ", problem)
        bad_any = bad_any or bool(probs)
    return 1 if bad_any else 0


if __name__ == "__main__":
    sys.exit(main())