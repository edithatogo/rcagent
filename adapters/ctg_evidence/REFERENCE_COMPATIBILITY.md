# CTG reference compatibility

## Decision and scope

The saved research design and the prototype in [draft PR #230](https://github.com/edithatogo/rcagent/pull/230)
remain separate contracts. The reference handoff is received; the design chat
can close as a reference/design handoff. That does not close a scientific,
clinical, integration or historical D0–D2 acceptance gate.

`read_ctg_reference` has its own profile,
`ctg-reference-compatibility-0.1-draft`. It recognises a pinned design document
and reads a limited technical projection of prototype receipts. It does not
produce `0.1.0-draft` receipt instances. A consumer interpreting both formats
still needs a separately versioned, explicitly partial mapping and contract
tests against complete research instances.

The prototype reference remains PR head
`b363906d6f669fc09d63db1df90fb07f8fa4dcf4`, tree
`52a775f3810532528ad837fad8a99465032b0430`. Its producer and receipt contract
are unchanged by this reader. The continuation receives current master while
preserving the optional adapter and assurance scopes already present there.

## Input contracts

| Input | Identity | Reader behaviour |
|---|---|---|
| Prototype receipt | `schema_version: ctg-evidence-0.1`, `source`, algorithm `synthetic-affine-dark-ink-0.1` | Check envelope and internal bindings; project accepted numerical waveform tuples. |
| Saved research **schema document** | `$id: urn:rcagent:ctg-evidence-receipt:draft:0.1.0`; exact pinned file digest | Return `research_schema` / `pinned_design_reference`, with no receipt status or waveform. |
| Research receipt instance | `schema_version: 0.1.0-draft`, `raw_source` | Raise `ValueError`: a future versioned mapping is required. No complete instance was supplied with the handoff. |
| Unknown, mixed or modified contract | Unrecognised version, fields, algorithm, or schema bytes | Raise `ValueError`; never infer a version from similar field names. |

The exact research-schema SHA-256 is
`b93b6e4f98bf9d5c4986e1708d1c51c51a274698fdae0bf3aeeb1ef693d02b07`.
Even whitespace changes invalidate this design-reference pin. This is identity
checking, not remote schema retrieval or JSON Schema instance validation.

The saved prototype file SHA-256 is
`0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a`.
Its logical receipt fingerprint is
`sha256:1eea506f3c4046d2b7826fde457c04abac755fcdcf87b4c5eb01e23b5d72b6b1`.
The former hashes exact bytes, including the trailing newline. The latter
hashes sorted compact UTF-8 JSON with `receipt_sha256` omitted. Whitespace can
change the file digest while preserving the logical fingerprint.

## API and validation limits

```python
from pathlib import Path
from adapters.ctg_evidence.compatibility import read_ctg_reference

reference = read_ctg_reference(Path("saved-synthetic-receipt.json").read_bytes())
print(reference.profile_version, reference.document_kind, reference.validation_scope)
print(reference.document_sha256, reference.logical_receipt_sha256)
```

The reader accepts UTF-8 JSON bytes, bounded at 8 MB. It rejects duplicate keys,
non-finite numbers, unpaired Unicode surrogates, invalid digests and unsupported
root shapes. It performs no filesystem or network operations and has no new
dependency. Import and reading work without Pillow or a model runtime.

`original_bytes` retains the exact input, including all annotations and clocks.
`document_sha256` identifies those bytes. For prototype receipts,
`logical_receipt_sha256`, `receipt_status`, `reasons` and `source_sha256` retain
their original meanings. Both annotation layers remain separately source-bound
and unverified; model identity and feature fields must remain null with
`not_run/no_qualified_backend`.

For `accepted_synthetic`, the reader reuses `prepare_model_input` checks to expose
an immutable `waveform` container. This preserves calibrated FHR/relative TOCO
values, distinct `missing` and `ambiguous` masks, and effective pixel resolution.
The function validates/prepares technical data; it does not invoke a model.
Original calibration, clocks, counts, percentages, reasons, annotations and
overlay references remain in `original_bytes`.

For `negative_evidence`, `validation_scope` is
`prototype_envelope_and_bindings` and the projected `waveform` is always `None`.
The reader checks hashes, links and governance fields, retaining failed-input
content as opaque evidence. It does not claim full numerical/domain validation
of that content. A valid negative receipt may contain accepted calibration and
a non-null original waveform after channel extraction fails. It may also record
invalid confidence, an empty or oversized source, or rejected calibration.
Those observations survive rejection.

Clocks are retained with their section shape checked, but are not projected or
admitted to a timeline. The saved example's `start_utc` already includes the
strip offset and clock correction. Reading never applies either again.

All returned references have `mapping_status: not_converted`,
`clinical_interpretation: disabled`, `timeline_admission: blocked`, and explicit
`unmapped_sections`. That list concerns **research-format mapping**; it does not
mean retained prototype evidence has been discarded.

Hashes establish internal consistency. Scan and overlay image bytes are not
inputs to this reader, so their possession, authenticity, visual correspondence
and content are not verified. The caller's `generated_synthetic` declaration
does not authenticate provenance. Verification labels cannot be promoted to
human or computational acceptance by changing reader output.

## Future mapping decisions

| Boundary | Prototype | Research design | Required future decision |
|---|---|---|---|
| Digests | Prefixed hashes; logical receipt fingerprint | Bare hex; exact receipt bytes in external manifest | Preserve both policies and identify each hashed object. |
| Calibration | Caller confidence, not a probability | Independent evidence and anchors for verified calibration | Do not promote accepted/confidence `1` to verified. |
| Geometry | Affine paper-to-scan transform | Image-to-rectified 3×3 transform | Validate direction, origin and inverse; reshaping six elements to nine is insufficient. |
| Waveforms | Inline arrays and ternary masks | Value, missingness and imputation artefact references | Define exports and hash actual bytes; preserve ambiguity and resolution. |
| Clocks | Parsed anchor with offset/correction | Recording, event and availability clocks with uncertainty/evidence | Keep unavailable facts explicit; do not invent independent anchors or uncertainty. |
| Empty annotations | No entries supplied | Empty inventory means inspected and none found | Preserve an unavailable/uninspected state until inspection is evidenced. |
| Manual transcription | Caller transcription unverified | No matching unverified-manual enum | Retain original; do not relabel as verified or OCR. |
| Retrospective review | Unverified appraisal; reviewer kind absent | Human or explicitly synthetic test actor | Obtain actor provenance; a synthetic trace does not identify the reviewer. |
| Overlay | Generated, visual review required | Separate verification states | Decide the meaning of `not_run` with an existing artefact; retain unreviewed status. |
| Model | Null features, no qualified backend | Separate derived features and machine outputs | Preserve `not_run`; infer no score, endpoint or qualification. |

## Ownership and evidence

Track 12 retains scientific component, model, calibration and research-contract
ownership. Track 13 owns engineering assurance and source/clock evidence; this
reader does not rewrite historical D0–D2 receipts. Track 14 is a potential
consumer of separately qualified evidence. Clinical panel opinions, findings and
organisational authority remain with accountable human reviewers. The user
retains integration and merge decisions.

The discovery bundle's standalone spike, schema checks and agent reviews remain
separate receipts. They are not pooled with #230 tests or this reader's tests,
and none establishes clinical model qualification.

The remaining project-specific gap is document identity and bounded reference
handling. The stdlib and existing technical validator cover it without a new
migration framework or validator dependency. This draft supports only the pinned
research design and prototype algorithm above. Supersede it when a shared
consumer, complete research instances and an accepted semantic mapping define
the next compatibility window.

- [Saved fixture provenance](../../tests/fixtures/ctg_reference/README.md)
- [Contract tests](../../tests/test_ctg_compatibility.py)
- [Original adapter ADR](../../docs/adr/ctg-evidence-adapter.md)
- [Continuation receipt](../../conductor/reconciliation/20261202-ctg-reference-compatibility.md)
