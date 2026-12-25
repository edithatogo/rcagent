# Four synthetic document variants: native PDFium and existing OCR

This is a bounded Track 19 DE03/DE06 measurement increment, not completion of DE03–DE06 or clinical/document-family qualification. It contains four authored PDF variants from **one content family**, two unchanged process repetitions, eight native extraction calls, and eight calls to the installed pretrained English Tesseract recognizer. There are **zero new Docling or VLM calls in this directory**.

The corrected frozen run completed and scored all 16 attempts. Native extraction preserved the native prose and literal table, returned empty text for the image-only PDF, and omitted the raster clauses in the mixed page. The existing fixed OCR seam recovered more visible text but introduced small errors that lost all eight reference chronology pairs across the repeated attempts. This supports keeping native text where it meets the task, and measuring downstream consequences separately from transcription totals.

## What was frozen and what actually ran

The original `plan.json` and `protocol.json` were published before any extraction. Admission rejected a zero-byte retained stderr receipt in the direct artifact list: existing `document_run` requires positive artifact sizes. **No producer or recognizer was invoked under that plan.** Its 16 unattempted slots, failed start, exact original driver/test sources, and error are retained in `preflight-rejection.json`, `observed/execution-started.json`, and `preflight-rejected/`.

The correction kept the existing gate and all source documents, references, runtime, OCR configuration, and evaluator unchanged. `plan-v2.json` uses 53 nonempty execution artifacts; `protocol-v2.json` retains all 54 identities, including the empty receipt, checked before and after execution. The corrected plan passed the existing validator and was published before the first native/OCR invocation. Both frozen plans remain separate; the earlier rejected slots are not erased or counted as observed extraction calls.

| Item | Immutable Git blob |
| --- | --- |
| Initial rejected plan | `8c94fcfefdbf73d90398750de470e8ec5bc318cc` |
| Initial protocol | `24b49daeb804ad2093cfe08608ee162d6628b1cc` |
| Corrected plan | `30dc27457a8fbe357159b185629789d482609082` |
| Corrected protocol | `d9a9fa43069099d6dd3816a5b3dedc2ad8e9ed58` |
| Executed driver | `c35f5c40fe6763d449ed5e96b643cb2084eb80af` |
| Existing-seam OCR wrapper | `7bea7cc440da95c629532edf5a9aff82304d75e2` |
| Final six boundary tests | `626abf5314165c489300cb36db18b3a9dc5454dd` |
| Unchanged loss evaluator | `3ced03637de9e5fdf7f7da1e77e68341f03f31b5` |
| Observed summary | `8d4bd0fbd4b12884a817cdd3fd45feba36cb3cb1` |

Corrected plan fingerprint: `sha256:8204dba987dd0557a019c4461edb46f0eb79cbc2686f01867fa780b6ff9095f0`.

The actual run has 16 captured producer completions, no timeouts/output-limit failures, no missing scoring rows, and unchanged frozen identities after execution and scoring. An empty native transcript is a completed extraction with information loss, not a dropped case. All outputs, stderr/stdout capture, per-attempt starts/results, receipts, and comparisons remain in `observed-v2/`.

## One family, four variants

The source author reused the retained pilot `make_pdf` function and installed PDFium/Pillow. No document parser was added. All canvases are 512 × 512; page renders are RGB 1024 × 1024 with scale 2, no page rotation/crop.

- **Native prose:** four complete clauses about invented Patients A/B and two RN events.
- **Image-only:** the native page raster embedded in a PDF without native text. This is a synthetic raster-in-PDF, not an observed physical scan.
- **Mixed page:** the first two clauses remain native text; the last two event clauses are a retained crop embedded at the declared PDF box.
- **Literal table:** three rows and five columns, with literal cells and authoring positions retained, followed by the same two event clauses.

The three prose variants render to **identical PNG bytes**. The table reuses their facts. These are four document variants and two process repetitions, **not four independent clinical/document samples or eight independent observations**. Every within-variant raw output hash matched between repeats.

`fixtures/reference.json` binds exact UTF-8 reference fields, literal table rows/cells, drawing anchors, and reference scope. Its SHA256 is `9d53351235c08bfbb10248917eeb4b10b4c3ab955a4aded0a86062889ffa3b3e`. `fixtures/authoring.json` binds original PDF/page bytes, the mixed crop, parent image, embed box, render transform, and authoring runtime. No source/reference or configuration was adjusted after seeing extraction output.

