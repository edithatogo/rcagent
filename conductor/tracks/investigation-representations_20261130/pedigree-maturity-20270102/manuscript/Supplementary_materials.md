# Supplementary materials and reproducibility guide

This supplement accompanies one manuscript covering E1–E5. All families used in execution are synthetic. Historical, development, unsuccessful, corrected and receiving observations remain separately identified.

## Directory map

| Evidence | Location relative to the programme |
| --- | --- |
| Original programme and 30 acceptance requirements | `programme.json`, `requirements.json`, `protocol.md` |
| Exact standards/software/dataset source and rights inventories | `standards-registry.json`, `tools-registry.json`, `datasets-registry.json` |
| Normative profile and terminology | Package `docs/normative-profile-v1.md` and `qualification/notation-profile-v1.json` |
| E1 authored conformance and original qualification receipts | `receiving-evidence/standards-evidence/` and package `test/conformance.test.mjs` |
| Implementation typing, original failures and successful retry | `receiving-evidence/types-evidence/` |
| E2 initial failure, weaker-oracle pass and corrected full suite | `experiments/e2/attempt-1`, `attempt-2`, `attempt-3`, `RESULTS.json` |
| Frozen selected mutations and all 42 process phases | `experiments/e2/mutation/` |
| E3 original/comparator scoring correction | `experiments/RESULTS.md`, `experiments/evidence/e3-*` |
| Standalone scalability and reproducible figure | `experiments/e3/scalability/`, `experiments/evidence/scalability-v1/` |
| E4 projection, actual R reference and genomic sidecar | `experiments/e4/`, `experiments/evidence/e4-*` |
| Integrated 0.4 applicability rerun | `experiments/INTEGRATED-APPLICABILITY.md`, `experiments/evidence/integrated-*` |
| E5 content, answers, allocations, method and final asset freezes | `experiments/e5/`, `experiments/freeze-e5-*` |
| E5 unedited responses, primary analysis and separate adjudication | `experiments/evidence/e5-reading-v2/` and its final report |
| Offline Align/canonical evidence adapter and negative controls | `evidence-integration/` |
| Actual hosted package failure and installed-consumer correction | `receiving-evidence/hosted-6801-attempt-1/`, `installed-candidate-attempt-1/`, `installed-candidate-attempt-2/` |
| Beta release automation and publication verification | Programme release directory and final receiving/release report |
| Upstream proposal and external decisions | `upstream/` |

## Exact experimental source objects

The local experimental commits and public connector commits have different identities because the connector constructs new commits. Their relevant source trees are verified for equality; the distinction is not hidden. `experiments/evidence/frozen-implementation-inputs.bundle` preserves the exact local Git objects for the tested implementation and generated oracles. Its companion JSON lists the digest and all prerequisite public commits.

Start with a complete clone of `edithatogo/rcagent`, including the listed public prerequisite history. Verify the bundle, then fetch its advertised evidence ref:

```bash
git bundle verify conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/frozen-implementation-inputs.bundle
git fetch conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/frozen-implementation-inputs.bundle refs/heads/evidence/pedigree-frozen-inputs-20270102:refs/heads/evidence/pedigree-frozen-inputs-20270102
```

Use a separate worktree at the exact source revision required by the relevant receipt. Keep method files and output destinations separate from immutable source. The production input for the integrated studies is `5b1849dd56059c9b2ac2d155174824d413445c43`; the amended generated-test oracle is `9c212b546e4b615f462122a3b1907069e2c39d0d`. The original comparative timing cohort uses 0.3.2 at `420e989666e28370d2a694aef4072bb82345a821`; the standalone scalability and earlier analytical receipts identify their own `f8d92e3…` input. Do not relabel one source's measurements as another source's results.

## Re-execution

Use the existing package lock and the runtime versions recorded in each receipt. Package preparation uses `npm ci --ignore-scripts`; no extra production dependency is required. Run strict public and implementation checks, the complete Node suite with unchanged coverage floors, and the installed-consumer verifier. The exact full-suite command and file inventory are retained in `experiments/e2/attempt-3/pre-execution.json`. Browser qualification belongs in the existing hosted workflow; local browser substitution does not reproduce its environment.

