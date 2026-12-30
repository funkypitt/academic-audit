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

PRISM = {".pzf", ".pzfx", ".prism"}
FORMATS = {".xls", ".xlsx", ".xlsm", ".csv", ".tsv", ".sav", ".dta", *PRISM}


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
    elif kind in PRISM:
        from prism import read_prism
        out += [Table(path.name, t["title"], t["header"], t["rows"], 1) for t in read_prism(path)]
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


# ---- the same values in another order: inside a table, between sheets, between files ---------------------------

def _measured(t: Table) -> dict[int, np.ndarray]:
    """Columns precise enough for two equal values to mean something: name-like and counter-like ones are left out."""
    out = {}
    for c, v in t.numeric.items():
        x = v[np.isfinite(v)]
        if len(np.unique(x)) >= 15 and not LABEL.search(t.header[c]) and not ID.search(t.header[c]) and not _is_index(x):
            out[c] = v
    return out


def _by_chance(a: np.ndarray, b: np.ndarray) -> float:
    """Share of a's values that b would hold anyway: from how finely both are written, and from how often b holds the
    neighbours of a's values, one to five steps away."""
    both = np.concatenate([a, b])
    for places in range(7):
        if np.allclose(both, np.round(both, places), rtol=0, atol=10. ** -(places + 3)):
            break
    steps = np.diff(np.unique(np.round(both, places)))
    step = steps.min() if len(steps) else 1
    lo, hi = np.percentile(both, [5, 95])
    even = 1 - np.exp(-len(b) / max((hi - lo) / .9 / step, 1))
    near = np.round(b / step)
    beside = np.mean([np.isin(np.round(a / step) + k, near).mean() for k in range(-5, 6) if k])
    return float(max(even, beside))


def _follows(x: np.ndarray, y: np.ndarray) -> bool:
    """One column worked out from the other (a logarithm, another unit): together they say no more than one."""
    ok = np.isfinite(x) & np.isfinite(y)
    rho = stats.spearmanr(x[ok], y[ok]).statistic if ok.sum() >= 5 else np.nan
    return not np.isfinite(rho) or abs(rho) > .99


def _separate(every: np.ndarray, enough: int = 4) -> int:
    """How many columns, up to `enough`, cannot be worked out from the others: a body mass index adds nothing to a height
    and a weight. Judged on the rows filled in all the columns compared."""
    kept = []
    for c in range(every.shape[1]):
        m = every[np.isfinite(every[:, [*kept, c]]).all(axis=1)]
        if len(m) < 10:
            continue
        new = not any(_follows(m[:, k], m[:, c]) for k in kept)
        for x in (m, np.log(m) if (m[:, [*kept, c]] > 0).all() else None):
            if new and kept and x is not None and len(x) > 3 * len(kept) + 3 and np.ptp(x[:, c]) > 0:
                base = np.column_stack([np.ones(len(x)), x[:, kept]])
                left = x[:, c] - base @ np.linalg.lstsq(base, x[:, c], rcond=None)[0]
                new = left.var() > .002 * x[:, c].var()
        if new:
            kept.append(c)
            if len(kept) == enough:
                break
    return len(kept)


def _mixed(i: np.ndarray, j: np.ndarray) -> bool:
    """Do the places i and j of the same things follow another order? A cut, a merge, a reversal or a swap do not count."""
    if len(i) < 5:
        return False
    rho = stats.spearmanr(i, j).statistic
    return bool(np.isfinite(rho) and abs(rho) < .5)


def _once(v: np.ndarray) -> dict[float, int]:
    """Where each value stands that occurs a single time."""
    u, at, n = np.unique(v, return_index=True, return_counts=True)
    return {float(x): int(k) for x, k, m in zip(u, at, n) if m == 1 and np.isfinite(x)}


def _sorted(v: np.ndarray) -> bool:
    x = v[np.isfinite(v)]
    d = np.diff(x)
    return bool((d >= 0).mean() > .98 or (d <= 0).mean() > .98)


