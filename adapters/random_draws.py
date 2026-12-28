"""rngdetect (Metascience Observatory, Apache-2.0): values that are the output of a seeded random generator.
random_draws.py INDEX OUT TABLE...  Smallest files first; what was not finished in time is named."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

index, out, files = sys.argv[1], Path(sys.argv[2]), sorted(map(Path, sys.argv[3:]), key=lambda p: p.stat().st_size)
exe, t0, signals, gaps = Path(sys.executable).with_name("rngdetect"), time.time(), [], []
for n, f in enumerate(files):
    left = 390 - (time.time() - t0)
    if left < 15:
        gaps += [f"{x.name}: not reached" for x in files[n:]]
        break
    to = out / str(n)
    try:
        subprocess.run([str(exe), "screen", str(f), "--out", str(to), "--jobs", "1", "--index", index,
                        "--margin-bits", "auto"], capture_output=True, timeout=min(left, 150), env=os.environ)
    except subprocess.TimeoutExpired:
        gaps.append(f"{f.name}: time limit")
        continue
    for r in to.glob("*.json"):
        d = json.loads(r.read_text("utf-8"))
        if d.get("error"):
            gaps.append(f"{f.name}: {d['error']}")
        for h in d.get("hits") or []:
            signals.append({"kind": "random_draw", "files": [f.name], "score": None, "evidence": {
                k: h.get(k) for k in ("locator", "family", "axis", "generator", "seed", "n", "role_hint", "margin_bits")}})
print(json.dumps({"signals": signals, "gaps": gaps}, ensure_ascii=False, default=str))
