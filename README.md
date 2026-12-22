# Evidence: reading semicolon lists in bicycle route relations

This branch holds the scripts, workflows, raw results and maps behind the pull request from the
branch `multi-value-routes`. It is not part of the change and is never meant to be merged.

[`commits.env`](commits.env) names the two compared versions. **base** is the upstream commit the change
is based on, **patch** is the change itself. Everything ran on GitHub's `ubuntu-24.04-arm` runners
(4 cores, 16 GB of memory). The map data are the Geofabrik extracts of 2026-12-21.

A **shared relation** below is a `type=route` relation with `bicycle` in a list, like
`route=bicycle;foot`.

## Does a shared relation now count like separate ones?

### Every way after the import

[`ways.yml`](.github/workflows/ways.yml) reads an extract the way OpenTripPlanner does, processes the
relations, and writes down every way and area it keeps: all tags, and the bicycle safety, walk safety and
permissions that five tag mappers derive from them ([`DumpWays.java`](scripts/DumpWays.java)). The street
graph is built from this. The change is only used in this step, so a way that is the same here can't be
treated differently later. The result has no randomness: two equal runs give the same file.

- **base → patch**: what the change does.
- **split → patch**: *split* is read with **base** from an extract in which
  [`split_relations.py`](scripts/split_relations.py) replaced each shared relation by one relation per
  mode. If the change is right, both are identical.
- **base → base again**: must be identical, too.

@@WAYSTABLE@@

The bonus for a cycling network is a factor of 0.7, or 0.85 with the Norwegian mapper. Where the way has
`bicycle=designated`, the change is 0.875, because the bonus for that tag (0.8) is replaced by 0.7. The
mappers give the bonus for `lcn`, `rcn` and `ncn`, but not for `icn`. That is so for ordinary relations,
too, and the change keeps it.

Raw results: [`results/ways`](results/ways).

### Every edge of the street graph

[`states.yml`](.github/workflows/states.yml) and [`edges.yml`](.github/workflows/edges.yml) build the graphs
and compare every edge with all its properties, to check that nothing unexpected happens later on. For
Germany they use the `germany` tag mapper, otherwise the default one.

OpenTripPlanner doesn't build exactly the same graph twice, with or without the change. Which edges
across an open area it keeps, and which of several overlapping areas gives them their name, permissions and
safety, depends on the order of hash sets. Edges that are split at a link differ as well. So some edges
have no equal one in the other graph, and the second build with **base** shows how many are normal.

@@EDGESTABLE@@

@@LOW@@

Raw results: [`results/edges`](results/edges).

## Do trips change?

[`trips.yml`](.github/workflows/trips.yml) runs a server for each version and requests the same 500 bicycle
trips from both, with the default profile, `SAFE_STREETS`. The ends are picked at random, but are the same in
every run. They are on a shared relation or up to 1.5 km north or south and east or west of it, and 1 to
10 km apart in a straight line. The control trips are in an area of the same graph without shared relations.

| | Utah | New Hampshire | Austria |
| --- | --- | --- | --- |
| Trips near shared relations that take another way | 128 of 500 | 61 of 500 | 116 of 500 |
| Median response, base / patch | 5.26 / 5.14 ms | 2.92 / 2.90 ms | 4.28 / 4.19 ms |
| 5% to 95%, base | 3.62 to 23.40 ms | 1.66 to 4.55 ms | 2.99 to 11.02 ms |
| 5% to 95%, patch | 3.49 to 23.08 ms | 1.66 to 4.57 ms | 3.02 to 10.51 ms |
| Control trips that differ in anything | 0 of 500 | 0 of 500 | 3 of 500, see below |
| Median response of the control, base / patch | 7.49 / 7.52 ms | 7.15 / 7.28 ms | 73.33 / 73.43 ms |
| 5% to 95% of the control, base | 3.58 to 12.44 ms | 2.96 to 22.87 ms | 7.91 to 208.71 ms |
| 5% to 95% of the control, patch | 3.61 to 12.68 ms | 2.93 to 23.64 ms | 8.03 to 210.84 ms |

Each version answered 2,500 timed requests per row, and the servers took turns. There is no measurable
difference in the response time. The control areas are Tooele, Manchester and Nashua, and Vienna. No route
was found, with either version, for 4 of the trips near shared relations in Utah, 53 control trips there, and
2 control trips in Vienna.

The 3 control trips in Vienna don't differ because of the change. Two graphs built with **base** differ in
exactly these trips, too, because no two builds are completely equal (see above). An earlier run built both
versions of the Austrian graph as well
([`austria-control-other-builds.json.gz`](results/trips/austria-control-other-builds.json.gz)). There, both
gave the same 500 answers, and these are also the answers of **patch** in this run. Only the graph of
**base** in this run differs.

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
