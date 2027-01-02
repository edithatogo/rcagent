# CM01: bounded review of D's shared contract and B manuscript additions

**Disposition: no new substantive contract or B-claim errors found in the reviewed bytes.** Retain the proposed contract as D's receiving decision. This is a document/evidence review; it does not qualify a combined implementation. No corrective source or manuscript edit is requested.

## Scope and identity

The reviewed repository was `/home/agent/cm01-d/rcagent`, at HEAD `50e0cbdb1a0530d054480a71826d1701d2deb1af`. Both shared-contract files were untracked and the manuscript was modified. The review therefore binds the working-file hashes below, not HEAD alone. Byte copies are retained in this sidecar.

| Reviewed file | SHA-256 |
| --- | --- |
| [shared-contracts-v1.json](sandbox:/home/agent/cm01-d/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/receiving/shared-contracts-v1.json) | `0887a00a6d6b5034dee76a1aebbd56370b796d60d7c0bd6f070d7967e6528e2e` |
| [shared-contracts-v1.md](sandbox:/home/agent/cm01-d/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/receiving/shared-contracts-v1.md) | `ae92ac997117d121d4793fe0c40f844c396fe006781d091eff90272e681bc0f5` |
| [Manuscript.md](sandbox:/home/agent/cm01-d/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/manuscript/Manuscript.md) | `e33c3af50443d4e288412d00f586f9177eceb7371e19e824719bb7fbbb799492` |

Manuscript scope covers the B profile addition, B numerical methods/results, named interchange rows, and surrounding source/qualification limitations. Other E2/E3/E5 and release assertions were not independently re-audited. D retains shared-contract and receiving ownership. This pass did not access the active production worktree, edit source, create tests, run package/oracle experiments, or contact anyone.

The final byte check observed a concurrent manuscript revision, SHA-256 `e7bad8a4e5c2c7ecb3a7ae11f1dc5e3d0ae9a69f5c12f64462ca8e2d28291e1a`. Its only delta replaces “immutable asset checks” with “recorded asset-digest and no-overwrite checks” in the release paragraph. The B sections and both shared-contract files are unchanged. The A/B assessment also applies to that observed revision; this does not extend review to release evidence. Both manuscript snapshots and the [concurrent-delta-review.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/concurrent-delta-review.json) record are retained.

## Contract assessment

| Boundary | Assessment |
| --- | --- |
| Public symbols | Exact A `7495672192d0c0c5fea158e988b7a18858b330bf` root source declares **18** symbols. The **11** proposed additions are unique and disjoint, giving **29** proposed symbols. `implemented=false` and `qualified_total_exports=null` correctly preserve the unexecuted status. This was a static inventory, not an installed-package run. |
| Conformance | A retains `source-preserving-canonical-v1` and `nsgc-2025corr-assertions-v1`, version **1.0.0**, validation admission, and `results/status/structuralValid`. B retains `nsgc-2025corr-source-assertions`, revision **1**, export admission, and `diagnostics/state/structuralValidity`. The separate evaluator avoids a same-name replacement. |
| Analysis | A's `autosomal-dag-v1` retains its declared unrelated-unobserved missing-parent reduction, nested assumptions and null-hypothesis semantics. B's `explicit-diploid-autosomal-v1` retains complete-two-parent-or-founder projection behind the distinct kinship2 adapter. |
| Interchange and standards | Separate profiled functions preserve A's legacy dispatch boundary. B's executed Phenopackets component remains **2.0.0** at `dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`; proposed 2.0.2 remains unqualified. Both frozen NSGC source maps and their unresolved ordinal differences remain explicit. |
| Denominators | A's 12 rules and B's 14 overlap. The manuscript correctly avoids calling them 26 independent requirements or calling B's 44 mixed test groups an E1-only denominator. |

The B patch originally adds 15 symbols to its 16-export baseline. The proposed minimum receipt omits B's `PEDIGREE_NOTATION_PROFILE`, `PedigreeConformanceError`, `assessPedigreeConformance` and `projectPedigreeAnalysis` from those additions; A's existing two function names remain intact. The resulting 11-symbol proposal is internally consistent.

