"""Invented PDF geometry experiment, separate from the admitted CTG renderer.

The only native PDF input is created here from literal page/marker geometry.
No patient records, arbitrary external PDFs, calibration or model execution.
"""
from __future__ import annotations

import importlib.metadata
import itertools
import json
import math
import platform
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

Box = tuple[float, float, float, float]
Colour = tuple[int, int, int]
Transform = tuple[float, float, float, float, float, float]
Size = tuple[int, int]


@dataclass(frozen=True)
class PageSpec:
    media: Box
    crop: Box
    rotation: int


# Non-square, odd-sized, nonzero-origin pages distinguish all four rotations.
PAGE_SPECS = (
    PageSpec((0, 0, 121, 101), (0, 0, 121, 101), 0),
    PageSpec((-10, -20, 170, 130), (10, 0, 151, 103), 90),
    PageSpec((-70, -40, 71, 81), (-60, -30, 69, 79), 180),
    PageSpec((13, 22, 164, 143), (20, 30, 153, 137), 270),
)
ROTATIONS = (0, 90, 180, 270)
SCALES = (1, 1.25, 2)
CROPS: tuple[Box, ...] = ((0, 0, 0, 0), (7.3, 11.2, 13.1, 5.7))


def digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def markers(spec: PageSpec, index: int) -> tuple[tuple[Colour, Box], ...]:
    l, b, r, t = spec.crop
    return (
        ((255, 0, 0), (l + 2, b + 3, l + 12, b + 13)),
        ((0, 255, 0), (r - 15, b + 4, r - 3, b + 16)),
        ((0, 0, 255), (l + 5, t - 16, l + 16, t - 3)),
        ((255, 0, 255), (r - 17, t - 15, r - 4, t - 4)),
        ((0, 255, 255), (l + 36 + index * 3, b + 40, l + 51 + index * 3, b + 54)),
    )


def make_pdf() -> bytes:
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(PAGE_SPECS)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(PAGE_SPECS)} >>")
    for i, spec in enumerate(PAGE_SPECS):
        media = " ".join(map(str, spec.media))
        crop = " ".join(map(str, spec.crop))
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [{media}] /CropBox [{crop}] "
            f"/Rotate {spec.rotation} /Resources << >> /Contents {4 + 2 * i} 0 R >>"
        )
        commands = []
        for colour, (l, b, r, t) in markers(spec, i):
            rgb = " ".join(str(int(v == 255)) for v in colour)
            commands.append(f"{rgb} rg {l} {b} {r - l} {t - b} re f\n")
        content = "".join(commands)
        objects.append(f"<< /Length {len(content)} >>\nstream\n{content}endstream")
    pdf = "%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n{obj}\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    pdf += "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return pdf.encode("ascii")


def affine(box: Box, rotation: int, scale: float, crop: Box) -> tuple[Size, Transform]:
    """PDF bottom-left coordinates to raster top-left pixel *edges*.

    The crop tuple is post-rotation (left,bottom,right,top). Rounded native
    dimensions and per-edge crop rounding are part of this candidate model.
    """
    if type(rotation) is not int or rotation not in ROTATIONS:
        raise ValueError("unsupported rotation")
    if type(scale) not in (int, float) or scale not in SCALES:
        raise ValueError("unsupported scale")
    if len(box) != 4 or not all(math.isfinite(v) for v in box):
        raise ValueError("invalid box")
    l, b, r, t = box
    w, h = r - l, t - b
    if not 0 < w <= 256 or not 0 < h <= 256:
        raise ValueError("unsupported box")
    if len(crop) != 4 or not all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in crop):
        raise ValueError("invalid crop")
    rw, rh = (h, w) if rotation in (90, 270) else (w, h)
    full_w, full_h = math.ceil(rw * scale), math.ceil(rh * scale)
    sx, sy = full_w / rw, full_h / rh
    cl, cb, cr, ct = (math.ceil(v * scale) for v in crop)
    size = (full_w - cl - cr, full_h - cb - ct)
    if min(size) <= 0:
        raise ValueError("crop exceeds page dimensions")
    if rotation == 0:
        transform = (sx, 0, -sx * l - cl, 0, -sy, sy * t - ct)
    elif rotation == 90:
        transform = (0, sx, -sx * b - cl, sy, 0, -sy * l - ct)
    elif rotation == 180:
        transform = (-sx, 0, sx * r - cl, 0, sy, -sy * b - ct)
    else:
        transform = (0, -sx, sx * t - cl, -sy, 0, sy * r - ct)
    return size, transform


