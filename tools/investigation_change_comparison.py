"""Read-only attributed comparison over one replay-valid synthetic SEIPS view."""

from __future__ import annotations

import argparse
import json
import string
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

from tools.evidence_core import fingerprint
from tools.investigation_factors import factor_identifiers, factor_typed_id
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_NODES,
    MAX_VIEW_BYTES,
    entity_index,
    json_object,
    text,
)
from tools.investigation_seips import verify_seips_view
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

MAX_MARKDOWN_BYTES = MAX_VIEW_BYTES
SELECTION_VERSION = "change-comparison-selection-1"
CLAIM_FIELDS = {"author_role_id", "basis_statement_ids", "counterevidence_statement_ids"}
OBSERVATION_LIMITATION = (
    "No structured snapshot observation window is supplied by this SEIPS profile."
)
Indexed = dict[str, tuple[str, JsonObject]]


class Claim(TypedDict):
    author_role_id: str
    basis_statement_ids: list[str]
    counterevidence_statement_ids: list[str]
    uncertainty: str | None


class Incident(Claim):
    snapshot_id: str


class Baseline(Incident):
    id: str
    label: str
    kind: str


class Pair(Claim):
    id: str
    baseline_id: str
    incident_placement_id: str | None
    baseline_placement_id: str | None
    assessment_statement_ids: list[str]


class Selection(TypedDict):
    incident: Incident
    baselines: list[Baseline]
    rows: list[Pair]


def _shape(row: JsonObject, required: set[str], context: str, *, claim: bool = True) -> None:
    optional: set[str] = {"uncertainty"} if claim else set()
    fields = required | CLAIM_FIELDS if claim else required
    if not fields <= set(row) or not set(row) <= fields | optional:
        raise ValueError(f"{context} fields are invalid or incomplete")


def _statements(value: object, context: str, indexed: Indexed) -> list[str]:
    if not is_array(value) or len(value) > MAX_EDGES:
        raise ValueError(f"{context} must be a bounded array")
    identifiers = factor_identifiers(value, context)
    return [factor_typed_id(identity, "statements", indexed) for identity in identifiers]


def _claim(row: JsonObject, indexed: Indexed) -> Claim:
    return {
        "author_role_id": factor_typed_id(row["author_role_id"], "roles", indexed),
        "basis_statement_ids": _statements(
            row["basis_statement_ids"], "basis_statement_ids", indexed
        ),
        "counterevidence_statement_ids": _statements(
            row["counterevidence_statement_ids"], "counterevidence_statement_ids", indexed
        ),
        "uncertainty": text(row["uncertainty"], "uncertainty") if "uncertainty" in row else None,
    }


def _rows(value: object, context: str, limit: int) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    rows = [require_object(row, context=context) for row in value]
    identities = [text(row.get("id"), f"{context} id") for row in rows]
    if len(identities) != len(set(identities)):
        raise ValueError(f"duplicate {context} id")
    return rows


def _placement_id(value: object, snapshot_id: str, placements: dict[str, JsonObject]) -> str | None:
    if value is None:
        return None
    identity = text(value, "placement reference")
    if identity not in placements or placements[identity]["snapshot_id"] != snapshot_id:
        raise ValueError("placement must belong to its designated snapshot")
    return identity


