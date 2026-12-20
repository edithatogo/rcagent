"""Source-bound Ishikawa placement over canonical factors and native Mermaid."""

from __future__ import annotations

from copy import deepcopy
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
    mermaid_label,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

NATIVE_LABEL_LIMIT = 160
NATIVE_LIMITATION = (
    "Native Ishikawa presentation is a bounded candidate; browser visual qualification is pending."
)
FLOWCHART_LIMITATION = (
    "Presentation route: native Mermaid flowchart fallback; "
    "default while native visual qualification is pending."
)


class Category(TypedDict):
    id: str
    label: str


class Membership(TypedDict):
    factor_id: str
    category_id: str
    parent_factor_id: str | None
    basis_statement_ids: list[str]


class Specification(TypedDict):
    problem_statement_id: str
    factor_ids: list[str]
    categories: list[Category]
    memberships: list[Membership]


class Binding(TypedDict):
    id: str
    kind: Literal["problem", "category", "placement", "unclassified_group", "unclassified_factor"]
    canonical_id: str | None
    category_id: str | None
    parent_id: str | None
    depth: int
    display_label: str


def _identifiers(value: object, context: str) -> list[str]:
    if not is_array(value):
        raise ValueError(f"{context} must be an array")
    result = [text(item, context) for item in value]
    if len(result) != len(set(result)):
        raise ValueError(f"{context} contains duplicate identifiers")
    return result


def _typed_id(value: object, collection: str, indexed: dict[str, tuple[str, JsonObject]]) -> str:
    identifier = text(value, f"{collection} reference")
    entry = indexed.get(identifier)
    if entry is None or entry[0] != collection:
        raise ValueError(f"unknown or wrong-type canonical {collection} reference")
    return identifier


