# Legacy evaluation reconciliation evidence

## Source and scope

Base commit: `d67809c75f63098746b282b7cbc45c784ffc74ee`.
Base tree: `a8bc88b8367710aaa14e8de1b514a90efe017a78`.
Date basis: 20 December 2026, Australia/Brisbane.

[Reconciliation](../../../conductor/reconciliation/20261220-legacy-evaluation.md)
contains per-track findings, canonical mappings, conflicts and recommended
historical dispositions. [Source inventory](./source-inventory.json) retains
186 exact public Git blob identities and byte counts. No historical file,
registry, protocol, source case, score, model authorization or shared-track
metadata is modified.

## Reproduction

From an unchanged checkout of this PR:

```bash
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run --no-sync python -m tools.legacy_evaluation > /tmp/legacy-evaluation-current.json
uv run --no-sync python -m pytest tests/test_legacy_evaluation.py tests/test_evaluation_preflight.py tests/test_benchmark_harness.py -q
uv run --no-sync ruff check tools/legacy_evaluation.py tests/test_legacy_evaluation.py
uv run --no-sync ruff format --check tools/legacy_evaluation.py tests/test_legacy_evaluation.py
uv run --no-sync ty check tools/legacy_evaluation.py tests/test_legacy_evaluation.py
uv run --no-sync basedpyright tools/legacy_evaluation.py tests/test_legacy_evaluation.py
```

The adapter emits JSON to stdout and makes no model call, network request or
source write. It preserves all 225 planned slots as execution-unverified and
unadmitted; all 55 CSV records retain their original fields. Missing data is not
converted into a failed or abstained modern attempt. A matching template size
does not establish execution.

The source inventory is a pinned Git-tree observation. The adapter produces a
current working-tree observation and SHA-256 hashes. These have distinct scope
and identities. Neither authenticates private/off-repository historical custody.

## Validation state at initial publication

Three read-only audits examined legacy run evidence, supporting tracks and
canonical contracts at the base. The GitHub recursive tree was complete
(`truncated:false`) and contains 186 selected historical blobs, four non-empty
H0/H8 result templates and 24 empty H0–H8 scaffolds.

Runtime validation is **pending**, not passed. Direct Git clone/full locked sync
failed TLS verification for the existing Git dependency. An isolated local
clone was created from the matching existing repository; two filesystem-full
conditions and subsequent environment resets prevented a durable test run.
The scoped validate/lint/assurance install completed once, but that environment
was lost before tests. No TLS verification, approval, test gate, protection,
dependency version or evidence boundary was weakened.

The PR's existing public-runner Quality workflow can execute the unchanged
locked gate. The model-study workflow is restricted to its separate owned
branch and does not authorize a model call on this reconciliation branch.
Record actual hosted results and exact revision separately. Queued, skipped or
earlier-revision checks are not current validation.

## Review and receiving

The required acceptance, evidence-integrity and safety/privacy review records
will be appended after review of the exact implementation revision. All three
agents participated in the initial read-only audit and share the parent task
context; this is disclosed agent review, not human independence or numerical
inter-rater agreement.

Formal archival, protected merge and integration belong to receiving agents.
Archive-as-superseded is not completion of the historical experiment. Existing
negative studies, missing source admission and genuine H8 observations remain
explicit in the reconciliation.
