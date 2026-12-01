# CXR evidence adapter

## Status and scope

Date: 2 December 2026. Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176`
on the repository's default branch, `master`. This ADR precedes implementation.
The owner's current request authorises an optional offline adapter and synthetic
validation. It does not authorise patient-image processing, clinical deployment,
model distribution or a qualified clinical claim.

Accept the **synthetic software contract** described below. Model execution and
clinical image interpretation remain research-disabled under
[the product guidelines](../../conductor/product-guidelines.md). Track 12 owns
scientific qualification, Track 13 owns software assurance and Track 14 consumes
qualified components only. This increment does not promote the multimodal
registry or close any of those studies.

## Problem and system boundary

An investigation may need to compare an image, a radiology account and the timing
of clinical actions. A later model response must not become a diagnosis, proof
that an earlier clinician perceived a finding, a judgement about whether feeding
or line use was safe, or an assertion that harm was preventable.

PACS/RIS and the clinical record remain the systems of record. Their authorised
export and de-identification services own real-image acquisition. Existing
`tools.evidence_core` canonical JSON and `tools.json_shapes` structural guards
remain the receipt foundations; source, account and action identifiers are
references for the existing evidence/timeline workflow. This adapter does not
create another record store, clinical timeline engine or enterprise connector.

The project-owned gap is a small CXR-specific receipt, image admission checks,
separate localisation and abnormality signals, deterministic visual inspection
exports, and conservative cross-references to supplied contemporaneous accounts.
Maintained Pillow and pydicom handle image/DICOM parsing. Runtime dependencies
are optional and also installed in the test environment. They do not enter the
portable skill. The compatible boundary is Python 3.11+, CXR receipt version
`0.1.0` and a pinned dependency lock. The interface can be replaced without
changing source hashes or historic receipts when a maintained governed service
supplies equivalent provenance, privacy, abstention and geometry guarantees.

`skills/rca-investigation/` remains unchanged, with Markdown/instructions only.
Python implementation belongs in `adapters/cxr_evidence/`. The existing
`adapters/*/adapter.json` convention describes client skill discovery and is not
used for this image backend. No weights, runtime binaries, downloader, network
client or model endpoint are added. Independent adapter code retains Apache-2.0.

## Model and licence audit

Primary materials were inspected on 2 December 2026; no weights or patient images
were downloaded. Published checkpoint sizes are metadata observations, not
locally verified hashes or memory benchmarks.

| Question | Microsoft RAD-DINO | Stanford CheXagent, original 8B |
|---|---|---|
| Exact identity | `microsoft/rad-dino`, observed revision `110cbc18d5133582e320b43d53bf5c44e410c936` | `StanfordAIMI/CheXagent-8b`, observed revision `4934e91451945c8218c267aae9c34929a7677829` |
| Architecture/output | DINOv2-derived ViT, approximately 86.6M parameters; global and patch embeddings | Approximately 8B parameter vision-language model; image-conditioned generated text and research task outputs |
| Task gap | Classification needs a trained head; segmentation/localisation needs a trained decoder. Embeddings and attention are not abnormality probabilities or validated tip locations | The original release does not establish calibrated NGT/ETT/CVC tip localisation. Generative confidence is not placement confidence |
| Licence evidence | Current model repository carries MIT; retain its copyright/licence notice when distributing covered material. Research-only intended use is separately stated in its model card | Project repository carries CC BY-NC-ND 4.0. The inspected HF 8B tree has no explicit weight licence; Apache-2.0 headers on some Python files do not establish weight rights |
| Apache-2.0 relationship | Permissive MIT material can coexist with Apache-2.0 project code while retaining applicable notices; this does not approve clinical use | Do not bundle or relicense these weights as Apache-2.0. Exact-weight rights remain unresolved; a hospital's purpose does not by itself settle the non-commercial condition |
| Published storage | Approximately 346 MB FP32 inference checkpoint; the larger repository includes additional artefacts | Seven FP32 shards; weight index declares 33,449,606,656 bytes of tensor data |
| Derived weight-only estimate | Approximately 173 MB at FP16, excluding the runtime, heads and activations | 16,724,803,328 bytes, approximately 15.58 GiB at FP16, excluding activations, KV cache and runtime |
| Hardware planning | CPU is a candidate for bounded backbone evaluation; GPU acceleration and any resource limits require measurement | Official example uses CUDA/FP16. A 24 GB GPU is a planning candidate, not a verified minimum or guaranteed fit; beam count and context affect memory |
| Offline path | Audited standard Transformers implementation, immutable local snapshot, `local_files_only=True` and offline mode | Requires reviewed/pinned custom model and processor code in addition to locally staged weights; automatic remote-code execution is inadmissible |

Sources: [RAD-DINO card](https://huggingface.co/microsoft/rad-dino),
[MIT licence](https://huggingface.co/microsoft/rad-dino/blob/main/LICENSE),
[checkpoint metadata](https://huggingface.co/microsoft/rad-dino/tree/110cbc18d5133582e320b43d53bf5c44e410c936),
[CheXagent-8b card](https://huggingface.co/StanfordAIMI/CheXagent-8b),
[8B weight index](https://huggingface.co/StanfordAIMI/CheXagent-8b/blob/4934e91451945c8218c267aae9c34929a7677829/model.safetensors.index.json),
[project licence](https://github.com/Stanford-AIMI/CheXagent/blob/main/LICENSE),
[original paper](https://arxiv.org/html/2401.12208v1), and
[Transformers offline loading](https://huggingface.co/docs/transformers/installation#offline-mode).
The current CheXagent repository helper selects a newer 3B model; its capabilities
must not be attributed to the original 8B release.

**Decision:** implement the interface without either model runtime. RAD-DINO is
a candidate for a future backbone study, requiring separate task heads,
calibration, licence notices, target-device measurements and governance receipts.
CheXagent-8b remains audit-only pending exact-weight rights clarification and
custom-code review. There is no qualified/recommended clinical model.

## Image admission and privacy

Admission requires an explicit synthetic-data declaration and a pixel-review
receipt bound to the exact input SHA-256. The current runner rejects a real or
unknown origin. A future governed pathway needs separate implementation and
qualification; a Boolean `allow_real` switch is not provided.

Record both the original file SHA-256 and the accepted pixel/raster SHA-256,
format, dimensions, projection (`AP`, `PA`, `lateral` or `unknown`), rotation and
inspiration flags, and transformations. Unknown image quality remains unknown;
this software does not infer quality from a filename or manufacture a normal
assessment. Preserve full field of view; unsupported encoding, multiple frames,
ambiguous rendering or inconsistent dimensions fail closed.

PNG text/EXIF and other unapproved metadata are rejected. DICOM is parsed through
pydicom with an explicit allowlist of image/rendering fields; identifying,
private, nested descriptive and unsupported fields are rejected, including
non-empty preambles. Admission checks metadata rather than silently declaring
the input de-identified. Only a metadata-free derived raster is exposed to a
backend or overlay. Errors must not repeat metadata values or source paths.

**Metadata stripping cannot prove zero burned-in PHI.** The receipt records a
hash-bound assertion with method and evidence reference, not an OCR guarantee.
For invented fixtures the method is construction without text, verified against
the generated bytes. Missing, failed or mismatched pixel review stops processing
before backend invocation. No model may certify its own privacy admission.
The DICOM standard explicitly distinguishes metadata confidentiality from its
Clean Pixel Data option; `BurnedInAnnotation=NO` alone is not inspection evidence.
See [DICOM PS3.15 2025d E.3.1](https://dicom.nema.org/medical/dicom/2025d/output/chtml/part15/sect_E.3.html).

## Evidence receipt contract

`CxrEvidenceReceipt` version `0.1.0` is immutable at the public boundary and
validated both structurally and semantically. Unknown versions, unrecognised
keys, non-finite values, invalid ranges, duplicate IDs, dangling references and
unbound coordinates are rejected. Canonical UTF-8 JSON uses sorted keys and
finite numbers; serialization adds no current time, random ID or local path.

| Section | Required meaning |
|---|---|
| Provenance | Input and raster SHA-256, image dimensions/format, projection, quality flags, metadata check, pixel-review assertion and transformation identity |
| Backend | Exact declared backend/model/runtime/preprocessing/head identities, execution mode, task support and output identity; no downloaded artefacts are implied |
| Tube/line signals | Separate `NGT`, `ETT`, `CVC` tip location, localisation score, source-frame bounding box and abstention status. No placement-appropriateness or safe-to-use judgement |
| Abnormality signals | Separate parenchymal/pleural labels and scores with declared score semantics. Missing/unsupported findings have no score, rather than zero |
| Visual evidence | Original accepted raster coordinate frame, overlays, optional bounded heatmaps, transform identity and digests. A heatmap is a model response, not a lesion boundary |
| Accounts | Source hash/reference, account ID, ED/ward/radiology role, explicit assertion/negation/uncertainty/not-mentioned, documentation time and recipient-availability time |
| Timeline | Distinct acquisition, report, account and action timestamps, references and unknown states; retain time basis, timezone and any shift consistently |
| Cross-references | Signal/account review prompts and action/report ordering, never diagnostic, causal, negligence or mental-state conclusions |
| Authority | `research_only`, `human_review_required`, synthetic origin, explicit abstentions, and no clinical decision fields |

The image backend receives pixels and image geometry only. It does not receive
clinical accounts or outcomes. Its `Protocol` supports deterministic test
backends; every returned value is validated before a receipt or visual is
emitted. Default behaviour is explicit backend-unavailable abstention.
An offline declaration is not a sandbox: actual future model qualification
requires process/OS egress enforcement and observed failure-injection evidence.

Scores in this increment are uncalibrated research signals. Tip localisation
confidence is not evidence that a tube is appropriately placed. Missing report
mentions are not negative findings. Comparison uses supplied structured
assertions and creates a question for a human to investigate; it does not use
an LLM to infer undocumented perceptions or communications.

## Timeline and geometry safeguards

Accept precise timezone-aware timestamps or explicit unknown values. Normalise
known instants to UTC; preserve evidence/time-basis references. Never substitute
acquisition time for report availability or knowledge of the treating team.
Partially known times remain unknown for this bounded adapter; a future bridge
can consume the existing D2 interval/clock contract rather than inventing another
temporal engine. Do not compare times from mismatched de-identification shifts.

An action preceding report availability is an ordering observation only. It is
not proof of an unsafe action, delay, missed opportunity or policy breach. Later
accounts are retained as retrospective evidence and excluded from assertions
about what was documented or available by action time. All new model outputs
remain retrospective, even when their source image predates the action.

Coordinates are normalised to the full admitted raster, origin at its upper
left, with positive-area boxes. Heatmaps have bounded dimensions and finite
values. Backends must map results into that frame and bind them to the raster
hash. The initial contract accepts identity/full-field geometry only and rejects
unmapped crops. RAD-DINO's published processor centre-crops to 518 by 518 after
resizing; this may omit a tube tip and cannot silently become a full-image
localisation result. See its
[processor configuration](https://huggingface.co/microsoft/rad-dino/blob/main/preprocessor_config.json).

Exports embed or render the accepted raster and add visible research/synthetic
review labels, boxes and optional heatmaps without a remote image reference,
script, patient text or source metadata. Exports are deterministic for the same
receipt and admitted image. They require both hash and dimensional agreement.

## Validation, integration and rollback

Implement procedural grayscale thoracic phantoms and separate synthetic NGT,
ETT and CVC line markers in `tests/fixtures/synthetic_cxr.py`. These drawings are
software fixtures, not anatomically or diagnostically validated radiographs.
CI runs without downloading weights. Tests cover determinism, schema rejection,
privacy hash binding, metadata rejection, unsupported formats, geometry,
non-finite scores, backend failure/abstention, account polarity and time ordering.

Extend existing Ruff, ty, strict basedpyright, Bandit, Vulture and branch-coverage
scopes to this optional Python package. Preserve the empty `.basedpyright`
baseline, zero allowances and 90% coverage floor. Do not change workflow YAML or
historical scientific receipts. Keep the portable skill's file tree unchanged.

Run the requested `uv run python -m tools.validate_repository` and
`uv run python -m tools.full_validation` after the locked environment is synced.
Retain a bounded receipt of actual results, dependency pins, agent review and
remaining limitations. Passing software checks does not qualify a model,
de-identification process, clinical workflow or hospital deployment.

Rollback removes only this adapter, its fixtures/schema/docs and corresponding
quality/dependency scope additions. Existing RCA evidence and historical
receipts remain unchanged. No public push, merge or release is performed by this
bounded implementation lane.
