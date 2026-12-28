"""Metascience Observatory image analysis: duplicated panels and regions, on this computer, without AI.
images.py OUT PDF [SUPPLEMENT.pdf ...] [--loose FOLDER]  -> {"signals": [...], "gaps": [...]} on the last line."""
import json
import os
import subprocess
import sys
from pathlib import Path

args = sys.argv[1:]
loose = None
if "--loose" in args:
    i = args.index("--loose")
    loose = args[i + 1]
    del args[i:i + 2]
out, main, more = Path(args[0]), args[1], args[2:]
out.mkdir(parents=True, exist_ok=True)
argv = [sys.executable, "-W", "ignore", "-m", "metascience_observatory_image_analysis", "detect", main, "--montage",
        "--copy-move", "--out-dir", str(out), "--output", str(out / "result.json"),
        "--image-workers", str(max(1, (os.cpu_count() or 2) // 3))]
for m in more:
    argv += ["--si-pdf", m]
if loose:
    argv += ["--paper-dir", loose, "--include-supplements"]
r = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                   env={**os.environ, "METASCIENCE_NO_DB_PUSH": "1"})
try:
    d = json.loads((out / "result.json").read_text("utf-8"))
except (OSError, ValueError):
    sys.exit(r.stdout[-3000:])
pictures = sorted((out / "review").glob("group_*.png"), key=lambda p: int(p.name.split("_")[1]))
signals = []
for n, g in enumerate(d.get("duplicate_groups", []), 1):
    if not g.get("duplication_evidence"):
        continue
    pic = next((p for p in pictures if p.name.startswith(f"group_{n}_")), None)
    signals.append({"kind": g["kind"], "files": sorted(set(g.get("sources") or [])), "score": None,
                    "picture": str(pic) if pic else None,
                    "evidence": {"figures": g.get("figure_labels"), "sentence": g.get("sentence"),
                                 "strength": g.get("severity_before_quarantine"),
                                 "attribution": g.get("figure_attribution"), "panels": g.get("panels")}})
gaps = [f"{t['tier']}" for t in d.get("tiers_not_run", [])]
print(json.dumps({"signals": signals, "gaps": gaps, "panels": d.get("n_panels", 0),
                  "compared": d.get("n_eligible", 0)}, ensure_ascii=False, default=str))