def _selection(
    supplied: JsonObject,
    source_view: JsonObject,
    snapshots: dict[str, JsonObject],
    placements: dict[str, JsonObject],
    indexed: Indexed,
) -> Selection:
    _shape(
        supplied,
        {"schema_version", "source_view_fingerprint", "incident", "baselines", "rows"},
        "selection",
        claim=False,
    )
    if supplied["schema_version"] != SELECTION_VERSION:
        raise ValueError("unsupported change comparison selection version")
    if (
        text(supplied["source_view_fingerprint"], "source view fingerprint")
        != source_view["view_fingerprint"]
    ):
        raise ValueError("selection source view fingerprint mismatch")
    incident_row = require_object(supplied["incident"], context="incident")
    _shape(incident_row, {"snapshot_id"}, "incident")
    incident_id = text(incident_row["snapshot_id"], "incident snapshot_id")
    if incident_id not in snapshots:
        raise ValueError("incident references an unknown snapshot")
    incident: Incident = {"snapshot_id": incident_id, **_claim(incident_row, indexed)}
    baselines: list[Baseline] = []
    for row in _rows(supplied["baselines"], "baseline", MAX_NODES):
        _shape(row, {"id", "label", "snapshot_id", "kind"}, "baseline")
        snapshot_id = text(row["snapshot_id"], "baseline snapshot_id")
        if snapshot_id not in snapshots or snapshot_id == incident_id:
            raise ValueError("baseline must name a known snapshot distinct from the incident")
        kind = text(row["kind"], "baseline kind")
        if kind not in {"prior", "typical", "designed"}:
            raise ValueError("baseline kind must be prior, typical or designed")
        baselines.append(
            {
                "id": text(row["id"], "baseline id"),
                "label": text(row["label"], "baseline label"),
                "snapshot_id": snapshot_id,
                "kind": kind,
                **_claim(row, indexed),
            }
        )
    if not baselines:
        raise ValueError("at least one explicit baseline is required")
    baseline_index = {row["id"]: row for row in baselines}
    pairs: list[Pair] = []
    for row in _rows(supplied["rows"], "pair row", MAX_EDGES):
        _shape(
            row,
            {
                "id",
                "baseline_id",
                "incident_placement_id",
                "baseline_placement_id",
                "assessment_statement_ids",
            },
            "pair row",
        )
        baseline_id = text(row["baseline_id"], "pair baseline_id")
        if baseline_id not in baseline_index:
            raise ValueError("pair references an unknown baseline")
        incident_placement = _placement_id(row["incident_placement_id"], incident_id, placements)
        baseline_placement = _placement_id(
            row["baseline_placement_id"], baseline_index[baseline_id]["snapshot_id"], placements
        )
        if incident_placement is None and baseline_placement is None:
            raise ValueError("a pair must select at least one placement")
        if (
            incident_placement is not None
            and baseline_placement is not None
            and placements[incident_placement]["kind"] != placements[baseline_placement]["kind"]
        ):
            raise ValueError("paired placements must have the same supplied kind")
        pairs.append(
            {
                "id": text(row["id"], "pair id"),
                "baseline_id": baseline_id,
                "incident_placement_id": incident_placement,
                "baseline_placement_id": baseline_placement,
                "assessment_statement_ids": _statements(
                    row["assessment_statement_ids"], "assessment_statement_ids", indexed
                ),
                **_claim(row, indexed),
            }
        )
    return {"incident": incident, "baselines": baselines, "rows": pairs}


def _value_text(value: object) -> str:
    return (
        value
        if isinstance(value, str)
        else json.dumps(value, allow_nan=False, ensure_ascii=False, sort_keys=True)
    )


def _cell(value: object) -> str:
    value_text = _value_text(value).replace("\r\n", "\n").replace("\r", "\n")
    return "".join(
        "<br>"
        if char == "\n"
        else f"&#{ord(char)};"
        if char in string.punctuation or char == "\t"
        else char
        for char in value_text
    )


