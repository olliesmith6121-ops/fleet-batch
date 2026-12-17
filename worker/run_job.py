#!/usr/bin/env python3
"""Fleet batch worker: run one chunk of a job spec and write a JSON result.

Contract (see README.md):
  spec  : {"job_id": str, "job_type": str, "chunks": int, "params": {...}}
  chunk : this process handles items where index % chunks == chunk_index
  result: {"job_id", "job_type", "chunk", "chunks", "status",
           "items": [...], "stats": {...}, "runner": {...}}

Job types:
  sha256_verify - params.entries: [{name, seed, size, expected_sha256}]
                  regenerates each deterministic blob and checks its hash.
  photo_chunk   - params.images: [{name, seed, width, height}]
                  generates each synthetic image, half-size resizes it
                  (nearest neighbour) and hashes input and output.
                  A stub shaped like a real photo-chunk job: same fan-out,
                  same result shape, synthetic data only.
"""
import argparse
import hashlib
import json
import platform
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 2)[0])
from worker.jobgen import blob_for, image_bytes  # noqa: E402


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def do_sha256_verify(entries):
    items = []
    for e in entries:
        digest = sha256_hex(blob_for(int(e["seed"]), int(e["size"])))
        items.append({
            "name": e["name"],
            "ok": digest == e["expected_sha256"],
            "sha256": digest,
        })
    return items


def downscale_half(rgb: bytes, width: int, height: int) -> bytes:
    """Nearest-neighbour half-size resize of a raw RGB buffer."""
    w2, h2 = width // 2, height // 2
    out = bytearray(w2 * h2 * 3)
    for y in range(h2):
        src_row = (2 * y) * width * 3
        dst_row = y * w2 * 3
        for x in range(w2):
            s = src_row + (2 * x) * 3
            d = dst_row + x * 3
            out[d:d + 3] = rgb[s:s + 3]
    return bytes(out)


def do_photo_chunk(images):
    items = []
    for im in images:
        w, h = int(im["width"]), int(im["height"])
        raw = image_bytes(int(im["seed"]), w, h)
        small = downscale_half(raw, w, h)
        items.append({
            "name": im["name"],
            "ok": True,
            "in_size": [w, h],
            "in_sha256": sha256_hex(raw),
            "out_size": [w // 2, h // 2],
            "out_sha256": sha256_hex(small),
        })
    return items


JOB_TYPES = {
    "sha256_verify": ("entries", do_sha256_verify),
    "photo_chunk": ("images", do_photo_chunk),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--chunk", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.spec) as f:
        spec = json.load(f)

    job_type = spec["job_type"]
    if job_type not in JOB_TYPES:
        raise SystemExit(f"unknown job_type: {job_type}")
    param_key, handler = JOB_TYPES[job_type]

    chunks = int(spec["chunks"])
    if not (1 <= chunks <= 20):
        raise SystemExit(f"chunks must be 1..20, got {chunks}")
    if not (0 <= args.chunk < chunks):
        raise SystemExit(f"chunk {args.chunk} out of range for {chunks} chunks")

    all_items = spec["params"][param_key]
    mine = [it for i, it in enumerate(all_items) if i % chunks == args.chunk]

    t0 = time.time()
    results = handler(mine)
    elapsed = round(time.time() - t0, 3)

    status = "ok" if all(r["ok"] for r in results) else "failed"
    result = {
        "job_id": spec["job_id"],
        "job_type": job_type,
        "chunk": args.chunk,
        "chunks": chunks,
        "status": status,
        "items": results,
        "stats": {"items_processed": len(results), "elapsed_s": elapsed},
        "runner": {"node": platform.node(), "python": platform.python_version()},
    }
    with open(args.out, "w") as f:
        json.dump(result, f, indent=1, sort_keys=True)
    print(f"chunk {args.chunk}/{chunks}: {len(results)} items, status={status}, {elapsed}s")


if __name__ == "__main__":
    main()
