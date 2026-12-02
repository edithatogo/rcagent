# Synthetic CTG evidence adapter

This optional adapter extracts two explicitly calibrated traces from generated
synthetic PNG strips. It returns a `CtgEvidenceReceipt` and a PNG overlay, or a
source-bound negative receipt. It does not execute a clinical model. Read the
[ADR](../../docs/adr/ctg-evidence-adapter.md) for the scientific and governance
limits, primary sources and future model-admission requirements.

The separate [reference compatibility profile](REFERENCE_COMPATIBILITY.md)
recognises the saved research design and preserves prototype receipts without
converting either contract. It keeps research mapping and clinical admission
explicitly unavailable.

## Install and exercise from a checkout

```sh
uv sync --locked --extra ctg-evidence --extra validate --extra test --extra lint --extra assurance
uv run python -m pytest tests/test_ctg_digitization.py tests/test_ctg_evidence.py -q
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
```

Base dependencies remain empty. The development `test` extra also includes
Pillow so the normal repository gate exercises the CTG fixtures. Importing `adapters.ctg_evidence` does not import
Pillow, `jsonschema`, a model runtime or a network client. Calling the digitiser
without the image extra returns `optional_dependency_unavailable` after source
and calibration checks. Image tests skip in a manually provisioned environment
without Pillow; that is not a full CTG acceptance run.

## Reproducible synthetic example

Run this Python example from the repository checkout after installing the extra:

```python
from pathlib import Path

from adapters.ctg_evidence import digitize_ctg, prepare_model_input, receipt_bytes
from tests.fixtures.synthetic_ctg import generate_ctg

strip = generate_ctg(pattern="decelerative", grid_colour="green", skew=0.04, noise=25)
result = digitize_ctg(
    strip.png,
    calibration=strip.calibration,
    data_class="generated_synthetic",
    time_anchor="2000-01-01T23:59:00+10:00",  # invented timestamp
    strip_offset_seconds=120,
    clock_correction_seconds=-30,
    correction_evidence_ref="synthetic-clock-observation-v1",
)
output = Path("quality-artifacts/ctg-demo")
output.mkdir(parents=True, exist_ok=True)
output.joinpath("scan.png").write_bytes(strip.png)
output.joinpath("receipt.json").write_bytes(receipt_bytes(result.receipt) + b"\n")
if result.overlay_png is not None:
    output.joinpath("overlay.png").write_bytes(result.overlay_png)
if result.receipt["status"] == "accepted_synthetic":
    model_input = prepare_model_input(result.receipt)  # validation/preparation only
    print(model_input.input_sha256)
print(result.receipt["status"], result.receipt["reasons"])
```

The generator's truth arrays stay in the test process and are not passed to the
digitiser. Generated labels such as `normal` and `decelerative` name analytic
patterns; they are not clinical classifications or outcome labels.

## Contract

- Supply scale and geometry explicitly. There is no assumed paper speed or FHR
  axis. Missing/cropped scales, wrong source binding, overlapping channel bands,
  low confidence and unsupported transforms produce negative evidence.
- Values are on a 4 Hz output grid. `effective_pixel_rate_hz` and
  `output_oversamples_pixels` disclose scan resolution; resampling does not create
  native physiological detail.
- `waveform.relative_seconds` starts at zero at the first extracted sample.
  `timing.start_utc` includes strip offset and evidenced clock correction. Unknown
  zones or insufficient precision leave absolute time unresolved.
- FHR is in bpm; external TOCO is in relative units. Null values and per-channel
  `missing`/`ambiguous` masks preserve extraction failures without zero filling or
  interpolation. `signal_loss_percent` is extraction unavailability, including
  ambiguous pixels; it is not a diagnosis of physiological signal loss.
- `contemporaneous_annotations` accepts separately supplied `StickerAnnotation`
  records, with source/region, role, recorded time and availability time.
  `retrospective_panel_review` accepts `PanelReview` records. Both remain
  unverified caller statements; this adapter performs no OCR of sticker text.
- `prepare_model_input` validates receipt contents and cross-field consistency,
  then creates immutable waveform/quality tuples. It excludes annotations, panel
  text, timestamps and outcomes. Digests establish internal consistency, not
  authenticity or clinical-data admission.
- `CtgFeatureModel` declares a future backend's exact revision, checkpoint hash,
  preprocessing, rate/window and endpoint. All current receipts keep model
  features null with `not_run/no_qualified_backend`. No automatic resampling or
  silent endpoint substitution occurs.
- Overlay blue marks recovered FHR and orange marks relative TOCO. Inspect the
  correspondence with the original scan; hashes bind the overlay to source,
  calibration and waveform. It is not independent evidence or clinical review.

Only caller-declared generated synthetic inputs are permitted. This declaration
cannot detect concealed patient content. PDF, unsupported raster formats and
out-of-envelope calibration receive negative evidence. Real CTG use, general
scan digitisation, foundation-model inference and clinical qualification require
separate evidence and authority; none is established by the tests here.
