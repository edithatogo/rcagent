# Policy-watch comparator correction — 7 December 2026

Refs #125 (FAW18), #126 (DR-01/02/11/20) and parent evidence PR #256. This is
an offline software observation/review aid, not a source acquisition or policy
admission. Preserve the prior 7 December source receipts and the parent PR's
exact head `4cec042c30fa83f14e97dc47fc97ae8bb63b4337`. The dependent code PR
keeps that evidence-only receiving gate separate; no source register, authority
mapping, clinical rule, dependency lock, workflow, or scheduled task is changed.

## Reproduced defect and corrected receipt contract

The original comparator omitted date-basis, alternate effective-date, version
history and historical-host-copy changes. Repeated explicit metadata-only or
not-fully-verified full-text retrievals could be classified as unchanged.
Version `policy-watch-1.1` reports an `incomplete_observation` when an
explicit retrieval gap persists without another observed change; new/changed,
unavailable and missing observations retain their distinct statuses.
`retrieval_gap` and `requires_review` are persistent review signals;
`new_review_candidate` and aggregate `has_new_review_candidates` separate
new observation deltas from recurring gaps. This is a candidate for human
inspection, **not** proof of a material policy change or an instruction to send
a notification. Compare successive observation snapshots for notification
suppression and retain last successful evidence separately for edition and
applicability review. Stale observations remain reviewable without an automatic
repeat alert. Historical-copy observation clocks alone do not change its
metadata comparison; full inputs remain fingerprinted. Older rows without
explicit retrieval status are not inferred to be complete; their source
limitations and freshness remain in the input register. No policy is accepted.

## Exact inputs and runtime

| Input | Observed Git blob |
| --- | --- |
| Original comparator | `53a2f237462abfdecc1a9c285bb0c373b5d1bb53` |
| Autonomy harness | `92908b03b43d91110d55836b6c1484a495a1b922` |
| Evidence core | `e2e6b61d5217b30023f48009e98c30b578a63b36` |
| JSON shapes | `28e4f7f93deb7ebbdd806e9d37c547d385f99740` |
| Original tests | `2785f0ea869d5d79313c51321f6efcb19d98f69f` |
| Corrected comparator, local tested | `c54550c3b716f71decb2241dabd70af6bba31e85` |
| Added tests, local tested | `179eb9caa448d3ce287eb3587ba70b726d62b78f` |
| Previous register at master `01fdbfbdea95e68ad1d5358164fdc224ac25a11f` | `9db58b24d2df44c9dc814f7bbb50dd0a8913471b` |
| Current register at parent head `4cec042c30fa83f14e97dc47fc97ae8bb63b4337` | `11fbe5882726bc1dd7e6ebc3922a27fe2e35761c` |

GitHub connector supplied exact public source files; all four imported original
modules and the original test file were reconstructed locally and matched to
their observed Git blob hashes. Isolated Linux/Python 3.13.5, pytest 9.0.2,
jsonschema 4.26.0; no source access, model calls or clinical data during
execution. This is not the repository's full locked environment.

## Regression and compatibility evidence

- RED: `python -m pytest -q tests/test_policy_watch_gaps.py` on original
  comparator: 23 failed, exit 1. Initial 18-case red/green preceded expansion.
- GREEN: `python -m pytest -q --cov=tools.policy_watch --cov-branch --cov-report=term-missing tests/test_policy_watch_gaps.py tests/test_original_contract_local_exhaustive.py`:
  115 passed, focused module coverage 97% (not repository-wide).
- Existing tests were copied and byte-verified. Hypothesis was not installed;
  a **local-only** derived test module replaced only its single finite
  integer-generator decorator with exhaustive pytest parametrisation across
  counts 2–64; all other existing cases were retained. This yielded 92
  compatibility cases. The checked-in property test and normal CI are not
  modified. Local derived test blob `95be3ba5b6bc198a51d476a7afab5000421d3de8`.
