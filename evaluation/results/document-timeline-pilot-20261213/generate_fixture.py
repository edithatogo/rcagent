"""Generate six explicitly invented PDF/PNG inputs from literal authored drawing data.

This is source authoring, not extraction. No model is loaded. The reference is
visible to this generator and remains absent from every later producer call.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path

import pypdfium2

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "tests/fixtures/document-timeline-pilot"


def pdf_string(value: str) -> bytes:
    return value.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def make_pdf(case: dict) -> bytes:
    commands = []
    for line in case["drawing"]:
        command = f"BT /F1 {case['font_size']} Tf 1 0 0 1 {line['x']} {line['y']} Tm (".encode()
        commands.append(command + pdf_string(line["text"]) + b") Tj ET\n")
    stream = b"".join(commands)
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 512 512] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
    ]
    raw = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(raw))
        raw += str(number).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
    xref = len(raw)
    raw += b"xref\n0 6\n0000000000 65535 f \n"
    raw += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    raw += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n" + str(xref).encode() + b"\n%%EOF\n"
    return raw


def main() -> None:
    reference = FIXTURE / "reference.json"
    records = []
    for case in json.loads(reference.read_text())["cases"]:
        pdf_path = FIXTURE / (case["id"] + ".pdf")
        png_path = FIXTURE / (case["id"] + ".png")
        pdf = make_pdf(case)
        with pdf_path.open("xb") as stream:
            stream.write(pdf)
        with pypdfium2.PdfDocument(pdf) as document:
            page = document[0]
            try:
                bitmap = page.render(scale=2, rotation=0, crop=(0, 0, 0, 0), may_draw_forms=False, draw_annots=False)
                try:
                    image = bitmap.to_pil()
                    try:
                        if image.size != (1024, 1024):
                            raise RuntimeError("unexpected generated image dimensions")
                        with png_path.open("xb") as stream:
                            image.save(stream, format="PNG")
                    finally:
                        image.close()
                finally:
                    bitmap.close()
            finally:
                page.close()
        records.append({"case_id": case["id"], "pdf": {"path": pdf_path.name, "bytes": len(pdf), "sha256": hashlib.sha256(pdf).hexdigest()}, "png": {"path": png_path.name, "bytes": png_path.stat().st_size, "sha256": hashlib.sha256(png_path.read_bytes()).hexdigest(), "decoded_dimensions": [1024, 1024]}})
    receipt = {"schema_version": "document-timeline-source-authoring-1.0", "reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(), "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "runtime": {"pypdfium2": importlib.metadata.version("pypdfium2"), "pdfium": str(pypdfium2.PDFIUM_INFO), "pillow": importlib.metadata.version("pillow")}, "files": records, "text_extraction_performed": False, "model_executed": False}
    with (FIXTURE / "authoring.json").open("x") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"authored_cases": len(records), "model_executed": False}))


if __name__ == "__main__":
    main()
