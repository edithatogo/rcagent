# CM01 A/B bounded contract review — accepted prior report

Archive of the complete review delivered at the execution-offline boundary. Historical observations and unexecuted checks retain their original status. The later read-only ownership check and compact receiving recommendation are separate documents; this archive makes no new integration or qualification claim.

## Recommendation at the offline boundary

**Receive B selectively on your local `2e51354` base, preserving A’s existing 18 runtime exports and its current conformance and analytical contracts.** B contains useful additional interchange and external-engine work, but its two identically named assessment functions are incompatible with A’s implementations. The supplied B patch is a proposal against B’s older public surface, not an applicable patch for A.

I stopped execution retries. **No new Node tests, TypeScript checks, numerical runs, installation, or combined-source qualification completed in this review.** The completed executable check was a read-only patch-applicability check, which failed as described below. Numerical and test results below are explicitly separated into inspected retained evidence, independently checked arithmetic, and denominators that still need recounting.

Your latest local state supersedes the receiving base I initially inspected:

| Item | Current status |
|---|---|
| A receiving merge | **User-reported:** tree `f3d854d3e0468e601648e7927d00aba65bcd9dff`, receiving master `4b12b0b4…` plus A `2cb726e…`, local commit `415ee22` |
| A reviewer corrections | **User-reported:** diagnostic-readonly proposal v2 and browser proposal applied at local `2e51354` |
| Declaration negative control | **User-reported:** correctly failed with three unused `@ts-expect-error` diagnostics |
| Dependency installation | **User-reported:** `npm ci` terminated with exit 137; cause not established here |
| Subsequent tests | **Unobserved** before the environment went offline |

The aggregate Markdown/JSON report was not saved before the disconnect. This response supplies the report and a machine-readable handoff. The source snapshots, file hashes, differences, and command receipts listed at the end were written under the permitted output directory.

## 1. Source identity established

### Exact candidate mapping

| Candidate | Requested PR head | Local checkout inspected | Verified relationship |
|---|---|---|---|
| A / PR388 | `2cb726ef8a58882d651c032b64a408ca42aab49c` | `/workspace/scratch/2ad9753960bb/rcagent` at `08ba6a0648cd60f0b0b126b30b7183be92c7b266` | Clean checkout. **All 92 tracked clinical-package files match the PR package.** There are 723 repository-level differences outside that package. |
| B / PR391 | `0222376fac1cb635f79a106e873492996002213a` | `/workspace/scratch/4bd8fc3bd56e/rcagent` at `0b926370b54ffd61d5fa74f2733c4f905ac75d53` | Clean checkout. **Entire Git trees are identical**, despite different commit identities. |
| Initially available D checkout | — | `/workspace/scratch/81e2bf711cca/rcagent-d-live` at `4b12b0b4db4240ddc09e11f78b5c1053dd6b24a3` | Clean at inspection; not used as a substitute for either exact PR source. |

Verified complete-tree identities:

- A PR tree: `d091379d8f91c58ca6d7781c26916c733f547a5e`
- A local tree: `12f77af51188279d207e217859bf315a693617a2`
- B PR **and** local tree: `32a2624800223ea3e30613412c5de3eff2af4f4d`

Neither local HEAD was an ancestry descendant of its corresponding published head: `git merge-base --is-ancestor <published-head> HEAD` returned **1** in both cases. Content equality, rather than ancestry, establishes the usable correspondence.

The live GitHub response during this review reported **both PRs open and unmerged**, at the requested heads. A PR391 comment claimed a merge, contradicting the native PR fields. I retained the discrepancy and did not treat the comment or `merge_commit_sha` as proof of receiving. This is a time-bounded observation, not a claim about subsequent GitHub activity. See [live-pr-snapshot.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/live-pr-snapshot.json) and [source-manifest.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/source-manifest.json).

## 2. The contracts must remain distinct

The paths below are relative to `packages/mermaid-clinical-diagrams/`.

### Conformance API