The mutation runner consumes its immutable manifest and materialises isolated source copies. Keep all target classifications, including any new survivor or infrastructure failure. The E3 and E4 runners require the pinned separate comparator/reference runtimes described in `experiments/sources/pinned-runtimes.json`; third-party code retains its own licence. The genomic sidecar is an explicit research fixture, not an undocumented canonical-schema extension.

The existing E5 primary analysis can be reproduced deterministically from the retained original responses. New readers constitute a new experiment: they require a new pre-execution freeze and must not replace these responses. The original 78 planned exposures, 51 critical exposures and missing/invalid/abstention classifications stay intact. A fresh model session is not an independent human observation. Model/provider fields that were not exposed remain unknown.

Reproducing an output checks that execution; it does not retrospectively create pre-registration, clinical approval, human usability, a standards-body endorsement or an upstream maintainer decision. Each manifest's claims and limits are part of the reproducibility contract.


## D receiving amendment: exact sources and claim limits

The original manuscript, supplement, failed attempts and 723 additional source/evidence paths are preserved unchanged in Git commit `50e0cbdb1a0530d054480a71826d1701d2deb1af`. This amendment updates the same publication. It creates no second paper and does not change frozen response bytes or historical results. The receiving ledger, shared-contract decision and current verification receipts are in `../receiving/` relative to this manuscript directory.

| Object | Exact source | Receiving meaning |
| --- | --- | --- |
| Programme #386 | Head `4e0cdf234dd07ef649bba0189ef6ed601071409e`; merge `5f4bc0cffb901cb0b666224dc27ca46ec7719128` | Already received; 25 successful checks and two deliberate guarded-study skips |
| Preserved Mermaid work #383 | Merge `fba5fb4e60b7c90e3e8930f888af702acb4606a8`; gitlink `33247f05f47633f23fcce7fa0c489fc497085911` | Separate prior work preserved |
| A receiving candidate #388 | `7495672192d0c0c5fea158e988b7a18858b330bf` | Readonly declarations and native browser oracles repaired; source-specific current-head receiving required |
| B evidence #391 | `0222376fac1cb635f79a106e873492996002213a`; qualified implementation `e731a602942d7492257b2ba53e61a9fa41a38a8d` | E1/E4 development evidence; incompatible same-name A/B contracts need integration |
| C preparation #392 | `638fa439b3e2af54dd68bda87558e9ecea2af436` | Preparation, historical E3/E5 reconciliation; expanded planned benchmark unrun |
| D preservation #395 | `50e0cbdb1a0530d054480a71826d1701d2deb1af` | Exact historical evidence received into draft branch; no merge, release or scientific acceptance implied |

B's full receipts are in `../evidence/cm01-b-standards-interchange/`. C's corpus, licence, topology, freeze and late-result records are at repository path `evaluation/pedigree/comparators/preparation-20270102/`. The receiving import manifest records exact Git blob identities; import of evidence is separate from production acceptance.

### B analytical supplement

The seven independent numerical development cases contain 221 ordered kinship cells and 1,189 founder-transmission configurations. All matched at absolute tolerance 1e-12 with observed maximum error zero. The external engine was an unchanged CRAN kinship2 1.9.6.2 install, archive 496,124 bytes, SHA-256 `85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`. The earlier development-source install failure, incorrect string-valued sex-code harness, 60-second install timeout, initial incomplete coverage run, source-hash/log interaction, and unresolved 685 baseline type errors remain retained. None is recast as success.

The additional genomic example contains three artificial persons, three samples and one artificial variant. Four linkage counterexamples are expected rejections; two segregation cases match their supplied synthetic truth. Source restoration requires the canonical sidecar. Quantitative FAM and versioned Phenopackets profiles are B candidate capabilities; they are not silently attached to A's legacy API. Both numerical routes, their assumptions and their source revisions stay separate.

