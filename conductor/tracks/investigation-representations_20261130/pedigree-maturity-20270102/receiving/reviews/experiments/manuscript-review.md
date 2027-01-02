# Review of D's current manuscript and supplement

**Finding:** No material E3/E4/E5 count or scope contradiction was identified in the reviewed amendment. The draft and supplement correctly retain the unresolved role/admission limits, expanded C non-execution, source distinctions and no-pooling rule. One claim-map binding remains incomplete: C16 is path-only. This is a bounded technical review, not full E1–E5 or scientific/clinical acceptance.

## Exact reviewed documents

Root: `/home/agent/cm01-d/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/manuscript/`.

Checkout HEAD: `50e0cbdb1a0530d054480a71826d1701d2deb1af`. **These amended working-tree bytes differ from the original manuscript bytes at HEAD.** All five were unchanged during the binding check. Review applies to the hashes below; later edits need their own disposition.

| File | Bytes | SHA-256 of reviewed bytes |
| --- | ---: | --- |
| `Manuscript.md` | 49504 | `63f61d888e832519d081c7804b3da9e5a9870f67382c9ffad2540d5fb2d5c571` |
| `Supplementary_materials.md` | 10988 | `6a6f42aecc0007e5c1060fe80b905d31144457d07a9ccddc7d8712461dc1dea3` |
| `Claim_evidence_map.json` | 16381 | `81cc8403b80d7cea24f1559ba683b661dc8d6a58c9a506000fc432775be9479a` |
| `Claim_evidence_map.csv` | 20589 | `041f7247a05debb7b1558e3be118f2ba43884d7cb56f86f9371825f677f09f29` |
| `Claim_evidence_map.md` | 6103 | `cd7ec52a34daf9f3bdd87b8ce2b9877eba3ef773e36e4a84e9b6744252c765b1` |

## Review against retained observations

| Topic | Current text and audit finding | Disposition |
| --- | --- | --- |
| Original E3 | 12/12 plugin, 12/12 corrected pypedigree, 8/12 ped_draw; three failures and one timeout case; tool-specific rendered-edge endpoint disclosed | Consistent with recount. The denominator is 12 case templates / 13 family-ID instances, not 12 universally independent families |
| Integrated E3 | 12 rcagent cases / 36 attempts; original comparators unchanged; different source/timings distinguished | Consistent; do not pool |
| Expanded C | 30 planned slots / 90 attempts / 260 cells; zero admitted holdouts; no new execution | Correctly remains preparation; not completed E3 |
| Integrated E4 | 86 = 54 + 2 + 30; 48 numerical checks in five supported cases; sixth unsupported | Consistent. PM-A03 30-check embedded/separate object counted once |
| B analytical route | Separate 7-family / 221-cell / 1189-transmission development result and source | Correct separation in text. This review only checked its cited report bytes; did not recompute B results |
| E5 counts | 26/26 per condition, 78/78 overall, 0/51 critical, 24 ceiling cells; no population interval/equivalence claim | Consistent with independent stored-response recount and full stable JSON parity |
| E5 roles | Missing distinct adjudicator session/model and unresolved three-blinded-scoring-submission contract explicitly stated | Correct limitation; temporal separation alone is insufficient identity evidence |
| E5 admission/lineage | CM01.9/10, execution slot and complete cross-corpus separation missing; no demonstrated duplicate asserted | Correct limitation; acceptance remains open |
| E5 modality/confidence | 16 image-use attestations, no independent raw trace, unknown configuration, null confidence | Correct conditional interpretation |
| Receiving qualification | Historical 625 remains tied to its source; later A receiving is separate | Keep D's reported 631 tests (six additional release tests) and fresh type passes in the receiving supplement; not verified by this audit |

The manuscript's D-replay paragraph currently states aggregate stdout parity and leaves later object comparisons to the receipt audit. That statement is accurate. This sidecar now adds the stronger result: all primary score content matches, with only the analysis timestamp and new freeze hash changing. No manuscript edit was made by this reviewer.

A first closing check detected a concurrent manuscript change. The original review snapshot and nonzero closing receipt are retained. The bounded follow-up reviewed the changed B patch-applicability qualification and release asset wording; neither changes the E3/E4/E5 counts or resolves the open role/admission requirements. The table above identifies the updated reviewed manuscript. That review does not independently verify the B applicability run or current live release state.

## C16 evidence-map completion

The current map has **16 claims, 39 hash-bound artifact rows, and one additional path-only row**. All 39 artifact hashes/sizes pass. Its CSV has 40 rows and its Markdown has 16 claim rows; both agree with the JSON. C16 currently has `artifacts: []` plus `repositoryEvidencePath`, so it is not covered by a statement that every claim has a hash-bound artifact.

The exact copied C16 handoff is:

- Repository-relative path: `evaluation/pedigree/comparators/preparation-20270102/CM01-C-handoff-report.md`
- Programme-relative artifact path: `../../../../evaluation/pedigree/comparators/preparation-20270102/CM01-C-handoff-report.md`
- Bytes: **12054**
- SHA-256: `e97b54b5120eca74584aa9b4d28eee3f097ed3b3d858c9d2affd3ececee06b7f`
- Matches pinned C `24f67bab3bdcdf67d0d967092fb920d86ff1c02e`: **yes**.

`c16-proposed-binding.json` provides the ready-to-apply entry. Applying it to shared manuscript files remains D's integration action. The finding concerns traceability, not a changed numerical conclusion or a new execution.

## Remaining acceptance boundaries

The current amendment explicitly leaves full PM-R01/PM-R02 / CM01.12, expanded comparator admission/execution, generated/stress breadth, compatible A/B receiving, and current hosted/resource qualification open. The known 78 correct responses cannot retrospectively create a different adjudicator, pre-execution isolation or admission. Preparation and post-primary audits are not fresh held-out observations. None of this report establishes clinical or scientific acceptance.

Machine-readable detail: `new-verification/current-manuscript-review.json`; combined audit: `audit.json`; exact commands and failures: `commands.md` and `new-verification/commands.jsonl`.
