"""Our own comparison of the panels inside figures: same strip or field used twice, also mirrored, turned
half round or stretched. On this computer, without AI.
panels.py OUT FILE...  (PDFs and pictures)  -> {"signals": [...], "figures": n, "panels": n} on the last line."""
import itertools
import json
import os
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ALIKE = .92
LIMIT = 260                     # panels compared, the largest first
SECONDS = 420


def figures(files, out):
    """[(picture, file, page)]: embedded pictures of the PDFs, and loose pictures as they are."""
    import pymupdf
    got, gaps = [], []
    for n, f in enumerate(map(Path, files)):
        if f.suffix.lower() != ".pdf":
            got.append((str(f), f.name, None))
            continue
        d, seen = pymupdf.open(f), set()
        for page in d:
            for im in page.get_images(full=True):
                x = im[0]
                if x in seen:
                    continue
                seen.add(x)
                try:
                    p = pymupdf.Pixmap(d, x)
                    if p.width < 250 or p.height < 150:
                        continue
                    if p.colorspace is None:
                        continue                    # a mask, not a picture
                    if p.colorspace.n != 3:
                        p = pymupdf.Pixmap(pymupdf.csRGB, p)
                    if p.alpha:
                        p = pymupdf.Pixmap(p, 0)
                    to = out / f"{n}_{re.sub(r'[^A-Za-z0-9]+', '_', f.stem)[:40]}_p{page.number + 1}_{x}.png"
                    p.save(str(to))
                    got.append((str(to), f.name, page.number + 1))
                except Exception as e:              # one damaged picture must not hide the others
                    gaps.append(f"{f.name} p. {page.number + 1}: {type(e).__name__}")
    return got, gaps


def is_picture(c):
    """A photographed strip or field: not a word, a bar or a drawing."""
    h, w = c.shape
    if h < 26 or w < 90 or c.std() < 9 or len(np.unique(c)) < 60 or (c >= 250).mean() > .3:
        return False
    if np.median(c) >= 235 and c[:2].min() < 110 and c[-2:].min() < 110:
        return False                                # letters fill their box from top to bottom
    return ((c > 45) & (c < 235)).mean() > .35 and not is_writing(c)


