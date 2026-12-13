"""Frozen synthetic CTG PDF feasibility probe, not a general PDF adapter."""
from __future__ import annotations

import importlib
import json
import platform
from contextlib import closing
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
from pathlib import Path

SCAN_SHA = "sha256:35c7cb684b9e1967faee72b3bba4d3f4747ed649a96a6c78e9d0bdfaa7965c6c"
SAVED_RECEIPT_SHA = "sha256:0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a"
SAVED_LOGICAL_SHA = "sha256:1eea506f3c4046d2b7826fde457c04abac755fcdcf87b4c5eb01e23b5d72b6b1"
PDF_SHA = "sha256:5467c591e64a50d689614d89664056327cf8a77f32bd80b67ab9a1f536d1fe51"
SIZE = (760, 940)
BOX = (0, 0, *SIZE)
PACKAGES = {"reportlab": "4.4.9", "pypdfium2": "5.8.0", "Pillow": "12.3.0"}
PDFIUM = "149.0.7825.0"


def digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def frozen(data: bytes, expected: str, label: str) -> None:
    if type(data) is not bytes or digest(data) != expected:
        raise ValueError(f"not the frozen synthetic {label}")


def require_versions(*packages: str) -> None:
    for package in packages:
        if version(package) != PACKAGES[package]:
            raise ValueError(f"unqualified replay version of {package}")


def render_frozen_pdf(pdf: bytes, *, compression: int) -> bytes:
    """Admit only the exact invented PDF, before invoking the native parser."""
    frozen(pdf, PDF_SHA, "PDF")
    if type(compression) is not int or compression not in (1, 6):
        raise ValueError("unsupported PNG compression")
    require_versions("pypdfium2", "Pillow")
    pdfium = importlib.import_module("pypdfium2")
    if str(pdfium.PDFIUM_INFO) != PDFIUM:
        raise ValueError("unqualified PDFium runtime")
    with closing(pdfium.PdfDocument(pdf)) as document:
        if len(document) != 1:
            raise ValueError("unsupported page count")
        with closing(document[0]) as page:
            if (page.get_size() != SIZE or page.get_mediabox() != BOX
                    or page.get_cropbox() != BOX or page.get_rotation() != 0):
                raise ValueError("unsupported page geometry")
            with closing(page.render(scale=1, rotation=0, crop=(0, 0, 0, 0),
                                     may_draw_forms=False, draw_annots=False)) as bitmap:
                with closing(bitmap.to_pil()) as image:
                    if image.mode != "RGB" or image.size != SIZE:
                        raise ValueError("unsupported rendered raster")
                    out = BytesIO()
                    image.save(out, "PNG", compress_level=compression)
                    return out.getvalue()


def probe(scan: bytes, saved_receipt: bytes, *, compression: int = 6) -> tuple[bytes, bytes, dict[str, object]]:
    """Wrap the saved raster and observe exact pixel and separate file identity."""
    frozen(scan, SCAN_SHA, "scan")
    frozen(saved_receipt, SAVED_RECEIPT_SHA, "receipt")
    require_versions("Pillow", "reportlab")
    from PIL import Image
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    with Image.open(BytesIO(scan)) as image:
        if image.mode != "RGB" or image.size != SIZE:
            raise ValueError("unsupported source raster")
        original_pixels = image.tobytes()
        buffer = BytesIO()
        writer = canvas.Canvas(buffer, pagesize=SIZE, invariant=1, pageCompression=1)
        writer.drawImage(ImageReader(image), 0, 0, width=SIZE[0], height=SIZE[1], mask=None)
        writer.showPage()
        writer.save()
        pdf = buffer.getvalue()
    png = render_frozen_pdf(pdf, compression=compression)
    with Image.open(BytesIO(png)) as page:
        if page.mode != "RGB" or page.size != SIZE or page.tobytes() != original_pixels:
            raise ValueError("render is not pixel-identical to frozen scan")
    page_sha = digest(png)
    same_bytes = page_sha == SCAN_SHA
    record: dict[str, object] = {
        "schema_version": "ctg-frozen-pdf-probe-0.1-draft",
        "scope": "one frozen synthetic scan embedded in one generated PDF",
        "data_class": "generated_synthetic",
        "pdf_sha256": digest(pdf),
        "pdf_bytes": len(pdf),
        "page_png_sha256": page_sha,
        "page_png_bytes": len(png),
        "original_scan_sha256": SCAN_SHA,
        "pixel_sha256": digest(original_pixels),
        "pixel_identity_verified": True,
        "page_index": 0,
        "page_number": 1,
        "page_count": 1,
        "page_size_pt": list(SIZE),
        "media_box_pt": list(BOX),
        "crop_box_pt": list(BOX),
        "page_size_px": list(SIZE),
        "pdf_to_top_left_pixel_edges_affine": [1, 0, 0, 0, -1, SIZE[1]],
        "settings": {"scale": 1, "rotation": 0, "crop": [0, 0, 0, 0],
                     "may_draw_forms": False, "draw_annots": False,
                     "png_compression": compression},
        "runtime": {**PACKAGES, "pdfium": PDFIUM, "python": platform.python_version(),
                    "platform": platform.platform()},
        "prior_receipt_file_sha256": SAVED_RECEIPT_SHA,
        "prior_receipt_logical_sha256": SAVED_LOGICAL_SHA,
        "prior_receipt_source_matches_page": same_bytes,
        "new_digitisation_required": not same_bytes,
        "new_ctg_receipt_produced": False,
        "native_runtime_qualified": False,
        "execution_authenticated": False,
        "clinical_interpretation": "disabled",
        "timeline_admission": "blocked",
        "model_executed": False,
    }
    record["receipt_sha256"] = digest(json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
    return pdf, png, record


if __name__ == "__main__":
    root = Path(__file__).parent
    scan = (root / "source_scan.png").read_bytes()
    saved = (root / "source_receipt.json").read_bytes()
    for level in (6, 1):
        pdf, png, receipt = probe(scan, saved, compression=level)
        (root / "synthetic_ctg.pdf").write_bytes(pdf)
        (root / f"page-compression-{level}.png").write_bytes(png)
        (root / f"receipt-compression-{level}.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
