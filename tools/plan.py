#!/usr/bin/env python3
"""Plan step for the batch workflow: resolve the job spec, validate it and
emit the chunk matrix for the fan-out.

Spec resolution:
  - workflow_dispatch: $SPEC_INPUT (a repo path) wins.
  - push: the newest jobs/pending/*.json added or modified in the push
    event payload ($GITHUB_EVENT_PATH) wins. API-created commits carry
    null file lists in the payload, so a git fallback (diff of HEAD in
    the checkout) covers connector dispatches.

Outputs (to $GITHUB_OUTPUT): job_id, job_type, chunks, spec, matrix.
"""
import json
import os
import re
import sys

KNOWN_TYPES = {"sha256_verify", "photo_chunk"}


def resolve_spec():
    spec_input = os.environ.get("SPEC_INPUT", "").strip()
    if spec_input:
        return spec_input
    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    if event_path and os.path.exists(event_path):
        with open(event_path) as f:
            event = json.load(f)
        candidates = []
        for commit in event.get("commits", []):
            for path in commit.get("added", []) + commit.get("modified", []):
                if path.startswith("jobs/pending/") and path.endswith(".json"):
                    candidates.append(path)
        if candidates:
            return candidates[-1]
    # Fallback (17 Dec 2026): for commits created through the GitHub API,
    # the push event payload carries added/modified as null — measured on
    # run 50048178914. Resolve from the checkout instead: deepen the
    # shallow clone, then take the pending specs changed by HEAD itself.
    # Each run checks out its own triggering SHA, so this stays correct
    # when several dispatches land close together.
    import subprocess

    subprocess.run(["git", "fetch", "--deepen=100", "origin"],
                   capture_output=True)
    out = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
        capture_output=True, text=True)
    git_candidates = [p for p in out.stdout.splitlines()
                      if p.startswith("jobs/pending/") and p.endswith(".json")]
    if git_candidates:
        print(f"resolved spec via git fallback: {git_candidates[-1]}")
        return git_candidates[-1]
    raise SystemExit("could not resolve a job spec for this event")


def main():
    spec_path = resolve_spec()
    with open(spec_path) as f:
        spec = json.load(f)

    job_id = spec["job_id"]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", job_id):
        raise SystemExit(f"job_id is not slug-safe: {job_id!r}")
    job_type = spec["job_type"]
    if job_type not in KNOWN_TYPES:
        raise SystemExit(f"unknown job_type: {job_type}")
    chunks = int(spec["chunks"])
    if not (1 <= chunks <= 20):
        raise SystemExit(f"chunks must be 1..20, got {chunks}")

    matrix = json.dumps({"chunk": list(range(chunks))})
    out = os.environ["GITHUB_OUTPUT"]
    with open(out, "a") as f:
        f.write(f"job_id={job_id}\n")
        f.write(f"job_type={job_type}\n")
        f.write(f"chunks={chunks}\n")
        f.write(f"spec={spec_path}\n")
        f.write(f"matrix={matrix}\n")
    print(f"planned {job_id} ({job_type}) in {chunks} chunks from {spec_path}")


if __name__ == "__main__":
    main()
