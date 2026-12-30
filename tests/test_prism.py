"""The three GraphPad Prism formats, from files made here: values, titles, texts, and what must be refused."""
import json
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from prism import read_prism  # noqa: E402

D = Path(tempfile.mkdtemp())
block = lambda kind, data: struct.pack("<HI", kind, len(data)) + data
title = lambda t: block(9, t.encode("cp1252") + b"\0")
page = lambda t, w=850, h=1100: title(t) + block(10, struct.pack("<II", w, h) + bytes(276))


def column(name, values):
    if any(isinstance(v, str) for v in values):
        store, cells = b"", []
        for v in values:
            cells.append((1, 0, float(len(v) << 16 | len(store))))
            store += v.encode("cp1252")
        after = block(243, bytes(56)) + block(17, struct.pack("<I", len(store)) + store)
    else:
        cells, after = [(0, 0, 0.) if v is None else (1, 40, v) for v in values], block(144, b"\0\0")
    return title(name) + block(16, struct.pack("<HI", 0, len(cells)) + b"".join(struct.pack("<IIf", *c) for c in cells)) + after


(D / "a.pzf").write_bytes(b"PCFFGRA4" + bytes(40) + page("PSA") + column("", ["solvent", "positive"]) + column("Before", [3.9, None, 2685])
                          + column("After", [1104, .53]) + page("Normalize of PSA", 1000, 1000) + column("Before", [1, 2])
                          + page("PSA") + column("Before", [7, 8]))
got = read_prism(D / "a.pzf")
assert [t["title"] for t in got] == ["PSA", "PSA (2)"], got           # Prism's own page is left out, the twin name kept apart
assert got[0]["header"] == ["col1", "Before", "After"] and got[0]["rows"] == [["solvent", 3.9, 1104], ["positive", None, .53], [None, 2685, None]], got

(D / "b.pzfx").write_text("""<?xml version="1.0"?><GraphPadPrismFile xmlns="http://graphpad.com/prism/Prism.htm">
<Table ID="T0"><Title>Doses <b>of</b> X</Title><RowTitlesColumn><Subcolumn><d>low</d><d>high</d></Subcolumn></RowTitlesColumn>
<XColumn Subcolumns="1"><Title>Dose</Title><Subcolumn><d>1e-9</d><d>2</d></Subcolumn></XColumn>
<YColumn Subcolumns="2"><Title>A</Title><Subcolumn><d>5.2</d><d/></Subcolumn><Subcolumn><d Excluded="1">6*</d><d>7,5</d></Subcolumn></YColumn>
</Table></GraphPadPrismFile>""", "utf-8")
assert read_prism(D / "b.pzfx") == [{"title": "Doses of X", "header": ["Row", "Dose", "A · 1", "A · 2"],
                                     "rows": [["low", 1e-9, 5.2, 6.0], ["high", 2.0, None, 7.5]]}], read_prism(D / "b.pzfx")

with zipfile.ZipFile(D / "c.prism", "w") as z:
    put = lambda name, x: z.writestr(name, x if isinstance(x, str) else json.dumps(x))
    put("document.json", {"sheets": {"data": ["S1", "S2"]}})
    put("data/sheets/S1/sheet.json", {"title": "Growth", "table": {"uid": "T1", "format": "grouped", "rowTitlesDataSet": "R", "dataSets": ["Y"]}})
    put("data/sheets/S2/sheet.json", {"title": "ANOVA of Growth", "table": {"uid": "T2", "format": "view", "dataSets": ["Y"]}})
    put("data/sets/R.json", {"replicates": [{}]})
    put("data/sets/Y.json", {"title": "control", "replicate ranges": [{"range": "0"}, {"range": "1~2"}]})
    put("data/tables/T1/data.csv", "7,1.5,2,3\n14,4,,6\n")
    put("data/tables/T2/data.csv", "F,170.3\n")
assert read_prism(D / "c.prism") == [{"title": "Growth", "header": ["Row", "control · 1", "control · 2", "control · 3"],
                                      "rows": [[7, 1.5, 2, 3], [14, 4, None, 6]]}], read_prism(D / "c.prism")

for name, data in (("d.pzf", b"PCFFGRA4" + bytes(500)), ("e.prism", b"module M"), ("f.pzf", b"PCFFGRA4" + bytes(9) + page("X of Y", 1000, 1000) + column("A", [1]))):
    (D / name).write_bytes(data)                       # said unreadable, never empty and silent
    try:
        read_prism(D / name)
    except ValueError:
        continue
    raise AssertionError(name)
print("ok")
