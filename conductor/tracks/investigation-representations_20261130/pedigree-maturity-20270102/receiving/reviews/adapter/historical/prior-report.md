# Track 18 CM01 — prior boundary and evidence-adapter review

> Preservation note: reconstructed from the previous final response in this conversation after the executor reset destroyed its /home and /tmp sidecars. This historical report preserves the prior findings and limitations; it is not updated with resumed verification. Its complete structured counterpart is prior-report.json. The original command-log files were not recovered.

## Recommendation and prior execution limit

Retain the existing adapter. The inspected implementation supports reuse; a rewrite is not justified. Its source uses actual Align and repository-standards interfaces, keeps the historical producer compatibility boundary explicit, and does not manufacture model hashes, reviewed assertions, clinical authority or artificial standard editions.

Independent receiving verification was incomplete. The execution environment went offline before the current artifact-manifest audit, a fresh consumer/verifier run, substantive manuscript claim inspection, or public-release outcome verification. The prior review did not close CM01.14 or certify the whole manuscript/evidence package.

No production files, Conductor records, workflows, release state or external messages were changed. No provider/model or real-data execution was performed. The interrupted cache-preparation operation had unknown completion state.

## Frozen source identities

| Input | Exact revision |
| --- | --- |
| Requested candidate | 08ba6a0648cd60f0b0b126b30b7183be92c7b266 |
| Main and release automation | 4b12b0b4db4240ddc09e11f78b5c1053dd6b24a3 |
| Align | 03ff83e050fa1e6fd6b386520e9bca4b6b4eec52 |
| Current standards producer | c977621e6246766c6d4c2d4f30b1fc3088dd8fb7 |
| Historical standards producer | d88303bf133e887c68a05602c462b5f8fd3f894e |
| Adapter requirements input | 5daeb2e96f6fbc2cf8f0e41662226d51ddaffae9 |
| Adapter historical release-evidence input | b1c9e10a9e715bcfba53e4652d2c4236ef88f775 |
| Qualified 0.3.2 package source | 4531d71676ba3725297b7332cdabbc31e09f7857 |

The candidate abbreviated revision was resolved with git rev-parse 08ba6a0^{commit}. Initial tracked statuses were clean. Subsequent scoped status for the programme, clinical package and release helper/workflow was clean for candidate, main and release automation.

The governing repository AGENTS.md, Mermaid synthesizer skill, programme README, requirements/protocol and audit contract were read. PM-R04 requires actual API/pin compatibility and no fake edition splits/model hashes; PM-D01 requires disclosure across visible output, hidden metadata and reading alternatives; PM-D02 requires actual downloaded-release qualification, exact identities, consumer evidence and maintenance/receiving evidence. Agent engineering review confers no human, clinical or institutional authority.

## API compatibility and boundary assessment

The Rust consumer calls AlignmentDocument::from_json, validate, digest; DecisionHistory::propose; assess; ReviewedSelection::from_histories and checked_ids_for; coverage and structural_diagnostics. The declarations were located in pinned Align source. The document contract, source/span assessment and reviewed-selection handling were inspected. ReviewedSelection ignores histories not in Reviewed state; reviewed histories require permitted reviewers and current binding. The adapter constructs proposals and passes an empty reviewer registry.

The Python adapter uses the current producer's load_json, definition_id, validate, verify_artifacts, render_pipeline and actual verify CLI with --artifact-root. The producer validates envelopes, recomputes definition identity, checks bounded local artifact bytes and leaves producer authentication, durable retention, scientific verification and atomic snapshot claims false. The pipeline is descriptive and non-executable.

This supported source compatibility and the historical execution account, but no fresh compile or API execution completed.

### Historical pin refusal

Align's unchanged Python fixture hard-codes d88303bf133e887c68a05602c462b5f8fd3f894e and checks HEAD before producer import. A different revision raises an unreviewed-producer error and returns exit 1. The adapter preserves this boundary, runs the fixture against the historical producer, then expects refusal against c977621.... Its own envelopes use that current producer separately. Changing the historical constant simply to remove refusal would be incorrect.

| Retained check | Reported result | Prior review level |
| --- | --- | --- |
| Align contracts | 11 passed | Source and exit-0 command receipt inspected; count from retained report |
| Historical Python consumer | Passed | Contract and command inspected; not rerun |
| Historical consumer with current producer | Expected exit 1 | Refusal source confirmed; not rerun |
| Current producer focused suite | 18 passed | Test source/actions inspected; count from report |
| Rust wrapper compilation | Exit 0 | consumer-build.json inspected |
| Latest attempt summary | Passed | attempt-3/summary.json inspected |

### No invented identities or artificial editions observed

The two documentary inputs are actual project requirements and actual generated verification observations. They have content-derived source identities, lengths and revisions, under separate project-requirement and verification-record frameworks. They are not NSGC editions or invented development/calibration/evaluation splits.

