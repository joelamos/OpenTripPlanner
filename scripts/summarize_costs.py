"""Summarize the files written by pairs.sh: summarize_costs.py cost-*.jsonl

Each file comes from one runner. Prints the median and range per version, and the median of the
differences between the two builds of a pair.
"""
import json
import statistics
import sys

pooled = {}
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]
    runs = [r | next(g for g in rows[i + 1 :] if "graph_bytes" in g) for i, r in enumerate(rows) if "wall_s" in r]
    assert all(r["exit"] == 0 and not r["swapped_mib"] for r in runs), "a build failed or was swapping"
    pairs = list(zip(runs[::2], runs[1::2]))
    print(f"{f}: {len(pairs)} pairs")
    for k in ("wall_s", "cpu_s", "peak_rss_mib", "heap_after_gc_max_mib", "graph_bytes"):
        v = {n: [r[k] for r in runs if r["label"] == n] for n in ("base", "patch")}
        change = [100 * (b[k] / a[k] - 1) for p in pairs for a, b in [sorted(p, key=lambda r: r["label"])]]
        pooled.setdefault(k, []).extend(change)
        print(
            f"  {k}: "
            + ", ".join(f"{n} {statistics.median(x):,} ({min(x):,} to {max(x):,})" for n, x in v.items())
            + f"; within pairs {statistics.median(change):+.2f}% ({min(change):+.2f} to {max(change):+.2f})"
        )
print("all runners, change within a pair:")
for k, c in pooled.items():
    print(f"  {k}: median {statistics.median(c):+.2f}% ({min(c):+.2f} to {max(c):+.2f}), n={len(c)}")
