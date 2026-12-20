# Public BioScope abstracts training audit

The complete public training payload at [tasksource/bioscope-spans@042825641b80ee236d1df7be6e260cbbf573b875](https://huggingface.co/datasets/tasksource/bioscope-spans/tree/042825641b80ee236d1df7be6e260cbbf573b875) has been acquired, verified and structurally audited. The selected file is `abstracts/train.parquet`: **1,644,103 bytes**, SHA256 `61053eb8d516d21ce249cb6dc636a74ee87c9571c0677e72c2fb9362ae386ef2`. This is a scoped ingestion result; collection and evaluation admission remain held.

## Observed complete-file results

| Measure | Count |
| --- | ---: |
| QA rows, all retained | 22,563 |
| Sentence groups | 9,535 |
| Declared document tokens | 1,019 |
| Answer spans | 7,043 |
| Empty-answer rows | 16,121 |
| Scope-to-cue spans | 3,550 |
| Invalid answer / cue spans | 0 / 0 |
| Scope-to-cue spans without matching valid cue | 0 |
| Duplicate IDs / duplicate group-field rows | 0 / 0 |
| Groups with conflicting context | 0 |
| Groups lacking either cue extraction task | 0 |
| Exact contexts shared across declared document tokens | 3 |
| Declared train tokens violating the mirror CRC32 rule | 0 |

Offsets are Python Unicode character positions; no whitespace, Unicode or offset repair was applied. Ninety-seven rows contain non-ASCII contexts. The audit counts empty answers without interpreting them as absent clinical facts.

The two cue tasks each have 9,535 rows. Negation scope tasks have 1,292 and 103 rows; speculation scope tasks have 1,423, 538, 121, 14 and 2 rows. These repeated tasks are not independent cases.

## Provenance and rights

The [primary BioScope page](https://rgai.inf.u-szeged.hu/node/105) permits research use and distinguishes the clinical material's licensing. The exact [mirror card](https://huggingface.co/datasets/tasksource/bioscope-spans/blob/042825641b80ee236d1df7be6e260cbbf573b875/README.md) and [provenance file](https://huggingface.co/datasets/tasksource/bioscope-spans/blob/042825641b80ee236d1df7be6e260cbbf573b875/provenance.json) describe the public abstracts/papers scope, exclude masked clinical text and declare CC-BY-2.0 while preserving original article terms. Only the selected public abstracts training file was acquired. Clinical CMC, full papers and held-out payloads were excluded.

The pointer Git OID `ee1bca90384980d071b08f0fb344030930dc717b` is distinct from the payload SHA256 above. The provenance file's upstream ZIP SHA256 `b20b525506f783ab9c120548ac4022ab587bf7cc419beaf759f7253f0cf0b1d1` is a declaration about a different object; that archive was not acquired or independently verified.

Attribution: Vincze et al. (2008), *The BioScope corpus: biomedical texts annotated for uncertainty, negation and their scopes*, BMC Bioinformatics 9(Suppl 11):S9, [DOI](https://doi.org/10.1186/1471-2105-9-S11-S9); Sileo (2024), tasksource and the pinned mirror documentation. Research acquisition does not imply unrestricted text redistribution or clinical-use permission. No raw text, individual source identifiers, reference rows or raw projections are committed.

## Reuse and exact materialization

The existing dataset register already identifies this candidate. Its existing MedEinst adapter does not read the selected nested Parquet schema. This increment uses a temporary official PyArrow 26.0.1 reader, then standard-library checks and the repository's existing `tools.json_shapes`. It adds no project dependency, model runner, inference engine or generic benchmark.

The official cp312 PyArrow wheel is 55,043,763 bytes, SHA256 `c718bf97a92a6dea97fd1062c3b9f9e2e83cb9cc926e752289fa4ffff41738f9`, Apache-2.0. Two lanes installed that same reader concurrently before coordination; no further installation was needed. It remains outside the repository.

The complete Parquet footer declares 22,563 rows and 5,768,934 uncompressed column bytes. Rows were materialized with PyArrow's `to_pylist()`, then serialized using `json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"`, encoded as UTF-8. The private JSONL is **10,331,078 bytes**, SHA256 `ddea07769b46ce9d7e788c679c6b2934976f90f0d93fe79e4106fb53a2728dc4`. These are lossless structural representations; there is no text normalization or reference repair. The materialization receipt binds the maintained-reader operation separately from the later standard-library audit.

The audit requires both complete pinned file identities and the exact 22,563-row denominator before reporting results. It reads those inputs and prints aggregates only; it writes no inventory and rejects input paths inside the repository. Raw paths were local scratch; directory/file modes were explicitly set to 0700/0600 before the final audit. Original creation modes were not captured and are not claimed.

After obtaining those exact private inputs, run from the repository root:

```sh
PYTHONPATH=. python -O evaluation/results/cognitive-autopsy-bioscope-audit-20261220/audit_abstracts.py /absolute/private/abstracts-train.parquet /absolute/private/abstracts-train.jsonl
```

## Validation

Tests preceded implementation at `41c657f56a4dfb77a338ac47c6bb262b04ee08f1`; the actual missing-module failure is retained in `tdd-red.json`. The final **14 focused tests pass**, including file guards in normal and optimized Python, Unicode offset distinctions, malformed rows, cue linkage, complete CLI accounting and rejection of repository raw-data paths. Branch-inclusive coverage is **98.84393063583815%**, with the unchanged 90% floor.

Ruff check/format, ty, Bandit and Vulture at the repository's confidence80 threshold pass. Explicit basedpyright 1.40.2 analysis of both final files reports zero errors and warnings. The final complete `-O` audit exits zero in **0.788853223 seconds**. Exact commands, source/test blobs, full coverage and raw check outputs are retained in `validation.json`, `coverage.json` and `bioscope-abstracts-train.json`.

Initial coverage, import-path, type-narrowing, lint and mistaken coverage-selector failures are retained with their fixes. No threshold, baseline, suppression, dependency lock or repository tool configuration was changed. These scoped checks do not assert a full repository matrix, mutation or hosted pass.

## Remaining admission prerequisites

The 1,019 document tokens are declarations encoded in group prefixes. Their correspondence to authoritative original documents is not independently verified. Train-only original linkage is needed without broadening this audit to clinical or held-out payloads. The three contexts shared across document tokens also require a reviewed dependency policy. Within-train CRC32 consistency is not proof of cross-split independence.

A frozen mapping from cue/scope extraction references to the intended component task is still required. This corpus does not directly provide three-way source-entailment gold labels or clinical truth. Model evaluation, calibration, clinical use, ethics changes and protected studies were outside this audit. Three-role review and receiving validation remain separately attributable.
