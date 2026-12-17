# jobs/

- `examples/` — working example specs on synthetic data. Safe to run any
  time; they double as the tier's smoke test.
- `pending/` — commit a spec here to dispatch it. The push is the dispatch:
  one spec file, one workflow run. Specs stay here afterwards as the job
  record (they contain no secrets and no personal data — see the repo
  README's standing rules).
- `results/` — merged results, committed back by the collect job as
  `<job_id>.json`. This is where the fleet reads outcomes from.
