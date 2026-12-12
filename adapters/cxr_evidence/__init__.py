"""Optional synthetic CXR evidence adapter; no model is loaded or downloaded."""

from .adapter import build_receipt
from .backend import CxrInferenceBackend, CxrRaster
from .images import CxrImage, PixelReview, admit_image
from .overlay import export_overlay_svg
from .receipt import CxrEvidenceReceipt

__all__ = [
    "CxrEvidenceReceipt",
    "CxrImage",
    "CxrInferenceBackend",
    "CxrRaster",
    "PixelReview",
    "admit_image",
    "build_receipt",
    "export_overlay_svg",
]
