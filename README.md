# fleet-batch

The fleet's parallel batch tier: GitHub Actions runners used as disposable
CPU workers for batch-shaped jobs (hash/verification sweeps, photo-batch
chunks, test batteries, self-play simulations).

A job is one JSON spec. The workflow fans it out across up to 20 parallel
runners, each runner processes one chunk and pushes its result out during
the run, and a collect step merges the chunk results into a single JSON
document committed back to `jobs/results/<job_id>.json`.

## Standing rules (non-negotiable)

- **Public code only.** This repository is public. Anything in it is
  world-readable, forever.
- **No secrets, ever.** No credentials, tokens or keys in code, specs,
  results or commit history. Optional integrations (R2) are wired only
  through repository secrets placed by the owner.
- **No personal data.** Job specs and results carry synthetic or
  non-personal data only. Real personal workloads stay on fleet hardware.
- **Batch-shaped work only.** A job spins up, runs, and dies. Never use
  this as a disguised always-on server, tunnel, or miner — that breaks
  GitHub's terms and this tier's reason to exist.
- **Results are temporary.** Artifacts expire after 7 days; the merged
  result JSON committed to `jobs/results/` is the durable copy, and it is
  small by design.
- **£0.** Public-repo standard runners are free under GitHub's published
  terms. If that ever changes, this tier stops rather than bills.

## The worker contract

Job spec (JSON):

```json
{
  "job_id": "20261214-example",
  "job_type": "sha256_verify",
  "chunks": 4,
  "params": { "...": "job-type specific" }
}
```

- `job_id` — slug-safe unique id; results land at `jobs/results/<job_id>.json`.
- `job_type` — `sha256_verify` or `photo_chunk` (see `worker/run_job.py`).
- `chunks` — 1..20. Chunk *i* processes items where `index % chunks == i`.
- `params` — for `sha256_verify`: `entries: [{name, seed, size, expected_sha256}]`;
  for `photo_chunk`: `images: [{name, seed, width, height}]`.

Chunk result (one per runner) and merged result (one per job) are JSON in
the fleet's structured agent-comms format — see `tools/collect.py` for the
merged shape.

## How to dispatch a job

1. **Push dispatch (how Maestro does it):** commit a spec file to
   `jobs/pending/<job_id>.json`. The push triggers exactly one run.
2. **Manual dispatch:** Actions tab → `fleet-batch` → *Run workflow* →
   give the spec path (e.g. `jobs/examples/sha256-verify.json`).

## How to collect results

- Read `jobs/results/<job_id>.json` in this repo (committed by the collect
  job), or download the `result-<job_id>` artifact from the run.
- `status: "ok"` + `complete: true` means every chunk reported back and
  every item checked out.

## Layout

- `.github/workflows/batch.yml` — plan → fan-out (matrix) → collect.
- `worker/` — the chunk worker and the deterministic synthetic-data module.
- `tools/` — plan (spec → matrix) and collect (chunk results → merged JSON).
- `jobs/examples/` — two working example jobs on synthetic data.
- `jobs/pending/` — drop a spec here to dispatch it.
- `jobs/results/` — merged results land here.
