"""Run a Java command and append what it cost to a JSON-lines file.

    measure.py cost.jsonl <label> <heap> <gc.log> java arguments...

Records wall and CPU seconds, peak resident memory, the largest heap left after a garbage collection
and how much was swapped meanwhile. Timings with swapping are not comparable.
"""
import json
import re
import resource
import subprocess
import sys
import time


def swapped():
    try:
        return sum(int(l.split()[1]) for l in open("/proc/vmstat") if l.startswith(("pswpin", "pswpout")))
    except FileNotFoundError:
        return None


target, label, heap, gc, *arguments = sys.argv[1:]
before, started = swapped(), time.monotonic()
code = subprocess.run(["java", f"-Xms{heap}", f"-Xmx{heap}", f"-Xlog:gc:file={gc}", *arguments]).returncode
wall = time.monotonic() - started
used = resource.getrusage(resource.RUSAGE_CHILDREN)
unit = {"K": 1 / 1024, "M": 1, "G": 1024}
left = [int(n) * unit[u] for n, u in re.findall(r"->(\d+)([KMG])\(", open(gc).read())]
row = {
    "label": label,
    "exit": code,
    "wall_s": round(wall, 2),
    "cpu_s": round(used.ru_utime + used.ru_stime, 1),
    "peak_rss_mib": round(used.ru_maxrss / (1024 if sys.platform == "linux" else 1048576)),
    "heap_after_gc_max_mib": round(max(left, default=0)),
    "swapped_mib": before is not None and round((swapped() - before) * 4096 / 1048576),
}
print(json.dumps(row))
open(target, "a").write(json.dumps(row) + "\n")
sys.exit(code)
