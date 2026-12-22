"""Draw one trip from trips.py before and after the change, over the roads of the extract.

    map.py extract.osm.pbf trails.json trips.json <trip index> out.png "<title>"
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import osmium

source, trails, trips, index, target, title = sys.argv[1:]
trip = json.load(open(trips))["trips"][int(index)]


def decode(text):
    points, i, lat, lon = [], 0, 0, 0
    while i < len(text):
        for axis in (0, 1):
            shift = value = 0
            while True:
                b = ord(text[i]) - 63
                i += 1
                value |= (b & 31) << shift
                shift += 5
                if b < 32:
                    break
            delta = ~(value >> 1) if value & 1 else value >> 1
            if axis == 0:
                lat += delta
            else:
                lon += delta
        points.append((lon / 1e5, lat / 1e5))
    return points


def line(node):
    return [p for leg in node["legs"] for p in decode(leg["legGeometry"]["points"])]


before, after = line(trip["base"]), line(trip["patch"])
xs, ys = zip(*(before + after + [tuple(trip["from"]), tuple(trip["to"])]))
padx, pady = (max(xs) - min(xs)) * 0.12 + 0.002, (max(ys) - min(ys)) * 0.12 + 0.002
west, east, south, north = min(xs) - padx, max(xs) + padx, min(ys) - pady, max(ys) + pady

inside = {
    n.id: (n.lon, n.lat)
    for n in osmium.FileProcessor(source, osmium.osm.NODE)
    if west - 0.01 < n.lon < east + 0.01 and south - 0.01 < n.lat < north + 0.01
}
WIDTH = {"motorway": 2.6, "trunk": 2.4, "primary": 2.0, "secondary": 1.6, "tertiary": 1.2}
ratio = 1 / __import__("math").cos(__import__("math").radians((south + north) / 2))
height = 7.2
width = max(4.2, min(8.5, height * (east - west) / ((north - south) * ratio)))
fig, panels = plt.subplots(1, 2, figsize=(2 * width, height + 1.1), dpi=110)
roads = []
for w in osmium.FileProcessor(source, osmium.osm.WAY).with_filter(osmium.filter.KeyFilter("highway")):
    line_ = [inside[n.ref] for n in w.nodes if n.ref in inside]
    if len(line_) > 1:
        roads.append((w.tags["highway"].removesuffix("_link"), line_))
member = [[n[1:] for n in w["nodes"]] for r in json.load(open(trails)).values() for w in r["ways"].values()]
for ax, route, colour, name, node in (
    (panels[0], before, "#d1495b", "Before", trip["base"]),
    (panels[1], after, "#1d5fbf", "After", trip["patch"]),
):
    for kind, l in roads:
        ax.plot(*zip(*l), color="#c9c9c9" if kind in WIDTH else "#e2e2e2", lw=WIDTH.get(kind, 0.7), zorder=1, solid_capstyle="round")
    for l in member:
        ax.plot(*zip(*l), color="#58a55c", lw=5, alpha=0.45, zorder=2, solid_capstyle="round")
    ax.plot(*zip(*route), color=colour, lw=2.6, zorder=3)
    for p, label in ((trip["from"], "A"), (trip["to"], "B")):
        ax.plot(*p, "o", color="black", ms=13, zorder=4)
        ax.text(*p, label, color="white", ha="center", va="center", fontsize=9, fontweight="bold", zorder=5)
    km = sum(leg["distance"] for leg in node["legs"]) / 1000
    ax.set_title(f"{name}: {km:.2f} km, {node['duration'] / 60:.0f} min", fontsize=13)
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    ax.set_aspect(ratio)
    ax.set_xticks([])
    ax.set_yticks([])
fig.suptitle(title, fontsize=14)
fig.text(0.5, 0.015, "Green: shared cycling routes tagged with lists.  Map data © OpenStreetMap contributors, ODbL", ha="center", fontsize=9)
fig.tight_layout(rect=(0, 0.03, 1, 0.98))
fig.savefig(target)
