"""The title of each document, to show the person which one is taken for the paper.
title.py FILE...  -> {"path": "title", ...} on the last line; "" when none is found."""
import json
import re
import sys
from pathlib import Path


def pdf(p):
    import pymupdf
    d = pymupdf.open(p)
    if not len(d):
        return ""
    lines = [(round(max(s["size"] for s in l["spans"]), 1), "".join(s["text"] for s in l["spans"]).strip())
             for b in d[0].get_text("dict")["blocks"] for l in b.get("lines", []) if l["spans"]]
    lines = [(s, t) for s, t in lines if re.search(r"[^\W\d_]{3}", t)]
    for size in sorted({s for s, _ in lines}, reverse=True)[:6]:     # the largest print that reads like a title
        text = " ".join(" ".join(t for s, t in lines if abs(s - size) < .6).split())
        if len(text) >= 25 and len(text.split()) >= 4:
            return text
    return ""


def xml(p):
    from lxml import etree
    t = etree.parse(str(p), etree.XMLParser(recover=True, load_dtd=False, no_network=True, resolve_entities=False))
    found = t.xpath("//article-meta//article-title") or t.xpath("//*[local-name()='title']")
    return " ".join("".join(found[0].itertext()).split()) if found else ""


def docx(p):
    import docx as word
    d = word.Document(str(p))
    lines = [(x.style.name.lower() if x.style is not None else "", x.text.strip()) for x in d.paragraphs[:40] if x.text.strip()]
    return next((t for s, t in lines if s in ("title", "titre", "titel")), "") or next((t for _, t in lines if len(t) > 15), "")


def html(p):
    from lxml import html as web
    t = web.parse(str(p)).getroot()
    return " ".join((t.findtext(".//h1") or t.findtext(".//title") or "").split())


out = {}
for f in sys.argv[1:]:
    try:
        out[f] = {".pdf": pdf, ".xml": xml, ".docx": docx, ".html": html, ".htm": html}[Path(f).suffix.lower()](Path(f))[:220]
    except Exception:                                   # no title is not a reason to stop
        out[f] = ""
print(json.dumps(out, ensure_ascii=False))
