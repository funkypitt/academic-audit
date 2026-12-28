"""Audit Science (marcusbuffett/science-audit, MIT): its whole chain of scanners on one folder.
audit_science.py SOURCE FILE...  -> {"signals": [...], "gaps": [...]} on the last line."""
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
source, files = Path(sys.argv[1]), [Path(f) for f in sys.argv[2:]]
sys.path[:0] = [str(source), str(source / "python")]
# Its queue talks to a database; scan() itself never does, but the module imports the driver.
for name in ("psycopg", "psycopg.rows", "psycopg.types", "psycopg.types.json"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["psycopg.rows"].dict_row = sys.modules["psycopg.types.json"].Jsonb = None
binary = next((p for p in (source / "bin", source / "target/release") if any(p.glob("science-audit-scanners*"))), None)
gaps = []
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

# Reagent rules compare with the gene reference, which is not there.
NEEDS_GENES = {"wrong_gene_primers", "wrong_gene_knockdown"}
out = []
for h in hits:
    if h.get("rule") in NEEDS_GENES:
        continue
    names = {str(x) for x in (h.get("asset"), h.get("file"), h.get("b_asset")) if x}
    ev = {k: v for k, v in h.items() if k not in ("module", "asset", "file", "b_asset", "score", "rule")}
    out.append({"kind": h["rule"], "files": sorted(names), "score": h.get("score"),
                "evidence": json.loads(json.dumps(ev, default=str))})
print(json.dumps({"signals": out, "gaps": gaps}, ensure_ascii=False, default=str))