def _specification(value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    if set(value) != {
        "schema_version",
        "problem_statement_id",
        "factor_ids",
        "categories",
        "memberships",
    }:
        raise ValueError("Ishikawa specification fields are invalid")
    if value["schema_version"] != "ishikawa-1":
        raise ValueError("unsupported Ishikawa specification version")
    problem = _typed_id(value["problem_statement_id"], "statements", indexed)
    factor_ids = _identifiers(value["factor_ids"], "factor_ids")
    for factor_id in factor_ids:
        _typed_id(factor_id, "factors", indexed)
    rows = value["categories"]
    if not is_array(rows) or not rows or len(rows) > MAX_NODES:
        raise ValueError("categories must be a nonempty bounded array")
    categories: list[Category] = []
    category_ids: set[str] = set()
    for value_row in rows:
        row = require_object(value_row, context="category")
        if set(row) != {"id", "label"}:
            raise ValueError("category fields are invalid")
        identifier = text(row["id"], "category id")
        if identifier in category_ids:
            raise ValueError("duplicate category id")
        category_ids.add(identifier)
        categories.append({"id": identifier, "label": text(row["label"], "category label")})
    rows = value["memberships"]
    if not is_array(rows) or len(rows) > MAX_NODES:
        raise ValueError("memberships must be a bounded array")
    memberships: list[Membership] = []
    predecessors: dict[tuple[str, str], set[tuple[str, str]]] = {}
    selected = set(factor_ids)
    for value_row in rows:
        row = require_object(value_row, context="membership")
        if not {"factor_id", "category_id"} <= set(row) or not set(row) <= {
            "factor_id",
            "category_id",
            "parent_factor_id",
            "basis_statement_ids",
        }:
            raise ValueError("membership fields are invalid")
        factor_id = text(row["factor_id"], "membership factor_id")
        category_id = text(row["category_id"], "membership category_id")
        if factor_id not in selected:
            raise ValueError("membership references an unselected factor")
        if category_id not in category_ids:
            raise ValueError("membership references an unknown category")
        key = (category_id, factor_id)
        if key in predecessors:
            raise ValueError("duplicate factor placement in the same category")
        parent = row.get("parent_factor_id")
        parent_id = None if parent is None else text(parent, "parent_factor_id")
        basis_ids = _identifiers(row.get("basis_statement_ids", []), "basis_statement_ids")
        for statement_id in basis_ids:
            _typed_id(statement_id, "statements", indexed)
        predecessors[key] = set() if parent_id is None else {(category_id, parent_id)}
        memberships.append(
            {
                "factor_id": factor_id,
                "category_id": category_id,
                "parent_factor_id": parent_id,
                "basis_statement_ids": basis_ids,
            }
        )
    for parents in predecessors.values():
        if any(parent not in predecessors for parent in parents):
            raise ValueError("parent_factor_id must name a placement in the same category")
    try:
        tuple(TopologicalSorter(predecessors).static_order())
    except CycleError as error:
        raise ValueError("Ishikawa category placement contains a cycle") from error
    return {
        "problem_statement_id": problem,
        "factor_ids": factor_ids,
        "categories": categories,
        "memberships": memberships,
    }


def _context_label(identifier: str, indexed: dict[str, tuple[str, JsonObject]]) -> str:
    collection, row = indexed[identifier]
    parts = [entity_label(collection, row)]
    if collection == "factors":
        parts.append(_context_label(text(row["statement_id"], "statement_id"), indexed))
    source_id = row.get("source_id") if collection in {"artefacts", "evidence"} else None
    if collection == "statements":
        provenance = require_object(row["provenance"], context="statement provenance")
        source_id = provenance["source_id"]
    if isinstance(source_id, str):
        source = indexed[source_id][1]
        parts.append(f"source_id: {source_id}")
        for key in ("screening_state", "late"):
            if key in source:
                value = source[key]
                rendered = str(value).lower() if isinstance(value, bool) else str(value)
                parts.append(f"source {key}: {rendered}")
    return " | ".join(parts)


def _display_label(
    prefix: str,
    identifier: str,
    basis_ids: list[str],
    indexed: dict[str, tuple[str, JsonObject]],
    relationships: list[JsonObject],
) -> str:
    parts = [prefix, _context_label(identifier, indexed)]
    bound_ids = {identifier, *basis_ids}
    if indexed[identifier][0] == "factors":
        bound_ids.add(text(indexed[identifier][1]["statement_id"], "statement_id"))
    for statement_id in basis_ids:
        parts.append("supplied placement basis: " + _context_label(statement_id, indexed))
    related_ids: set[str] = set()
    for relationship in relationships:
        start = text(relationship["from_id"], "from_id")
        end = text(relationship["to_id"], "to_id")
        if start in bound_ids or end in bound_ids:
            relation = text(relationship["relation"], "relation")
            parts.append(f"declared {relation}: {start} -> {end}")
            for endpoint in (start, end):
                if endpoint not in bound_ids and endpoint not in related_ids:
                    related_ids.add(endpoint)
                    parts.append("related entity: " + _context_label(endpoint, indexed))
    return text(" | ".join(parts), "Ishikawa display label")


def _native_reasons(spec: Specification, bindings: list[Binding]) -> list[str]:
    reasons: list[str] = []
    if len(spec["categories"]) > 2:
        reasons.append("more than two author categories")
    if any(
        sum(row["category_id"] == category["id"] for row in spec["memberships"]) != 1
        for category in spec["categories"]
    ):
        reasons.append("each author category must have exactly one placement")
    if any(row["parent_factor_id"] is not None for row in spec["memberships"]):
        reasons.append("nested placements")
    if any(binding["kind"] == "unclassified_factor" for binding in bindings):
        reasons.append("unclassified factors")
    if any(len(binding["display_label"]) > NATIVE_LABEL_LIMIT for binding in bindings):
        reasons.append("a full display label exceeds 160 Unicode codepoints")
    return reasons


def project_ishikawa(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
    presentation: str = "flowchart",
) -> View:
    """Render supplied placements without creating causal findings or changing state."""
    if presentation not in {"flowchart", "native"}:
        raise ValueError("Ishikawa presentation must be flowchart or native")
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "Ishikawa specification"))
    spec = _specification(supplied_spec, indexed)
    classified = {row["factor_id"] for row in spec["memberships"]}
    unclassified = [factor_id for factor_id in spec["factor_ids"] if factor_id not in classified]
    node_count = 1 + len(spec["categories"]) + len(spec["memberships"])
    node_count += len(unclassified) + bool(unclassified)
    if node_count > MAX_NODES:
        raise ValueError("Ishikawa exceeds the shared node limit; select a smaller view")
    relationships = object_rows(source.get("relationships"))
    bindings: list[Binding] = []

    def add(
        kind: Literal[
            "problem", "category", "placement", "unclassified_group", "unclassified_factor"
        ],
        canonical_id: str | None,
        category_id: str | None,
        parent_id: str | None,
        depth: int,
        label: str,
    ) -> str:
        identifier = f"n{len(bindings)}"
        bindings.append(
            {
                "id": identifier,
                "kind": kind,
                "canonical_id": canonical_id,
                "category_id": category_id,
                "parent_id": parent_id,
                "depth": depth,
                "display_label": text(label, "Ishikawa display label"),
            }
        )
        return identifier

    problem = spec["problem_statement_id"]
    root = add(
        "problem",
        problem,
        None,
        None,
        0,
        _display_label("Problem", problem, [], indexed, relationships),
    )
    children: dict[tuple[str, str | None], list[Membership]] = {}
    for membership in spec["memberships"]:
        key = (membership["category_id"], membership["parent_factor_id"])
        children.setdefault(key, []).append(membership)
    for category in spec["categories"]:
        category_id = category["id"]
        parent = add(
            "category", None, category_id, root, 1, f"Category {category_id}: {category['label']}"
        )
        pending = [(row, parent, 2) for row in reversed(children.get((category_id, None), []))]
        while pending:
            row, parent, depth = pending.pop()
            factor_id = row["factor_id"]
            node = add(
                "placement",
                factor_id,
                category_id,
                parent,
                depth,
                _display_label(
                    "Factor", factor_id, row["basis_statement_ids"], indexed, relationships
                ),
            )
            pending.extend(
                (child, node, depth + 1)
                for child in reversed(children.get((category_id, factor_id), []))
            )
    if unclassified:
        parent = add(
            "unclassified_group",
            None,
            None,
            root,
            1,
            "Unclassified: no author category placement supplied",
        )
        for factor_id in unclassified:
            add(
                "unclassified_factor",
                factor_id,
                None,
                parent,
                2,
                _display_label("Unclassified factor", factor_id, [], indexed, relationships),
            )

    reasons = _native_reasons(spec, bindings)
    if presentation == "native":
        if reasons:
            raise ValueError("outside bounded native Ishikawa candidate: " + "; ".join(reasons))
        # Mermaid's entity preprocessor treats raw style: sequences specially.
        labels = [
            " " * (2 * max(1, binding["depth"]))
            + mermaid_label(binding["display_label"]).replace(":", "#58;")
            for binding in bindings
        ]
        mermaid = "ishikawa-beta\n" + "\n".join(labels) + "\n"
        route_limits = [NATIVE_LIMITATION]
    else:
        nodes = [(binding["id"], binding["display_label"]) for binding in bindings]
        edges = [
            (
                binding["id"],
                parent,
                "no supplied category placement"
                if binding["kind"] in {"unclassified_group", "unclassified_factor"}
                else "author-declared grouping; no causal inference",
            )
            for binding in bindings
            if (parent := binding["parent_id"]) is not None
        ]
        mermaid = flowchart("Exploratory Ishikawa factor placement", nodes, edges)
        route_limits = [FLOWCHART_LIMITATION]
        if reasons:
            route_limits.append("Native candidate not admitted: " + "; ".join(reasons) + ".")
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "bindings": bindings,
        "unique_factor_count": len(spec["factor_ids"]),
        "placement_count": len(spec["memberships"]),
        "classified_factor_count": len(classified),
        "unclassified_factor_ids": unclassified,
        "categories_are_author_declarations": True,
        "findings_promoted": False,
        "causal_effect_estimated": False,
    }
    return make_view(
        method="ishikawa",
        profile="ishikawa-exploratory-1",
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied_spec},
        mermaid=mermaid,
        reading=reading,
        limitations=[
            "Category and subfactor placements are supplied classifications, not demonstrated causes.",
            "Repeated category placement does not create an additional canonical factor or finding.",
            "An absent placement basis or unclassified factor is retained without inventing evidence.",
            "Statement, factor, source, evidence and review states remain source declarations.",
            *route_limits,
        ],
    )


def verify_ishikawa_view(view: object) -> bool:
    """Replay the complete projection, including the exact declared presentation."""
    if not is_object(view):
        return False
    try:
        json_object(view, "Ishikawa view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "ishikawa":
            return False
        reading = require_object(view.get("reading"), context="reading")
        mermaid = view.get("mermaid")
        if not isinstance(mermaid, str):
            return False
        presentation: Literal["flowchart", "native"]
        if mermaid.startswith("ishikawa-beta\n"):
            presentation = "native"
        elif mermaid.startswith("flowchart TB\n"):
            presentation = "flowchart"
        else:
            return False
        expected = project_ishikawa(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
            presentation=presentation,
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False


# Shared factor methods reuse these exact typed-reference and complete-label helpers.
factor_identifiers = _identifiers
factor_typed_id = _typed_id
factor_display_label = _display_label
