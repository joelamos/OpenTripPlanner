"""Compare every edge of two graphs written by DumpEdges.

    compare_edges.py before.tsv.gz after.tsv.gz trails.json [out.json]

The comparison does not depend on the order of the edges. If a turn restriction applies to a junction,
OpenTripPlanner splits its vertex and labels the parts osm:node:<id>:<running number>. The running
number is left out, because it is only a counter.

An edge that differs is matched to the member ways of the shared cycling relations in trails.json. It is
counted as part of a way if both of its end nodes are, which can also be true for a parallel edge. Prints
which properties differ, how, and where. DumpWays and compare_ways.py tell exactly which ways differ.

Two builds with the same version and extract are not completely equal either: which edges across an
open area are kept, and which of several overlapping areas gives them their name, permissions and
safety, depends on the order of hash sets. Edges across areas are therefore also counted on their own.
Compare a pair of equal builds to see how much of a difference is only that.
"""
import collections
import json
import os
import shlex
import subprocess
import sys

COLUMNS = ["class", "from", "to", "name", "geometry", "metres", "street properties", "walk safety", "bicycle safety"]
before, after, trails = sys.argv[1:4]
trails = json.load(open(trails))
ways = {wid: w for r in trails.values() for wid, w in r["ways"].items()}
members, relations_of = collections.defaultdict(set), collections.defaultdict(set)
for wid, w in ways.items():
    for n in w["nodes"]:
        members[f"osm:node:{n[0]}"].add(wid)
for rid, r in trails.items():
    for wid in r["ways"]:
        relations_of[wid].add(rid)


def edges(path, graph):
    """The edges as (everything but the bicycle safety, bicycle safety), sorted."""
    command = (
        f"gzip -dc {shlex.quote(path)} | sed -E 's/\t(osm:node:[0-9]+):[0-9]+/\t\\1/g' | "
        f"LC_ALL=C sort -S {os.environ.get('SORT_MEMORY', '2G')} -T . --compress-program=gzip"
    )
    with subprocess.Popen(["bash", "-o", "pipefail", "-c", command], stdout=subprocess.PIPE) as p:
        for line in p.stdout:
            key, _, safety = line.rstrip(b"\n").rpartition(b"\t")
            total[graph] += 1
            if key.startswith(b"AreaEdge\t"):
                _, start, end, _, geometry, _ = key.split(b"\t", 5)
                areas[graph].setdefault((start, end, geometry), []).append(safety)
            yield key + b"\t", safety
    if p.returncode:
        sys.exit("sorting failed")


def of(key):
    fields = key.decode().split("\t")
    return fields, members.get(fields[1], set()) & members.get(fields[2], set())


total = collections.Counter()
areas = {"before": {}, "after": {}}
only = {"before": [], "after": []}
changed, elsewhere = [], []
seen = set()
a, b = edges(before, "before"), edges(after, "after")
x, y = next(a, None), next(b, None)
while x or y:
    if y is None or (x and x[0] < y[0]):
        only["before"].append(x)
        x = next(a, None)
    elif x is None or y[0] < x[0]:
        only["after"].append(y)
        y = next(b, None)
    else:
        fields, own = of(x[0])
        seen |= own
        if x[1] != y[1]:
            if own or fields[0] != "AreaEdge":
                (changed if own else elsewhere).append((fields, own, float(x[1]), float(y[1])))
        x, y = next(a, None), next(b, None)


def describe_unmatched():
    """What differs between the edges that are only in one of the graphs and connect the same nodes."""
    sides = {k: collections.defaultdict(list) for k in only}
    for k, side in sides.items():
        for key, safety in only[k]:
            fields = key.decode().rstrip("\t").split("\t") + [safety.decode()]
            side[tuple(fields[:3])].append(fields)
    result = collections.Counter()
    for ends in sides["before"].keys() | sides["after"].keys():
        u, v = (sorted(sides[k].get(ends, [])) for k in ("before", "after"))
        for i, j in zip(u, v):
            result[f"{ends[0]}: other " + ", ".join(c for c, m, n in zip(COLUMNS, i, j) if m != n)] += 1
        if len(u) != len(v):
            result[f"{ends[0]}: only {'before' if len(u) > len(v) else 'after'}"] += abs(len(u) - len(v))
    return dict(result.most_common())


changed_ways = set().union(*(own for _, own, _, _ in changed)) if changed else set()
metres = collections.Counter()
for fields, own, _, _ in changed:
    for r in set().union(*(relations_of[w] for w in own)):
        metres[r] += float(fields[5])


def why(w):
    if any(w["tags"].get(k) == "yes" for k in ("lcn", "rcn", "ncn")):
        return "the way itself is tagged as part of a cycling network"
    if w["single"]:
        return "the way is also in an ordinary route=bicycle relation"
    if any(w["tags"].get(k) == "yes" for k in ("bicycle_road", "cyclestreet")):
        return "bicycle road, which has the same bonus"
    return "no reason found"


report = {
    "edges": dict(total),
    "edges without an equal one in the other graph": {k: len(v) for k, v in only.items()},
    "what differs in those": describe_unmatched(),
    "equal edges with another bicycle safety, between nodes of a member way": len(changed),
    "equal edges with another bicycle safety, elsewhere, not across an area": len(elsewhere),
    "places with an edge across an area in both graphs": len(areas["before"].keys() & areas["after"].keys()),
    "places with an edge across an area in only one graph": len(areas["before"].keys() ^ areas["after"].keys()),
    "places with an edge across an area and another bicycle safety, whatever else differs": sum(
        sorted(areas["before"][k]) != sorted(areas["after"][k]) for k in areas["before"].keys() & areas["after"].keys()
    ),
    "bicycle safety after / before": dict(collections.Counter(f"{v / u:.3f}" for _, _, u, v in changed).most_common()),
    "member ways in the graph": len(seen),
    "member ways that changed": len(changed_ways),
}
if changed:
    unchanged = {w: why(ways[w]) for w in seen - changed_ways}
    report["member ways that did not change"] = dict(collections.Counter(unchanged.values()))
    report["no reason found for"] = sorted(w for w, reason in unchanged.items() if reason == "no reason found")
for k, v in report.items():
    print(f"{k}: {v}")
for example in (only["before"][:3], only["after"][:3], elsewhere[:3]):
    for e in example:
        print("  ", e)
if len(sys.argv) > 4:
    report["bicycle safety values"] = dict(collections.Counter(f"{u} -> {v}" for _, _, u, v in changed).most_common())
    report["kilometres of edges changed per relation, both directions"] = {
        f"{r} {trails[r]['name']} ({trails[r]['route']}, {trails[r]['network'] or 'no network'})": round(m / 1000, 1)
        for r, m in metres.most_common()
    }
    json.dump(report, open(sys.argv[4], "w"), indent=1, ensure_ascii=False)
