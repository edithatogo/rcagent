# DocLayNet development admission, 13 December 2026

One pinned **training shard of patent pages** has been downloaded, hash-verified
and inspected for layout development. The complete dataset is not admitted as an
unseen benchmark. No document model or clinical timeline extractor was run on it.

The [publisher card](https://huggingface.co/datasets/docling-project/DocLayNet-v1.2/blob/0daf93102e2efce76c3e11a274a5e0d0969391d3/README.md)
describes human layout annotations and separate auxiliary PDF text cells. Its
11 layout classes do not establish human transcription, reading order, clinical
event/time/actor labels or decision-time information availability. The selected
shard contains only patents, so it does not represent the other five publisher
document categories or incident reports.

## Actual evidence

| Item | Observation |
| --- | --- |
| Dataset | `docling-project/DocLayNet-v1.2` |
| Revision | `0daf93102e2efce76c3e11a274a5e0d0969391d3` |
| File | `data/train-00060-of-00072.parquet` |
| Download size | 289,954,194 bytes |
| Shard SHA256 | `788fc9297237716dbd24ce7051e303a4f99fd14d11c17b84fdf930661630887e` |
| Planned / visited / accepted pages | 963 / 963 / 963 |
| Actual PNG decoding and dimensions | 963 pages, each 1025 by 1025 pixels |
| Raw / eligible layout annotations | 13,677 / 13,677 |
| Geometry exclusions / rejected rows | 0 / 0 |
| Publisher document category | Patents: 963 pages |
| Original-filename groups | 121; 1–29 selected pages per group |
| Observed layout categories | 10 of 11; Footnote (2) absent |
| Duplicate IDs / image bytes / PDF bytes within shard | 0 / 0 / 0 |
| New model runs / clinical cases processed | 0 / 0 |

[observed/summary.json](observed/summary.json) retains the exact plan, source,
runtime and inventory hashes, elapsed time and limits.
[observed/inventory.csv](observed/inventory.csv) accounts for every row, with
publisher page identity, separate image/PDF hashes, annotation fingerprints,
counts and grouping. Its SHA256 is
`46dc59b28161e294d2af65e9fa0cf50a09a597f53e2e534c0c581b173d845dd2`.
The shard hash was checked before and after traversal. No page/image/PDF payload
is redistributed in this repository.

The grouping key hashes the exact original filename. It is a conservative
grouping aid, not proof of independent document families, cross-shard deduplication
or absence of related patent documents. Publisher page numbers remain zero-based;
publisher page hashes remain distinct from actual PNG byte hashes.

The pure `tools.doclaynet_admission.inspect_doclaynet_page` helper preserves raw
COCO coordinates and rejects malformed scalar/schema inputs. Negative origins,
nonpositive extents and boxes outside the declared frame receive explicit
annotation exclusions; they are never clipped into acceptable gold. Every raw
annotation remains in the denominator and annotation fingerprint. The optional
reader separately decodes each image using Pillow and checks its dimensions.
PDF signatures were checked, but PDF structure, rendering and correspondence to
the PNG were not independently verified. `pdf_cells` were not inspected or used
as human reference text.

## Runtime correction and review

A metadata preflight preceded the frozen inspection plan; this is recorded in
the plan and is not presented as sealed preregistration. The first actual reader
invocation failed before creating an output directory or visiting a shard row:
the existing `evidence_core` module imports `jsonschema`, which the initial
two-package optional lock omitted. [initial-attempt/failure.json](initial-attempt/failure.json)
and its original script, plan and requirements preserve that failure.

The corrected [inspection-plan.json](inspection-plan.json) binds Python 3.12.16,
PyArrow 26.0.1, Pillow 13.0.0 and the existing repository's exact JSON Schema
dependency versions. Its externally held SHA256 is
`560c0c212bb64f9a9f9dbbb60066bfe415dad44ddd0b62b3fa03bb821710bc3b`.
The corrected execution has its own identity and output directory. The core
dependency lock and CI configuration remain unchanged.

Independent engineering review checked the script, source/runtime pins and final
inventory. It recomputed all 963 page-inspection fingerprints and reconciled the
summary counts without a second traversal. The helper's 34 focused tests include
raw-geometry boundaries, exact primitive-type admission and a reproduced custom
numeric-object bypass that was fixed before this traversal.

## Reproduction and permitted use

[sources.json](sources.json) identifies exact primary source and licence bytes.
The publisher supplies CDLA-Permissive-1.0; the licence is retained in
[LICENSE-CDLA-Permissive-1.0.txt](LICENSE-CDLA-Permissive-1.0.txt). Source-document
provenance and the publisher split remain attached to this selected artifact.
The acquisition is development evidence only. Granite Docling training includes
DocLayNet material; no unseen-test or model-generalisation claim is made.

Create a separate environment and unused work directories. `acquire_shard.py` is
the exact earlier executed acquisition script, copied under a descriptive name.
Copy it to the work directory before running it; it downloads beside itself and
refuses an existing payload. Keep downloaded data outside the git checkout.

```sh
uv venv /tmp/rcagent-doclaynet-env --python 3.12.16
uv pip install --python /tmp/rcagent-doclaynet-env/bin/python --require-hashes \
  -r evaluation/results/doclaynet-development-20261213/requirements.lock
mkdir /tmp/rcagent-doclaynet-work
cp evaluation/results/doclaynet-development-20261213/acquire_shard.py \
  /tmp/rcagent-doclaynet-work/acquire_shard.py
/tmp/rcagent-doclaynet-env/bin/python /tmp/rcagent-doclaynet-work/acquire_shard.py
/tmp/rcagent-doclaynet-env/bin/python \
  evaluation/results/doclaynet-development-20261213/inspect_shard.py \
  --shard /tmp/rcagent-doclaynet-work/doclaynet/train-00060-of-00072.parquet \
  --plan evaluation/results/doclaynet-development-20261213/inspection-plan.json \
  --expected-plan-sha256 560c0c212bb64f9a9f9dbbb60066bfe415dad44ddd0b62b3fa03bb821710bc3b \
  --output /tmp/rcagent-doclaynet-work/inspection-new
```

Any source or runtime change requires a new reviewed plan identity. Keep every
earlier outcome. Broader layout/table/retrieval datasets, cross-source leakage,
clinical temporal labels, local/frontier model comparisons and target-laptop
measurements remain separate work in DE03–DE06 and TC03–TC06.
