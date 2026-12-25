# Pinned native DocLang table compatibility — 20 December 2026

Attempt 2 executed the ten preselected XML software fixtures through the unchanged
maintained DocLang deserializer and both projection profiles. This closes a native
export compatibility check for the bounded table extension. It is not a PDF, OCR,
model, clinical or target-device qualification.

## Exact runtime and execution lineage

The separate optional runtime uses the unchanged
`granite-docling-500m-20261202/requirements-post.lock`: Python 3.12.16,
docling-core 2.109.0 and doclang 0.10.1. All 37 distributions matched their pins;
4,767 installed RECORD-hashed files were checked with zero mismatches.
The installed deserializer, document model and table-data source files match
the reviewed upstream revision
`b33fc1ff4fed61061c09c2fd84e9b6e304d363d3` exactly.
This is installed-file self-consistency, not external execution attestation.

The existing `document-timeline-pilot-20261213/produce.py post` performs native
deserialization. The existing `tools.document_run` records three exclusive
ten-attempt batches: native processing, profile 1.0 and profile 1.1.
All 30 started/result records were retained. No model was loaded or executed.

[plan.json](../plan.json) freezes five exact upstream MIT software fixtures,
two declared-coordinate derivatives and three authored controls. Original XML
bytes remain separate from the retained inputs containing one appended terminal
EOS marker. The existing producer removes precisely that marker; XML repair is
disabled. Derivative locations are declared coordinates. The page witnesses are
explicitly non-raster strings, so no source-image dimensions or alignment are
established.

## Complete outcomes

| Condition | Cases | Native completed | Profile 1.0 | Profile 1.1 |
| --- | ---: | ---: | --- | --- |
| Original upstream cross-page, corner, span, rich and form fixtures | 5 | 5 | 5 rejected | 5 rejected |
| Corner and merged-span derivatives with declared locations | 2 | 2 | 2 rejected | 2 accepted |
| Authored literal table | 1 | 1 | Rejected | Accepted |
| Authored ragged table | 1 | 1 | Rejected | Rejected |
| Authored unescaped ampersand | 1 | 0 | Export unavailable | Export unavailable |
| **Full denominator** | **10** | **9** | **9 rejected, 1 unavailable** | **3 accepted, 6 rejected, 1 unavailable** |

All three preregistered positive cases matched their exact expected text and
topology. Their 17 physical cells occupy 20 logical slots; the merged cell is
emitted once. Every cell's fresh UTF-8 interval selects its exact literal text,
including the zero-length empty cell and multibyte µg. All cell boxes remain null.
The three derivatives total 100 UTF-8 bytes. These are related software fixtures,
not 17 independent observations or an accuracy estimate.

The ragged source contains three literal cells across rows of lengths two and
one. Native deserialization retains three raw cells but supplies a fourth blank
in its computed 2×2 grid. Profile 1.1 rejects the incomplete raw occupancy. It
does not turn that computed blank into original source evidence. Cross-page
threading retains two pages and two table provenance entries and remains outside
the single-page profile. Rich/nested and form structures remain explicit negatives.

## Resource observations and limits

Setup took 16.99 seconds, retained 153,764,684 task-owned bytes, and reached a
sampled installer-root RSS of 78,266,368 bytes under the configured 400 MiB caps.
The installer warning about normalising an invalid dependency version specifier
is preserved in setup-1.log; all exact locked distribution versions still matched.

Completed native producer measurements ranged from 2.326 to 5.660 seconds and
102,162,432 to 103,030,784 bytes reported process peak RSS. The native wall timer
starts inside producer main after argument parsing and output-directory creation.
It includes native-library import, deserialization and export, but excludes
interpreter startup, top-level imports and final receipt writing. It is not full
cold-start latency.

The receipt field `projection_call_seconds` brackets the projection operation,
result handling and, on success, derivative writing and the expected-value check.
It is not an isolated API microbenchmark. The three accepted intervals were
approximately 0.838, 0.893 and 2.194 milliseconds. All projection children reported
47,009,792 bytes peak RSS; this identical process high-water figure must not be
interpreted as per-profile incremental memory or a memory advantage.

Full runner batches took 48.041 seconds for native processing, 9.614 seconds for
profile 1.0 and 7.682 seconds for profile 1.1, including artifact checks and child
start/capture. The native batch processed 10 planned attempts, including the one
expected failure, at approximately 0.208 attempts per second. These figures do
not measure OCR/model page throughput or laptop/GitHub-runner performance.

## Evidence and prior interruption

[artifact-git-index.json](artifact-git-index.json) binds all 158 prepared/observed
files at completion. [byte-check.json](byte-check.json) records their byte check
and the accepted cell intervals. [runtime-inventory.json](runtime-inventory.json)
retains exact distributions and installed source identities.
[summary.json](summary.json) preserves every outcome; original exports and both
profile receipts remain under observed/, and raw captured child streams remain
in the ledgers.

Attempt 1 remains separately recorded in
[setup-interruption.json](../setup-interruption.json): its setup completion was
unobserved and its temporary environment was absent after reconnection. Attempt 2
was a separately authorised bounded continuation following observed recovery.
Neither attempt replaces or reclassifies the other.

A separate agent reviewed the source/plan before execution and checks the complete
retained outputs afterwards. See that review for acceptance and its shared-model
limitations. The implementation author's byte checks are not independent review.
