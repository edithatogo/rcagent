# Timeline process Q&A documentation receipt

## Purpose and authority

The user asked on 2 December 2026 (Australia/Brisbane): “Save the question and answer in the repo, them prepare for the next one: wha warranted and unwarranted variations are there in that process?”

This bounded documentation task preserves the complete preceding conversation answer and prepares the follow-up question. It sits beside Track 12's [timeline study](../research/cognitive-autopsy/timeline-study.md), with [Track 20 / issue #227](https://github.com/edithatogo/rcagent/issues/227) providing existing comparison context. It does not change study arms, scoring, schemas, runtime behaviour, clinical interpretation, policy applicability, release state or qualification claims.

## Bounded context and owned files

- Base: `d324cedb89e6e76676013c16b63f5cf04aef06ce`, observed `master` on 2 December 2026.
- Branch: `docs/timeline-process-qa-20261202` in an isolated checkout.
- Authoritative inputs: `AGENTS.md`, `CONSTRAINTS.md`, `PRIVACY.md`, Conductor index, product guidelines, workflow, Track 12 specification and metadata, Track 20 specification/plan/metadata/context, the existing timeline study, and decisions `20260830-001` / `20260830-002`.
- Context budget: those documents and the source-linked conceptual conversation; no case records, model weights or clinical datasets.
- Privacy mode: general method discussion and explicitly invented examples only.
- Owned additions: [Q&A record](../research/cognitive-autopsy/timeline-process-qa.md) and this receipt; one navigation link in the existing timeline study.
- Acceptance: complete first question and answer; stable source links; clearly labelled next-question preparation; intact source/claim/event, clock and causal distinctions; no altered study or qualification state.
- Review: agent acceptance, evidence-integrity and safety/privacy roles under the existing standing decision. Agent review does not confer clinical, policy or organisational authority.
- Rollback: revert this documentation commit; all executable and scientific contracts remain unchanged.

## Validation and review

Local checks completed on 2 December 2026:

- `python -m tools.validate_repository`: passed, reporting `Repository governance validation passed.`
- `git diff --check`: passed before staging; the staged diff is checked again before commit.
- A bounded Python inspection of the three changed Markdown documents found one H1 per document and no missing relative-link targets.
- All nine footnote references in the Q&A have matching definitions; the original question and numbered steps 1–10 are present.
- The base was rechecked with `git ls-remote origin HEAD refs/heads/master refs/heads/docs/timeline-process-qa-20261202`: master remained `d324cedb89e6e76676013c16b63f5cf04aef06ce`, and the intended documentation branch did not yet exist remotely.
- No executable code, dependencies, schema, CI, test fixture, study labels or runtime contracts changed. No implementation test or empirical study result is inferred from these document checks.

Three agent roles reviewed the same Q&A and study-navigation bytes. All approved within the documentation scope, with no blocking findings and no abstentions:

| Role and reviewer | Finding and disposition |
|---|---|
| Acceptance — `/root/timeline_qa_acceptance` | Complete prior question and answer preserved; follow-up clearly preparatory; exactly the declared three documentation paths; approved. |
| Evidence integrity — `/root/timeline_qa_evidence` | Source attribution, distinct time roles, partial order, uncertainty, causal boundaries and policy limitations preserved; approved. Nonblocking next-discussion refinement: distinguish delivery, receipt, review and recognition explicitly. The archived answer was not rewritten. |
| Safety/privacy — `/root/timeline_concept_review` | General methodology and invented examples only; fair participation and study/policy/qualification boundaries preserved; approved. This reviewer previously contributed conceptual research and is not independent of authorship. |

Exact review inputs at original commit `01edc560e296cce1be55adc31121a918e978bd4f`:

The two document digests below describe that original revision, not the current branch tip. The continuation records its own document digests separately below.

| Document | SHA-256 |
|---|---|
| `conductor/research/cognitive-autopsy/timeline-process-qa.md` | `fba3bb7f2c295ece4072ef578fec446122764bd47e7b1e8fd5e0943311b4b7ed` |
| `conductor/research/cognitive-autopsy/timeline-study.md` | `8dbd49c147730442296b16086a4719471748b94ecc88ea008df74d5c4b8ab1a6` |
| This receipt before appending actual validation/review results | `eec930bfe64d5e18fa55a4396775f5b3baa425f55f8d07a85915da1e699db7fc` |

The review instructions were limited to preservation/acceptance, evidence integrity and safety/privacy respectively. The agents used inherited conversation context and read-only source inspection; this was not a blinded review. Exact model revisions are unavailable. Shared context and model behaviour may produce correlated errors. Agent agreement is not independent human review or clinical, legal, policy, cultural, organisational or operational approval.

## Initial delivery state

Documentation preparation, local checks and the three-role agent review are complete. The intended delivery is a scoped commit on `docs/timeline-process-qa-20261202`; the commit containing this receipt identifies the final document bytes. Remote branch identity is verified separately after push. This receipt makes no claim of hosted CI success, a pull request or a merge to master.

