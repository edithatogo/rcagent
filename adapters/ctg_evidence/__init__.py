"""Optional synthetic CTG digitisation; no clinical interpretation or model calls."""

from __future__ import annotations

import hashlib
import json
import math
import struct
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from io import BytesIO
from typing import Literal, TypeGuard

from tools.faw09_d2_clock import interpret_clock
from tools.json_shapes import is_array, require_object

from ._raster import Raster, draw_module, open_png
from .contracts import (
    Calibration,
    CalibrationEvidence,
    ChannelEvidence,
    CtgEvidenceReceipt,
    CtgFeatureModel,
    CtgFeatureScores,
    CtgModelInput,
    CtgModelSpec,
    CtgResult,
    PanelEvidence,
    PanelReview,
    SampleStatus,
    StickerAnnotation,
    StickerEvidence,
    TimeEvidence,
    WaveformEvidence,
)

__all__ = [
    "Calibration",
    "CtgEvidenceReceipt",
    "CtgFeatureModel",
    "CtgFeatureScores",
    "CtgModelInput",
    "CtgModelSpec",
    "CtgResult",
    "PanelReview",
    "StickerAnnotation",
    "digitize_ctg",
    "prepare_model_input",
    "receipt_bytes",
]

_PNG = b"\x89PNG\r\n\x1a\n"
_MAX_PIXELS = 4_000_000
_MAX_SAMPLES = 24_001


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def receipt_bytes(value: object) -> bytes:
    """Same canonical JSON convention as evidence_core, rejecting NaN/Infinity."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _fingerprint(value: object) -> str:
    return _digest(receipt_bytes(value))


def _finite(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _text(value: object, limit: int = 512) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        return len(value.encode("utf-8")) <= limit
    except UnicodeEncodeError:
        return False


def _point(c: Calibration, x: float, y: float) -> tuple[float, float]:
    a, b, shift_x, d, e, shift_y = c.affine
    return a * x + b * y + shift_x, d * x + e * y + shift_y


def _calibration_parameters(c: Calibration) -> dict[str, object]:
    return {
        "source_sha256": c.source_sha256,
        "paper_speed_cm_min": c.paper_speed_cm_min,
        "pixels_per_cm": c.pixels_per_cm,
        "fhr_min_bpm": c.fhr_min_bpm,
        "fhr_max_bpm": c.fhr_max_bpm,
        "x_start": c.x_start,
        "x_end": c.x_end,
        "fhr_top": c.fhr_top,
        "fhr_bottom": c.fhr_bottom,
        "toco_top": c.toco_top,
        "toco_bottom": c.toco_bottom,
        "toco_max": c.toco_max,
        "toco_units": "relative",
        "affine": c.affine,
        "confidence": c.confidence,
        "axes_visible": c.axes_visible,
        "evidence_ref": c.evidence_ref,
    }


def _calibration_errors(c: Calibration, digest: str) -> list[str]:
    if c.source_sha256 != digest:
        return ["calibration_source_mismatch"]
    if c.axes_visible is not True:
        return ["calibration_axes_cropped_or_unverified"]
    scales = (c.paper_speed_cm_min, c.pixels_per_cm, c.fhr_min_bpm, c.fhr_max_bpm)
    if any(item is None for item in scales):
        return ["calibration_missing_scale"]
    geometry = (c.x_start, c.x_end, c.fhr_top, c.fhr_bottom, c.toco_top, c.toco_bottom)
    if (
        not all(_finite(item) for item in (*scales, *geometry, c.confidence, c.toco_max))
        or len(c.affine) != 6
        or not all(_finite(item) for item in c.affine)
        or not _text(c.evidence_ref)
    ):
        return ["invalid_calibration"]
    # These guards also narrow optional scale values for strict checking.
    if (
        c.paper_speed_cm_min not in (1.0, 2.0, 3.0)
        or c.pixels_per_cm is None
        or not 1 <= c.pixels_per_cm <= 2000
        or c.fhr_min_bpm is None
        or c.fhr_max_bpm is None
        or not 0 < c.fhr_min_bpm < c.fhr_max_bpm <= 300
        or not 0 < c.toco_max <= 1000
        or not 0 <= c.x_start < c.x_end <= 4096
        or not 0 <= c.fhr_top < c.fhr_bottom <= 4096
        or not 0 <= c.toco_top < c.toco_bottom <= 4096
    ):
        return ["unsupported_calibration"]
    if c.fhr_bottom >= c.toco_top:
        return ["overlapping_channel_bands"]
    if not 0.9 <= c.confidence <= 1:
        return ["insufficient_calibration_confidence"]
    a, b, shift_x, d, e, shift_y = c.affine
    if (
        not 0.5 <= a <= 2
        or not 0.5 <= e <= 2
        or abs(b) > 0.25
        or abs(d) > 0.25
        or not 0.25 <= a * e - b * d <= 4
        or max(abs(shift_x), abs(shift_y)) > 4096
    ):
        return ["unsupported_scan_transform"]
    return []


def _timing(
    anchor: str, offset: float, correction: float, correction_ref: str | None
) -> TimeEvidence:
    if not _text(anchor) or not _finite(offset) or not 0 <= offset <= 86400:
        raise ValueError("invalid time anchor or strip offset")
    if not _finite(correction) or abs(correction) > 86400:
        raise ValueError("invalid clock correction")
    if (correction != 0 and not _text(correction_ref)) or (
        correction_ref is not None and not _text(correction_ref)
    ):
        raise ValueError("clock correction requires an evidence reference")
    clock = interpret_clock(anchor)
    start: str | None = None
    if clock["status"] == "resolved" and len(clock["windows"]) == 1:
        window = clock["windows"][0]
        utc = window["utc_start"]
        if utc is not None and window["precision"] == "second":
            try:
                adjusted = datetime.fromisoformat(utc) + timedelta(seconds=offset + correction)
                start = adjusted.astimezone(UTC).isoformat().replace("+00:00", "Z")
            except (ValueError, OverflowError):
                start = None
    return {
        "anchor": clock,
        "strip_offset_seconds": offset,
        "clock_correction_seconds": correction,
        "correction_evidence_ref": correction_ref,
        "start_utc": start,
        "status": "resolved" if start is not None else "unresolved",
    }


def _annotations(
    digest: str, stickers: tuple[StickerAnnotation, ...], panels: tuple[PanelReview, ...]
) -> tuple[list[StickerEvidence], list[PanelEvidence]]:
    if len(stickers) > 64 or len(panels) > 64:
        raise ValueError("annotation count exceeds synthetic limit")
    contemporary: list[StickerEvidence] = []
    retrospective: list[PanelEvidence] = []
    for sticker in stickers:
        if sticker.source_sha256 != digest:
            raise ValueError("sticker source mismatch")
        if (
            not _text(sticker.text, 4096)
            or not _text(sticker.recorded_at)
            or not _text(sticker.available_at)
            or sticker.author_role not in ("midwife", "obstetrician")
            or len(sticker.region) != 4
            or not all(_finite(item) for item in sticker.region)
        ):
            raise ValueError("invalid sticker annotation")
        left, top, right, bottom = sticker.region
        if not 0 <= left < right <= 4096 or not 0 <= top < bottom <= 4096:
            raise ValueError("invalid sticker region")
        contemporary.append(
            {
                "source_sha256": digest,
                "region": sticker.region,
                "text": sticker.text,
                "author_role": sticker.author_role,
                "recorded_at": interpret_clock(sticker.recorded_at),
                "available_at": interpret_clock(sticker.available_at),
                "verification": "caller_transcription_unverified",
            }
        )
    for panel in panels:
        if panel.source_sha256 != digest:
            raise ValueError("panel source mismatch")
        if not _text(panel.text, 4096) or not _text(panel.reviewed_at):
            raise ValueError("invalid panel review")
        retrospective.append(
            {
                "source_sha256": digest,
                "text": panel.text,
                "reviewed_at": interpret_clock(panel.reviewed_at),
                "verification": "caller_appraisal_unverified",
            }
        )
    return contemporary, retrospective


def _channel(
    pixels: bytes,
    width: int,
    c: Calibration,
    xs: list[float],
    top: float,
    bottom: float,
    low: float,
    high: float,
    units: Literal["bpm", "relative"],
) -> ChannelEvidence:
    values: list[float | None] = []
    states: list[SampleStatus] = []
    height = len(pixels) // (3 * width)
    for x in xs:
        runs: list[list[int]] = []
        outside = False
        for y in range(math.ceil(top), math.floor(bottom) + 1):
            scan_x, scan_y = _point(c, x, y)
            col, row = round(scan_x), round(scan_y)
            if not (0 <= col < width and 0 <= row < height):
                outside = True
                break
            at = 3 * (row * width + col)
            red, green, blue = pixels[at : at + 3]
            if max(red, green, blue) < 110 and max(red, green, blue) - min(red, green, blue) < 40:
                if not runs or y != runs[-1][-1] + 1:
                    runs.append([])
                runs[-1].append(y)
        if outside:
            values.append(None)
            states.append("ambiguous")
        elif not runs:
            values.append(None)
            states.append("missing")
        elif len(runs) != 1 or len(runs[0]) > 12 or runs[0][0] <= top or runs[0][-1] >= bottom:
            values.append(None)
            states.append("ambiguous")
        else:
            centre = sum(runs[0]) / len(runs[0])
            values.append(round(high - (centre - top) * (high - low) / (bottom - top), 6))
            states.append("observed")
    missing, ambiguous = states.count("missing"), states.count("ambiguous")
    return {
        "units": units,
        "values": values,
        "sample_status": states,
        "sample_count": len(xs),
        "missing_samples": missing,
        "ambiguous_samples": ambiguous,
        "signal_loss_percent": round(100 * (missing + ambiguous) / len(xs), 6),
        "ambiguous_percent": round(100 * ambiguous / len(xs), 6),
    }


def _overlay(image: Raster, c: Calibration, xs: list[float], wave: WaveformEvidence) -> bytes:
    overlay = image.copy()
    drawing = draw_module().Draw(overlay)
    if c.fhr_min_bpm is None or c.fhr_max_bpm is None:
        raise ValueError("overlay requires calibrated FHR axes")
    channels = (
        (wave["fhr"], c.fhr_top, c.fhr_bottom, c.fhr_min_bpm, c.fhr_max_bpm, (0, 74, 255)),
        (wave["toco"], c.toco_top, c.toco_bottom, 0.0, c.toco_max, (255, 104, 0)),
    )
    for channel, top, bottom, low, high, colour in channels:
        previous: tuple[float, float] | None = None
        for x, value in zip(xs, channel["values"], strict=True):
            if value is None:
                previous = None
                continue
            current = _point(c, x, top + (high - value) * (bottom - top) / (high - low))
            drawing.point(current, colour)
            if previous is not None:
                drawing.line([previous, current], colour, 2)
            previous = current
    output = BytesIO()
    overlay.save(output, "PNG")
    overlay.close()
    return output.getvalue()


def _finish(receipt: CtgEvidenceReceipt, overlay: bytes | None = None) -> CtgResult:
    body = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    receipt["receipt_sha256"] = _fingerprint(body)
    return CtgResult(receipt, overlay)


def digitize_ctg(
    scan: bytes,
    *,
    calibration: Calibration | None,
    data_class: str,
    time_anchor: str = "unknown",
    strip_offset_seconds: float = 0.0,
    clock_correction_seconds: float = 0.0,
    correction_evidence_ref: str | None = None,
    contemporaneous_annotations: tuple[StickerAnnotation, ...] = (),
    retrospective_panel_review: tuple[PanelReview, ...] = (),
) -> CtgResult:
    """Digitise declared synthetic PNG pixels, or return a source-bound rejection.

    A data-class declaration is an API guard, not a detector of patient content.
    No filenames, patient identifiers, external model or real-data importer are accepted.
    """
    if data_class != "generated_synthetic":
        raise ValueError("CTG adapter accepts generated synthetic inputs only")
    digest = _digest(scan)
    timing = _timing(
        time_anchor, strip_offset_seconds, clock_correction_seconds, correction_evidence_ref
    )
    stickers, panels = _annotations(digest, contemporaneous_annotations, retrospective_panel_review)
    calibration_evidence: CalibrationEvidence = {
        "status": "missing" if calibration is None else "rejected",
        "confidence": None,
        "confidence_basis": "caller_declared_not_probability",
        "parameters": None,
        "calibration_sha256": None,
    }
    receipt: CtgEvidenceReceipt = {
        "schema_version": "ctg-evidence-0.1",
        "algorithm_version": "synthetic-affine-dark-ink-0.1",
        "status": "negative_evidence",
        "reasons": [],
        "source": {
            "source_sha256": digest,
            "byte_count": len(scan),
            "media_type": "image/png" if scan.startswith(_PNG) else "unsupported",
            "data_class": "generated_synthetic",
        },
        "calibration": calibration_evidence,
        "timing": timing,
        "waveform": None,
        "model": {
            "status": "not_run",
            "reason": "no_qualified_backend",
            "model_identity": None,
            "features": {
                "baseline_bpm": None,
                "variability_bpm": None,
                "decelerations": None,
                "acidosis_risk": None,
                "risk_endpoint": None,
            },
        },
        "contemporaneous_annotations": stickers,
        "retrospective_panel_review": panels,
        "overlay": None,
        "clinical_interpretation": "disabled",
        "receipt_sha256": "",
    }
    if not scan.startswith(_PNG):
        receipt["reasons"] = ["unsupported_media"]
        return _finish(receipt)
    if len(scan) > 16_000_000 or len(scan) < 24:
        receipt["reasons"] = ["invalid_or_oversized_png"]
        return _finish(receipt)
    if calibration is None:
        receipt["reasons"] = ["calibration_missing"]
        return _finish(receipt)
    if _finite(calibration.confidence):
        calibration_evidence["confidence"] = calibration.confidence
    if reasons := _calibration_errors(calibration, digest):
        receipt["reasons"] = reasons
        return _finish(receipt)
    parameters = _calibration_parameters(calibration)
    calibration_evidence["parameters"] = parameters
    calibration_hash = _fingerprint(parameters)
    calibration_evidence["calibration_sha256"] = calibration_hash
    width, height = struct.unpack(">II", scan[16:24])
    if width < 1 or height < 1 or width * height > _MAX_PIXELS or max(width, height) > 4096:
        receipt["reasons"] = ["unsupported_raster_dimensions"]
        return _finish(receipt)
    for x in (calibration.x_start, calibration.x_end):
        for y in (calibration.fhr_top, calibration.toco_bottom):
            scan_x, scan_y = _point(calibration, x, y)
            if not 0 <= scan_x <= width - 1 or not 0 <= scan_y <= height - 1:
                receipt["reasons"] = ["calibration_outside_scan"]
                return _finish(receipt)
    for sticker in contemporaneous_annotations:
        if sticker.region[2] > width or sticker.region[3] > height:
            raise ValueError("sticker region outside scan")
    speed, px_per_cm = calibration.paper_speed_cm_min, calibration.pixels_per_cm
    low, high = calibration.fhr_min_bpm, calibration.fhr_max_bpm
    if speed is None or px_per_cm is None or low is None or high is None:
        raise ValueError("digitisation requires calibrated scales")
    pixel_rate = px_per_cm * speed / 60
    count = math.floor((calibration.x_end - calibration.x_start) / pixel_rate * 4 + 1e-8) + 1
    if not 2 <= count <= _MAX_SAMPLES:
        receipt["reasons"] = ["unsupported_sample_count"]
        return _finish(receipt)
    scan_rows = (
        math.ceil(calibration.fhr_bottom - calibration.fhr_top)
        + math.ceil(calibration.toco_bottom - calibration.toco_top)
        + 2
    )
    if count * scan_rows > 8_000_000:
        receipt["reasons"] = ["unsupported_sampling_workload"]
        return _finish(receipt)
    try:
        image = open_png(scan)
    except ImportError:
        receipt["reasons"] = ["optional_dependency_unavailable"]
        return _finish(receipt)
    except (OSError, ValueError):
        receipt["reasons"] = ["invalid_png"]
        return _finish(receipt)
    try:
        frames: object = getattr(image, "n_frames", 1)
        if image.size != (width, height) or image.mode != "RGB" or frames != 1:
            receipt["reasons"] = ["unsupported_raster_format"]
            return _finish(receipt)
        try:
            pixels = image.tobytes()
        except (OSError, ValueError):
            receipt["reasons"] = ["invalid_png"]
            return _finish(receipt)
        xs = [calibration.x_start + index * pixel_rate / 4 for index in range(count)]
        fhr = _channel(
            pixels,
            width,
            calibration,
            xs,
            calibration.fhr_top,
            calibration.fhr_bottom,
            low,
            high,
            "bpm",
        )
        toco = _channel(
            pixels,
            width,
            calibration,
            xs,
            calibration.toco_top,
            calibration.toco_bottom,
            0,
            calibration.toco_max,
            "relative",
        )
        effective_rate = round(
            pixel_rate * math.hypot(calibration.affine[0], calibration.affine[3]), 6
        )
        wave: WaveformEvidence = {
            "sample_rate_hz": 4,
            "relative_time_origin": "first_digitized_sample",
            "relative_seconds": [index / 4 for index in range(count)],
            "effective_pixel_rate_hz": effective_rate,
            "output_oversamples_pixels": effective_rate < 4,
            "fhr": fhr,
            "toco": toco,
            "waveform_sha256": "",
        }
        wave["waveform_sha256"] = _fingerprint(
            {key: value for key, value in wave.items() if key != "waveform_sha256"}
        )
        calibration_evidence["status"] = "accepted"
        receipt["waveform"] = wave
        if "observed" not in fhr["sample_status"] or "observed" not in toco["sample_status"]:
            receipt["reasons"] = ["channel_extraction_failed"]
            return _finish(receipt)
        overlay = _overlay(image, calibration, xs, wave)
        receipt["overlay"] = {
            "source_sha256": digest,
            "calibration_sha256": calibration_hash,
            "waveform_sha256": wave["waveform_sha256"],
            "overlay_sha256": _digest(overlay),
            "renderer": "Pillow/" + version("Pillow"),
            "verification": "visual_review_required",
        }
        receipt["status"] = "accepted_synthetic"
        if fhr["signal_loss_percent"] > 0 or toco["signal_loss_percent"] > 0:
            receipt["reasons"].append("partial_signal_loss")
        if wave["output_oversamples_pixels"]:
            receipt["reasons"].append("output_grid_exceeds_pixel_resolution")
        if timing["status"] == "unresolved":
            receipt["reasons"].append("absolute_time_unresolved")
        return _finish(receipt, overlay)
    finally:
        image.close()


def _number(value: object, label: str) -> float:
    if not isinstance(value, (int, float)) or not _finite(value):
        raise ValueError(f"invalid {label}")
    return float(value)


def _sequence(value: object) -> TypeGuard[Sequence[object]]:
    return isinstance(value, (list, tuple))


def _read_calibration(parameters: dict[str, object], digest: str) -> Calibration:
    """Reapply the digitisation domain checks to externally supplied receipts."""
    transform, evidence = parameters.get("affine"), parameters.get("evidence_ref")
    if not _sequence(transform) or len(transform) != 6 or not isinstance(evidence, str):
        raise ValueError("invalid CTG calibration parameters")
    calibration = Calibration(
        source_sha256=digest,
        paper_speed_cm_min=_number(parameters.get("paper_speed_cm_min"), "calibration speed"),
        pixels_per_cm=_number(parameters.get("pixels_per_cm"), "calibration pixel scale"),
        fhr_min_bpm=_number(parameters.get("fhr_min_bpm"), "calibration FHR lower axis"),
        fhr_max_bpm=_number(parameters.get("fhr_max_bpm"), "calibration FHR upper axis"),
        x_start=_number(parameters.get("x_start"), "calibration x start"),
        x_end=_number(parameters.get("x_end"), "calibration x end"),
        fhr_top=_number(parameters.get("fhr_top"), "calibration FHR top"),
        fhr_bottom=_number(parameters.get("fhr_bottom"), "calibration FHR bottom"),
        toco_top=_number(parameters.get("toco_top"), "calibration TOCO top"),
        toco_bottom=_number(parameters.get("toco_bottom"), "calibration TOCO bottom"),
        confidence=_number(parameters.get("confidence"), "calibration confidence"),
        axes_visible=parameters.get("axes_visible") is True,
        evidence_ref=evidence,
        affine=(
            _number(transform[0], "affine a"),
            _number(transform[1], "affine b"),
            _number(transform[2], "affine c"),
            _number(transform[3], "affine d"),
            _number(transform[4], "affine e"),
            _number(transform[5], "affine f"),
        ),
        toco_max=_number(parameters.get("toco_max"), "calibration TOCO range"),
    )
    comparable = {**parameters, "affine": tuple(transform)}
    if _calibration_errors(calibration, digest) or comparable != _calibration_parameters(
        calibration
    ):
        raise ValueError("invalid CTG calibration parameters")
    return calibration


def _model_channel(
    value: object, units: str, low: float, high: float
) -> tuple[tuple[float | None, ...], tuple[SampleStatus, ...]]:
    channel = require_object(value, context="CTG channel")
    samples, statuses = channel.get("values"), channel.get("sample_status")
    if (
        channel.get("units") != units
        or not is_array(samples)
        or not is_array(statuses)
        or not 2 <= len(samples) <= _MAX_SAMPLES
        or len(samples) != len(statuses)
        or type(channel.get("sample_count")) is not int
        or channel.get("sample_count") != len(samples)
    ):
        raise ValueError("invalid CTG channel dimensions or units")
    values: list[float | None] = []
    masks: list[SampleStatus] = []
    for raw, state in zip(samples, statuses, strict=True):
        if state == "observed":
            number = _number(raw, "CTG sample")
            if not low <= number <= high:
                raise ValueError("CTG sample outside calibrated axis")
            values.append(number)
            masks.append("observed")
        elif state == "missing" or state == "ambiguous":
            if raw is not None:
                raise ValueError("missing CTG sample must be null")
            values.append(None)
            masks.append("missing" if state == "missing" else "ambiguous")
        else:
            raise ValueError("invalid CTG sample status")
    missing, ambiguous = masks.count("missing"), masks.count("ambiguous")
    if "observed" not in masks:
        raise ValueError("model preparation requires observed samples in both channels")
    if (
        type(channel.get("missing_samples")) is not int
        or type(channel.get("ambiguous_samples")) is not int
        or channel.get("missing_samples") != missing
        or channel.get("ambiguous_samples") != ambiguous
        or _number(channel.get("signal_loss_percent"), "signal loss")
        != round(100 * (missing + ambiguous) / len(samples), 6)
        or _number(channel.get("ambiguous_percent"), "ambiguity")
        != round(100 * ambiguous / len(samples), 6)
    ):
        raise ValueError("CTG channel quality inconsistent with masks")
    return tuple(values), tuple(masks)


def prepare_model_input(value: object) -> CtgModelInput:
    """Copy admitted technical samples into an immutable, narrative-free request.

    This is preparation only: no resampling, imputation or model invocation.
    A future backend must qualify rate/window/rights/preprocessing independently.
    """
    receipt = require_object(value, context="CTG receipt")
    body = {key: item for key, item in receipt.items() if key != "receipt_sha256"}
    if _fingerprint(body) != receipt.get("receipt_sha256"):
        raise ValueError("CTG receipt fingerprint mismatch")
    if (
        receipt.get("schema_version") != "ctg-evidence-0.1"
        or receipt.get("algorithm_version") != "synthetic-affine-dark-ink-0.1"
        or receipt.get("clinical_interpretation") != "disabled"
        or receipt.get("status") != "accepted_synthetic"
    ):
        raise ValueError("model preparation requires accepted synthetic waveform")
    source = require_object(receipt.get("source"), context="CTG source")
    calibration = require_object(receipt.get("calibration"), context="CTG calibration")
    parameters = require_object(calibration.get("parameters"), context="CTG calibration parameters")
    overlay = require_object(receipt.get("overlay"), context="CTG overlay")
    digest = source.get("source_sha256")
    if (
        source.get("data_class") != "generated_synthetic"
        or source.get("media_type") != "image/png"
        or type(source.get("byte_count")) is not int
        or not 0 < _number(source.get("byte_count"), "CTG source size") <= 16_000_000
        or not isinstance(digest, str)
        or len(digest) != 71
        or not digest.startswith("sha256:")
        or any(char not in "0123456789abcdef" for char in digest[7:])
        or parameters.get("source_sha256") != digest
        or overlay.get("source_sha256") != digest
        or calibration.get("status") != "accepted"
        or parameters.get("axes_visible") is not True
        or not 0.9 <= _number(calibration.get("confidence"), "calibration confidence") <= 1
        or parameters.get("confidence") != calibration.get("confidence")
        or _fingerprint(parameters) != calibration.get("calibration_sha256")
        or overlay.get("calibration_sha256") != calibration.get("calibration_sha256")
    ):
        raise ValueError("CTG source or calibration binding invalid")
    admitted_calibration = _read_calibration(parameters, digest)
    wave = require_object(receipt.get("waveform"), context="CTG waveform")
    technical = {key: item for key, item in wave.items() if key != "waveform_sha256"}
    if _fingerprint(technical) != wave.get("waveform_sha256") or overlay.get(
        "waveform_sha256"
    ) != wave.get("waveform_sha256"):
        raise ValueError("CTG waveform fingerprint mismatch")
    resolution = _number(wave.get("effective_pixel_rate_hz"), "CTG pixel rate")
    if (
        type(wave.get("sample_rate_hz")) is not int
        or wave.get("sample_rate_hz") != 4
        or wave.get("relative_time_origin") != "first_digitized_sample"
        or not 0 < resolution <= 250
        or type(wave.get("output_oversamples_pixels")) is not bool
        or wave.get("output_oversamples_pixels") != (resolution < 4)
    ):
        raise ValueError("unsupported CTG sample rate or resolution")
    speed = admitted_calibration.paper_speed_cm_min
    pixel_scale = admitted_calibration.pixels_per_cm
    if speed is None or pixel_scale is None:
        raise ValueError("missing CTG calibration scale")
    pixel_rate = speed * pixel_scale / 60
    expected_resolution = round(
        pixel_rate * math.hypot(admitted_calibration.affine[0], admitted_calibration.affine[3]), 6
    )
    expected_count = (
        math.floor(
            (admitted_calibration.x_end - admitted_calibration.x_start) / pixel_rate * 4 + 1e-8
        )
        + 1
    )
    if resolution != expected_resolution:
        raise ValueError("CTG resolution inconsistent with calibration")
    low = _number(parameters.get("fhr_min_bpm"), "FHR lower axis")
    high = _number(parameters.get("fhr_max_bpm"), "FHR upper axis")
    toco_max = _number(parameters.get("toco_max"), "TOCO upper axis")
    if not 0 < low < high <= 300 or not 0 < toco_max <= 1000:
        raise ValueError("invalid CTG axes")
    fhr, fhr_masks = _model_channel(wave.get("fhr"), "bpm", low, high)
    toco, toco_masks = _model_channel(wave.get("toco"), "relative", 0, toco_max)
    times = wave.get("relative_seconds")
    if (
        len(fhr) != expected_count
        or len(fhr) != len(toco)
        or not is_array(times)
        or len(times) != len(fhr)
        or any(not _finite(item) or item != index / 4 for index, item in enumerate(times))
    ):
        raise ValueError("inconsistent CTG channel or time dimensions")
    fields = {
        "sample_rate_hz": 4,
        "fhr_bpm": fhr,
        "toco_relative": toco,
        "fhr_status": fhr_masks,
        "toco_status": toco_masks,
        "effective_pixel_rate_hz": resolution,
    }
    return CtgModelInput(4, fhr, toco, fhr_masks, toco_masks, resolution, _fingerprint(fields))