- Full repository checkout/locked validation, pinned lint/type checks and
  independent agent-panel review were unavailable/not performed. Hosted
  checks on the child and actual receiving revision remain separate gates.
  Offline-security runner issue edithatogo/repository-standards#180 remains
  open. Do not bypass it.

## Actual offline comparison of projected observations

A GitHub connector read of both pinned registers produced a comparison-equivalent
projection over all 25/26 source identities. For each identity retain
`source_id`, `retrieved_at`, `urls`, `retrieval_status`,
`full_policy_text_verified` and `byte_capture_sha256` wherever present;
also retain both values (including absence) for each changed field in the
corrected `CHANGE_FIELDS` plus `historical_host_copy`. For an added source
retain the required/semantic fields only. The exact transferred projection
encoded each old row, changed/new values and removed keys; compact JSON length
14166 and UTF-16 FNV-1a c507cbd0 matched across the transfer. Its SHA-256 is
`e54509d460e2766bdf38d924d2a66da26039ace144e5e12a52e60e7deffba7d7`.
Reconstruct previous and current rows with removals applied; use
`{"sources": rows}`, sorted-key UTF-8 JSON, two-space indentation and newline.
Projection is not a byte-identical copy of the register and the fingerprints
below must never be represented as full-register fingerprints.

Executed using the actual revised Python CLI:

```bash
python -m tools.policy_watch previous-projection.json current-projection.json --now 2026-12-07T12:00:00Z > comparison-output.json
python -m tools.policy_watch current-projection.json current-projection.json --now 2026-12-07T12:00:00Z > repeated-output.json
```

The clock is a fixed comparison clock, not acquisition time. Projected input
file SHA-256: previous `d3a599c7a3c930944a61b9cf579b4a631f9e0f3b54c01c7eb2609950a1594231`;
current `820b22c13644d5b3433377444491e247be3f4b4aa8552d58f6ca0fdc36786a56`.
Output file SHA-256: comparison
`d955681dac0d896fadcd5509010a3440418f6cbce0c77297f53f0cdd3acd4274`;
repeat `a5cb12896be90089b2fccb384b8a047a703739493b514d42ed4ca2240842e6d6`.
Projected canonical fingerprints: previous
`sha256:f7ddae9ae4f6643741b60b642cc9fbea5b769408c7061345b2bba8a7b4a8f3fd`,
current
`sha256:101d2f4505fb2aa58873d6ebb7ce237c88739e6677e36be4890160712b1a834a`.

| Outcome | Changed snapshot | Repeat of current snapshot |
| --- | ---: | ---: |
| New review candidates | 4 | 0 |
| Explicit retrieval gaps | 5 | 5 |
| Stale observations | 15 | 15 |
| Requires review | 21 | 20 |
| Automatic policy acceptance | false | false |
| Acquisition performed | false | false |

Candidates: NSW-IM, NSW-IM-LEGACY, QLD-CIM, NHS-PSIRF-PROPORTIONATE-GUIDE.
Explicit gaps: NSW-IM, NSW-IM-LEGACY, NHS-PSIRF-STANDARDS,
NHS-LEARNING-TOOLKIT and NHS-PSIRF-PROPORTIONATE-GUIDE (targeted text only,
not a comprehensive audit). The repeat is a no-new-acquisition negative
control, not verification of unchanged real-world policy. Queensland's
recorded date and identifier conflict remains unresolved independently of
its full-text access status. No new issuer checks were performed here.

When the full checkout is available, reproduce the unprojected comparison
from the two immutable Git commits and the same fixed clock:

```bash
git show 01fdbfbdea95e68ad1d5358164fdc224ac25a11f:conductor/research/death-review/sources.json > previous-sources.json
git show 4cec042c30fa83f14e97dc47fc97ae8bb63b4337:conductor/research/death-review/sources.json > current-sources.json
uv run --no-sync python -m tools.policy_watch previous-sources.json current-sources.json --now 2026-12-07T12:00:00Z
```

The unprojected execution is still pending; full-input fingerprints must be
recorded from that actual run, not inferred from the projection. Preserve
the parent source records and the existing clinical and applicability holds.
