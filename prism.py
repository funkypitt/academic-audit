"""Reads the data tables of GraphPad Prism files: .pzfx (XML), .prism (a zip of JSON and CSV) and .pzf (binary).

Only what people typed or pasted is returned, never Prism's own results pages. The binary format is not documented by its
maker. Its blocks were worked out on 30 December 2026 from six public files of two laboratories: each is a type (2 bytes), a
length (4 bytes) and its contents. A column is a block of type 16 that holds a count n, then n records of 12 bytes: state
(0 when empty), width on screen, value as a 32-bit number. A block is taken only if its
length is exactly 12 n + 6. When a block of type 17 follows, the column is text.
"""
from __future__ import annotations

import csv
import io
import json
import struct
import zipfile
from pathlib import Path
from xml.etree import ElementTree

FORMATS = {".pzf", ".pzfx", ".prism"}


def read_prism(path) -> list[dict]:
    """[{"title", "header", "rows"}], one per data table that holds something."""
    path = Path(path)
    head = path.open("rb").read(8)
    if head[:2] == b"PK":
        found = _zipped(path)
    elif head[:4] == b"PCFF":
        found = _binary(path.read_bytes())
    elif head.lstrip(b"\xef\xbb\xbf \r\n\t")[:1] == b"<":
        found = _xml(path)
    else:
        raise ValueError("not a Prism file that can be read")
    out, names, left = [], {}, 0
    for title, columns, computed in found:
        left += computed
        columns = [(n, v) for n, v in columns if any(x is not None for x in v)]
        if not columns:
            continue
        title = " ".join(title.split()) or "Data"
        names[title] = names.get(title, 0) + 1
        header, seen = [], {}
        for k, (name, _) in enumerate(columns):
            name = " ".join(name.split()) or f"col{k + 1}"
            seen[name] = seen.get(name, 0) + 1
            header.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
        size = max(len(v) for _, v in columns)
        out.append({"title": title if names[title] == 1 else f"{title} ({names[title]})", "header": header,
                    "rows": [[v[i] if i < len(v) else None for _, v in columns] for i in range(size)]})
    if not out:
        raise ValueError(f"only {left} pages computed by Prism" if left else "no data table found in this Prism file")
    return out


