"""Compare two files written by DumpWays.

    compare_ways.py before.tsv.gz after.tsv.gz trails.json [out.json]

trails.json holds the member ways of the shared cycling relations. Prints for all other ways and for
those whether the network tags, the bicycle safety of each tag mapper or anything else differs.
"""
import collections
import gzip
import itertools
import json
import sys

MAPPERS = ["default", "germany", "norway", "finland", "uk"]
before, after, trails = sys.argv[1:4]
members = {f"OsmWay/{w}" for r in json.load(open(trails)).values() for w in r["ways"]}
total, different, count = 0, 0, collections.Counter()
networks, factors = collections.Counter(), {m: collections.Counter() for m in MAPPERS}
examples = []
with gzip.open(before, "rt") as a, gzip.open(after, "rt") as b:
    for x, y in itertools.zip_longest(a, b):
        total += 1
        if x is None or y is None:
            sys.exit("the files have a different number of ways")
        member = x.split("\t", 1)[0] in members
        count["member ways of shared relations"] += member
        if x == y:
            continue
        different += 1
        x, y = x.rstrip("\n").split("\t"), y.rstrip("\n").split("\t")
        if x[0] != y[0]:
            sys.exit(f"other way: {x[0]}, {y[0]}")
        where = "member ways" if member else "other ways and areas"
        if x[2] != y[2]:
            count[f"{where} with other network tags"] += 1
            networks[f"{x[2] or 'none'} -> {y[2] or 'none'}"] += 1
        if x[1] != y[1] or x[4::2] != y[4::2]:
            count[f"{where} with another difference than network tags and bicycle safety"] += 1
        for m, i in zip(MAPPERS, range(3, 13, 2)):
            if x[i] != y[i]:
                count[f"{where} with another bicycle safety, {m} mapper"] += 1
                for u, v in zip(x[i].split("/"), y[i].split("/")):
                    factors[m][f"{float(v) / float(u):.3f}"] += 1
        if not member and len(examples) < 5:
            examples.append([x, y])
report = {
    "ways and areas": total,
    "ways and areas with any difference": different,
    **dict(sorted(count.items())),
    "network tags": dict(networks.most_common()),
    "bicycle safety after / before, both directions": {m: dict(c.most_common()) for m, c in factors.items()},
    "identical": not different,
}
for k, v in report.items():
    print(f"{k}: {v}")
for e in examples:
    print("  ", e)
if len(sys.argv) > 4:
    json.dump(report, open(sys.argv[4], "w"), indent=1)
