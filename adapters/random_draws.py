"""rngdetect (Metascience Observatory, Apache-2.0): values that are the output of a seeded random generator.
random_draws.py INDEX OUT TABLE...  Smallest files first; what was not finished in time is named."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

index, out, files = sys.argv[1], Path(sys.argv[2]), sorted(map(Path, sys.argv[3:]), key=lambda p: p.stat().st_size)
exe, t0, signals, gaps = Path(sys.executable).with_name("rngdetect"), time.time(), [], []


def screen(job):
    n, f = job
    left = 240 - (time.time() - t0)
    if left < 15:
        gaps.append(f"{f.name}: not reached")
        return
    to = out / str(n)
    try:
        subprocess.run([str(exe), "screen", str(f), "--out", str(to), "--jobs", "1", "--index", index,
                        "--margin-bits", "auto"], capture_output=True, timeout=min(left, 120), env=os.environ)
    except subprocess.TimeoutExpired:
        gaps.append(f"{f.name}: time limit")
        return
    for r in to.glob("*.json"):
        d = json.loads(r.read_text("utf-8"))
        if d.get("error"):
            gaps.append(f"{f.name}: {d['error']}")
        for h in d.get("hits") or []:
            signals.append({"kind": "random_draw", "files": [f.name], "score": None, "evidence": {
                k: h.get(k) for k in ("locator", "family", "axis", "generator", "seed", "n", "role_hint", "margin_bits")}})


with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 3))) as pool:
    list(pool.map(screen, enumerate(files)))
print(json.dumps({"signals": signals, "gaps": gaps}, ensure_ascii=False, default=str))
