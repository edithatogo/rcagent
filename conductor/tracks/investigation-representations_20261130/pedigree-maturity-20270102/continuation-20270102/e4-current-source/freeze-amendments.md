# CM01 B freeze amendments

The original freeze is commit `408c185`; this record does not relabel development
fixtures as a prospectively unseen scientific holdout. All material is synthetic.

## A1 — source and diagnostic precision review

An independent source/acceptance agent reviewed implementation
`501c5bd6c5911c87c2c761c5b1c38b38ba053e21` and ran its nine passing test groups.
Two added counterexample groups then failed: the historical proband/consultand
row locators were swapped, and reproductive rule-level results omitted certainty
and hypothesis. The initial source research had supplied the reversed row
numbers; accepting a research output without a fixed binding test failed to
detect it. The corrected 2025 row names were already accurate.

The amendment corrects the 2008 Figure 1 locators (printed page 427: consultand
row 6, proband row 7), adds a fixed independent N01–N14 binding table, and
preserves certainty/hypothesis in each G/D diagnostic. Uncertain or hypothetical
roles stay ambiguous; dual genetic/gestational contribution does not qualify
for G. Explicit donor false differs from unrecorded donor status. Root JSON
pointers now use the empty string; profile-option mismatch is not blamed on
the canonical notationProfile. The before/after logs are retained in `observed/`.
The first post-repair replay exposed a fixture error: an identified parent may
be reported or uncertain, but not unknown under the existing canonical model.
That failed replay is retained. The valid uncertainty cases were kept and the
invalid fixture corrected without changing the canonical validator.

## A2 — independently maintained numerical engine artifact

The registered development Git pin
`mayoverse/kinship2@4fd94a14fd334a375788974d8cee6e5b86c923fb` (1.9.7 development)
failed an unchanged install: `R/alignped4.R:139` contains an unquoted expression.
Its failed installation is retained. No patch to that comparator is used.

The separately registered CRAN **1.9.6.2** release installed unchanged and was
checked against seven independently authored exact-rational synthetic families:
221 cells matched with maximum absolute error zero. Artifact URL:
`https://cran.r-project.org/src/contrib/kinship2_1.9.6.2.tar.gz`; SHA-256:
`85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`.
Production projection-to-engine qualification uses this released artifact and
keeps the original development-pin failure. The engine remains an external GPL
process, not copied or added as an Apache package dependency. Release dependency
and public API receiving remain with the programme integrator.

The engine requires compatible explicit father/mother and sex mappings, both
parents or neither, and an appropriate pedigree object for MZ relationships.
The adapter must reject incompatible inputs rather than invent parents or sex.
Numerical checks use the already fixed absolute tolerance `1e-12`.

## A3 — independent numerical acceptance review

The numerical reviewer found four gaps after the initial nine analytical test
groups passed: matrix results could be associated with another graph sharing
the same IDs; MZ founders conflicted with the unrelated-founder assumption;
explicit null/malformed slot maps silently fell back to source roles; and falsy
hypothesis identifiers were treated as absent. Four discriminating groups failed
before repair. Results must now echo a deterministic complete analytical request
identity, MZ groups require represented matching genetic parents, present slot
maps require exactly two nonempty IDs, and any supplied hypothesis must name a
declared scenario. The identity is consistency metadata, not authentication.

The freeze's `mz_twins_with_descendants` identifier is reconciled to the
independently authored oracle's `mz_with_descendants`; it is the same planned
explicit-MZ-with-descendants case, not a case replacement. The seven cases and
`1e-12` tolerance are unchanged. All are disclosed development cases.

## A4 — interchange review and stronger semantic bounds

The source reviewer found that a floating-point missing sentinel was accepted
despite PLINK 1.9 requiring an integer. The bounded quantitative profile now
requires a negative safe integer. JSON reconstruction previously compared
property order despite declaring value equality; it now ignores object property
order while preserving array order and values. The failing counterexamples are
retained. Strict enums remain a deliberately narrow project profile, and the
Phenopackets documentation's erroneous PLINK prose is explicitly disclosed.

The safety reviewer found mitochondrial-only and embryo contributions becoming
ordinary parental slots through the legacy adapter. Named profiles now abstain
with `UNSUPPORTED_GENETIC_CONTRIBUTION`; legacy behavior is not silently changed.
Eight contribution/profile/mapping counterexamples failed before repair.
Quantitative references are bounded to 1–16 unique declared sources, complete
receipts to 4 MiB, and GEDCOM assertion references to 64. Host admission remains
canonical-document-and-operation admission; supplements need host governance.

## A5 — execution and distribution corrections

The first full Node run had 504 passing and two failing groups because its own
log was written inside the qualification directory that the existing
interpretation integrity test hashes. No integrity check was weakened. All
subsequent run output is written outside the source tree and archived afterward.

The first production-to-R run failed all seven cases: the harness read numeric
sex codes as strings. It now explicitly decodes validated integer codes for the
engine. The second run passed all seven families (221 cells, maximum absolute
error zero) and the genomic demonstration, but was still a dirty-tree development
run. Final qualification additionally binds all production source/schema files,
the lockfile and exact harness sources. It installs the checked unchanged CRAN
archive in a fresh run-local library, asserts the actual loaded path, records
build metadata and before/after installed-file identities. GPL runtime files
remain external; only their identity manifest and execution records are retained.

The programme evidence moved from the package qualification directory to this
lane-owned Conductor evidence directory. The original freeze is preserved
unchanged, including its original relative paths. Its `sourceRules` now resolves
to `packages/mermaid-clinical-diagrams/qualification/standards-interchange/notation-contract.json`.
Only that runtime contract stays in the distributed package. This relocation
keeps source-only R/Python scripts and failed-run evidence out of the package
without modifying the integrator-owned package allowlist.

A workspace disk-full error interrupted the first relocation attempt before any
files moved. Task-created downloaded Debian archives and apt index caches were
removed after installation and digest verification; installed runtime, source,
frozen fixtures, comparator archive and all execution receipts were preserved.
