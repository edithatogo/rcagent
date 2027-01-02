# Track 18 CM01 — fresh bounded adapter/artifact verification

**Result: PASS for the requested local integrity and canonical-envelope checks. Retain the existing adapter; no rewrite or adapter source repair is indicated by these checks.**

This report contains new observations after executor recovery. The prior JSON and narrative are separately reconstructed from conversation context in historical/prior-report.json and historical/prior-report.md. Lost sidecar logs were not recovered. Prior results are not relabelled as fresh execution.

## Verified outcomes

| Check | Fresh outcome |
| --- | --- |
| Candidate pin | 08ba6a0648cd60f0b0b126b30b7183be92c7b266 |
| Producer pin | c977621e6246766c6d4c2d4f30b1fc3088dd8fb7 |
| Manifest | 221 of 221 entries checked; zero mismatches. |
| Artifact bytes | 991,780 across the 221 entries. |
| Source identity | Every entry matches declared size/SHA-256 and pinned Git bytes; the working manifest also matches Git. |
| Inventory | No missing or extra tracked files after allowing for the deliberately self-excluded manifest. |
| Integration envelope | Canonical CLI exit 0; 24 local artifacts, 128,579 bytes. |
| Retrospective release envelope | Canonical CLI exit 0; 20 local artifacts, 119,672 bytes. |
| Result reproduction | Both fresh result objects are semantically identical to their retained reports. |
| Release assets | All three actual local 0.3.2 files match declared sizes and SHA-256 values. |
| Rehearsal archive | 1,144,939 bytes; recorded SHA-256 matches. |
| Postflight | Candidate and standards producer retain clean tracked state and no diff against reviewed pins. |

This is read-time integrity verification, not an atomic snapshot or producer authentication.

## Source and content identities

| Item | SHA-256 |
| --- | --- |
| Artifact manifest (37,091 bytes) | 0de7a4a47fb330fc64a33be65868a5c5590fc86b319f569b7fe54f8dacbce0f5 |
| Current maintained wrapper | bcd7c8c20f06ffacfb37a8b2458cd3754cd858cbcc6a772e0ed3f6b668ea1bcc |
| Immutable attempt-3 wrapper | b2cd52d99ed2f833e31709ac53617d564c047b548f0b967ea5122215009cefc7 |
| Producer scripts/research_evidence.py | 732f59124c9aaaed029fe9b111b5fad40c06ec8dc0708a38c1e8799bec06e0e6 |
| Producer scripts/_schema_validation.py | af3795e69cbdde2686459a51d2135e8c3fc1d667fd33c0ba7d8d7d7284fd7578 |
| Producer schemas/research-evidence-run.schema.json | f731085fe2c57238276938f5ff61f25b0d0ed732d589683deb21f56dc507085e |
| Raw attempt-envelope.json | 1710ae0daa8ac0cffcca4dd5780b4a50cc947f998a6413b15f8ab4d70638dfbd |
| Raw release-attempt-envelope.json | 9d216501d9bbe6b2c4853288443ad7f03d8fc1cdcbfdb317c57c5873cae89454 |

The wrapper identities intentionally differ. The maintained source adds timeout partial-stream and command-receipt retention; the successful immutable attempt retains its original source. The retained regression reports nine checks. This review rehashed it, without rerunning or rewriting the attempt.

## Exact canonical commands executed

The working directory for each command was /workspace/scratch/2ad9753960bb/repository-standards-evidence. The unchanged producer, schema and _schema_validation.py were checked against the pinned Git bytes.

```text
PYTHONPATH=/usr/lib/python3/dist-packages
PYTHONDONTWRITEBYTECODE=1
GIT_OPTIONAL_LOCKS=0
```

```sh
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python /workspace/scratch/2ad9753960bb/repository-standards-evidence/scripts/research_evidence.py verify /workspace/scratch/2ad9753960bb/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration/attempt-3/attempt-envelope.json --artifact-root /workspace/scratch/2ad9753960bb/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration/attempt-3
```

Exit **0**; command ledger ID **0019**; unchanged stdout JSON saved as fresh/canonical-integration-verification.json.

```sh
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python /workspace/scratch/2ad9753960bb/repository-standards-evidence/scripts/research_evidence.py verify /workspace/scratch/2ad9753960bb/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration/attempt-3/release-attempt-envelope.json --artifact-root /workspace/scratch/2ad9753960bb/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration/attempt-3
```

Exit **0**; command ledger ID **0020**; unchanged stdout JSON saved as fresh/canonical-release-verification.json.

The default runtime is Python 3.12.16. Existing system fastjsonschema 2.21.1 was exposed through PYTHONPATH; its source-file hashes are recorded in fresh/canonical-verification-summary.json. No dependency installation or cache creation was needed. This environment is reported as observed, not as requalification of the historical Python 3.15.2 environment or the complete upstream toolchain.

Manifest verification used these exact Git commands:

```sh
git --no-optional-locks -C /workspace/scratch/2ad9753960bb/rcagent show 08ba6a0648cd60f0b0b126b30b7183be92c7b266:conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration/artifact-manifest.json
git --no-optional-locks -C /workspace/scratch/2ad9753960bb/rcagent ls-tree -r -z 08ba6a0648cd60f0b0b126b30b7183be92c7b266 -- conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration
git --no-optional-locks -C /workspace/scratch/2ad9753960bb/rcagent cat-file --batch
```

