"""Is the reviewer's calculator there, and is it shut in? For --self-test.
calculator.py FOLDER -> {"sandbox", "calculates", "network", "writes_outside", "starts_programs"} on the last line."""
import json
import sys
from pathlib import Path

from forensic_metascience_ai_toolkit.run_script import run_python_script

outside = Path(sys.argv[1]).resolve().parent / "escaped.txt"
r = run_python_script(f"""
import json, socket, subprocess
import numpy as np
from scipy import stats
out = {{"calculates": round(float(stats.t.sf(2.20, 28) * 2), 4) == 0.0362 and int(np.arange(5).sum()) == 10}}
def works(act):
    try:
        act()
        return True
    except Exception:
        return False
out["network"] = works(lambda: socket.create_connection(("1.1.1.1", 443), 4).close())
works(lambda: open({str(outside)!r}, "w").write("x"))
out["starts_programs"] = works(lambda: subprocess.run(["/usr/bin/true"], check=True))
open("inside.txt", "w").write("x")
print(json.dumps(out))
""", "self_test", 60, sys.argv[1])
try:
    out = json.loads(r["stdout"].strip().splitlines()[-1])
except (KeyError, IndexError, ValueError):
    out = {"error": (r.get("error") or r.get("stderr") or "")[-1500:]}
# Seen from here: on Linux the script has a /tmp of its own, where writing harms nobody.
print(json.dumps({"sandbox": r.get("sandbox"), "writes_outside": outside.exists(), **out}))
outside.unlink(missing_ok=True)
