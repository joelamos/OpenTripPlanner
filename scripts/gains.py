"""List the trips from trips.py that take another way, by how much more of a shared trail they use.

    gains.py trails.json trips.json [relation id]
"""
import collections
import json
import math
import sys

from polyline import decode

trails, trips = (json.load(open(p)) for p in sys.argv[1:3])
only = sys.argv[3] if len(sys.argv) > 3 else None

# The API rounds coordinates to 5 decimals, so accept a neighbouring cell too.
near, segments = collections.defaultdict(set), collections.defaultdict(set)


def cell(p):
    return round(p[0] * 1e5), round(p[1] * 1e5)


for rid, r in trails.items():
    for w in r["ways"].values():
        for node, *p in w["nodes"]:
            x, y = cell(p)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    near[x + i, y + j].add(node)
        for a, b in zip(w["nodes"], w["nodes"][1:]):
            segments[a[0], b[0]].add(rid)
            segments[b[0], a[0]].add(rid)


def metres(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111_195


def on_trails(line):
    total = collections.Counter()
    for a, b in zip(line, line[1:]):
        for rid in set().union(*(segments[i, j] for i in near.get(cell(a), ()) for j in near.get(cell(b), ())) or [set()]):
            total[rid] += metres(a, b)
    return total


rows = []
for i, t in enumerate(trips["trips"]):
    if not (t["base"] and t["patch"]):
        continue
    line = {v: [p for leg in t[v]["legs"] for p in decode(leg["legGeometry"]["points"])] for v in ("base", "patch")}
    if line["base"] == line["patch"]:
        continue
    on = {v: on_trails(line[v]) for v in line}
    km = {v: sum(leg["distance"] for leg in t[v]["legs"]) / 1000 for v in line}
    for rid in on["patch"]:
        if only in (None, rid):
            rows.append((on["patch"][rid] - on["base"][rid], i, rid, on, km, t))
print("trip  relation  km on it before -> after  trip km before -> after  minutes before -> after")
for gain, i, rid, on, km, t in sorted(rows, key=lambda r: -r[0]):
    print(
        f"{i:4}  {rid} {trails[rid]['name']}  {on['base'][rid] / 1000:.2f} -> {on['patch'][rid] / 1000:.2f}"
        f"  {km['base']:.2f} -> {km['patch']:.2f}  {t['base']['duration'] / 60:.1f} -> {t['patch']['duration'] / 60:.1f}"
    )
