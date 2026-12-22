#!/bin/bash
# Find the smallest heap that is enough to build a street graph, to within 128 MB.
#   smallest_heap.sh <jar> <extract.osm.pbf> <label> <too small, MB> <enough, MB>
# A build that needs more than 20 minutes because of the garbage collection counts as failed.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
low=$4 high=$5
while [ $((high - low)) -gt 128 ]; do
  heap=$(((low + high) / 2))
  if timeout 1200 bash "$here/build_graph.sh" "$1" "$2" graph-heap "${heap}m" "$3" > heap.log 2>&1; then
    high=$heap; result=built
  else
    low=$heap; result=failed
  fi
  echo "$3: ${heap} MB $result ($(grep -h -o 'OutOfMemoryError[^"]*' graph-heap/build.log | sort -u | head -1))"
done
echo "$3: smallest heap that is enough: $high MB"
