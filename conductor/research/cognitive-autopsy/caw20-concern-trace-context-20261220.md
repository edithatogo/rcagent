# CAW20 deterministic concern trace: scoped implementation context

Recorded before implementation on 20 December 2026. Base: `d67809c75f63098746b282b7cbc45c784ffc74ee`.
Work is isolated in branch `codex/cognitive-autopsy-concerns-20261220`.

## Scope and authority

This is the first deterministic concern-to-response slice of Track 12 CAW20.
The governing work package is `conductor/tracks/cognitive-autopsy_20261107/work-packages.md`;
source and view requirements come from `verification-and-reuse.md` and the
existing FAW10/D3 public packet contract. Repository `AGENTS.md` and
`CONSTRAINTS.md` apply. No comparative omission score, clinical validation,
patient preference inference, model call, dependency change or controlled data
is included. The prepared neural study and all existing sources remain untouched.

## Reuse and bounded design

Reuse `assemble_decision_packet` to admit the raw synthetic D3 case, then compare
the supplied packet with the complete replayed packet using canonical bytes.
This binds case, recipient, cutoff, permitted view, labels and exact D0 source
spans. After admission the trace reads only the resulting D3 event set; it never
looks into excluded events to explain a missing reference. No new source or
clock verifier is needed.

The caller explicitly supplies a versioned inventory with creator/reviewer
classes and adjudication/uncertainty declarations. Concern and response slots
carry opaque inventory IDs and exact references to visible D3 events, including
the complete evidence binding, or an explicit unknown reference. Each response
names a supplied concern. Links are caller-declared and do not establish
semantic relevance, receipt, comprehension, response quality or adequate care.

Reject malformed inventory structure and duplicate slot identities. Retain each
well-shaped supplied concern slot when its evidence is unknown or inadmissible.
Rejected references expose neither their quotes/spans nor their exclusion
reason. Accepted bindings use canonical bytes, avoiding boolean/integer aliases.
Separate supplied concern counts and response-linked counts from representation
of all visible D3 concern events; an incomplete inventory cannot look complete.
Distinct competing accounts remain separate and are not adjudicated here.

## Boundary tests and completion limit

Exercise visible/missing/later/unavailable responses, recipient/case/view/cutoff
and source-version/span mismatches, duplicate IDs and links, multibyte offsets,
competing accounts, partial and empty inventories, and forged packets.
A hidden-source mutation that leaves D3 unchanged must leave the entire trace
and fingerprint unchanged. Unknown slots stay in the supplied denominator.
Focused tests and static checks cover only new code and its D3 integration;
they cannot establish clinical omission, inventory completeness, or the truth
of any source account. Independent engineering review follows implementation.

## Focused validation observed

Using the existing `/tmp/rcagent-ca20-project-venv` environment, 74 tests in
`tests/test_cognitive_autopsy_concerns.py` passed. Coverage of the new production
module was 100% across 180 statements and 56 branches. Ruff lint/format, ty and
strict basedpyright passed for the new module and tests; focused Bandit and
Vulture at 80% confidence passed for the module. No dependencies were installed,
and no broader suite or model was run. Only the new module, its tests, its
wholly synthetic JSON fixture, this context and the new contract document were
written; no existing source or frozen study artifact was changed.
