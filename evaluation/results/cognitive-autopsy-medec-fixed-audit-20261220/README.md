# Corrected MEDEC-MS training acquisition and audit

The exact public corrected-format training payload at `mkieffer/MEDEC-MS@b7427f3f80c36f5a4f81173ff6e28bb333156db5` was acquired and verified: **1,895,954 bytes**, SHA-256 `6eace2976083541c6a13b21af4c2a0230ee3d3c8191cd98444723bee47adcf34`. All **2,189 rows** are retained. Raw narratives and references remain in private local scratch; only code, aggregate counts and complete inventory fingerprints are published.

This is a distinct corrected-format condition. The [original authors' pinned README](https://github.com/abachaa/MEDEC/blob/e9173f861b39706946b6a127394992c00535b1e3/README.md) recommends their original release for comparison with published results and separately links the corrected mirror. Public MS access and CC-BY-4.0 do not grant controlled UW access; no UW payload was requested. Attribution: Ben Abacha et al., *MEDEC: A Benchmark for Medical Error Detection and Correction in Clinical Notes*, Findings of ACL 2025, pp.22539–22550; corrected-format mirror by Max Kieffer.

## Observed comparison

The original values below come from the retained [PR #300 receipt](https://github.com/edithatogo/rcagent/blob/70b0355d10b51ef6ce3bd9892888e1392a78481b/evaluation/results/cognitive-autopsy-dataset-audit-20261220/medec-original-ms-train.json). Its CSV audit was not rerun. Equal aggregate counts do not prove row-level identity or reference equivalence.

| Check | Original-author training | Corrected-format training |
| --- | ---: | ---: |
| All rows / error / clean | 2,189 / 1,219 / 970 | 2,189 / 1,219 / 970 |
| Noncontiguous numbering rows | 2 | 0 |
| Rows with nonnumbered continuation lines | 336 | 0 |
| Exact one-replacement reconstruction mismatches | 180 | 7 |
| Mismatches remaining after recorded whitespace/NFKC check | 13 | 6 |
| Corrected sentence absent from corrected text | 0 | 2 |
| Reference-masked candidate pairs | 460 | 495 |
| Candidate components | 1,729 | 1,694 |

The corrected release also changes the clean-reference convention: all 970 clean rows use `NA.` in the error and corrected sentence fields. Corrected text is `NA` for 969 rows and an unclassified other value for one. The inherited original all-`NA` sentinel check is therefore zero; that result describes formatting, not medical incorrectness. No reference was repaired and no row was removed.

All exact predictor hashes remain distinct. Reference-masked context matching nevertheless finds 495 candidate pairs, plus 1,199 singletons. These are curation candidates, not authoritative MedQA parent families or evidence of split independence.

## Reproduction and validation

The dataset-specific script adapts the prior original-author audit's deterministic checks, uses the declared pipe grammar and preserves every native row in a private digest inventory. It verifies the complete pinned bytes before parsing and after auditing, enforces expected primitive schema and bounded rows/strings, and uses the standard library for scoring and candidate components. Official PyArrow 26.0.1 was temporarily installed outside the repository to read Parquet; its exact wheel hash and Apache-2.0 metadata are retained. No project dependency or general ingestion framework is added.

`tests-first-red.json` records the missing-module failure; `clean-convention-red.json` records the later missing-count failure. The initial **9 tests and 4 parameter subtests passed**, both normally and under Python `-O`; their exact receipts remain unchanged in `validation.json` and `medec-fixed-ms-train.json`. Safety review SP311-01 then required enforced private output and preservation of prior inventories. Three failing regressions preceded the fix. The guarded command now requires an explicit new directory outside the repository, creates it with0700 permissions, and exclusively creates a0600 inventory. Existing output is rejected without modification.

The guarded **12 tests and 4 parameter subtests passed**, both normally and under Python `-O`. Ruff check/format, ty, Bandit and Vulture at the required 80 confidence passed. The guarded complete `-O` audit returned zero in **1.210709 seconds**, preserving all prior audit fields except the script digest, the raw source and the complete inventory hash. Those historical outputs remain unchanged in `validation-guarded.json` and `medec-fixed-ms-train-guarded.json`.

An explicit strict follow-up then closed a known missing-annotation risk shared with the original audit. Under the unchanged repository project configuration, the exact two-file baseline produced **309 diagnostics** before concrete annotations and existing JSON-shape guards were applied. The final exact source passes **basedpyright 1.40.2 with zero errors, warnings or information diagnostics across two files (3.102 seconds)**. Twelve tests and four subtests pass normally (0.23 seconds) and under `-O` (0.82 seconds); Ruff/format/ty/Bandit/Vulture at confidence 80 also pass. Initial checker search-path issues, the actual failed baseline and intermediate lint results are retained, not hidden.

The installed native reader has no bundled stubs, so this check reuses the matching maintained [`pyarrow-stubs 26.0.1.20261216`](https://pypi.org/project/pyarrow-stubs/26.0.1.20261216/) BSD-2-Clause wheel, verified as SHA-256 `dcdb437a3f012472c62fb902da229ee08a30b3ef008fd018a48e2408fd5016f4`. It is a temporary stub-only dependency installed with no transitive dependencies; repository dependencies, lockfiles and checker rules are unchanged. Runtime validation still uses the exact previously acquired PyArrow 26.0.1 reader.

A fresh complete private `-O` audit returned zero in **1.113653 seconds**. Every prior aggregate field except the script digest is identical, all **2,189 rows** remain, the full private inventory is byte-identical, and the source and previous inventory remain unchanged. Exact evidence is in `validation-typing.json`, `typing-history/` and `medec-fixed-ms-train-typed.json`. This is an explicit two-file strict check, not a full repository, hosted or full-script coverage claim.

A reproducible invocation after obtaining the exact public file is:

```sh
PYTHONPATH=/absolute/repository:/absolute/temporary/pyarrow-site python -O /absolute/repository/evaluation/results/cognitive-autopsy-medec-fixed-audit-20261220/audit_fixed_ms_train.py /absolute/private/train.parquet /absolute/private/new-inventory
```

## Admission boundary

Acquisition and aggregate ingestion audit are complete. Collection/evaluation admission remains held for the retained correction/reference anomalies, explicit clean-sentinel policy, authoritative family mapping, and train/development/test independence. No held-out payload, model call, clinical deployment, ethics change or protected frozen study was involved. Binary medical-error references are not three-way semantic-support gold labels. The prior three scoped agent reviews—acceptance, evidence integrity and safety/privacy—are complete at source head `851700477c209f219ca7200455c001f00c1c03a4`. Their unchanged attributed receipts are in `panel/`; SP311-01 is resolved and the initial finding remains retained. Safety review discloses predecessor-audit authorship. These are agent reviews, not independent human adjudication. All three typing-follow-up addenda are now complete at source head `8bc68cc068f6f07d52e0a095ff803f332220015e`, with no new finding. The unchanged attributed receipts and `panel/typing-final.json` bind the exact tested source and tests; the prior panel and reviews are retained unchanged. The final panel preserves related-audit authorship and shared-annotation advice disclosures. Current-head receiving remains a separate gate.
