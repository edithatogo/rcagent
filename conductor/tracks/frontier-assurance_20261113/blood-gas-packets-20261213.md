# Blood-gas document and evaluation continuation — 13 December 2026

## Scope and source

The user's standing instruction to continue implementation and complete merge
authorizes this bounded synthetic increment after received [PR #233](https://github.com/edithatogo/rcagent/pull/233).
The [decision](../../../docs/adr/blood-gas-packets-and-evaluation.md) was committed
first as `b40b2c1ebba80ef03f31c20c8af4fa7f1c4dc138`. Implementation and the frozen
inputs were then committed as `c275d0f7e07ee32bb047026a9709185f999a9558`, tree
`36c47f9abbe11aa2fcc9068dfe47a5235583d38a`, before the actual OCR evaluation.
The [machine-readable observation](./blood-gas-packets-20261213.json) binds the
source, runtime, evaluation, follow-up and all 79 retained output files.
Published ADR `ad651c8db75b3e79f91587b4e798bbe960743b21` and implementation
`5886976f69751b73bada45525adfb76c612b2a79` were recreated through Git data with
verified equality to their respective local trees. Commit metadata differs;
source bytes do not. [PR #267](https://github.com/edithatogo/rcagent/pull/267)
owns the final receiving and postmerge record.

This is engineering work on generated data. Clinical qualification,
manufacturer-layout qualification, automatic slip detection and full D3
recipient admission remain outside the demonstrated boundary.

## Implemented behavior

Physical bundle verification now checks the actual source image, processed PNG
and original TSV. It requires matching byte hashes, replayed preprocessing and
deskew geometry, displayed pixels and exact OCR line text/order/confidence/boxes.
Declared pH corruption must prove its parent transcript and exactly one permitted
substitution. Verification returns the unchanged unverified receipt and cannot
authenticate engine execution or recognition truth.

The separate `blood-gas-document-1.0` envelope accepts explicit PNG/PDF page,
render scale and integer crop selection. It reuses the existing page reader and
PDFium lock, records original/page/crop/runtime identities, and retains
`page.png`, `crop.png`, `ocr/processed.png` and `ocr/ocr.tsv`. Verification
re-renders the original, checks page/crop pixels and invokes physical OCR-bundle
verification. Nested blood-gas source identity is the crop PNG. OCR coordinates
remain in the processed image's expanded deskew canvas; no inferred page
coordinates are emitted.

The wrapper rejects animated or nonopaque PNGs, unsupported EXIF orientation,
invalid geometry, excessive resources, changed runtimes and existing output
destinations. The optional `blood-gas-pdf` extra adds the already pinned PDFium
package. Core dependencies remain empty. Existing `blood-gas-1.0` output
semantics and the portable Markdown skill remain intact.

The installable evaluator consumes a complete, strict, hash-pinned manifest
and literal expected answers. Production code does not import test fixtures or
generate its truth with physiological calculations. It validates and snapshots
all inputs before execution, counts every declared case, retains errors and
undefined ratios, and separates native OCR from post-OCR injection. Bounded
image/TSV artifacts now survive parsing failures without a successful receipt.

## Frozen actual OCR results

The [14-case manifest](../../../evaluation/blood-gas/thermal-development-v1/manifest.json)
has SHA-256 `62fa5c91795087ee06eaccd0bfb1daf2650012e96246cdcea2db43c55505a1a8`.
Images, authored text, transformations and oracle values were frozen before OCR;
neither the corpus nor its expectations was changed after observing results.
There are 13 native cases with 76 expected fields and one separately scored
injected case with seven expected source-truth fields. The shared single-column
layout is visible development material, not independent vendor or clinical data.

The [complete execution](../../../evaluation/blood-gas/thermal-development-v1/run-20261213/evaluation.json)
has canonical digest `6040547a90bce4bf11f2f72010fc5420f2c9769ecdba8b689288e300f6f196ee`.
It used Tesseract 5.5.0, Pillow 13.0.0, Python 3.15.2 and the fixed English OCR
configuration. The separately retained [runtime record](../../../evaluation/blood-gas/thermal-development-v1/run-20261213/runtime.json)
includes implementation hashes, observed engine logs, durations and the English
trained-data hash `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`
(4,113,088 bytes). These observations do not authenticate executable execution.

| Measurement | Native OCR | Declared clean-image pH injection |
| --- | ---: | ---: |
| Declared cases | 13 | 1 |
| Completed receipts | 12 | 1 |
| Explicit execution failures | 1 | 0 |
| Expected fields | 76 | 7 |
| Emitted fields | 72 | 7 |
| Exact value/unit tuples | 70 | 6 |
| Exact-field precision | 70/72 = 97.22% | 6/7 = 85.71% |
| Exact-field recall | 70/76 = 92.11% | 6/7 = 85.71% |
| Useful exact coverage after gates | 47/76 = 61.84% | 5/7 = 71.43% |
| Missing / extra / duplicate fields | 4 / 0 / 0 | 0 / 0 / 0 |
| Wrong emitted non-null numeric candidates | 0 | 1 |
| Correct-valued fields withheld | 23 | 1 |

Exact tuples include raw value/unit and normalized value/unit. Analyte-label
precision alone is not a value-accuracy claim. The two native nonexact emitted
fields have unresolved units/normalized values. The missing and unresolved
fields remain in their denominators; zero observed wrong non-null candidates
does not establish complete or reliable recognition.

| Native case | Exact fields / expected | Useful exact fields |
| --- | ---: | ---: |
| Clean | 7/7 | 5 |
| Faded | 7/7 | 6 |
| Left skew | 6/7 | 5 |
| Right skew | 7/7 | 4 |
| Strong fade | 7/7 | 6 |
| Local fade band | 7/7 | 5 |
| Blur | 5/7 | 3 |
| Downsample | 5/7 | 1 |
| JPEG | 6/7 | 3 |
| Missing pCO2 | 6/6 | 4 |
| Missing specimen | 7/7 | 5 |
| Unrelated text | 0/0; ratios undefined | 0 |
| Blank | Execution error; zero-field denominator retained | 0 |

The blank case reports `OCR produced no usable text`, retains the 1300 × 900
processed image and 112-byte TSV, and has no successful receipt. Unrelated text
produced zero observations. The run's only exact whole-slip and complete clock
tuple match is that unrelated-text negative control; it is not successful
blood-gas recognition.

Clock recognition is a material limitation. None of the 11 observation-bearing
native cases has an exact raw timestamp; only two have the expected interpreted
timestamp, and only left skew obtains a candidate timeline binding. Typical
OCR text inserts spaces inside the date. Conservative OCR-confidence gates also
prevent many HH/AG checks. No candidate timeline contains admitted values.

The frozen injected case changes `pH 7.18` to `7.48` but retains the actual
79.742126 OCR score, below the unchanged threshold of 80. Its pH is withheld
before HH assessment; HH therefore reports `not_assessable`. This frozen result
does **not** demonstrate an end-to-end HH rejection, even though it correctly
does not admit the altered number.

## Explicit post-observation HH path check

After inspecting the frozen result, a separate [follow-up observation](../../../evaluation/blood-gas/thermal-development-v1/followup-20261213/observation.json)
used the retained faded transcript, whose triplet passed the original confidence
threshold and HH check. This was declared after observation and is **excluded
from every frozen evaluation denominator**. It did not rerun OCR, change scores,
boxes, context, threshold or other text.

The allowed pH substitution produced a [physically verified child receipt](../../../evaluation/blood-gas/thermal-development-v1/followup-20261213/injected-receipt.json).
HH changed from `consistent` to `inconsistent`: observed bicarbonate was 14.9,
versus a calculated value approximately 29.7893. All three HH inputs became
withheld. The receipt's confidence remained `low` (it was already low because of
another OCR field), and admitted values stayed empty. This exercises the HH
rejection path with actual retained OCR provenance; it is not an independent
accuracy estimate. Earlier deterministic tests separately demonstrate the
`unverified` to `low` transition for a previously usable triplet.

## Review, validation and receiving

Three agent lanes reviewed bundle integrity/integration, document architecture
and synthetic scoring. They are agent reviews, not independent human or clinical
review. Reproduced and repaired failures include CSV field-limit exceptions,
Pillow decompression errors/warnings, lost failed-TSV artifacts, trailing-newline
document hashes and order-dependent counting of wrong duplicate values.

Independent retained-artifact review physically replayed all 13 successful
frozen receipts, the injection parent and the follow-up child without running
OCR. It confirmed blank failure artifacts, unchanged runtime/source hashes,
the canonical report digest and all 79 retained file hashes.

| Local check | Observation |
| --- | --- |
| Focused blood-gas tests | 343 passed; 94.96% branch-enabled adapter coverage |
| `uv run python -m tools.validate_repository` | Passed |
| Initial full validation | Stopped at Vulture on three unused test-fixture parameters; repaired without a waiver |
| Final `uv run python -m tools.full_validation` | 5,822 passed, 52 failed, 11 skipped; 94.49% branch-enabled coverage |
| Scope of 52 failures | Existing local Unix-socket permission failures in prospective sessions and HTTP capture; not counted as passes |
| Other full-gate stages | Ruff, formatting, ty, strict basedpyright, zero-debt ratchet, Bandit, Vulture, repository/benchmark checks passed |
| Installed wheel | 13 adapter Python/schema files byte-identical to source; base extra imported without PDFium/tests; optional PDF extra installed and actual PNG/PDF extraction/replay passed |

The final wheel SHA-256 is `a530ea2ce93baca0f8a32cd1748e00635e372fad43d3a050bcbb4ea2512889cc`.
An initial offline optional-PDF install lacked cached package metadata; the
ordinary pinned install succeeded, followed by a successful offline final-wheel
install. No dependency versions or quality thresholds were relaxed.

Hosted validation, actual merge identities and postmerge observations belong to
the [receiving PR record](https://github.com/edithatogo/rcagent/pull/267). They must be observed
on the delivered tree, not inferred from these local measurements. The previously
unexecuted, non-required offline-AI infrastructure dependency remains separate.
Rollback can remove this new document/evaluation envelope while preserving old
blood-gas receipts, the original adapter contract and historical observations.
