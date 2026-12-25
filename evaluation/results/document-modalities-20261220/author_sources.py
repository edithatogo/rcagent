"""Author four invented pages using existing PDF writer and PDFium image objects."""
from __future__ import annotations
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import runpy

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PROSE = [
    "[Patient A] received 5 mg on 2026-12-20.",
    "[Patient B] did not receive 2 g on 2026-12-21.",
    '[RN A] performed "first" at 2026-12-20T09:00+00:00.',
    '[RN A] performed "second" at 2026-12-20T10:00+00:00.',
]
Y = (460, 420, 360, 320)
TABLE = [
    ["Subject", "Dose", "Unit", "Date", "Assertion"],
    ["[Patient A]", "5", "mg", "2026-12-20", "received"],
    ["[Patient B]", "2", "g", "2026-12-21", "did not receive"],
]


def descriptor(path: Path) -> dict:
    raw = path.read_bytes()
    return {"path": path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save_bytes(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)


def render(raw: bytes):
    with pdfium.PdfDocument(raw) as document:
        page = document[0]
        try:
            if len(document) != 1 or page.get_size() != (512.0, 512.0) or page.get_rotation() != 0:
                raise ValueError("authored page geometry changed")
            bitmap = page.render(scale=2, rotation=0, crop=(0, 0, 0, 0), may_draw_forms=False, draw_annots=False)
            try:
                original = bitmap.to_pil()
                try:
                    return original.convert("RGB")
                finally:
                    original.close()
            finally:
                bitmap.close()
        finally:
            page.close()


def embed(base: bytes | None, image, box: tuple[int, int, int, int]) -> bytes:
    document = pdfium.PdfDocument(base) if base is not None else pdfium.PdfDocument.new()
    page = document[0] if base is not None else document.new_page(512, 512)
    bitmap = pdfium.PdfBitmap.from_pil(image)
    try:
        item = pdfium.PdfImage.new(document)
        item.set_bitmap(bitmap)
        left, bottom, right, top = box
        item.set_matrix(pdfium.PdfMatrix(right - left, 0, 0, top - bottom, left, bottom))
        page.insert_obj(item)
        page.gen_content()
        stream = io.BytesIO()
        document.save(stream, version=14)
        return stream.getvalue()
    finally:
        bitmap.close()
        page.close()
        document.close()


def main() -> None:
    fixtures = HERE / "fixtures"
    fixtures.mkdir(exist_ok=False)
    helpers = runpy.run_path(str(ROOT / "evaluation/results/document-timeline-pilot-20261213/generate_fixture.py"), run_name="existing_pdf_author")
    drawing = [{"x": 24, "y": y, "text": text} for text, y in zip(PROSE, Y, strict=True)]
    cases = [
        {"id": "native-prose", "modality": "native-text", "reference_text": "\n".join(PROSE), "drawing": drawing, "font_size": 11},
        {"id": "image-only", "modality": "synthetic-image-only-scan", "reference_text": "\n".join(PROSE), "drawing": drawing, "font_size": 11},
        {"id": "mixed-page", "modality": "native-first-two-lines-plus-raster-last-two-lines", "reference_text": "\n".join(PROSE), "drawing": drawing, "font_size": 11},
    ]
    table_drawing = [
        {"x": x, "y": 460 - 32 * r, "text": text}
        for r, values in enumerate(TABLE)
        for x, text in zip((24, 150, 190, 230, 335), values, strict=True)
    ]
    table_drawing += [{"x": 24, "y": y, "text": text} for text, y in zip(PROSE[2:], (340, 300), strict=True)]
    cases.append({"id": "literal-table", "modality": "native-literal-table-plus-two-event-clauses",
        "reference_text": "\n".join("\t".join(row) for row in TABLE) + "\n" + "\n".join(PROSE[2:]),
        "drawing": table_drawing, "font_size": 11,
        "table": {"rows": 3, "columns": 5, "cells": [
            {"row": r, "column": c, "text": text, "authoring_x": (24,150,190,230,335)[c], "authoring_baseline_y": 460 - 32*r}
            for r, values in enumerate(TABLE) for c, text in enumerate(values)],
            "row_reference": ["\t".join(row) for row in TABLE],
            "reference_separator_convention": "One tab between literal cells; newline between rows; no inferred cell geometry."}})
    reference = {"schema_version": "document-modalities-reference-1.0",
        "data_class": "authored-synthetic-visible-development", "unique_pages": 4, "authored_style_families": 1,
        "pdf_canvas": [512,512], "page_render_scale": 2, "page_image_pixels": [1024,1024],
        "font": "Helvetica/WinAnsiEncoding; 11 canvas units",
        "text_view": "Literal field UTF-8; LF separates complete clauses/rows. No post-output repair.",
        "cases": cases, "new_docling_or_vlm_calls": 0,
        "limits": ["Image-only is an authored raster embedded in PDF, not an observed physical scan.", "No handwriting, photographs, general layouts, clinical records or held-out family.", "Table anchors are source-authoring positions, not verified glyph boxes; table structure inference is not scored."]}
    save_bytes(fixtures / "reference.json", (json.dumps(reference, indent=2) + "\n").encode())
    native = helpers["make_pdf"](cases[0])
    source_image = render(native)
    try:
        payloads = {"native-prose": native, "image-only": embed(None, source_image, (0,0,512,512))}
        crop = source_image.crop((0,260,1024,440))
        try:
            crop.save(fixtures / "mixed-source-crop.png", format="PNG")
            native_part = helpers["make_pdf"]({"drawing": drawing[:2], "font_size": 11})
            payloads["mixed-page"] = embed(native_part, crop, (0,292,512,382))
        finally:
            crop.close()
        payloads["literal-table"] = helpers["make_pdf"](cases[3])
    finally:
        source_image.close()
    records = []
    for case in cases:
        name = case["id"]
        pdf_path, png_path = fixtures / (name + ".pdf"), fixtures / (name + ".png")
        save_bytes(pdf_path, payloads[name])
        image = render(payloads[name])
        try:
            if image.size != (1024,1024):
                raise ValueError("rendered source dimensions changed")
            with png_path.open("xb") as stream:
                image.save(stream, format="PNG")
        finally:
            image.close()
        records.append({"case_id": name, "pdf": descriptor(pdf_path), "png": descriptor(png_path),
            "reference_text_sha256": hashlib.sha256(case["reference_text"].encode()).hexdigest(),
            "pdf_to_page": {"scale": 2, "pdf_origin": "bottom-left", "page_origin": "top-left", "page_width": 1024, "page_height": 1024, "rotation": 0, "crop": [0,0,0,0]}})
    receipt = {"schema_version": "document-modalities-authoring-1.0",
        "reference": descriptor(fixtures / "reference.json"), "author_script": descriptor(Path(__file__)),
        "existing_pdf_writer": descriptor(ROOT / "evaluation/results/document-timeline-pilot-20261213/generate_fixture.py"),
        "files": records, "mixed_source_crop": descriptor(fixtures / "mixed-source-crop.png"),
        "source_image_embedding": {"image-only": {"parent_page": "native-prose.png", "source_crop_pixels": [0,0,1024,1024], "pdf_box": [0,0,512,512]},
            "mixed-page": {"parent_page": "native-prose.png", "source_crop_pixels": [0,260,1024,440], "pdf_box": [0,292,512,382], "native_lines": [0,1], "raster_lines": [2,3]}},
        "runtime": {"pypdfium2": importlib.metadata.version("pypdfium2"), "pdfium": str(pdfium.PDFIUM_INFO), "pillow": importlib.metadata.version("pillow")},
        "document_extractions": 0, "ocr_recognizer_calls": 0, "docling_vlm_calls": 0}
    save_bytes(fixtures / "authoring.json", (json.dumps(receipt, indent=2) + "\n").encode())
    print(json.dumps({"authored_pages":4,"extractions":0,"ocr_calls":0,"reference_sha256":receipt["reference"]["sha256"]}))


if __name__ == "__main__":
    main()
