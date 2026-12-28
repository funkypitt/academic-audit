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

ALIKE = .9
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
    return ((c > 45) & (c < 235)).mean() > .35


def lanes(c):
    p = 255 - cv2.GaussianBlur(cv2.resize(c, (200, 40)), (0, 0), 2).astype(float).min(0)
    b = (p - p.min()) / (np.ptp(p) + 1e-6) > .45
    return int((np.diff(b.astype(int)) == 1).sum() + b[0])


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
        if c.size and is_picture(c) and (lanes(c) >= 3 or c.size >= 20000 and w / h < 2.5):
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


def show(members, out):
    """The group's panels one under the other, each with its number."""
    rows = []
    for n, m in enumerate(members[:8], 1):
        c = cv2.cvtColor(m["crop"], cv2.COLOR_GRAY2BGR)
        s = min(760 / c.shape[1], 220 / c.shape[0], 3)
        c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        row = np.full((c.shape[0] + 14, 840, 3), 255, np.uint8)
        row[7:7 + c.shape[0], 60:60 + c.shape[1]] = c
        cv2.putText(row, str(n), (12, 34), cv2.FONT_HERSHEY_SIMPLEX, .9, (0, 0, 0), 2, cv2.LINE_AA)
        rows.append(row)
    cv2.imwrite(str(out), np.vstack(rows))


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
        mine = [x for x in links if x[0] in g]
        best = max(mine, key=lambda x: x[2])
        pic = out / f"alike_{len(signals) + 1}.png"
        show([P[i] for i in g], pic)
        signals.append({"kind": "panels_alike", "files": sorted({P[i]["file"] for i in g}), "score": round(best[2], 3),
                        "picture": str(pic), "evidence": {
                            "panels": len(g), "likeness": round(best[2], 3), "how": sorted({x[3] for x in mine}),
                            "places": [{"file": P[i]["file"], "page": P[i]["page"],
                                        "picture": Path(P[i]["picture"]).name, "box": P[i]["box"]} for i in g[:12]]}})
    print(json.dumps({"signals": signals, "gaps": gaps, "figures": len(pics), "panels": total}, ensure_ascii=False))


if __name__ == "__main__":
    main()
