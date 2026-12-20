# MedEinst exact-input family components

Track 12 CAW01/03, issue #116. Source: public synthetic training split of [zhui711/MedEinst](https://huggingface.co/datasets/zhui711/MedEinst/tree/354f4b527e764a8f2bebea8f71be55e0a6966402).

## Measured gap and reuse

The existing 16 December audit already validates the complete 21,218-row source and reports 10,609 declared families, 28 within-family identical-input/conflicting-reference cases and nine cross-family duplicate-input groups spanning ten families. The existing first 32-family development slice is frozen. Those earlier results are preserved.

This increment adds the missing complete component inventory: families sharing an exact predictor input must stay grouped transitively. It reuses the existing MedEinst validation and evidence fingerprints. Standard-library SQLite executes the bounded connectivity query; no new dependency, generic grouping engine, benchmark, split assignment or model runner is introduced.

## New observed result

The nine cross-family duplicate-input groups join the ten affected families into **five components of two families each**. Across all 10,609 declared families, this gives **10,604 exact-input components**. All **21,218 source records** and **10,609 inventory family rows** remain accounted for; zero automatic exclusions.

There are **zero cross-family exact-input groups with conflicting diagnosis digests**. The **28 within-family conflicts** remain the previously observed unresolved publisher-reference issue. No reference is corrected or adjudicated here.

The complete text-free inventory is 2,588,568 bytes, SHA-256 `304f485f88e93771059e97eaacf3a331ef3e9953fe605251d32581d785e5e68a`. It remains in private local scratch with the raw source. Only the aggregate [receipt](./medeinst-components.json), code, synthetic tests and validation are published.

## Source and interpretation

Exact upstream revision: `354f4b527e764a8f2bebea8f71be55e0a6966402`; `train.jsonl`, 23,136,893 bytes; source SHA-256 `f3e8a72d321d9dff7b9d0fda5bf28bb5ecdf5705bfa0ba088acabb9ea1712de8`. Complete bytes were acquired through ordinary verified HTTPS without credentials and matched the existing acquisition receipt. No holdout was read.

The [pinned author card](https://huggingface.co/datasets/zhui711/MedEinst/blob/354f4b527e764a8f2bebea8f71be55e0a6966402/README.md) declares CC-BY-4.0 and requires attribution to both Chen et al., *MedEinst*, and Fansi Tchango et al. (2022), *DDXPlus: A New Dataset For Automatic Medical Diagnosis*, NeurIPS35:31306–31318. The source is synthetic research material, not an HDC clinical snapshot.

Exact input means the same narrative, age and sex. The components are a future grouping constraint, **not evidence of independent parent cases**. Near duplicates, upstream DDXPlus parent linkage, cross-version/cross-split leakage, conflict policy and task-specific reference validity remain unresolved. No collection, evaluation, model or clinical admission is asserted.

## Reproduction and checks

From the repository root, with the pinned source and a new output directory outside the repository:

```sh
PYTHONPATH=. python evaluation/results/cognitive-autopsy-medeinst-components-20261220/audit_medeinst_components.py /absolute/private/train.jsonl /absolute/private/new-inventory
```

The source size and SHA-256 are checked before the existing full-file validator. The source and frozen producer/scorer files are unchanged. The new output directory refuses overwriting, and files are written with owner-only permissions.

Tests-first commit: `bc75c586e195855e9ab3b0c42325a5cc5b70f11c`. **Seven synthetic tests passed in0.38s**, **93.87755102040816% combined coverage**. Scoped strict basedpyright1.40.2 analysed both files with zero errors/warnings; Ruff, format, ty, Bandit and Vulture passed. Exact red/green output, source hashes, coverage and the full-source aggregate execution are retained in `validation.json`.

All three independent agent roles accepted the exact implementation at `fa0c314a0fb08ac6c881fb3f41b466f8618f1bb3`: acceptance, evidence integrity, and safety/privacy. Their original receipts are retained unchanged; `review-panel.json` records the binding and remaining limits. The acceptance reviewer independently reran the seven synthetic tests in 0.23s after verifying exact source bytes; the other roles performed static reviews and attributed the full-source execution to its author. These are agent reviews, not human scientific adjudication.

Full current-head repository and hosted receiving remain outstanding. Protected PRs #289–291, their experiments and existing source/development receipts were not modified.