def _table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(_cell(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def _fields(row: JsonObject) -> str:
    return "\n".join(key + ": " + _value_text(value) for key, value in sorted(row.items()))


def _source_fields(row: JsonObject) -> str:
    return _fields(
        {
            **row,
            "screening_state": row.get("screening_state", "not supplied"),
            "late": row.get("late", "not supplied"),
        }
    )


def _entity_statements(identity: str, indexed: Indexed) -> set[str]:
    collection, row = indexed[identity]
    if collection == "statements":
        return {identity}
    if collection in {"factors", "outcomes"} and "statement_id" in row:
        return {text(row["statement_id"], "canonical statement reference")}
    return set()


def _source_statements(row: JsonObject, indexed: Indexed) -> set[str]:
    identities = set(factor_identifiers(row["basis_statement_ids"], "source basis"))
    if "work_system_statement_id" in row:
        identities.add(text(row["work_system_statement_id"], "work system statement"))
    if "canonical_id" in row:
        identities.update(
            _entity_statements(text(row["canonical_id"], "canonical identity"), indexed)
        )
    return identities


def _source_evidence(row: JsonObject, indexed: Indexed) -> set[str]:
    if "canonical_id" not in row:
        return set()
    collection, entity = indexed[text(row["canonical_id"], "canonical identity")]
    return (
        set(factor_identifiers(entity["evidence_ids"], "outcome evidence"))
        if collection == "outcomes"
        else set()
    )


def _placement_description(
    identity: str | None, placements: dict[str, JsonObject], indexed: Indexed
) -> str:
    if identity is None:
        return "No placement selected; unresolved. This does not establish absence."
    placement = placements[identity]
    canonical_id = text(placement["canonical_id"], "canonical identity")
    collection, entity = indexed[canonical_id]
    parts = [
        f"Placement: {identity}; snapshot: {placement['snapshot_id']}; supplied kind: {placement['kind']}",
        f"Canonical {collection}:\n" + _fields(entity),
    ]
    for statement_id in sorted(_entity_statements(canonical_id, indexed)):
        if statement_id != canonical_id:
            parts.append("Bound statement:\n" + _fields(indexed[statement_id][1]))
    return "\n".join(parts)


def _claim_row(identity: str, claim: Claim) -> list[object]:
    return [
        identity,
        claim["author_role_id"],
        claim["basis_statement_ids"],
        claim["counterevidence_statement_ids"],
        claim["uncertainty"] if claim["uncertainty"] is not None else "not supplied",
    ]


def _statement_rows(identities: set[str], indexed: Indexed) -> list[list[object]]:
    rows: list[list[object]] = []
    for identity in sorted(identities):
        statement = indexed[identity][1]
        provenance = require_object(statement["provenance"], context="statement provenance")
        source = indexed[text(provenance["source_id"], "statement source")][1]
        context = {
            key: value
            for key, value in statement.items()
            if key not in {"statement_id", "kind", "text"}
        }
        context.setdefault("withdrawn", "not supplied")
        context.setdefault("uncertainty", "not supplied")
        rows.append(
            [
                identity,
                statement["kind"],
                statement["text"],
                _fields(context),
                _source_fields(source),
            ]
        )
    return rows


def _source_time_context(identities: set[str], evidence_ids: set[str], indexed: Indexed) -> str:
    if not identities and not evidence_ids:
        return "No statement or direct outcome evidence source/timestamp selected."
    parts: list[str] = []
    for identity in sorted(identities):
        provenance = require_object(
            indexed[identity][1]["provenance"], context="statement provenance"
        )
        parts.append(
            f"Statement {identity}; source {provenance['source_id']}; statement recorded_at {provenance['recorded_at']}"
        )
    for identity in sorted(evidence_ids):
        evidence = indexed[identity][1]
        source = indexed[text(evidence["source_id"], "evidence source")][1]
        parts.append(
            f"Outcome evidence {identity}; source {source['source_id']}; source acquired_at {source['acquired_at']}"
        )
    return "\n".join(parts)


def _timeline_section(
    reading: JsonObject, spec: JsonObject, selected_snapshots: set[str]
) -> list[str]:
    sections = ["## Supplied D2 clocks", OBSERVATION_LIMITATION]
    if reading["timeline"] is None:
        return [*sections, "No D2 event clocks are supplied in this source view."]
    timeline = require_object(reading["timeline"], context="replayed D2 timeline")
    journey = require_object(spec["journey"], context="replayed journey")
    events = {text(row["id"], "D2 event identity"): row for row in object_rows(timeline["events"])}
    rows: list[list[object]] = []
    for step in sorted(object_rows(journey["steps"]), key=lambda row: text(row["id"], "step id")):
        if step["snapshot_id"] not in selected_snapshots:
            continue
        event = events[text(step["timeline_event_id"], "D2 event reference")]
        rows.append(
            [
                step["snapshot_id"],
                step["id"],
                event["id"],
                event["event_time"],
                event["recording_time"],
                event["availability"],
            ]
        )
    sections.extend(
        [
            "Event, recording and recipient-availability clocks retain their source labels, uncertainty and disagreement. They are not snapshot observation windows. Step order, interfaces and display_order are not additional temporal evidence. Complete D2 inputs, witnesses, assertions, amendments and pair results remain in the appendix.",
            _table(
                [
                    "Snapshot ID",
                    "Journey step ID",
                    "D2 event ID",
                    "Event clock",
                    "Recording clock",
                    "Recipient availability clocks",
                ],
                rows,
            ),
            _table(
                ["Source timeline property", "Supplied value"],
                [
                    ["Consistency", timeline["consistency"]],
                    ["Display order (presentation only)", timeline["display_order"]],
                ],
            ),
        ]
    )
    return sections


def render_change_analysis_comparison(view: object, selection: object) -> str:
    """Retain explicitly paired descriptions and supplied assessments without a verdict."""
    if not verify_seips_view(view):
        raise ValueError("change comparison requires a replay-valid SEIPS source view")
    source_view = json_object(view, "change comparison view", limit=MAX_VIEW_BYTES)
    reading = require_object(source_view["reading"], context="replayed reading")
    spec = require_object(reading["method_spec"], context="replayed specification")
    record = require_object(reading["canonical_record"], context="replayed canonical record")
    indexed = entity_index(record)
    snapshots = {text(row["id"], "snapshot id"): row for row in object_rows(spec["snapshots"])}
    placements = {text(row["id"], "placement id"): row for row in object_rows(spec["placements"])}
    supplied_selection = json_object(selection, "change comparison selection", limit=MAX_VIEW_BYTES)
    parsed = _selection(supplied_selection, source_view, snapshots, placements, indexed)
    incident = parsed["incident"]
    baselines = sorted(parsed["baselines"], key=lambda row: row["id"])
    pairs = sorted(parsed["rows"], key=lambda row: row["id"])
    baseline_index = {row["id"]: row for row in baselines}
    selected_snapshots = {incident["snapshot_id"], *(row["snapshot_id"] for row in baselines)}
    selected_placements = {
        identity
        for row in pairs
        for identity in (row["incident_placement_id"], row["baseline_placement_id"])
        if identity is not None
    }
    source_rows = [
        ("snapshot " + identity, snapshots[identity]) for identity in sorted(selected_snapshots)
    ]
    source_rows.extend(
        ("placement " + identity, placements[identity]) for identity in sorted(selected_placements)
    )
    selected_statements: set[str] = set()
    selected_evidence: set[str] = set()
    selected_entities = {
        text(placements[identity]["canonical_id"], "canonical identity")
        for identity in selected_placements
    }
    claim_rows = [_claim_row("incident designation", incident)]
    claim_rows.extend(_claim_row("baseline " + row["id"], row) for row in baselines)
    claim_rows.extend(_claim_row("pair " + row["id"], row) for row in pairs)
    claims: list[Claim] = [incident, *baselines, *pairs]
    for claim in claims:
        selected_statements.update(claim["basis_statement_ids"])
        selected_statements.update(claim["counterevidence_statement_ids"])
        selected_entities.add(claim["author_role_id"])
    for pair in pairs:
        selected_statements.update(pair["assessment_statement_ids"])
    for _, source_row in source_rows:
        selected_statements.update(_source_statements(source_row, indexed))
        selected_evidence.update(_source_evidence(source_row, indexed))
        selected_entities.add(text(source_row["author_role_id"], "source author role"))
    selected_entities.update(selected_statements)
    selected_entities.update(selected_evidence)
    relationships = [
        row
        for row in object_rows(record["relationships"])
        if row["from_id"] in selected_entities or row["to_id"] in selected_entities
    ]
    related_ids = {
        text(row[key], "relationship endpoint")
        for row in relationships
        for key in ("from_id", "to_id")
    }
    for identity in related_ids:
        selected_statements.update(_entity_statements(identity, indexed))

    context_rows: list[list[object]] = []
    selections: list[tuple[str, str, Incident]] = [
        ("incident designation", "Supplied incident", incident)
    ]
    selections.extend(
        ("baseline " + row["id"], row["label"] + "; declared kind: " + row["kind"], row)
        for row in baselines
    )
    side_rows: list[list[object]] = []
    for identity, label, declaration in selections:
        snapshot = snapshots[declaration["snapshot_id"]]
        context_rows.append(
            [
                identity,
                label,
                snapshot["id"],
                snapshot["view"],
                snapshot["work_system_statement_id"],
            ]
        )
        statement_ids = (
            _source_statements(snapshot, indexed)
            | set(declaration["basis_statement_ids"])
            | set(declaration["counterevidence_statement_ids"])
        )
        side_rows.append(
            [
                identity,
                snapshot["id"],
                sorted(statement_ids),
                _source_time_context(statement_ids, set(), indexed),
            ]
        )
    pair_rows: list[list[object]] = []
    for pair in pairs:
        incomplete = pair["incident_placement_id"] is None or pair["baseline_placement_id"] is None
        state = (
            "Unresolved: one side has no selected placement."
            if incomplete
            else "Both placements supplied; no comparison verdict computed."
        )
        if not pair["assessment_statement_ids"]:
            state += " Unassessed: no assessment statements selected."
        else:
            state += " Supplied assessment statements retained without endorsement."
        pair_rows.append(
            [
                pair["id"] + "; baseline " + pair["baseline_id"],
                _placement_description(pair["incident_placement_id"], placements, indexed),
                _placement_description(pair["baseline_placement_id"], placements, indexed),
                pair["assessment_statement_ids"],
                state,
            ]
        )
        for name, identity, declaration in (
            ("incident", pair["incident_placement_id"], incident),
            ("baseline", pair["baseline_placement_id"], baseline_index[pair["baseline_id"]]),
        ):
            statement_ids = (
                _source_statements(snapshots[declaration["snapshot_id"]], indexed)
                | set(declaration["basis_statement_ids"])
                | set(declaration["counterevidence_statement_ids"])
            )
            evidence_ids: set[str] = set()
            if identity is not None:
                statement_ids.update(_source_statements(placements[identity], indexed))
                evidence_ids.update(_source_evidence(placements[identity], indexed))
            side_rows.append(
                [
                    "pair " + pair["id"] + " / " + name,
                    identity if identity is not None else "no placement selected; unresolved",
                    sorted(statement_ids),
                    _source_time_context(statement_ids, evidence_ids, indexed),
                ]
            )

    sections = [
        "# Explicit change-analysis comparison",
        "Generated-synthetic, fully-local source review. Incident and baseline identities are supplied selections. Assessment statements remain attributed source claims; no difference, significance, causal effect or preferred account is inferred.",
        "## Source identity",
        _table(
            ["Source field", "Supplied value"],
            [
                ["Method", source_view["method"]],
                ["Profile", source_view["profile"]],
                ["Presentation", reading["presentation"]],
                ["Canonical case ID", record["case_id"]],
                ["Canonical record fingerprint", source_view["record_fingerprint"]],
                ["Source input fingerprint", source_view["input_fingerprint"]],
                ["Source view fingerprint", source_view["view_fingerprint"]],
                ["Selection fingerprint", fingerprint(supplied_selection)],
            ],
        ),
        "The source view was replayed with its existing producer before selection validation. Fingerprints bind supplied values; they do not authenticate authors or establish source truth.",
        "## Incident and named baselines",
        _table(
            [
                "Selection ID",
                "Supplied identity / baseline kind",
                "Snapshot ID",
                "Original SEIPS view",
                "Work-system statement ID",
            ],
            context_rows,
        ),
        "Baseline kind is a declaration, not temporal proof, representative sampling or a design-conformance finding. as_done and as_imagined retain their original meanings. Each named baseline remains separate even when its snapshot repeats.",
        "## Selected placement pairs",
        "Rows are sorted by ID for lookup, not chronology. Repeated placements share canonical identities and are not independent evidence. Missing inventory or a null side does not establish absence or a difference. Supplied assessments cannot resolve a missing placement automatically.",
        _table(
            [
                "Pair / baseline ID",
                "Incident description",
                "Baseline description",
                "Assessment statement IDs",
                "Pairing and assessment availability",
            ],
            pair_rows,
        )
        if pairs
        else "No pairs selected. This does not establish that no differences exist.",
        "## Selection attribution",
        "These authors supplied the incident designation, baseline declarations and pairing selections. Their attribution is separate from each source snapshot and placement. Empty basis or counterevidence lists mean none was selected; they do not establish absence of evidence. An empty basis list leaves this selection unassessed against supporting statements. Assessment statement kinds and provenance remain unchanged below.",
        _table(
            [
                "Declaration",
                "Author role ID",
                "Basis statement IDs",
                "Counterevidence statement IDs",
                "Uncertainty",
            ],
            claim_rows,
        ),
        "## Original source attribution",
        _table(
            [
                "Source declaration",
                "Original author role ID",
                "Original basis statement IDs",
                "Original uncertainty",
            ],
            [
                [
                    identity,
                    row["author_role_id"],
                    row["basis_statement_ids"],
                    row.get("uncertainty", "not supplied"),
                ]
                for identity, row in source_rows
            ],
        ),
        "## Per-side source and recording context",
        OBSERVATION_LIMITATION,
        "The table identifies selected statement sources and their recording timestamps, plus direct outcome evidence sources and acquisition timestamps, separately for each selected side. Recording and source acquisition dates are not observation windows. Dates in source text remain literal. Pair-level assessment/basis/counterevidence statements are kept with their row attribution rather than assigned to either side.",
        _table(
            [
                "Selected side",
                "Snapshot or placement ID",
                "Statement IDs",
                "Sources / statement recording or evidence acquisition context",
            ],
            side_rows,
        ),
        "## Selected statement and source context",
        "Complete selected statement text retains its original kind, review, withdrawal, uncertainty and provenance. Source exclusion or lateness is visible and does not silently remove contrary material. The reference catalogue is for lookup; a shared statement is not counted as independent evidence.",
        _table(
            [
                "Statement ID",
                "Supplied kind",
                "Complete text",
                "Statement context",
                "Source context",
            ],
            _statement_rows(selected_statements, indexed),
        ),
        "## Selected outcome evidence",
        "These are direct canonical evidence references on selected outcome entities. Their content, custody state and source acquisition timestamp remain literal; no observation window or effectiveness verdict is derived.",
        _table(
            ["Evidence ID", "Complete evidence fields", "Complete source context"],
            [
                [
                    identity,
                    _fields(indexed[identity][1]),
                    _source_fields(
                        indexed[text(indexed[identity][1]["source_id"], "evidence source")][1]
                    ),
                ]
                for identity in sorted(selected_evidence)
            ],
        )
        if selected_evidence
        else "No direct outcome evidence selected. This does not establish that evidence is absent.",
        "## Directly related canonical relationships",
        "These supplied relationships touch selected identities or statements. They retain their rationale and endpoint context without a new causal interpretation. The complete canonical relationship inventory remains in the appendix.",
        _table(
            ["From ID", "Supplied relation", "To ID", "Supplied rationale"],
            [
                [
                    row["from_id"],
                    row["relation"],
                    row["to_id"],
                    row.get("rationale", "not supplied"),
                ]
                for row in relationships
            ],
        )
        if relationships
        else "No canonical relationships touch the selected identities or statements. This does not establish absence of a relationship.",
        _table(
            [
                "Related canonical ID",
                "Collection",
                "Complete endpoint fields",
                "Endpoint source context",
            ],
            [
                [
                    identity,
                    indexed[identity][0],
                    _fields(indexed[identity][1]),
                    _source_fields(
                        indexed[text(indexed[identity][1]["source_id"], "endpoint source")][1]
                    )
                    if "source_id" in indexed[identity][1]
                    else "See statement provenance above when supplied.",
                ]
                for identity in sorted(related_ids)
            ],
        )
        if related_ids
        else "No directly related endpoints selected.",
        *_timeline_section(reading, spec, selected_snapshots),
        "## Complete source context",
        "The JSON retains the complete canonical record, method specification, optional D2 input and timeline, source profile and literal selection. Review, exclusion, withdrawal, action effectiveness, relationship rationale and all source clocks remain source context. Exact string values and array order survive here; table whitespace is presented for reading. This is not a new canonical schema or a completed investigation.",
        "```json\n"
        + json.dumps(
            {
                "canonical_record": record,
                "method_spec": spec,
                "presentation": reading["presentation"],
                "source_profile": reading["source_profile"],
                "timeline_case": reading["timeline_case"],
                "timeline": reading["timeline"],
                "selection": supplied_selection,
            },
            allow_nan=False,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n```",
        "## Inherited source limitations",
        "\n".join(
            "- " + _cell(value)
            for value in factor_identifiers(source_view["limitations"], "source limitations")
        ),
    ]
    output = "\n\n".join(sections) + "\n"
    if len(output.encode("utf-8")) > MAX_MARKDOWN_BYTES:
        raise ValueError("change comparison Markdown exceeds the representation byte limit")
    return output


def _unique_object(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("input JSON contains a duplicate object key")
        result[key] = value
    return result


def _read_json(value: object) -> object:
    path = Path(text(value, "input path"))
    if not path.is_file():
        raise ValueError("input must be a readable regular file")
    with path.open("rb") as stream:
        payload = stream.read(MAX_VIEW_BYTES + 1)
    if len(payload) > MAX_VIEW_BYTES:
        raise ValueError("input file exceeds the representation byte limit")
    return json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)


def main(argv: Sequence[str] | None = None) -> int:
    """Read two bounded local JSON files and emit the complete comparison to stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", help="Existing generated-synthetic SEIPS view JSON")
    parser.add_argument("selection", help="Fingerprint-bound change comparison selection JSON")
    args = parser.parse_args(argv)
    view_path: object = args.view
    selection_path: object = args.selection
    try:
        output = render_change_analysis_comparison(
            _read_json(view_path), _read_json(selection_path)
        )
    except (OSError, ValueError, RecursionError) as error:
        print(f"change comparison: {error}", file=sys.stderr)
        return 2
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
