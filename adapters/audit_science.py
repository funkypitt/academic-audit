"""Audit Science (marcusbuffett/science-audit, MIT): its whole chain of scanners on one folder.
audit_science.py SOURCE PICTURES FILE...  -> {"signals": [...], "gaps": [...]} on the last line."""
import json
import os
import re
import shutil
import sys
import tempfile
import types
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
source, pictures, files = Path(sys.argv[1]), Path(sys.argv[2]), [Path(f) for f in sys.argv[3:]]
sys.path[:0] = [str(source), str(source / "python")]
# Its queue talks to a database; scan() itself never does, but the module imports the driver.
for name in ("psycopg", "psycopg.rows", "psycopg.types", "psycopg.types.json"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["psycopg.rows"].dict_row = sys.modules["psycopg.types.json"].Jsonb = None
binary = next((p for p in (source / "bin", source / "target/release") if any(p.glob("science-audit-scanners*"))), None)
gaps = []


def pairs(hit):
    """[((figure, box), (figure, box))]: the two regions of an image signal and of its further examples."""
    found = []
    for h in [hit, *(hit.get("other_examples") or [])]:
        e = h.get("evidence_json") or {}
        if isinstance(e, str):
            try:
                e = json.loads(e)
            except ValueError:
                e = {}
        a, b = h.get("a"), h.get("b")
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b) == 2:
            two = tuple(map(tuple, (a, b)))
        else:
            fig = e.get("figure")
            two = ((e.get("figure_a") or fig, e.get("box_a") or e.get("source_box")),
                   (e.get("figure_b") or fig, e.get("box_b") or e.get("dest_box")))
        if all(isinstance(f, str) and isinstance(x, (list, tuple)) and len(x) == 4 for f, x in two) and two not in found:
            found.append(two)
    return found[:5]


def side_by_side(found, root, to):
    """Each pair on its row, 1A beside 1B, with a little of what surrounds it."""
    import cv2
    import numpy as np
    rows = []
    for n, two in enumerate(found, 1):
        row, height = np.full((250, 860, 3), 255, np.uint8), 0
        for k, (fig, box) in enumerate(two):
            g = cv2.imread(str(root / fig))
            if g is None:
                return False
            x, y, w, h = map(int, box)
            m = max(6, int(.12 * max(w, h)))
            c = g[max(0, y - m):y + h + m, max(0, x - m):x + w + m]
            if not c.size:
                return False
            z = min(400 / c.shape[1], 210 / c.shape[0], 4)
            c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
            left = 10 + k * 430
            row[32:32 + c.shape[0], left:left + c.shape[1]] = c
            cv2.putText(row, f"{n}{'AB'[k]}", (left, 24), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 0, 0), 2, cv2.LINE_AA)
            height = max(height, 40 + c.shape[0])
        rows.append(row[:height])
    return bool(rows) and cv2.imwrite(str(to), np.vstack(rows))


def figure_name(f):
    """0_Smith_2020_p5_71.png, taken out of a PDF by panels.py -> "Smith_2020, p. 5"."""
    m = re.match(r"\d+_(.+)_p(\d+)_\d+\.png$", f)
    return f"{m[1]}, p. {m[2]}" if m else f


with tempfile.TemporaryDirectory(prefix="aa-") as d:
    root = Path(d) / "paper"
    root.mkdir()
    for f in files:
        shutil.copy(f, root / re.sub(r"\s+", "_", f.name))
    empty = Path(d) / "genes.fa"
    empty.write_text(">none\nACGT\n")
    os.environ["GENCODE"] = str(empty)          # gene names are not checked without the human reference
    gaps.append("gene_reference")
    from batch_scanner import worker
    if binary:
        os.environ["PATH"] = f"{binary}{os.pathsep}{os.environ['PATH']}"
    else:
        worker.rust = lambda root, fast=False: []
        gaps.append("compiled_scanners")
    # Looked up over the network by title or number: not without the person asking for it.
    hits = worker.scan(root)
    pictures.mkdir(parents=True, exist_ok=True)
    for n, h in enumerate(hits):
        two = pairs(h)
        if two and side_by_side(two, root, pictures / f"science_{n}.png"):
            h["_picture"], h["_figures"] = str(pictures / f"science_{n}.png"), sorted({figure_name(f) for p in two for f, _ in p})

# Reagent rules compare with the gene reference, which is not there.
NEEDS_GENES = {"wrong_gene_primers", "wrong_gene_knockdown"}
out = []
for h in hits:
    if h.get("rule") in NEEDS_GENES:
        continue
    names = {str(x) for x in (h.get("asset"), h.get("file"), h.get("b_asset")) if x}
    ev = {k: v for k, v in h.items() if k not in ("module", "asset", "file", "b_asset", "score", "rule", "_picture", "_figures")}
    out.append({"kind": h["rule"], "files": sorted(names) or h.get("_figures", []), "picture": h.get("_picture"), "score": h.get("score"),
                "evidence": json.loads(json.dumps(ev, default=str))})
print(json.dumps({"signals": out, "gaps": gaps}, ensure_ascii=False, default=str))
