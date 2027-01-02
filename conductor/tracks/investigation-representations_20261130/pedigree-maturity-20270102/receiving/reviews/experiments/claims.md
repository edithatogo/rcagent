# Bounded E1–E5 receipt audit and claim table

**Decision:** The retained E3/E4/E5 counts are reproducible within this audit's scope. D's reviewed amendment preserves the important negative results, source distinctions and unresolved acceptance gates. **This is not completion or scientific/clinical acceptance of E1–E5.** The current C16 claim still needs a hash/size binding; a concrete entry is supplied in `c16-proposed-binding.json`.

All programme-relative paths below are relative to the exact repository directory:

`conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/`

Pinned sources: research `a572f2e51c6583ac6f23a4980ad5d43857d1dbfc`; consolidated manuscript `08ba6a0648cd60f0b0b126b30b7183be92c7b266`; C `24f67bab3bdcdf67d0d967092fb920d86ff1c02e`. D's preserved receiving commit is `50e0cbdb1a0530d054480a71826d1701d2deb1af`. The amended manuscript files were reviewed as working-tree bytes, identified in `manuscript-review.md`, not misidentified as the original documents at that commit.

## Exact observations and claim boundaries

| Claim / object | Positive and negative observations | Exact programme-relative evidence paths | Boundary |
| --- | --- | --- | --- |
| C02 / retained E1 | 17 tests, 17 pass, 0 fail/skip/cancel/todo | `receiving-evidence/standards-evidence/e1-result.json`; `receiving-evidence/standards-evidence/e1.stdout.tap` | Direct receipt source `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`; no new E1 execution |
| C03–C04 / retained E2 | 625/625 TAP; 102 named groups; 14/14 selected kills and passing baselines; 13 unique mutation test names | `experiments/e2/RESULTS.json`; `experiments/e2/mutation/attempt-1/summary.json` | Finite selected faults; current 631 receiving tests are separate and were not rerun here |
| C05 / original E3 | 12 case templates, 13 family-ID instances, 5–13 people; 36 slots: **32 pass, 3 fail, 1 execution error**; 108 attempts: **105 completed, 3 execution errors/timeouts** | `experiments/evidence/e3-composite-receipt.json`; `experiments/evidence/e3-case-table.csv`; `experiments/evidence/e3-v1c-raw.zip`; `experiments/evidence/e3-v1d-raw.zip` | Original plugin commit `420e989666e28370d2a694aef4072bb82345a821`; nonuniform graphical endpoints |
| C06 / integrated E3 | rcagent only: **12/12 passing slots, 36/36 completed attempts** | `experiments/evidence/integrated-applicability-v1.json`; `experiments/evidence/integrated-e3-case-table-v1.csv`; `experiments/evidence/integrated-applicability-v1-raw.zip` | Source `5b1849dd56059c9b2ac2d155174824d413445c43`; same consumed corpus; no comparator rerun/new cohort |
| C07 / integrated E4 | **86/86** recorded projection/identity checks = 54 + 2 + 30; **48/48** stored-matrix checks = 19 phi + 14 inbreeding + 15 structural; **5 supported cases, 1 unsupported** | `experiments/evidence/integrated-e4-v1/projection-receipt.json`; `numerical-receipt.json` and `genomics-identity-receipt.json` in that same directory; raw archive above | PM-A03's separate 30-check file duplicates the embedded object; count once. No R/kinship2 rerun. B's 221 cells are separate |
| C09 / E5 | **78/78 correct; 0 incorrect/abstained/missing/invalid/unsupported-image classifications; 0/51 critical misreads; 26/26 per condition; 24/24 ceiling family-condition cells** | `experiments/evidence/e5-reading-v2/primary/analysis.json`; `original/R01.json`, `original/R02.json`, `original/R03.json`, `adjudication.json` under `experiments/evidence/e5-reading-v2/` | Eight authored families, 26 unique questions, 17 critical questions, three correlated same-model-family agents; no clinical or population inference |
| C16 / expanded C | **0 admitted holdouts; 0 new expanded executed slots**; 30 slots / 90 attempts / 260 capability cells planned | Repository-relative `evaluation/pedigree/comparators/preparation-20270102/CM01-C-handoff-report.md`; `evaluation/pedigree/comparators/preparation-20270102/comparison-design-v1.json` | Preparation is distinct from original E3; no pooling |

