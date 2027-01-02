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
