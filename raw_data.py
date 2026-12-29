"""Raw-data checks: read every table of a file whole, return short findings.

Every finding is an anomaly to look at, never a verdict; each one carries its
numbers and its ordinary explanations. No model is called here.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy import stats

FORMATS = {".xls", ".xlsx", ".xlsm", ".csv", ".tsv", ".sav", ".dta"}


@dataclass
class Table:
    file: str
    sheet: str
    header: list[str]
    rows: list[list]                       # cells as read; row i is file line first_row+i
    first_row: int = 2
    fonts: list[list] | None = None        # same shape as rows, when the format has fonts
    numeric: dict[int, np.ndarray] = field(default_factory=dict)

    def __post_init__(self):
        for c in range(len(self.header)):
            v = np.array([_number(r[c]) if c < len(r) else np.nan for r in self.rows], float)
            if np.isfinite(v).sum() >= 20 and np.isfinite(v).sum() >= .5 * sum(
                    c < len(r) and not _empty(r[c]) for r in self.rows):
                self.numeric[c] = v


def _empty(x) -> bool:
    return x is None or x == "" or (isinstance(x, float) and x != x)   # SPSS and Stata blanks are NaN


def _number(x) -> float:
    if isinstance(x, bool) or x is None:
        return np.nan
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).strip())
    except ValueError:
        return np.nan


def _split(grid: list[list], fonts=None) -> tuple[list[str], list[list], int, list | None]:
    """Header = the first row with text in most of its filled cells."""
    for i, row in enumerate(grid[:15]):
        full = [x for x in row if x not in (None, "")]
        if len(full) >= 2 and sum(isinstance(x, str) and np.isnan(_number(x)) for x in full) > len(full) / 2:
            return ([str(x) if x not in (None, "") else f"col{j + 1}" for j, x in enumerate(row)],
                    grid[i + 1:], i + 2, fonts[i + 1:] if fonts else None)
    width = max(map(len, grid), default=0)
    return [f"col{j + 1}" for j in range(width)], grid, 1, fonts


def read(path: str | Path) -> list[Table]:
    path, out = Path(path), []
    kind = path.suffix.lower()
    if kind == ".xls":
        import xlrd
        book = xlrd.open_workbook(path, formatting_info=True)
        for s in book.sheets():
            if s.nrows:
                grid = [s.row_values(r) for r in range(s.nrows)]
                fonts = [[book.font_list[book.xf_list[x].font_index].name for x in
                          (s.cell_xf_index(r, c) for c in range(s.row_len(r)))] for r in range(s.nrows)]
                h, rows, first, f = _split(grid, fonts)
                out.append(Table(path.name, s.name, h, rows, first, f))
    elif kind in (".xlsx", ".xlsm"):
        import openpyxl
        for s in openpyxl.load_workbook(path, data_only=True).worksheets:
            grid, fonts = [], []
            for row in s.iter_rows():
                grid.append([c.value for c in row])
                fonts.append([c.font.name if c.font else None for c in row])
            if grid:
                h, rows, first, f = _split(grid, fonts)
                out.append(Table(path.name, s.title, h, rows, first, f))
    elif kind in (".csv", ".tsv"):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        try:
            dialect = csv.Sniffer().sniff(text[:8000], ",;\t|")
        except csv.Error:
            dialect = csv.excel_tab if kind == ".tsv" else csv.excel
        grid = list(csv.reader(text.splitlines(), dialect))
        h, rows, first, _ = _split(grid)
        out.append(Table(path.name, "", h, rows, first))
    elif kind in (".sav", ".dta"):
        import pyreadstat
        d, _ = (pyreadstat.read_sav if kind == ".sav" else pyreadstat.read_dta)(str(path))
        out.append(Table(path.name, "", [str(c) for c in d.columns], d.values.tolist(), 1))
    else:
        raise ValueError(f"unreadable format: {kind}")
    return out


def _finding(kind, t: Table, columns, numbers, innocent, rows=None) -> dict:
    return {"kind": kind, "file": t.file, "sheet": t.sheet, "columns": columns,
            "numbers": numbers, "innocent": innocent, "rows": rows or []}


def _is_index(v: np.ndarray) -> bool:
    """A counter, an identifier, evenly spaced values: uniform by construction."""
    u = np.unique(v)
    if len(u) < .98 * len(v):
        return False
    d = np.diff(u)
    return bool(np.median(d) > 0 and np.mean(np.isclose(d, np.median(d), rtol=1e-6)) > .5)


def flat_with_hard_stop(t: Table) -> list[dict]:
    """A measured quantity spread evenly from about 0 to a round ceiling."""
    out, tried = [], {}
    cols = [c for c, v in t.numeric.items() if np.isfinite(v).sum() >= 300]
    cols = [c for c in cols if not LABEL.search(t.header[c])]
    for c in cols:
        tried[(t.header[c],)] = t.numeric[c]
    for i, a in enumerate(cols):
        for b in cols[i + 1:i + 6]:
            d = t.numeric[b] - t.numeric[a]
            d = d[np.isfinite(d)]
            if len(d) >= 300 and (d >= 0).mean() > .995:
                tried[(t.header[b], "minus", t.header[a])] = d
    for name, v in tried.items():
        v = v[np.isfinite(v)]
        if len(np.unique(v)) < 200 or v.min() < 0 or _is_index(v):
            continue
        top = v.max()
        step = 10 ** np.floor(np.log10(top)) / 2
        ceiling = np.ceil(top / step) * step
        # n uniform draws end within about ceiling/n of the ceiling.
        if ceiling - top > 8 * ceiling / len(v):
            continue
        p = stats.kstest(v, "uniform", (0, ceiling)).pvalue
        if p > .05:
            out.append(_finding("flat_with_hard_stop", t, list(name), {
                "n": len(v), "min": float(v.min()), "max": float(top), "ceiling": float(ceiling),
                "ks_p": round(float(p), 3),
                "tenths": [int(x) for x in np.histogram(v, bins=10, range=(0, ceiling))[0]]},
                ["the column is a random draw by design", "values were rescaled to ranks or percentiles"]))
    return out


def rounding_vanishes(t: Table) -> list[dict]:
    """Two readings of the same quantity, one rounded by people, one not."""
    out = []
    cols = [c for c, v in t.numeric.items() if np.nanmedian(np.abs(v)) >= 1000 and np.isfinite(v).sum() >= 300]
    share = {}
    for c in cols:
        v = t.numeric[c][np.isfinite(t.numeric[c])]
        if LABEL.search(t.header[c]) or _is_index(v) or len(np.unique(v)) < 50:
            continue
        if np.all(v == np.round(v)):
            share[c] = (np.mean(v % 100 == 0), len(v))
    for a in share:
        for b in share:
            if abs(a - b) > 3 or a == b:
                continue
            x, y = t.numeric[a], t.numeric[b]
            ok = np.isfinite(x) & np.isfinite(y) & (x > 0) & (y > 0)
            if ok.sum() < 300 or min(np.ptp(x[ok]), np.ptp(y[ok])) == 0 or np.corrcoef(np.log(x[ok]), np.log(y[ok]))[0, 1] < .5:
                continue
            (pa, na), (pb, nb) = share[a], share[b]
            if pa > .08 and pb < .02:
                out.append(_finding("rounding_vanishes", t, [t.header[a], t.header[b]], {
                    "round_hundreds_first": round(float(pa), 4), "round_hundreds_second": round(float(pb), 4),
                    "expected_by_chance": .01, "n": int(min(na, nb))},
                    ["one column was typed by people and the other read by a machine",
                     "one column is computed from others"]))
    return out


def mixed_fonts(t: Table) -> list[dict]:
    out = []
    if not t.fonts:
        return out
    for c in t.numeric:
        f = Counter(r[c] for r, v in zip(t.fonts, t.numeric[c]) if c < len(r) and np.isfinite(v) and r[c])
        if len(f) > 1 and f.most_common(2)[1][1] >= 5:
            out.append(_finding("mixed_fonts", t, [t.header[c]], {"fonts": dict(f)},
                                ["values were pasted from another file", "someone reformatted part of the sheet"]))
    return out


#: Names, not quantities: their digits mean nothing.
LABEL = re.compile(r"(^|[^a-z])(id|rownames?|index|year|date|code|zip|fips|policy|no)([^a-z]|$)|_id$|code$", re.I)
ID = re.compile(r"(^|[^a-z])(id|p#|pid|subj\w*|participant\w*|patient\w*|case|respondent)([^a-z]|$)", re.I)


def identifiers(t: Table) -> list[dict]:
    out = []
    for c, v in t.numeric.items():
        if c > 2 or not ID.search(t.header[c]):
            continue
        ok = np.where(np.isfinite(v))[0]
        x = v[ok]
        twice = [k for k, n in Counter(x).items() if n > 1]
        if twice and len(twice) <= .1 * len(set(x)):
            out.append(_finding("repeated_identifier", t, [t.header[c]],
                                {"repeated": [int(k) for k in twice[:20]], "n": len(x)},
                                ["a typing slip", "one person measured several times"],
                                [int(ok[i]) + t.first_row for i in range(len(x)) if x[i] in twice][:40]))
        # Rows off the longest ascending run inside each block of the other columns.
        for g in range(min(6, len(t.header))):
            if g == c:
                continue
            key = [str(t.rows[i][g]) if g < len(t.rows[i]) else "" for i in ok]
            blocks = [[0]]
            for i in range(1, len(key)):
                (blocks[-1].append(i) if key[i] == key[i - 1] else blocks.append([i]))
            if not 2 <= len(blocks) <= 8 or min(map(len, blocks)) < 12:
                continue
            off = [i for b in blocks for i in _off_order(x, b)]
            if off and len(off) <= .12 * len(x):
                out.append(_finding("rows_out_of_order", t, [t.header[c], t.header[g]],
                                    {"identifiers": [int(x[i]) for i in off], "n": len(x), "blocks": len(blocks)},
                                    ["rows were added or corrected by hand later", "identifiers were mistyped"],
                                    [int(ok[i]) + t.first_row for i in off]))
                break
    return out


def _off_order(x, block) -> list[int]:
    best, prev = {}, {}
    for i in block:                         # longest non-decreasing subsequence, blocks are small
        best[i], prev[i] = 1, None
        for j in block:
            if j >= i:
                break
            if x[j] <= x[i] and best[j] + 1 > best[i]:
                best[i], prev[i] = best[j] + 1, j
        if len(block) > 2000:
            return []
    k, keep = max(best, key=best.get), set()
    while k is not None:
        keep.add(k)
        k = prev[k]
    return [i for i in block if i not in keep]


def copied_blocks(t: Table, length: int = 5) -> list[dict]:
    """The same run of rows twice, in columns with many different values."""
    rich = [c for c, v in t.numeric.items() if len(np.unique(v[np.isfinite(v)])) >= max(15, .5 * np.isfinite(v).sum())
            and not _is_index(v[np.isfinite(v)])]
    if len(rich) < 2 or len(t.rows) < 2 * length:
        return []
    m = np.column_stack([t.numeric[c] for c in rich])
    seen, hits = defaultdict(list), []
    for i in range(len(m) - length + 1):
        w = m[i:i + length]
        if np.isfinite(w).all() and len(np.unique(w)) > length:
            seen[w.tobytes()].append(i)
    for at in seen.values():
        if len(at) > 1 and at[1] - at[0] >= length:
            hits.append((at[0], at[1]))
    if not hits:
        return []
    hits.sort()
    a, b = hits[0]
    n = length + sum(1 for k, h in enumerate(hits[1:], 1) if h == (a + k, b + k))
    return [_finding("copied_block", t, [t.header[c] for c in rich],
                     {"rows_in_block": n, "first_at": a + t.first_row, "again_at": b + t.first_row},
                     ["a file was merged twice", "repeated export of the same records"],
                     [a + t.first_row, b + t.first_row])]


CHECKS = (flat_with_hard_stop, rounding_vanishes, mixed_fonts, identifiers, copied_blocks)


def shown(f: dict, t: Table) -> dict:
    """Adds the cells a finding speaks of, so that the reader sees them without opening the file."""
    rows = [r - t.first_row for r in f["rows"]]
    if f["kind"] == "copied_block":
        n = min(f["numbers"]["rows_in_block"], 5)
        rows = [r + k for r in rows for k in range(n)]
    if not rows:
        return f
    named = [t.header.index(c) for c in f["columns"] if c in t.header]
    cols = (named + [c for c in range(len(t.header)) if c not in named])[:8]
    f["extract"] = {"header": [t.header[c] for c in cols],
                    "rows": [[r + t.first_row] + ["" if c >= len(t.rows[r]) or _empty(t.rows[r][c]) else str(t.rows[r][c])[:24]
                                                  for c in cols] for r in rows[:14] if 0 <= r < len(t.rows)]}
    return f


def check(path) -> dict:
    """{'file', 'state': read|unreadable, 'tables', 'findings'}: never silent."""
    try:
        tables = read(path)
    except Exception as e:                  # the file list must say so, whatever the cause
        return {"file": Path(path).name, "state": "unreadable", "why": f"{type(e).__name__}: {e}"[:200],
                "tables": [], "findings": []}
    return {"file": Path(path).name, "state": "read",
            "tables": [{"sheet": t.sheet, "rows": len(t.rows), "columns": len(t.header)} for t in tables],
            "samples": [{"sheet": t.sheet, "header": t.header[:40], "first_rows": [r[:40] for r in t.rows[:8]]}
                        for t in tables[:6]],
            "findings": [shown(f, t) for t in tables for c in CHECKS for f in c(t)]}


def convert(path, folder) -> list[str]:
    """CSV copies of what the review engine cannot open; the original is never touched."""
    out = []
    for t in read(path):
        name = re.sub(r"[^\w.-]+", "_", Path(path).stem + (f"_{t.sheet}" if t.sheet else "")) + ".csv"
        with open(Path(folder) / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(t.header)
            w.writerows([["" if _empty(x) else x for x in r] for r in t.rows])
        out.append(name)
    return out


if __name__ == "__main__":
    # raw_data.py [--convert FOLDER] FILE...  -> one JSON object per line, one line per file
    import warnings
    warnings.filterwarnings("ignore")
    args, into = sys.argv[1:], None
    if args[:1] == ["--convert"]:
        into, args = args[1], args[2:]
    for p in args:
        result = check(p)
        if into and result["state"] == "read" and Path(p).suffix.lower() in (".xls", ".sav", ".dta"):
            result["converted"] = convert(p, into)
        print(json.dumps(result, ensure_ascii=False, default=str), flush=True)
