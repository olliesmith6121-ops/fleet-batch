#!/usr/bin/env python3
"""Regenerate the example specs in jobs/examples/ (and, with --proof, the
proof-run specs). Expected hashes come from the same deterministic
generator the worker uses, so a verify run should come back all-ok.
Synthetic data only."""
import argparse
import hashlib
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 2)[0])
from worker.jobgen import blob_for  # noqa: E402


def sha_spec(job_id, chunks, count=48, size=16 * 1024 * 1024, seed0=1000):
    entries = []
    for i in range(count):
        seed = seed0 + i
        entries.append({
            "name": f"blob-{i:02d}",
            "seed": seed,
            "size": size,
            "expected_sha256": hashlib.sha256(blob_for(seed, size)).hexdigest(),
        })
    return {"job_id": job_id, "job_type": "sha256_verify", "chunks": chunks,
            "params": {"entries": entries}}


def photo_spec(job_id, chunks, count=24):
    images = [{"name": f"img-{i:02d}", "seed": 5000 + i, "width": 640, "height": 480}
              for i in range(count)]
    return {"job_id": job_id, "job_type": "photo_chunk", "chunks": chunks,
            "params": {"images": images}}


def dump(spec, path):
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proof", action="store_true",
                    help="also write the two proof specs into jobs/pending/")
    args = ap.parse_args()
    root = __file__.rsplit("/", 2)[0]
    dump(sha_spec("example-sha256-verify", 4), f"{root}/jobs/examples/sha256-verify.json")
    dump(photo_spec("example-photo-chunk", 4), f"{root}/jobs/examples/photo-chunk.json")
    if args.proof:
        dump(sha_spec("20261214-proof-parallel", 4), f"{root}/jobs/pending/20261214-proof-parallel.json")
        dump(sha_spec("20261214-proof-single", 1), f"{root}/jobs/pending/20261214-proof-single.json")


if __name__ == "__main__":
    main()
