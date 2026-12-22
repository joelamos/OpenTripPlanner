#!/bin/bash
# Build one street graph and record its cost.
#   build_graph.sh <jar> <extract.osm.pbf> <folder> <heap> <label> [tag mapper]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
jar=$1 extract=$(realpath "$2") out=$3 heap=$4 label=$5 mapper=${6:-default}
rm -rf "$out" && mkdir -p "$out"
ln -s "$extract" "$out/$(basename "$extract")"
echo "{ \"osmDefaults\": { \"osmTagMapping\": \"$mapper\" } }" > "$out/build-config.json"
code=0
python3 "$here/measure.py" "$out/cost.jsonl" "$label" "$heap" "$out/gc.log" -jar "$jar" --build --save "$out" > "$out/build.log" 2>&1 || code=$?
grep -h '"wall_s"' "$out/cost.jsonl"
[ $code -eq 0 ] || { tail -40 "$out/build.log"; exit $code; }
grep -hE "tracking complete|SHUTTING DOWN|Using OSM way" "$out/build.log" | sed 's#/[^ ]*/##' | cut -c1-200
echo "{\"label\": \"$label\", \"graph_bytes\": $(wc -c < "$out/graph.obj")}" | tee -a "$out/cost.jsonl"
