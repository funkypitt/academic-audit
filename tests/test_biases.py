"""The collection of biases: complete names, valid searches, and nothing of the literature left out in silence.
WRITE=1 also writes docs/BIASES.md."""
import os
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import biases as b

ids = [x["id"] for x in b.BIASES]
assert len(ids) == len(set(ids))
for x in b.BIASES:
    assert len(x["names"]) == 6 and all(x["names"]) and len(set(x["names"])) > 3, x["id"]
    assert set(x["designs"]) <= set(b.DESIGNS) and x["toward"] in ("over", "under", "harms", "either"), x["id"]
    assert x["ask"].endswith(("?", ".")) and x["handled"], x["id"]
    re.compile(x["words"], re.I)
    assert not re.search(r"ivermectin|hydroxychloroquine|remdesivir|pfizer|moderna|fraud|conceal(ing)? the", x["ask"], re.I), x["id"]
asked = set()
for where, entries in b.LITERATURE.items():
    for name, to in entries.items():
        if to not in (b.NOT_ASKED, b.NOT_BIAS):
            assert set(to.split()) <= set(ids), (where, name, to)
            asked |= set(to.split())
assert len(b.LITERATURE["Catalogue of Bias"]) == 83, len(b.LITERATURE["Catalogue of Bias"])
assert all(len(b.for_design(d)) >= 8 for d in b.DESIGNS)
partisan = {i for w in b.PARTISAN for to in b.LITERATURE[w].values() if to not in (b.NOT_ASKED, b.NOT_BIAS) for i in to.split()}
assert partisan <= set(b.INDEPENDENT), ("no independent support", sorted(partisan - set(b.INDEPENDENT)))
assert set(b.INDEPENDENT) <= set(ids) and all(re.search(r"10\.\d{4,}/\S+", v) for v in b.INDEPENDENT.values())
if os.environ.get("WRITE"):
    out = ["# The collection of biases", "", b.__doc__.split("\n\n")[1].replace("\n", " "), "",
           f"{len(ids)} entries. Usual direction: *over* the effect looks larger than it is, *under* smaller, *harms* harms look rarer, "
           "*either* depends on the study.", "", "| Bias | Studies | Usual direction | Question asked | Counts as handled |", "|---|---|---|---|---|"]
    out += [f"| **{x['names'][0]}** | {', '.join(b.DESIGNS[d].split(',')[0].split(' or ')[0] for d in x['designs'])} | {x['toward']} | {x['ask']} | {x['handled']} |"
            for x in b.BIASES]
    names = {x["id"]: x["names"][0] for x in b.BIASES}
    out += ["", "## How it covers the literature", "", "Nothing here is a judgement on a paper: it shows where each bias of the literature is asked about."]
    for where, entries in b.LITERATURE.items():
        out += ["", f"### {where}", "", "| There | Here |", "|---|---|"]
        out += [f"| {n.replace('-', ' ') if 'Catalogue' in where else n} | {to if to in (b.NOT_ASKED, b.NOT_BIAS) else '; '.join(names[i] for i in to.split())} |" for n, to in entries.items()]
    out += ["", "## Questions suggested or sharpened by partisan sources", "",
            "A criticism is not kept because a partisan site makes it, nor dropped for that reason: it must stand on independent work of method.",
            "", "| Question | Independent support |", "|---|---|"] + [f"| {names[i]} | {v} |" for i, v in b.INDEPENDENT.items()]
    out += ["", "Left out of those pages on purpose:", ""] + [f"- {x};" for x in b.LEFT_OUT[:-1]] + [f"- {b.LEFT_OUT[-1]}."]
    out += ["", "## Sources", ""] + [f"- {s}" for s in b.SOURCES[:-1]]
    (root / "docs/BIASES.md").write_text("\n".join(out) + "\n", "utf-8")
assert not set(ids) - asked, sorted(set(ids) - asked)
print("ok", len(ids), "biases;", {d: len(b.for_design(d)) for d in b.DESIGNS})