Assertions have confidence null and model_revision null. Configuration has model_revision null, no trusted reviewers and no publication authority. This matches model-free documentary assertions under the inspected Align gate.

The adapter source has four present observations and two negative observations. The retained report says four candidates for review, two abstentions and zero reviewed assertions. Coverage concerns six verification records, not completion of all 30 project requirements. The conclusion is adapter-scoped, not a completed audit of all E1–E5 model identities or manuscript claims.

## Integrity binding

The adapter reads requirements and historical material from explicit Git revisions, checks the three pinned checkouts, preserves producer/adapter source copies, derives source and span hashes from bytes, checks the retained archive, binds the historical release helper and consumer verifier to their executed identities, verifies retained asset byte counts/digests, and creates separate integration and retrospective release envelopes. It calls the canonical verifier and CLI and preserves an explicit changed-artifact rejection control.

The canonical verifier denies producer authentication, durable retention, scientific status verification and atomic bundle snapshot verification. It rejects linked artifact paths; continuation must use real artifact directories rather than the workspace report symlink as --artifact-root.

| Wrapper identity | SHA-256 |
| --- | --- |
| Current maintained wrapper | bcd7c8c20f06ffacfb37a8b2458cd3754cd858cbcc6a772e0ed3f6b668ea1bcc |
| Successful immutable attempt-3 wrapper identified by retained review | b2cd52d99ed2f833e31709ac53617d564c047b548f0b967ea5122215009cefc7 |
| Rust consumer | 2857e913e01918be3c80d1845fcd7add7b6dae687298bb6929a59d0374f63be3 |

The maintenance review explains that the change records partial stdout/stderr and a timed_out command receipt before re-raising TimeoutExpired. It reports a real shortened-budget red regression followed by nine green checks and explicitly states that original attempts were not rerun. Current source contains that handling. Preserve the difference; do not pretend historical attempt 3 ran the maintained wrapper.

The current manifest had 221 entries. The earlier review's 213 entries/zero mismatches was not transferred to those current bytes. The prior review did not complete rehashing the current entries, the actual release assets or fresh verification of either canonical envelope.

## CM01.14 gate assessment at prior cutoff

Policy is substantial and already in the release README; absence of a standalone maintenance.md is not a finding of missing policy.

| Gate | Present evidence | Prior missing verification |
| --- | --- | --- |
| Visible/hidden SVG disclosure | Symbols, labels, reading alternative and embedded canonical source covered in policy | Exact receiving-source executable examples and admission checks |
| Canonical JSON | Complete supported record, provenance/findings, classification and operation-specific host policy described | Matching implementation/tests and receipt |
| Reduced formats | FAM/Phenopackets mappings and field-specific loss acknowledgement described | Coverage of every currently implemented profile |
| Interpretation ZIP | Synthetic preparation, separate expected key, no held-out claim after answers exposed | Actual ZIP/internal manifest recheck |
| Source/artifact identity | Descriptor binds source, version, release/tag, qualification runs and three assets | Fresh bytes and receiving reconciliation |
| Installed consumer | Existing verifier reused; nine commands per successful historical rehearsal | Fresh run and raw-output reconciliation |
| Reproduction | Retained receipt states byte-identical final rehearsal | Not rerun |
| Publication/tag/download | Helper and workflow exist; described guards and retry policy; source hashes captured | Full behavior review and actual hosted/public-download receiving |
| Compatibility | Exact Mermaid/core 13.0.0; qualified Node 24.24.0; schema 0.3.0 plus older boundaries | Do not infer all later Node versions from engine range |
| Maintenance/deprecation/drift | Defect route #162, per-update source/API/notices checks, versioned migration notes, preserved tags/assets | Receiving linkage and applicable records |
| npm | registryPublishing false; namespace/package authority unverified | Separate registry authority and qualification |
| Retention | 90-day Actions plus permanent programme-copy policy | Protected receiving and durable remote evidence |

The local qualification record states local_qualified_pending_hosted_release_and_panel, final rehearsal-4 verified_not_published, successful rehearsals 1/2/4, failed rehearsal 3 (ENOSPC), nine consumer commands per successful rehearsal, 483 Node tests with zero failures/skips, six release groups, no publication in the local rehearsal and no local post-publication download. A separate agent-panel.json exists but was not read; its completeness was not inferred from stale pending wording.

The main commit subject says publication through PR #390, but a subject is not a receipt. Historical not_published likewise does not rule out later publication. Prior current conclusion was public publication/download unverified, not definitely unpublished.

