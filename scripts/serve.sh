#!/bin/bash
# Start one server per graph, run a command against them, stop them again.
#   serve.sh <heap> name=<jar>:<graph folder>:<port> ... -- command...
set -euo pipefail
heap=$1; shift
pids=()
trap 'kill "${pids[@]}" 2>/dev/null || true; wait 2>/dev/null || true' EXIT
ports=()
while [ "$1" != "--" ]; do
  IFS=: read -r jar folder port <<< "${1#*=}"
  java -Xms"$heap" -Xmx"$heap" -XX:ActiveProcessorCount=2 -jar "$jar" --load --serve --bindAddress 127.0.0.1 --port "$port" "$folder" > "$folder/serve.log" 2>&1 &
  pids+=($!) ports+=("$port")
  shift
done
shift
for port in "${ports[@]}"; do
  until curl -sf -o /dev/null "http://127.0.0.1:$port/otp/"; do
    kill -0 "${pids[@]}" || { echo "a server stopped"; exit 1; }
    sleep 1
  done
done
"$@"
