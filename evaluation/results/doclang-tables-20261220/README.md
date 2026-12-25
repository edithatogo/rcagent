# Bounded literal DocLang table projection

This increment adds an explicit opt-in table contract at the existing
`project_doclang_page` seam. It does not parse DocLang, invoke Docling or run a
model. The maintained, pinned upstream deserializer remains responsible for
turning DocLang into its document export.

## Admission and preserved behaviour

Profile `doclang-projection-profile-1.0` retains its flat-text behaviour, result
keys and unsupported-table state. Profile `doclang-projection-profile-1.1`
admits single-page plain-text tables alongside the existing flat text items.
The export must still use `DoclingDocument` schema version `1.12.0`, one
512-square top-left grid and the declared full-page resize without crops,
rotation or padding. Source document, page and export bytes remain separately
bound, and body pointers continue to define document order.

Each table requires one page-1 provenance box, a zero character span and no
captions, footnotes, references, annotations or child items. Table orientation
must be `rot_0`. Rich cells, nested tables, figures, generated descriptions,
fillable form cells and all other previously unsupported structures reject.
Rejection is a caller-visible failed attempt, not permission to drop that page
from a comparison.

Plain cell extents are half-open and must agree with the stated row and column
spans. Every logical grid position must be occupied exactly once, with no
overlaps or missing entries. The supplied computed grid must agree with those
raw cells. This matters because the upstream grid implementation fills gaps and
lets later cells replace earlier overlapping cells. The adapter never adopts
those repairs as reference evidence.

A table has at most 64 logical slots, and a page has at most 64 physical table
cells in total, in addition to the existing export, text, block and byte caps.
A table must contain at least one nonempty literal cell. Empty cells within an
otherwise nonempty table remain explicit, including zero-length text intervals.

## Projection and geometry

The derivative emits each physical cell once at its logical origin, ordered by
row and column. ASCII tabs separate grid columns and newlines separate rows.
Spanned continuation positions contribute separators but never duplicate cell
text. These separators are a declared derived-text convention. Embedded
whitespace, Unicode, numbers, units, dates and negation are retained without
normalisation.

The receipt contains a separate table inventory with logical extents, header
flags, original JSON cell references, grid-slot counts and fresh UTF-8 byte
intervals into the complete derivative. Mixed text/table body order is retained.
The grounding core binds the entire table text to its declared table rectangle.
A cell has a projected rectangle only when its own upstream cell box was
supplied; otherwise both cell coordinate fields remain null. A table rectangle
is never presented as a precise cell rectangle.

All existing non-attestation flags remain false. Coordinate arithmetic and
consistent byte bindings do not establish rendering, source dimensions,
transcription, semantic alignment, chronological order or clinical meaning.
The new table receipt also reports that cell geometry has not been verified.

## Evidence and reproducibility

[Source review](source-review.json) identifies the immutable upstream revision,
the observed Git blob identities, authored test inputs and retained setup
failures. The source contract is pinned to
[docling-core 2.109.0](https://github.com/docling-project/docling-core/tree/b33fc1ff4fed61061c09c2fd84e9b6e304d363d3).
Its [table model](https://github.com/docling-project/docling-core/blob/b33fc1ff4fed61061c09c2fd84e9b6e304d363d3/docling_core/types/doc/items/table/table_data.py)
and [deserializer](https://github.com/docling-project/docling-core/blob/b33fc1ff4fed61061c09c2fd84e9b6e304d363d3/docling_core/transforms/deserializer/doclang.py)
remain authoritative for the upstream representation.

Run the new tests together with the unchanged flat projection and document
grounding regressions using the repository's locked environment:

```sh
.venv/bin/python -m pytest -q tests/test_doclang_table_projection.py \
  tests/test_doclang_projection.py tests/test_document_grounding.py
```

The first test snapshot is retained separately from the implementation. Actual
red/green results, strict checks, runtime observations and independent acceptance
belong to their executed receipts. The authored byte witnesses in unit tests do
not claim an authentic document raster, OCR result or native parser execution.
A separate actual pinned-deserializer observation is needed before runtime
compatibility can be claimed. This increment alone does not complete DE03–DE06,
qualify public datasets, support handwriting or establish laptop/CPU-runner
performance.
