# CTG PDF-to-waveform lineage continuation — 6 December 2026

Refs [#125](https://github.com/edithatogo/rcagent/issues/125), [#230](https://github.com/edithatogo/rcagent/pull/230), [#245](https://github.com/edithatogo/rcagent/pull/245), and [#246](https://github.com/edithatogo/rcagent/pull/246).
Track 12 owns scientific qualification, Track 13 engineering assurance, Track
14 prospective downstream use. Keep the existing Track 19 native document
programme and the research-schema mapping separate. This is a dependent
draft at parent `897cceb72a4c76ac4ace502627e747bda32dc52d`, not a received or qualified release.

## Contract

The new `ctg-pdf-lineage-0.1-draft` record binds the original frozen PDF,
the exact PDF page receipt file and logical digest, the rendered PNG, the
exact CTG receipt file and logical digest, the caller-declared calibration
digest when available, and actual matching overlay bytes when applicable.
The two existing receipt contracts and their source identities are
unchanged. The original PDF and page receipt bytes remain caller-retained
evidence; the producer returns the exact child receipt bytes, optional
overlay and a separate lineage receipt with a self-excluding fingerprint.

The wrapper verifies the frozen page binding before passing explicit
page-bound calibration unchanged to the existing PNG digitiser. No native
PDF parsing occurs in the wrapper. A different PNG compression must not
inherit the old calibration or CTG receipt identity even if decoded pixels
match. No automatic physical scale or clock inference, OCR, annotation
transfer, clinical model inference or timeline admission is performed.
Missing, out-of-page or insufficient-confidence calibration yields a linked
negative child, not a fabricated waveform. Invalid page bindings raise
before extraction; no new lineage receipt is produced for those invalid
parent inputs. The separate builder replays the two supplied receipts and
actual bytes, including the existing compatibility reader's bounded
technical validation and governance checks. It does not authenticate a
historical execution or verify rendering/extraction fidelity independently.
Clinical interpretation, timeline admission, native-runtime qualification and
execution authentication remain disabled or false.

## Local evidence

Reconstructed exact parent module, contracts, clock, raster and compatibility
reader blobs, with the retained frozen PDF bundle's 14 manifest entries
verified. The new test file first failed collection because the implementation
was absent. After implementation, adversarial immutable-input checks and final
format adjustments, 24 focused lineage tests passed; combined with the 18
raster and 29 runtime tests, 71 passed. Branch-enabled module coverage in the
focused run: renderer 99%, lineage 95%, combined 98% (rounded). The last
format-only adjustment was followed by a successful 24-test replay.
These are not full-repository coverage results. Local source blob
`d2bf9924ed5bf718bd612d7f45f5e6c4b7f7ae56`, test blob
`5daeb257bd6e3b69cba99a9f9d6359c1394539fe`.

Actual local Python 3.13.5 / Pillow 12.3.0 / PDFium 149.0.7825.0 execution,
not the locked hosted environment, separately replayed both exact admitted
PDFs at compression 1 and 6, then called the real PNG digitiser with explicit
synthetic calibration. Four accepted-synthetic child receipts had the
following observed sample denominators and unavailable states per encoding:

| Frozen source | FHR samples | FHR missing / ambiguous | TOCO samples | TOCO missing / ambiguous |
| --- | ---: | ---: | ---: | ---: |
| Vector | 361 | 0 / 0 | 361 | 0 / 0 |
| Embedded raster | 481 | 0 / 4 | 481 | 0 / 1 |

The embedded test explicitly declared the saved synthetic geometry for each
page identity, with a new synthetic evidence reference; this is not a general
calibration transfer or an independent measurement of accuracy. Observed
lineage fingerprints in the local run, for exact input receipt bytes:

- Vector, compression 1: `sha256:dd552eef823f9fc39ecc0d11610581b3662c253b090ff3f4fa1a6e8750405cca`.
- Vector, compression 6: `sha256:8b039c9615e8f25dd74b390b614ec80b7eefc3bb54b2fe32953419484d3ba4e0`.
- Embedded, compression 1: `sha256:91248ed0bcc3427beff7aeb5937d16d330a8693e294019728777a24061cb3e88`.
- Embedded, compression 6: `sha256:0d1bd1117f301c90d5fac6be03e613cf76fb0aa8ed5cf08608059f6f4e94989a`.

These local observations are not frozen cross-platform output expectations.
No child binary, real record or new native dependency was published. The
original saved source and prior receipts are unchanged. A complete locked
suite, pinned typing and lint, native pre-push scanner, hosted patch coverage
and independent review are still required. Shared offline-security runner
and supported native-runtime qualification remain external holds. Reconcile
receiving checks before merging in dependency order.

## Receiving parent typing correction — 6 December 2026

The original #247 head `402b4423620e62d4db60005f70d52cceb6f29520` received the
[Quality run](https://github.com/edithatogo/rcagent/actions/runs/47608376078).
All four platform jobs failed before pytest on the same eight
basedpyright diagnostics in the inherited runtime fault tests as
#246. Ruff, formatting and ty passed; privacy passed. The complete
matrix coverage job was skipped. Preserve that failed validation.

Receive the exact #246 correction `46fb63c80e9501bf873f94e1b8d185469035ca69` in a
two-parent merge without rewriting history. Parent changes are confined
to the runtime test double and its reconciliation record; no overlap
with the original lineage changes. All 71 local focused cases passed
after this correction (99% renderer, 95% lineage, 98% combined
branch-enabled coverage, rounded). No lineage producer, test, fixture,
receipt schema, native profile or policy/coverage setting is changed.
The full locked matrix and independent review remain outstanding for
the receiving revision; offline security remains held. The synthetic
only, no-clinical-interpretation and blocked timeline-admission
boundaries remain unchanged.
