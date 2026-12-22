"""Orthogonal router for the Main-page single-line diagram (readable-SLD tool, S35 sec 21).

route(branches, BUS) -> list of (branch, polyline). Each branch (name, bus_a, bus_b) gets a tap on each busbar ordered by the
direction of its far end (taps spread along the bar, sorted by the far end's x), leaves the bar vertically, and takes the
candidate route (vertical-horizontal-vertical with the middle run at one of several heights, or horizontal-first L shapes)
with the lowest cost: crossings with routes already drawn x 10 + segments through a busbar / zone box x 50 + length / 100.
Longer branches are routed first, the short ones fill in."""
import itertools
def segs(pl): return list(zip(pl, pl[1:]))
def cross(s, t):
    (a, b), (c, d) = s, t
    if a[0] == b[0] and c[1] == d[1]:          # s vertical, t horizontal
        return min(c[0], d[0]) < a[0] < max(c[0], d[0]) and min(a[1], b[1]) < c[1] < max(a[1], b[1])
    if a[1] == b[1] and c[0] == d[0]: return cross(t, s)
    if a[0] == b[0] == c[0] == d[0]:            # collinear vertical overlap
        return max(min(a[1], b[1]), min(c[1], d[1])) < min(max(a[1], b[1]), max(c[1], d[1]))
    if a[1] == b[1] == c[1] == d[1]:
        return max(min(a[0], b[0]), min(c[0], d[0])) < min(max(a[0], b[0]), max(c[0], d[0]))
    return False
def hits_box(s, box):
    (x1, y1), (x2, y2) = s; bx0, by0, bx1, by1 = box
    return max(min(x1, x2), bx0) < min(max(x1, x2), bx1) and max(min(y1, y2), by0) < min(max(y1, y2), by1) if x1 != x2 or y1 != y2 else False
def route(branches, BUS, boxes):
    taps = {}
    for nm, a, b in branches:
        for p, q in ((a, b), (b, a)): taps.setdefault(p, []).append((BUS[q][0] + BUS[q][2] / 2, nm, q))
    pos = {}
    for bus, lst in taps.items():
        x, y, l, _ = BUS[bus]; lst.sort()
        n = len(lst); step = l / (n + 1)
        for k, (_, nm, q) in enumerate(lst): pos[(nm, bus)] = (round(x + step * (k + 1)), y)
    done, out = [], []
    for nm, a, b in sorted(branches, key=lambda r: -abs(BUS[r[1]][0] - BUS[r[2]][0]) - abs(BUS[r[1]][1] - BUS[r[2]][1])):
        pa, pb = pos[(nm, a)], pos[(nm, b)]
        dy = 1 if pb[1] > pa[1] else -1
        cands = []
        ys = sorted({pa[1] + dy * k for k in range(2, 1 + max(3, abs(pb[1] - pa[1]) - 1))} | {pb[1] - dy * 2, pa[1] + dy * 2}
                    | {min(pa[1], pb[1]) - k for k in (2, 3, 4, 6)} | {max(pa[1], pb[1]) + k for k in (2, 3, 4, 6)})
        for ym in ys: cands.append([pa, (pa[0], ym), (pb[0], ym), pb])
        for xo in (-3, 3):                          # same-height busbars: go round above / below
            if pa[1] == pb[1]:
                for h in (-3, -5, 3, 5): cands.append([pa, (pa[0], pa[1] + h), (pb[0], pa[1] + h), pb])
        for xm in range(min(pa[0], pb[0]) - 6, max(pa[0], pb[0]) + 7, 2):   # S35 sec 21: vertical middle run (V-H-V-H-V)
            for k in (2, 3):
                cands.append([pa, (pa[0], pa[1] + dy * k), (xm, pa[1] + dy * k), (xm, pb[1] - dy * k), (pb[0], pb[1] - dy * k), pb])
        def cost(pl):
            c = 0
            for s in segs(pl):
                c += 10 * sum(cross(s, t) for t in done)
                c += 1000 * sum(hits_box(s, bx) for bx in boxes)
                c += (abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])) / 100 + 0.3
            return c
        best = min(cands, key=cost)
        best = [p for i, p in enumerate(best) if i == 0 or p != best[i - 1]]
        done += segs(best); out.append(((nm, a, b), best))
    return out
