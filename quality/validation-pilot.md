# Advisory test selection and documentation validation pilot

Track 13, FA04/FA05, issue #125; continuation of
[the development validation guide](development-validation.md) in #209.
Status: isolated executable candidate; not qualified for acceptance or rollout.
All required Quality, coverage, security, review and receiving checks remain
unchanged. No production dependencies or shared workflows are modified.

## Local documentation preview

From the repository root in the ordinary locked development environment,
with a clean committed candidate and the full ancestor commit SHA:

```sh
uv run --no-sync python -m quality.documentation_preview \
  --base "$BASE_SHA" --reviewed-doc quality/development-validation.md
```

Only explicitly reviewed modifications of existing regular prose files
under docs/ or quality/ can receive the documentation preview. Review the
actual consumers before passing any path. The example is not a blanket
declaration that Markdown is non-executable. The command checks whitespace,
Unicode hazards, Conductor/repository contracts, and selected governance and
schema tests using the repository's existing tooling. The ordinary Vale and
all other required hosted checks still run. No new/add/delete/rename/mode
change, unknown path, mixed scope, invalid diff, shared contract, policy or
non-text resource is admitted by the classifier. Such changes use the
original full validation command. The preview is not a merge check.

## Automated testmon shadow comparison

Upstream [testmon documentation](https://www.testmon.org/) describes the
noselect, nocollect and no-testmon modes and limitations on static resources.
The [candidate release](https://pypi.org/project/pytest-testmon/2.4.1/) is MIT,
Python >=3.11, and provides a universal wheel. Its published SHA-256 is in
testmon-pilot-requirements.txt. This pins the candidate bytes, not publisher
identity or security; PyPI reports no provenance
attestation for the wheel. Do not install into the normal acceptance venv.

Use a dedicated public/synthetic checkout, a disposable external environment,
no credentials, no private files or ignored test resources, and an offline
test phase after approved dependency installation. In POSIX shell, choose an
unused absolute path PILOT_VENV outside the checkout, and set:

```sh
export UV_PROJECT_ENVIRONMENT="$PILOT_VENV"
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv pip install --python "$PILOT_VENV/bin/python" --no-deps --require-hashes \
  --only-binary :all: -r quality/testmon-pilot-requirements.txt
uv pip check --python "$PILOT_VENV/bin/python"
```

Stop if the candidate fails dependency or runtime checks; do not resolve
missing dependencies by changing the normal lock. On Windows use the
equivalent environment/interpreter paths. The candidate is not installed
automatically by the normal sync. Never enable cloud storage, tmnet, or
shared/hosted testmon caches. Neither SQLite nor native reports are uploaded.

Start with a clean, passing baseline that includes the pilot code. Choose a
fresh, non-existent STATE_DIR outside the checkout, on the same local machine:

```sh
"$PILOT_VENV/bin/python" -m quality.testmon_shadow seed --state "$STATE_DIR"
```

Seed runs every test twice: first with testmon collection and no selection,
then without testmon. It requires matching nonempty exact pytest node IDs
and native setup/call/teardown outcomes, zero exits, unchanged clean HEAD,
unchanged environment identity, and a generated database. The independent
unfiltered run supplies the full collection inventory.
State includes revision, environment fingerprint, report and database hashes.
Create one reviewed, committed synthetic Python change in the same disposable
checkout (no change to the pilot itself) and run:

```sh
"$PILOT_VENV/bin/python" -m quality.testmon_shadow compare \
  --state "$STATE_DIR" --reviewed-python tools/example.py
```

Replace tools/example.py with the actual reviewed changed path. Repeat the
option for each reviewed path; without it the comparison runs the unfiltered
oracle only. The runner selects with testmon without updating the baseline
database, then always executes an unfiltered pytest oracle for a valid seed.
Unsupported scope executes the unfiltered oracle alone. The JSON receipt
records counts, timings, missed failures, omitted changed outcomes, outcome
mismatches, unexpected identities, stable source and baseline/full identity
parity. A collection or execution failure or invalid receipt still produces
a failed comparison receipt with bounded error category and available exit
status. The attempt stays consumed. Native phase outcomes distinguish skip,
xfail, xpass and strict xpass; incomplete collection or report evidence fails.
Every receipt declares acceptance false. A failing full oracle remains
failing even if the selected suite detected the same fault. A stale, missing,
changed or consumed seed is refused; use ordinary full validation instead.
Each state is single-use. This comparison is not a coverage gate and is not
the existing full-validation command. After the experiment, return to the
original locked environment and run tools.full_validation before acceptance.

## Evidence and remaining qualification

The six Python source/test blobs in this increment were executed as an
isolated prototype with Python 3.13.5, pytest 9.0.2 and Git 2.47.3.
Three RED collections failed before the relevant modules existed. The final
focused run passed 12 tests and 12 unittest subtests. A real pytest xunit1
report contained 12 distinct parsed identities. The classifier's real Git
test distinguishes a reviewed prose modification from a mixed JSON change.
Tests and executable pilots are isolated under quality/ and preview-tests;
run explicitly from the checkout root:

```sh
uv run --no-sync python -m pytest quality/preview-tests -q
```

The ordinary full suite remains unchanged. The isolated source prototype
above is historical; the subsequent qualification-only branch supplied
actual pinned-runtime and rcagent-suite evidence:

- [Hosted run 46403328515](https://github.com/edithatogo/rcagent/actions/runs/46403328515)
  at advisory source fabd49f34b17fcc72f73c61d9ba5c4c51ab9415a used
  Python 3.15.2, pytest 9.2.0 and hash-pinned testmon 2.4.1. All 16
  preview tests and 12 subtests passed. Both full baseline runs passed
  3,320 tests with exact node and phase-outcome parity. Seed took 299.747 s;
  the independent unfiltered baseline took 84.460 s.
- A single disposable synthetic diagnostic-text change selected 8 tests
  (0.647 s); the full oracle ran 3,320 (89.111 s). Both detected the same
  expected failing node with zero omitted failures, omitted changed
  outcomes, mismatches or unexpected identities. This is one controlled
  case, not a representative speedup or a reduction in required CI.
- Cold/warm same-run fresh-venv locked sync took 10.950 s and 0.123 s,
  with equal installed distributions. Cross-run cache restoration and
  production cache adoption remain separate.
- The subsequent review correction at cf8ea62a59c02b1d20efdbb3d40b04b82c3e4fb7 preserves
  structured failure evidence for a consumed attempt, including collection
  errors and missing/malformed receipts. Five regression cases failed on
  the previous code; nine focused tests passed on the corrected code in
  the isolated local Python 3.13.5 / pytest 9.0.2 environment. The new
  source/test blobs are received unchanged from that branch. Exact-head
  hosted qualification of this correction and independent review remain
  required. No temporary qualification workflow is received.

Native pytest reporting replaces the JUnit reader in the shadow runner;
legacy XML helpers are retained only for historical regression tests.
Collection-level skips and subtest reporting, static/ignored resources,
subprocess and environment invalidation, representative change families,
cross-platform parity and cache isolation remain open. The classifier and
runner are advisory; every comparison retains acceptance false. Do not
promote selected-only checks or infer estate-wide savings from this pilot.

Ownership: #209 owns only the new quality files; leave #143, #208, the
workflow PRs, lock owners, and existing receiving coordinator intact.
Rollback is removal of these new pilot files, not changing the full gate.

## 9 December — selector failure modes and test-effectiveness follow-up

F04/#125; related central [#19](https://github.com/edithatogo/repository-standards/issues/19)
and [PR #400](https://github.com/edithatogo/repository-standards/pull/400).
The [six-case qualification](https://github.com/edithatogo/rcagent/actions/runs/48319113895/job/148356458622)
at `5ccb507729cbabba1f5f9de6a7630c3bd2034083` ran Python 3.15.2,
pytest 9.2.0, Testmon 2.4.1 and pytest-impacted 0.47.2. Each engine found
4/6 seeded failing nodes: the dynamic selector missed static JSON and
subprocess changes, while the static selector missed computed imports and
subprocess changes. Both returned process exit zero on certain empty
selections. Preserve the independent full oracle and conservative full
routing for uncertain scope; no combined-selector admission. On this
six-test synthetic suite, selector overhead exceeded the full execution
cost. Earlier successful 3,320-test pilot results are distinct evidence.

Add six permanent preview regressions reproducing the two empty-success
receipt shapes (native exit zero or overridden exit five), and confirming
that legitimate no-tests status five cannot hide a failure in the full
oracle. Locally all six passed on Python 3.13.5/pytest 9.0.2, with native
receipt source blob `d4759d0b567b462603074ac0f48562bc615b2889` verified
byte-for-byte against the receiving revision. The acceptance receipt
validator is unchanged. Execute the advisory preview suite explicitly.

[Unprofiled performance and mutation canary](https://github.com/edithatogo/rcagent/actions/runs/48322573888/job/148368830947)
at `9d7a32622f4a3d192734859ba53e15a76810fc82` qualified exact-wheel
pyperf 2.11.0 and measured 30.7 +/- 0.2 ms and 30.7 +/- 0.3 ms in two
24-value batches of the existing synthetic schema/provenance workload.
The second batch had an instability warning; no threshold or improvement
is claimed. The Docling synthetic receipt validator mutation baseline
generated 25 mutants: 21 killed, 3 survived, 1 error, with 8 unmodified
tests passing. Raw benchmark/mutation artifacts:
[16293664940](https://github.com/edithatogo/rcagent/actions/runs/48322573888/artifacts/16293664940)
(archive digest recorded in the run log, retention 14 days).

The test-only follow-up covers the three surviving mutation locations:
non-object validation, a missing required challenge class after rebinding
the hash, and deterministic CLI report serialization. It also adds a
metamorphic case-permutation relation: semantic validation is invariant
under reordering the cases with a new matching hash, while the original
hash must be rejected. No source validator, receipt semantics, required
release-admission mutation gate, normal dependency lock, or workflow
changes in this receiving proposal. Repeat the separate advisory mutation
experiment against these exact tests; investigate the error separately,
never classify it as a kill. The actual-suite comparison and wider
qualification remain separately tracked, not completed by this note.
