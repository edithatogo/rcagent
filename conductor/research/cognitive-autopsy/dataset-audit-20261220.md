# Track 12 public dataset acquisition audit — 20 December 2026

Track: `cognitive-autopsy_20261107`; issue [#116](https://github.com/edithatogo/rcagent/issues/116).
Base: `d67809c75f63098746b282b7cbc45c784ffc74ee`.

## Scope and reuse

This increment retains a complete local ingestion audit of the **original author public MEDEC-MS training release**. The existing component-dataset registry remains authoritative and unchanged. The existing `cognitive_autopsy_datasets.py` adapter handles the previously admitted MedEinst development slice; it does not parse this CSV. A single standard-library research audit script fills that measured format/provenance gap. It is not an inference engine, benchmark framework, model runner or product ingestion endpoint.

The current specification, work packages, implementation plan, metadata, evaluation/reuse protocols and open PR scopes were inspected before work. PRs #289–291 and the prior MedEinst slice/experiments were preserved. This branch changes only new dataset-audit evidence. It does not change shared track metadata, protections or integration state.

## Observed original MEDEC-MS training file

The exact [author commit](https://github.com/abachaa/MEDEC/tree/e9173f861b39706946b6a127394992c00535b1e3) contains `MEDEC-MS/MEDEC-Full-TrainingSet-with-ErrorType.csv`, 4,682,637 bytes, Git blob `7c669e9e5ec511ec5af4e56703b21465a80f5612`. Complete downloaded bytes matched that Git object. Their SHA-256 is `abce3a65ec526cc092a394a0741dc2b667ca93b861f92127ca5b351bfe4a8a94`.

The pinned [author README](https://github.com/abachaa/MEDEC/blob/e9173f861b39706946b6a127394992c00535b1e3/README.md), blob `992603531ae15d6bed4df5d92d7680a3b3210424`, declares CC-BY-4.0 and public MS access while retaining the separate UW approval/DUA boundary. The [MEDEC paper](https://aclanthology.org/2025.findings-acl.1159/) describes MS as MedQA medical-board scenarios with injected answers; UW uses a different source and access process. No UW record, holdout file or private patient record was acquired.

The existing HF candidate `mkieffer/MEDEC-MS@b7427f3f80c36f5a4f81173ff6e28bb333156db5` is the corrected-format community release. It remains a separate condition. An earlier attempted HF payload acquisition was interrupted without a retained complete-file verification. A later corrected-release audit is separately retained in PR #311; the two releases remain distinct conditions.

The completed audit counted every training row:

| Observation | Result |
| --- | ---: |
| Rows / unique text IDs | 2,189 / 2,189 |
| Clean / error-labelled rows | 970 / 1,219 |
| Error sentence occurs exactly once in source text | 1,219 / 1,219 |
| Error ID present; numbered body matches after outer whitespace strip | 1,219 / 1,219 |
| Correction appears in corrected text | 1,219 / 1,219 |
| Full corrected text reconstructed by one exact replacement | 1,039 / 1,219 |
| Reconstruction differences retained | 180 |
| Differences equal after whitespace collapse | 167 of 180 |
| Differences remaining after whitespace and NFKC normalization | 13 of 180 |
| Noncontiguous sentence-number sequences | 2 |
| Rows with non-numbered continuation lines | 336 |
| Non-numbered continuation lines | 1,131 |
| Duplicate exact predictor-text groups | 0 |

No source text or label was repaired, substituted or silently excluded. Normalization is a named audit comparison only.

Exact text/correction equality and whitespace-collapsed equality each produced 2,189 singleton components. A bounded reference-masked context comparison found **460 candidate clean/error pairs**, leaving 1,269 singletons in 1,729 candidate components. It removes the labelled error sentence and compares the ordered remaining sentence sequence with each one-sentence removal from a clean narrative. This is curation metadata and never predictor input. It is not a validated parent-case mapping. The discovery shows why singleton hashes must not be presented as case independence.

Complete derived inventories contain 2,189 entries each, with no raw text. Their digests and all aggregate checks are retained in [the current machine receipt](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/medec-original-ms-train-v3.json). Inventories and source bytes remain in private local scratch.

## Reproduction and interpretation

Run the current [standard-library script](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/audit_original_ms_train_v3.py) with the exact pinned CSV and an explicit **new** private output directory outside the repository:

```sh
python -O audit_original_ms_train_v3.py /absolute/private/MEDEC-Full-TrainingSet-with-ErrorType.csv /absolute/private/new-audit-directory
```

Version 3 checks the complete input size and both content identities, parses every row, and creates a new directory with mode 0700. Its two inventories and aggregate report use exclusive creation with mode 0600. An existing destination or a path resolving inside the repository is rejected. Outputs are written after the complete source checks; it performs no network call or model invocation.

The output boundary was identified by comparing the original audit with a finding in corrected-MEDEC PR #311. Historical v2 wrote beside a supplied source and could replace an existing inventory. The original observed invocation was private scratch. Its source, results and three-role receipts remain unchanged, and v2 is retained as historical evidence rather than the current reproduction command. Finding **DATA-SP-02** records this distinction.

The new test-first commit is `3cd6956ad01e8f20f490a3f28d878f2a317194bf`; its actual missing-module collection failure is retained. The final nine synthetic guard tests pass in normal Python (0.59 seconds) and optimized Python (1.26 seconds). They check repository exclusion, non-overwrite, output modes, explicit arguments and bounded wrong-source rejection without raw diagnostic leakage. An earlier in-flight test run overlapped formatting and is explicitly excluded from exact-source acceptance evidence.

The current script SHA-256 is `f375330b9cea237a8f8ce50827ca129f1a32393d653c799e890b1055f23c2e75`. Its complete optimized replay exits zero in **0.903239577 seconds**. All aggregates match v2 except the script digest; both inventory hashes match exactly. Independent before/after digests confirm that the source and all three prior artifacts remain unchanged.

Ruff check/format, ty, Bandit and Vulture confidence80 pass on the final source and tests. An explicit two-file basedpyright 1.40.2 check reports zero errors, warnings and information diagnostics in 1.858 seconds. The retained initial strict run had 140 propagated diagnostics from the historical untyped body; concrete container/function annotations and one unused binding repair resolved them. No typing baseline, rule, dependency or repository configuration changed. These are scoped guard tests and an exact-file equivalence replay; no new full-script unit coverage percentage, full repository matrix, mutation or hosted pass is claimed.

Earlier findings **DATA-EI-01** (assert guards removed under optimized Python) and **DATA-AC-01** (bounded reads) remain resolved in v3. The [v1 receipt](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/medec-original-ms-train.json), [v2 receipt](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/medec-original-ms-train-v2.json), original scripts and original reviewer blobs are preserved unchanged. The [new validation receipt](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/validation-output-v3.json) retains exact source/test identities, test and strict failures, final checks, private-output modes and before/after artifact hashes.

Status is **acquired, verified and ingestion-audited only**. Collection, evaluation, split and model admission remain false. Missing prerequisites are authoritative MedQA parent linkage or independently reviewed family mapping; an explicit source-preserving policy for the 180 reconstruction differences and two numbering gaps; family-aware held-out leakage checks; and a task-specific label mapping. Binary medical-error references do not establish three-way source entailment, omission performance or clinical truth.

## Other existing candidates and HDC boundary

The registry already contains all six requested dataset families. This review does not create duplicate admissions:

| Candidate | Exact reviewed revision | Remaining prerequisite |
| --- | --- | --- |
| NLI4CT: `araag2/SemEval_NLI4CT` | `75b856c3d91273bb9e3b1ac245c467e77eae9ace` | Primary release-specific permitted-use evidence and complete acquired payload/family audit; community licence metadata is insufficient. |
| ProofWriter: `tasksource/proofwriter` | `ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd` | Exact ProofWriter archive terms, open-world configuration and parent-theory grouping; do not inherit another dataset's licence. |
| FOLIO: `yale-nlp/FOLIO` | `4c1f14bf39ca6a6de242bd8f75ef313b4b436818` | Applicable author-v2 access and payload/schema audit; no gate was accepted. Older releases are distinct conditions. |
| BioScope: `tasksource/bioscope-spans` | `042825641b80ee236d1df7be6e260cbbf573b875` | PR #313 separately audits the complete public-abstract training payload and offsets. Authoritative document linkage, dependency policy and task mapping remain held; article terms retained and clinical CMC excluded. |
| MedEinst: `zhui711/MedEinst` | `354f4b527e764a8f2bebea8f71be55e0a6966402` | Existing first-32-family slice remains preserved. PR #310 separately derives full-source connected components from the existing complete-file receipt; source-family independence and evaluation qualification remain held. |
| MEDEC fixed MS: `mkieffer/MEDEC-MS` | `b7427f3f80c36f5a4f81173ff6e28bb333156db5` | PR #311 separately audits the corrected public training payload. Family/split/task admission remains held; this original-author release is unchanged. |

Authorised HDC-source investigation still lacks the usable case-text **and** temporal/availability and concern-reference annotation snapshot, with immutable hashes, extraction offsets, rights and case-family linkage. Existing ethics approval is accepted and unchanged. Historical two-row synthetic fixture evidence is not a clinical data inventory. Private source inventories, repository identifiers and paths are not included here.

## Attribution and receiving

Please cite Ben Abacha et al. (2025), *MEDEC: A Benchmark for Medical Error Detection and Correction in Clinical Notes*, Findings of ACL 2025, pp. 22539–22550, [publication](https://aclanthology.org/2025.findings-acl.1159/), for use of the dataset or any subset. This public evidence contains metadata and aggregates only.

The [three-role agent panel](../../../evaluation/results/cognitive-autopsy-dataset-audit-20261220/agent-review-panel.json) accepted the versioned ingestion audit at source revision `70b0355d10b51ef6ce3bd9892888e1392a78481b`, with the explicit-guard and bounded-read findings resolved. Original reviewer receipts are preserved byte-for-byte. The evidence-integrity reviewer independently reran the four synthetic guard checks; the full source replay remains author-observed. The panel clarifies that the initial two-case test was committed first and the expanded four-case test ran red locally before v2 was written.

The v3 output-boundary and typing addenda are recorded separately from the historical panel. Current-head repository gates and scientific admission remain separate receiving requirements. There is no merge, integration, branch pruning, new expenditure, new credential, controlled-data request or clinical deployment in this increment.
