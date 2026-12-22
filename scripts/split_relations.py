"""Rewrite an extract so that every shared cycling relation becomes one relation per mode.

    split_relations.py input.osm.pbf output.osm.pbf

A relation counts as shared if `route` contains the token `bicycle` and either `route` or `network`
is a list. For each mode in `route` it is replaced by a relation with that single mode, the same
members and, for each network that belongs to the mode, that single network. A mode without a
network of its own gets a relation without a network. The new relations have made-up IDs. Nothing
else changes. Unmodified OpenTripPlanner reads the result as the reference for the patched version.
"""
import re
import sys

import osmium

SUFFIX = {"bicycle": "cn", "mtb": "cn", "foot": "wn", "hiking": "wn", "walking": "wn", "horse": "hn"}
source, target = sys.argv[1:]
new_id = 9_000_000_000
split = made = 0


def tokens(value):
    return list(dict.fromkeys(t.strip() for t in (value or "").split(";") if t.strip()))


with osmium.SimpleWriter(target, overwrite=True) as writer:
    for o in osmium.FileProcessor(source):
        if o.is_relation() and o.tags.get("type") == "route":
            route, network = o.tags.get("route"), o.tags.get("network")
            modes, networks = tokens(route), tokens(network)
            if "bicycle" in modes and ";" in route + (network or ""):
                split += 1
                for mode in modes:
                    own = [n for n in networks if re.fullmatch("[inrl]" + SUFFIX.get(mode, "-"), n)]
                    for n in own or [None]:
                        tags = {t.k: t.v for t in o.tags} | {"route": mode, "network": n}
                        new_id += 1
                        made += 1
                        writer.add(o.replace(id=new_id, tags={k: v for k, v in tags.items() if v}))
                continue
        writer.add(o)
print(f"{split} shared cycling relations replaced by {made} relations")