Batch stdin is preserved in fresh/manifest-git-objects.txt in manifest order. Standard-library hashlib.sha256 checked every actual file and committed blob, with byte-count and before/after file-stat stability checks. fresh/manifest-verification.json retains all 221 expected/observed/committed comparisons. commands.jsonl and logs/ retain exact argv, environment overrides, timing, exit values and hashed compressed stdout/stderr.

## What the verifier passed and what it does not prove

Both envelopes have envelope_valid, definition_identity_verified and local_path_identity_verified_at_read true, with zero unavailable or externally unverified references. Both retain false for producer_authentication_verified, durable_retention_verified, scientific_status_verified and atomic_bundle_snapshot_verified.

Integration run ID: sha256:c7a226b2d159ba24ac71c2b615cd93f94762df65834d6a267b265c24affffac0.

Retrospective release run ID: sha256:4c17b7c90b1161dcc191be93d39674a6f686dae1559d852b4a77e76c68055051.

The same run identities are preserved. The verification rerun is not a new scientific attempt, new release rehearsal or published-download observation.

## Retained Align and failure boundaries

The manifest-verified document has two genuine documentary frameworks/editions/sources: project requirements and verification observations. It contains 36 requirement records (30 project requirements plus six observation records), six proposals, four candidate-for-review dispositions and two abstentions. Model revisions and confidence values are all null. There are zero trusted reviewers and no reviewed assertion IDs. These observations come from retained JSON, not new Rust execution or clinical validation.

| Historical record | Preserved outcome | Rerun here? |
| --- | --- | --- |
| Attempts 1, 2, 3 | Original passed summaries, original run IDs and timestamps | No |
| Historical consumer offered current producer | Exit 1, expected exit 1, expectation_met true; failure stdout preserved | No |
| Rust extraction | ENOSPC failure retained | No |
| Old-wrapper timeout regression | Actual timeout propagated, then missing retained stdout caused failure | No |
| Maintained-wrapper timeout regression | Actual 0.4-second timeout propagated; nine checks passed | No |
| Prior reviewer cache preparation | Completion remains unknown; reset destroyed temporary state | No success inferred |

These records and their hashes are separately preserved in fresh/history-preservation.json, and their original files remain unchanged within the verified manifest.

## Retained local release assets

| File | Observed bytes | Observed SHA-256 |
| --- | ---: | --- |
| rcagent-mermaid-clinical-diagrams-0.3.2.tgz | 83,492 | 3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee |
| distribution-manifest.json | 24,106 | f7c6678349bf16e67dfddf06d8207d61c8de6644b5a1ff44fbb7299810609102 |
| pedigree-interpretation-review-0.3.2-20270102.zip | 80,806 | 8d87d75b0b63e4986f47da5841570e43121f1ab0271f70e96a2eadd7175cd9ff |
| local-rehearsals.zip | 1,144,939 | a0cf3977a182a65d0d49cdc095234a580612b996a98ddc2d5318e3d8205d154c |

The release-automation directory survived, but its .git file points to missing repository metadata after reset. A git show failed with exit 128; the review helper then failed JSON parsing before asset inspection. No shared metadata was repaired. The bounded recovery compared the surviving descriptor and qualification bytes with their already-verified immutable attempt-3 copies; both are identical. The actual local asset/archive bytes were then checked against those records. This establishes content identity without a fresh claim about the broken worktree HEAD.

Other retained inspection failures: a root-level dependency-filename probe returned exit 2 because guessed filenames were absent; a report-rendering JavaScript delimiter error occurred before shell execution and was corrected. Neither is a canonical-verifier failure. Both actual canonical CLI invocations passed on first execution.

## CM01.14 external gate

The existing disclosure, compatibility, maintenance, deprecation and standards-drift policies remain as assessed in the prior report and were not rewritten.

On resumption the user reported a live-connector observation: release 507225659 remains draft with no assets; workflow 53272847839 is queued. This report attributes that state to the user and does not claim an independent live query. A draft with no assets and a queued run do not meet publication, anonymous-download or downloaded-consumer receiving gates.

Local asset integrity and both retained envelopes now have fresh verification. CM01.14 is not closed; no publication, dispatch, network call, paid provider, real data or clinical authority was involved.

## Scope and remaining work

- No Rust/Cargo command, full adapter rerun, package installation, build cache or installed-consumer execution was performed.
- Candidate and producer postflight diffs and tracked status are clean; shared production, Conductor and workflow files were not written.
- Manuscript/claim-map substantive review was not added to this bounded continuation.
- No adapter rebuild is required to support the completed local integrity results. External release/download receiving remains with D and its own receipts.
- The result confers no producer authentication, durable-retention verification, scientific approval or clinical authority.

## Saved evidence

- review-results.json: structured fresh report, exact commands, hashes, limitations and evidence-file index.
- fresh/manifest-verification.json: every manifest-to-working-to-Git comparison.
- fresh/canonical-integration-verification.json and fresh/canonical-release-verification.json: actual producer stdout.
- fresh/canonical-verification-summary.json: producer/dependency identities and command records.
- fresh/history-preservation.json: historical successes/failures and fresh-versus-retained equality.
- fresh/release-asset-verification.json: actual local asset/archive identities and metadata limitation.
- fresh/alignment-boundary-observation.json: retained proposal and authority observations.
- fresh/postflight.json: final clean-source checks.
- historical/prior-report.md and historical/prior-report.json: prior review reconstructed separately from context.
- commands.jsonl, sources.jsonl, logs/: bounded reproducibility evidence.

This is agent engineering review for sole integrator D, not human or clinical authority.
