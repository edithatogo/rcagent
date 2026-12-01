"""Deterministic self-contained raster/box/heatmap exports for human review."""

from __future__ import annotations

import base64
import io
from html import escape

from PIL import Image

from tools.json_shapes import JsonObject, is_array, require_object

from .contract import number, rows, text_field
from .images import CxrImage
from .receipt import CxrEvidenceReceipt


def _decimal(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _heatmap(heatmap: JsonObject, width: int, height: int) -> list[str]:
    columns, row_count = int(number(heatmap["width"])), int(number(heatmap["height"]))
    values = heatmap["values"]
    if not is_array(values):
        raise ValueError("invalid CXR heatmap values")
    cells: list[str] = []
    for index, value in enumerate(values):
        opacity = number(value) * 0.4
        if opacity == 0:
            continue
        x, y = (index % columns) * width / columns, (index // columns) * height / row_count
        cells.append(
            f'<rect class="heatmap-cell" x="{_decimal(x)}" y="{_decimal(y)}" '
            f'width="{_decimal(width / columns)}" height="{_decimal(height / row_count)}" '
            f'fill="#ef4444" fill-opacity="{_decimal(opacity)}"/>'
        )
    return cells


def export_overlay_svg(image: CxrImage, receipt: CxrEvidenceReceipt) -> bytes:
    """Export only from an exact provenance match, without external resources."""
    image.validate()
    # Revalidation protects export even if a caller bypasses a frozen dataclass.
    document = CxrEvidenceReceipt.from_document(receipt.to_dict()).to_dict()
    if document["image"] != image.provenance():
        raise ValueError("CXR overlay image hash, dimensions or provenance mismatch")
    buffer = io.BytesIO()
    raster = Image.frombytes("L", (image.width, image.height), image.pixels)
    raster.save(buffer, format="PNG", optimize=False, compress_level=9)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    width, height = image.width, image.height
    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height + 48}" '
            f'width="{width}" height="{height + 48}" role="img">'
        ),
        "<title>Synthetic CXR research signals requiring human review</title>",
        f"<desc>Receipt SHA-256 {receipt.sha256}; uncalibrated model signals are not diagnoses.</desc>",
        f'<rect width="{width}" height="48" fill="#111827"/>',
        (
            '<text x="4" y="14" fill="white" font-family="sans-serif" font-size="8">'
            "SYNTHETIC — RESEARCH ONLY</text>"
        ),
        (
            '<text x="4" y="28" fill="white" font-family="sans-serif" font-size="8">'
            "HUMAN REVIEW REQUIRED</text>"
        ),
        (
            '<text x="4" y="41" fill="white" font-family="sans-serif" font-size="7">'
            "Heatmaps are model responses, not lesion boundaries</text>"
        ),
        (
            f'<image x="0" y="48" width="{width}" height="{height}" '
            f'href="data:image/png;base64,{encoded}"/>'
        ),
        '<g transform="translate(0 48)">',
    ]
    result = document["result"]
    if result is not None:
        result = require_object(result, context="CXR overlay result")
        for group, box_key, label_key, css_class, colour in (
            ("tube_signals", "tip_box", "device", "tip-box", "#22d3ee"),
            ("abnormality_signals", "region", "label", "abnormality-box", "#fbbf24"),
        ):
            for signal in rows(result[group]):
                heatmap = signal["heatmap"]
                if heatmap is not None:
                    parts.extend(
                        _heatmap(require_object(heatmap, context="CXR heatmap"), width, height)
                    )
                box = signal[box_key]
                if box is None:
                    continue
                if not is_array(box) or len(box) != 4:
                    raise ValueError("invalid CXR overlay box")
                x0, y0, x1, y1 = (number(item) for item in box)
                label = escape(text_field(signal, label_key))
                parts.append(
                    f'<rect class="{css_class}" x="{_decimal(x0 * width)}" '
                    f'y="{_decimal(y0 * height)}" width="{_decimal((x1 - x0) * width)}" '
                    f'height="{_decimal((y1 - y0) * height)}" fill="none" '
                    f'stroke="{colour}" stroke-width="1.5"><title>{label}: '
                    "research location only</title></rect>"
                )
    parts.extend(("</g>", "</svg>"))
    return ("\n".join(parts) + "\n").encode("utf-8")
