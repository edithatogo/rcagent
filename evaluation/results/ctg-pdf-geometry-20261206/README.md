# Synthetic CTG PDF geometry experiment — 6 December 2026

This is a research-only experiment on one generated four-page document with
five colour landmarks per page. It does not qualify arbitrary PDF support,
physical CTG calibration, clinical interpretation, or timeline admission.
Refs [#125](https://github.com/edithatogo/rcagent/issues/125),
[#230](https://github.com/edithatogo/rcagent/pull/230),
[#246](https://github.com/edithatogo/rcagent/pull/246),
[#247](https://github.com/edithatogo/rcagent/pull/247).

Run `python -m pytest -q test_probe.py`, then `python probe.py` from this
directory in a separately provisioned native environment. The observed
runtime is Python 3.13.5, Linux x86-64, pypdfium2 5.8.0, PDFium 149.0.7825.0,
and Pillow 12.3.0. Installed version observations are not a supported
or hash-locked native runtime.

The source recipe generates the entire PDF from literal media/crop boxes,
intrinsic rotations, and colour landmarks. The candidate affine transform
uses the sum of intrinsic and additional clockwise rotation, top-left
pixel edges, separate rounded raster dimensions, and post-rotation crop
edges rounded upwards. Its predicted landmark bounding boxes are compared
with solid RGB bounds from actual PDFium output. The fixture construction
and expected landmark positions use the same authored page specifications;
this is a visible development experiment, not independent generalisation.

The 96 combinations comprise four pages, four additional rotations,
three scales (1, 1.25 and 2), and two crop settings. All dimensions and
480 landmark visibility/bounds checks matched within the declared one-pixel
edge tolerance (numerical epsilon 0.000001). Of 480 landmarks, 456 were
visible and 24 fully clipped. Integer-scale visible bounds were exact;
fractional-scale maximum edge error was 0.9626168224299079 px.
The focused tests first failed collection with the absent implementation,
then all 17 passed. The actual script generated a separate 96-attempt
receipt. See [summary.json](./summary.json).

The complete owner-delivered bundle `ctg_pdf_geometry_bundle.zip`
(SHA-256 `a5493b377f1fe9350be1e73aeb9b98ea5ab0ce3b7db63389b7e3cf36e3bb8965`)
contains the full detailed receipt, generated PDF, four representative
PNG witnesses, exact scripts, summary and manifest. All ten manifest
entries were verified; the archive was checked. The full detailed receipt
file and logical fingerprints are in the summary. The four witnesses
are scale-1 pages without additional rotation or crop. Other rendered
page bytes were not archived; their identities are retained in the receipt.
The executable source and compact summary are retained here without
duplicating the binary inputs or full receipt.

No arbitrary PDF can be submitted to this experiment. The existing frozen
renderer and lineage contracts remain unchanged. This script is research
evidence outside the normal production lint/test scope; its focused results
do not constitute a full repository or independent-panel pass.
