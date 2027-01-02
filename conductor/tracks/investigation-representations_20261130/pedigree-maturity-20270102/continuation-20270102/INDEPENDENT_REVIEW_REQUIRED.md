# Independent receiving review — changes required

Source reviewed: the staged integration in `/tmp/pedigree-receiving-3dbb`, based on native #388 `2cb726ef8a58882d651c032b64a408ca42aab49c` and standards #391 `0222376fac1cb635f79a106e873492996002213a`. The reviewer authored the documentation reconciliation but not the implementation repairs; that overlap is disclosed. Three lightweight synthetic probes executed in approximately 1.8 seconds with source hashes unchanged.

Raw source and result, last verified before outage:
`/workspace/scratch/3dbb751abb4c/evidence/standards-research/integration-review-probes.mjs`
`/workspace/scratch/3dbb751abb4c/evidence/standards-research/integration-review-probes.json`

This remote record reproduces the delivered review findings. The raw probes and source hash manifest have not been copied into this checkpoint, so verify them on recovery.

## IR-01 — strict unrelated-founder assumption contradicts declared consanguinity

Observed: a structurally valid source declares two union members consanguineous with no represented connecting ancestry. `projectPedigreeForKinship2` in `src/analysis-kinship2.mjs` accepts them as unrelated model founders. A's projection rejects the analogous case with `UNRESOLVED_CONSANGUINITY`.

Required repair: explicitly reject the unresolved model contradiction; do not infer ancestry or qualify a new founder-relatedness model implicitly. Preserve the source and positive cases with represented connecting ancestry. Add a regression for the unsupported case and retain supported consanguineous reconnections. Re-run the unchanged seven-family numerical cohort and independent exact-rational oracle against the repaired module.

## IR-02 — A unrelated-founder assumption contradicts a parentless MZ group

Observed: `projectPedigreeAnalysis` in `src/analysis.mjs` accepts a valid parentless monozygotic group under unrelated-noninbred founder assumptions. B's strict profile rejects it with `MZ_FOUNDER_ASSUMPTION_CONFLICT`.

Required repair: reject the contradictory founder case while preserving A's explicitly supported unrelated-unobserved missing-parent model. Equal null/null parent rows do not establish explicitly shared parents. Include parentless and partially represented cases in the regression and preserve supported MZ siblings with explicit consistent parentage. No silent alias to the strict B profile.

## IR-03 — quantitative import admits an intermediate placeholder twice

Observed: one quantitative FAM import calls the host twice for the import operation: first with an invented categorical placeholder condition/finding, then with the final quantitative document with those entries removed.

Required repair: reconcile `src/interchange-profiles.mjs` and `src/interchange.mjs` so the final representation receives the intended admission exactly once. Do not add a permissive internal policy or weaken classification, denial, operation or immutability controls. Add focused allow/deny/call-count and final-representation regressions. Retain runtime rejection when classification or policy is missing.

## Public declaration follow-ups

Direct `importProfiledPedigree` uses `ProfileOptions`, making classification optional statically even though runtime rejects omission; the `importPedigree` overload already requires it. Tighten the direct function's public declaration from checked implementation and add a negative external-consumer check. Generated invariant fields such as sourceModified, clinicalTruth, renderedGeometry and missingParentPolicy are widened; narrowing their literal types is a nonblocking precision improvement.

## Review disposition

**Changes required.** The source remains retained in sidecars, but retaining JSON does not resolve contradictory analytical assumptions. Current B14 diagnostics, N01 special outcomes/literal vocabulary and the single named-export admission looked consistent with the receiving decision. No owner clinical assessment, browser execution or new reader cohort was supplied by this review.
