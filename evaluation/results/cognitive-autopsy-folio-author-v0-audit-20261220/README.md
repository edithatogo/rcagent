# Separate author FOLIO v0.0 training audit

This source-only increment audits the public historical author release at `Yale-LILY/FOLIO@5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d`, selected path `data/v0.0/folio-train.jsonl`. Its pre-acquisition manifest was published before loading; exact acquisition is **787,496 bytes**, Git blob `6b199ee52af24a6e74fda22f87760a8647c9dbbd`, SHA256 `008d34b750d31fa7f014e953228adf4db81ec34bbda9e7f67c96c60438d1e6b2`.

The [pinned author README](https://github.com/Yale-LILY/FOLIO/blob/5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d/README.md) identifies v0.0 and announces a newer version with quality improvements and error fixes. The [root licence at the same pin](https://github.com/Yale-LILY/FOLIO/blob/5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d/LICENSE) is CC-BY-SA-4.0. Exact README/licence Git identities and SHA256 values are retained in `acquisition.json`. Attribution: Han et al. (2022), [FOLIO: Natural Language Reasoning with First-Order Logic](https://arxiv.org/abs/2209.00840).

The selected `tasksource/folio` mirror still lacks an authoritative exact-version mapping. Corrected `yale-nlp/FOLIO` v2 remains a separate gated condition. Neither condition nor its terms is substituted by this audit.

## Complete observed training inventory

| Observation | Complete denominator/result |
| --- | ---: |
| Native rows and distinct example IDs | 1,004 / 1,004 |
| Declared story groups | 340 |
| Native labels | True 388 / False 286 / Unknown 330 |
| Native source categories | hyb 467 / wiki 537 |
| Natural-language premise slots | 5,237 |
| Premise-formula slots | 5,239 |
| Rows with matching / mismatching cardinality | 1,002 / 2 |
| Blank natural premise / formula slots | 4 / 6 |
| Rows missing README-described conclusion-FOL | 1,004 |
| Exact natural-input duplicate groups / rows | 1 / 2 |
| Conflicting label/reference groups among those duplicates | 0 / 0 |
| Exact full-row duplicates; ID collisions | 0; 0 |
| Within-story premise/formula/source variant groups | 0 / 0 / 0 |
| Exact premise sets shared across different declared stories | 0 |

Every row remains in the private inventory. The duplicate natural-input pair is within one declared story and has matching native reference fields. Signatures preserve premise order, numbers, whitespace and Unicode; canonical JSON key ordering only removes serialization formatting from parsed-value equality. Separate line hashes bind exact original bytes.

The actual seven-field schema includes `source` and underscore identifiers and has no `conclusion-FOL` field. No absent formula is invented. The native `Unknown` reference label is preserved; it is not promoted to independently verified three-way source-entailment gold. Source categories and story IDs are author declarations, not independently established source provenance or family independence.

The complete private inventory has **1,004 rows / 629,405 bytes**, SHA256 `1bb82fecd47b6e1323d605b5ca41ddd89b8b9ff414b2e63278ce88ccbee84f77`. No row text, formulas, individual identifiers or per-row fingerprints are published.

## Implementation and exact validation

The narrow audit reuses the existing shared JSON-shape guards and public duplicate-key parser helper. All other operations use the standard library. There is no new dependency, generic loader, FOL solver, inference engine or model runner.

The tests-first commit retains an actual missing-module failure before implementation. Final **25 synthetic tests pass** normally in **0.61s** and under `-O` in **1.09s**. Combined line/branch coverage is **98.9795918367347%**, above the unchanged 90% floor. Explicit basedpyright 1.40.2 checks both source and test with **zero errors/warnings/information diagnostics (2.998s)**. Ruff, formatting, ty, Bandit and Vulture at confidence 80 pass. Exact commands, hashes and warnings are retained in `validation.json`; this does not claim a full repository or hosted pass.

One complete pinned training audit ran under `-O`, exited zero in **0.255844291s**, retained all 1,004 rows and left source/script bytes unchanged. It created an explicit new outside-repository 0700 directory and exclusive 0600 inventory/report files. Existing destinations and repository-contained raw inputs/outputs are rejected. The private saved report equals aggregate stdout. This single observed duration is not a performance guarantee.

After obtaining the exact permitted file, run from an existing project environment:

```sh
PYTHONPATH=/absolute/repository python -O /absolute/repository/evaluation/results/cognitive-autopsy-folio-author-v0-audit-20261220/audit_folio_author_v0.py /absolute/private/folio-train.jsonl /absolute/private/new-audit
```

## Qualification boundary

Acquisition and complete structural ingestion audit are observed. Collection/evaluation admission remains false. Missing conclusion formulas, retained cardinality/blank-field anomalies, semantic reference validity, authoritative family linkage and cross-split independence remain separate prerequisites. No heldout file, model, solver, correction/repair, clinical deployment or ethics change occurred. Frozen registry entries and experiments, including PRs #289–291, remain unchanged.

Acceptance, evidence-integrity and safety/privacy reviews accepted the exact source and evidence at `b270145196a8a1e3219e5f1faeb69a523db67088` with no unresolved findings. Their attributed receipts are preserved unchanged in `panel/`; `panel/panel.json` binds all three roles to the source, tests and retained evidence. The acceptance reviewer independently reran all 25 synthetic tests in the shared environment (0.31s) and verified source/test Git identities before and after. The reviewer did not repeat the corpus audit. Agent review and shared-host test repetition do not supply independent human annotation or clinical qualification.
