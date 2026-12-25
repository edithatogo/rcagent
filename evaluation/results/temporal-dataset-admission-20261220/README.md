# TC03 public-source admission evidence — 20 December 2026

## Outcome and qualification boundary

**A bounded CS1 development slice is admitted after a complete source/grouping
audit: 2,040 rows from four complete original training template families.**
The authenticated source acquisition and the structural reader verdict are
separate receipts. No clinical qualification, unseen-test performance or model
execution is claimed.

The source audit covers **all 23,120 published CS1 rows**: 16,980 training and
6,140 test rows. Every source row is retained in the opaque audit ledger.
There are 71 original template rows, of which 67 are represented in CS1
(51 training and 16 test families). The audit found 74 repeated normalised
training inputs and 25 repeated test inputs. These 99 duplicate rows remain in
their original families and denominators; they were not silently removed.

| Whole-source check | Observed result |
| --- | ---: |
| Training rows | 16,980 |
| Public test rows | 6,140 |
| Total opaque audit rows | 23,120 |
| Unresolved or ambiguous template mappings | 0 |
| Rows in the wrong publisher template partition | 0 |
| Template families shared across train/test | 0 |
| Normalised exact premises shared across train/test | 0 |
| Normalised exact premise/hypothesis pairs shared across train/test | 0 |
| Identical normalised inputs with conflicting reference labels | 0 |
| Repeated inputs retained within training | 74 |
| Repeated inputs retained within test | 25 |
| Selected complete training template families | 4 |
| Selected development rows | 2,040 |

These checks establish the stated exact-match and original-template properties.
They do **not** establish semantic near-duplicate independence or pretraining
independence. All CS1 families share a generator; separating lexical template
rows does not make them independent generator families. Public test labels were
read to audit grouping and conflicts, so this evidence is explicitly development
evidence. The first four complete training families were selected by the
pre-acquisition plan, without tuning that choice after observing labels.

## Source identity, rights and acquisition

