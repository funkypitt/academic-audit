"""Rows and columns that come back in another order; and what must stay silent. Run with the engine's Python."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import numpy as np  # noqa: E402
import raw_data as d  # noqa: E402


def table(cols, file="f.csv", sheet=""):
    n = max(map(len, cols.values()))
    return d.Table(file, sheet, list(cols), [[v[i] if i < len(v) else None for v in cols.values()] for i in range(n)])


def kinds(*tables):
    return sorted({x["kind"] for t in tables for x in d.shuffled_rows(t)} | {x["kind"] for x in d.shuffled_between(tables)})


for seed in range(8):
    g = np.random.default_rng(seed)
    n = int(g.integers(24, 90))
    new = lambda n=n: {"weight": np.round(g.normal(72, 12, n), 1).tolist(), "pressure": np.round(g.normal(135, 15, n)).tolist(),
                       "crp": np.round(g.lognormal(1, 1, n), 2).tolist(), "ldl": np.round(g.normal(3.2, .8, n), 2).tolist()}
    a, p, ids = new(), g.permutation(n), [f"P{i}" for i in range(n)]
    b, names = {k: [v[i] for i in p] for k, v in a.items()}, [ids[i] for i in p]
    fine = np.round(g.normal(5, 1.5, n), 3).tolist()      # written finely: two decimals over a short range could be chance
    both = {k: a[k] + b[k] for k in a}
    assert kinds(table({**both, "group": ["treated"] * n + ["control"] * n})) == ["shuffled_rows"], seed
    assert kinds(table(a, sheet="1"), table({**b, "ldl": new()["ldl"]}, sheet="2")) == ["shuffled_rows"], seed
    assert kinds(table({"treated": fine, "control": [fine[i] for i in p]})) == ["shuffled_values"], seed
    part = {k: b[k][:n // 2] + v[n // 2:] for k, v in new().items()}
    assert kinds(table({"id": list(range(n)), **a}, "a.csv"), table({"id": list(range(900, 900 + n)), **part}, "b.csv")) == ["shuffled_rows"], seed
    # the same people, openly; another sample; the same order; an extract; repeated visits
    assert not kinds(table({"id": ids, **a}, "a.csv"), table({"id": names, **b}, "b.csv")), seed
    assert not kinds(table(a, sheet="1"), table(new(), sheet="2")), seed
    assert not kinds(table(a, "a.csv"), table(a, "b.csv")) and not kinds(table(a), table({k: v[::2] for k, v in a.items()}, "b.csv")), seed
    assert not kinds(table({"visit": [1, 2] * n, **{k: [x for x in v for _ in "ab"] for k, v in a.items()}})), seed
# whole records entered twice, with holes, in the same order, one column corrected: what a copied block of rows would miss
g = np.random.default_rng(4)
one = [[i + 1, *np.round(g.normal(60, 9, 12), 1).tolist()] for i in range(35)]
for r in one:
    for k in g.choice(np.arange(1, 13), 3, replace=False):
        r[int(k)] = None
two = [[900 + r[0], *r[1:]] for r in one]
two[3][next(k for k in range(1, 13) if two[3][k])] = 1.5
t = d.Table("f.csv", "", ["id"] + [f"m{k}" for k in range(12)], one + two)
assert kinds(t) == ["repeated_rows"] and d.shuffled_rows(t)[0]["numbers"]["shared"] == 35 and not d.copied_blocks(t)
print("ok")
