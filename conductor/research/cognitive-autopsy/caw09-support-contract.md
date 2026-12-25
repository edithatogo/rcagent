# CAW09 support-assessment contract

This is a synthetic engineering adapter for [Track 12](../../tracks/cognitive-autopsy_20261107/spec.md), using the existing D3 admission boundary. It does not execute a model or establish clinical semantics.

## Public functions

`support_inputs(case, packet, claims)` reassembles the exact D3 packet. Each claim has `id`, raw `text` and `citations`; each citation has `event_id` and the complete D3 `evidence` object. A citation must match the visible event's case, source, version, digest, coordinate system, offsets and raw text. Empty, altered, missing and unavailable citations produce an opaque unresolved binding. Their text and identifiers are excluded from the projection and its fingerprint.

Each projected claim receives every visible event, including contrary accounts. This is completeness relative to the admitted event-span inventory, not proof that the selected source spans contain all relevant context. The projection preserves recipient, cutoff, raw text and D3 view identity. It excludes references and scorer labels.

`assess_support(...)` always returns the bounded deterministic baseline and, separately, the supplied semantic candidate and checked candidate. No model invocation is implicit. It preserves every supplied claim slot: completed, failed, timeout, invalid, abstained and unattempted. Extra/duplicate observations and stale input/profile fingerprints are rejected. A missing answer cannot disappear from the denominator.

An optional profile is frozen by a caller-supplied exact fingerprint. It identifies the model bytes, calibration artefact, minimum class probability and minimum top-two margin. The profile explicitly declares calibration unverified. The function validates three finite probabilities summing to one; ties and low confidence remain insufficient. A receipt or probability value does not prove execution, calibration or correctness.

The checked candidate fails closed for unresolved citations, explicit conflicting controlled assertions and disagreement with a definite controlled-assertion result. Exact membership remains separate from semantic relevance. The judgment concerns all visible spans, not per-citation entailment.

## Deterministic scope

The baseline accepts only these complete sentences:

- `[Subject A] has [Property X] at [Time T].`
- `[Subject A] does not have [Property X] at [Time T].`

Each bracketed atom has a bounded identifier alphabet. Contradiction requires identical explicit subject, property and time atoms and the opposite verb. Both polarities in the visible packet give insufficient evidence. A definite baseline assessment also requires a matching controlled assertion among the exactly cited event IDs; an unrelated citation cannot borrow support from another visible event. Missing statements, different subjects/properties/times and unrestricted language give insufficient evidence. This is a finite literal control, not general negation processing or a clinical ontology. No fuzzy matching, numerical inference, causal inference or closed-world reasoning is added.

## Diagnostic controls

`support_control_inputs(..., control=...)` prepares hypothesis-only, evidence-only or shuffled-evidence inputs. Shuffling uses a different, separately replayed synthetic D3 donor packet. Donor identity/recipient/cutoff are explicit; hidden donor content remains excluded. Controls have distinct input fingerprints and diagnostic-only citation status. Original source-view fingerprints, recipient and cutoff are removed from every diagnostic projection; the caller keeps full-input/control linkage outside the producer view. Hypothesis-only and shuffled controls therefore cannot retain a content-derived fingerprint of the withheld original evidence. Their predictions cannot be submitted as ordinary support results. A donor identical to the original view is rejected.

These controls supply inputs for a later frozen study. Their presence is not an observed evidence-use test, and a shuffled pair must receive its own reference if accuracy is claimed.

## Resource and authority limits

Input containers, text, nesting and aggregate bytes are bounded before canonicalisation, including a conservative six-times UTF-8 allowance for JSON escaping. Repeated visible-event projections have an additional aggregate allocation cap. Source hashes establish identity only.

No clinical data, new dependency, runtime, model download, model call, training, cloud fallback or change to PRs #289–291 is included. Dataset admission, empirical calibration, held-out comparison, real hardware execution and clinical validity remain separate prerequisites. The new adapter is opt-in; removing its files restores the previous repository behavior.

## Validation

The test-only commit precedes implementation. Local executor resets prevented a retained initial test run; this is recorded rather than described as a passing TDD cycle. Current-head executed checks and three-role review must be supplied before claiming engineering acceptance.
