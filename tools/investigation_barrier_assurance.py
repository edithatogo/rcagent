"""Read-only Markdown companion for one replay-valid synthetic barrier view."""

from __future__ import annotations

import argparse
import json
import string
import sys
from collections.abc import Sequence
from pathlib import Path

from tools.investigation_bowtie import verify_bowtie_view
from tools.investigation_defences import verify_swiss_cheese_view
from tools.investigation_representations import MAX_VIEW_BYTES, entity_index, json_object, text
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

MAX_MARKDOWN_BYTES = MAX_VIEW_BYTES


def _value_text(value: object) -> str:
    return (
        value
        if isinstance(value, str)
        else json.dumps(value, allow_nan=False, ensure_ascii=False, sort_keys=True)
    )


def _cell(value: object) -> str:
    """Display complete text literally; exact whitespace also survives in the appendix."""
    value_text = _value_text(value).replace("\r\n", "\n").replace("\r", "\n")
    # Encode punctuation once, before Markdown can interpret links, table cells,
    # formatting or HTML. Encoding '&' also keeps supplied entities literal.
    return "".join(
        "<br>"
        if char == "\n"
        else f"&#{ord(char)};"
        if char in string.punctuation or char == "\t"
        else char
        for char in value_text
    )


def _table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(_cell(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def _identities(value: object) -> list[str]:
    # The enclosing view has already passed its existing semantic replay.
    if not is_array(value):
        raise ValueError("replayed identity list must be an array")
    return [text(identity, "source identity") for identity in value]


def _fields(row: JsonObject, fields: Sequence[str]) -> str:
    return "\n".join(key + ": " + _value_text(row.get(key, "not supplied")) for key in fields)


def _statement_rows(
    reading: JsonObject,
    spec: JsonObject,
    record: JsonObject,
    placements: list[JsonObject],
    actions: list[JsonObject],
) -> list[list[object]]:
    indexed = entity_index(record)
    selected = {
        text(indexed[identity][1]["statement_id"], "factor statement identity")
        for identity in _identities(reading["unique_bound_factor_ids"])
    }
    selected.update(text(row["recommendation_id"], "recommendation identity") for row in actions)
    for row in [*placements, *object_rows(spec.get("elements")), *object_rows(spec["links"])]:
        selected.update(_identities(row["basis_statement_ids"]))
        selected.update(_identities(row["counterevidence_statement_ids"]))
        if "statement_id" in row:
            selected.add(text(row["statement_id"], "method statement identity"))
    rows: list[list[object]] = []
    for identity in sorted(selected):
        statement = indexed[identity][1]
        provenance = require_object(statement["provenance"], context="statement provenance")
        source = indexed[text(provenance["source_id"], "statement source identity")][1]
        rows.append(
            [
                identity,
                statement["kind"],
                statement["text"],
                _fields(provenance, ("author_role_id", "recorded_at", "review_state"))
                + "\n"
                + _fields(statement, ("withdrawn", "uncertainty")),
                _fields(source, ("source_id", "title", "screening_state", "late")),
            ]
        )
    return rows


def render_barrier_assurance_matrix(view: object) -> str:
    """Format supplied assessments without inferring presence, use or performance."""
    source_view = json_object(view, "barrier assurance view", limit=MAX_VIEW_BYTES)
    method = source_view.get("method")
    if method == "bowtie":
        verified = verify_bowtie_view(source_view)
        placement_key = "controls"
    elif method == "swiss_cheese":
        verified = verify_swiss_cheese_view(source_view)
        placement_key = "layers"
    else:
        raise ValueError("barrier assurance requires one bowtie or swiss_cheese view")
    if not verified:
        raise ValueError("barrier assurance requires a replay-valid source view")

    reading = require_object(source_view["reading"], context="replayed reading")
    spec = require_object(reading["method_spec"], context="replayed method specification")
    record = require_object(reading["canonical_record"], context="replayed canonical record")
    barriers = sorted(
        object_rows(reading["barrier_bindings"]),
        key=lambda row: text(row["barrier_id"], "barrier identity"),
    )
    placements = sorted(
        object_rows(spec[placement_key]), key=lambda row: text(row["id"], "placement identity")
    )
    action_ids = set(_identities(reading["unique_bound_action_ids"]))
    actions = sorted(
        [row for row in object_rows(record["actions"]) if row["action_id"] in action_ids],
        key=lambda row: text(row["action_id"], "action identity"),
    )
    statements = _statement_rows(reading, spec, record, placements, actions)

    sections = [
        "# Barrier assurance matrix",
        (
            "Generated-synthetic, fully-local source review. Each assessment belongs to its "
            "supplied placement. No aggregate barrier verdict is computed."
        ),
        "## Source identity",
        _table(
            ["Source field", "Supplied value"],
            [
                ["Method", method],
                ["Profile", source_view["profile"]],
                ["Presentation", reading["presentation"]],
                ["Canonical case ID", record["case_id"]],
                ["Canonical record fingerprint", source_view["record_fingerprint"]],
                ["Source input fingerprint", source_view["input_fingerprint"]],
                ["Source view fingerprint", source_view["view_fingerprint"]],
            ],
        ),
        (
            "The source view was replayed with its existing producer before formatting. "
            "Fingerprints bind the supplied bytes; they do not authenticate source claims."
        ),
        "## Selected barrier inventory",
        (
            f"{len(barriers)} selected barrier identities; {len(placements)} selected placements. "
            "Repeated placements and shared canonical references are not independent controls "
            "or independent evidence. Rows are sorted by ID for lookup, not chronology."
        ),
        _table(
            ["Barrier ID", "Supplied label", "Factor IDs", "Action IDs", "Placement IDs"],
            [
                [
                    barrier["barrier_id"],
                    barrier["label"],
                    barrier["factor_ids"],
                    barrier["action_ids"],
                    [
                        placement["id"]
                        for placement in placements
                        if placement["barrier_id"] == barrier["barrier_id"]
                    ],
                ]
                for barrier in barriers
            ],
        )
        if barriers
        else "No controls selected in this view. This does not establish that real barriers are absent.",
        _table(
            ["Shared identity context", "Supplied IDs"],
            [
                ["Repeated barrier IDs", reading["repeated_barrier_ids"]],
                ["Shared canonical IDs", reading["shared_canonical_ids"]],
            ],
        ),
        "## Scoped placement assessments",
        (
            "Status is the supplied placement assessment. A factor's review status and an "
            "action's implementation or effectiveness state do not replace it. Swiss layer "
            "order is supplied presentation order; Bow-Tie functions are supplied intentions."
        ),
        _table(
            ["Placement ID", "Barrier ID", "Role / declared order", "Functions", "Status"],
            [
                [
                    row["id"],
                    row["barrier_id"],
                    row["kind"] if method == "bowtie" else f"layer; order {row['order']}",
                    row["functions"] if method == "bowtie" else "not represented in this profile",
                    row["status"],
                ]
                for row in placements
            ],
        )
        if placements
        else "No placement assessments selected.",
        "## Assessment evidence",
        (
            "Empty ID lists mean no basis or counterevidence was selected for that assessment; "
            "they do not establish absence of evidence. The author role identifies the supplied "
            "assessment author, not a barrier owner. Selected statement text and source context follow."
        ),
        _table(
            [
                "Placement ID",
                "Assessment author role ID",
                "Basis IDs",
                "Counterevidence IDs",
                "Uncertainty",
            ],
            [
                [
                    row["id"],
                    row["author_role_id"],
                    row["basis_statement_ids"],
                    row["counterevidence_statement_ids"],
                    row.get("uncertainty", "not supplied"),
                ]
                for row in placements
            ],
        )
        if placements
        else "No assessment evidence selected.",
        "## Selected statement and source context",
        (
            "These are the direct method statements, assessment basis/counterevidence, bound "
            "factor statements and action recommendations selected in this view. No evidence "
            "ranking is applied. Missing withdrawal or lateness fields remain not supplied. "
            "The recorded_at value is a statement recording time, not an assessment date."
        ),
        _table(
            [
                "Statement ID",
                "Supplied kind",
                "Complete text",
                "Statement context",
                "Source context",
            ],
            statements,
        )
        if statements
        else "No statements selected by these references.",
        "## Bound canonical actions",
        (
            "Implementation and effectiveness remain separate source states. Implementation "
            "evidence does not establish barrier presence, use or performance. Action owners "
            "are action owners only. Complete recommendations, residual-risk values and evidence "
            "records remain unchanged in the appendix."
        ),
        _table(
            [
                "Action ID",
                "Implementation state",
                "Effectiveness state",
                "Action owner role ID",
                "Implementation evidence IDs",
            ],
            [
                [
                    row["action_id"],
                    row["status"],
                    row.get("effectiveness_state", "not supplied"),
                    row["owner_role_id"],
                    row.get("implementation_evidence_ids", "not supplied"),
                ]
                for row in actions
            ],
        )
        if actions
        else "No canonical actions bound to the selected barriers.",
        "## Information not represented by these profiles",
        (
            "Structured barrier presence, use/bypass, degradation, assessment date and barrier "
            "owner: not supplied by these profiles. Descriptions of absent, unused or degraded "
            "barriers remain literal source statements; they are not converted to a new status. "
            "A statement's provenance.recorded_at remains a recording time, not an assessment date. "
            "No inspection, use, protection, probability or effectiveness is inferred."
        ),
        "## Complete source context",
        (
            "The following JSON preserves the complete canonical record and method specification "
            "already present in the source view, including review, exclusion, withdrawal, provenance, "
            "relationship rationale, action fields and barrier binding fingerprints. It is source "
            "context, not a new canonical schema or a selection of preferred evidence. Table line "
            "breaks and whitespace are presented for reading; this appendix retains exact string values."
        ),
        "```json\n"
        + json.dumps(
            {
                "barrier_bindings": reading["barrier_bindings"],
                "canonical_record": record,
                "method_spec": spec,
            },
            allow_nan=False,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n```",
        "## Inherited source limitations",
        "\n".join("- " + _cell(value) for value in _identities(source_view["limitations"])),
    ]
    output = "\n\n".join(sections) + "\n"
    if len(output.encode("utf-8")) > MAX_MARKDOWN_BYTES:
        raise ValueError("barrier assurance Markdown exceeds the representation byte limit")
    return output


def _unique_object(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("input JSON contains a duplicate object key")
        result[key] = value
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """Read one bounded local view and write its matrix only to standard output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "view", help="Existing generated-synthetic Bow-Tie or Swiss Cheese view JSON"
    )
    args = parser.parse_args(argv)
    view_path: object = args.view
    try:
        path = Path(text(view_path, "view path"))
        if not path.is_file():
            raise ValueError("input must be a readable regular file")
        with path.open("rb") as stream:
            payload = stream.read(MAX_VIEW_BYTES + 1)
        if len(payload) > MAX_VIEW_BYTES:
            raise ValueError("input file exceeds the representation byte limit")
        view: object = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)
        output = render_barrier_assurance_matrix(view)
    except (OSError, ValueError, RecursionError) as error:
        print(f"barrier assurance: {error}", file=sys.stderr)
        return 2
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
