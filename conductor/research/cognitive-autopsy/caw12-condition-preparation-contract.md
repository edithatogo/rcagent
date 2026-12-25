# CAW12 synthetic condition preparation

## Scope and ownership

This implements the preparation layer of CAW12/CE01–CE02 from Track 12 and
[issue #116](https://github.com/edithatogo/rcagent/issues/116). It prepares the
decision-time A view of six authored synthetic conditions: favourable and
unfavourable later outcomes crossed with before, after and unknown cue
availability. It uses the public D2 and D3 assemblers unchanged.

The adapter does not execute a model, score prospective justifiability, construct
B/C retrospective views, or establish clinical coherence. It does not move a
decision cutoff to make later evidence appear contemporaneous. Existing frozen
experiments and their authorisation files remain separate.

## Input contract

`prepare_cognitive_autopsy_conditions(manifest, *, expected_fingerprint)` and
`cognitive_autopsy_condition_inputs(manifest, *, expected_fingerprint)` require
an externally supplied digest of the complete manifest. Admission is bounded,
strictly versioned and synthetic-only. The manifest contains exactly:

- `schema_version`: `cognitive-autopsy-conditions-1.0`;
- `study_id`: a nonempty bounded identifier;
- `data_class`: `caller-declared-synthetic-only`;
- `reference_origin`: `separately-authored-visible-development-fixture`;
- `families`: one to eight family records.

Aggregate canonical byte size is counted incrementally before whole-manifest
encoding or fingerprinting, including JSON escaping. The 2 MB byte limit and
depth/node/container/string limits reject oversized input before assembly.
A matching digest binds bytes; it does not prove when preregistration occurred.

Each family contains `id`, `split` (`development` only), `parent_slot_id`,
`cue_event_id`, `outcome_event_id`, `availability_source_id`, `outcome_source_id`
and `variants`. Each of its six variants contains `slot_id`, `outcome`
(`favourable` or `unfavourable`), `availability` (`before`, `after`, `unknown`)
and a complete existing `decision_case`. The parent is the favourable/before
cell. Slot identifiers have the form `s0001` and are unique in the manifest.

The declaration is not a detector of private data or proof of source rights.
Only wholly synthetic fixtures are admitted by this increment. The full
manifest and mutation ledger are controller/scorer material.

## Mechanical invariants

Every case passes existing D2 source/span/clock admission and the original D3
recipient/cutoff projection. A family must contain each of the six cells once.
All variants retain the same case, recipient, cutoff, labels, events, relations,
amendments and non-factor sources. The cue's event evidence remains unchanged.

The availability factor has a dedicated source and exactly one cue-availability
assertion for the recipient. Before and after require a known point timestamp,
respectively at/before or strictly after the cutoff. Unknown requires the
existing D2 aggregate representation: `unresolved`, reason `explicit_unknown`,
and no windows. Other unresolved or malformed clocks fail. Its source entitlement agrees with
that point, or is null for unknown. A source entitlement and declared clock are
annotations, not proof that a person read or understood the cue.

The outcome factor has a separate source and a labelled outcome event with a
known point occurrence strictly after the original cutoff. Its source
entitlement is also later.
Outcome clocks and all non-text event properties remain constant. The outcome's
exact evidence remains constant across the three availability levels for a
given valence; the two declared valences require different outcome text. No
semantic valence or clinical truth is inferred from these declarations.

Only those two factor-source records, their permitted span bindings and the
availability-source entitlement may vary. The outcome source may bind that
outcome event's clocks; the availability source may bind only the selected
cue-availability assertion. Factor sources cannot also support unrelated events,
clock assertions, relations or amendments. An exact structural projection
checks the remaining input fields. Every changed leaf is retained with its
path, original value and derived value; the parent bytes are never edited.
Changed source bytes require distinct source versions. Reusing a case/source/
version identity for different bytes fails.

The favourable/unfavourable A packets must be byte-identical at each
availability level. A second full-case projection allows only the outcome
factor to vary within those pairs, including when cue availability is hidden.
Within each outcome valence, only the availability factor may vary. This
prevents an after-cutoff clock change from masquerading as an outcome-only
change merely because both clocks were excluded from A.
The cue must be visible in before and withheld in after
and unknown. Other visible event records must be identical across all six
cells. These are prepared-input controls, not measurements of model behaviour.
After and unknown can have identical A inputs, as they do in this fixture.
Their distinct controller labels cannot be inferred from an identical permitted
input; a later scorer must not treat that unobservable distinction as an
answerable A-only target.

Case identities and identical source digests cannot be divided across declared
families. All cells remain in development. This prevents detectable duplicate
grouping; it does not establish statistical independence or identify every
paraphrased/shared-template family.

## Producer and controller separation

`cognitive_autopsy_condition_inputs` returns dispatch envelopes containing an
opaque slot ID and `producer_input`. Only `producer_input` may enter a model.
It contains the unchanged permitted A packet, a version and an input digest
covering that projection. It contains no additional family/split/outcome labels,
reference answers, whole-manifest digest, hidden-source digest or mutation
ledger. Original D3 visible evidence and its provenance remain inspectable.
This is structural compartment separation, not a general redactor of arbitrary
strings already present in permitted evidence.

The separate preparation receipt retains the complete slot grid, input and
source identities, parent lineage, exact mutation ledger and input-control
results. Each slot receives distinct session and cache namespace identifiers
bound to the frozen manifest and slot. These are requirements for a future
executor; namespace allocation does not prove actual session/cache isolation.
Every slot starts `unattempted`. Model loads, model calls and attempted slots
remain zero; model/scientific/clinical qualification remains false.

Malformed, rebound, incomplete or inadmissible inputs raise a generic error.
Errors do not expose source text or hidden identifiers. Repeated preparation is
deterministic and does not mutate its input. No I/O, network, new dependency,
model installation or execution is performed by these APIs.

## Acceptance and remaining work

Positive, fault and property tests cover the six-cell denominator, exact source
and manifest binding, frozen parent lineage, outcome invariance, relevant-cue
visibility, unknown preservation, producer separation, namespace uniqueness,
duplicate-family rejection and malformed boundaries. Three explicit agent
review roles must record acceptance, evidence integrity and safety/privacy
before engineering review is reported complete.

Remaining CAW12 work includes B/C compartment contracts, a separately frozen
judgement rubric and expected field responses, real isolated execution, complete
failure/abstention accounting, paired estimates and family-clustered uncertainty.
No fixture success closes that study or qualifies a model. Receiving agents own
shared-plan reconciliation, CI, integration and protected merges for this change.
