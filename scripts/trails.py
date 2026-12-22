"""Collect the member ways of every shared cycling relation in an extract.

    trails.py input.osm.pbf trails.json

Writes {relation id: {name, route, network, ways: {way id: {tags, single, nodes: [[id, lon, lat], ...]}}}}.
`single` tells whether the way is also in an ordinary route=bicycle relation that gives it a bonus.
"""
import json
import sys

import osmium

source, target = sys.argv[1:]
relations, wanted, single = {}, set(), set()
for r in osmium.FileProcessor(source, osmium.osm.RELATION):
    route, network = r.tags.get("route", ""), r.tags.get("network", "")
    if r.tags.get("type") == "route" and route == "bicycle" and network in ("", "lcn", "rcn", "ncn"):
        single.update(m.ref for m in r.members if m.type == "w")
    if r.tags.get("type") != "route" or ";" not in route + network:
        continue
    if "bicycle" not in [t.strip() for t in route.split(";")]:
        continue
    ways = [m.ref for m in r.members if m.type == "w"]
    relations[r.id] = {"name": r.tags.get("name"), "route": route, "network": network, "ways": ways}
    wanted.update(ways)

ways, nodes = {}, set()
for w in osmium.FileProcessor(source, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(wanted)):
    ways[w.id] = {"tags": {t.k: t.v for t in w.tags}, "single": w.id in single, "nodes": [n.ref for n in w.nodes]}
    nodes.update(ways[w.id]["nodes"])

where = {
    n.id: [n.id, round(n.lon, 7), round(n.lat, 7)]
    for n in osmium.FileProcessor(source, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(nodes))
}
for w in ways.values():
    w["nodes"] = [where[n] for n in w["nodes"] if n in where]
for r in relations.values():
    r["ways"] = {w: ways[w] for w in r["ways"] if w in ways}
json.dump(relations, open(target, "w"))
print(len(relations), "relations", len(ways), "ways")