Evidence: [static-claim-checks.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/static-claim-checks.json), [A-749-index.mjs.txt](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence/A-749-index.mjs.txt), and the accepted [CM01_AB_Prior_Review.md](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/CM01_AB_Prior_Review.md).

## B manuscript claims checked

The E4 Methods and Results additions agree with retained B receipts. Reading the seven case records independently recounts the following denominators; the oracle and engine were not rerun.

| Case | Persons | Ordered cells | Transmission configurations |
| --- | ---: | ---: | ---: |
| Single noninbred founder | 1 | 1 | 1 |
| Trio | 3 | 9 | 4 |
| Full siblings | 4 | 16 | 16 |
| Half siblings | 5 | 25 | 16 |
| First-cousin child | 9 | 81 | 1,024 |
| Full-sibling child | 5 | 25 | 64 |
| MZ with descendants | 8 | 64 | 64 |
| **Total: 7 cases** | **35 case-local entries** | **221** | **1,189** |

The retained numerical receipt reports **7/7 passing cases**, maximum absolute error **0**, tolerance **1e-12**, and separate additive-relationship/inbreeding checks. The independent oracle explicitly says it did **not** run the maintained comparator. Separate R metadata records loaded **kinship2 1.9.6.2**; its installation manifest contains **40** file records and archive SHA-256 `85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`. This supports the manuscript's separation of the installed-release route from the earlier selected-source-function route. The installed runtime was not recreated or rehashed in this review.

The package/type statements also match the retained records: **521 passing suite tests**, **685** full-production diagnostics with the gate explicitly failed and unwaived, **16** actual B-package exports and **31** separately tested patch-candidate exports. These are historical B results, distinct from the **29** proposed combined symbols.

Those execution receipts bind local source `4f3fce928d781fa1d149ade8c2517d48353d1e0e`, published equivalent `e731a602942d7492257b2ba53e61a9fa41a38a8d`, tree `fdc58ed34cc439d7dc172a3f7f38d5f9948d6306`. B's evidence-delivery head is `0222376fac1cb635f79a106e873492996002213a`. No result transfers to A or an unimplemented combined package.

Evidence: [verification.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence/B/verification.json), [receipt.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence/B/observed/qualified-e4/receipt.json), [engine-metadata.tsv](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence/B/observed/qualified-e4/engine-metadata.tsv), and [engine-installation-manifest.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence/B/observed/qualified-e4/engine-installation-manifest.json).

## Preserve the open receiving gates

The contract correctly retains the reciprocal source-review risks: **B needs A's unresolved-consanguinity guard; A needs B's MZ-founder assumption-conflict guard**. These remain prior static findings, without discriminating combined execution in this review. Distinct B declaration types, A's negative declaration controls, all-production typing, actual installed export inventory, request/result binding, source restoration and loss acknowledgement also remain receiving gates.

The retained patch applicability failure is specifically the historical `git apply --check` against A `2cb726ef8a58882d651c032b64a408ca42aab49c`, with B patch SHA-256 `6cb0c2d324cbfee17a4b958b007ad85b32169d625708f38751c24b260ed32ae7`. Preserve that binding when citing the observation. This review did not execute a new applicability check against A749 or D's preservation tree.

## Audit record

[review.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/review.json) carries the structured disposition, claim locations and limits. [input-manifest.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/input-manifest.json), [supporting-evidence-manifest.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/supporting-evidence-manifest.json), [command-observations.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/command-observations.json) and [final-input-recheck.json](sandbox:/workspace/scratch/81e2bf711cca/review-contracts/shared-contracts-v1-review/final-input-recheck.json) retain exact inputs and command outcomes.

An audit-only patch parser initially assumed git-format headers and then mishandled a separator. Its final line-based extraction records all 15 patch additions. Those bookkeeping attempts are retained; they are not production failures or test results.