def _value(text):
    """A number when it is one; Prism marks a value set aside with an asterisk."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        return float(text.rstrip("*").replace(",", ".") if text.count(",") == 1 and "." not in text else text.rstrip("*"))
    except ValueError:
        return text


def _sub(name, k, many):
    return f"{name} · {k + 1}".strip(" ·") if many else name


def _xml(path):
    tag = lambda e: e.tag.rsplit("}", 1)[-1]
    text = lambda e: "".join(e.itertext()) if e is not None else ""
    child = lambda e, name: next((x for x in e if tag(x) == name), None)
    for table in ElementTree.parse(path).getroot():
        if tag(table) not in ("Table", "HugeTable"):
            continue
        columns = []
        for c in table:
            if tag(c) not in ("XColumn", "YColumn", "RowTitlesColumn"):       # XAdvancedColumn repeats XColumn
                continue
            name = "Row" if tag(c) == "RowTitlesColumn" else text(child(c, "Title")) or ("X" if tag(c) == "XColumn" else "")
            subs = [s for s in c if tag(s) == "Subcolumn"]
            for k, s in enumerate(subs):
                cells = [d for d in s if tag(d) == "d"]
                columns.append((_sub(name, k, len(subs) > 1), [_value(text(d)) for d in cells]))
        yield text(child(table, "Title")), columns, 0


def _zipped(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if sum(i.file_size for i in z.infolist()) > 2_000_000_000:
            raise ValueError("too large once opened")

        def load(name):
            return json.loads(z.read(name)) if name in names else {}
        for uid in load("document.json").get("sheets", {}).get("data", []):
            sheet = load(f"data/sheets/{uid}/sheet.json")
            t = sheet.get("table") or {}
            if not t or t.get("format") == "view" or "ANALYSIS_VIEW" in (sheet.get("flags") or []):
                continue                                                       # a results page
            source = f"data/tables/{t.get('uid')}/data.csv"
            if source not in names:
                continue
            grid = list(csv.reader(io.StringIO(z.read(source).decode("utf-8-sig", "replace"))))
            width, header = max(map(len, grid), default=0), []
            for key in ("rowTitlesDataSet", "xDataSet", *(t.get("dataSets") or [])):
                known = key in ("rowTitlesDataSet", "xDataSet")
                if known and not t.get(key):
                    continue
                d = load(f"data/sets/{t[key] if known else key}.json")
                n = _parts(d)
                name = d.get("title") or {"rowTitlesDataSet": "Row", "xDataSet": "X"}.get(key, "")
                header += [_sub(_plain(name), k, n > 1) for k in range(n)]
            if len(header) != width:                                           # rather no name than a wrong one
                header = [""] * width
            yield sheet.get("title", ""), [(header[c], [_value(r[c]) if c < len(r) else None for r in grid])
                                           for c in range(width)], 0


def _plain(title) -> str:
    if isinstance(title, dict):
        title = title.get("text") or title.get("string") or ""
    return title if isinstance(title, str) else ""


def _parts(d: dict) -> int:
    if d.get("replicate ranges"):
        return max(int(p) for r in d["replicate ranges"] for p in str(r.get("range", "0")).replace("~", ",").split(",")) + 1
    return max(1, len(d.get("replicates") or []))


def _binary(b: bytes):
    def name_before(i):
        """The text of the title block that ends where the block at i starts."""
        for n in range(1, 400):
            at = i - 6 - n
            if at >= 0 and b[at:at + 2] == b"\x09\x00" and struct.unpack_from("<I", b, at + 2)[0] == n and b[i - 1] == 0:
                return b[at + 6:i - 1].decode("cp1252", "replace")
        return None
    def words_after(i, records):
        """The texts of a text column: a block of type 17 comes next, or one block further; each record then holds, in
        place of a value, the length of its text and where it starts."""
        for _ in range(8):
            if i + 6 > len(b):
                return None
            kind, size = struct.unpack_from("<HI", b, i)
            if kind == 17 and size >= 4:
                store, out = b[i + 10:i + 6 + size], []
                for k, _, v in records:
                    if k and not (0 <= v < 2 ** 32 and v == int(v)):
                        return None
                    n, start = divmod(int(v) if k else 0, 65536)
                    if start + n > len(store):
                        return None
                    out.append(store[start:start + n].split(b"\0")[0].decode("cp1252", "replace") or None)
                return out
            if kind in (9, 10, 16) or i + 6 + size > len(b):
                return None
            i += 6 + size
        return None
    marks, i = [], -1
    while (i := b.find(b"\x0a\x00", i + 1)) >= 0:
        if i + 14 > len(b):
            break
        size, wide, high = struct.unpack_from("<III", b, i + 2)
        title = name_before(i) if 240 <= size <= 400 and 200 <= wide <= 5000 and 200 <= high <= 5000 else None
        if title is not None:
            # results pages of Prism itself: "Normalize of X", "X:Curve". Anything else is kept, whatever its size on paper
            marks.append((i, "table", title, (wide, high) == (1000, 1000) and (" of " in title or ":" in title)))
    i = -1
    while (i := b.find(b"\x10\x00", i + 1)) >= 0:
        if i + 12 > len(b):
            break
        size, zero, n = struct.unpack_from("<IHI", b, i + 2)
        end = i + 6 + size
        if zero or size != 12 * n + 6 or end > len(b):
            continue
        name = name_before(i)
        if name is None:
            continue
        records = list(struct.iter_unpack("<IIf", b[i + 12:end]))
        if any(k > 7 for k, _, _ in records):
            continue
        marks.append((i, "column", name, records, words_after(end, records)))
        i = end - 1
    title, columns, computed = None, [], 0
    for _, kind, name, *data in [*sorted(marks, key=lambda m: m[0]), (0, "table", "", True)]:
        if kind == "table":
            if title is not None:
                yield title, columns, computed
                computed = 0
            computed += bool(data[0])
            title, columns = (None if data[0] else name), []
        elif title is not None:
            # seven figures are all that a 32-bit number holds: 3.9 and not 3.9000000953674316
            columns.append((name, data[1] or [float(f"{v:.7g}") if k & 5 else None for k, _, v in data[0]]))
