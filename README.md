# Evidence: reading semicolon lists in bicycle route relations

This branch holds the scripts, workflows, raw results and maps behind the pull request from the
branch `multi-value-routes`. It is not part of the change and is never meant to be merged.

[`commits.env`](commits.env) names the two compared versions. **base** is the upstream commit the change
is based on, **patch** is the change itself. Everything ran on GitHub's `ubuntu-24.04-arm` runners
(4 cores, 16 GB of memory). The map data are the Geofabrik extracts of 2026-12-21.

A **shared relation** below is a `type=route` relation with `bicycle` in a list, like
`route=bicycle;foot`.

## Does a shared relation now count like separate ones?

[`states.yml`](.github/workflows/states.yml) and [`edges.yml`](.github/workflows/edges.yml) build street
graphs and compare every edge, with all its properties:

- **base → patch**: what the change does.
- **split → patch**: *split* is built with **base** from an extract in which
  [`split_relations.py`](scripts/split_relations.py) replaced each shared relation by one relation per
  mode. If the change is right, both have the same bicycle safety everywhere.
- **base → base again** (states only): two builds of the same thing, to see what differs anyway.

| | Utah | New Hampshire | @@C@@ |
| --- | --- | --- | --- |
| Edges | 3,460,962 | 1,489,683 | @@ |
| Shared relations | 47 | 5 | @@ |
| Their ways that get the bonus / that are in the graph | 1,129 / 1,331 | 46 / 46 | @@ |
| Edges of these ways with another bicycle safety, base → patch | 6,280 | 138 | @@ |
| Other edges with another bicycle safety, base → patch | 0 | 0 | @@ |
| Edges with another bicycle safety, split → patch | 0 | 0 | @@ |
| Edges without a counterpart, base → patch | 424 | 92 | @@ |
| Edges without a counterpart, split → patch | 486 | 88 | @@ |
| Edges without a counterpart, base → base again | 476 | 92 | not built |

The new bicycle safety is 0.7 times the old one, or 0.875 times where the way has `bicycle=designated`,
because the bonus for that is replaced by the one for a cycling network. The 202 other ways in Utah
already had the bonus: 192 are in an ordinary cycling route too, and 10 have a tag like `lcn=yes`.

The edges without a counterpart have nothing to do with the change. OpenTripPlanner doesn't build exactly
the same graph twice: which edges across an open area it keeps, and which of several overlapping areas
gives them their name and permissions, depends on the order of hash sets.

The search assumes that the rest of a trip can be as safe as the safest street of the graph. That value
is the same before and after: 0.26775 in Utah, 0.42 in New Hampshire@@LOW@@.

Raw results: [`results/edges`](results/edges).

## Do trips change?

[`trips.yml`](.github/workflows/trips.yml) runs a server for each version and plans the same 500 bicycle
trips on both, with the default profile, `SAFE_STREETS`. The trips are 1 to 10 km long, picked at random
but the same in every run, and start and end on or up to 1.5 km from a shared relation. The control trips
are in an area of the same graph without shared relations.

| | Utah | New Hampshire | Austria |
| --- | --- | --- | --- |
| Trips near shared relations that take another way | 128 of 500 | 61 of 500 | 116 of 500 |
| Median response, base / patch | 2.38 / 2.31 ms | 2.57 / 2.41 ms | 4.55 / 4.58 ms |
| 5% to 95%, base | 1.49 to 13.50 ms | 1.73 to 4.02 ms | 3.13 to 11.49 ms |
| 5% to 95%, patch | 1.48 to 13.27 ms | 1.71 to 3.93 ms | 3.21 to 11.01 ms |
| Control trips that differ in anything | 0 of 500 | 0 of 500 | 0 of 500 |
| Median response of the control, base / patch | 3.57 / 3.55 ms | 6.81 / 6.70 ms | 75.61 / 74.37 ms |
| 5% to 95% of the control, base | 1.55 to 6.39 ms | 2.56 to 22.96 ms | 7.87 to 211.19 ms |
| 5% to 95% of the control, patch | 1.52 to 6.44 ms | 2.53 to 22.61 ms | 8.09 to 213.00 ms |

Each version answered 2,500 timed requests per row, and the servers took turns. There is no measurable
difference in the response time. The control areas are Tooele, Manchester and Nashua, and Vienna.