| Contract element | A | B |
|---|---|---|
| Source file | `src/conformance.mjs` | `src/conformance.mjs` |
| Public function name | `assessPedigreeConformance` | Same name in B’s proposed public patch |
| Profile file | `qualification/notation-profile-v1.json` | `qualification/standards-interchange/notation-contract.json` |
| Profile identity | `source-preserving-canonical-v1` or `nsgc-2025corr-assertions-v1`; version `1.0.0` | `nsgc-2025corr-source-assertions`; revision `1` |
| Options | `profile`, `probandConditionId`, `admission` | Adds `revision` and `requestedCapabilities`; accepts a different profile identity |
| Invalid canonical input | Returns a result containing structural failure | Throws `PedigreeConformanceError` |
| Admission operation | `validate` | `export` |
| Result collection | `results` | `diagnostics` |
| Overall outcome | `status`: `conformant`, `partial`, or `violation` | `state`: precedence-selected diagnostic state |
| Structural field | `structuralValid: boolean` | `structuralValidity: 'valid'` |
| Rule identity | `requirementId` holds an `NP-*` rule ID | Separate `ruleId: N*` and `requirementId: PM-C*` |
| Source metadata | Nested `source` object | Flat source ID, edition, URL, and locator fields |
| Informational severity | `information` | `info` |

The selected A profile’s retained SHA-256 is:

`65787260d98d24108e673baf18751ebf0e5d10b6d0a6b44c21fb7422d5729b6d`

B’s retained contract SHA-256 is:

`12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c`

**Sharing seven state names does not make the assessments equivalent.** Concrete source-level differences include:

- A treats unrecorded selected findings as correctly preserved source states; B reports ambiguity unless the selected finding is present or absent.
- A reports carrier/manifestation assertion preservation as conformant; B reports partial assessment because pattern and legend inspection remain outstanding.
- A reports an unspecified proband condition as not assessed; B reports ambiguity.
- A and B recognise different bounded gender vocabularies. They also differ on unknown gender and the applicability of ordinary-symbol assessment to pregnancy outcomes.
- B has separate multiple-birth and adoption rules. A instead has broader extension handling, including temporal union episodes and some zygosity/hypothesis constructs.
- A and B give different diagnostic dispositions to dual genetic-and-gestational contribution and to absent donor assertions.

There are also **source-locator conflicts needing an explicit disposition**: A’s donor/outcome entries cite correction paragraphs 4/5, while B cites 3/4. I inspected that disagreement but did not complete fresh primary-publication verification before the disconnect. Preserve both original source maps; do not silently change historical locators or results.

### Analytical API

| Contract element | A | B |
|---|---|---|
| Function name | `projectPedigreeAnalysis` | Same name |
| Profile | `autosomal-dag-v1`, version `1.0.0` | `explicit-diploid-autosomal-v1`, revision `1` |
| Assumptions | Nested `assumptions`, including `missingParents: 'unrelated-unobserved'` | Top-level `inheritance` and `founderAssumption`; missing-parent policy is abstention |
| Loss acknowledgement | Requires `allowLoss: true` | No corresponding option |
| Hypothesis selection | Explicit `null` can select the base graph | A supplied hypothesis must be a nonempty declared ID; hypotheses require selection |
| Missing parents | Supports the explicitly declared unobserved-parent model | Rejects explicit unknown parents and incomplete one-parent records |
| Main projection | Rows with `individualId`, parental slots, external sex, and source-parentage IDs | Ordered IDs, copied genetic edges, founders, and MZ groups |
| Preserved source | `retainedSource` | `canonicalSource` |
| Loss accounting | Field-level `losses`, excluded and conditional assertion ledgers | Excluded assertion objects and model-limit statements |
| Additional engine APIs | None | `createKinship2Request`, `acceptKinship2Result`, `pedigreeInverseLimit` |

Replacing A’s function with B’s would change accepted inputs, assumptions, failure behaviour, returned fields, and downstream loss handling. **A wrapper that merely renames fields would not reconcile these meanings.**

## 3. B’s public patch: confirmed receiving blocker

Patch inspected:

`/workspace/scratch/4bd8fc3bd56e/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence/cm01-b-standards-interchange/integration/public-api-and-acceptance.patch`

SHA-256:

`6cb0c2d324cbfee17a4b958b007ad85b32169d625708f38751c24b260ed32ae7`