def _candidates(cols: list) -> dict[tuple[int, int], int]:
    """Pairs of columns with at least 5 values in common, without comparing each with all the others."""
    kept = [np.unique(v[np.isfinite(v)]) for _, _, v in cols]
    values, owner = np.concatenate(kept), np.repeat(np.arange(len(kept)), [len(k) for k in kept])
    if len(values) > 600000:                          # very large files: the same tenth, or hundredth, of the values everywhere
        part = np.abs(np.frombuffer(np.round(values, 9).tobytes(), np.uint64) * np.uint64(11400714819323198485) >> np.uint64(40))
        keep = part % (len(values) // 300000) == 0
        values, owner = values[keep], owner[keep]
    order = np.argsort(values, kind="stable")
    values, owner = values[order], owner[order]
    count = Counter()
    for g in np.split(owner, np.flatnonzero(np.diff(values)) + 1):
        if 2 <= len(g) <= 40:
            count.update((int(a), int(b)) for n, a in enumerate(g) for b in g[n + 1:])
    return {k: n for k, n in count.items() if n >= 5}


def _twins(t: Table, u: Table, pairs: list[tuple[int, int]]):
    """(rows of t, rows of u, columns that agree, every pair seen): the same rows again, although some of their columns may differ.

    Two columns at a time, against what chance gives: rows agreeing in both, when agreeing in one says nothing of the other."""
    best, own, every = None, t is u, set()
    pairs = pairs[:12]
    sizes = len(t.rows) * (len(t.rows) - 1) / 2 if own else len(t.rows) * len(u.rows)
    least = max(5, .05 * min(len(t.rows), len(u.rows)))

    def meet(a, b):
        x, y = _where(np.column_stack([t.numeric[c] for c in a])), None if own else _where(np.column_stack([u.numeric[c] for c in b]))
        if own:
            return sum(len(g) * (len(g) - 1) / 2 for g in x.values()), [g for g in x.values() if len(g) == 2]
        both = x.keys() & y.keys()
        return sum(len(x[k]) * len(y[k]) for k in both), [(x[k][0], y[k][0]) for k in both if len(x[k]) == len(y[k]) == 1]
    alone = [meet([a], [b])[0] for a, b in pairs]
    for k, p in enumerate(pairs):
        for m in range(k):
            q = pairs[m]
            if min(alone[k], alone[m]) < least or _follows(t.numeric[p[0]], t.numeric[q[0]]):
                continue
            _, twins = meet([p[0], q[0]], [p[1], q[1]])
            n = len(twins)
            # rows that agree in one column alone: few of them, and two columns are enough; else a third must agree
            sharp = max(alone[k], alone[m]) <= 1.5 * n
            if n >= least and (sharp or len(pairs) > 2) and n >= 10 * max(alone[k] - n, 0) * max(alone[m] - n, 0) / sizes:
                every |= {tuple(x) for x in twins}
                if best and n <= len(best):
                    continue
                best, two = twins, sharp
    if not best and len(pairs) >= 4 and _separate(np.column_stack([t.numeric[a] for a, _ in pairs])) >= 4:
        # coarse measures: rows equal in everything, while next to none are equal in everything but one
        total, twins = meet([a for a, _ in pairs], [b for _, b in pairs])
        if len(twins) >= least:
            almost = sum(meet([a for a, _ in pairs if a != x], [b for a, b in pairs if a != x])[0] - total for x, _ in pairs)
            if almost <= .2 * len(twins):
                best, two, every = twins, True, {tuple(x) for x in twins}
    if not best:
        return np.array([], int), np.array([], int), [], every
    i, j = np.array(sorted(best)).T

    def agree(p):                                              # where both cells are filled
        x, y = t.numeric[p[0]][i], u.numeric[p[1]][j]
        both = np.isfinite(x) & np.isfinite(y)
        return both.sum() >= 5 and np.mean(x[both] == y[both]) > .8
    same = [p for p in pairs if agree(p)]
    if not two and _separate(np.column_stack([t.numeric[a] for a, _ in same])) < 3:
        return np.array([], int), np.array([], int), [], every
    return i, j, same, every


def _where(m: np.ndarray) -> dict[bytes, list[int]]:
    out = defaultdict(list)
    for i in np.flatnonzero(np.isfinite(m).all(axis=1)):
        out[(m[i] + 0.).tobytes()].append(int(i))
    return out


def _same_person(t: Table, u: Table, i, j) -> bool:
    """A participant number, or any label of its own to each row, says openly that the rows are the same ones."""
    def names(x, rows):
        for c in range(min(len(x.header), 60)):
            v = [str(x.rows[r][c]).strip() if c < len(x.rows[r]) and not _empty(x.rows[r][c]) else "" for r in rows]
            if len(set(v)) > .8 * len(v) and "" not in v and (
                    c not in x.numeric or ID.search(x.header[c]) or _is_index(x.numeric[c])):
                yield v
    there = list(names(u, j))
    return any(np.mean([p == q for p, q in zip(v, w)]) > .5 for v in names(t, i) for w in there)


def _name(t: Table, *cs) -> str:
    return " · ".join(x for x in (t.file, t.sheet, *(t.header[c] for c in cs)) if x)


def _moved(kind, t, u, pairs, i, j, of) -> dict:
    """The finding, with a few of its rows side by side."""
    f = _finding(kind, t, list(dict.fromkeys([t.header[a] for a, _ in pairs] + [u.header[b] for _, b in pairs]))[:12],
                 {"shared": len(i), "of": int(of), "first": _name(t, *([pairs[0][0]] if kind == "shuffled_values" else [])),
                  "second": _name(u, *([pairs[0][1]] if kind == "shuffled_values" else []))},
                 ["the same measurements were sorted or drawn again on purpose", "both tables describe the same people"])
    f["files"] = list(dict.fromkeys([t.file, u.file]))
    rows = []
    for a, b in list(zip(i, j))[:5]:
        for n, (x, r) in enumerate(((t, a), (u, b))):
            rows.append([f"{'AB'[n]} {r + x.first_row}"] + [str(x.rows[r][p[n]])[:24] for p in pairs[:7]])
    f["extract"] = {"header": [t.header[a] if t.header[a] == u.header[b] else f"{t.header[a]} / {u.header[b]}" for a, b in pairs[:7]],
                    "rows": rows}
    return f


def _whole_rows(t: Table, i, j) -> tuple[np.ndarray, np.ndarray]:
    """For each pair of rows, how many filled columns agree and how many do not, numbers and counters of rows aside."""
    cols = [c for c in range(len(t.header)) if not ID.search(t.header[c]) and not re.search(r"^(row ?names?|index|no)$", t.header[c], re.I)
            and not (c in t.numeric and _is_index(t.numeric[c]))]
    cell = lambda r, c: None if c >= len(t.rows[r]) or _empty(t.rows[r][c]) else str(t.rows[r][c]).strip()
    alike, unlike = [], []
    for a, b in zip(i, j):
        pairs = [(cell(a, c), cell(b, c)) for c in cols]
        alike.append(sum(x == y and x is not None for x, y in pairs))
        unlike.append(sum(x != y for x, y in pairs))
    return np.array(alike), np.array(unlike)


def shuffled_rows(t: Table) -> list[dict]:
    """Rows of one table that come back further down, not next to each other and not as a block."""
    cols = list(_measured(t))
    if len(cols) < 2 or copied_blocks(t):
        return []
    i, j, same, every = _twins(t, t, [(c, c) for c in cols])
    if len(i) < 5:
        return []
    a, b = np.array(sorted(every)).T                           # an empty cell may hide a pair from some columns, not from all
    alike, unlike = _whole_rows(t, a, b)
    whole = (unlike <= 1) & (alike >= 5)                       # not some measures: the entire records
    if whole.sum() >= max(5, .5 * len(i)) and _separate(np.column_stack([t.numeric[a] for a, _ in same])) >= 3:
        i, j = a[whole], b[whole]
        f = _moved("repeated_rows", t, t, same, i, j, len(t.rows))
        f["numbers"] |= {"alike": int(np.median(alike[whole])), "filled": int(np.median((alike + unlike)[whole]))}
        f["rows"] = [int(x) + t.first_row for pair in zip(i, j) for x in pair][:80]
        return [f]
    if not _mixed(i, j) or _same_person(t, t, i, j):
        return []
    return [_moved("shuffled_rows", t, t, same, i, j, len(t.rows))]


def shuffled_between(tables: list[Table]) -> list[dict]:
    """One column that holds another's values, or one table that holds another's rows, in a different order."""
    cols = [(n, c, v) for n, t in enumerate(tables) for c, v in _measured(t).items()]
    if len(cols) < 2:
        return []
    near = defaultdict(list)
    for (a, b), n in _candidates(cols).items():
        near[cols[a][0], cols[b][0]].append((n, a, b))
    out = []
    for (n, m), found in sorted(near.items()):
        t, u, pairs, alone = tables[n], tables[m], [], []
        same_name = lambda x: t.header[cols[x[1]][1]] == u.header[cols[x[2]][1]]
        for _, a, b in sorted(found, key=lambda x: (not same_name(x), -x[0])):
            x, y = cols[a][2], cols[b][2]
            p, q = np.unique(x[np.isfinite(x)]), np.unique(y[np.isfinite(y)])
            common, chance = len(np.intersect1d(p, q)), max(_by_chance(p, q), _by_chance(q, p))
            if n != m and (chance < .5 or same_name((0, a, b))) and cols[a][1] not in [z[0] for z in pairs] and cols[b][1] not in [z[1] for z in pairs]:
                pairs.append((cols[a][1], cols[b][1]))
            if chance < .1 and common >= max(15, .8 * min(len(p), len(q))) and not _sorted(x) and not _sorted(y):
                at, to = _once(x), _once(y)
                both = sorted((at[k], to[k]) for k in at.keys() & to.keys())
                if len(both) >= 10:
                    i, j = np.array(both).T
                    if _mixed(i, j) and not (n != m and _same_person(t, u, i, j)):
                        alone.append(_moved("shuffled_values", t, u, [(cols[a][1], cols[b][1])], i, j, min(len(p), len(q))))
        if len(pairs) >= 2:
            i, j, same, _ = _twins(t, u, pairs)
            if len(i) >= 5:                            # the rows themselves are the same: say that, not column by column
                if _mixed(i, j) and not _same_person(t, u, i, j):
                    out.append(_moved("shuffled_rows", t, u, same, i, j, min(len(t.rows), len(u.rows))))
                continue
        out += alone[:3]
    return out


CHECKS = (flat_with_hard_stop, rounding_vanishes, mixed_fonts, identifiers, copied_blocks, shuffled_rows)


def shown(f: dict, t: Table) -> dict:
    """Adds the cells a finding speaks of, so that the reader sees them without opening the file."""
    if "extract" in f:
        return f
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


def check(path, keep: list | None = None) -> dict:
    """{'file', 'state': read|unreadable, 'tables', 'findings'}: never silent."""
    try:
        tables = read(path)
    except Exception as e:                  # the file list must say so, whatever the cause
        return {"file": Path(path).name, "state": "unreadable", "why": f"{type(e).__name__}: {e}"[:200],
                "tables": [], "findings": []}
    if keep is not None:
        keep += tables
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
    # raw_data.py [--convert FOLDER] FILE...  -> one JSON object per line, one line per file, then what files share
    import warnings
    warnings.filterwarnings("ignore")
    args, into = sys.argv[1:], None
    if args[:1] == ["--convert"]:
        into, args = args[1], args[2:]
    every = []
    for p in args:
        result = check(p, every)
        if into and result["state"] == "read" and Path(p).suffix.lower() in (".xls", ".sav", ".dta", *PRISM):
            result["converted"] = convert(p, into)
        print(json.dumps(result, ensure_ascii=False, default=str), flush=True)
    print(json.dumps({"between": shuffled_between(every)}, ensure_ascii=False, default=str), flush=True)