Hugging Face
[`tasksource/temporal-nli`](https://huggingface.co/datasets/tasksource/temporal-nli/tree/d5cedbbdb9f1e7591569ebaf7cf1dd238f0b624b)
was used for discovery. Its flattened premise/hypothesis/label view omits
original challenge and template provenance. The admitted bytes come from the
[author-linked original repository](https://github.com/kunalkukreja21/temporal-expressions-evaluation-lm/tree/384ebf53ed5b4c53cc035c5f48d4d4693c06c509),
at `384ebf53ed5b4c53cc035c5f48d4d4693c06c509`, under its
[CC0 licence](https://github.com/kunalkukreja21/temporal-expressions-evaluation-lm/blob/384ebf53ed5b4c53cc035c5f48d4d4693c06c509/LICENSE).
The [primary paper](https://aclanthology.org/2021.blackboxnlp-1.31/) describes
three temporal-expression challenge sets. This increment uses existing CS1
ordering files; it does not regenerate data or acquire CS2/CS3.

`acquisition-plan.json` froze the six source paths, byte counts, Git blob
identities, total download bound and four-family selection before acquisition.
A direct verified-TLS attempt failed at DNS before receiving any bytes. That
failure is retained in `acquisition-attempt-1.json`; five remaining requests
were unattempted.

The authorised GitHub connector then fetched all six files at the exact revision,
with base64 encoding. Decoding locally reproduced all expected Git blob
identities and byte sizes: **3,727,465 bytes in total**. SHA-256 digests are in
`connector-acquisition-attempt-2.json`. Decoded raw files remain outside Git
under the recorded source directory. Redundant base64 transport copies were
removed after rechecking decoded SHA-256 digests when the workspace filled.
Only aggregate results, opaque hashes,
source identities, independently authored code and receipts are published.

| Source | SHA-256 |
| --- | --- |
| `templates.csv` | `0003cec2c2b817d532e30f91632b00f0945b58be64b22f54c20f57115cd6edd5` |
| `cs1_train.csv` | `54223357295396b02af8716c7e382a5b3533385019587bfd52f74a31856cbe11` |
| `cs1_test.csv` | `46aacb06f537b2999b49ee17358da521b3a0b4e19c2837e641934afb4b096e3d` |

## Reader behaviour and evidence separation

`tools/temporal_dataset_admission.py` is a source/grouping adapter, not a new
temporal reasoner. It reuses existing canonical fingerprints and producer/scorer
separation. It binds all CSV bytes to the acquisition digests, bounds source
sizes and row counts, and requires one exact original template row for both
premise and hypothesis. Past/future and forward/backward variants of a template
stay together. The published split comes from the pinned
[CS1 generator source](https://github.com/kunalkukreja21/temporal-expressions-evaluation-lm/blob/384ebf53ed5b4c53cc035c5f48d4d4693c06c509/code/cs1.py);
the generator was inspected, never executed.

Missing or ambiguous family mappings, incorrect publisher partitions,
cross-partition family/input/shared-premise overlaps and conflicting references
hold the entire structural selection. Malformed schemas, duplicate source row
identities, unfrozen bytes and source budgets fail closed. Inputs cannot be
stored inside the repository, including through a symlink.

Producer records contain opaque record IDs and premise/hypothesis text only.
Labels, template roles, computed time differences, partitions and family IDs
are not provided to predictors. Reference-label mutation does not change
predictor IDs or predictor inputs. Scorer labels are separate. Both derived
views remain outside Git; their digests are in the execution receipt.

This supplied-input NLI task does not measure narrative span discovery,
cross-document linkage, open event-pair recall or end-to-end incident
reconstruction. It supplies no clinical patient groups, documentation timestamps
or recipient-specific availability labels. These remain unknown. Event
occurrence, documentation and recipient availability are not inferred from one
another.

## Reproduction and retained receipts

Run from the repository root using the locked environment. Create fresh output
paths, preserving earlier attempts.

```sh
.venv/bin/python evaluation/results/temporal-dataset-admission-20261220/acquire-source.py \
  --raw-root /absolute/path/outside/repository \
  --receipt /absolute/path/to/new-acquisition.json

PYTHONPATH=. .venv/bin/python evaluation/results/temporal-dataset-admission-20261220/audit-source.py \
  --acquisition-receipt /absolute/path/to/new-acquisition.json \
  --output-directory /absolute/path/to/new-audit-directory
```

If direct network access is unavailable, the exact connector fallback is recorded
in `connector-acquisition-plan.json`: call GitHub `fetch_file` for each frozen
path/revision with `encoding=base64`; decode without text transformations and
verify byte counts and Git blob identities before recording SHA-256 digests.
Never substitute an unverified mirror or regenerate the corpus.

`audit-attempt-1/execution.json` binds the reader, runner, lockfile, acquisition
receipt, output views and audit ledger. The audit ran in 5.035 seconds on
Python 3.14.11; model calls and paid-compute use were zero. Its canonical
23,120-row JSONL audit hashes to
`a2a2b00af3f1198d7ec745e4893faa72c8bfb53e9cfb8a217209e205665d6068`.
The compressed ledger is deterministic (`mtime=0`) and contains no source
narratives or reference-label values.

TDD began with the missing-module RED. The initial 25 tests passed, but initial
branch coverage was 89.78%, so that gate failure is retained. Added source-budget,
identity, audit-isolation and runner-boundary tests brought the final suite to
**40 passing tests and 100% statement/branch coverage for the reader**. Ruff,
formatting, ty, basedpyright, Bandit and
Vulture checks passed on the final files. A corrected basedpyright inference
error and transient executor/interpreter failures are disclosed in the
validation receipt; they are not counted as successful runs or model attempts.
The root coordinates the required three-role review and publication separately.

### Post-run safety repair

Safety review found that the runner could place derived text under a declared
in-repository directory whose CSVs were symlinks to external files. The actual
acquisition and derived directories resolve outside the repository; independent
review found no exposure in the executed audit. A synthetic fake-repository
regression first failed, then passed after a runner-only fix that resolves and
rejects repository-contained source directories before creating outputs. Later
derived writes use the resolved external directory. Per-file checks remain.

The executed runner is preserved byte-for-byte as
`audit-source-executed-01.py.txt`, matching the original execution receipt's
`runner_sha256`. The reader core, raw source, selected rows and audit ledger did
not change, and the corpus audit was not repeated. `safety-boundary-red.json`
retains the failed regression; `postrun-safety-repair.json` binds the repair,
the original snapshot and the final 40-test GREEN. `validation-receipt.json`
retains the earlier 39-test validation and infrastructure events.

## Other candidates and precise holds

| Candidate | Finding and next requirement |
| --- | --- |
| TRACIE | Apache-2.0 primary source exists. The primary leaderboard test file is unlabelled, while the HF mirror exposes an answer field. Verify conversion and label provenance, and group parent stories across question/distribution variants before admission. |
| MATRES | The pinned mirror explicitly leaves original news-text rights unspecified. Resolve text rights and original-document overlap with TimeBank/AQUAINT/Platinum derivatives; join event instances by `eiid`. |
| CaTeRS HF repackaging | The exposed schemas contain causal tasks, without the original corpus's full temporal annotations. Resolve inherited rights and original story mapping; causal labels are not temporal gold. |
| Delayed Sensor Evidence | The card separates event and arrival times and provides parent/branch/stage IDs. The numerical archive, reference labels and generator provenance still require audit; it does not establish clinical recipient availability. |
| Clinical Temporal Narrative Integrity | The clinical name and MIT card do not establish source, generation, adjudication or family provenance. No rows admitted. |
| THYME | Public annotations are separate from clinical notes requiring Mayo Clinic and hNLP data-use arrangements. No controlled notes fetched. Preserve patient groups; pathology notes may have only entities. |
| NZ HDC corpus | Current HF revision is unchanged. Existing owner-confirmed ethics remains accepted; the earlier case-text/temporal-bundle gap remains unresolved. This metadata recheck does not claim a new full inventory audit. |

`source-supplement.json` provides exact immutable revisions and primary links.
Searches were bounded, not exhaustive. Mirrors are not independent corpora, absent
relation annotations are not negative labels, and source/document times do not
establish what a particular recipient knew.

Track 12's consumed classical, GLiNER, compact-generator and MAVEN-ERE receipts
remain unchanged. No controlled clinical rows, model calls, additional reasoner,
dependency changes, Track 12 protocol changes or PR #289 edits were introduced.
Other agents own integration, merging and branch pruning.
