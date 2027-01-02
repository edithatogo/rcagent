"""Bounded anatomical body-region map validator (Track 18 CM08).

Validates one concrete surface body-region annotation profile using original or
verified-licensed front/back/lateral assets, namespaced region identifiers
(``body:<slug>``), canonical anatomical names, explicit laterality and mirroring
verification, and distinct ``assessed_normal``, ``finding_present``, ``absent``,
and ``unassessed`` statuses without defaulting omitted regions to normal.

Dermatomes, dental charts, visual fields, ASIA ISNCSCI worksheets, cortical
homunculus maps, and patient-specific lesion localisation are intentionally out
of scope until dedicated source and reuse reviews exist.

Emits a deterministic canonical summary, permutation-invariant SHA-256
``result_fingerprint``, and an accessible companion Markdown table.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm08-body-region-map-1"
MODEL_ID = "clinical-body-region-map-v1"
VALID_ORIGINS: frozenset[str] = frozenset({"original", "licensed"})
VALID_PERMITTED_LICENCES: frozenset[str] = frozenset(
    {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "MIT", "Apache-2.0", "project-original"}
)
VALID_VIEWS: frozenset[str] = frozenset({"anterior", "posterior", "left_lateral", "right_lateral"})
VALID_LATERALITY: frozenset[str] = frozenset({"midline", "left", "right"})
VALID_VIEWER_SIDES: frozenset[str] = frozenset({"viewer_left", "viewer_right", "viewer_center"})
VALID_STATUSES: frozenset[str] = frozenset(
    {"assessed_normal", "finding_present", "absent", "unassessed"}
)

_TOP_KEYS: frozenset[str] = frozenset(
    {"schema_version", "fixture_id", "model_id", "asset", "regions", "limitations"}
)
_ASSET_KEYS: frozenset[str] = frozenset(
    {"asset_id", "origin", "licence", "reuse_verified", "asset_sha256", "views"}
)
_REGION_KEYS: frozenset[str] = frozenset(
    {
        "region_id",
        "name",
        "view",
        "laterality",
        "viewer_side",
        "status",
        "finding",
        "source_refs",
    }
)
_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

_ALL_VIEWS: frozenset[str] = VALID_VIEWS
_ANT_POST_LEFT: frozenset[str] = frozenset({"anterior", "posterior", "left_lateral"})
_ANT_POST_RIGHT: frozenset[str] = frozenset({"anterior", "posterior", "right_lateral"})
_ANT_LAT: frozenset[str] = frozenset({"anterior", "left_lateral", "right_lateral"})
_POST_LAT: frozenset[str] = frozenset({"posterior", "left_lateral", "right_lateral"})


@dataclass(frozen=True)
class BodyRegionSpec:
    """Canonical surface body-region definition and allowed views."""

    region_id: str
    name: str
    laterality: str
    allowed_views: frozenset[str]


BODY_REGIONS: dict[str, BodyRegionSpec] = {
    "body:head": BodyRegionSpec("body:head", "Head", "midline", _ALL_VIEWS),
    "body:neck": BodyRegionSpec("body:neck", "Neck", "midline", _ALL_VIEWS),
    "body:anterior_chest": BodyRegionSpec(
        "body:anterior_chest", "Anterior chest", "midline", _ANT_LAT
    ),
    "body:upper_back": BodyRegionSpec("body:upper_back", "Upper back", "midline", _POST_LAT),
    "body:abdomen": BodyRegionSpec("body:abdomen", "Abdomen", "midline", _ANT_LAT),
    "body:lower_back": BodyRegionSpec("body:lower_back", "Lower back", "midline", _POST_LAT),
    "body:pelvis": BodyRegionSpec("body:pelvis", "Pelvis", "midline", _ALL_VIEWS),
    "body:left_shoulder": BodyRegionSpec(
        "body:left_shoulder", "Left shoulder", "left", _ANT_POST_LEFT
    ),
    "body:right_shoulder": BodyRegionSpec(
        "body:right_shoulder", "Right shoulder", "right", _ANT_POST_RIGHT
    ),
    "body:left_upper_arm": BodyRegionSpec(
        "body:left_upper_arm", "Left upper arm", "left", _ANT_POST_LEFT
    ),
    "body:right_upper_arm": BodyRegionSpec(
        "body:right_upper_arm", "Right upper arm", "right", _ANT_POST_RIGHT
    ),
    "body:left_forearm": BodyRegionSpec(
        "body:left_forearm", "Left forearm", "left", _ANT_POST_LEFT
    ),
    "body:right_forearm": BodyRegionSpec(
        "body:right_forearm", "Right forearm", "right", _ANT_POST_RIGHT
    ),
    "body:left_hand": BodyRegionSpec("body:left_hand", "Left hand", "left", _ANT_POST_LEFT),
    "body:right_hand": BodyRegionSpec("body:right_hand", "Right hand", "right", _ANT_POST_RIGHT),
    "body:left_thigh": BodyRegionSpec("body:left_thigh", "Left thigh", "left", _ANT_POST_LEFT),
    "body:right_thigh": BodyRegionSpec("body:right_thigh", "Right thigh", "right", _ANT_POST_RIGHT),
    "body:left_lower_leg": BodyRegionSpec(
        "body:left_lower_leg", "Left lower leg", "left", _ANT_POST_LEFT
    ),
    "body:right_lower_leg": BodyRegionSpec(
        "body:right_lower_leg", "Right lower leg", "right", _ANT_POST_RIGHT
    ),
    "body:left_foot": BodyRegionSpec("body:left_foot", "Left foot", "left", _ANT_POST_LEFT),
    "body:right_foot": BodyRegionSpec("body:right_foot", "Right foot", "right", _ANT_POST_RIGHT),
}


def expected_viewer_side(view: str, laterality: str) -> str:
    """Return the canonical viewer-side label for a patient laterality on ``view``."""
    if view not in VALID_VIEWS:
        raise ValueError(f"unsupported view: {view!r}")
    if laterality not in VALID_LATERALITY:
        raise ValueError(f"unsupported laterality: {laterality!r}")
    if laterality == "midline":
        return "viewer_center"
    if view == "anterior":
        return "viewer_right" if laterality == "left" else "viewer_left"
    if view == "posterior":
        return "viewer_left" if laterality == "left" else "viewer_right"
    if view == "left_lateral":
        if laterality != "left":
            raise ValueError(f"laterality {laterality!r} is incompatible with view {view!r}")
        return "viewer_center"
    if laterality != "right":
        raise ValueError(f"laterality {laterality!r} is incompatible with view {view!r}")
    return "viewer_center"


def _require_mapping(value: object, context: str, expected_keys: frozenset[str]) -> JsonObject:
    mapping = require_object(value, context=context)
    if frozenset(mapping) != expected_keys:
        raise ValueError(f"{context} keys must equal {sorted(expected_keys)}")
    return mapping


def _require_text(value: object, context: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{context} must be a non-empty string")
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{context} must be a non-empty string")
    return stripped


def _require_enum(value: object, allowed: frozenset[str], context: str) -> str:
    text = _require_text(value, context)
    if text not in allowed:
        raise ValueError(f"{context} must be one of {sorted(allowed)}")
    return text


def _require_text_list(value: object, context: str, *, allow_empty: bool = False) -> list[str]:
    if not is_array(value):
        raise ValueError(f"{context} must be a list of non-empty strings")
    items = [_require_text(entry, f"{context}[{idx}]") for idx, entry in enumerate(value)]
    if not allow_empty and not items:
        raise ValueError(f"{context} must be non-empty")
    return items


def _escape_md(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _validate_asset(raw: object) -> tuple[JsonObject, frozenset[str]]:
    data = _require_mapping(raw, "asset", _ASSET_KEYS)
    asset_id = _require_text(data["asset_id"], "asset.asset_id")
    if not _SAFE_ID_RE.match(asset_id):
        raise ValueError("asset.asset_id must match safe identifier pattern")
    origin = _require_enum(data["origin"], VALID_ORIGINS, "asset.origin")
    licence = _require_enum(data["licence"], VALID_PERMITTED_LICENCES, "asset.licence")
    reuse_verified = data["reuse_verified"]
    if not isinstance(reuse_verified, bool) or not reuse_verified:
        raise ValueError("asset.reuse_verified must be true before asset admission")
    asset_sha256 = _require_text(data["asset_sha256"], "asset.asset_sha256")
    if not _SHA256_RE.match(asset_sha256):
        raise ValueError("asset.asset_sha256 must match sha256:<64 hex>")
    raw_views = _require_text_list(data["views"], "asset.views")
    if len(set(raw_views)) != len(raw_views):
        raise ValueError("asset.views must not contain duplicates")
    for view in raw_views:
        if view not in VALID_VIEWS:
            raise ValueError(f"asset.views contains unsupported view: {view!r}")
    views_sorted = sorted(raw_views)
    canonical: JsonObject = {
        "asset_id": asset_id,
        "origin": origin,
        "licence": licence,
        "reuse_verified": True,
        "asset_sha256": asset_sha256,
        "views": views_sorted,
    }
    return canonical, frozenset(views_sorted)


def _validate_region(raw: object, declared_views: frozenset[str]) -> JsonObject:
    data = _require_mapping(raw, "region", _REGION_KEYS)
    region_id = _require_text(data["region_id"], "region.region_id")
    if not region_id.startswith("body:"):
        raise ValueError("region.region_id must use the 'body:' namespace prefix")
    spec = BODY_REGIONS.get(region_id)
    if spec is None:
        raise ValueError(f"unknown region_id: {region_id!r}")
    name = _require_text(data["name"], "region.name")
    if name != spec.name:
        raise ValueError(f"region.name must equal canonical name {spec.name!r} for {region_id!r}")
    view = _require_enum(data["view"], VALID_VIEWS, "region.view")
    if view not in declared_views:
        raise ValueError(f"region.view {view!r} is not declared in asset.views")
    if view not in spec.allowed_views:
        raise ValueError(f"region {region_id!r} is not allowed on view {view!r}")
    laterality = _require_enum(data["laterality"], VALID_LATERALITY, "region.laterality")
    if laterality != spec.laterality:
        raise ValueError(f"region.laterality must equal {spec.laterality!r} for {region_id!r}")
    viewer_side = _require_enum(data["viewer_side"], VALID_VIEWER_SIDES, "region.viewer_side")
    expected_side = expected_viewer_side(view, laterality)
    if viewer_side != expected_side:
        raise ValueError(
            f"region.viewer_side must equal {expected_side!r} for {laterality!r} on {view!r}"
        )
    status = _require_enum(data["status"], VALID_STATUSES, "region.status")
    raw_finding = data["finding"]
    if status == "finding_present":
        finding: str | None = _require_text(raw_finding, "region.finding")
    else:
        if raw_finding is not None:
            raise ValueError(f"region.finding must be null when status is {status!r}")
        finding = None
    source_refs = sorted(
        set(
            _require_text_list(
                data["source_refs"],
                "region.source_refs",
                allow_empty=status in {"absent", "unassessed"},
            )
        )
    )
    return {
        "region_id": region_id,
        "name": spec.name,
        "view": view,
        "laterality": laterality,
        "viewer_side": viewer_side,
        "status": status,
        "finding": finding,
        "source_refs": source_refs,
    }


def _region_sort_key(row: JsonObject) -> tuple[str, str]:
    view = row["view"]
    region_id = row["region_id"]
    if not isinstance(view, str) or not isinstance(region_id, str):
        raise ValueError("region sort key requires string view and region_id")
    return (view, region_id)


def _render_markdown_table(rows: list[JsonObject]) -> str:
    lines = [
        "| Region ID | Name | View | Laterality | Viewer side | Status | Finding | Source refs |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        raw_finding = row["finding"]
        finding_text = "—" if raw_finding is None else _escape_md(str(raw_finding))
        raw_refs = row["source_refs"]
        refs_text = (
            ", ".join(_escape_md(str(item)) for item in raw_refs)
            if is_array(raw_refs) and raw_refs
            else "—"
        )
        lines.append(
            f"| {_escape_md(str(row['region_id']))} "
            f"| {_escape_md(str(row['name']))} "
            f"| {_escape_md(str(row['view']))} "
            f"| {_escape_md(str(row['laterality']))} "
            f"| {_escape_md(str(row['viewer_side']))} "
            f"| {_escape_md(str(row['status']))} "
            f"| {finding_text} "
            f"| {refs_text} |"
        )
    return "\n".join(lines)


def evaluate_body_region_map(payload: object) -> JsonObject:
    """Validate a CM08 anatomical body-region map fixture and return its summary."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")

    asset, declared_views = _validate_asset(data["asset"])
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    raw_regions = data["regions"]
    if not is_array(raw_regions) or not raw_regions:
        raise ValueError("regions must be a non-empty list")

    validated: list[JsonObject] = []
    seen_pairs: set[tuple[str, str]] = set()
    seen_ids: set[str] = set()
    for raw_region in raw_regions:
        item = _validate_region(raw_region, declared_views)
        key = _region_sort_key(item)
        if key in seen_pairs:
            raise ValueError(f"duplicate region annotation for {key[1]!r} on view {key[0]!r}")
        seen_pairs.add(key)
        seen_ids.add(key[1])
        validated.append(item)

    validated.sort(key=_region_sort_key)

    applicable_ids = sorted(
        rid for rid, spec in BODY_REGIONS.items() if spec.allowed_views & declared_views
    )
    missing_region_ids = [rid for rid in applicable_ids if rid not in seen_ids]

    assessed_normal_count = sum(1 for row in validated if row["status"] == "assessed_normal")
    finding_present_count = sum(1 for row in validated if row["status"] == "finding_present")
    absent_count = sum(1 for row in validated if row["status"] == "absent")
    unassessed_count = sum(1 for row in validated if row["status"] == "unassessed")

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "asset": asset,
        "region_count": len(validated),
        "assessed_normal_count": assessed_normal_count,
        "finding_present_count": finding_present_count,
        "absent_count": absent_count,
        "unassessed_count": unassessed_count,
        "defaulted_to_normal_count": 0,
        "missing_region_ids": missing_region_ids,
        "mirroring_verified": True,
        "regions": validated,
        "markdown_table": _render_markdown_table(validated),
        "limitations": limitations,
        "new_renderer_added": False,
        "lesion_localisation_inferred": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
