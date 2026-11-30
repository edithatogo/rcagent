# R01 canonical renderer admission

## Context, fit and scope

Track 13, issue #125, owns the R01 follow-up to accepted FAW01. The owner
requested Conductor/issue reconciliation and sequential implementation on
30 November 2026. Reconciliation PR #143 allocates this non-overlapping
increment after checking existing PR ownership. It also satisfies the
existing HEAPS H1-IF1 receiving requirement; broader HEAPS acceptance is
separate. No existing worker branch is replaced.

Base: d01ff7241ad555b4228db86f7553ccac3fd19f26.
Reviewed implementation commit: 400ebbbeac9a413008ce8b5a677795de0b92fb10.
Reviewed tree: 15c42a9face18f3f799472e44a35111798db2d15.
Owned implementation paths: tools/interface_actions.py and
tests/test_interface_actions.py. This receipt is added after source review.

The canonical safety-work validator remains the system of record for domain
admission. The renderer's separate JSON Schema check admitted schema-valid
records that canonical checks rejected. The smallest fit-gap repair is to
call the existing evidence_core.validate_record function before projection.
No dependency, canonical schema, validator rule, model, interface shape or
clinical authority is added. Input data is generated synthetic only.

## Behaviour and compatibility

The renderer now rejects unknown source/reviewer references, duplicate
identifiers, mistyped relationship endpoints, illegal transitions,
discontinuous histories and final-state mismatches before audience filtering.
It retains the generic canonical-source rejection message, source-hash check,
audience policies, sanitisation, immutable inputs, disclaimers and the
external-action prohibition. Detailed domain errors are not exported.

The existing test helper had a dangling reviewer-role reference. It now
registers that synthetic role and the source used by its active-content test.
The production guard is not weakened to accommodate an invalid fixture.

The adapter owns no new validation semantics. If the canonical contract
changes, this boundary follows that versioned contract. Roll back this
bounded commit to restore prior behaviour; retain the regression evidence
and do not treat rollback as acceptance of malformed records.

## Executed verification

All pytest commands used Python module invocation in the R01 checkout.
Console-script pytest from a shared editable environment can resolve the
other checkout and is not an acceptance command.

| Check | Observed result |
|---|---|
| New tests before production repair | 14 failed because rejection did not occur; seven valid-audience controls passed |
| Interface, evidence and four HEAPS test modules after repair | 540 passed |
| Full locked local gate | 3,278 passed, 11 skipped, 52 failed; 94% displayed branch coverage |
| Full-gate failure comparison | Exact same 52 failed test identities as unchanged-source baseline; existing AF_UNIX/session restrictions |
| Ruff 0.17.4 and formatting | Passed after explicit raw-regex and import-order corrections |
| Full-gate pre-pytest stages | ty, strict basedpyright, empty-baseline ratchet, security/dead-code, governance and seven benchmark cases passed |
| Independent valid-output parity | Schema 1.0 and 1.1 across seven audiences: 14/14 complete outputs equal, including hashes |
| Independent regression discrimination | All 14 negative assertions fail against original source and pass against candidate source |
| Privacy canary and input preservation | Generic error omits rejected identifier; input unchanged |

Commands included Python -m pytest for the new renderer_canonical_admission
selection, then tests/test_interface_actions.py, tests/test_evidence_core.py,
tests/test_heaps.py, tests/test_heaps_cli_boundaries.py,
tests/test_heaps_profile_contract.py and tests/test_heaps_fixture_design.py;
and Python -m tools.full_validation. Use the locked quality environment
specified in CONSTRAINTS.md and run from the checkout being qualified.

Log SHA-256 identities:

- RED: 4e4914892c0933788ce872824cdfcdcbed6062f44f2689a96e188f89af6733ad
- Focused: 9c33a923ca9f3c9e64a2fbb8226178ef1927971a200bd881dd0bbd7d70412edf
- Full: cdc8c1103777a7f59b930a7b562411964f9918d2404438ba601300ae4facff6a

The full local gate did not pass. No test was skipped to bypass these failures,
and no gate or baseline was relaxed. Published-head hosted results must be
observed separately in the implementation PR before receiving acceptance.

## Agent review and limitations

Three read-only agent roles accepted the exact implementation tree above:
acceptance/compatibility, evidence integrity, and safety/privacy. None authored
the changed source or tests. Reviewers independently executed regression,
output-parity and privacy checks; the safety reviewer also proposed the
initial narrow design. Exact model revisions were not exposed. Shared context
and correlated-error limitations remain; agent agreement is not clinical or
independent human validation. No blocking source finding remained.

H1-IF2 remains open: the locked canonical validation environment has no
registered date-time checker. This repair does not qualify timestamp formats,
real data, clinical correctness, operational privacy, deployment or release.
Protected integration remains with the existing receiving coordinator.

Continue automatically through ready work after recording exact delivery
evidence; do not ask for routine approval. The recommendation is to receive
this bounded repair after the applicable gates. The safe default is to keep
unqualified downstream claims and the separate timestamp requirement open.
