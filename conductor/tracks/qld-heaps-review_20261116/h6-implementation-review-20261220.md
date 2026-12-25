# H6 synthetic implementation and three-role review — 20 December 2026

## Disposition and scope

The implementation is suitable for publication as a reviewed, bounded synthetic PR. This is **not** H6 operational acceptance, CHHHS conformity, completed source CI, receiving verification or clinical deployment. The current user instruction reserves all merging, integration, receiving verification and pruning to other agents.

The panel reviewed immutable source `5fddbfc1c7e3cd8bef471d5b4cc50d0bf60b9475`, tree `683de8da174c5b2f35816a86b7a81ebfed20fb0c`, based on master `d67809c75f63098746b282b7cbc45c784ffc74ee`. This receipt is appended with three reviewed documentation/formatting corrections and status updates. The two production files are unchanged from the reviewed commit. The [machine-readable record](./h6-implementation-review-20261220.json) supplies raw-byte identities, commands, outcomes, failure history and review limits.

No clinical records were processed, no model was run and no clinical deployment was attempted. The controlled current local instrument and operational observations were unavailable.

## Substantive implementation

### Existing packet reporting

The existing `tools.heaps` report now exposes statement author roles and declared role authority beside the supplied account, source, epistemic kind, review state and uncertainty. Participant records join their existing account, response and disagreement references to the recorded statements, including explicit empty associations and participation state.

These joins preserve attribution and uncertainty. They do not infer that an attendance record, response link or associated statement resolves a patient/family concern or establishes agreement. Missing finding context, action context and action evaluation timing identify the affected records explicitly. Existing canonical references, detached approval/manifest binding, approval state and separate action/measure records remain the underlying contracts.

No shared schema, approval framework, workflow engine or policy registry was introduced. The frozen H3 design and oracle are unchanged.

### Bounded shadow-measurement controls

`tools.heaps_shadow_evaluation` is an offline arithmetic and input-admission utility using the existing HEAPS JSON, bound and hashing helpers. It consumes supplied synthetic assessments; it does not construct a second packet runtime or verify the clinical truth of those assessments.

A separately frozen raw plan digest binds one to four conditions and one to sixteen cases, retaining all case-condition slots. Completed attempts must assess every frozen material item, concern, escalation opportunity and action. Failed, abstained, absent and uncertain states remain explicit. Missing whole observations become `not_run`; missing effort is never zero. Family IDs are retained and identical case bytes cannot be presented as different independent families.

Results keep material omissions, unsupported claims, concern fidelity, correction effort, workload and escalation reliability separate. Required escalation reliability retains every planned required opportunity in its denominator. Action implementation, process observations, outcomes, balancing observations and supplied effectiveness judgements remain distinct. Supplied demonstrated effectiveness requires separately declared references and observations; it is never inferred from action completion.

Packet identities, reference identities, emitted-claim completeness and reviewer observations are declared rather than independently verified. The output fixes clinical and operational acceptance to `not_established` and local conformity to `unverified`. A generated-synthetic label is not proof of de-identification.

The fixture has four planned slots, two completed assessments, one failed attempt and one absent attempt, all from two replays of one synthetic family. Scores and times are manufactured arithmetic controls. They are **not** observed HEAPS performance or evidence of reduced workload.

D1–D4 extraction, chronology, decision-time and suggestion components were not composed: the identified gaps are satisfied by existing record joins and supplied arithmetic, with no demonstrated value from adding those capabilities.

## Source and delivery reconciliation

[H5 reconciliation](./h5-reconciliation-20261220.md) records the historically delivered public-interface qualification from PR #154, including the exact final source, 125 passing public-interface test cases, independently frozen expectations and hosted results. Its final-source check completion occurred after the recorded merge time; cancelled offline scans are not relabelled successful. No new receiving action was performed.

[H6 source alignment](./h6-source-alignment-20261220.md) and the dated append in [sources.json](./sources.json) record nine public-source observations. Original source history is preserved. The public Patient safety directive is QH-HSD-032 v6.0, effective 9 October 2024. The clinical incident guideline's v4.0 history and conflicting effective-date fields remain unresolved. The public HEAPS index leads to controlled QHEPS material; its page date does not establish a template version. Public evidence of a CHHHS procedure does not supply its controlled content or local authority.

The public-source crosswalk distinguishes confirmed existing coverage, implemented reporting gaps and fields/steps that cannot be assessed without the controlled instrument. No restricted template bytes were copied, and no unverified adaptation or redistribution right was inferred.

## Test-driven development and execution

