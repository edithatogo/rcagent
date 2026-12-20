# CAW12 condition-preparation evidence

This increment implements a synthetic-only preparation adapter for the planned
outcome × information-availability experiment. It advances CAW11/CAW12 and
CE01/CE02 in Track 12, linked to [issue #116](https://github.com/edithatogo/rcagent/issues/116).
The reviewed implementation is `fa3fe8b3f18bdb56f1967636b30409f468fe93c1`, tree
`620c9212123f94469a600538869fa37e375df557`.

## Delivered behaviour

The new public APIs prepare six authored cells per family and return the model
input separately from the controller's source, parent, mutation and scheduling
ledger. They reuse the existing D2/D3 evidence and decision-time assemblers.

| Declared cue availability | Later outcome conditions | Visible fixture events | Prepared slots |
| --- | --- | --- | --- |
| Before the cutoff | Favourable and unfavourable | Background and cue | 2, both unattempted |
| After the cutoff | Favourable and unfavourable | Background | 2, both unattempted |
| Explicitly unknown | Favourable and unfavourable | Background | 2, both unattempted |

The outcome event remains later than the original cutoff. Within each
availability level, the two A packets are byte-identical. Full-case projections
also prevent changes outside the selected factor: a hidden after-cutoff clock
cannot drift merely because its changed value is absent from A. Changed source
bytes have distinct versions, and every derived difference can be replayed from
the unchanged parent case.

The after/unknown A inputs are identical in this fixture. A later scorer cannot
require a model to distinguish those hidden controller labels from A alone.
Input equality is a preparation control, not observed model invariance.

## Reproducible artifacts

- [validation.json](validation.json): final source identities, tool versions,
  check scope, development findings and remaining limits.
- [final-checks.json](final-checks.json): final code-quality tool observations
  and the recorded focused pytest invocation.
- [coverage.json](coverage.json): measured final statement/branch coverage.
- [observed-preparation.json](observed-preparation.json): complete six-slot
  controller ledger, exact source/parent bindings and mutation records.
- [producer-inputs.json](producer-inputs.json): dispatch envelopes; only each
  `producer_input` belongs in a future model invocation.
- [panel/record.json](panel/record.json): aggregate of the three explicit
  engineering review roles, including historical holds and their resolutions.

The validation record preserves the observation state before panel aggregation;
the aggregate is the final review disposition. Archived role records and probes
retain their original temporary paths and source revisions. They are historical
review evidence; the supported repeatable test entrypoint is the committed
`tests/test_cognitive_autopsy_conditions.py` module.

Both the manifest and preparation identities are stable across the resource
guard follow-ups. The preparation fingerprint is
`sha256:5d7f668e8f4c57021a7e206e72749b5e5b80c117f9972095a71fee55f07b058e`.
All six slots remain unattempted; model loads and model calls are zero.

## Validation scope

The final source passed **93 focused tests**, including source and manifest
rebinding, exact mutation replay, full-case factor isolation, unknown-clock
preservation, producer separation, family/source grouping, UTF-8 properties and
allocation-order probes. Combined statement/branch coverage is **92.517%**:
273/289 statements and 135/152 branches. The original coverage threshold is
unchanged.

Ruff lint and formatting, ty, strict basedpyright, Bandit and scoped Vulture
completed successfully. The final basedpyright invocation used a 256 MiB Node
heap and returned zero errors, warnings and notes. Earlier process exits of
247 without diagnostics remain retained; their cause is unestablished. The
successful isolated checks are recorded separately from those failed replays.
No typing baseline, rule or quality allowance was changed.

The preceding `40db0a25` revision passed a 366-test run: 91 then-current new
tests plus 275 existing D2/D3 regressions. That result is preserved under
[resource-followup/](resource-followup/). The last two-line object-container
guard and two new tests are covered by the final 93-test run; the earlier
366-test run is not relabelled as execution of the final revision. Earlier
`e9468d1` observations and development failures remain under [initial/](initial/).

## Review and boundaries

Acceptance, evidence-integrity and safety/privacy are distinct agent roles.
The evidence-integrity reviewer authored the original fixture/tests and
discloses that overlap. Other roles review acceptance and safety; none is
described as an independent human reviewer. Exact serving model revisions are
unavailable, and correlated errors remain possible.

The work establishes bounded preparation mechanics. It does not establish
clinical coherence, semantic outcome valence, actual human receipt of a cue,
source-rights clearance, private-data detection, real session/cache isolation,
model performance or clinical qualification. Namespaces are requirements for a
future executor. A digest binds bytes and does not prove prospective
preregistration.

Remaining CAW12 work includes B/C compartment contracts, a separately frozen
judgement rubric and expected field responses, isolated execution, complete
failure/abstention accounting and paired family-level analysis. No prior frozen
study, model authorisation, concern-tracing module, dependency, workflow,
scanner or shared Track 12 plan/metadata is changed by this implementation.
Receiving agents own CI, shared-plan reconciliation, integration and merging.
