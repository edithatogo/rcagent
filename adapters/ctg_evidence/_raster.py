"""Lazy, checked Pillow boundary, keeping the dependency out of base imports."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from importlib import import_module
from io import BytesIO
from typing import Protocol, runtime_checkable
from warnings import catch_warnings, simplefilter

Colour = tuple[int, int, int]
Point = tuple[float, float]


@runtime_checkable
class Raster(Protocol):
    @property
    def size(self) -> tuple[int, int]: ...

    @property
    def mode(self) -> str: ...

    def tobytes(self) -> bytes: ...

    def save(self, _fp: BytesIO, _image_format: str, /) -> None: ...

    def copy(self) -> Raster: ...

    def close(self) -> None: ...


@runtime_checkable
class Images(Protocol):
    DecompressionBombError: type[Exception]
    DecompressionBombWarning: type[Warning]

    def new(self, _mode: str, _size: tuple[int, int], _color: Colour, /) -> Raster: ...

    def open(
        self, _fp: BytesIO, _mode: str = "r", _formats: list[str] | None = None, /
    ) -> Raster: ...


class Drawing(Protocol):
    def line(self, _xy: Sequence[Point], _fill: Colour, _width: int = 1, /) -> None: ...

    def point(self, _xy: Point, _fill: Colour, /) -> None: ...

    def text(self, _xy: Point, _text: str, _fill: Colour, /) -> None: ...


@runtime_checkable
class Drawings(Protocol):
    Draw: Callable[[Raster], Drawing]


def image_module() -> Images:
    module = import_module("PIL.Image")
    if not isinstance(module, Images):
        raise RuntimeError("unsupported Pillow image interface")
    return module


def draw_module() -> Drawings:
    module = import_module("PIL.ImageDraw")
    if not isinstance(module, Drawings):
        raise RuntimeError("unsupported Pillow drawing interface")
    return module


def open_png(data: bytes) -> Raster:
    """Keep Pillow's resource guards enabled, promoting its warning to rejection."""
    module = image_module()
    with catch_warnings():
        simplefilter("error", module.DecompressionBombWarning)
        try:
            return module.open(BytesIO(data), "r", ["PNG"])
        except (module.DecompressionBombError, module.DecompressionBombWarning) as exc:
            raise ValueError("PNG exceeds decoder resource limits") from exc