The next discussion is prepared in the Q&A record: warranted adaptation, immaterial alternatives, unwarranted inconsistency and unresolved variation, with a ten-step comparison and proposed criteria. No new experiment or implementation is started by this documentation task.

## Continuation: preserve Answer 2 and prepare source acquisition

The user subsequently asked: “Save the question and answer in the repo, them prepare for the next one: What data sources should typically be sought?”

The prior remote delivery was verified at commit `01edc560e296cce1be55adc31121a918e978bd4f`, tree `6f90277bffc22a6e310b247ea454ebc6d587c93d`, in [PR #239](https://github.com/edithatogo/rcagent/pull/239). It exactly matches the reviewed local tree from the initial delivery; remote commit metadata differs because the connected GitHub service created the commit after CLI authentication was unavailable. At continuation preflight, PR #239 was open and unmerged at that head, with base `d324cedb89e6e76676013c16b63f5cf04aef06ce`.

### Bounded continuation context

- Base: `01edc560e296cce1be55adc31121a918e978bd4f`.
- Local branch: `docs/timeline-qa-question-2-20261202`; intended remote target: the existing `docs/timeline-process-qa-20261202` branch and PR #239.
- Same three documentation paths are owned; the timeline study receives only an updated navigation description.
- Preserve Question 1 and Answer 1 exactly as already stored. Their section-body SHA-256 before this increment is `5d48e126853d1c3a4e7153a714d3126498b5c75c0b7c2f70be5d18f836888ed6`.
- Replace the earlier Answer 2 preparation with the complete substantive answer actually delivered in chat. The operational GitHub-status preamble is represented by this receipt.
- Prepare Question 3 with baseline and conditional source families, source-specific limits, early preservation priorities, metadata and a source register.
- Public source access only. No real clinical records, interviews, private communications, device contents or organisational datasets were acquired.
- The Queensland guide's indexed primary excerpt on printed page 44 was inspected; direct full-PDF retrieval failed. Its note records this limitation and does not claim full inspection or local adoption.
- The same clinical, policy, study, privacy and qualification boundaries apply. No model, parser, study protocol, data admission, CI or runtime changes are included.
- Rollback: revert this continuation commit while retaining the first delivery and its review history.

### Continuation validation and review

Completed on 2 December 2026:

- `python -m tools.validate_repository`: passed.
- `git diff --check`: passed; staged whitespace is checked before commit.
- Question 1 and Answer 1 section bodies are byte-identical to the accepted base, independently checked by the acceptance reviewer and confirmed by the section SHA-256 recorded above.
- The complete substantive Answer 2 was compared with the root-provided prior chat answer. Only heading treatment, apostrophe typography and citation presentation differ.
- All three documents contain one H1 and have no missing relative-link targets. All ten Q&A footnote references have matching definitions. Question 3 is present exactly as requested.
- Three agent roles approved with no blocking findings or abstentions. No broad implementation tests or empirical studies were run for this documentation change.

| Role and reviewer | Findings and disposition |
|---|---|
| Acceptance — `/root/timeline_qa_acceptance` | First Q&A unchanged; complete actual Answer 2 preserved; Question 3 clearly preparatory; only the declared three paths changed. Approved. |
| Evidence integrity — `/root/timeline_qa_evidence` | Source-specific limits, diagnostic/treatment lifecycles, distinct time/communication states, transformations, contextual evidence and policy comparators remain explicit. Approved. |
| Safety/privacy — `/root/timeline_concept_review` | No private material; targeted prospective acquisition; authorised preservation; continued care and supported participation; clinical/study/qualification boundaries preserved. Approved. |

Exact continuation review inputs:

| Document | SHA-256 |
|---|---|
| `conductor/research/cognitive-autopsy/timeline-process-qa.md` | `c825cdb6ca989f8a8002b178fe11bb172c4f947b52b2d3722004213ba3a2236f` |
| `conductor/research/cognitive-autopsy/timeline-study.md` | `ca553827532da1fcd6da65f413d8ad41103e443fbcb4cb0848e8a8345e7dc9a3` |
| This receipt before appending continuation validation/review results | `edcba0586d60ad7cee2ee8281c9c4707e4508fc114c9715b21fb59ed637c74db` |

The reviewers used the inherited conversation and read-only local inspection; the acceptance reviewer also received the prior substantive Answer 2 from the root conversation for comparison. The evidence and safety/privacy reviewers contributed preparatory research, so neither claims independence from authorship. Exact model revisions are unavailable. The same correlated-error and non-clinical-authority limitations recorded for the initial review apply.

### Continuation delivery state

Local documentation preparation, preservation checks and agent review are complete. Deliver this continuation as a child of `01edc560e296cce1be55adc31121a918e978bd4f`, compare the complete local and remote Git trees, and update the existing documentation branch using that exact expected parent. The PR and remote ref provide the subsequent delivery evidence. This receipt does not claim a new hosted-check result or a merge.
