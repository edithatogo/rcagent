# CM01.8 / CM01.10 lane B qualification and receiving report

## Outcome

The bounded lane B implementation is qualified on original synthetic
development data. CM01.8 source-assertion diagnostics and CM01.10 interchange,
analytical projection and numerical/genomic demonstrations are implemented.
Programme receiving, authoritative notation-contract selection and full E1–E5
scientific completion remain separate gates. No task-register checkbox is
changed to imply those gates passed.

The exact qualified local source is
**`4f3fce928d781fa1d149ade8c2517d48353d1e0e`**. Its GitHub-published counterpart
is **`e731a602942d7492257b2ba53e61a9fa41a38a8d`**, with identical complete tree
**`fdc58ed34cc439d7dc172a3f7f38d5f9948d6306`**. CLI credentials were absent; the
connector recreated every local commit with the same tree and mapped parents.
`published-source-map.json` records the complete correspondence. Subsequent
evidence commits do not change production source.

## Executed qualification

| Gate | Observed result | Evidence |
| --- | --- | --- |
| Complete Node suite and unchanged 90/85/95 coverage floors | **521 passed; 0 failed/skipped/cancelled**. Lines **99.80%**, branches **97.33%**, functions **98.50%** | `observed/gates/coverage-replay.txt` |
| Named-profile/notation/analysis regressions | **44 groups** included in the complete suite; independent source, numerical and safety closures also executed their bounded subsets | `review-panel.json`, `observed/owned-review-final.txt` |
| Strict new implementation modules | **0 diagnostics** for conformance, analysis and interchange profiles, including all-source checking | `observed/gates/owned-types-final.txt`, all-production logs |
| Strict full production implementation | **Failed: 685 diagnostics**, exactly matching the same-command master baseline of **685**. No allowance, shim or threshold reduction | `observed/gates/baseline-types.txt`, `all-production-types-replay.txt` |
| Actual lane package | **Passed, nine expected command outcomes**; offline isolated installation, 16 current public exports, strict public declarations, CLI checks and installed review preparation | `observed/qualified-package/distribution-manifest.json` |
| Proposed public API receiving patch | **64 contract tests passed**, strict consumer types passed, actual candidate tarball passed **nine expected command outcomes**, including 31 public exports | `integration/public-api-and-acceptance.patch`, `observed/candidate-public-api-package/distribution-manifest.json` |
| Independent exact oracle and production→R→accepted result | **7/7 families**, **221 kinship cells**, maximum absolute error **0**, tolerance **1e-12**; additive relationship and inbreeding also matched; **1,189** enumerated transmissions | `observed/qualified-e4/receipt.json` and per-family files |
| Loaded numerical engine identity | Fresh unchanged CRAN **kinship2 1.9.6.2** install; actual loaded path checked; **40 installed-file hashes** unchanged | `observed/qualified-e4/engine-metadata.tsv`, `engine-installation-manifest.json` |
| Synthetic genomics | One artificial trio, 3 samples, 1 artificial variant, 3 explicit calls; **4 linkage counterexamples rejected**, **2 segregation cases matched**, both reduced profiles restored original source through sidecars | `observed/qualified-e4/synthetic-genomics/report.json` |
| Independent final receipt verification | **27/27 source identities**, **89/89 artifact identities**, **7/7 request bindings**; no mismatches or comparator warnings | `review-panel.json` |

The complete suite was rerun with two concurrent test workers to avoid the
earlier incomplete process run. The case inventory and all coverage thresholds
were unchanged. The broad PM-N05 typing gate remains failed; zero diagnostics
in this lane's new modules does not discharge it. Native lane A's reported
420-diagnostic checkpoint belongs to its different source tree, not this lane.

The actual packed inventories contain only `notation-contract.json` in the new
standards-interchange qualification directory. R/Python drivers, logs, raw
evidence and installed GPL runtime files are not in either runtime tarball.

## Standards and preservation decisions

Fourteen atomic rules bind exact editions, corrections and locators. Reports
distinguish conformant, partial, unsupported, ambiguous, inapplicable, violation
and not-assessed. Each carries observed/expected values, source and requirement
identity, JSON Pointer, severity, reason and a source-preservation action.
Diagnostics never replace supplied identity or a chosen symbol. Proband checks
are condition-specific and require an explicit condition selection; consultand
status is independent. Unknown/unrecorded findings never mean globally unaffected.
Rendered geometry and clinical truth stay explicitly unassessed.

Named profiles preserve legacy categorical behavior where supported, separate
quantitative measurements from categorical findings, distinguish Phenopackets
string enums from numeric compatibility, and disclose unsupported full formats.
Quantitative zero is preserved. Missing sentinels are negative safe integers;
units, trait identity and provenance remain explicit sidecars. Named profiles
abstain when mitochondrial-only or embryo contribution would become an ordinary
nuclear parent slot. The source is retained, not silently coerced.

