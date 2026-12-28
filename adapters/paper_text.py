"""The paper's text in order, for an assistant with a small memory, and the statistics recomputed without AI.
paper_text.py FILE...  -> {"parts": [{"where", "text"}], "statcheck": {...}} on the last line."""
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


files = [Path(f) for f in sys.argv[1:]]
best = next((f for f in files if f.suffix.lower() == ".xml"), files[0])
parts = xml(best) if best.suffix.lower() == ".xml" else pdf(best)
whole = "\n".join(t for _, t in parts)
r = subprocess.run([sys.executable, "-m", "forensic_metascience_ai_toolkit.cli", "tool", "run", "statcheck", "--json",
                    json.dumps({"text": whole})], capture_output=True, text=True, timeout=240)
found = re.search(r"\{.*\}", r.stdout, re.S)
try:
    stat = json.loads(found[0])
except (TypeError, ValueError):
    stat = {"success": False, "error": (r.stderr or r.stdout)[-300:]}
print(json.dumps({"parts": [{"where": w, "text": t} for w, t in parts if t.strip()], "statcheck": stat},
                 ensure_ascii=False, default=str))
