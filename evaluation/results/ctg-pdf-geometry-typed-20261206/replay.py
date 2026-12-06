"""Repeat the typed native geometry profile against the exact archived experiment."""

from __future__ import annotations

import argparse
import itertools
import json
from hashlib import sha256
from pathlib import Path

from adapters.ctg_evidence.pdf_geometry import plan_geometry_page, verify_geometry_binding
from adapters.ctg_evidence.pdf_raster import render_frozen_geometry_page

ROOT = Path(__file__).resolve().parents[3]
REFERENCE_SHA256 = "d8e1b14807f9732ba2dae76b2d80c5388c08cd0fe5d188061a5121a5625205c5"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.reference.read_bytes()
    if sha256(raw).hexdigest() != REFERENCE_SHA256:
        raise ValueError("unexpected archived reference receipt")
    prior = json.loads(raw)["attempts"]
    if len(prior) != 96:
        raise ValueError("incomplete reference matrix")
    pdf = (ROOT / "tests/fixtures/ctg_pdf_geometry/geometry.pdf").read_bytes()
    result = []
    settings = itertools.product(range(4), (0, 90, 180, 270), (1, 1.25, 2), ("none", "asymmetric"))
    for (index, rotation, scale, crop), expected in zip(settings, prior, strict=True):
        kwargs = dict(page_index=index, rotation=rotation, scale=scale, crop_profile=crop)
        plan = plan_geometry_page(pdf, **kwargs)
        if (
            plan.transform != tuple(expected["pixel_edge_affine"])
            or plan.size != tuple(expected["observed_size"])
            or plan.expected_png_sha256 != expected["png_sha256"]
        ):
            raise ValueError("geometry plan differs from archived attempt")
        render = render_frozen_geometry_page(pdf, **kwargs)
        if render.png is None:
            raise ValueError(f"render failed: {render.receipt['reason']}")
        verify_geometry_binding(pdf, render.png, render.receipt, **kwargs)
        result.append(render.receipt)
    output = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
    args.output.write_bytes(output)
    print(f"{len(result)} native renders and binding replays; SHA-256 {sha256(output).hexdigest()}")


if __name__ == "__main__":
    main()
