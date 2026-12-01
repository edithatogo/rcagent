# Synthetic CXR export example

These artefacts demonstrate software output from the procedural phantom and a
fixed test backend. No vision model produced the scores, and the drawing is not
a diagnostic radiograph. The apparent abnormality label and heatmap are invented
test values; they establish no relationship to actual disease.

- [Source phantom](./synthetic-phantom.png)
- [Canonical receipt](./synthetic-receipt.json)
- [Self-contained review overlay](./synthetic-overlay.svg)
- [Rendered PNG preview](./synthetic-overlay.png)

The cyan box surrounds an invented NGT-like marker end. The amber box and red
heatmap demonstrate independent abnormality-region/model-response rendering.
The full raster remains visible below the research-only header. The schema keeps
tip-localisation confidence separate from the abnormality score.

Reproduce from the locked development environment at the implementation revision:

```python
from pathlib import Path

from adapters.cxr_evidence import build_receipt, export_overlay_svg
from tests.cxr_helpers import (
    SyntheticBackend, accepted_image, evidence_context, first_row, result_document,
)
from tests.fixtures.synthetic_cxr import phantom_png

image = accepted_image(variant=0)
output = result_document(image.raster_sha256)
first_row(output, "tube_signals")["tip_box"] = [0.54, 0.84, 0.62, 0.92]
receipt = build_receipt(
    image, context=evidence_context(image), backend=SyntheticBackend(output=output),
)
folder = Path("docs/examples/cxr-evidence")
folder.mkdir(parents=True, exist_ok=True)
(folder / "synthetic-phantom.png").write_bytes(phantom_png())
(folder / "synthetic-receipt.json").write_text(receipt.to_json() + "\n", encoding="utf-8")
(folder / "synthetic-overlay.svg").write_bytes(export_overlay_svg(image, receipt))
```

The receipt's SHA-256 covers its canonical JSON body without the file's trailing
newline. File digests and the admitted raster digest are separate identities.