### E3 negative cases, not hidden by totals

| Tool / case | Outcome | Retained observation |
| --- | --- | --- |
| ped_draw E3-07 | Failed | Three children and their displayed genetic links missing with one represented parent |
| ped_draw E3-09 | Failed | Three displayed parent links changed; common parsed-semantics and glyph checks passed, tool-specific rendered-edge check failed |
| ped_draw E3-10 | Execution error | First-cousin case exceeded the 30-second ceiling on all three attempts |
| ped_draw E3-12 | Failed | Six hyphenated identifiers altered |
| pypedigree original E3-07 / E3-09 | Scoring failure | Layout aliases were counted as new source people; original 10/12 result retained, corrected scorer yields 12/12 |
| Interrupted E3-v1b | Incomplete | 17 completed passing slots; host exit 120, exact interruption cause unestablished; not pooled into 36-slot primary result |

rcagent and pypedigree each pass 6/6 common and 6/6 boundary cases. ped_draw passes 6/6 common and 2/6 boundary cases. This audit compares recorded predicates/raw receipts/CSV and one saved SVG viewBox per completed slot; it does not rerender or independently rederive every semantic/geometric endpoint.

## Verification performed

- **3,490/3,490** enumerated hash/size comparisons; zero failures or unresolved bindings; **934 unique pinned file/revision identities**. Repeated references are counted as checks, not independent artifacts or experimental observations.
- **Nine ZIPs / 2,326 members**: all names and contents agree with the corresponding manifests; no missing, extra or duplicate members. Archives were read in memory.
- **560/560** retained-record checks, including E3 receipt/CSV parity and recomputation of the 48 numerical predicates from archived R matrices.
- **170/170** E5 parity/recount checks. All stable primary JSON, all 78 question records and exact stdout match. The new analysis differs only in `/analysedAt` and `/submissionFreezeSha256`; the new freeze differs only in time and three local input paths. The replay is not byte-identical primary JSON and creates no reader observation.
- Original M map: **38** hash-bound artifacts across **14** claims. Current D map: **39/39** hash-bound artifacts across **16** claims; JSON/CSV/Markdown agree. C16 is an additional path-only entry, outside those 39.
- All **100/100** research-manifest files match the exact objects in D commit `50e0cbdb1a0530d054480a71826d1701d2deb1af`. `remote-evidence.md` gives fixed-commit receiving pointers; publication is reported by D, while object equality was verified locally.

## Unresolved roles, admission and inference

The later E5 adjudication record has no distinct adjudicator session/model identity. The named `standards_interop` unblinded peer review is separate evidence; it does not identify that agent as the adjudicator. Three reader responses and one deterministic scorer do not establish the separate blinded-scoring/adjudication requirement. Admission lacks accepted CM01.9/10 and C slot bindings. Full cross-corpus/generator exclusion remains unestablished, not disproven by a detected duplicate. Sixteen image-case declarations remain attestations; independent raw image-tool traces and complete isolation/adherence evidence are unavailable. Backend revision/sampling details are unknown and all confidence values are null.

The expanded C corpus, dependencies, shared-host timings, asymmetric E3 endpoints, E4 assumptions and correlated ceiling E5 exposures therefore remain explicit limitations. No human usability, clinical accuracy, standards certification, equivalence, superiority, release or complete programme acceptance is inferred.

## Failure retention and separation from the prior report

All new executed verification commands and their exit codes are in `new-verification/commands.jsonl`; raw stdin/stdout/stderr are in `logs/` as gzip, with hashes over the uncompressed bytes. `commands.md` lists the substantive commands and every nonzero exit. Audit-helper failures are preserved and distinguished from experimental failures. The initial E4 order mistake is saved in `new-verification/retained-recount-attempt1.json` and corrected by using the exact projected corpus, not by editing evidence.

`prior/prior-report.md` and `prior/prior-audit.json` reconstruct the prior offline report from conversation context. The earlier lost raw logs were not recovered. The new replay and hash receipts stand separately.
