"""Small injected inference contract; importing this module loads no models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CxrRaster:
    """Metadata-free 8-bit raster; coordinates refer to the entire image."""

    width: int
    height: int
    pixels: bytes
    raster_sha256: str


class CxrInferenceBackend(Protocol):
    """Externally provisioned, offline research backend; never a clinical API.

    The identity and output are untrusted JSON until validated. A declaration
    cannot enforce egress isolation for arbitrary injected Python code.
    """

    def describe(self) -> object:
        """Return the exact identity shape in receipt.schema.json."""
        ...

    def infer(self, image: CxrRaster) -> object:
        """Return separate tube/abnormality signals bound to this raster."""
        ...