GEDCOM BIRTH/HUSB/WIFE produce no genetic edges or inferred sex. Adoption,
gestation, social assertions, uncertainty and hypotheses remain distinct.
Reduced exports require loss acknowledgement. A checked canonical sidecar can
restore the original JSON value; the reduced target alone cannot. Replay checks
object values independently of property order, preserving arrays and FAM text.
They establish consistency, not source authentication.

Analytical projection requires explicit inheritance/founder assumptions and a
selected parentage scenario. It rejects missing or unsupported nuclear parents,
cycles, unresolved base uncertainty, aggregate people, unknown zygosity and MZ
founders incompatible with unrelated founders. Consanguineous reconnection is
admitted. The external engine's sex/slot restrictions are not inferred into the
source. Returned matrices must echo the exact analytical request identity.

The inverse counterexample uses equal observed parent–child and sibling pair
submatrices with unrepresented ancestors. It does not claim equal complete
pedigrees. Inverse reconstruction from matrices, genotype matrices or images
remains unsupported. No clinical relationship, genotype, variant classification
or disease causality is inferred.

## Failures retained and resolved

1. Initial source review exposed swapped historical proband/consultand locators,
   omitted reproductive uncertainty, root-pointer imprecision and missing fixed
   source bindings. Counterexamples and repairs are retained. One repair replay
   correctly rejected an invalid test fixture; the fixture was corrected without
   relaxing canonical validation.
2. Numerical review exposed missing request binding, contradictory MZ founder
   assumptions, silent fallback for malformed slot maps and falsy hypothesis
   handling. Four new groups failed before repair and pass afterward.
3. Interchange review exposed fractional PLINK missing sentinels, JSON property
   order sensitivity, unbounded supplementary references, and unsupported genetic
   contribution becoming ordinary parentage. Discriminating failures, including
   eight contribution/profile/mapping cases, are retained.
4. Registered kinship2 development pin
   `4fd94a14fd334a375788974d8cee6e5b86c923fb` failed unchanged installation at
   `R/alignped4.R:139`. It was not patched. The separately registered unchanged
   CRAN release is identified by archive digest and fresh loaded installation.
5. The first full suite failed two source-integrity checks because its own log
   was inside a hashed source directory. All later logs were written outside
   the source and archived after completion.
6. The first production R harness failed all seven cases by passing numeric sex
   codes as character strings. Explicit decoding repaired the harness.
7. The first strengthened fresh install timed out at **60 seconds** and completed
   no numerical cases. A sequential replay passed without changing that budget.
   The final clean-source run also passed under the unchanged budget. Both the
   failed and successful receipts are retained.
8. An initial coverage attempt reported **471 passes and three failed test-file
   processes**, with an incomplete total of 474 tests and no assertion detail
   for those processes. It is a failed attempt. The bounded-worker replay
   executed all 521 tests successfully; no case or threshold was removed.
9. The first broad type check found 687 diagnostics: two new dispatch-boundary
   diagnostics plus the baseline 685. Runtime plain-object/string narrowing
   repaired the two new errors. The remaining 685 are retained as a failed gate.
10. A workspace disk-full error interrupted evidence relocation. Only installed
    task download caches were cleared. Historical evidence remains preserved,
    including exact CRLF bytes through a scoped Git attribute. The CLI push
    credential failure was resolved by the existing authenticated connector.

## Receiving instructions and remaining gates

The sole integrator should receive the published lane history and compare this
contract with `feat/pedigree-normative-profile-20270102` at
`f8d92e36e86561f60a92813a9a1f56be09c1ee6f`. Preserve both source maps and historical
evidence. Do not overwrite the existing integration tree or start another
receiving writer. Freeze the chosen/combined contract before CM01.9 scoring.

Apply or reconcile `integration/public-api-and-acceptance.patch` after receiving
the corresponding implementation. It adds declarations/root exports and extends
the exact public-export and installed-consumer inventories. It was tested in an
isolated candidate; it is intentionally not applied to shared lane files.
No package/schema version, coverage floor, workflow or Mermaid gitlink changes.

The programme registry still has a Phenopackets 2.0.2 entry with an unresolved
schema pin. This lane explicitly qualifies **2.0.0** at
`dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`; reconcile that registry choice rather
than claim 2.0.2 conformance.

Shared full-production typing, CM01.7 receiving, combined-head hosted
browser/contract/distribution checks, generated/metamorphic, production mutation
and resource qualification, held-out E1–E5 experiments, frozen agent scoring and
adjudication, upstream integration and release/publication decisions remain.
The seven numerical families and all inspected variants stay excluded from
future held-out scoring. No recruited humans or new ethics application is needed
or introduced by this development work. One eventual publication covers E1–E5.