I executed the following against an exact A snapshot under the owned output directory:

```text
git apply --check <absolute-path-to-public-api-and-acceptance.patch>
```

**Observed exit: 1.** Failed hunks:

```text
packages/mermaid-clinical-diagrams/src/index.mjs:5
packages/mermaid-clinical-diagrams/index.d.ts:142
packages/mermaid-clinical-diagrams/test/fixtures/packed-consumer.mjs:8
```

The command made no source changes. Its complete arguments and results are in [patch-on-A.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/commands/patch-on-A.json).

The incompatibility goes beyond those textual failures:

- B’s unpatched root has **16 runtime exports**. A already has **18**.
- B’s proposed patch adds **15 names** to its 16-export surface, producing the reported **31-export** candidate.
- Two of those names are A’s already-existing assessment functions with different contracts.
- The patch re-exports type names A already owns, including `PedigreeConformanceState`, `PedigreeConformanceOptions`, and `PedigreeAnalysisOptions`.
- Its packed consumer expects B-specific behaviour such as `assessPedigreeConformance(...).sourceModified`.
- Its generated declarations describe B’s outputs; they cannot replace or shadow A’s declarations.
- B’s package remains `0.3.2`; A is the `0.4.0` candidate. B’s package/configuration files should not replace the receiving versions.

The patch touches eight files, including three new declaration files. It is useful as an inventory of proposed exposure and acceptance checks, but **requires manual reconciliation**.

## 4. Exact E1 accounting

| Evidence | Defensible count | Interpretation |
|---|---:|---|
| A selected profile | **12 rules: 8 NSGC-derived, 4 project rules** | Application-profile denominator, not exhaustive NSGC coverage |
| A original E1 receipt | **17 tests; 17 pass; 0 fail/cancel/skip/todo** | Retained automated rerun at `f8d92e36e86561f60a92813a9a1f56be09c1ee6f` |
| A test independence | **0 additional independent observations from that rerun** | The protocol explicitly says these are the same 17 tests included in package totals |
| B contract | **14 rules: 10 NSGC-derived, 1 GA4GH-derived, 3 project rules** | Independently counted from the inspected rule/source table |
| B final handoff | **44 notation/analysis/interchange test groups reported together** | Not an E1-only denominator; I did not complete a fresh per-file test recount |
| B whole-suite result | **521 passes reported in retained evidence** | Not 521 E1 observations |

A’s original E1 receipt and protocol are available at:

```text
/workspace/scratch/2ad9753960bb/rcagent/conductor/tracks/
investigation-representations_20261130/pedigree-maturity-20270102/
receiving-evidence/standards-evidence/e1-result.json
receiving-evidence/standards-evidence/e1-protocol.json
```

The original E1 receipt binds the earlier conformance implementation hash:

`e0ac7fe2c6d86b06122189ed0e16d351a24e0b6cc4efd9edb4a71c305088bd1a`

That is **historical E1 input identity**, not an assertion that the typed implementation at every later receiving head has that hash.

Do not add A’s 12 and B’s 14 rules into a 26-rule qualification denominator. They contain overlapping checks, different state semantics, and different units of reporting. Neither source assessment certifies rendered geometry, complete NSGC nomenclature, or clinical truth.

## 5. E4 and maintained-comparator evidence

### B: the numerical denominator can be checked precisely

B’s retained `observed/qualified-e4/receipt.json` lists these seven passing families:

| Family | Individuals | Ordered kinship cells | Transmission configurations derived from the inspected oracle |
|---|---:|---:|---:|
| Single non-inbred founder | 1 | 1 | 1 |
| Trio | 3 | 9 | 4 |
| Full siblings | 4 | 16 | 16 |
| Half siblings | 5 | 25 | 16 |
| First-cousin child | 9 | 81 | 1,024 |
| Full-sibling child | 5 | 25 | 64 |
| MZ twins with descendants | 8 | 64 | 64 |
| **Total** | **35 case-local person entries** | **221** | **1,189** |

I independently checked the arithmetic against the inspected case definitions. These are **221 ordered matrix cells**, not 221 statistically independent observations.

The retained receipt reports:

- Seven passing families.
- Maximum absolute error **0**, against tolerance **`1e-12`**.
- Additive relationship and inbreeding checks alongside kinship.
- An external **kinship2 1.9.6.2** run.
- Original synthetic development cases, explicitly **not a held-out scientific E4 evaluation**.

The independent Python oracle was inspected. It uses literal rational expectations and finite founder-allele transmission enumeration, imports no production module, and explicitly says it does **not itself execute the maintained comparator**. That distinction is correct.

The external-engine evidence identifies the unchanged CRAN archive:

```text
kinship2_1.9.6.2.tar.gz
496124 bytes
SHA-256 85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e
```

B retains the failed unchanged installation of development pin:

`4fd94a14fd334a375788974d8cee6e5b86c923fb`

and separately records the successful release-based execution. Its final report describes fresh installation, loaded-path checking, and 40 installed-file identities.

**Limit of this review:** I inspected that evidence chain and its source code, but did not finish independently recomputing the reported **27 source hashes, 89 artifact hashes, seven request bindings, or installed-file manifest**. Those remain retained verification claims, not newly completed checks by me.

The B genomic handoff reports one artificial trio, three samples, one artificial variant, three explicit calls, four rejected linkage counterexamples, and two segregation cases. These are development checks and must remain separate from the seven-family numerical denominator.

### A: retain its different E4 chain without overstating this review

The A local research tree contains a separate chain under:

```text
.../pedigree-maturity-20270102/experiments/evidence/integrated-e4-v1/
```

including `projection-receipt.json`, `numerical-receipt.json`, `genomics-identity-receipt.json`, and `inverse-receipt.json`.

Its frozen supplement specifies:

- **Six** projection-to-R cases.
- **48** numerical checks.
- **30** genomic identity checks.
- A pairwise inverse witness.
- Two subsequently added aggregate-identity rejection fixtures, with the failed fixture-stage attempt preserved.

I inspected the freezes and receipt structures, but **did not complete an independent record-by-record recount of these A totals**. They should therefore be cited as the retained supplement’s declared denominators, not as newly verified execution counts.

A’s numerical receipt identifies selected source files at development pin `4fd94a14…`; B’s successful evidence identifies a separately installed CRAN release. These identities and execution routes must remain distinct. B’s failed full-package installation does not by itself invalidate A’s selected-source execution, and A’s receipt does not prove a complete installed-release comparison.

## 6. Critical issues and unexecuted semantic concerns

### Confirmed receiving blockers

1. **Public API and type collision.** B’s same-name assessment functions cannot replace A’s functions without changing the contract.
2. **Patch inapplicability.** The read-only application check failed in three shared files.
3. **Evidence transfer would be invalid without a new receipt.** B’s 31-export package, 521-test suite, numerical run, and source manifests do not qualify the combined A+B tree.
4. **Typing cannot be inherited from B.** B explicitly retains a failed full-production check with **685 diagnostics**, matching its own baseline. Its zero-diagnostic new-module result does not discharge A’s combined strict implementation gate.
5. **Phenopackets version identity needs reconciliation.** B’s handoff targets **2.0.0** at `dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`, while reporting a programme registry entry for 2.0.2 with an unresolved pin. Do not relabel B’s evidence as 2.0.2 qualification.

### High-priority concerns found by code inspection; not runtime-confirmed here

- **B’s analytical projection does not inspect supplied union consanguinity.** A has an explicit `UNRESOLVED_CONSANGUINITY` guard. A regression should establish that a supplied related-founder assertion cannot be accepted under unrelated-founder assumptions merely because connecting ancestry is absent.
- **A lacks B’s explicit MZ-founder contradiction guard.** B rejects MZ sharing among purported unrelated founders. A checks matching mapped parents, but has no corresponding explicit rejection when both mapped parents are absent. This requires a discriminating synthetic regression before numerical use.

These are concrete review findings requiring resolution, not claims that I executed reproductions.

Your applied A readonly/browser proposals should remain in the receiving base. Their application and the reported declaration red control do not establish a subsequent green result.

## 7. Smallest compatible file-level receipt

I recommend the following first increment. Paths are relative to the clinical package unless stated otherwise.

