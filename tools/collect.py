#!/usr/bin/env python3
"""Collect step: merge every chunk result for a job into one JSON document.

Usage: collect.py --results-dir DIR --spec SPEC --out OUT
Reads chunk-result-*.json from DIR, sorts by chunk index, and writes:
  {"job_id", "job_type", "status", "chunks_expected", "chunks_received",
   "complete": bool, "results": [chunk results in order],
   "summary": {"items_total", "items_ok", "cpu_s_sum", "cpu_s_max"}}
"""
import argparse
import glob
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.spec) as f:
        spec = json.load(f)
    expected = int(spec["chunks"])

    chunks = []
    for path in sorted(glob.glob(f"{args.results_dir}/chunk-result-*.json")):
        with open(path) as f:
            chunks.append(json.load(f))
    chunks.sort(key=lambda c: c["chunk"])

    items_total = sum(c["stats"]["items_processed"] for c in chunks)
    items_ok = sum(1 for c in chunks for it in c["items"] if it["ok"])
    merged = {
        "job_id": spec["job_id"],
        "job_type": spec["job_type"],
        "status": "ok" if (len(chunks) == expected and all(c["status"] == "ok" for c in chunks)) else "failed",
        "chunks_expected": expected,
        "chunks_received": len(chunks),
        "complete": len(chunks) == expected,
        "results": chunks,
        "summary": {
            "items_total": items_total,
            "items_ok": items_ok,
            "cpu_s_sum": round(sum(c["stats"]["elapsed_s"] for c in chunks), 3),
            "cpu_s_max": max((c["stats"]["elapsed_s"] for c in chunks), default=0),
        },
    }
    with open(args.out, "w") as f:
        json.dump(merged, f, indent=1, sort_keys=True)
    print(f"merged {len(chunks)}/{expected} chunks for {spec['job_id']}: "
          f"{items_ok}/{items_total} items ok, status={merged['status']}")


if __name__ == "__main__":
    main()
