# Evidence: reading semicolon lists in bicycle route relations

This branch holds the scripts, workflows, raw results and maps behind the pull request from the
branch `multi-value-routes`. It is not part of the change and is never meant to be merged.

[`commits.env`](commits.env) names the two compared versions. **base** is the upstream commit the change
is based on, **patch** is the change itself. After that, only comments and tests changed
([`ce003cf4ee`](https://github.com/joelamos/OpenTripPlanner/commit/ce003cf4ee6a7fc035ec15e962e5bfd7a8af4acb),
tag `multi-value-routes-measured`), and the result was rebased onto upstream's `06c9278364` as the single
commit of the pull request. Upstream hadn't changed the import of OpenStreetMap data in between, so the
comparisons below also hold for the pull request. Everything ran on GitHub's `ubuntu-24.04-arm` runners (4 cores, 16 GB of memory).
The map data are the Geofabrik extracts of 2026-12-21.

A **shared relation** below is a cycling route relation with a list in `route` or `network`, like
`route=bicycle;foot`. One relation in Germany has a list only in `network`: `route=bicycle` with
`network=lcn;lwn`.

## Does a shared relation now count like separate ones?

### Every way after the import

[`ways.yml`](.github/workflows/ways.yml), and [`ways-country.yml`](.github/workflows/ways-country.yml) for
Germany, read an extract the way OpenTripPlanner does, process the relations, and write down every way and
area it keeps: all tags, and the bicycle safety, walk safety and permissions that five tag mappers derive from
them ([`DumpWays.java`](scripts/DumpWays.java)). The street graph is built from this, and the change is only
used in this step. The result has no randomness: two equal runs give the same file.

- **base → patch**: what the change does.
- **split → patch**: *split* is read with **base** from an extract in which
  [`split_relations.py`](scripts/split_relations.py) replaced each shared relation by one relation per
  mode. If the change is right, both are identical.
- **base → base again**: must be identical, too.

| | Germany | Netherlands | Austria | Utah | New Hampshire |
| --- | --- | --- | --- | --- | --- |
| Ways and areas | 18,085,436 | 3,167,491 | 2,766,523 | 753,241 | 431,092 |
| Shared relations | 12 | 0 | 6 | 47 | 5 |
| Their ways that are kept | 670 | 0 | 214 | 1,331 | 46 |
| base → patch: ways of shared relations with another bicycle safety | 342 | 0 | 143 | 1,129 | 46 |
| base → patch: ways of shared relations with only another network tag | 86 | 0 | 71 | 30 | 0 |
| base → patch: any difference in other ways and areas | 0 | 0 | 0 | 0 | 0 |
| split → patch: any difference | 0 | 0 | 0 | 0 | 0 |
| base → base again: any difference | 0 | 0 | 0 | 0 | 0 |

The numbers of ways are the same for all five tag mappers. In Germany, 82 ways have lost the tag `lcn;lwn=yes`,
which **base** makes from a list in `network`, and have `lcn=yes` instead. The other ways of shared relations already had
the bonus, because they are part of an ordinary cycling route too or have a tag like `lcn=yes` themselves.

The bonus for a cycling network is a factor of 0.7, or 0.85 with the Norwegian mapper. Where the way has
`bicycle=designated`, the change is 0.875, because the bonus for that tag (0.8) is replaced by 0.7. The
mappers give the bonus for `lcn`, `rcn` and `ncn`, but not for `icn`. That is so for ordinary relations,
too, and the change keeps it.

Raw results: [`results/ways`](results/ways).

### Every edge of the street graph

[`states.yml`](.github/workflows/states.yml) and [`edges.yml`](.github/workflows/edges.yml) build the graphs
and compare every edge with the properties listed in [`DumpEdges.java`](scripts/DumpEdges.java), to check that
nothing unexpected happens later on. For Germany they use the `germany` tag mapper, otherwise the default one.

OpenTripPlanner doesn't build exactly the same graph twice, with or without the change. Which edges
across an open area it keeps, and which of several overlapping areas gives them their name, permissions and
safety, depends on the order of hash sets. Edges that are split at a link differ as well. So some edges
have no equal one in the other graph, and the second build with **base** shows how many are normal. An edge
is **matched** if the other graph has one that is equal in everything but the bicycle safety.

| | Germany | Netherlands | Austria | Utah | New Hampshire |
| --- | --- | --- | --- | --- | --- |
| Edges | 62,963,925 | 11,413,935 | 9,477,751 | 3,460,962 | 1,489,683 |
| base → patch: matched edges of shared relations with another bicycle safety | 1,448 | 0 | 629 | 6,280 | 138 |
| base → patch: other matched edges with another bicycle safety, except across areas | 0 | 0 | 0 | 0 | 0 |
| split → patch: matched edges with another bicycle safety, except across areas | 0 | 0 | 0 | 0 | 0 |
| Edges without a match, base → patch | 63,250 | 13,064 | 9,473 | 466 | 88 |
| Edges without a match, split → patch | 69,904 | 13,709 | 7,408 | 398 | 68 |
| Edges without a match, base → base again | 70,102 ¹ | 11,306 | 9,814 | 498 | 88 |
| Places across areas with another bicycle safety, base → patch | 6,808 | 2,746 | 1,160 | 36 | 0 |
| Places across areas with another bicycle safety, split → patch | 5,768 | 2,850 | 1,260 | 10 | 0 |
| Places across areas with another bicycle safety, base → base again | 5,796 ¹ | 2,572 | 1,156 | 28 | 0 |

¹ Germany wasn't built a second time from the unmodified extract. These numbers are *base → split*, which
are both built with **base**. The same 1,448 edges of shared relations change there as in *base → patch*.

Some of the edges without a match have another bicycle safety than the edge that is there in the other graph.
Most are across areas. The others are 6 ordinary street edges in Germany and 10 in Austria for *base → patch*.
There are 38 and 11 between two builds with **base**. The comparison of every way above shows that such
differences don't come from what the change does to ways.

An edge counts as part of a shared relation if both of its nodes are on the same way of it. The
Netherlands have no shared relations, so there *split* is the second build with **base**. The number of
edges can differ by a few, too: by 1 in Austria and by up to 44 in Germany.

The search assumes that the rest of a trip can be as safe as the safest street of the graph. That value,
which OpenTripPlanner saves with the graph, is the same before and after: 0.26775 in Austria and Utah and
0.42 in New Hampshire. In Germany, where it was only written down for *split* and *patch*, it is 0.16065 in
both ([`best-safety.txt`](results/edges/best-safety.txt)).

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
exactly these trips, too, because no two builds are completely equal (see above). The other graph is from an
earlier run
([`austria-control-other-builds.json.gz`](results/trips/austria-control-other-builds.json.gz), which also has
the answers of an earlier version of the change, `844c8976ae`). Its 500 answers are the same as those of
**patch** in this run.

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
pairs on each of two runners per country. Both countries fit in the memory of a runner without swapping.
Medians, with the range in brackets:

| | base | patch |
| --- | --- | --- |
| Netherlands, build time, runner 1 | 275.7 s (264.8 to 281.6) | 271.9 s (268.0 to 276.8) |
| Netherlands, build time, runner 2 | 258.0 s (256.7 to 258.5) | 260.0 s (257.0 to 266.1) |
| Austria, build time, runner 1 | 230.3 s (225.7 to 232.3) | 229.7 s (225.7 to 233.5) |
| Austria, build time, runner 2 | 219.2 s (215.4 to 223.1) | 216.6 s (215.4 to 221.0) |
| Netherlands, processor time, runner 1 | 458.7 s (441.5 to 487.9) | 463.4 s (449.3 to 481.1) |
| Netherlands, processor time, runner 2 | 438.3 s (436.6 to 439.7) | 451.0 s (438.1 to 453.4) |
| Austria, processor time, runner 1 | 377.8 s (371.6 to 383.7) | 383.2 s (382.1 to 387.9) |
| Austria, processor time, runner 2 | 369.3 s (358.6 to 370.2) | 366.0 s (357.8 to 371.7) |
| Netherlands, size of the graph | 743.3 MB | 743.3 MB |
| Austria, size of the graph | 666.3 MB | 666.3 MB |

Within the 12 pairs, the build time changes by −4.8% to +3.0% (median +0.6%, longer in 8 pairs), and the
processor time by −7.9% to +5.0% (median +2.6%, more in 7 pairs). Builds of the same version on the same
runner differ by up to 6% and 11%. So a consistent slowdown can't be told apart from the variation between
runs. A small one can't be ruled out by these numbers alone, but the changed methods themselves take
milliseconds, as the last table of this section shows.

[`memory.yml`](.github/workflows/memory.yml) looks for the smallest heap with which a graph is built, in
steps of 128 MB, with one try for each ([`smallest_heap.sh`](scripts/smallest_heap.sh)):

| | base | patch |
| --- | --- | --- |
| Netherlands | 4,608 MB | 4,608 MB |
| Austria | 3,968 MB | 3,968 MB |

`heap_after_gc_max_mib` in the raw results is the largest heap left after a garbage collection. It isn't a
good measure of the memory that is needed: with the same version it is between 6,105 and 10,841 MiB for the
Netherlands, depending on when the garbage is collected.

[`relations.yml`](.github/workflows/relations.yml) only adds and processes all route relations of a country,
which includes every call of the changed methods, but not the setting of tags on the member ways
([`RouteRelations.java`](scripts/RouteRelations.java)):

| | base | patch |
| --- | --- | --- |
| Netherlands: 93,034 route relations, 17,551 for bicycles | 20.9 ms (18.5 to 22.3), 1.01 MB allocated | 23.6 ms (20.0 to 23.8), 1.43 MB allocated |
| Austria: 35,303 route relations, 2,137 (patch: 2,143) for bicycles | 13.3 ms (4.7 to 14.9), 0.26 to 0.31 MB allocated | 14.0 ms (6.3 to 14.5), 0.37 to 0.43 MB allocated |

There are two runs per version on each of three runners, and each run gives a median. The table has the
median of these six, and their range. On the same runner, the change takes 0.3 to 2.8 ms more.

Raw results: [`results/cost`](results/cost).

## Tests

[`tests.yml`](.github/workflows/tests.yml) runs the complete test suite, including the integration tests,
the formatting check and Checkstyle. On `ce003cf4ee`, the version before the rebase, it ran 10,392 tests with
no failures and 20 skipped.
[`regression.yml`](.github/workflows/regression.yml) runs the new and the extended test class against the
unmodified code: 23 of 35 tests fail there, and all pass with the change. 17 of the 23 fail because the
method `bicycleNetworks()` doesn't exist there. If only the first network of a list is applied to the ways,
the test for shared relations in `OsmDatabaseTest` fails. The workflow also compares the compiled classes of
**patch** and `ce003cf4ee` ([`compare_classes.py`](scripts/compare_classes.py)): only `OsmRelation`
differs, and only in its line numbers. Numbers per module: [`results/tests.txt`](results/tests.txt).

## Not tested

- A graph of the whole planet. The largest one is Germany.
- Timings for Germany. It only fits on a runner with a lot of swapping, so it is only used to compare ways and edges.
- Transit, elevation data and vehicle rental. The street graphs are built from OpenStreetMap data only.
- Trips with other bicycle profiles than the default one or other tag mappers.

## Run it again

Each workflow starts when its file or `commits.env` changes on this branch. They build all graphs. Only the
results for Germany and the Netherlands reused some graphs of the same extracts, built with **base** by run
51037079425: *base* of both countries and *split* of the Netherlands. To run a part by hand on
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
