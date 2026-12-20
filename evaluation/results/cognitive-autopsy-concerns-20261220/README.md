# CAW20 concern trace: engineering review evidence

This records the bounded synthetic concern-to-response implementation on
20 December 2026 (Australia/Brisbane), based on
`d67809c75f63098746b282b7cbc45c784ffc74ee`.

The [contract](../../../conductor/research/cognitive-autopsy/caw20-concern-trace-contract.md)
and [pre-implementation context](../../../conductor/research/cognitive-autopsy/caw20-concern-trace-context-20261220.md)
define the scope. Existing D0/D2/D3 code and the separate frozen 28-slot model
study are unchanged. This increment made zero model calls and used no clinical
records.

## Observed verification

The implementer ran 74 focused tests with 100% statement and branch coverage
of the new module (180 statements, 56 branches). Ruff lint/format, ty, strict
basedpyright, Bandit and Vulture at 80% confidence passed. The
[independent review](independent-review.json) repeated all 74 tests and ran
31 separately authored probes. Every independent check passed with no open
finding. Its source snapshot binds the five new implementation/test/contract
files and six unchanged consumed source files. Mutable lifecycle documentation
is explicitly outside that snapshot.

The independent reviewer is an agent. This is source-bound software evidence;
it is not human adjudication, clinical validation, semantic verification or
model qualification. Hosted repository CI and protected integration remain
separate gates and were pending when this record was prepared.

## Retained review source

The [review probe](independent-review.py) is retained byte-for-byte as it was
executed, including its original temporary checkout and receipt paths. It is an
archived observation source, not a portable installed entrypoint. Its SHA256 is
`21867c823157872227867a789a74998ac5438648bf64a006080ead735532855b`.
The unchanged JSON receipt has SHA256
`d073ad074902e4fd1705afa8b506d2ecf568720a1d153f6a535fdb78f66339ca`.
Use the normal repository environment for the portable focused suite:

```sh
python -m pytest -q tests/test_cognitive_autopsy_concerns.py
```

The root integrator also executed the complete authored fixture through the
public D3 and concern-trace APIs. It returned two supplied and visible concerns,
one with a visible caller-declared response and one with no visible linked
response. Both remained in the report. That report's fingerprint was
`sha256:b23149c5198f66642e1ffdb514d2e9e3d42c2ee5716367853df82bcd6cbe675f`.
The example checks integration only; it cannot establish that care was omitted
or that the declared response was relevant, delivered or adequate.

## Three-role panel follow-up

The first published revision, `2bbb9ff7823cdbf2c5653b5078607fb9b4a16187`,
retained one independent engineering review. Automated review correctly found
that this did not satisfy the standing three-role panel protocol. The
[complete panel record](panel/record.json) now retains explicit acceptance,
evidence-integrity and safety/privacy submissions from three distinct agents,
all bound to that exact published revision and tree. Instructions, findings,
disagreement, abstention, dispositions and unavailable serving-model revisions
are recorded. The source implementation, tests, fixture, contract and original
review/probe bytes are unchanged.

Acceptance independently repeated all 74 tests and added seven combined probes.
Safety/privacy executed 19 selected cases. Evidence integrity checked the
retained coverage and source bindings without rerunning unchanged probes.
These overlapping checks are not independent empirical samples and are not
summed into a performance denominator. The panel preserves the differing P1/P2
severity ratings and uses P1 for the missing-record finding; the complete
retained panel closes that record gap. No additional technical source finding
remains. Hosted CI and protected receiving remain separate pending gates.