### E5 role and admission supplement

Three reader sessions, the unchanged deterministic scorer, an identified unblinded post-primary peer reviewer and the later adjudication record are separate objects. The adjudication record has no distinct adjudicator session/model identity. The existing responses therefore do not prove three independent blinded scoring-agent submissions followed by an identified separate adjudicator. Sixteen image-case exposures have reader attestations, but independently exported image-tool traces and full blinding-adherence checks are unavailable. The admission record does not bind accepted CM01.9/10 or a reserved execution slot. Cross-corpus template separation remains unestablished.

Retain all 78 question exposures, including 51 critical exposures, and all zero counts for incorrect, abstained, missing and invalid output. The score replay is a replay of stored responses. New readers or harder cases would need a new freeze and would be a new experiment within this one publication programme; they cannot repair missing historical role identity retrospectively.

### Open programme acceptance

The full generated/stress feature matrix, current hosted presentation/resource evidence, compatible A/B integration, expanded comparison and its admitted holdouts, and the E5 role/admission requirements remain open. The 102 generated/native groups, 14 selected mutants, original 12-case comparison, five-case analytical route, seven-family B route and eight-family reader exercise each retain their actual scope. Do not sum test counts, profile rules, matrix cells or dependent exposures across these objects as an independent sample size.

Code receiving, 0.3.2 public release, the 0.4.0 candidate, eventual journal submission and clinical deployment are recorded separately in `../receiving/artifact-disclosure-maintenance.json`. The existing release README remains the authoritative maintenance and deprecation policy. No second policy owner or new external service is introduced.


## Fresh D verification receipts

These checks were executed after recovery of the temporary executor. They do not overwrite any original attempt.

| Check | Executed outcome | Exact scope |
| --- | --- | --- |
| Strict public declarations and implementation | Both exit 0 | A `7495672192d0c0c5fea158e988b7a18858b330bf`, with 93 package-source files checked for exact parity |
| Complete local suite | 631/631 pass; zero failures/skips/cancellations; coverage 99.82/97.61/99.17 | Two test workers; six release-automation tests supplement the retained older 625-test inventory; floors 90/85/95 unchanged |
| Actual installed package | Nine expected outcomes pass; 18 exports | First attempt failed `ENOTCACHED`; unchanged offline verifier passed using an existing dependency cache on a separate retained attempt |
| Local 0.4.0 archive | 108,840 bytes; SHA-256 `89db3b24e91e9b7add718c95dda5a7c837ca7b15d0db96b5f15a88fba54a1489` | A local packed artifact; not a downloaded public release |
| Evidence integrity | 3,490 hash/size/freeze/member checks, all matched | Includes repeated/cross-copy objects; not 3,490 independent scientific observations |
| B numerical receipts | 27 source identities, 89 artifacts, seven request bindings and 221 matrix cells checked; all matched, maximum error zero | Recount of retained output; no new R run or development-family holdout claim |
| Existing adapter | 221/221 manifest entries match pinned Git bytes; both canonical CLI calls exit 0 | Integration: 24 artifacts; retrospective release: 20 artifacts; fresh verifier objects semantically match retained results |
| E5 deterministic replay | Exit 0; all stable analysis fields match | Only analysis timestamp and the timestamp/path-dependent freeze hash differ; original answers and numerical outcomes unchanged |

The independent engineering reviews found two documentation corrections, both applied: disclosure must include nonvisual title/description/ARIA fields as well as visible reading text and canonical metadata; asset-digest/no-overwrite checks must not be described as observed platform-enforced immutability. The A/B review found no new substantive error in the proposed compatibility decision or B result statements. These reviews are neither independent human raters nor clinical approval.

Fresh command argv, versions, logs and source/parity files are under `../receiving/a-current-source-qualification/`; review manifests, replays and limitations are under `../receiving/reviews/`. Requirement-by-requirement disposition is in `../receiving/requirements-receiving-status.json`; the original 30 requirements and protocol were not weakened or rewritten.

## S12. Incoming compatibility candidate and published historical beta

