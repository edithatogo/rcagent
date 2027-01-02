# Independent audit of the current-source E4 replay

## Decision and scope

**Accepted as source-bound development qualification for the strict analytical profile.** The saved seven-family replay reconciles to 221 kinship cells with maximum absolute error zero at the unchanged `1e-12` tolerance. This audit is a read-only examination of actual retained execution output, not another comparator run, a fresh holdout, independent human assessment, or clinical validation.

The execution receipt records commit `09289b6bd477a5e9066a30b66e357e6968feb2cf`, clean package state, and unchanged input files. All **32** source-file identities agree with that exact Git commit. The whole package is identical between the prospectively specified candidate `c1293567f892f92efb4ebe8780d09771c0a41a7f` and the execution commit. The difference is the committed replay preparation. The current working copies of all 32 source files also matched when audited.

The prospective amendment was recorded at `2027-01-02T09:08:25.696077+00:00`; the execution ran from `09:09:44.964Z` to `09:10:22.897Z`. The four pinned original fixture/oracle/engine-harness/freeze artifacts match the amendment. The strict `analysis-kinship2.mjs` entry points are explicitly used. The historical B run remains separate.

## Actual independent checks

The audit script completed with exit 0 and no failures in 1.35 seconds. It imported no product API, ran no R engine, and did not re-enumerate the transmission oracle. It rehashed **89 of 89** retained execution artifacts, recomputed all 221 observed CSV-to-exact-rational kinship comparisons, checked corresponding accepted additive relationships and 35 inbreeding values, and reconciled person ordering, request identity echoes, strict-profile identity, and canonical-source preservation. All retained input artifacts were unchanged after the audit. The saved 1,189 transmission configurations reconcile arithmetically; this is a recorded enumeration count, not a separately re-executed enumeration.

| Case | People | Kinship cells | Maximum absolute error | Recorded transmission configurations |
| --- | ---: | ---: | ---: | ---: |
| Single noninbred founder | 1 | 1 | 0 | 1 |
| Trio | 3 | 9 | 0 | 4 |
| Full siblings | 4 | 16 | 0 | 16 |
| Half siblings | 5 | 25 | 0 | 16 |
| First-cousin child | 9 | 81 | 0 | 1,024 |
| Full-sibling child | 5 | 25 | 0 | 64 |
| MZ twins with descendants | 8 | 64 | 0 | 64 |
| **Total** | **35 case-specific records** | **221** | **0** | **1,189** |

The source-bound genomic example retains one synthetic family, three samples, one invented variant and three calls. Both reduced-format sidecars exactly preserve the saved canonical document and genomic supplement; each explicitly records 61 canonical losses and 69 supplemental field losses. Target-only canonical reconstruction is explicitly false. The four negative linkage controls and two segregation outcomes are execution claims recorded by the reviewed harness; this audit did not rerun them. The input digest and nested report agree with saved source and report files.

## Engine and interpretation limits

The receipt identifies the unchanged CRAN `kinship2` 1.9.6.2 archive, SHA-256 `85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`, 496,124 bytes, freshly installed in the run-specific library. Saved engine metadata and session information identify the same loaded package and R 4.5.0. Per instruction, **`engine-library` was excluded from this audit**: the installation manifest and logs were checked as execution evidence, not independently rehashed against the installed runtime. The original failed development-engine install remains a separate historical negative result.

These checks support consistency of the selected diploid-autosomal, unrelated-noninbred-founder, complete-parentage cases and the narrow synthetic sidecar demonstration. They do not demonstrate general interoperability, genotype-estimated relatedness, inverse reconstruction, legal/gestational inference, clinical accuracy, accessibility, resource-budget compliance or 1.0 readiness. The 221 correlated matrix cells are not 221 independent families or human observations. No material defect was found in this bounded receipt review.

## Reproducibility artifacts

- Actual receipt: `/workspace/scratch/3dbb751abb4c/evidence/e4-current-replay-attempt-1/receipt.json`, SHA-256 `08f18dca4603242e4bffd5726df66ecbb38cac4dcfc6852c639c2983a92ffd46`.
- Independent method and computed checks: `e4-current-replay-audit.py` and `e4-current-replay-audit.json` beside this report.
- Actual audit invocation: `e4-current-replay-audit-execution.json`, with stdout/stderr retained separately.
- Reviewer: `/root/standards_research`, agent engineering review. This agent earlier contributed documentation and exposed integration defects; this is not an independent human assessment.
