# Merge-conflict observer adoption — 2 December 2026

## Bounded Track 13 task

Task `FA-MC01` is an additive repository-engineering maintenance task under
[Track 13](index.md), [FA04/FA13](spec.md) and
[issue 125](https://github.com/edithatogo/rcagent/issues/125). It adopts the
existing central observer through one immutable reusable-workflow caller.
The user's conflict-first rollout instruction authorises this bounded task.
The existing GitHub PRs and Track 12/14 scientific, clinical and source-ownership
lanes retain their files, acceptance criteria and current status.

This record is the task's bounded context, path reservation and local receipt.
It does not edit the shared Track 13 plan/index/metadata/evidence held by the
current scientific integrations. Only these two new paths are reserved:

- `.github/workflows/merge-conflict-reconcile.yml`
- `conductor/tracks/frontier-assurance_20261113/merge-conflict-detector-adoption-20261202.md`

Base `d324cedb89e6e76676013c16b63f5cf04aef06ce`, Git tree
`55a67aa8854ee9269a11086f0f83ec75d7a5ffb4`, default branch `master`.
The six open PR heads and their complete file lists were rechecked before this
proposal; none owns either new path. In particular, PRs 230/233 retain their
shared Track 13 and scientific records; PRs 231/232/237/239 remain independent.
No dependency or shared schema changes are needed for this observer.

## Exact dependency and boundary

The caller selects
[repository-standards at 815472862ddc38564816363f1d7d98a9a83306dd](https://github.com/edithatogo/repository-standards/blob/815472862ddc38564816363f1d7d98a9a83306dd/.github/workflows/reusable-merge-conflict-reconcile.yml).
Shared workflow Git blob `8f05c4e0f48445c1c45da0027a9f3541a2dd49f2`;
SHA256 `6d88a693cd681cbe03b426679deb68c1b780948c87e8467931eca636a46c90a4`.
The actual shared job has a 12-minute limit and prepares at most two bounded
proposals per invocation. Its immutable checkout selects central source only,
with persisted credentials disabled. The caller SHA256 is `96a551ad81ddd1104e7d795daba7aea88616e20ec8dee2b19a5819a625cbb2a8`.

The observer handles PR metadata events, pushes to `master`, other-workflow
requested/completed events, manual invocation and a daily backstop. A self-event
guard and serialised concurrency prevent recursive observer execution. It has
only `contents: read` and `pull-requests: read`, inherits no secrets and runs no
RCAgent/PR checkout or code. Public Git objects may be examined in disposable
bounded storage to produce candidate observations. No branch writes, PR merges,
model execution, real-case processing or clinical/scientific admission occur.
GitHub remains the source of record for PR state; this caller does not create a
second clinical or operational system of record.

## Local validation and review state

- [x] Read AGENTS, CONSTRAINTS, the Conductor workflow/product safeguards and
  the selected Track 13 specification, metadata, plan and bounded context.
- [x] Confirm exact base, immutable shared-source identity and disjoint paths.
- [x] Validate the complete caller against the canonical renderer for `master`.
- [x] Actionlint 1.7.12 and Zizmor 1.31.1 offline/pedantic pass for the new caller.
- [x] Existing focused tests pass: `python -m pytest -q
  tests/test_quality_dependency_cache.py tests/test_full_validation.py` reports
  **9 passed**. These tests retain the locked-cache and complete-gate contracts.
- [~] Reviewable PR preparation; integration/security/correctness review and
  exact published-head hosted checks remain part of acceptance.
- [ ] Receive the caller through normal protected integration and record an
  actual default-branch observer run before claiming deployment.

The focused tests used CPython 3.15.2, pytest 9.1.1 and PyYAML 6.0.3 from an
isolated tooling environment, with RCAgent imports resolved in this checkout.
This is not a full RCAgent locked-environment or platform-matrix receipt.
`uv sync --locked --extra validate --extra test --extra lint --extra assurance`
and `uv run --no-sync python -m tools.full_validation`, the required hosted
matrix, mutation/profile checks and the 90% coverage contract remain required.
No tool-unavailable check is represented as passed; no strict typing baseline,
coverage allowance, property/mutation test or existing gate was altered.

Only public repository metadata and synthetic policy fixtures were used.
No clinical source, data licence, private-data access, model or release authority
is inferred from engineering review. This maintenance task does not complete
Track 13, D3, Checkpoint B, scientific studies or clinical qualification.

## Handoff and rollback

The integration lane publishes this isolated two-file proposal, confirms the
fresh base and review roles, then inspects native checks before normal merge.
Revert these two new files to remove observer adoption; the central workflow,
existing PRs, current Quality workflow and scientific evidence stay untouched.
A source-pin update requires a fresh review of the shared source and caller.