| File or area | Receiving action |
|---|---|
| A `src/conformance.mjs`, `src/analysis.mjs`, their existing tests and public declarations | Preserve A’s current API contracts. Resolve any accepted semantic corrections with explicit regressions and new evidence. |
| B `qualification/standards-interchange/notation-contract.json` | Retain unchanged as the distinct B profile, alongside A’s selected profile. Do not replace or rename A’s profile. |
| B conformance evaluator | Retain under a distinct filename such as `src/conformance-source-assertions.mjs`, with a correspondingly distinct test filename. Keep it outside the root public API in this first increment. |
| B analytical implementation | Adapt into `src/kinship2.mjs`. Keep its stricter projection internal to the engine adapter; expose the request/result APIs without replacing A’s `projectPedigreeAnalysis`. Add the unresolved-consanguinity regression. |
| B `src/interchange-profiles.mjs` | Receive as a separate layer over A’s existing reduced-format functions. Initially expose `exportProfiledPedigree` and `importProfiledPedigree` directly. |
| A `src/interchange.mjs` | Preserve its typed implementation and existing behaviour. Initial receipt need not add B’s `profile` dispatch overloads to A’s existing export/import functions. |
| `src/index.mjs` and `index.d.ts` | Add only the new engine/interchange surface, using distinct type names. Do not paste B’s duplicate assessment exports or conflicting type aliases. |
| Public contract, packed consumer, and consumer-type tests | Preserve all A checks and extend the exact inventories for the chosen additions. Retain both declaration negative controls and actual consumer checks. |
| Package/lock/native/browser files | Preserve the A receiving versions and your applied proposals. B’s older package files are not receiving replacements. |
| B evidence directory | Preserve original receipts, failed attempts, source maps, and scoped byte-preservation attributes. Record adapted-module hashes separately. |
| Programme standards registry | Record the exact Phenopackets profile/version/pin actually received. Keep unsupported full-format claims explicit. |

If the first increment exposes B’s **five new engine symbols** and **six interchange symbols**, while retaining its alternative conformance and strict projection internally, the planned root inventory is:

**18 existing A exports + 11 additions = 29 runtime exports.**

That is a proposed inventory, **not an observed passing package count**. The five engine symbols in B’s proposal are the profile constant, error class, request builder, result accepter, and inverse-limit function. The six interchange symbols are the profile registry, lookup, two profiled conversion functions, receipt reconstruction, and GEDCOM assertion assessment.

This preserves B’s distinct implementation and evidence while avoiding a new second meaning for either of A’s existing function names.

## Machine-readable handoff

