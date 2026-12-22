#!/bin/bash
# Build the same graph with both versions, again and again in alternating order, and keep only the costs.
#   pairs.sh <extract.osm.pbf> <heap> <pairs> <cost.jsonl> [tag mapper]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
for i in $(seq 1 "$3"); do
  order="base patch"
  if [ $((i % 2)) -eq 0 ]; then order="patch base"; fi
  for v in $order; do
    bash "$here/build_graph.sh" "jars/$v.jar" "$1" graph "$2" "$v" "${5:-default}" | grep -E 'wall_s'
    cat graph/cost.jsonl >> "$4"
    sha256sum graph/graph.obj | cut -c1-16
  done
done
