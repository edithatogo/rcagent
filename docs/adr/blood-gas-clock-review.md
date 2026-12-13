# Traceable blood-gas clock review

## Decision and scope

Date: 13 December 2026. Base: received `master`
`937e721ea13be4d77ba112c282bc98548feec79d` ([PR #267](https://github.com/edithatogo/rcagent/pull/267)).
Status: accepted for the user's continuing, synthetic-only implementation and
normal checked merge. This decision precedes production implementation.

Add an explicit, separately versioned clock-review envelope around a validated
`blood-gas-1.0` receipt. It may propose one narrowly defined lexical timestamp
interpretation and reapply the existing clock-comparison and timeline gates.
The original receipt, raw OCR, confidence, context and mathematical checks remain
unchanged. The default extraction and legacy replay paths remain unchanged.

This is a bounded Track 13 FAW08–10 / FAW12 increment, contributing to Track 12
CAW02/04/08/10. It does not close Checkpoint B, qualify manufacturer layouts or
clinical data, alter recipient availability, or admit values into D3. Only
generated synthetic inputs and already retained synthetic OCR are used.

## Observed gap and existing systems

The [frozen development run](../../evaluation/blood-gas/thermal-development-v1/run-20261213/evaluation.json)
and [its interpretation](../../conductor/tracks/frontier-assurance_20261113/blood-gas-packets-20261213.md)
retain poor timestamp recognition. Eight native cases contain the exact body
`2026-0 1-15T09:00:00+ 10:00`. Their timestamp-line scores are all below the
unchanged threshold of 80. The injected cohort also contains this body and
remains separate. The left-skew case already has a candidate binding; JPEG
already resolves lexically but has a low timestamp score. Downsampling changes
the label to `Analysts time:`, which this increment will not repair.

Deleting a space inside a fixed-width month can expose a lexical candidate
without changing a digit. It cannot establish that the printed source actually
contains that date. In these retained low-score cases, a resolved candidate
clock must still have an unassessable comparison and withheld timeline.

| Existing component | Reuse and remaining project gap |
| --- | --- |
| Clinical record, laboratory system and incident registry | Remain authoritative; no write-back or new registry |
| `parse_lines` and the existing strict receipt replay | Identify the original timestamp, role, confidence and ambiguous slip boundaries |
| `tools.faw09_d2_clock.interpret_clock` | Retain calendar, offset, precision, range and unknown-time semantics |
| `clock_check` | Reapply the unchanged note comparison, calibration, role and candidate-binding gates |
| `verify_evidence_bundle` | Verify actual retained image/PNG/TSV files when explicitly supplied |
| Existing schema validator and canonical hashing | Add strict definitions and deterministic envelope replay without a new validation framework |

The small project-owned gap is a source-linked ASCII-space deletion proposal
and its versioned review record. No dependency, OCR engine, model, network
service, timezone database or clock-inference system is added. Remove the new
module, schema definitions and CLI commands to roll back this increment while
retaining original receipts and historical observations.

## Lexical profile

The profile is `iso-t-ascii-space-1.0`:

1. Require exactly one timestamp line recognised by the existing label parser.
   Preserve the original timestamp substring, transcript span, line index,
   processed-image box and unchanged OCR score.
2. Consider only literal ASCII U+0020 deletion. Do not translate glyphs, Unicode
   whitespace, tabs, punctuation, signs, digits, case or labels. Do not join
   lines, reorder fields, supply a date/offset, or use the note clock to select
   an interpretation.
3. After removing ASCII spaces, require a fully anchored fixed-width expression
   `YYYY-MM-DDTHH:MM[:SS][Z|+HH:MM|-HH:MM]`, using ASCII digits and an existing
   literal uppercase `T`. The offset may be absent, in which case it remains
   unknown. Each separator and field width must already be present after space
   removal. Extra or missing digits, alternatives and trailing text fail this
   grammar. The ordered non-space characters must be identical before and
   after the proposal.
4. Retain every removed run with its original half-open Unicode-codepoint span
   and exact removed text. Spans are relative to the printed timestamp; its
   separate source span locates it in the original joined transcript.
5. Delegate calendar/time/offset validity to the existing interpreter. A
   grammar-matching invalid calendar or offset can have a recorded lexical
   proposal, but remains invalid and cannot bind a timeline.

The required `T` keeps deletion deterministic without removing or inventing a
date/time separator. A valid legacy space-separated timestamp continues through
the original receipt assessment unchanged; it is not rewritten into a `T`
form. The proposed profile deliberately does not broaden date conventions,
label recognition or timezone handling.

## Compatibility and envelope

Introduce `blood-gas-clock-review-1.0` with strict, required fields and no
additional properties. Its payload contains:

- the complete, unchanged validated parent blood-gas receipt;
- the lexical profile, proposal state (`unchanged`, `proposed`,
  `not_applicable` or `unavailable`), timestamp-line count, original source
  span, original/candidate expression and deletion trace;
- an explicit comparison basis: `original_receipt` or `normalised_candidate`;
- a new clock-review assessment and candidate-only timeline;
- synthetic-only data class, required review, disabled clinical interpretation
  and a canonical receipt digest.

The new assessment projects the policy-bearing fields of `ClockSkewAlert`,
including its interpreted expression and clock windows, but omits
`printed_timestamp` and `normalisations`. The original printed expression lives
in the immutable parent and the source-linked proposal record. A derivative
expression must never be relabelled as the printed source.

For a proposal, use `dataclasses.replace` on the original parsed slip to change
only its timestamp before calling the unchanged `clock_check`. Preserve its
confidence eligibility, role, issues, observations and full context. For
unchanged, unsupported or unavailable proposals, retain the original assessment
and timeline. Numeric observations and their confidence are never promoted.
All timelines retain empty admitted values and unknown recipient availability.

Do not expand the old `ClockSkewAlert.normalisations` enum, change
`blood-gas-1.0` rebuilding, modify the shared D2 interpreter, or rewrite the
frozen evaluation. The new envelope has its own replay and rejects any changed
parent, deletion trace, source span, context, assessment, timeline or digest.
External expected source/parent digests can additionally bind replay; unkeyed
hashes do not authenticate OCR or calibration assertions.

Provide `build_clock_review`, `validate_clock_review`, `read_clock_review` and
physical `verify_clock_review` APIs. Add explicit `review-clock` and
`validate-clock-review` CLI commands. Receipt-only and physical verification
must be distinguished. Physical verification requires both the original crop
image and its evidence directory. A document's nested blood-gas receipt can be
reviewed through the API; its physical source is the retained crop, not the PDF.
Existing extraction and document interfaces keep their current contracts.

## Bounds and failure behaviour

Keep the existing 1 MiB JSON and 512-byte clock-expression bounds. Source lines
and observations retain the existing schema limits. Use complete-string grammar
matching, bounded file reads, regular input files and new output destinations.
Duplicate JSON keys, nonfinite values, booleans as indices, extra schema fields,
invalid hashes, changed evidence, missing files and partial physical arguments
must fail explicitly. A failed proposal retains the parent's unresolved state;
it never selects another timestamp or lowers a confidence threshold.

## Validation and experiment plan

Author and commit the regression cases before production implementation. Cover
conserved spaces within every fixed-width field, offset-only spaces, canonical
timestamps and legacy single-space separators. Negative and gate cases include
extra/missing digits, non-ASCII digits/whitespace, tab/newline boundaries,
lowercase glyph changes, invalid dates/offsets, unknown offsets, absent offsets,
ambiguous formats, duplicate timestamp rows, bad labels, low scores, calibration
unknown/uncalibrated, conflicting roles, note discrepancies and minute rounding.
Test tampering after recomputing an envelope hash, complete parent replay,
physical bundle mismatch, non-overwrite behaviour and installed-package use.

Run a separately declared paired replay over all 14 original manifest cases.
Reuse retained receipts and artifacts without running OCR or changing a source
byte; record the blank case's missing parent receipt explicitly. Literal
expected clock windows and binding states are declared before executing the new
implementation. Separate native and injected cohorts, count every declared
case, and retain missing/failed/unassessable outcomes. Compare original versus
reviewed candidate clocks, comparison eligibility and candidate bindings;
do not reinterpret raw-timestamp equality or rewrite old score fields.

Both the authored regressions and retained-data replay are post-observation
development evidence. They are not a fresh blinded corpus, independent accuracy
qualification or new OCR execution. In particular, the eight low-score native
split-month cases must gain no comparison eligibility or timeline admission.

Record the manifest, source revision/tree, lock, runtime, analysis pipeline and
output identities in new versioned files. Preserve the original 95 tracked
evaluation files and all historical results. Run focused/property tests,
repository governance and full validation; retain environment failures
separately. Agent panels review source, contracts and actual outputs. Current
hosted checks, normal expected-head merge and observed postmerge results remain
the delivery gates under the user's standing merge authority.

## Recorded input-serialization correction

The first retained replay completed at implementation `72d14a0814062d5ab348a8ae4c75f14c5a5645b2`
(published with the identical tree as `2dfdd342ff1b8a19e636ed0c7b7517d503d8a914`).
The complete repository gate then rejected a literal U+00A0 in the negative
control JSON. Replace exactly that character's UTF-8 spelling with its ASCII
JSON escape `\u00a0`; the decoded case must still contain the nonbreaking space
and remain unsupported by the lexical profile. No production rule, threshold,
context or expected result changes.

The [correction receipt](../../evaluation/blood-gas/clock-review-development-v1/serialization-correction.json)
records old/new raw hashes, identical decoded-control canonical hashes and the
manifest's sole corresponding hash update. Original raw inputs remain in the
versioned implementation tree; the first replay and its unsuccessful full-gate
observation remain retained. Freeze the correction before repeating the paired
replay into a separate directory. This is a serialization repair after
observation, not a new or independently qualified oracle.