Descriptor-declared historical 0.3.2 assets, not freshly rehashed in the prior review:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| rcagent-mermaid-clinical-diagrams-0.3.2.tgz | 83492 | 3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee |
| distribution-manifest.json | 24106 | f7c6678349bf16e67dfddf06d8207d61c8de6644b5a1ff44fbb7299810609102 |
| pedigree-interpretation-review-0.3.2-20270102.zip | 80806 | 8d87d75b0b63e4986f47da5841570e43121f1ab0271f70e96a2eadd7175cd9ff |

These receipts belong to package source 4531d716..., not automatically to later maturity-programme source.

## Manuscript status

Manuscript.md (41168 bytes/219 lines) and Claim_evidence_map.json (14093 bytes/322 lines) were captured by the old logger but not substantively reviewed. E1–E5 completeness and claim-to-result correspondence were not certified. Targeted continuation should check PM-R04, unavailable model identities, coverage versus completion, retrospective/prospective labels, public release status and source revision for each capability claim.

## Smallest follow-through recommended at prior cutoff

1. Rehash current 221-entry manifest and run existing canonical verifier on both attempt-3 envelopes.
2. Preserve maintained versus immutable wrapper identities; verify retained timeout regression, then rerun maintained adapter only if required by receiving gate.
3. Retrieve exact release/tag/workflow/download receipts before CM01.14 closure.
4. Review manuscript boundary claims against cited evidence.
5. Change only a demonstrated missing disclosure example/row or overclaim. No replacement adapter or duplicated maintenance framework.

No confirmed production defect justified rewriting the adapter. Do not change historical producer pins to remove intended refusal, fabricate model hashes, promote proposals to reviewed mappings or duplicate policy solely to create a particular filename.

## Prior command and failure record

Completed command patterns: git --no-optional-locks -C REPOSITORY rev-parse HEAD; rev-parse --show-toplevel; status --porcelain=v1 --untracked-files=no; show FULL_SHA:RELATIVE_PATH. The candidate rev-parse 08ba6a0^{commit} returned the full pin above. Subsequent scoped status commands for programme/package/helper/workflow were empty with exit 0.

The historical-standards rev-parse command returned d88303bf... with exit 0. Default Python import fastjsonschema failed with ModuleNotFoundError. /tmp/json5-python3152/bin/python successfully imported the existing dependency and reported Python 3.15.2. Cache du reported 111M cargo-home and 545M align-target. An rg source inventory returned exit 2 solely because the guessed align-evidence/crates directory did not exist; existing source/fixture files were found. Initial broad filename output was truncated and was not complete evidence. One helper syntax error occurred before any source or subprocess operation and was corrected.

The first log write failed ENOSPC. After owner relocation authority, own reports moved to /home/agent/cm01-d/review-adapter-artifact and the original path became a symlink. About 2.74GB free was reported.

Three cp -a --reflink=auto commands were launched to copy existing cargo registry, cargo Git cache and align-target to task-owned runtime-cache. The orchestration also contained later drift/object checks. No completion output arrived; none was claimed complete. The exec transport disconnected, and one pwd probe failed HTTP 502. No retries followed the stop instruction.

Not run in prior review: adapter, Cargo tests/build, canonical envelopes, installed-release consumer, browser qualification, publication or download.

## Remote continuation pointers

Remote availability was not checked. Resolve candidate commit before treating its URLs as available:

- [Candidate programme](https://github.com/edithatogo/rcagent/tree/08ba6a0648cd60f0b0b126b30b7183be92c7b266/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102)
- [Evidence integration](https://github.com/edithatogo/rcagent/tree/08ba6a0648cd60f0b0b126b30b7183be92c7b266/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence-integration)
- [Manuscript](https://github.com/edithatogo/rcagent/tree/08ba6a0648cd60f0b0b126b30b7183be92c7b266/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/manuscript)
- [Received release](https://github.com/edithatogo/rcagent/tree/4b12b0b4db4240ddc09e11f78b5c1053dd6b24a3/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/release)
- [Align](https://github.com/edithatogo/align/tree/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52)
- [Current producer](https://github.com/edithatogo/repository-standards/blob/c977621e6246766c6d4c2d4f30b1fc3088dd8fb7/scripts/research_evidence.py)
- [Historical producer](https://github.com/edithatogo/repository-standards/blob/d88303bf133e887c68a05602c462b5f8fd3f894e/scripts/research_evidence.py)
- [Release 507225659](https://api.github.com/repos/edithatogo/rcagent/releases/507225659)
- [Tag](https://api.github.com/repos/edithatogo/rcagent/git/ref/tags/mermaid-clinical-diagrams-v0.3.2)
- [Mermaid qualification 53241308096](https://github.com/edithatogo/rcagent/actions/runs/53241308096)
- [Quality qualification 53241308002](https://github.com/edithatogo/rcagent/actions/runs/53241308002)
- [PR 390](https://github.com/edithatogo/rcagent/pull/390)

Descriptor-listed runs qualify the stated historical package, not automatically the later release-automation execution or entire maturity candidate.