def is_writing(c):
    """Letters: strokes much thinner than they are tall, on white. Bands are wider than tall."""
    if np.percentile(c, 90) < 236:
        return False
    dark, runs = c < 128, []
    for y in range(int(.2 * len(c)), int(.8 * len(c)), max(1, len(c) // 12)):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], dark[y].astype(np.int8), [0]])))
        runs += list(edges[1::2] - edges[::2])
    return bool(runs) and float(np.mean(runs)) < .42 * len(c)


def lanes(c):
    p = 255 - cv2.GaussianBlur(cv2.resize(c, (200, 40)), (0, 0), 2).astype(float).min(0)
    b = (p - p.min()) / (np.ptp(p) + 1e-6) > .45
    return int((np.diff(b.astype(int)) == 1).sum() + b[0])


def textured(c):
    """A field of cells or tissue, not two bands on an even ground."""
    ground = np.bincount(c.ravel(), minlength=256).argmax()
    return (np.abs(c.astype(int) - ground) > 14).mean() > .35


def boxes(path):
    cv2.setNumThreads(1)
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if g is None:
        return []
    ink = cv2.morphologyEx((g < 243).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    found = []
    for x, y, w, h, a in cv2.connectedComponentsWithStats(ink, connectivity=4)[2][1:]:
        if w < 70 or h < 22 or a < .55 * w * h or w * h > .6 * g.size:
            continue
        c = g[y + 2:y + h - 2, x + 2:x + w - 2]
        # one or two bands look alike by chance: three lanes, or a field with texture
        if c.size and is_picture(c) and (lanes(c) >= 3 or c.size >= 20000 and w / h < 2.5 and textured(c)):
            found.append(((int(x + 2), int(y + 2), int(w - 4), int(h - 4)), c))
    return found


def fine(c):
    c = c.astype(np.float32)
    return c - cv2.GaussianBlur(c, (0, 0), 6)


def alike(pair):
    a, b = pair
    best = (0., "same", 1.)
    H = 40
    B = cv2.resize(b, (max(40, int(b.shape[1] * H / b.shape[0])), H), interpolation=cv2.INTER_AREA)
    for sx in (.7, .8, .9, 1, 1.1, 1.25, 1.4):
        w = int(a.shape[1] * H / a.shape[0] * sx)
        if w < 60:
            continue
        A0 = cv2.resize(a, (w, H), interpolation=cv2.INTER_AREA)[4:-4, 4:-4]
        if A0.shape[1] > B.shape[1]:
            A0 = A0[:, (A0.shape[1] - B.shape[1]) // 2:][:, :B.shape[1]]
        for how, A in (("same", A0), ("mirror", A0[:, ::-1]), ("turned", A0[::-1, ::-1])):
            r = cv2.matchTemplate(B, A.copy(), cv2.TM_CCOEFF_NORMED)
            i, j = np.unravel_index(r.argmax(), r.shape)
            if r[i, j] < .9:
                continue
            q = float(np.corrcoef(fine(A).ravel(), fine(B[i:i + A.shape[0], j:j + A.shape[1]]).ravel())[0, 1])
            if q > best[0]:
                best = (q, how, sx)
    return best


def compare(pair):
    cv2.setNumThreads(1)
    return max(alike(pair), alike(pair[::-1]))


def show(found, out):
    """The strongest pairs, 1A beside 1B; B is put back the way round it was matched."""
    rows = []
    for n, (a, b, how) in enumerate(found, 1):
        row, height = np.full((250, 1100, 3), 255, np.uint8), 0
        for k, c in enumerate((a, b)):
            z = min(520 / c.shape[1], 200 / c.shape[0], 4)
            c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
            if k and how != "same":
                c = c[:, ::-1] if how == "mirror" else c[::-1, ::-1]
            left = 10 + k * 550
            row[32:32 + c.shape[0], left:left + c.shape[1]] = cv2.cvtColor(c, cv2.COLOR_GRAY2BGR)
            name = f"{n}{'AB'[k]}" + (f" ({'mirrored' if how == 'mirror' else 'turned 180'} here to compare)"
                                      if k and how != "same" else "")
            cv2.putText(row, name, (left, 23), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 0), 2, cv2.LINE_AA)
            height = max(height, 40 + c.shape[0])
        rows.append(row[:height])
    cv2.imwrite(str(out), np.vstack(rows))


def where(m):
    return {"file": m["file"], "page": m["page"], "picture": Path(m["picture"]).name, "box": m["box"]}


def main():
    t0, out = time.time(), Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    pics, gaps = figures(sys.argv[2:], out)
    jobs = max(1, (os.cpu_count() or 2) // 2)
    with ProcessPoolExecutor(jobs) as pool:
        P = [{"file": f, "page": page, "picture": p, "box": b, "crop": c}
             for (p, f, page), found in zip(pics, pool.map(boxes, [p[0] for p in pics])) for b, c in found]
        total = len(P)
        P.sort(key=lambda m: -m["crop"].size)
        if total > LIMIT:
            gaps.append(f"{total - LIMIT} small panels of {total} not compared")
        P = P[:LIMIT]
        pairs = [(i, j) for i, j in itertools.combinations(range(len(P)), 2)
                 if .3 < (P[i]["crop"].shape[1] / P[i]["crop"].shape[0]) / (P[j]["crop"].shape[1] / P[j]["crop"].shape[0]) < 3.3]
        links, done = [], 0
        for k in range(0, len(pairs), 1600):
            if time.time() - t0 > SECONDS:
                gaps.append(f"time limit: {done} of {len(pairs)} pairs compared")
                break
            part = pairs[k:k + 1600]
            for (i, j), (q, how, sx) in zip(part, pool.map(compare, [(P[i]["crop"], P[j]["crop"]) for i, j in part],
                                                           chunksize=25)):
                if q >= ALIKE:
                    links.append((i, j, q, how, sx))
            done += len(part)
    parent = list(range(len(P)))

    def top(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, j, *_ in links:
        parent[top(i)] = top(j)
    groups = defaultdict(list)
    for i in range(len(P)):
        groups[top(i)].append(i)
    signals = []
    for g in sorted((g for g in groups.values() if len(g) > 1), key=len, reverse=True):
        mine = sorted((x for x in links if x[0] in g), key=lambda x: -x[2])
        best, shown, used = mine[0], [], {}
        for x in mine:                                 # the strongest pairs, no panel more than twice
            if len(shown) < 5 and max(used.get(x[0], 0), used.get(x[1], 0)) < 2:
                shown.append(x)
                used[x[0]], used[x[1]] = used.get(x[0], 0) + 1, used.get(x[1], 0) + 1
        pic = out / f"alike_{len(signals) + 1}.png"
        show([(P[i]["crop"], P[j]["crop"], how) for i, j, q, how, sx in shown], pic)
        signals.append({"kind": "panels_alike", "files": sorted({P[i]["file"] for i in g}), "score": round(best[2], 3),
                        "picture": str(pic), "evidence": {
                            "panels": len(g), "likeness": round(best[2], 3), "how": sorted({x[3] for x in mine}),
                            "pairs": [{"pair": n, "likeness": round(x[2], 3), "how": x[3], "a": where(P[x[0]]), "b": where(P[x[1]])}
                                      for n, x in enumerate(shown, 1)],
                            "places": [where(P[i]) for i in g[:12]]}})
    print(json.dumps({"signals": signals, "gaps": gaps, "figures": len(pics), "panels": total}, ensure_ascii=False))


if __name__ == "__main__":
    main()
