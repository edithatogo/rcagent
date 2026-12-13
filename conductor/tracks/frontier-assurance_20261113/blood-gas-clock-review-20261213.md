# Traceable blood-gas clock review — 13 December 2026

## Delivery and scope

The user's continuing implementation and merge authority covers this bounded
synthetic increment after received [PR #267](https://github.com/edithatogo/rcagent/pull/267).
The [ADR](../../../docs/adr/blood-gas-clock-review.md) was committed before
implementation; 43 literal controls and the complete 14-case paired manifest
were committed next. [PR #268](https://github.com/edithatogo/rcagent/pull/268)
owns the exact final-head checks, normal merge and actual postmerge record.
The [machine-readable observation](./blood-gas-clock-review-20261213.json)
binds source trees, input identities, both retained runs, validation, packaging
and all 88 output files.

This contributes to Track 13 FAW08–10 / FAW12 and Track 12 CAW02/04/08/10.
It qualifies a development implementation on generated evidence. Clinical
clocks, manufacturer layouts, recipient availability and D3 admission remain
outside this demonstrated boundary. No new OCR was executed in the paired
study; existing synthetic OCR, confidence and contexts were reused.

## Behavior

The new `blood-gas-clock-review-1.0` envelope embeds a complete, unchanged
validated `blood-gas-1.0` parent. Its `iso-t-ascii-space-1.0` profile can delete
literal U+0020 spaces from exactly one recognised timestamp when the complete
candidate retains fixed-width ASCII fields, all digits/signs/punctuation and
an existing uppercase `T`. Every deletion has an exact original half-open
span. The record also retains the printed body, original transcript span,
line index, processed-image box and timestamp confidence.

Unsupported labels, non-ASCII whitespace/digits, missing digits, lower-case
substitutions, alternatives and trailing text receive no repair. The profile
does not infer a timezone, alter a note clock or choose between duplicate
timestamp lines. A valid legacy single-space date/time separator continues
through the original assessment. Invalid dates/offsets remain invalid under
the unchanged D2 interpreter even if their lexical form yields a proposal.

For a proposal, the implementation changes only the parsed timestamp before
calling existing `clock_check`. Original confidence eligibility, calibration,
role, note interval and ambiguity gates remain in force. The separate
assessment omits `printed_timestamp` so the derivative is never represented
as printed source. `comparison_basis` identifies the original or proposed
expression. Parent observations, physiological checks and confidence remain
unchanged. All timelines retain empty admitted values and unknown recipient
availability.

The APIs are `build_clock_review`, `validate_clock_review`, `read_clock_review`
and `verify_clock_review`. Explicit `review-clock` and `validate-clock-review`
commands leave existing extraction interfaces unchanged. Semantic replay
rejects tampering after rehashing; physical replay also checks the actual
source image and retained processed PNG/TSV. External source and canonical
parent digests may bind replay. Verification establishes retained-representation
agreement, not OCR recognition truth or authenticated calibration.

## Source and frozen-input sequence

| Stage | Published commit | Verified tree |
| --- | --- | --- |
| ADR first | `4200bb733b9e77a1f4ef75b957caafb13d2c7079` | `b1771c57ebd6c8e7a3a7769a99feed4141f905a0` |
| Literal controls and paired manifest | `e6993dfa942a44bd5f349d65dc48b22bbdcc757a` | `5abda2ceaae958e4381f93b528049105de2f1604` |
| Implementation before first replay | `2dfdd342ff1b8a19e636ed0c7b7517d503d8a914` | `61a82944809ac9d6ea72b04aa29081603598a5d6` |
| Serialization correction before second replay | `73606d4fc04ae2e980b00c53f0a70bee761cba3a` | `a7fab2a0d4f4607a0ad322b1e70a8edb4106fb5a` |

These Git data commits have different metadata from their local equivalents,
whose identities appear in the machine receipt. Each published tree was
checked for exact equality to its local tree. The first replay used local
`72d14a0814062d5ab348a8ae4c75f14c5a5645b2`; the corrected replay used
`6ed0b00fb1193ea2b76130004231e5098fe5a6c7`.

The initial complete repository gate found a literal U+00A0 in the negative
control JSON. The [correction receipt](../../../evaluation/blood-gas/clock-review-development-v1/serialization-correction.json)
records replacement of exactly its two UTF-8 bytes with the six ASCII bytes
of `\u00a0`. Both decoded objects are equal, with canonical SHA-256
`79cbff59b84c6690029e39252f30a3e89fc725284defb13bffb4760212b52fb0`.
The control remains a nonbreaking-space rejection case. No expectation,
production rule, threshold or context changed.

The corrected control file has raw SHA-256
`43c32c9abd743c9dbbe5ec88729e3f4e9ffcd9bcca94f5b3767c1a4ea2294a66`.
The manifest changes only its controls hash and has raw SHA-256
`dd50208ea8b9d7189e373d8f7b0a529282aab42232facdc581a316ada2691a22`.
Original raw inputs remain in their versioned tree, and the complete first
run and initial failed-gate observation are retained. This is a recorded
serialization correction after observation; the controls are not a fresh
blind qualification corpus.

## Retained results

The [corrected-input replay](../../../evaluation/blood-gas/clock-review-development-v1/run-20261213-escaped-inputs/study.json)
has canonical digest
`6321034da3242abf2273204aa15fd70325dc099f779a429e657423db004f4e63`.
It binds 74 input files, physically verifies all 13 available parent bundles
and records the blank case's original extraction failure and absent parent. All 14 declared
expectations match. Unavailability is reported separately and does not count
as a reviewed clock, successful comparison or binding.

| Measurement | Native OCR | Injected fault |
| --- | ---: | ---: |
| Declared cases | 13 | 1 |
| Physically reviewed receipts | 12 | 1 |
| Original unavailable cases | 1 | 0 |
| New review execution failures | 0 | 0 |
| Resolved clocks, original → reviewed | 2 → 10 | 0 → 1 |
| Newly resolved candidates | 8 | 1 |
| Newly resolved candidates still withheld | 8 | 1 |
| Assessable comparisons, original → reviewed | 1 → 1 | 0 → 0 |
| Candidate bindings, original → reviewed | 1 → 1 | 0 → 0 |
| Unexpected candidate bindings | 0 | 0 |

The eight native gains are `clean`, `faded`, `skew-right`, `strong-fade`,
`local-fade-band`, `blur`, `missing-pco2` and `missing-specimen`. Their split
month `0 1` becomes a lexical candidate after space deletion, but every
timestamp score remains below 80. Comparisons remain `not_assessable`, deltas
remain null and timelines remain withheld. The separate pH-injected case has
the same clock restriction. `skew-left` remains the only candidate-bound case.

JPEG already had a resolved clock with low confidence. Downsampled OCR retains
its unsupported `Analysts time` label; unrelated text has no timestamp. Blank
has no original parent receipt. These outcomes remain visible in the complete
denominator. Nothing in this increment improves raw OCR or demonstrates
independent clock accuracy.

The [first run](../../../evaluation/blood-gas/clock-review-development-v1/run-20261213/study.json)
has canonical digest
`42620b6ff8a9baf2069b6d4971b7b3fc27545cfe2680b7e94ef6d7a02a1f2cf7`.
All 41 case-output files—13 reviews, 14 paired results and 14 original-result
copies—are byte-identical between runs. Only manifest/input identities, report
digests and measured durations differ. Both runtime records bind the same 13
implementation files. All 95 historical `thermal-development-v1` files and
all eleven legacy schema definitions remain unchanged.

## Validation and agent review

The focused adapter/replay suite passes **537 tests with 95.56% branch coverage**.
It covers the 43 independently authored controls, generated space-conservation
cases, source spans, legacy parents, rehashed tampering, strict file/schema
bounds, physical verification, CLI output races, full denominator retention,
cohort separation and failure accounting. The correction subset passes
181 tests; the count overlaps the focused suite and is not added to it.

`uv run python -m tools.validate_repository` passes. After the escaped-input
correction, `uv run python -m tools.full_validation` passes all lint, formatting,
ty, strict basedpyright, empty typing baseline, security, dead-code, gremlin,
governance and deterministic benchmark stages. Its test stage reports
**6,093 passed, 52 failed and 11 skipped**, with **94.58% branch coverage**.
All 52 failures exactly match the previous local run's socket-permission
failure set: the execution environment denies AF_UNIX socket creation with
`PermissionError: [Errno 1] Operation not permitted`. This is not a green local
full gate. Tests, coverage thresholds and branch protection were not weakened;
the actual final-head hosted matrix remains required for receiving.

Separate agent lanes authored frozen controls, implemented module/CLI/tests,
reviewed source and independently reconciled both executions. Review found
and fixed a reporting defect: the unexpected-binding count initially included
unrelated projection mismatches. It now compares binding status/windows, with
discriminator regressions. The complete parent, source coordinates, deletion
trace and policy gates passed independent rehashed-tamper probes. No finding
remains open in these bounded reviews.

## Installed package and receiving

The final wheel is 537,923 bytes with SHA-256
`6d0223eb76f98c13f47daa6cad93acf57dfc7085316c8c0e36a6f3d80e790fa4`.
All 148 packaged source members match the frozen source and installed copies.
Outside the checkout, installed creation, receipt-only replay, physical replay
with retained files and the study runner's CLI help all succeed. Project
modules resolve from a fresh isolated installed target; the tests package is
unavailable. The checks prohibit network and child-process execution.

Accepted verification uses the existing Python 3.15.2 runtime with exact locked
blood-gas dependencies. Fresh offline dependency resolution failed because
`rpds-py==2026.6.3` was unavailable in the usable cache; those attempts remain
recorded. A prior environment with `rpds-py==2026.9.1` is excluded from
locked-runtime acceptance. No dependency or lock was changed.

Staged privacy/secret checks pass for the implementation (10 files), first
retained output/correction (52 files) and corrected output/delivery (50 files).
The latter two checks report six and seven advisory detections respectively,
all concerning synthetic OCR confidence scores and measured timing digits.
They add no exemptions. Final introduced-range
and hosted outcomes, actual expected-head merge and observed postmerge checks
are recorded on [PR #268](https://github.com/edithatogo/rcagent/pull/268), rather
than inferred from this source receipt or a completed checkbox.
