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
graphs and compare every edge, with all its properties, on both sides:

- **base → patch**: what the change does.
- **split → patch**: *split* is built with **base** from an extract in which
  [`split_relations.py`](scripts/split_relations.py) replaced each shared relation by one relation per
  mode. If the change is right, both have the same bicycle safety everywhere.
- **base → base again**: two builds of the same thing, to see what differs without any change.

@@EDGES@@

## Do trips change?

[`trips.yml`](.github/workflows/trips.yml) runs a server for each version and plans the same 500 bicycle
trips on both, with the default profile, `SAFE_STREETS`. The trips are 1 to 10 km long, picked at random
but the same in every run, and start and end on or up to 1.5 km from a shared relation. The control trips
are in an area of the same graph without shared relations.

@@TRIPS@@

| New Hampshire | Utah |
| --- | --- |
| ![Map of a trip in New Hampshire before and after](maps/new-hampshire.png) | ![Map of a trip in Utah before and after](maps/utah.png) |

## What does it cost?

@@COST@@

## Tests

@@TESTS@@

## Not tested

@@NOT@@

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
