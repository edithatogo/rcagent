# Document models for incident evidence

## Scope and qualification order

Track 19 (#226) supplies document-evidence mappings to the existing Track 12
study; Track 20 (#227) supplies comparison accounting. These are upstream roles:
page conversion, targeted visual extraction and page retrieval. An accurate
transcription does not establish event occurrence, actor attribution, policy
applicability or recipient awareness.

The initial public publisher metadata review occurred on 2 December 2026
Australia/Brisbane. That review downloaded no weights and performed no Granite
inference or hardware qualification. Exact revisions, file sizes, publisher hashes
and runtime conditions are in
[timeline-model-candidates.json](./timeline-model-candidates.json). The later
500M execution observation below adds locally verified artifact hashes and an
actual synthetic CPU run; hardware and general capability qualification remain
open. Publisher metadata and payload verification retain separate provenance.

| Candidate | Role | Qualification priority |
|---|---|---|
| Granite Docling v2 500M | Page image to DocLang 0.9 text/layout/reading order | First document-model candidate after native-text baseline |
| Granite Docling v2 2B | Accuracy challenger for the same conversion task | Add after the 500M residual-error analysis |
| Granite Vision 5.0 4B | Selected chart, table and form-field extraction | Conditional on a demonstrated visual extraction gap |
| Granite Embedding 748M Vision R2 | Page-image retrieval; single-vector shortlist and multi-vector ranking | Conditional on visual evidence missed by lexical/text retrieval |

## Formats and runtime boundaries

Docling v2 outputs special DocLang tokens and a 512-by-512 top-left location
grid. Keep those tokens and the source dimensions; converting the grid to pixel
coordinates needs a declared, reviewed transformation. The first synthetic
mapping validator accepts only already declared pixel coordinates and rejects
transformation claims. The detailed prompt's generated descriptions are distinct
from literal transcription. Transformers >=5.23.0 is documented; floating vLLM
nightlies are not admitted by this record. Official MLX variants and optional
MTP tensors require separate runtime/quantisation receipts.

Vision 5.0 targets cropped complex content. Its card documents Transformers
>=5.8.1 and vLLM >=0.32; the Docling >=2.151.0 example uses a matching local API
server because existing local chart/table modes still select Vision 4.1. HTML
and OTSL outputs replace the removed tables_json task. Validate values, units,
axes, cells and provenance. Generated chart code remains inert text.

Embedding R2 uses MultiVectorEncoder in sentence-transformers >=6 with
Transformers >=5.4.0. A plain SentenceTransformer load loses its multi-vector
head. The examples use custom model code: pin and inspect that code before any
execution. Account for index/token-vector storage separately from model RAM;
measure pooling/int8 alternatives on the intended retrieval task.

All four publisher cards declare Apache-2.0. This source observation is not
runtime installation, data permission or a new distribution decision. Record
processor/template versions, exact weight bytes, runtime build, quantisation,
context/resolution, device, network mode and resource measurements for each run.

## Evaluation design

Use [component-datasets.json](./component-datasets.json) and its
[citation notes](./dataset-citations.md). DocLayNet tests layout and embedded PDF text-cell mapping;
PubTables tests table topology/content/location; ViDoRe tests page relevance and
localisation; OmniDocBench is conditional on its selected research/non-commercial
terms. None supplies gold incident timelines.

Compare original reference text with extracted text under the same downstream
timeline harness to measure ingestion loss. Keep original documents, pages,
crops, OCR derivatives, translated queries and copied reports within parent
families. Audit training overlap: the Docling report uses a large mixed pool
including DocLayNet-derived material and generated/adjudicated labels. Its
converted DocLang evaluation gold differs from original benchmark gold, and two
sets are internal. Vision's published frontier table comparison uses different
sample counts, while some tasks use an LLM judge. Reproduce equal denominators;
do not import those headline scores into the rcagent study.

The laptop sequence measures the lean 500M configuration first, then a justified
2B/visual component. Published weight-file sizes and accelerator throughput are
not resident-memory or consumer-device measurements. Standard CI exercises the
model-free validators; actual optional model runs require a separately admitted
runtime/device receipt and do not become a normal pull-request dependency.

## First bounded execution observation

The [2 December execution follow-up](../../reconciliation/20261202-execution-followup.md)
adds one actual run of the pinned 500M candidate. Verified model/processor bytes,
Python 3.12.16, Transformers 5.23.0 and CPU-only torch 2.14.1+cpu produced 28 tokens
with EOS on one shared invented page. Generation took 4.201 seconds; process peak
RSS was about 3.56 GiB. A separately pinned docling-core 2.109.0 / doclang 0.10.1
deserializer produced the two reference text items in order without XML repair.

This is one visible development page in one authored family on an x86_64 Linux
container, with a warmed file cache and forced coarse one-tile processing. It
does not measure target-laptop or hosted Actions performance. Native PDF extraction
also succeeded on the two-page source, but the paired native/model denominator is
only the first page. DocLang's returned 512 by 512 frame is not an admitted mapping
to the 512 by 384 source image. Exact payload verification and feasible execution
advance DE03 without promoting any candidate or the discovery-only runtime registry.

## Primary sources

- [Docling v2 500M publisher card](https://huggingface.co/ibm-granite/granite-docling-v2-500m)
- [Docling v2 2B publisher card](https://huggingface.co/ibm-granite/granite-docling-v2-2b)
- [Vision 5.0 publisher card](https://huggingface.co/ibm-granite/granite-vision-5.0-4b)
- [Embedding Vision R2 publisher card](https://huggingface.co/ibm-granite/granite-embedding-748m-vision-r2)
- [Docling technical report](https://arxiv.org/html/2611.37727v1)
- [IBM release announcement](https://research.ibm.com/blog/new-granite-models-help-agents-put-enterprise-documents-to-work)

## Paired ingestion pilot — 13 December 2026

The [new document experiment](../../../evaluation/results/document-timeline-pilot-20261213/README.md)
freezes six invented one-page documents and 30 reference slots before the
producer. Original text, native PDFium extraction and pinned 500M DocLang output
remain separate source identities with fresh UTF-8 witnesses. Strict upstream
deserialisation and the reviewed flat-page projection retain the page mapping;
only whitespace is collapsed for paragraph reconstruction.

All three conditions recovered 23 of 23 known slots and abstained on all seven
unknown slots. Both extracted conditions reconstructed all six reference
paragraphs exactly after that declared whitespace operation: zero character
edits over 621 reference characters and zero downstream known-slot loss.
All six model generations reached EOS without truncation. Raw generations,
postprocessing, complete attempt receipts and an independent archived replay are
retained; no output-based prompt or model tuning was performed.

The 500M CPU FP32 runs used a single coarse 512-square tile from each full
1024-square page. Generation took 4.147–10.441 seconds and maximum observed
process RSS was 3,851,603,968 bytes (about 3.59 GiB). Native extraction took
0.021–0.035 seconds inside its producer, with maximum RSS 35,889,152 bytes.
These are single container trials with warm file caches, not laptop or hosted
Actions performance qualification. Six easy pages in one authored style family
do not establish broader geometry, scan, table, handwriting or clinical accuracy.

No residual error on this fixture justifies a 2B, targeted Vision 5.0 or visual
embedding run. Those exact registered candidates remain conditional. The next
useful document experiment needs a separately frozen challenge set with complex
structures and actual residual errors; it should preserve the same original,
native and derived-text downstream denominator.

## Targeted qualification follow-through — 20 December 2026

The [four-variant native/OCR experiment](../../../evaluation/results/document-modalities-20261220/README.md)
provides the first new material extraction residuals in this increment. Two
unchanged repetitions of four PDF variants share one authored content family;
three prose variants have identical rendered PNGs. Native prose and the literal
table preserve all supported downstream observations, while image-only and mixed
pages omit raster content. The fixed existing Tesseract seam recovers more text
but corrupts an actor/timestamp and a table quantity. Across its eight calls,
clock retention is 16/16, quantity retention 14/16 with two introduced values,
and chronology-pair retention 0/8. Supported D1 patient-attribution signatures
do not measure the damaged RN actor; table attribution/polarity denominators
remain zero. These are pipeline/parser-contract observations, not clinical
accuracy or an independent-family population estimate.

Use that frozen challenge to compare the already pinned 500M first. A larger
Docling, layout component or targeted visual model needs a measured residual
after that matched comparison. A visual retriever additionally needs an
admitted query/relevance set and a demonstrated text-retrieval miss; OCR error
alone does not justify it. No pipeline, temporal algorithm, core dependency or
prompt was changed to make these outputs pass.

The [bounded metadata search](../../../evaluation/results/document-qualification-20261220/model-discovery.json)
adds three conditional entries to the existing model register. Exact publisher
cards and file trees were read, but their weights were not acquired or run:

| Candidate and exact revision | Appropriate scope | Admission decision |
| --- | --- | --- |
| microsoft/trocr-small-printed @ 04e994ab854b0089d4929f48c2b4dbe2ce78a340 | Single printed-line OCR; 61,448,832 F32 parameters | Held: pinned card/root files do not supply a weight licence; SROIE fine-tuning is disclosed, so evaluation on SROIE would overlap |
| PaddlePaddle/PP-DocLayout-S @ 8ac289e66575bb9bba6e15c53719d8b15cc9b3b2 | Compact 23-category region detection; 4,804,904-byte inference weights | Conditional: card declares Apache-2.0; exact label mapping, runtime and training overlap remain unqualified |
| PaddlePaddle/PaddleOCR-VL-1.6 @ 806a2faf97cd343d5b5072a34f38bcb8dc3fe2be | Targeted document elements/spotting; 958,588,736 BF16 parameters | Conditional: pinned Apache-2.0 notice; custom code/runtime unreviewed; full-page Paddle workflow differs from the Transformers example |

File-tree Git object IDs are not payload SHA256 values. Weight hashes remain
null until acquisition. The observed newer PaddleOCR-VL-1.8 was not silently
substituted. Existing registered 2B, Vision and visual-retrieval pins stay
unchanged; no new model is qualified.

The [local feasibility receipt](../../../evaluation/results/doclang-tables-20261220/model-runtime-feasibility.json)
records why the additional 500M run cannot start in this workspace under the
unchanged download controls: seven model artifacts require 1,166,725,039 bytes
plus a 4 GiB free-space reserve. Even an empty available tmpfs mount is smaller
than that combined minimum, before installing the optional runtime. Historical
RAM observations and local/native software checks do not qualify a laptop or a
free public CPU runner. The optional hosted composition must retain its own
preflight, fixed attempts, outputs and actual device evidence.

Pinned postprocessing was exercised separately through the unchanged native
DocLang deserializer: [ten table software fixtures](../../../evaluation/results/doclang-tables-20261220/native-runtime/attempt2/README.md),
nine completed exports, one expected malformed-XML failure and all thirty
native/profile ledger slots retained. Profile 1.1 accepts its three declared
plain-table positives and rejects six available unsupported structures. This
checks native export compatibility; it does not substitute for image-to-DocLang
extraction or authentic source-pixel alignment.

### Handwriting evidence and one fixed public CPU follow-up

The [official IAM sample](../../../evaluation/results/document-handwriting-iam-20261220/README.md)
contains eight original line images from eight writers/forms under CC-BY-NC-4.0.
All eight existing-OCR calls executed once; six returned text, two returned none,
and no transcript was exact. Observed edits on completed output are 124/279;
failure-equivalent accounting retains all 368 reference characters separately.
This is a concrete baseline deficiency on visible development data. No clinical
field/chronology score is computed and no general handwriting claim is made.

A [separate exact discovery](../../../evaluation/results/document-qualification-20261220/handwriting-model-discovery.json)
adds `microsoft/trocr-small-handwritten@b4648cfa171985a6745f37ddd637e98c0da958ac`
to the same register. Its card discloses IAM fine-tuning without an exact
line/writer partition. The pinned card/tree lacks a weight-licence grant, so
the 245,933,041-byte weight remains unacquired with a null payload hash.
The candidate stays held; official IAM split disjointness is insufficient to
declare it pretrained-clean.

The [fixed public CPU composition](../../../evaluation/results/document-modalities-docling-20261220/README.md)
has independent pre-execution acceptance, 54 passing composition/probe tests,
98.42% combined source coverage and a frozen eight-inference/eight-post grid.
It reuses the original 500M allowlist, runtime locks and producers. It was
published at `2271b4b21577985b4180c0a30b0ea6a877a529ee` and triggered once
on PR #294. [Run 50628358310](https://github.com/edithatogo/rcagent/actions/runs/50628358310)
was queued with no assigned runner/steps/artifacts at the recorded observation.
A trigger, prepared command or queued job is not a model call or qualified
runtime. The new increment has sixteen observed Tesseract calls; seven older
Docling calls remain historical, with no new Docling execution observed yet.