```json
{
  "review_status": "stopped_at_shared_environment_offline_boundary",
  "review_class": "agent_engineering_standards_analytical_reconciliation",
  "sole_integrator": "D",
  "owned_output_root": "/workspace/scratch/81e2bf711cca/review-contracts",
  "aggregate_report_saved": false,
  "production_or_shared_files_modified": false,
  "new_node_tests_completed": false,
  "new_typescript_checks_completed": false,
  "new_numerical_runs_completed": false,
  "merge_or_release_performed": false,
  "candidate_A": {
    "published_head": "2cb726ef8a58882d651c032b64a408ca42aab49c",
    "published_tree": "d091379d8f91c58ca6d7781c26916c733f547a5e",
    "local_repository": "/workspace/scratch/2ad9753960bb/rcagent",
    "observed_local_head": "08ba6a0648cd60f0b0b126b30b7183be92c7b266",
    "local_checkout_clean": true,
    "package_files": 92,
    "package_matches_published_head": true,
    "repository_delta_paths": 723,
    "runtime_exports": 18,
    "notation_profile": "nsgc-2025corr-assertions-v1",
    "notation_profile_version": "1.0.0",
    "analysis_profile": "autosomal-dag-v1"
  },
  "candidate_B": {
    "published_head": "0222376fac1cb635f79a106e873492996002213a",
    "local_repository": "/workspace/scratch/4bd8fc3bd56e/rcagent",
    "observed_local_head": "0b926370b54ffd61d5fa74f2733c4f905ac75d53",
    "shared_tree": "32a2624800223ea3e30613412c5de3eff2af4f4d",
    "local_checkout_clean": true,
    "entire_tree_matches_published_head": true,
    "runtime_exports_unpatched": 16,
    "runtime_exports_in_retained_patched_candidate": 31,
    "notation_profile": "nsgc-2025corr-source-assertions",
    "notation_profile_revision": 1,
    "analysis_profile": "explicit-diploid-autosomal-v1"
  },
  "user_reported_receiving_state": {
    "A_merge_tree": "f3d854d3e0468e601648e7927d00aba65bcd9dff",
    "local_merge_commit": "415ee22",
    "A_proposals_applied_commit": "2e51354",
    "declaration_red_control_unused_expect_errors": 3,
    "npm_ci_exit": 137,
    "subsequent_tests": "unobserved",
    "independently_verified_by_this_reviewer": false
  },
  "patch_check": {
    "operation": "git apply --check",
    "target": "exact_A_snapshot",
    "exit_code": 1,
    "patch_sha256": "6cb0c2d324cbfee17a4b958b007ad85b32169d625708f38751c24b260ed32ae7",
    "failed_files": [
      "packages/mermaid-clinical-diagrams/src/index.mjs",
      "packages/mermaid-clinical-diagrams/index.d.ts",
      "packages/mermaid-clinical-diagrams/test/fixtures/packed-consumer.mjs"
    ]
  },
  "E1": {
    "A_rules": 12,
    "A_nsgc_rules": 8,
    "A_project_rules": 4,
    "A_retained_tests": 17,
    "A_retained_passes": 17,
    "A_retained_failures": 0,
    "A_additional_independent_observations_from_rerun": 0,
    "B_rules": 14,
    "B_nsgc_rules": 10,
    "B_ga4gh_rules": 1,
    "B_project_rules": 3,
    "B_reported_combined_notation_analysis_interchange_groups": 44,
    "B_E1_only_test_recount_completed": false,
    "whole_standard_or_geometry_qualification": false
  },
  "E4_B": {
    "retained_family_passes": 7,
    "ordered_matrix_cells": 221,
    "enumerated_transmission_configurations": 1189,
    "count_arithmetic_independently_checked": true,
    "retained_maximum_absolute_error": 0,
    "absolute_tolerance": 1e-12,
    "engine": "kinship2",
    "engine_release": "1.9.6.2",
    "archive_bytes": 496124,
    "archive_sha256": "85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e",
    "fresh_engine_execution_by_this_reviewer": false,
    "complete_artifact_hash_reverification_by_this_reviewer": false,
    "held_out_scientific_evaluation": false
  },
  "E4_A": {
    "retained_supplement_declared_projection_cases": 6,
    "retained_supplement_declared_numerical_checks": 48,
    "retained_supplement_declared_genomic_checks": 30,
    "later_aggregate_rejection_fixtures": 2,
    "independent_record_by_record_recount_completed": false
  },
  "recommended_receipt": {
    "preserve_A_existing_assessment_APIs": true,
    "apply_B_handoff_patch_verbatim": false,
    "preserve_both_profile_source_maps": true,
    "keep_B_strict_projection_internal_to_engine_adapter": true,
    "initially_use_separate_profiled_interchange_functions": true,
    "proposed_new_runtime_exports": 11,
    "proposed_total_runtime_exports": 29,
    "combined_qualification_status": "not_observed"
  },
  "unexecuted_semantic_review_findings": [
    "B projection lacks A's explicit unresolved-consanguinity guard.",
    "A projection lacks B's explicit MZ-founder assumption-conflict guard."
  ]
}
```

## Captured artifacts

In addition to the linked source manifest, live snapshot, and patch-check receipt, the complete file-level comparison is in [file-deltas.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/file-deltas.json). Exact candidate snapshots are under:

```text
/workspace/scratch/81e2bf711cca/review-contracts/snapshots/A/
/workspace/scratch/81e2bf711cca/review-contracts/snapshots/B/
```

The read-only capture and source-materialisation scripts are [capture.py](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/capture.py) and [snapshot_inputs.py](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/snapshot_inputs.py). Their retained command outputs establish what completed before disconnection; they contain no later qualification claim.