The report tests first failed before implementation, then all six passed. The scorer initially failed collection because its module did not exist. A huge integer then reproduced an `OverflowError`; checking its explicit bound before `math.isfinite` repaired the demonstrated defect.

A reviewer found that an effectiveness-negative test rejected missing evidence references before testing the intended prerequisite. The corrected tests use nonempty references and independently exercise missing implementation, outcome and balancing prerequisites, plus a supplied positive control retaining its unverified status.

The first scoped coverage run failed at 83.03% against the unchanged 90% floor. Additional tests exercise CLI handling, frozen-design/admission boundaries, uncertainty, abstention and unsuccessful-attempt effort. No threshold was lowered.

| Check | Observed result | Scope |
| --- | --- | --- |
| New reporting and scorer tests with scorer statement-and-branch coverage | 51 passed; 97.58% coverage; exit 0 | Immutable reviewed source; scorer coverage is not whole-repository coverage |
| All HEAPS regression modules | 591 passed in 78.91 seconds; exit 0 | Reviewed production source plus the three documentation/formatting corrections |
| Repository Ruff lint | Passed | Full repository gate stage |
| Repository Ruff formatting | Passed, 358 files | One initial missing blank line was repaired |
| Repository `ty` | Passed | Full repository gate stage |
| Full `basedpyright` stage | Process terminated with exit 247; no completed result | Cause not established; the full gate is incomplete |
| Focused `basedpyright` | Terminated with exit 247 and no completed result | Separate diagnostic, never a substitute for the full gate |
| Repository governance, changed JSON and whitespace | Passed; all seven receipt identity bindings matched | Final documentation and source identities |
| Hosted source checks | Pending PR publication at this receipt | Not a pass or receiving acceptance |

The full command was `uv run --no-sync python -m tools.full_validation`. Its later stages were not reached by that attempt. Additional local follow-ups lost their sessions when the executor key changed; no result was inferred. The successful 591-test retry is recorded separately. Existing lint/type/coverage allowances and CI were not weakened.

## Mandatory panel

All three roles support source publication, with no unresolved P1/P2 finding in their reviewed scope. They do not certify completed source gates or operational use.

| Role | Reviewer | Review contribution and limitations |
| --- | --- | --- |
| Acceptance | `/root/heaps_acceptance` | Reviewed immutable implementation, tests, protocol and scope; identified and verified resolution of the effectiveness-test defect and the three final text/formatting corrections. Two earlier synthetic probes are not final-commit qualification. |
| Evidence integrity | `/root/heaps_h5` | Independently checked immutable source hashes, planned denominators, family grouping, uncertainty and declared-evidence limits. Excluded its authored H5 reconciliation from self-approval. Its attempted independent probe did not start; final review was source-only. |
| Safety/privacy | `/root/heaps_sources` | Reviewed synthetic/local boundaries, disclosures, authority, rights, source preservation and non-operational output states. Three earlier rejection probes rejected without synthetic canary echo; those are not final-commit qualification. |

The acceptance role separately reviewed exactly the final historical H5 wording, qualification-scope wording and one blank line. A local AST comparison confirmed that the test formatting edit changed no test logic. Repeating the declared-authority disclaimer beside the standalone action table was an optional, nonblocking suggestion; the existing declared-authority heading and scope limits remain.

These are repository agents, not human reviewers or clinical, cultural, legal or organisational authorities. The exact underlying model-build revision was not exposed; shared context and correlated model errors remain possible. Panel disposition is not a formal GitHub approval. Earlier probes, current source review and actual execution are deliberately recorded as different evidence.

## Precise blockers and handoff

H6 conformity and operational evaluation remain open for:

1. The authorised current blank Queensland HEAPS instrument, with controlled ID/version, effective status and inspection/adaptation/redistribution rights.
2. The controlled CHHHS procedure/local adaptation, including applicability, mandatory and conditional fields, roles, approvals, escalation, closure and monitoring requirements.
3. Accountable local disposition of the resulting field/step mapping.
4. Authority for the precise data/use/evaluator boundary and actual bounded shadow observations.
5. Completion of applicable source gates before the separate receiving agents determine integration readiness.

The [shadow protocol](../../../evaluation/heaps/h6-shadow-protocol.md) gives the exact API/CLI reproduction and endpoint definitions. Reviewers should retain source working papers and complete claim inventories; the scorer cannot prove their completeness.

A receiving agent can use this branch and receipt without redoing historical H5 work. Its current source checks, local blockers and synthetic limits must travel with the implementation. This lane does not merge, integrate, perform receiving verification, prune, release or deploy.
