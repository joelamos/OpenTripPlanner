"""Plan the same bike trips on several OpenTripPlanner servers and compare them.

    trips.py trails.json out.json name=http://localhost:8080 name=http://localhost:8081 ...

Trips start and end near the shared trails (seeded, so every run uses the same ones), and are planned
through the public GTFS GraphQL API with the SAFE_STREETS profile. The servers are asked in rotating
order. Each trip is asked once to warm up, then REPEAT times for the timing.

AREA=west,south,east,north picks the ends anywhere in that box instead, as a control.
"""
import json
import math
import os
import random
import statistics
import sys
import time
import urllib.request

TRIPS, REPEAT = int(os.environ.get("TRIPS", 200)), int(os.environ.get("REPEAT", 1))
PROFILE = os.environ.get("PROFILE", "SAFE_STREETS")
QUERY = """query($a: PlanLabeledLocationInput!, $b: PlanLabeledLocationInput!) {
  planConnection(origin: $a, destination: $b,
    dateTime: {earliestDeparture: "2026-12-22T12:00:00Z"},
    modes: {directOnly: true, direct: [BICYCLE]},
    preferences: {street: {bicycle: {optimization: {type: %s}}}}) {
    routingErrors { code }
    edges { node { duration generalizedCost legs { mode distance legGeometry { points }
      steps { streetName distance } } } }
  }
}""" % PROFILE


def place(lon, lat):
    return {"location": {"coordinate": {"latitude": lat, "longitude": lon}}}


def ask(url, a, b):
    body = json.dumps({"query": QUERY, "variables": {"a": place(*a), "b": place(*b)}}).encode()
    request = urllib.request.Request(url + "/otp/gtfs/v1", body, {"Content-Type": "application/json"})
    started = time.perf_counter()
    answer = json.load(urllib.request.urlopen(request))
    took = (time.perf_counter() - started) * 1000
    if "errors" in answer:
        sys.exit(json.dumps(answer["errors"])[:2000])
    edges = answer["data"]["planConnection"]["edges"]
    return took, edges[0]["node"] if edges else None


def metres(a, b):
    k = math.cos(math.radians(a[1]))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111_195


def trips(trails):
    """Half of the ends are on a trail and half up to 1.5 km away; 1 to 10 km apart."""
    rng = random.Random(735)
    if os.environ.get("AREA"):
        west, south, east, north = map(float, os.environ["AREA"].split(","))
        found = []
        while len(found) < TRIPS:
            a, b = ([round(rng.uniform(west, east), 6), round(rng.uniform(south, north), 6)] for _ in "ab")
            if 1000 < metres(a, b) < 10_000:
                found.append((a, b))
        return found
    points = [
        [n[1:] for w in r["ways"].values() for n in w["nodes"]]
        for r in trails.values()
    ]
    points = [p for p in points if len(p) > 1]

    def near(p):
        reach = rng.choice([0, 1500]) / 111_195
        return [round(p[0] + rng.uniform(-reach, reach), 6), round(p[1] + rng.uniform(-reach, reach), 6)]

    found = []
    while len(found) < TRIPS:
        trail = rng.choice(points)
        a, b = near(rng.choice(trail)), near(rng.choice(trail))
        if 1000 < metres(a, b) < 10_000:
            found.append((a, b))
    return found


trails, target, *servers = sys.argv[1:]
servers = dict(s.split("=", 1) for s in servers)
names = list(servers)
results = []
times = {n: [] for n in names}
for turn in range(REPEAT + 1):
    for i, (a, b) in enumerate(trips(json.load(open(trails)))):
        shift = (i + turn) % len(names)
        for n in names[shift:] + names[:shift]:
            took, node = ask(servers[n], a, b)
            if turn == 0:
                if len(results) == i:
                    results.append({"from": a, "to": b})
                results[i][n] = node
            else:
                times[n].append(took)
json.dump({"profile": PROFILE, "trips": results, "ms": times}, open(target, "w"))


def path(node):
    return node and [leg["legGeometry"]["points"] for leg in node["legs"]]


found = [r for r in results if r[names[0]]]
print(f"{PROFILE}: {len(results)} trips, {len(found)} with a route on {names[0]}")
for n in names[1:]:
    moved = sum(path(r[n]) != path(r[names[0]]) for r in results)
    cost = sum(r[n] != r[names[0]] for r in results)
    print(f"  {n} vs {names[0]}: {moved} take another way, {cost} differ in anything (way, cost, time)")
for n, t in times.items():
    if t:
        q = statistics.quantiles(t, n=20)
        print(f"  {n}: median {statistics.median(t):.2f} ms, 5-95% {q[0]:.2f}-{q[-1]:.2f}, n={len(t)}")