In 4 of the 1,500 trips near shared relations the generalized cost is slightly higher with the change (at
most 0.83%), although no street got worse. This fits a known limit of the search: it can miss the best way
where turn costs matter, as [`DominanceFunctions`](https://github.com/opentripplanner/OpenTripPlanner/blob/68a8d25a102554002536d9b26d37f53b1e2e602a/street/src/main/java/org/opentripplanner/street/search/strategy/DominanceFunctions.java)
explains.

Raw results: [`results/trips`](results/trips). [`gains.py`](scripts/gains.py) lists the trips that use a
shared trail more than before, and [`map.py`](scripts/map.py) draws one of them:

| New Hampshire | Utah |
| --- | --- |
| ![Map of a trip in New Hampshire before and after](maps/new-hampshire.png) | ![Map of a trip in Utah before and after](maps/utah.png) |

## What does it cost?

[`cost.yml`](.github/workflows/cost.yml) builds the same graph with both versions in alternating order, three
pairs on each of two runners per country. These are the largest countries tried that fit in the memory of
a runner without swapping. Medians, with the range in brackets:

| | Build time, base | Build time, patch | Processor time, base | Processor time, patch | Change of build time within a pair |
| --- | --- | --- | --- | --- | --- |
| Netherlands, runner 1 | 279.8 (278.4 to 285.2) s | 276.8 (273.6 to 284.6) s | 470.5 (465.1 to 473.1) s | 459.1 (451.7 to 468.4) s | -1.7% (-3.0% to +1.7%) |
| Netherlands, runner 2 | 212.7 (211.6 to 219.5) s | 208.2 (207.8 to 211.2) s | 364.8 (362.1 to 372.2) s | 356.6 (355.6 to 362.4) s | -2.3% (-3.8% to -1.6%) |
| Austria, runner 1 | 214.2 (211.2 to 219.2) s | 215.1 (210.5 to 216.2) s | 356.4 (354.0 to 371.7) s | 360.1 (355.4 to 363.1) s | -0.3% (-1.4% to +0.4%) |
| Austria, runner 2 | 226.2 (222.4 to 227.7) s | 229.0 (225.8 to 229.8) s | 371.3 (365.3 to 372.4) s | 380.5 (371.7 to 382.7) s | +1.5% (+0.6% to +1.6%) |

Over all 12 pairs, the build time changes by a median of -0.9% (-3.8% to +1.7%). The graph has 743.3 MB for the
Netherlands and 666.3 MB for Austria with both versions.

There is no measurable difference in build time or processor time.

[`memory.yml`](.github/workflows/memory.yml) looks for the smallest heap that is enough to build the graph.
The largest heap left after a garbage collection, which is in the raw results too, isn't a good measure: with
the same version it is between 6.3 and 10.0 GB for the Netherlands, depending on when the garbage is
collected.

@@MEMORY@@

The only extra work for all other relations is the check for `bicycle` in `route`. For all relations of a
country together ([`RouteParsing.java`](scripts/RouteParsing.java)):

| | Relations | Cycling routes found, base / patch | Time, base | Time, patch |
| --- | --- | --- | --- | --- |
| Netherlands | 222,934 | 17,551 / 17,551 | 8.9 to 18.3 ms | 10.4 to 19.2 ms |
| Austria | 182,399 | 2,137 / 2,143 | 15.3 to 17.0 ms | 17.2 to 19.7 ms |

These are the medians of the separate runs. On the same runner the check takes about 1 to 3 ms longer with
the change, for a build of several minutes.@@ALLOC@@

Raw results: [`results/cost`](results/cost).

## Tests

[`tests.yml`](.github/workflows/tests.yml) runs the complete test suite on the change, including the
integration tests, the formatting check and Checkstyle: 10,386 tests, no failures, 20 skipped.
[`regression.yml`](.github/workflows/regression.yml) runs the new and extended test classes against the
unmodified code: 18 of 29 tests fail there, and all pass with the change. 13 of the 18 fail because the
method `bicycleNetworks()` doesn't exist there. Numbers per module: [`results/tests.txt`](results/tests.txt).

## Not tested

- A graph of the whole planet. The largest one is Germany.
- Timings for Germany. It only fits on a runner with a lot of swapping, so it is only used to compare edges.
- Transit, elevation data and vehicle rental. The street graphs are built from OpenStreetMap data only.
- Trips with other bicycle profiles than the default one, and with the `norway` tag mapper.

## Run it again

Each workflow starts when its file or `commits.env` changes on this branch. To run a part by hand on
Linux, with Java 25, Python 3 with `osmium` and both jars in `jars/`:

```bash
bash scripts/build_graph.sh jars/base.jar region.osm.pbf graph-base 8g base
bash scripts/build_graph.sh jars/patch.jar region.osm.pbf graph-patch 8g patch
java -Xmx8g -cp jars/base.jar scripts/DumpEdges.java graph-base/graph.obj base.tsv.gz
java -Xmx8g -cp jars/patch.jar scripts/DumpEdges.java graph-patch/graph.obj patch.tsv.gz
python3 scripts/trails.py region.osm.pbf trails.json
python3 scripts/compare_edges.py base.tsv.gz patch.tsv.gz trails.json
```

[`actions/jars`](.github/actions/jars/action.yml) shows how the jars are built, and
[`actions/extract`](.github/actions/extract/action.yml) where the extracts come from.

## Map data

The results and maps contain data from OpenStreetMap, © OpenStreetMap contributors, available under the
[Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). See
<https://www.openstreetmap.org/copyright>. The extracts were made by [Geofabrik](https://download.geofabrik.de/).
