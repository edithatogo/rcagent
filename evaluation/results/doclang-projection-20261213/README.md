# Archived DocLang projection, 13 December 2026

The new `tools.doclang_projection.project_doclang_page` adapter projects the
unchanged 2 December synthetic export into a declared original page frame. This
is a checked conversion of supplied coordinates and text. It does not execute
a model, decode the page image or verify the earlier preprocessing operation.

The literal fixture was frozen in local commit
`cc676f31107ec2db6808410e05774052bbca6193` before implementation. Its separately
held profile fingerprint is
`sha256:c9a8039488fc13be98faadd19bca6021a260a3c55e9c9a852f408dcb610d524d`.
The actual replay is retained in [result.json](result.json); it matches all four
literal expectations: text, boxes, order and UTF-8 spans. The reference remains
visible development material, not a sealed or independent accuracy benchmark.

## Supported mapping

The admitted schema is a flat, text-only, single-page DoclingDocument 1.12.0.
The caller declares full-page resize without crop, padding or rotation, a 512
DocLang grid and the original 512 by 384 pixel frame. The adapter verifies exact
PDF, PNG and export hashes against that separately bound profile. Duplicate JSON
keys, nonfinite numbers, unsupported structures/transforms and inconsistent
positional references are rejected.

| Raw DocLang box | Projected page box | Fresh UTF-8 byte span |
| --- | --- | --- |
| `[38, 60, 77, 79]` | `[38, 45, 77, 60]` | `[0, 9]` |
| `[38, 168, 122, 188]` | `[38, 126, 122, 141]` | `[10, 28]` |

Each coordinate is scaled by its axis dimension divided by 512. Exact rational
arithmetic rounds the upper/left edge down and lower/right edge up. This encloses
the supplied quantised box; it cannot recover the original glyph boundary or
undo upstream quantisation/clamping. The original raw boxes remain in the receipt.

Text-array identities must match their actual JSON-pointer positions. Body
pointers determine the output order. Reordering the raw array without rewriting
references fails; a correctly reindexed array with rewritten references preserves
semantics. Derived text joins these items with a line feed and receives fresh
`utf8-byte` spans. Existing document-grounding checks bind those spans to the
supplied bytes. Neither mapping integrity nor exact text on this invented page
establishes general transcription, layout or clinical accuracy.

## Upstream contract and reproduction

[source-review.json](source-review.json) identifies the reviewed Transformers
5.23.0 processor and Docling Core 2.109.0 serializer, deserializer and positional
reference implementations. These sources support the interpretation used here;
the adapter still treats frame dimensions and preprocessing as declarations.

From the locked repository validation environment:

```sh
uv run --no-sync python evaluation/results/doclang-projection-20261213/replay.py
uv run --no-sync pytest -q tests/test_doclang_projection.py
```

The first command prints a newly timestamped replay receipt. Preserve it under
a new path when needed. It does not replace any historical observation. The
67 focused tests include coordinate, pointer, witness, JSON and UTF-8 failures.
No new inference, hardware measurement, clinical case or qualification is claimed.
