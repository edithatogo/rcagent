"""Exploratory Five Whys over canonical statements and the shared Mermaid view."""

from __future__ import annotations

from graphlib import CycleError, TopologicalSorter
from typing import Literal, TypedDict

from tools.evidence_core import canonical_bytes
from tools.investigation_representations import (
    MAX_NODES,
    MAX_VIEW_BYTES,
    View,
    admit_record,
    entity_index,
    entity_label,
    flowchart,
    json_object,
    make_view,
    project_actions,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object


class Question(TypedDict):
    id: str
    question: str
    statement_ids: list[str]
    children: list[str]
    stop_reason: str | None


class Specification(TypedDict):
    schema_version: Literal["five-whys-1"]
    roots: list[str]
    questions: list[Question]


def _identifiers(value: object, context: str) -> list[str]:
    if not is_array(value):
        raise ValueError(f"{context} must be an array")
    result = [text(item, context) for item in value]
    if len(result) != len(set(result)):
        raise ValueError(f"{context} contains duplicate identifiers")
    return result


def _specification(value: object, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    spec = json_object(value, "Five Whys specification")
    if set(spec) != {"schema_version", "roots", "questions"}:
        raise ValueError("Five Whys specification fields are invalid")
    if spec["schema_version"] != "five-whys-1":
        raise ValueError("unsupported Five Whys specification version")
    roots = _identifiers(spec["roots"], "roots")
    if not roots:
        raise ValueError("Five Whys requires at least one declared root question")
    rows = spec["questions"]
    if not is_array(rows) or not rows or len(rows) > MAX_NODES:
        raise ValueError("questions must be a nonempty bounded array")
    questions: list[Question] = []
    identifiers: set[str] = set()
    for value in rows:
        row = require_object(value, context="question")
        if set(row) != {"id", "question", "statement_ids", "children", "stop_reason"}:
            raise ValueError("question fields are invalid")
        identifier = text(row["id"], "question id")
        if identifier in identifiers:
            raise ValueError("duplicate question id")
        identifiers.add(identifier)
        statement_ids = _identifiers(row["statement_ids"], "statement_ids")
        for statement_id in statement_ids:
            entry = indexed.get(statement_id)
            if entry is None or entry[0] != "statements":
                raise ValueError("question references an unknown or non-statement canonical ID")
        children = _identifiers(row["children"], "children")
        stop_reason = (
            None if row["stop_reason"] is None else text(row["stop_reason"], "stop_reason")
        )
        if children and stop_reason is not None:
            raise ValueError("a stopped question cannot have children")
        if not children and stop_reason is None:
            raise ValueError("a leaf question must declare a stop_reason")
        questions.append(
            {
                "id": identifier,
                "question": text(row["question"], "question text"),
                "statement_ids": statement_ids,
                "children": children,
                "stop_reason": stop_reason,
            }
        )
    if any(root not in identifiers for root in roots):
        raise ValueError("roots references an unknown question")
    predecessors: dict[str, set[str]] = {identifier: set() for identifier in identifiers}
    for question in questions:
        for child in question["children"]:
            if child not in predecessors:
                raise ValueError("children references an unknown question")
            predecessors[child].add(question["id"])
    try:
        tuple(TopologicalSorter(predecessors).static_order())
    except CycleError as error:
        raise ValueError("Five Whys question graph contains a cycle") from error
    if set(roots) != {identifier for identifier, parents in predecessors.items() if not parents}:
        raise ValueError("roots must name every graph root; disconnected or internal roots")
    return {"schema_version": "five-whys-1", "roots": roots, "questions": questions}


def project_five_whys(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Overlay supplied questions without changing any statement or review state."""
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    spec = _specification(method_spec, indexed)
    if not indexed and any(
        question["stop_reason"] not in {None, "insufficient_evidence"}
        for question in spec["questions"]
    ):
        raise ValueError("empty canonical context requires insufficient_evidence terminal stops")
    if len(indexed) + len(spec["questions"]) > MAX_NODES:
        raise ValueError("Five Whys exceeds the shared node limit; select a smaller view")

    # Reuse the canonical reference projection rather than maintain another walker.
    canonical_relationships: list[JsonObject] = []
    if indexed:
        context = project_actions(
            source, expected_fingerprint=expected_fingerprint, data_class=data_class
        )
        canonical_relationships = object_rows(context["reading"]["relationships"])

    roots = set(spec["roots"])
    nodes: list[tuple[str, str]] = []
    for question in spec["questions"]:
        parts = [question["id"], "why question", question["question"]]
        if question["id"] in roots:
            parts.append("declared root question")
        if not question["statement_ids"]:
            parts.append("no supplied statement")
        if question["stop_reason"] is not None:
            parts.append(f"declared stop: {question['stop_reason']}")
        nodes.append((f"question:{question['id']}", " | ".join(parts)))
    nodes.extend(
        (f"canonical:{identifier}", entity_label(collection, row))
        for identifier, (collection, row) in indexed.items()
    )
    edges = [
        (
            f"canonical:{text(row['from_id'], 'from_id')}",
            f"canonical:{text(row['to_id'], 'to_id')}",
            text(row["meaning"], "canonical relationship meaning"),
        )
        for row in canonical_relationships
    ]
    for question in spec["questions"]:
        question_id = f"question:{question['id']}"
        edges.extend(
            (question_id, f"question:{child}", "further why question")
            for child in question["children"]
        )
        edges.extend(
            (question_id, f"canonical:{statement_id}", "supplied statement")
            for statement_id in question["statement_ids"]
        )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": spec,
        "canonical_relationships": canonical_relationships,
        "questions_are_exploratory": True,
        "findings_promoted": False,
        "causal_effect_estimated": False,
        "unlinked_canonical_entities_retained": True,
    }
    return make_view(
        method="five_whys",
        profile="five-whys-exploratory-1",
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": spec},
        mermaid=flowchart("Exploratory Five Whys", nodes, edges),
        reading=reading,
        limitations=[
            "Question links describe further enquiry, not established causal relationships.",
            "Stopping reasons are supplied declarations, not confirmation of a root cause.",
            "Statement kind and review state remain source declarations; this view creates or accepts no finding.",
            "All canonical context is retained; an unrelated displayed entity is not automatically an answer.",
        ],
    )


def verify_five_whys_view(view: object) -> bool:
    """Replay the complete view with strict JSON-type and source equality."""
    if not is_object(view):
        return False
    try:
        json_object(view, "Five Whys view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "five_whys":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_five_whys(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
