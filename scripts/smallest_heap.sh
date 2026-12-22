#!/bin/bash
# Find the smallest heap with which a street graph was built, in steps of 128 MB, with one try for each.
#   smallest_heap.sh <jar> <extract.osm.pbf> <label> <too small, MB> <enough, MB>
# A build that runs out of heap, or needs more than 20 minutes because of the garbage collection, needs
# a larger one. Any other failure stops the search.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
try() {
  local code=0
  timeout 1200 bash "$here/build_graph.sh" "$1" "$2" graph-heap "$4m" "$3" > heap.log 2>&1 || code=$?
  if [ $code -eq 0 ]; then result="built"
  elif [ $code -eq 124 ]; then result="not finished after 20 minutes"
  elif grep -q "OutOfMemoryError" graph-heap/build.log; then result="out of memory"
  else echo "$3: $4 MB failed for another reason"; tail -n 20 heap.log; exit 1
  fi
  echo "$3: $4 MB: $result"
  [ "$result" = built ]
}
low=$4 high=$5
try "$1" "$2" "$3" "$high" || { echo "$3: $high MB isn't enough"; exit 1; }
while [ $((high - low)) -gt 128 ]; do
  heap=$(((low + high) / 2))
  if try "$1" "$2" "$3" "$heap"; then high=$heap; else low=$heap; fi
done
echo "$3: smallest heap with which the graph was built: $high MB"