The later PR #397 observation is bound to transport `da2760e8381bcb409c442703941c242c178e1768`, production qualification `c1293567f892f92efb4ebe8780d09771c0a41a7f`, and E4 harness `09289b6bd477a5e9066a30b66e357e6968feb2cf`. Its declared package tree matched all 102 tracked package files. D imported 86 exact continuation-evidence blobs without importing production. Receipt and packed-member verification passed 127/127 bindings; all nine command exits matched their declared outcomes; the E4 ZIP passed 89/89 bindings and the seven matrices recounted to 221 cells with maximum error zero.

This source passed 664/664 Node tests and 99.84/96.95/98.86 line/branch/function coverage, strict public/implementation types, 70 profile and 64 contract checks, and nine packed-consumer outcomes with 32 exports. Its 126,866-byte local archive has SHA-256 `fecc2110634ade8a4db0c3bf5403a156aae040c07159edac2d091d514499bd09`. The 192 MiB heap-cap failure remains distinct from the successful 512 MiB one-worker run. B's old 685 type diagnostics remain historical evidence, not the current combined-source outcome. The seven-family replay is not an independent cohort.

The first D recount incorrectly omitted each numeric matrix's first column, yielding 186 counted cells; the CSV has column headers but no row-label column. `incoming-pr397-audit-attempt1.json` and its script retain that audit error. The corrected parser counts all 221 cells without changing source data, oracle or tolerance.

At the observed incoming head all 153 C preparation paths were absent. D's original copies remain exact and the deletion is a receiving blocker. The candidate changes to shared manuscript files are review proposals; this D manuscript and claim map remain authoritative for receiving. The 12-rule A profile, 14-rule B profile, 18-export A package and 32-export candidate are separate identities.

The historical 0.3.2 release was published at 19:12:53 Brisbane on 2 January 2027. Workflow `53272847839` completed successfully, including reproduction and installation of public downloads. D observed the workflow source, step conclusions and three API asset digests, all matching the preserved expected bytes. `receiving/live-release-20270102.json` records the source evidence. The release has platform immutable=false; no permanent-locking claim is made. D did not duplicate the incumbent independent download audit. Raw successful workflow receipt retention remains separate from observed workflow success, and 0.4 release, npm publication, journal submission and clinical deployment remain unperformed.

These late additions received a D source/receipt audit. The earlier three engineering panels remain bound to their original reviewed snapshots; no retrospective review of these new amendments is claimed.

### S12 receiving update: independent public-beta audit completed
+
+The later head `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a` supplies the complete independent anonymous-download audit archive. D verified all 155 archive, asset, packed-member and review-member bindings and the nine expected consumer exits. The two earlier ENOTCACHED attempts remain intact. All three downloads returned HTTP 200, with 43 packed files and 29 receipt-listed review artifacts checked. This is completed historical beta artifact evidence, not a new reader experiment or later candidate release. D retained 40 additional source-exact evidence files. The same incoming head changes one native-browser-test file and prepares 225 discoverable cases; browser execution is not inferred. The C preservation defect remained present at that inspected head.

### Actual A hosted counterresult

After the local qualification, hosted job `164993514013` (workflow `53274603790`) executed 225 cases on A `7495672192d0c0c5fea158e988b7a18858b330bf`: **189 passed and 36 failed**. All 36 native theme/font/topology/viewport cases stopped at the exact font-size assertion; the first expected only 12px and observed 12px plus 14px. The 183 preceding cases and six co-mounted/print cases passed. Assertions after that failing font-size check and later measurement attachments were not reached for those cases.

Source inspection identifies a likely role-selection problem: the proband P marker retains fixed 14px typography and the default label class, while the oracle gathers descendant label-class text indiscriminately. The incumbent native implementation lane must confirm the browser element roles and qualify a discriminating repair; D did not weaken the oracle or open a competing implementation lane. The full hosted log and machine receipt are retained. This failure blocks A receiving and does not invalidate the separately executed local tests or qualify the newer #397 browser-test revision.