## Raw fidelity and downstream loss are separate

D1/D2 receive the exact completed producer bytes, including native CRLF line endings. The second, explicitly labelled fidelity view uses only the retained pilot whitespace-collapse function. It is never fed into D1/D2. Levenshtein edits are code-point edits, not a clinical severity measure.

Across eight attempts per method, each with complete denominators:

| Measure | Native PDFium | Existing Tesseract baseline |
| --- | ---: | ---: |
| Completed producer calls | 8/8 | 8/8 |
| Raw byte-exact transcripts | 0/8 | 0/8 |
| Whitespace-view exact transcripts | 4/8 | 0/8 |
| Raw code-point edits / reference characters | 634/1,586 | 48/1,586 |
| Whitespace-view code-point edits / reference characters | 594/1,586 | 24/1,586 |
| D1 dates retained | 20/32 | 26/32 |
| D1 clocks retained | 8/16 | 16/16 |
| D1 quantities retained | 12/16 | 14/16 |
| Introduced D1 quantities | 0 | 2 |
| D1 units retained | 12/16 | 16/16 |
| Supported D1 polarity signatures retained | 12/18 | 18/18 |
| Supported D1 attribution signatures retained | 16/24 | 24/24 |
| Full D1 observations retained | 40/64 | 56/64 |
| D1 contexts retained | 20/32 | 24/32 |
| D2 chronology pairs retained | 4/8 | 0/8 |
| Reading order true / false / unavailable | 4 / 0 / 4 | 0 / 0 / 8 |

The whole native prose and table differ from reference formatting but preserve all supported downstream observations in both repeats. The image-only PDF yields an empty native transcript. The mixed PDF preserves the two patient clauses and loses the two raster event clauses; its quantity/unit retention therefore does not imply full-page recovery.

OCR makes three non-whitespace transcription edits per rendered variant. In the prose it emits `IRN A]` and `[IRN A]` in place of the expected RN actor spelling/brackets, and inserts a space inside one ISO timestamp. D1 still retains the two clock observations, but one date observation is no longer recognised and the supported D2 event-pair comparison fails. This is an extraction-induced input change interacting with unchanged parser contracts, not a new temporal algorithm comparison.

In the table OCR emits `2 9g` where the literal row has `2 g`. The unchanged D1 extractor then emits the quantity `9g`, normalised as value 9 and unit g, instead of value 2 and unit g. Unit totals alone therefore miss the wrong-value error. Native whole-row text containment is 3/3 in each repeat; OCR is 2/3. This declared whitespace-view row check is literal row-text evidence, **not inferred cell structure or verified glyph alignment**.

The table has **zero supported reference polarity and attribution signatures** under the unchanged D1 contract, despite its visible patient names and negative assertion. Those retention fractions stay null. The apparently complete OCR attribution figure concerns the supported patient-prose signatures; it does not measure or excuse the corrupted RN event actor. Reference D2 itself abstains on the patient/table clauses and recognises only the two supported event clauses. All reference/derived observations, reasons, segment abstentions, chronology statuses, and source byte witnesses are retained per attempt.

These counts are parser retention on a visible authored family. They do not establish clinical accuracy, general negation handling, general attribution, or unseen-document performance.

## Runtime, pretrained recognizer and rights

The existing native producer is `document-timeline-pilot-20261213/produce.py native`. The OCR wrapper invokes only `adapters.blood_gas_evidence.imaging.extract_image`, unchanged:

- preprocessing `thermal-local-mean-1.0`;
- engine arguments `--oem 1 --psm 6 -l eng`;
- existing 30-second OCR subprocess limit, with a 30-second outer attempt limit;
- no reference passed to either producer;
- no new install, model architecture, inference service, or parser.

Local runtime: Python 3.12.16, pypdfium2 5.13.0/PDFium 153.0.7999.0, Pillow 13.0.0, Tesseract 5.5.0, Linux x86-64/glibc 2.41. Exact installed wheel RECORD verification, Python binary identity, executable/traineddata/config/shared-library inventory, version stdout, and system-package-query failure are retained in `runtime/`.

