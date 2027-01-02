"""Bounded SBGN Process Description validator (Track 18 CM05).

Validates a deterministic SBGN Process Description (``SBGN-PD`` Level 1 Version
2.0) subset covering compartments, entity pool nodes, process nodes,
consumption/production/modulation arcs, and explicit unsupported glyphs.

SBGN Activity Flow (``SBGN-AF``) and Entity Relationship (``SBGN-ER``) are
distinct languages and are explicitly rejected by this profile.

Kinetic simulation, ODE solving, parameter fitting, drug-target scoring, and
clinical recommendations are intentionally out of scope.

Emits a deterministic canonical summary, a native Mermaid ``flowchart LR``
representation, an accessible companion Markdown table set, and a
permutation-invariant SHA-256 ``result_fingerprint``.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import math
import re

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm05-sbgn-process-map-1"
MODEL_ID = "sbgn-process-description-v1"
SBGN_LANGUAGE = "SBGN-PD"
SBGN_EDITION = "Level 1 Version 2.0"

VALID_ENTITY_CLASSES: frozenset[str] = frozenset(
    {
        "macromolecule",
        "simple_chemical",
        "nucleic_acid_feature",
        "complex",
        "unspecified_entity",
        "source_sink",
    }
)
VALID_PROCESS_CLASSES: frozenset[str] = frozenset(
    {
        "process",
        "omitted_process",
        "uncertain_process",
        "association",
        "dissociation",
    }
)
MODULATION_ARC_CLASSES: frozenset[str] = frozenset(
    {
        "modulation",
        "stimulation",
        "catalysis",
        "inhibition",
        "necessary_stimulation",
    }
)
VALID_ARC_CLASSES: frozenset[str] = (
    frozenset({"consumption", "production"}) | MODULATION_ARC_CLASSES
)

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "sbgn_language",
        "sbgn_edition",
        "compartments",
        "entities",
        "processes",
        "arcs",
        "unsupported_glyphs",
        "limitations",
    }
)
_COMPARTMENT_KEYS: frozenset[str] = frozenset({"compartment_id", "label", "source_refs"})
_ENTITY_KEYS: frozenset[str] = frozenset(
    {"entity_id", "label", "glyph_class", "compartment_id", "state_variables", "source_refs"}
)
_PROCESS_KEYS: frozenset[str] = frozenset(
    {"process_id", "label", "glyph_class", "compartment_id", "source_refs"}
)
_ARC_KEYS: frozenset[str] = frozenset(
    {"arc_id", "arc_class", "from_id", "to_id", "stoichiometry", "source_refs"}
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_COMP_ID_RE = re.compile(r"^comp:[a-z][a-z0-9_]{0,63}$")
_ENT_ID_RE = re.compile(r"^ent:[a-z][a-z0-9_]{0,63}$")
_PROC_ID_RE = re.compile(r"^proc:[a-z][a-z0-9_]{0,63}$")
_ARC_ID_RE = re.compile(r"^arc:[a-z][a-z0-9_]{0,63}$")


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


def _require_optional_positive_float(value: object, label: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite positive number or null")
    num = float(value)
    if not math.isfinite(num) or num <= 0.0:
        raise ValueError(f"{label} must be a finite positive number or null")
    return num


def _escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _escape_mermaid_label(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ")


def _short_mermaid_id(identifier: str) -> str:
    return identifier.replace(":", "_")


def _validate_compartment(raw: object) -> JsonObject:
    obj = _require_mapping(raw, "compartment", _COMPARTMENT_KEYS)
    comp_id = _require_text(obj["compartment_id"], "compartment.compartment_id")
    if not _COMP_ID_RE.match(comp_id):
        raise ValueError("compartment.compartment_id must match 'comp:<slug>'")
    label = _require_text(obj["label"], "compartment.label")
    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "compartment.source_refs", allow_empty=False))
    )
    return {
        "compartment_id": comp_id,
        "label": label,
        "source_refs": source_refs,
    }


def _validate_entity(raw: object, known_compartments: frozenset[str]) -> JsonObject:
    obj = _require_mapping(raw, "entity", _ENTITY_KEYS)
    entity_id = _require_text(obj["entity_id"], "entity.entity_id")
    if not _ENT_ID_RE.match(entity_id):
        raise ValueError("entity.entity_id must match 'ent:<slug>'")
    label = _require_text(obj["label"], "entity.label")
    glyph_class = _require_text(obj["glyph_class"], "entity.glyph_class")
    if glyph_class not in VALID_ENTITY_CLASSES:
        raise ValueError(f"entity.glyph_class must be one of {sorted(VALID_ENTITY_CLASSES)}")
    compartment_id = _require_text(obj["compartment_id"], "entity.compartment_id")
    if compartment_id not in known_compartments:
        raise ValueError(f"entity.compartment_id {compartment_id!r} references unknown compartment")
    state_variables = sorted(
        set(_require_text_list(obj["state_variables"], "entity.state_variables"))
    )
    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "entity.source_refs", allow_empty=False))
    )
    return {
        "entity_id": entity_id,
        "label": label,
        "glyph_class": glyph_class,
        "compartment_id": compartment_id,
        "state_variables": state_variables,
        "source_refs": source_refs,
    }


def _validate_process(raw: object, known_compartments: frozenset[str]) -> JsonObject:
    obj = _require_mapping(raw, "process", _PROCESS_KEYS)
    process_id = _require_text(obj["process_id"], "process.process_id")
    if not _PROC_ID_RE.match(process_id):
        raise ValueError("process.process_id must match 'proc:<slug>'")
    label = _require_text(obj["label"], "process.label")
    glyph_class = _require_text(obj["glyph_class"], "process.glyph_class")
    if glyph_class not in VALID_PROCESS_CLASSES:
        raise ValueError(f"process.glyph_class must be one of {sorted(VALID_PROCESS_CLASSES)}")
    raw_comp = obj["compartment_id"]
    if raw_comp is None:
        compartment_id: str | None = None
    else:
        compartment_id = _require_text(raw_comp, "process.compartment_id")
        if compartment_id not in known_compartments:
            raise ValueError(
                f"process.compartment_id {compartment_id!r} references unknown compartment"
            )
    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "process.source_refs", allow_empty=False))
    )
    return {
        "process_id": process_id,
        "label": label,
        "glyph_class": glyph_class,
        "compartment_id": compartment_id,
        "source_refs": source_refs,
    }


def _validate_arc(
    raw: object,
    entity_ids: frozenset[str],
    process_ids: frozenset[str],
) -> JsonObject:
    obj = _require_mapping(raw, "arc", _ARC_KEYS)
    arc_id = _require_text(obj["arc_id"], "arc.arc_id")
    if not _ARC_ID_RE.match(arc_id):
        raise ValueError("arc.arc_id must match 'arc:<slug>'")
    arc_class = _require_text(obj["arc_class"], "arc.arc_class")
    if arc_class not in VALID_ARC_CLASSES:
        raise ValueError(f"arc.arc_class must be one of {sorted(VALID_ARC_CLASSES)}")
    from_id = _require_text(obj["from_id"], "arc.from_id")
    to_id = _require_text(obj["to_id"], "arc.to_id")
    if from_id == to_id:
        raise ValueError(f"arc {arc_id!r} cannot be a self-loop on {from_id!r}")
    all_nodes = entity_ids | process_ids
    if from_id not in all_nodes:
        raise ValueError(f"arc.from_id {from_id!r} references unknown node")
    if to_id not in all_nodes:
        raise ValueError(f"arc.to_id {to_id!r} references unknown node")

    if arc_class == "consumption" or arc_class in MODULATION_ARC_CLASSES:
        if from_id not in entity_ids or to_id not in process_ids:
            raise ValueError(
                f"{arc_class} arc {arc_id!r} must connect entity -> process "
                f"(got {from_id!r} -> {to_id!r})"
            )
    else:
        if from_id not in process_ids or to_id not in entity_ids:
            raise ValueError(
                f"production arc {arc_id!r} must connect process -> entity "
                f"(got {from_id!r} -> {to_id!r})"
            )

    stoichiometry = _require_optional_positive_float(obj["stoichiometry"], "arc.stoichiometry")
    if arc_class in MODULATION_ARC_CLASSES and stoichiometry is not None:
        raise ValueError(f"{arc_class} arc {arc_id!r} cannot carry stoichiometry")

    source_refs = sorted(
        set(_require_text_list(obj["source_refs"], "arc.source_refs", allow_empty=False))
    )
    return {
        "arc_id": arc_id,
        "arc_class": arc_class,
        "from_id": from_id,
        "to_id": to_id,
        "stoichiometry": stoichiometry,
        "source_refs": source_refs,
    }


def _render_mermaid(
    compartments: list[JsonObject],
    entities: list[JsonObject],
    processes: list[JsonObject],
    arcs: list[JsonObject],
) -> str:
    lines = ["flowchart LR"]
    entities_by_comp: dict[str, list[JsonObject]] = {}
    for entity in entities:
        comp_id = str(entity["compartment_id"])
        entities_by_comp.setdefault(comp_id, []).append(entity)

    processes_by_comp: dict[str | None, list[JsonObject]] = {}
    for process in processes:
        raw_comp = process["compartment_id"]
        key: str | None = None if raw_comp is None else str(raw_comp)
        processes_by_comp.setdefault(key, []).append(process)

    for comp in compartments:
        comp_id = str(comp["compartment_id"])
        comp_entities = entities_by_comp.get(comp_id, [])
        comp_processes = processes_by_comp.get(comp_id, [])
        if not comp_entities and not comp_processes:
            continue
        lines.append(
            f'    subgraph {_short_mermaid_id(comp_id)}["{_escape_mermaid_label(str(comp["label"]))}"]'
        )
        for entity in comp_entities:
            sid = _short_mermaid_id(str(entity["entity_id"]))
            label = _escape_mermaid_label(str(entity["label"]))
            lines.append(f'        {sid}["{label}"]')
        for process in comp_processes:
            sid = _short_mermaid_id(str(process["process_id"]))
            label = _escape_mermaid_label(str(process["label"]))
            lines.append(f'        {sid}(["{label}"])')
        lines.append("    end")

    for process in processes_by_comp.get(None, []):
        sid = _short_mermaid_id(str(process["process_id"]))
        label = _escape_mermaid_label(str(process["label"]))
        lines.append(f'    {sid}(["{label}"])')

    for arc in arcs:
        src = _short_mermaid_id(str(arc["from_id"]))
        dst = _short_mermaid_id(str(arc["to_id"]))
        arc_class = str(arc["arc_class"])
        stoich = arc["stoichiometry"]
        if arc_class in MODULATION_ARC_CLASSES:
            lines.append(f'    {src} -.->|"{arc_class}"| {dst}')
        else:
            stoich_text = "n=unknown" if stoich is None else f"n={stoich:g}"
            lines.append(f'    {src} -->|"{arc_class} ({stoich_text})"| {dst}')

    return "\n".join(lines)


def _fmt_refs(raw_refs: object) -> str:
    return ", ".join(_escape_md(str(r)) for r in raw_refs) if is_array(raw_refs) else "—"


def _render_markdown_table(
    compartments: list[JsonObject],
    entities: list[JsonObject],
    processes: list[JsonObject],
    arcs: list[JsonObject],
) -> str:
    lines = [
        "| Compartment ID | Label | Source refs |",
        "| --- | --- | --- |",
    ]
    for comp in compartments:
        lines.append(
            f"| {_escape_md(str(comp['compartment_id']))} "
            f"| {_escape_md(str(comp['label']))} "
            f"| {_fmt_refs(comp['source_refs'])} |"
        )
    lines.extend(
        [
            "",
            "| Entity ID | Label | Class | Compartment | States | Source refs |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for entity in entities:
        raw_states = entity["state_variables"]
        states_text = (
            ", ".join(_escape_md(str(s)) for s in raw_states)
            if is_array(raw_states) and raw_states
            else "—"
        )
        lines.append(
            f"| {_escape_md(str(entity['entity_id']))} "
            f"| {_escape_md(str(entity['label']))} "
            f"| {_escape_md(str(entity['glyph_class']))} "
            f"| {_escape_md(str(entity['compartment_id']))} "
            f"| {states_text} "
            f"| {_fmt_refs(entity['source_refs'])} |"
        )
    lines.extend(
        [
            "",
            "| Process ID | Label | Class | Compartment | Source refs |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for process in processes:
        comp_text = (
            "—" if process["compartment_id"] is None else _escape_md(str(process["compartment_id"]))
        )
        lines.append(
            f"| {_escape_md(str(process['process_id']))} "
            f"| {_escape_md(str(process['label']))} "
            f"| {_escape_md(str(process['glyph_class']))} "
            f"| {comp_text} "
            f"| {_fmt_refs(process['source_refs'])} |"
        )
    lines.extend(
        [
            "",
            "| Arc ID | Class | From | To | Stoichiometry | Source refs |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for arc in arcs:
        arc_class = str(arc["arc_class"])
        stoich = arc["stoichiometry"]
        if arc_class in MODULATION_ARC_CLASSES:
            stoich_text = "—"
        elif stoich is None:
            stoich_text = "unknown"
        else:
            stoich_text = f"{stoich:g}"
        lines.append(
            f"| {_escape_md(str(arc['arc_id']))} "
            f"| {_escape_md(arc_class)} "
            f"| {_escape_md(str(arc['from_id']))} "
            f"| {_escape_md(str(arc['to_id']))} "
            f"| {stoich_text} "
            f"| {_fmt_refs(arc['source_refs'])} |"
        )
    return "\n".join(lines)


def evaluate_sbgn_process_map(payload: object) -> JsonObject:
    """Validate a CM05 SBGN-PD biochemical process fixture and return its summary."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")
    if data["sbgn_language"] != SBGN_LANGUAGE:
        raise ValueError(f"sbgn_language must equal {SBGN_LANGUAGE!r}")
    if data["sbgn_edition"] != SBGN_EDITION:
        raise ValueError(f"sbgn_edition must equal {SBGN_EDITION!r}")

    raw_comps = data["compartments"]
    if not is_array(raw_comps):
        raise ValueError("compartments must be a list")
    compartments: list[JsonObject] = []
    comp_ids: set[str] = set()
    for raw_comp in raw_comps:
        item = _validate_compartment(raw_comp)
        cid = str(item["compartment_id"])
        if cid in comp_ids:
            raise ValueError(f"duplicate compartment_id {cid!r}")
        comp_ids.add(cid)
        compartments.append(item)
    compartments.sort(key=lambda c: str(c["compartment_id"]))
    frozen_comp_ids = frozenset(comp_ids)

    raw_entities = data["entities"]
    if not is_array(raw_entities) or not raw_entities:
        raise ValueError("entities must be a non-empty list")
    entities: list[JsonObject] = []
    ent_ids: set[str] = set()
    for raw_ent in raw_entities:
        item = _validate_entity(raw_ent, frozen_comp_ids)
        eid = str(item["entity_id"])
        if eid in ent_ids:
            raise ValueError(f"duplicate entity_id {eid!r}")
        ent_ids.add(eid)
        entities.append(item)
    entities.sort(key=lambda e: str(e["entity_id"]))
    frozen_ent_ids = frozenset(ent_ids)

    raw_processes = data["processes"]
    if not is_array(raw_processes) or not raw_processes:
        raise ValueError("processes must be a non-empty list")
    processes: list[JsonObject] = []
    proc_ids: set[str] = set()
    for raw_proc in raw_processes:
        item = _validate_process(raw_proc, frozen_comp_ids)
        pid = str(item["process_id"])
        if pid in proc_ids:
            raise ValueError(f"duplicate process_id {pid!r}")
        proc_ids.add(pid)
        processes.append(item)
    processes.sort(key=lambda p: str(p["process_id"]))
    frozen_proc_ids = frozenset(proc_ids)

    raw_arcs = data["arcs"]
    if not is_array(raw_arcs):
        raise ValueError("arcs must be a list")
    arcs: list[JsonObject] = []
    arc_ids: set[str] = set()
    for raw_arc in raw_arcs:
        item = _validate_arc(raw_arc, frozen_ent_ids, frozen_proc_ids)
        aid = str(item["arc_id"])
        if aid in arc_ids:
            raise ValueError(f"duplicate arc_id {aid!r}")
        arc_ids.add(aid)
        arcs.append(item)
    arcs.sort(key=lambda a: str(a["arc_id"]))

    unsupported_glyphs = sorted(
        set(_require_text_list(data["unsupported_glyphs"], "unsupported_glyphs"))
    )
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    consumption_arc_count = sum(1 for a in arcs if a["arc_class"] == "consumption")
    production_arc_count = sum(1 for a in arcs if a["arc_class"] == "production")
    modulation_arc_count = sum(1 for a in arcs if a["arc_class"] in MODULATION_ARC_CLASSES)
    unknown_stoichiometry_count = sum(
        1
        for a in arcs
        if a["arc_class"] in {"consumption", "production"} and a["stoichiometry"] is None
    )

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "sbgn_language": SBGN_LANGUAGE,
        "sbgn_edition": SBGN_EDITION,
        "compartment_count": len(compartments),
        "entity_count": len(entities),
        "process_count": len(processes),
        "arc_count": len(arcs),
        "consumption_arc_count": consumption_arc_count,
        "production_arc_count": production_arc_count,
        "modulation_arc_count": modulation_arc_count,
        "unknown_stoichiometry_count": unknown_stoichiometry_count,
        "defaulted_to_one_count": 0,
        "unsupported_glyphs": unsupported_glyphs,
        "unsupported_glyph_count": len(unsupported_glyphs),
        "compartments": compartments,
        "entities": entities,
        "processes": processes,
        "arcs": arcs,
        "mermaid_source": _render_mermaid(compartments, entities, processes, arcs),
        "markdown_table": _render_markdown_table(compartments, entities, processes, arcs),
        "limitations": limitations,
        "new_renderer_added": False,
        "simulation_performed": False,
        "kinetic_fitting_performed": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
