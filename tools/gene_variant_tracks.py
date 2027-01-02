"""Bounded gene/variant coordinate track validator (Track 18 CM10).

Validates a deterministic specialist-profile representation of genomic
coordinate tracks enforcing uniform reference assembly, contig, and coordinate
convention (``0-based-half-open`` or ``1-based-closed``), explicit strand
(``+``, ``-``, or unstranded ``.``), interval invariants, parent-feature
references, and non-empty feature-level provenance.

Coordinate liftover, variant effect prediction, clinical classification
(e.g. ACMG), and diagnosis are intentionally out of scope.

Emits a deterministic canonical summary, a native Mermaid ``flowchart LR``
representation, an accessible companion Markdown table, and a
permutation-invariant SHA-256 ``result_fingerprint``.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import re

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm10-gene-variant-tracks-1"
MODEL_ID = "gene-variant-tracks-v1"

VALID_ASSEMBLIES: frozenset[str] = frozenset({"GRCh37", "GRCh38", "T2T-CHM13v2.0"})
VALID_COORDINATE_CONVENTIONS: frozenset[str] = frozenset({"0-based-half-open", "1-based-closed"})
VALID_STRANDS: frozenset[str] = frozenset({"+", "-", "."})
VALID_FEATURE_KINDS: frozenset[str] = frozenset({"gene", "transcript", "exon", "cds", "variant"})

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "assembly",
        "contig",
        "coordinate_convention",
        "region_start",
        "region_end",
        "tracks",
        "limitations",
    }
)
_TRACK_KEYS: frozenset[str] = frozenset({"track_id", "label", "features"})
_FEATURE_KEYS: frozenset[str] = frozenset(
    {
        "feature_id",
        "kind",
        "label",
        "start",
        "end",
        "strand",
        "assembly",
        "contig",
        "coordinate_convention",
        "parent_feature_id",
        "source_refs",
    }
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_CONTIG_RE = re.compile(r"^[A-Za-z0-9._:-]{1,32}$")
_TRACK_ID_RE = re.compile(r"^track:[a-z][a-z0-9_]{0,63}$")
_FEAT_ID_RE = re.compile(r"^feat:[a-z][a-z0-9_]{0,63}$")


def _require_mapping(value: object, label: str, expected_keys: frozenset[str]) -> JsonObject:
    obj = require_object(value, context=label)
    if frozenset(obj.keys()) != expected_keys:
        missing = sorted(expected_keys - set(obj.keys()))
        extra = sorted(set(obj.keys()) - expected_keys)
        raise ValueError(f"{label} keys mismatch (missing={missing}, extra={extra})")
    return obj


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _require_text_list(value: object, label: str, *, allow_empty: bool = True) -> list[str]:
    if not is_array(value):
        raise ValueError(f"{label} must be a list of strings")
    items = [_require_text(item, f"{label}[]") for item in value]
    if not allow_empty and not items:
        raise ValueError(f"{label} must be a non-empty list")
    return items


def _require_int(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


def _validate_interval(
    start_raw: object,
    end_raw: object,
    convention: str,
    start_label: str,
    end_label: str,
) -> tuple[int, int, int]:
    start = _require_int(start_raw, start_label)
    end = _require_int(end_raw, end_label)
    if convention == "0-based-half-open":
        if start < 0:
            raise ValueError(f"{start_label} must be >= 0 for 0-based-half-open coordinates")
        if end <= start:
            raise ValueError(
                f"{end_label} must be > {start_label} for 0-based-half-open coordinates"
            )
        return start, end, end - start
    if start < 1:
        raise ValueError(f"{start_label} must be >= 1 for 1-based-closed coordinates")
    if end < start:
        raise ValueError(f"{end_label} must be >= {start_label} for 1-based-closed coordinates")
    return start, end, end - start + 1


def _escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _escape_mermaid_label(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ")


def _validate_feature(
    raw: object,
    *,
    assembly: str,
    contig: str,
    coordinate_convention: str,
    region_start: int,
    region_end: int,
) -> JsonObject:
    obj = _require_mapping(raw, "feature", _FEATURE_KEYS)
    feature_id = _require_text(obj["feature_id"], "feature.feature_id")
    if not _FEAT_ID_RE.match(feature_id):
        raise ValueError("feature.feature_id must match 'feat:<slug>'")
    kind = _require_text(obj["kind"], "feature.kind")
    if kind not in VALID_FEATURE_KINDS:
        raise ValueError(f"feature.kind must be one of {sorted(VALID_FEATURE_KINDS)}")
    label = _require_text(obj["label"], "feature.label")

    feat_assembly = _require_text(obj["assembly"], "feature.assembly")
    if feat_assembly != assembly:
        raise ValueError(
            f"feature.assembly {feat_assembly!r} must match top-level assembly {assembly!r}"
        )
    feat_contig = _require_text(obj["contig"], "feature.contig")
    if feat_contig != contig:
        raise ValueError(f"feature.contig {feat_contig!r} must match top-level contig {contig!r}")
    feat_convention = _require_text(obj["coordinate_convention"], "feature.coordinate_convention")
    if feat_convention != coordinate_convention:
        raise ValueError(
            f"feature.coordinate_convention {feat_convention!r} must match "
            f"top-level coordinate_convention {coordinate_convention!r}"
        )

    start, end, length = _validate_interval(
        obj["start"],
        obj["end"],
        coordinate_convention,
        "feature.start",
        "feature.end",
    )
    if start < region_start or end > region_end:
        raise ValueError(
            f"feature {feature_id!r} [{start}, {end}] lies outside region "
            f"[{region_start}, {region_end}]"
        )

    strand = _require_text(obj["strand"], "feature.strand")
    if strand not in VALID_STRANDS:
        raise ValueError(f"feature.strand must be one of {sorted(VALID_STRANDS)}")

    raw_parent = obj["parent_feature_id"]
    parent_feature_id: str | None
    if raw_parent is None:
        parent_feature_id = None
    else:
        parent_feature_id = _require_text(raw_parent, "feature.parent_feature_id")
        if not _FEAT_ID_RE.match(parent_feature_id):
            raise ValueError("feature.parent_feature_id must match 'feat:<slug>' or null")
        if parent_feature_id == feature_id:
            raise ValueError(f"feature {feature_id!r} cannot reference itself as parent")

    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "feature.source_refs", allow_empty=False))
    )
    return {
        "feature_id": feature_id,
        "kind": kind,
        "label": label,
        "start": start,
        "end": end,
        "length": length,
        "strand": strand,
        "assembly": feat_assembly,
        "contig": feat_contig,
        "coordinate_convention": feat_convention,
        "parent_feature_id": parent_feature_id,
        "source_refs": source_refs,
    }


def _render_mermaid(
    *,
    assembly: str,
    contig: str,
    coordinate_convention: str,
    tracks: list[tuple[str, str, list[JsonObject]]],
) -> str:
    lines = [
        "flowchart LR",
        f"    %% {assembly} {contig} ({coordinate_convention})",
    ]
    node_ids: dict[str, str] = {}
    node_idx = 0
    for track_idx, (_track_id, track_label, features) in enumerate(tracks):
        escaped_track = _escape_mermaid_label(track_label)
        lines.append(f'    subgraph t{track_idx}["{escaped_track}"]')
        for feat in features:
            fid = str(feat["feature_id"])
            nid = f"f{node_idx}"
            node_idx += 1
            node_ids[fid] = nid
            label = _escape_mermaid_label(str(feat["label"]))
            coord_text = f"{contig}:{feat['start']}-{feat['end']} ({feat['strand']})"
            if feat["kind"] == "variant":
                lines.append(f'        {nid}{{"{label}: {coord_text}"}}')
            else:
                lines.append(f'        {nid}["{label}: {coord_text}"]')
        lines.append("    end")

    for _track_id, _track_label, features in tracks:
        for feat in features:
            parent = feat["parent_feature_id"]
            if isinstance(parent, str) and parent in node_ids:
                src = node_ids[parent]
                dst = node_ids[str(feat["feature_id"])]
                lines.append(f"    {src} --> {dst}")
    return "\n".join(lines)


def _render_markdown_table(tracks: list[tuple[str, str, list[JsonObject]]]) -> str:
    header = (
        "| Track ID | Feature ID | Kind | Label | Contig | Start | End | Length "
        "| Strand | Assembly | Convention | Parent | Source refs |"
    )
    lines = [
        header,
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for track_id, _track_label, features in tracks:
        tid = _escape_md(track_id)
        for feat in features:
            parent = feat["parent_feature_id"]
            parent_text = "—" if parent is None else _escape_md(str(parent))
            raw_refs = feat["source_refs"]
            refs_text = (
                ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"
            )
            lines.append(
                f"| {tid} "
                f"| {_escape_md(str(feat['feature_id']))} "
                f"| {_escape_md(str(feat['kind']))} "
                f"| {_escape_md(str(feat['label']))} "
                f"| {_escape_md(str(feat['contig']))} "
                f"| {feat['start']} "
                f"| {feat['end']} "
                f"| {feat['length']} "
                f"| {_escape_md(str(feat['strand']))} "
                f"| {_escape_md(str(feat['assembly']))} "
                f"| {_escape_md(str(feat['coordinate_convention']))} "
                f"| {parent_text} "
                f"| {refs_text} |"
            )
    return "\n".join(lines)


def evaluate_gene_variant_tracks(payload: object) -> JsonObject:
    """Validate a CM10 gene/variant coordinate track fixture and return its summary."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")

    assembly = _require_text(data["assembly"], "assembly")
    if assembly not in VALID_ASSEMBLIES:
        raise ValueError(f"assembly must be one of {sorted(VALID_ASSEMBLIES)}")
    contig = _require_text(data["contig"], "contig")
    if not _CONTIG_RE.match(contig):
        raise ValueError("contig must match safe contig identifier pattern")
    coordinate_convention = _require_text(data["coordinate_convention"], "coordinate_convention")
    if coordinate_convention not in VALID_COORDINATE_CONVENTIONS:
        raise ValueError(
            f"coordinate_convention must be one of {sorted(VALID_COORDINATE_CONVENTIONS)}"
        )

    region_start, region_end, region_length = _validate_interval(
        data["region_start"],
        data["region_end"],
        coordinate_convention,
        "region_start",
        "region_end",
    )

    raw_tracks = data["tracks"]
    if not is_array(raw_tracks) or not raw_tracks:
        raise ValueError("tracks must be a non-empty list")

    tracks: list[JsonObject] = []
    typed_tracks: list[tuple[str, str, list[JsonObject]]] = []
    seen_tracks: set[str] = set()
    all_feature_ids: set[str] = set()
    all_features: list[JsonObject] = []

    for raw_track in raw_tracks:
        track_obj = _require_mapping(raw_track, "track", _TRACK_KEYS)
        track_id = _require_text(track_obj["track_id"], "track.track_id")
        if not _TRACK_ID_RE.match(track_id):
            raise ValueError("track.track_id must match 'track:<slug>'")
        if track_id in seen_tracks:
            raise ValueError(f"duplicate track_id {track_id!r}")
        seen_tracks.add(track_id)
        track_label = _require_text(track_obj["label"], "track.label")
        raw_features = track_obj["features"]
        if not is_array(raw_features) or not raw_features:
            raise ValueError(f"track {track_id!r} features must be a non-empty list")

        features: list[JsonObject] = []
        for raw_feat in raw_features:
            feat = _validate_feature(
                raw_feat,
                assembly=assembly,
                contig=contig,
                coordinate_convention=coordinate_convention,
                region_start=region_start,
                region_end=region_end,
            )
            fid = str(feat["feature_id"])
            if fid in all_feature_ids:
                raise ValueError(f"duplicate feature_id {fid!r}")
            all_feature_ids.add(fid)
            features.append(feat)
            all_features.append(feat)

        features.sort(
            key=lambda f: (
                int(f["start"]) if isinstance(f["start"], int) else 0,
                int(f["end"]) if isinstance(f["end"], int) else 0,
                str(f["feature_id"]),
            )
        )
        typed_tracks.append((track_id, track_label, features))

    for feat in all_features:
        parent = feat["parent_feature_id"]
        if isinstance(parent, str) and parent not in all_feature_ids:
            raise ValueError(f"feature.parent_feature_id {parent!r} references unknown feature")

    typed_tracks.sort(key=lambda t: t[0])
    tracks = [
        {"track_id": tid, "label": tlabel, "features": feats} for tid, tlabel, feats in typed_tracks
    ]
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    variant_count = sum(1 for f in all_features if f["kind"] == "variant")
    unstranded_feature_count = sum(1 for f in all_features if f["strand"] == ".")

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "assembly": assembly,
        "contig": contig,
        "coordinate_convention": coordinate_convention,
        "region_start": region_start,
        "region_end": region_end,
        "region_length": region_length,
        "track_count": len(tracks),
        "feature_count": len(all_features),
        "variant_count": variant_count,
        "unstranded_feature_count": unstranded_feature_count,
        "tracks": tracks,
        "mermaid_source": _render_mermaid(
            assembly=assembly,
            contig=contig,
            coordinate_convention=coordinate_convention,
            tracks=typed_tracks,
        ),
        "markdown_table": _render_markdown_table(typed_tracks),
        "limitations": limitations,
        "new_renderer_added": False,
        "liftover_performed": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