| OCR artifact | Bytes | SHA256 |
| --- | ---: | --- |
| Installed Tesseract executable | 51,536 | `74b76a5b994adcc18be362bf64ed5118082b2401d5d9a35242e92fc4c62e2b4b` |
| Installed eng.traineddata | 4,113,088 | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |
| TSV configuration | 22 | `59d079bb75d8b3d7c839a3564580cb559e362c93a9d70f234e421c0c3e767e04` |

The local Tesseract and English traineddata copyright files and full Apache-2.0 text are retained byte-for-byte. The English notice identifies tessdata_fast. No immutable upstream traineddata commit correspondence or training membership was established: the installed artifact SHA256 is the exact identity, and upstream revision remains null. The unsuccessful dpkg query is preserved; no Debian package version is guessed. This is use of an existing pretrained recognizer, with eight observed recognition calls, not a zero-model-call experiment.

## Timing and memory: exact boundaries and reporting erratum

**Erratum to frozen string labels:** the summary's `throughput_scope` says startup is included, and the OCR receipt's `wall_scope` says whole producer/imports. Those descriptions are too broad. The raw fields and frozen source remain unchanged. In both producers, `wall_seconds` starts **inside main after argument parsing and output-directory creation**. It excludes Python process startup and top-level imports. It includes work/imports performed after that timer starts; the OCR producer also includes runtime artifact verification. It stops before final receipt serialization/printing. These are in-main producer timings, not full end-to-end process latency.

The separately recorded `existing_extract_image_call_seconds` encloses the existing OCR call, including image preparation and its version/recognition subprocess work. It excludes preceding wrapper validation/imports. The full batch timer includes the 16-call orchestration and artifact checks, but is not an arm-specific throughput estimate.

| Measurement | Native PDFium | Existing OCR |
| --- | ---: | ---: |
| In-main producer wall median | 0.0381 s | 0.7046 s |
| In-main producer wall range | 0.0235–0.1106 s | 0.6046–0.7927 s |
| Sum over eight producer wall times | 0.3875 s | 5.6787 s |
| Completed calls / summed producer seconds | 20.6470 | 1.4088 |
| Existing OCR-call median / range | unavailable | 0.5659 s / 0.4731–0.6406 s |
| Observed producer self peak RSS | 54,710,272 bytes each | 54,710,272 bytes each |
| Observed child peak RSS | not measured by existing producer | 43,884,544–44,138,496 bytes |

The native rate counts empty and incomplete-content completions; it is not a rate of fully recovered pages. No start-up latency, success-only denominator correction, first-run deletion, or independent-family confidence interval is inferred. Repeated identical rasters and one shared container limit these small-sample timing figures. All per-call values are retained.

Self and child RSS are separate process high-water observations and **must not be added**. Their maxima need not occur concurrently. The identical producer self-RSS values do not establish equal incremental extraction memory. Wrapper validation/setup and process high-water history can affect them. The OCR child maximum includes the version probe and recognizer children. The existing native producer does not report child RSS; it remains null.

The full 16-attempt batch took 8.4233 seconds. New downstream scoring took 0.4088 seconds overall, of which 0.0539 seconds was the 16 unchanged comparison calls; scoring process peak self RSS was 56,274,944 bytes. These are distinct from extraction measurements.

No named laptop, GitHub Actions hardware configuration, global memory limit, process containment, authenticated loaded-code execution, or clinical runtime is qualified by this local run. The existing ledger's non-attestation flags remain false.

## Provenance and retained limits

Every PDF, rendered page, mixed-source crop, raw native/OCR transcript, processed PNG, raw TSV, OCR line/confidence/rectangle record, producer receipt, ledger entry, and downstream comparison is indexed without normalising bytes. OCR rectangles refer to the **processed image, top-left pixel frame**. Source/processed dimensions and deskew angle are retained; the observed angle is 0 degrees. Source authoring/crop/embed transforms are declared, but exact inverse glyph alignment is unproven.

Six synthetic harness tests retain their initial RED states and final GREEN result, including grid completeness, failed/truncated/missing/empty handling, missing-scoring denominator preservation, and the zero-byte artifact admission correction. These tests are separate from the empirical page attempts.

No private clinical input was used or uploaded. Handwriting, real degraded scans, photographs, ambiguous general layouts, held-out families, training/evaluation separation for learned OCR weights, and clinical-information validity remain unqualified. This directory neither changes Track 20 temporal comparisons nor answers Track 12 research questions. It supplies reproducible failures and bounded measurements for Track 19, with independent repository-agent review recorded separately.