def expected_box(box: Box, size: Size, transform: Transform) -> Box | None:
    l, b, r, t = box
    a, c, tx, d, e, ty = transform
    points = [(a * x + c * y + tx, d * x + e * y + ty) for x, y in itertools.product((l, r), (b, t))]
    left = max(0, min(x for x, _ in points))
    top = max(0, min(y for _, y in points))
    right = min(size[0], max(x for x, _ in points))
    bottom = min(size[1], max(y for _, y in points))
    if left >= right or top >= bottom:
        return None
    return left, top, right, bottom


def run_probe(output: Path) -> dict:
    from PIL import ImageChops
    import pypdfium2 as pdfium

    output.mkdir(parents=True, exist_ok=True)
    pdf = make_pdf()
    if len(pdf) > 16_384:
        raise ValueError("fixture exceeds bounded experiment")
    (output / "geometry.pdf").write_bytes(pdf)
    versions = {n: importlib.metadata.version(n) for n in ("pypdfium2", "Pillow")}
    versions["pdfium"] = str(pdfium.PDFIUM_INFO)
    attempts = []
    with closing(pdfium.PdfDocument(pdf)) as document:
        if len(document) != len(PAGE_SPECS):
            raise ValueError("unexpected page count")
        for index, spec in enumerate(PAGE_SPECS):
            with closing(document[index]) as page:
                if (tuple(page.get_mediabox(fallback_ok=False)) != spec.media
                    or tuple(page.get_cropbox()) != spec.crop
                    or tuple(page.get_bbox()) != spec.crop
                    or page.get_rotation() != spec.rotation):
                    raise ValueError("authored geometry differs from native readback")
                for rotation, scale, crop in itertools.product(ROTATIONS, SCALES, CROPS):
                    total = (spec.rotation + rotation) % 360
                    size, transform = affine(spec.crop, total, scale, crop)
                    with closing(page.render(scale=scale, rotation=rotation, crop=crop,
                                             may_draw_forms=False, draw_annots=False)) as bitmap:
                        with closing(bitmap.to_pil()) as image:
                            channels = image.split()
                            png = BytesIO()
                            image.save(png, "PNG", compress_level=6)
                            cases = []
                            for colour, rectangle in markers(spec, index):
                                masks = [band.point([255 if val == expected else 0 for val in range(256)])
                                         for band, expected in zip(channels, colour, strict=True)]
                                mask = ImageChops.multiply(ImageChops.multiply(masks[0], masks[1]), masks[2])
                                observed = mask.getbbox()
                                expected = expected_box(rectangle, size, transform)
                                if expected is None or observed is None:
                                    error = None
                                    matched = expected is None and observed is None
                                else:
                                    error = max(abs(a - b) for a, b in zip(expected, observed, strict=True))
                                    matched = error <= 1.000001
                                cases.append({"colour_rgb": colour, "pdf_box": rectangle,
                                              "expected_pixel_edges": expected, "observed_solid_rgb_bbox": observed,
                                              "max_edge_error_px": error, "matched": matched})
                            attempts.append({"page_index": index, "intrinsic_rotation": spec.rotation,
                                             "additional_rotation": rotation, "total_rotation": total,
                                             "scale": scale, "post_rotation_crop_pt": crop,
                                             "rounded_crop_px": [math.ceil(v * scale) for v in crop],
                                             "media_box_pt": spec.media, "crop_box_pt": spec.crop,
                                             "expected_size": size, "observed_size": image.size,
                                             "pixel_edge_affine": transform, "png_sha256": digest(png.getvalue()),
                                             "rgb_sha256": digest(image.tobytes()), "markers": cases,
                                             "passed": image.mode == "RGB" and image.size == size and all(c["matched"] for c in cases)})
                            for channel in channels:
                                channel.close()
                            if rotation == 0 and scale == 1 and crop == CROPS[0]:
                                (output / f"page-{index + 1}.png").write_bytes(png.getvalue())
    result = {"schema_version": "ctg-pdf-geometry-probe-0.1-draft", "source_sha256": digest(pdf),
              "source_bytes": len(pdf), "page_count": len(PAGE_SPECS),
              "runtime": {**versions, "python": platform.python_version(), "platform": platform.platform()},
              "settings": {"may_draw_forms": False, "draw_annots": False, "png_compression": 6},
              "tolerance_px": 1.000001, "attempts": attempts,
              "passed": sum(a["passed"] for a in attempts), "failed": sum(not a["passed"] for a in attempts),
              "scope": "one authored four-page family, supplied geometry; solid RGB marker bounds only",
              "native_runtime_qualified": False, "general_pdf_admission": False,
              "clinical_interpretation": "disabled", "timeline_admission": "blocked", "model_executed": False}
    result["receipt_sha256"] = digest(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
    (output / "geometry-receipt.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    result = run_probe(Path(__file__).parent / "outputs")
    print(f"{result['passed']} passed, {result['failed']} failed")
    if result["failed"]:
        raise SystemExit(1)
