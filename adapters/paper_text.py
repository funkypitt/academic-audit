"""The paper's text in order, for an assistant with a small memory, and the statistics recomputed without AI.
paper_text.py FILE... [--more SUPPLEMENT...]  -> {"parts": [{"where", "text"}], "more": [...], "statcheck": {...}} on
the last line. PDF, publisher XML, Word and web pages."""
import json
import re
import subprocess
import sys
from pathlib import Path


def xml(p):
    from lxml import etree
    t = etree.parse(str(p), etree.XMLParser(recover=True, load_dtd=False, no_network=True, resolve_entities=False))
    for bad in t.xpath("//ref-list | //back//notes | //table-wrap//graphic"):
        bad.getparent().remove(bad)
    out = [("Abstract", " ".join(a.itertext())) for a in t.xpath("//article-meta/abstract")]
    for s in t.xpath("//body/sec | //body[not(sec)]"):
        title = " ".join((s.findtext("title") or "Text").split())
        blocks = s.xpath(".//p[not(ancestor::p)] | .//table-wrap//tr | .//title")
        out.append((title, "\n".join(" ".join(" ".join(b.itertext()).split()) for b in blocks)))
    return out


def pdf(p):
    import pymupdf
    out = []
    for n, page in enumerate(pymupdf.open(p), 1):
        text = re.sub(r"-\n(?=[a-z])", "", page.get_text("text", sort=False))
        out.append((f"p. {n}", text))
        if re.search(r"(?m)^\s*(References|REFERENCES|Bibliography|Literature Cited)\s*$", text):
            break
    return out


def docx(p):
    import docx as word
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    out, title, lines = [], "Text", []
    for el in word.Document(str(p)).element.body.iterchildren():
        if el.tag.endswith("}p"):
            x = Paragraph(el, None)
            head = el.find(".//{*}pStyle")
            if head is not None and str(head.get(head.keys()[0], "")).lower().startswith(("heading", "titre", "title")) and x.text.strip():
                out.append((title, "\n".join(lines)))
                title, lines = x.text.strip()[:120], []
            elif x.text.strip():
                lines.append(x.text.strip())
        elif el.tag.endswith("}tbl"):
            for row in Table(el, None)._tbl.tr_lst:
                cells = [" ".join("".join(t.text or "" for t in c.iter("{*}t")).split()) for c in row.tc_lst]
                lines.append(" | ".join(cells))
    out.append((title, "\n".join(lines)))
    stop = next((n for n, (t, _) in enumerate(out) if re.match(r"(references|bibliography|literature cited)\s*$", t, re.I)), None)
    return out[:stop]


def html(p):
    from lxml import html as web
    t = web.parse(str(p)).getroot()
    for bad in t.xpath("//script | //style | //nav | //footer | //header"):
        bad.drop_tree()
    return [("Text", "\n".join(x.strip() for x in t.text_content().splitlines() if x.strip()))]


READERS = {".xml": xml, ".pdf": pdf, ".docx": docx, ".html": html, ".htm": html}
args = sys.argv[1:]
cut = args.index("--more") if "--more" in args else len(args)
files, others = [Path(f) for f in args[:cut]], [Path(f) for f in args[cut + 1:]]
best = next((f for f in files if f.suffix.lower() == ".xml"), files[0])
parts = READERS[best.suffix.lower()](best)
more = []
for f in others:
    try:
        more.append((f.name, "\n".join(t for _, t in READERS[f.suffix.lower()](f))[:400_000]))
    except Exception as e:                              # a supplement that cannot be read must not stop the paper
        more.append((f.name, f"[not read: {type(e).__name__}]"))
whole = "\n".join(t for _, t in parts)
r = subprocess.run([sys.executable, "-m", "forensic_metascience_ai_toolkit.cli", "tool", "run", "statcheck", "--json",
                    json.dumps({"text": whole})], capture_output=True, text=True, timeout=240)
found = re.search(r"\{.*\}", r.stdout, re.S)
try:
    stat = json.loads(found[0])
except (TypeError, ValueError):
    stat = {"success": False, "error": (r.stderr or r.stdout)[-300:]}
print(json.dumps({"parts": [{"where": w, "text": t} for w, t in parts if t.strip()],
                  "more": [{"where": w, "text": t} for w, t in more], "statcheck": stat},
                 ensure_ascii=False, default=str))
