# CAW12 retrospective compartment consumer

## Scope and input

This synthetic preparation consumer extends PR #291 at exact head `083a7b0e5df88a1dd81c5fecd00c245f72770f41`. It preserves that branch and every existing source, fixture and study. It reuses `prepare_cognitive_autopsy_conditions` and the public D3 assembler.

Both public functions take `manifest` and an externally supplied `expected_fingerprint`. The manifest has exactly four fields:

- `schema_version`: `cognitive-autopsy-compartments-1.0`;
- `conditions`: the complete existing, synthetic-only six-cell condition manifest;
- `conditions_fingerprint`: its exact frozen fingerprint;
- `retrospective_cutoff_utc`: a valid UTC second strictly later than every original decision cutoff.

The existing preparation function performs the bounded full-condition/source admission before the combined profile is fingerprinted. Its limits are retained: at most eight development families, six cells each, bounded sources/records/text/depth and a two-megabyte canonical input budget. The additional profile fields are fixed or length bounded. The maximum output grid is 48 original cells × three independent conditions. The profile digest binds values; it does not prove historical preregistration.

## Projections and provenance

`cognitive_autopsy_compartment_inputs` returns dispatch envelopes. Only each `producer_input` belongs in a model. The envelope holds controller slot and condition identifiers.

Every producer input contains the exact original A packet and its original cutoff. A-only inputs contain no retrospective cutoff, hidden-source digest, original manifest fingerprint, family/outcome/availability labels, mutation ledger, cache namespace or answer key beyond the admitted A evidence. A source already present in A keeps its exact original provenance.

The later cutoff is used only in a separate controller-side D3 replay. The resulting retrospective additions retain exact event/source/version/span bindings and D3 clock uncertainty:

- **A:** unchanged decision-time packet;
- **A+B:** unchanged A plus later admitted non-appraisal events;
- **A+B+C:** unchanged A and B plus later admitted appraisal events.

B and C explicitly name the later availability cutoff. B includes partial-order evidence over permitted A+B events; C includes the partial order over permitted A+B+C events. No retrospective D3 packet is relabelled as original contemporaneous evidence.

Appraisal means the existing caller-declared D3 `kind="appraisal"`. This is not a semantic classifier, proof of expert authorship or a human reference judgment. Unknown or unavailable evidence remains excluded; exclusion is not falsity or proof that care did not occur. An unknown cue can remain absent from both A and B. Different controller conditions can have identical permitted information, and no scorer is entitled to require hidden labels to be recovered.

## Separation ceiling

Appraisal source entitlements are removed before the A+B replay. Every raw event, clock, relation and amendment source is classified by its target event compartment. Source identities cannot cross appraisal/non-appraisal roles; relations or amendments crossing those roles fail closed.

Every admitted A event must remain exactly unchanged in both retrospective replays. Later source versions, new clock assertions or amendments that revise/remove A therefore fail closed. Full replay's non-appraisal events must equal the appraisal-excluded replay. This deliberately restrictive ceiling avoids importing C into B or later interpretations into A. It is a bounded synthetic contract, not a general-purpose retrospective document partitioner. Mixed-source HDC reports require a separately reviewed offline span/role projection before use.

Changing only C content cannot change any byte, hash or ordering in A or A+B. Changing outcome valence leaves A unchanged. Raw source text is not rewritten or semantically redacted. Source/label admission remains a caller declaration and does not establish clinical coherence or rights.

## Complete planned denominator

`prepare_cognitive_autopsy_compartments` returns a controller-only receipt linked to the existing preparation receipt. Every original six-cell slot appears in A, A+B and A+B+C. Each gets a distinct session and cache namespace bound to the frozen profile and slot. Every slot starts `unattempted`; attempted slots and model calls are zero.

Namespace planning does not prove actual fresh conversations, retrieval views or runtime cache isolation. No supplied-judgment scoring is added because no independently frozen field-level rubric is supplied. Actual outcome invariance, availability sensitivity, paired estimates and family-clustered uncertainty require that rubric and executed observations with all failures retained.

## Validation and receiving

Tests are committed before implementation and an actual missing-module collection failure is retained. The later exact formatted source passes 21 synthetic checks and the existing 90% combined statement/branch floor. Tool results and missing strict/hosted gates are recorded separately.

Three-role agent reviews must identify exact reviewed blobs, instructions, findings, disagreements and abstentions. These are repository reviews, not independent human or clinical validation. Integration agents own receiving and protected merging. Removing the new consumer/tests/docs restores the parent branch behavior; no existing default path is changed.
