# Document evidence specification

## Fit and gap

Original documents remain the record of source material. Docling and maintained
OCR/conversion libraries remain optional acquisition adapters. Existing D0 checks
derived UTF-8 spans; D5 compares representations from declared origins. The small
remaining gap is a checked connection between supplied original/page byte
witnesses and derived-text spans with explicit coordinate claims. See the
[integration map](../../integration-map.json); no new parser/runtime is required.

## First public seam

`inspect_document_grounding(document_bytes, page_bytes, case)` is a bounded,
synthetic-only validator. It reuses D0 and canonical fingerprints. Original
bytes, each page artefact and derived text have separate identities. Pages use
unique IDs, one-based numbering, declared dimensions and top-left integer pixel
boxes. Blocks have unique IDs, page links and exact D0 UTF-8 evidence spans.
Check witness membership, digests, bounds and limits before returning a stable
receipt. Reject unsupported crop/rotation/affine coordinate conventions.

A successful receipt establishes byte identity and structural consistency only.
It does not establish actual image dimensions, rendering fidelity, transcription,
box-to-content alignment, reading-order correctness, model execution or clinical
meaning. A quote from derivative text remains a derivative quote. Extraction
metadata must never become event time or recipient availability. Existing D0–D5
schemas and the prior Docling negative results remain unchanged.

## Model and data phases

[Granite document candidates](../../research/cognitive-autopsy/document-models.md)
separate page conversion, table/chart enrichment and visual retrieval. Freeze
model/processor/runtime/quantisation and device receipts before execution.
DocLang's normalised grid needs an explicit reviewed conversion before it can
produce the first seam's pixel coordinates. Generated descriptions and visual
interpretations must remain distinguishable from literal transcription.

Use the existing dataset register for DocLayNet, PubTables, ViDoRe and conditional
OmniDocBench candidates. Audit parent-document splits, rights and model-training
overlap. Measure transcription, layout, table text/structure, reading order and
retrieval separately; then measure downstream timeline loss against reference
text. No candidate or corpus is admitted by this specification.

## Acceptance and replacement

Literal invented fixtures, source/page/text tampering, Unicode alignment,
coordinate rejection, duplicate/orphan identities, size limits, permutation
stability and non-mutation tests must discriminate. Require agent review and
unchanged full repository gates. Keep the adapter dependency-free; replace it
when an upstream contract provides equivalent source/derivative safeguards.
