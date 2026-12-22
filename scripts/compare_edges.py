"""Compare every edge of two graphs written by DumpEdges.

    compare_edges.py before.tsv.gz after.tsv.gz trails.json [out.json]

Edges that differ are matched to the member ways of the shared cycling relations in trails.json: an
edge belongs to a way if both of its end nodes do. Prints which properties differ, how, and where.
"""
import collections
import gzip
import itertools
import json
import sys

COLUMNS = ["class", "from", "to", "name", "geometry", "metres", "street properties", "walk safety", "bicycle safety"]
before, after, trails = sys.argv[1:4]
trails = json.load(open(trails))
members = collections.defaultdict(set)
for rid, r in trails.items():
    for wid, w in r["ways"].items():
        for n in w["nodes"]:
            members[f"osm:node:{n[0]}"].add(wid)
relations_of = collections.defaultdict(set)
for rid, r in trails.items():
    for wid in r["ways"]:
        relations_of[wid].add(rid)

total = different = 0
columns, factors, elsewhere = collections.Counter(), collections.Counter(), []
changed_ways, seen_ways, metres = set(), set(), collections.Counter()
values = collections.Counter()
with gzip.open(before, "rt") as a, gzip.open(after, "rt") as b:
    for x, y in itertools.zip_longest(a, b):
        total += 1
        p, q = (x or y).rstrip("\n").split("\t"), (y or x).rstrip("\n").split("\t")
        ways = members.get(p[1], set()) & members.get(p[2], set())
        if ways:
            seen_ways |= ways
        if x == y:
            continue
        different += 1
        for name, u, v in zip(COLUMNS, p, q):
            if u != v or x is None or y is None:
                columns[name] += 1
        if p[:-1] != q[:-1] or not ways:
            elsewhere.append([p, q])
            continue
        values[f"{p[-1]} -> {q[-1]}"] += 1
        factors[f"{float(q[-1]) / float(p[-1]):.3f}"] += 1
        changed_ways |= ways
        for w in ways:
            for r in relations_of[w]:
                metres[r] += float(p[5])
report = {
    "edges": total,
    "different": different,
    "columns that differ": dict(columns),
    "bicycle safety after / before": dict(factors),
    "member ways with edges": len(seen_ways),
    "member ways changed": len(changed_ways),
    "differences outside the shared relations or in another property": len(elsewhere),
}
for k, v in report.items():
    print(f"{k}: {v}")
for e in elsewhere[:5]:
    print("  ", e)
if len(sys.argv) > 4:
    unchanged = collections.Counter(
        " ".join(f"{k}={w['tags'][k]}" for k in ("lcn", "rcn", "ncn", "bicycle_road") if k in w["tags"]) or "no cycling network on the way"
        for wid, w in {i: w for r in trails.values() for i, w in r["ways"].items()}.items() if wid in seen_ways - changed_ways
    )
    print(f"unchanged member ways by their own tags: {dict(unchanged)}")
    report["values"] = dict(values.most_common())
    report["unchanged member ways by their own tags"] = dict(unchanged)
    report["unchanged member ways"] = sorted(seen_ways - changed_ways)
    report["kilometres of edges changed per relation (both directions)"] = {
        f"{r} {trails[r]['name']} ({trails[r]['route']}, {trails[r]['network'] or 'no network'})": round(m / 1000, 1)
        for r, m in metres.most_common()
    }
    json.dump(report, open(sys.argv[4], "w"), indent=1, ensure_ascii=False)
