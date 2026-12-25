# IAM handwriting: bounded public research measurement

**Observed result:** all eight fixed recognizer attempts ran; six produced usable text, two produced none, and zero of eight transcripts were exact. The six scored outputs had 124 raw character edits over 279 reference characters (44.44%). Retaining the two failed lines under the frozen full-reference-length penalty gives 213 edits or failure-equivalent edits over all 368 reference characters (57.88%). This is a retained negative result for the existing fixed baseline.

This receipt concerns eight original IAM 3.0 handwritten lines under CC BY-NC 4.0, with one fixed existing OCR attempt per line. It is a character-fidelity measurement on nonclinical public text. It does not invoke the synthetic-only clinical-information-loss evaluator or qualify general handwriting support.

## Source admission and rights

The source is the author-authorised migration at [Zenodo record 19003721](https://zenodo.org/records/19003721), retained record revision 4. The original database authors are Urs-Viktor Marti and Horst Bunke, University of Bern. The publisher requests the 2002 IAM database paper, DOI [10.1007/s100320200071](https://doi.org/10.1007/s100320200071). The record was migrated in September 2026; this is distinct from the underlying database publication date.

The exact successful HTTP 200 source metadata, request/response metadata and source digests are retained. The independent reviewer could not retrieve the live official API (HTTP 403) and did not bypass that restriction. Their audit independently verified retained bytes, annotation parsing, splits and selected images, but did not repeat the full archive download.

Read `DATA-LICENSE-NOTICE.md` and the exact retrieved `sources/CC-BY-NC-4.0-legalcode.txt`. The NC licence applies to selected original images, source annotations, transcription fields and derived OCR images/text/TSV/line records in both observation namespaces. Repository code licensing is separate. Admission is only for this bounded noncommercial research; it does not approve commercial use, training, product integration or unrestricted corpus redistribution.

The pinned Hugging Face mirror `Teklia/IAM-line@fbdad97500ce54635c0d1ba306bf535cb40656cf` is retained as an exclusion receipt. Its MIT metadata and resized images were not used as authority for original IAM image or transcription rights.

## Immutable acquisition

| Source | Bytes | Publisher MD5 | Local SHA256 |
| --- | ---: | --- | --- |
| Official split ZIP | 23,417 | `4803883ed7f52be3c9fa759f538baa94` | `2c8b868d1b496fdae2358134c6be9e04b21f756d714d7209890ca90e762dfdc3` |
| Official ASCII TAR | 7,802,880 | `67eb823a5204e5924481e15089adbbdd` | `4366cb72830097d777fed90fa4d0fb73b90608684a7ca629dfc28b8229fd7855` |
| Official line-image TAR | 683,448,320 | `c17111f4c5b685958a1d02e372b377b5` | `c4851f568bafcc95817a82da575046d58ce0eeb3e961d4507460ff7eb57a2348` |

The line archive was streamed once, including terminal bytes, and its complete publisher MD5 verified before admission. All 14,969 TAR members were inspected; 13,353 were regular PNG members. Only the eight frozen images were retained and decoded. Their original PNG byte hashes, archive-member names, TAR offsets, actual dimensions and grayscale mode are in `line-acquisition.json`. The archive itself is not redistributed. Acquisition took 470.718337 seconds and reported peak self RSS 40,869,888 bytes; those are acquisition costs, not OCR or scoring costs.

The full ASCII archive and complete line annotation file were retained task-locally for audit. This directory retains the selected raw annotation rows, format header, full form/writer metadata and all task split files, with source digests and offsets.

## Selection, grouping and overlap

The selection rule was frozen before recognition: first eight sorted writer IDs in the official test split, then the first lexicographically sorted eligible line per writer. Eligibility required a nonempty reference of at most 4,096 code points, declared dimensions at most 4,096 per axis and at most four million pixels. No selected line was replaced after seeing output.

| Official split | Lines | Forms | Writers |
| --- | ---: | ---: | ---: |
| Train | 6,161 | 747 | 283 |
| Validation 1 | 900 | 105 | 46 |
| Validation 2 | 940 | 115 | 43 |
| Test | 1,861 | 232 | 128 |

Every one of the six split pairs had zero shared exact line IDs, form IDs, writer IDs or full line transcription texts. The full source contains 13,353 lines, 1,539 forms and 657 writers; the official task covers 9,862 lines, 1,199 forms and 500 writers. The remaining 3,491 lines, 340 forms and 157 writers are explicitly outside those task splits.

There are eight selected lines, eight actual writer IDs and eight actual form IDs. All belong to the `m01` source prefix. This deterministic small sample does not represent the complete corpus or eight independent clinical/document populations. Exact whole-line text nonoverlap also does not rule out shared longer passages with different line breaks. The installed recognizer's training membership is unknown; the official split audit is not a pretrained-cleanliness claim.

The reference convention replaces each publisher `|` word delimiter with one ASCII space. No other punctuation, case, whitespace or transcript repair is applied. The selected `m01-060-00` row has publisher word-segmentation flag `err`; it remains in the denominator. The source format says this flag concerns word segmentation rather than whole-line transcription/extraction.

## Frozen runtime and execution method

The experiment calls the unchanged retained `document-modalities-20261220/ocr_produce.py` wrapper, whose SHA256 is `fa0cd291a2df3a293adf44d9849a181b1680e816a2166107f655fba817025c6a`. It calls the existing `adapters.blood_gas_evidence.imaging.extract_image` seam with fixed thermal-local-mean-1.0 preprocessing and Tesseract `--oem 1 --psm 6 -l eng`. This is the same experimental existing baseline; no recognizer architecture, package, model download or inference pipeline was added.

| Runtime identity | SHA256 |
| --- | --- |
| Tesseract 5.5.0 executable | `74b76a5b994adcc18be362bf64ed5118082b2401d5d9a35242e92fc4c62e2b4b` |
| Installed English traineddata, 4,113,088 bytes | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |
| TSV config | `59d079bb75d8b3d7c839a3564580cb559e362c93a9d70f234e421c0c3e767e04` |
| Retained runtime identity JSON | `6cb044b4bf393c97fcb96b77b5a63b7271a86947178571b8071542f8ac871462` |

Local Tesseract, English traineddata and Apache-2.0 copyright/licence texts are retained under the prior modality runtime receipt. The artifact hash identifies the recognizer; no unproven upstream traineddata Git revision is guessed. The runtime receipt binds Python, installed dependency identities, executable/library files and package RECORD checks. Sixty Tesseract artifacts were reverified before this plan was frozen.

Public handwriting uses the existing general `tools.server_process.capture_child` primitive, not the generated-synthetic-only `document_run` gate. There is a 30-second direct-child capture limit and a 262,144-byte stdout/stderr cap per slot. The producer receives source image and runtime identities only, never the reference. Raw text, original PNG, processed PNG, raw TSV, line/word records, declared preprocessing and deskew geometry, capture records and producer receipts are retained.

Word/line rectangles are in the processed top-left pixel frame. Original and processed dimensions and declared deskew angle remain explicit. Publisher line bounding boxes refer to the parent form, whose image pixels were not acquired. Matching declared line dimensions does not verify an inverse pixel or glyph mapping to the parent form. No exact alignment is claimed.

The character metric reuses the retained pilot's code-point Levenshtein distance and output-hash checks. Raw UTF-8 reference/output bytes remain unchanged. A failed, missing, truncated or unscorable slot retains its full reference denominator and receives an explicitly labelled full-reference-length failure-equivalent edit penalty; that penalty is separated from observed edits on completed outputs. No D1/D2 or clinical score is computed for these public lines.

## Review correction before any recognition

The first unexecuted plan `plan.json`, blob `85d0cfcf41dc00060936f8a945cf43874f95d540`, is retained with its exact original sources in `review-superseded/`. The independent review's actual RED found two unknown-execution cases mislabelled as uninvoked/unattempted. The reviewer ran only synthetic capture stubs: two assertions failed and one pre-capture control passed, with zero real OCR/child calls.

The correction preserves `outcome_unknown` and nullable execution evidence after capture entry or a started ledger without a valid result. Pre-capture identity rejection remains known `not_invoked`. All reference denominators remain. The same three-case independent probe and seven authored public-run tests passed before the corrected freeze; metadata and archive tests are separate. Exact RED/HOLD and corrective test receipts remain in the directory.

Corrected `plan-v2.json` has SHA256 `1af60df9306bfd9c99a7694927d998665342205eb89a6617c21d867c82cd8c4a`, blob `c8ed5239a52d7c498945c29fd6bec4e8ddd29619`. It freezes 42 artifact identities, the same eight source/reference pairs and all eight attempt slots, with separate `observed-v2/` output paths. The prior eight slots were never run. Historical indexes describe their original snapshots; use the final artifact index to locate current and retained historical source bytes.


The exact pre-execution acceptance is `pre-execution-review.json`, Git blob `e0d0e93e3a45e7780af58d520be708a4eccaeec2`, SHA256 `05ba5947494c6d11b720851fdc70600adfc0a8cc3bd3baaac74401d8c4160041`. The reviewer independently rehashed all 58 indexed files, all 42 plan artifacts and all 60 Tesseract artifact identities, and repeated the unchanged three-case probe successfully before execution. This was a separate repository agent, not an independent human or different-model panel. Post-run artifact acceptance is a separate review receipt bound to the final index.

## Observed character fidelity

| Line | Writer | Publisher segmentation flag | Reference characters | Producer outcome | Observed raw edits | All-slot edits / failure penalty |
| --- | --- | --- | ---: | --- | ---: | ---: |
| m01-049-00 | 506 | ok | 37 | completed | 27 | 27 |
| m01-060-00 | 508 | err | 54 | completed | 18 | 18 |
| m01-079-00 | 509 | ok | 51 | completed | 23 | 23 |
| m01-084-00 | 510 | ok | 35 | completed | 8 | 8 |
| m01-090-00 | 511 | ok | 59 | completed | 34 | 34 |
| m01-095-00 | 512 | ok | 43 | completed | 14 | 14 |
| m01-104-00 | 513 | ok | 52 | no usable text | unavailable | 52 |
| m01-110-00 | 514 | ok | 37 | no usable text | unavailable | 37 |
| **Total** | **8 writers** | **one err retained** | **368** | **6 completed / 8 attempted** | **124 / 279 scored characters** | **213 / 368 planned characters** |

Both failed lines returned the existing adapter error `OCR produced no usable text`; their child exit status was nonzero. These are known executed failures, not unattempted or unknown slots. All eight producer receipts identify recognizer execution, and all eight capture records retain complete output streams. There were no retries, sample replacements or preprocessing/configuration changes.

The all-slot total comprises 124 observed edit operations and 89 explicitly labelled failure-equivalent edits for the two lines without a usable transcript. The latter are not claimed to be measured edit operations on an output transcript. Exact transcripts are 0/8. Completed-only CER is 44.44%; the complete-denominator error-or-failure rate is 57.88%. The frozen failure rule prevents the poor two-line outcomes from disappearing from the aggregate.

All eight original source PNGs, eight processed PNGs and eight raw TSV files are retained. The six successful outputs also contain raw UTF-8 transcript and line/geometry objects. The two no-usable-text failures raised before the existing adapter returned those objects, so **their deskew angle and parsed line-coordinate metadata are unavailable**. Their source/processed dimensions are 1786×150 → 1788×166 and 1573×118 → 1575×132 respectively. The processed bytes and dimensions were inspected without rerunning preprocessing or recognition; no transform was inferred or silently reconstructed.

For successful rows, two declared deskew rotations were +0.5 degrees and four were zero; the full source/processed dimensions and processed-frame rectangles are in their unchanged producer receipts. Those declarations still do not prove inverse pixel/glyph alignment to a parent form. No date, value, unit, negation, attribution or chronology score is asserted from this nonclinical public sample.

## Runtime measurements

These measurements describe this local container and the exact small workload only. The capture timer includes process launch and output capture. The producer's in-main wall timer begins after argument parsing/output-directory creation and excludes Python startup/top-level imports. The isolated call timer measures the existing `extract_image` seam. Failed attempts are included in every eight-attempt timing denominator.

| Timing boundary | Minimum seconds | Median seconds | Maximum seconds | Sum seconds |
| --- | ---: | ---: | ---: | ---: |
| Direct-child capture | 0.410253 | 0.555956 | 0.765090 | 4.486376 |
| Producer in-main | 0.330962 | 0.459560 | 0.625745 | 3.650467 |
| Existing extraction call | 0.238585 | 0.306842 | 0.530739 | 2.638704 |

The full eight-slot orchestration batch took 4.900668 seconds; separate character scoring took 0.052247 seconds. Over captured child time, attempted-line throughput was 1.783177 lines/second and completed-output throughput was 1.337382 lines/second. Over full batch time those were 1.632430 and 1.224323 respectively. Completed output does not mean accurate output; none was exact.

Per-call producer peak self RSS ranged from 48,316,416 to 48,357,376 bytes, while peak child RSS ranged from 27,885,568 to 28,020,736 bytes. These are separate, non-additive maxima, not incremental memory or simultaneous aggregate resident memory. Parent orchestration maxima are separately retained in `observed-v2/execution.json`. No laptop or free hosted runner configuration is qualified by these local measurements.

The 470.718337-second archive acquisition and its 40,869,888-byte peak self RSS are recorded separately above. No data acquisition time is folded into extraction latency, and no extraction latency is reused as scoring latency.

## Result identities and interpretation

- Executed driver: `ef663e7e0ff1f45bb8a28b3e0c4971dac2906575`, SHA256 `29b336864ca4d079236f0df3befb4bed7e6f561c0c4a615d2c9d5226c3fb1313`.
- Author boundary tests: `566edd2ebf13a289811c52b0d5bb80930684ce10`.
- Exact scoring summary: `observed-v2/scored/summary.json`, blob `e2c0aec6db5f2bd0ac214fcd3bd17c1aada3af83`, SHA256 `ef83308e0d26c63bb98e60cf16146465b935339a3531146fd57cec212fe40c15`.
- Exact execution receipt: `observed-v2/execution.json`, blob `645c23220e14ee304db8ebe8a18a6605bc4e1efc`, SHA256 `cd0fbdf965ec10d80138371c9009d0e5b9a41202264cd21f2da73aea7a697ea5`.
- `observed-interpretation.json` supplies arithmetic and retained-PNG inspection, separate from immutable raw outputs.
- `artifact-index.json` binds every published file in this receipt directory except itself and any later separate review receipt.

The result establishes a concrete deficiency of this existing thermal/PSM6 English OCR baseline on these eight visible public handwritten lines. It does not compare a new model, justify an automatic fallback policy, estimate population-wide handwriting performance, or establish clinical-information retention. The admitted image sample can support a separately frozen future matched comparison only within its NC rights and with the same grouping/training-overlap limitations. There were **eight existing pretrained OCR recognizer calls**, **zero new Docling/VLM calls**, **zero synthetic downstream-parser calls**, **zero paid services**, and **no private clinical data** in this experiment.
