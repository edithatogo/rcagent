# CAW11 mutation-candidate admission ledger

## Scope and reuse

`audit_mutation_candidates(plan, submissions, *, expected_fingerprint)` is a pure, controller-only consumer of the public `prepare_cognitive_autopsy_conditions` API from protected PR #291 at `083a7b0e5df88a1dd81c5fecd00c245f72770f41`. The change is explicitly stacked on that head. It does not change the parent source, its six-condition fixture or its frozen studies.

The measured gap is candidate accounting before experimental dispatch: the existing preparer correctly rejects an invalid complete manifest but does not return a ledger of every separately planned candidate. This consumer freezes that roster and records admission outcomes without reimplementing its source, chronology, availability, one-factor or exact-change checks. It adds no mutator, renderer, model runner, inference framework, judgment rubric or experiment execution.

Current open scopes were inspected, including PR #297 decision comparison/benchmark controls, #302 retrospective compartments, #304 exact risk framing, #307 assurance composition and #308 temporal admission/analysis. Those remain separate; this increment is restricted to authored CE01/CE02 candidate admission.

## Frozen plan and privacy boundary

A versioned synthetic-only plan declares a study identifier, one root family, one immutable parent-case fingerprint and one to eight candidate records. Every candidate has an opaque `m0001`-style ID and the expected fingerprint of its complete #291 conditions manifest. IDs are unique; identical candidate inputs may be listed more than once, but do not create more than one declared family or establish statistical independence.

The entire small plan is validated before hashing. Matching its externally supplied digest binds the roster; it does not prove the time of preregistration, source rights, clinical truth or independent family membership. Each candidate payload is validated and bounded by the existing #291 public API before its own fingerprint is computed. There is no second generic payload validator.

Submissions are a native list of at most eight records. A known candidate may be submitted for preparation, explicitly rejected by a caller review, explicitly unattempted, or absent. Unknown/duplicate candidate IDs and unassociable outer records fail the whole envelope with a fixed error; an output is never presented as complete after silently dropping an unregistered attempt. A malformed record with an identifiable planned candidate is retained as invalid.

Explicit rejection permits only bounded fixed reason codes: coherence, chronology, numerical, source-fidelity or observation-scope check failed. Such a rejection is labelled caller-declared and has no independently evaluated clinical authority. Rejected and unattempted records must contain no candidate payload. Arbitrary diagnostic messages are neither accepted as reasons nor echoed.

The receipt contains plan/input/parent/source hashes, bounded identifiers, fixed reasons, counts and lineage summaries. It does not include source text, exact old/new mutation values or arbitrary exception details. The original controller manifest and the existing preparer's full mutation ledger remain authoritative; the linked preparation-receipt fingerprint and changed-field counts do not replace them. Caller-declared synthetic scope is not a detector or redactor of private content placed in identifiers.

## Admission and complete denominators

Each planned candidate has exactly one final state:

| State | Meaning |
| --- | --- |
| `admitted` | Existing #291 admission succeeds, exactly one six-cell family matches the frozen family/parent, and no immutable source-version identity is rebound across admitted candidates. |
| `invalid` | An identifiable submission is malformed, its complete conditions fail admission, its family/parent differs, or it participates in a source-version conflict. |
| `rejected` | The caller explicitly records a bounded review rejection; this consumer does not reperform that review. |
| `unattempted` | The planned candidate has no attempt, either explicitly or because no submission was provided. |

Counts always retain the complete planned roster. The attempted-candidate count includes admitted, invalid and caller-rejected candidates; the separately observed preparation-call count includes only actual calls to the public #291 preparer. These are candidate-admission attempts, not model or renderer attempts. Submitted-record count also includes explicit unattempted records, so it is distinct from attempted candidates.

For prepared candidates, all six slot IDs, parent IDs, parent/case hashes, source bindings and changed-field counts are retained. Every source identity is bound by case, source and version. If different candidate payloads bind the same immutable identity to different bytes, every owning candidate becomes invalid; submission order never determines a winner. Previously prepared lineage and receipt fingerprints remain visible for these rejected candidates, with `lineage_verified=false`.

A parent's immutable hash, exact one-factor checks and all source/clock admission remain owned by #291. The wrapper verifies that their accepted result matches the frozen single-family plan. It does not reinterpret an observation mask as actual event non-occurrence.

## Limits and remaining prerequisites

All mutation/rendering/model execution counts remain zero. No prospective justifiability, blame, concern materiality, actual omission or clinical coherence is inferred. A separately frozen field-specific judgment rubric, expected output responses and their justifications, eligible source/family groups, matched runtime protocol and actual isolated execution remain prerequisites for the scientific CE01/CE02 study.

This is a synthetic engineering admission increment. It neither closes CAW11–CAW13 nor establishes model, clinical, population or causal capability. Review roles are attributed agents, not independent human validation. Shared plans/metadata, protected PRs #289–291, repository protection and integration ownership remain unchanged.

