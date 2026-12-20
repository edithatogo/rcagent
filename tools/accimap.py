"""Synthetic AcciMap validation and deterministic, evidence-linked draft diagrams.

This companion format does not change the canonical safety-work record. Its
explicit causal hypotheses are separate from canonical evidential relationships.
Structural admission, a declared review and a rendered diagram establish neither
causation nor authentic human review, source truth, privacy or deployment approval.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from collections.abc import Iterable, Sequence
from copy import deepcopy
from pathlib import Path
from typing import NoReturn, Protocol, cast

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from tools.evidence_core import canonical_bytes, fingerprint, validate_record
from tools.faw08_d1_extraction import verify_extraction
from tools.faw09_d2_timeline import verify_timeline
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

SCHEMA_PATH = Path(__file__).parents[1] / "evaluation/accimap/accimap.schema.json"
MAX_INPUT_BYTES = 2 * 1024 * 1024
MAX_RENDER_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 64
MAX_VALUES = 100_000
PROFILES: dict[str, tuple[tuple[str, str], ...]] = {
    "rcagent-healthcare-six-v1": (
        ("government", "Government and policy"),
        ("regulators", "Regulatory bodies and associations"),
        ("management", "Hospital management"),
        ("environment", "Physical and technical environment"),
        ("staff", "Staff and operators"),
        ("patient", "Patient and activity"),
    ),
    "rasmussen-svedung-six-v1": (
        ("government", "Government"),
        ("regulators", "Regulators and associations"),
        ("company_management", "Company management"),
        ("operational_management", "Operational management"),
        ("processes", "Physical processes and actor activities"),
        ("equipment", "Equipment and surroundings"),
    ),
}
OUTCOME_STATEMENT_KINDS = {
    "observed_fact",
    "reported_account",
    "inference",
    "hypothesis",
    "finding",
}


class _Validator(Protocol):
    """Use jsonschema's supported validation method without an untyped boundary."""

    def iter_errors(self, _instance: object, /) -> Iterable[ValidationError]: ...


def _json_errors(value: object, context: str) -> list[str]:
    """Reject non-JSON values before schema validation or canonical hashing."""
    count = 0

    def walk(current: object, ancestors: set[int], depth: int) -> str | None:
        nonlocal count
        count += 1
        if count > MAX_VALUES:
            return "too many JSON values"
        if depth > MAX_DEPTH:
            return "JSON nesting exceeds 64 levels"
        if current is None or isinstance(current, (bool, int)):
            return None
        if isinstance(current, float):
            return None if math.isfinite(current) else "non-finite number"
        if isinstance(current, str):
            try:
                current.encode("utf-8")
            except UnicodeError:
                return "invalid Unicode scalar value"
            return None
        if not is_object(current) and not is_array(current):
            return "non-JSON value or non-string object key"
        identity = id(current)
        if identity in ancestors:
            return "cyclic JSON container"
        ancestors.add(identity)
        children: Iterable[object]
        if is_object(current):
            for key in current:
                if error := walk(key, ancestors, depth + 1):
                    return error
            children = current.values()
        else:
            children = current
        for child in children:
            if error := walk(child, ancestors, depth + 1):
                return error
        ancestors.remove(identity)
        return None

    if error := walk(value, set(), 0):
        return [f"{context}: {error}"]
    try:
        encoded = canonical_bytes(value)
    except (TypeError, ValueError, OverflowError, RecursionError):
        return [f"{context}: cannot encode canonical JSON"]
    if len(encoded) > MAX_INPUT_BYTES:
        return [f"{context}: canonical JSON exceeds 2 MiB"]
    return []


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("validated text has an unexpected type")
    return value


def _strings(value: object) -> list[str]:
    if not is_array(value) or not all(isinstance(item, str) for item in value):
        raise ValueError("validated identifier list has an unexpected type")
    return [_text(item) for item in value]


def _index(record: JsonObject, collection: str, key: str) -> dict[str, JsonObject]:
    return {_text(row[key]): row for row in object_rows(record.get(collection))}


def _statement_unavailable(statement: JsonObject) -> bool:
    provenance = require_object(statement["provenance"], context="statement provenance")
    return statement.get("withdrawn") is True or provenance.get("review_state") in {
        "rejected",
        "withdrawn",
    }


def _statement_source_excluded(statement: JsonObject, sources: dict[str, JsonObject]) -> bool:
    provenance = require_object(statement["provenance"], context="statement provenance")
    source = sources[_text(provenance["source_id"])]
    return source.get("screening_state") == "excluded"


def graph_fingerprint(graph: object) -> str:
    """Hash graph content excluding ``review``; this helper does not admit a map.

    Raises ValueError for non-object, non-JSON, excessive or invalid Unicode input.
    The record binding remains in the hash so a review cannot transfer to a new
    record revision. Array order is part of this exact-content review identity.
    """
    if errors := _json_errors(graph, "graph"):
        raise ValueError("; ".join(errors))
    value = require_object(graph, context="graph")
    return fingerprint({key: item for key, item in value.items() if key != "review"})


def _schema_errors(graph: JsonObject) -> list[str]:
    raw_schema: object = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    schema = require_object(raw_schema, context="AcciMap schema")
    Draft202012Validator.check_schema(schema)
    validator = cast(_Validator, Draft202012Validator(schema, format_checker=FormatChecker()))
    return [
        f"graph.{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in validator.iter_errors(graph)
    ]


def _node_errors(graph: JsonObject, record: JsonObject) -> list[str]:
    errors: list[str] = []
    statements = _index(record, "statements", "statement_id")
    factors = _index(record, "factors", "factor_id")
    sources = _index(record, "sources", "source_id")
    profile = PROFILES[_text(graph["profile_id"])]
    levels = {identifier for identifier, _ in profile}
    outcomes: set[str] = set()
    for node in object_rows(graph["nodes"]):
        node_id = _text(node["node_id"])
        prefix = f"nodes.{node_id}"
        level = node["level_id"]
        if level is not None and level not in levels:
            errors.append(f"{prefix}: unknown level_id for selected profile")
        statement = statements.get(_text(node["statement_id"]))
        if statement is None:
            errors.append(f"{prefix}: unknown statement_id")
        elif _statement_unavailable(statement):
            errors.append(f"{prefix}: statement is rejected or withdrawn")
        elif _statement_source_excluded(statement, sources):
            errors.append(f"{prefix}: statement has excluded source")
        if node["kind"] == "outcome":
            outcomes.add(node_id)
            if statement is not None and statement["kind"] not in OUTCOME_STATEMENT_KINDS:
                errors.append(f"{prefix}: outcome requires an incident-outcome statement kind")
        else:
            factor = factors.get(_text(node["factor_id"]))
            if factor is None:
                errors.append(f"{prefix}: unknown factor_id")
            elif factor["statement_id"] != node["statement_id"]:
                errors.append(f"{prefix}: factor statement_id mismatch")
            elif factor["status"] in {"rejected", "withdrawn"}:
                errors.append(f"{prefix}: factor is rejected or withdrawn")
    if set(_strings(graph["outcome_node_ids"])) != outcomes:
        errors.append("outcome_node_ids: must exactly identify all outcome nodes")
    return errors


def _edge_errors(graph: JsonObject, record: JsonObject) -> list[str]:
    errors: list[str] = []
    nodes = _index(graph, "nodes", "node_id")
    evidence = _index(record, "evidence", "evidence_id")
    sources = _index(record, "sources", "source_id")
    for edge in object_rows(graph["edges"]):
        prefix = f"edges.{_text(edge['edge_id'])}"
        source, target = _text(edge["from_node_id"]), _text(edge["to_node_id"])
        if source not in nodes or target not in nodes:
            errors.append(f"{prefix}: unknown node endpoint")
        if source == target:
            errors.append(f"{prefix}: self-link is not permitted")
        supporting = set(_strings(edge["evidence_ids"]))
        conflicting = set(_strings(edge["conflicting_evidence_ids"]))
        if supporting & conflicting:
            errors.append(f"{prefix}: supporting and conflicting evidence overlap")
        for evidence_id in sorted(supporting | conflicting):
            item = evidence.get(evidence_id)
            if item is None:
                errors.append(f"{prefix}: unknown evidence_id {evidence_id}")
                continue
            if item["custody_state"] == "withdrawn":
                errors.append(f"{prefix}: withdrawn evidence {evidence_id}")
            evidence_source = sources.get(_text(item["source_id"]))
            if evidence_source is None:
                errors.append(f"{prefix}: evidence source is unresolved for {evidence_id}")
            elif evidence_source.get("screening_state") == "excluded":
                errors.append(f"{prefix}: excluded source for evidence {evidence_id}")
    return errors


def _recommendation_errors(graph: JsonObject, record: JsonObject) -> list[str]:
    errors: list[str] = []
    statements = _index(record, "statements", "statement_id")
    sources = _index(record, "sources", "source_id")
    actions = _index(record, "actions", "action_id")
    nodes = _index(graph, "nodes", "node_id")
    edges = _index(graph, "edges", "edge_id")
    for index, recommendation in enumerate(object_rows(graph["recommendations"])):
        prefix = f"recommendations.{index}"
        statement_id = _text(recommendation["statement_id"])
        statement = statements.get(statement_id)
        if statement is None:
            errors.append(f"{prefix}: unknown recommendation statement")
        elif statement["kind"] != "recommendation":
            errors.append(f"{prefix}: must reference a recommendation")
        elif _statement_unavailable(statement):
            errors.append(f"{prefix}: recommendation is rejected or withdrawn")
        elif _statement_source_excluded(statement, sources):
            errors.append(f"{prefix}: recommendation has excluded source")
        if any(
            identifier not in nodes for identifier in _strings(recommendation["target_node_ids"])
        ):
            errors.append(f"{prefix}: unknown target_node_id")
        if any(
            identifier not in edges for identifier in _strings(recommendation["target_edge_ids"])
        ):
            errors.append(f"{prefix}: unknown target_edge_id")
        for action_id in _strings(recommendation["action_ids"]):
            action = actions.get(action_id)
            if action is None:
                errors.append(f"{prefix}: unknown action_id {action_id}")
            elif action["recommendation_id"] != statement_id:
                errors.append(f"{prefix}: action recommendation_id mismatch for {action_id}")
    return errors


def validate_accimap(graph: object, record: object) -> list[str]:
    """Return sorted structural/identity errors without modifying either input."""
    errors = _json_errors(graph, "graph") + _json_errors(record, "record")
    if errors:
        return sorted(set(errors))
    if not is_object(graph):
        errors.append("graph: must be a string-keyed object")
    if not is_object(record):
        errors.append("record: must be a string-keyed object")
    if not is_object(graph) or not is_object(record):
        return sorted(errors)
    errors.extend(_schema_errors(graph))
    if record.get("schema_version") != "1.1":
        errors.append("record.schema_version: must be 1.1")
    errors.extend(f"record: {error}" for error in validate_record(record))
    if errors:
        return sorted(set(errors))
    system_of_record = record.get("system_of_record")
    if not is_object(system_of_record) or system_of_record.get("kind") != "generated-synthetic":
        errors.append("record.system_of_record.kind: must be generated-synthetic")
    binding = require_object(graph["record_binding"], context="record_binding")
    if binding["case_id"] != record["case_id"]:
        errors.append("record_binding.case_id: mismatch")
    if type(binding["version"]) is not int or type(record["version"]) is not int:
        errors.append("record_binding.version: must bind positive integers, not booleans or floats")
    if binding["version"] != record["version"]:
        errors.append("record_binding.version: mismatch")
    if binding["fingerprint"] != fingerprint(record):
        errors.append("record_binding.fingerprint: mismatch")
    identifiers = [
        _text(item[key])
        for collection, key in (("nodes", "node_id"), ("edges", "edge_id"))
        for item in object_rows(graph[collection])
    ]
    seen: set[str] = set()
    for identifier in identifiers:
        if identifier in seen:
            errors.append(f"duplicate graph identifier: {identifier}")
        seen.add(identifier)
    errors.extend(_node_errors(graph, record))
    errors.extend(_edge_errors(graph, record))
    errors.extend(_recommendation_errors(graph, record))
    review = graph["review"]
    if is_object(review):
        roles = _index(record, "roles", "role_id")
        if _text(review["reviewer_role_id"]) not in roles:
            errors.append("review: unknown reviewer_role_id")
        if review["graph_fingerprint"] != graph_fingerprint(graph):
            errors.append("review.graph_fingerprint: stale")
    return sorted(set(errors))


def _outcome_paths(graph: JsonObject) -> dict[str, str]:
    outcomes = set(_strings(graph["outcome_node_ids"]))
    edges = object_rows(graph["edges"])

    def reaches_outcome(start: str, *, supported_only: bool) -> bool:
        adjacency: dict[str, set[str]] = {}
        for edge in edges:
            if not supported_only or edge["status"] == "supported":
                adjacency.setdefault(_text(edge["from_node_id"]), set()).add(
                    _text(edge["to_node_id"])
                )
        pending, visited = [start], set[str]()
        while pending:
            node_id = pending.pop()
            if node_id in outcomes:
                return True
            if node_id in visited:
                continue
            visited.add(node_id)
            pending.extend(adjacency.get(node_id, set()) - visited)
        return False

    paths: dict[str, str] = {}
    for node in sorted(object_rows(graph["nodes"]), key=lambda item: _text(item["node_id"])):
        if node["kind"] == "factor":
            node_id = _text(node["node_id"])
            if reaches_outcome(node_id, supported_only=True):
                paths[node_id] = "supported"
            elif reaches_outcome(node_id, supported_only=False):
                paths[node_id] = "hypothesis_or_contested"
            else:
                paths[node_id] = "unconnected"
    return paths


def _inspect_valid(graph: JsonObject, record: JsonObject) -> dict[str, object]:
    paths = _outcome_paths(graph)
    findings = [f"Declared gap: {gap}" for gap in _strings(graph["gaps"])]
    factors = _index(record, "factors", "factor_id")
    actions = _index(record, "actions", "action_id")
    statements = _index(record, "statements", "statement_id")
    for node in object_rows(graph["nodes"]):
        node_id = _text(node["node_id"])
        if node["level_id"] is None:
            findings.append(f"Node {node_id}: level is unassigned; review placement.")
        if node["kind"] == "factor" and factors[_text(node["factor_id"])]["status"] == "candidate":
            findings.append(f"Factor node {node_id}: canonical factor remains candidate.")
    for node_id, status in paths.items():
        if status == "unconnected":
            findings.append(
                f"Factor node {node_id}: no directed path to a declared incident outcome."
            )
        elif status == "hypothesis_or_contested":
            findings.append(
                f"Factor node {node_id}: outcome path includes hypothesis or contested links."
            )
    for edge in object_rows(graph["edges"]):
        edge_id = _text(edge["edge_id"])
        if edge["status"] != "supported":
            findings.append(
                f"Edge {edge_id}: {_text(edge['status'])}; {_text(edge['uncertainty'])}"
            )
        if not edge["evidence_ids"]:
            findings.append(f"Edge {edge_id}: no supporting evidence is recorded.")
    recommendations = object_rows(graph["recommendations"])
    if not recommendations:
        findings.append("No recommendations are linked; review whether system changes are needed.")
    for recommendation in recommendations:
        statement_id = _text(recommendation["statement_id"])
        statement = statements[statement_id]
        if "uncertainty" in statement:
            findings.append(
                f"Recommendation {statement_id}: statement uncertainty: "
                f"{_text(statement['uncertainty']) or 'none recorded'}."
            )
        if not recommendation["action_ids"]:
            findings.append(f"Recommendation {statement_id}: no implementation action is linked.")
        for action_id in _strings(recommendation["action_ids"]):
            action = actions[action_id]
            if action["status"] == "withdrawn":
                findings.append(f"Action {action_id}: linked implementation action is withdrawn.")
            effectiveness = _text(action["effectiveness_state"])
            if effectiveness in {"partly_effective", "ineffective", "harm_detected"}:
                findings.append(
                    f"Action {action_id}: recorded effectiveness_state is {effectiveness}; "
                    "requires review."
                )
    review_state = "declared_review" if graph["review"] is not None else "unreviewed"
    if review_state == "unreviewed":
        findings.append("Map has no declared review.")
    return {
        "structurally_valid": True,
        "errors": [],
        "review_findings": sorted(set(findings)),
        "review_state": review_state,
        "outcome_paths": paths,
    }


def _invalid_inspection(errors: list[str]) -> dict[str, object]:
    return {
        "structurally_valid": False,
        "errors": sorted(set(errors)),
        "review_findings": [],
        "review_state": "unreviewed",
        "outcome_paths": {},
    }


def inspect_accimap(graph: object, record: object) -> dict[str, object]:
    """Report structural validity and review gaps, without claiming causal truth."""
    if errors := validate_accimap(graph, record):
        return _invalid_inspection(errors)
    return _inspect_valid(
        require_object(graph, context="graph"), require_object(record, context="record")
    )


def _mermaid_text(text: str) -> str:
    """Quote both Mermaid syntax and HTML: decoded label text remains HTML-safe.

    Numeric Mermaid entities keep quotes, newlines, directives, brackets and
    backticks out of the diagram grammar. HTML escaping happens first so a later
    entity-decoding/rendering stage cannot turn user text into an HTML element.
    """
    return "".join(
        character
        if character.isascii() and (character.isalnum() or character == " ")
        else f"#{ord(character)};"
        for character in html.escape(text, quote=True)
    )


def _statement_context(statement: JsonObject) -> list[str]:
    provenance = require_object(statement["provenance"], context="statement provenance")
    parts = [
        f"source {_text(provenance['source_id'])}",
        f"statement review_state {_text(provenance['review_state'])}",
    ]
    if "uncertainty" in statement:
        parts.append(f"statement uncertainty: {_text(statement['uncertainty']) or 'none recorded'}")
    return parts


def _node_label(
    node: JsonObject, statements: dict[str, JsonObject], factors: dict[str, JsonObject]
) -> str:
    statement = statements[_text(node["statement_id"])]
    parts = [
        f"{_text(node['node_id'])}: {_text(statement['text'])}",
        f"statement {_text(node['statement_id'])}; kind {_text(statement['kind'])}",
        f"node role {_text(node['kind'])}",
    ]
    parts.extend(_statement_context(statement))
    if node["kind"] == "factor":
        factor_id = _text(node["factor_id"])
        parts.append(f"factor {factor_id}: {_text(factors[factor_id]['status'])}")
    parts.append(f"placement: {_text(node['placement_rationale'])}")
    return _mermaid_text("; ".join(parts))


def render_mermaid(graph: object, record: object) -> str:
    """Render a bounded, deterministic synthetic draft; raise ValueError on failure.

    All graph relationships remain explicit input. There is no derivation of
    causal edges from canonical `supports` relationships, no link repair and no
    graph acyclicity assumption. Empty profile levels are omitted from drawing.
    """
    if errors := validate_accimap(graph, record):
        raise ValueError("invalid AcciMap: " + "; ".join(errors))
    value = require_object(graph, context="graph")
    canonical_record = require_object(record, context="record")
    inspection = _inspect_valid(value, canonical_record)
    lines: list[str] = []
    output_bytes = 0

    def emit(line: str) -> None:
        nonlocal output_bytes
        output_bytes += len(line.encode("utf-8")) + 1
        if output_bytes > MAX_RENDER_BYTES:
            raise ValueError("rendered output exceeds 8 MiB; no diagram emitted")
        lines.append(line)

    emit("%% DRAFT: generated-synthetic-only; structural checks do not prove causation.")
    emit("%% Synthetic declarations are metadata, not privacy or source-truth proof.")
    emit("%% Declared review is not authenticated human or organisational approval.")
    emit(f"%% Record fingerprint: {fingerprint(canonical_record)}")
    emit(f"%% Graph fingerprint: {graph_fingerprint(value)}")
    emit("flowchart TB")
    caption = (
        "DRAFT SYNTHETIC ACCIMAP; structural checks only; no causal or organisational approval; "
        f"canonical case status: {_text(canonical_record['state'])}; "
        f"profile {_text(value['profile_id'])}; question: {_text(value['question'])}; "
        f"review: {_text(inspection['review_state'])}"
    )
    emit(f'  context_note["{_mermaid_text(caption)}"]')
    nodes = sorted(object_rows(value["nodes"]), key=lambda item: _text(item["node_id"]))
    node_names = {_text(node["node_id"]): f"n{index}" for index, node in enumerate(nodes)}
    statements = _index(canonical_record, "statements", "statement_id")
    factors = _index(canonical_record, "factors", "factor_id")
    actions = _index(canonical_record, "actions", "action_id")
    levels: list[tuple[str | None, str]] = list(PROFILES[_text(value["profile_id"])])
    if any(node["level_id"] is None for node in nodes):
        levels.append((None, "Unassigned level - requires review"))
    for index, (level_id, label) in enumerate(levels):
        grouped = [node for node in nodes if node["level_id"] == level_id]
        if not grouped:
            continue
        emit(f'  subgraph level_{index}["{_mermaid_text(label)}"]')
        for node in grouped:
            name = node_names[_text(node["node_id"])]
            emit(f'    {name}["{_node_label(node, statements, factors)}"]')
        emit("  end")
    for edge in sorted(object_rows(value["edges"]), key=lambda item: _text(item["edge_id"])):
        label = (
            f"{_text(edge['edge_id'])}; {_text(edge['relation'])}; status {_text(edge['status'])}; "
            f"evidence: {', '.join(_strings(edge['evidence_ids'])) or 'none recorded'}; "
            f"conflicting evidence: {', '.join(_strings(edge['conflicting_evidence_ids'])) or 'none recorded'}; "
            f"rationale: {_text(edge['rationale'])}; uncertainty: {_text(edge['uncertainty']) or 'none recorded'}"
        )
        arrow = "-->" if edge["status"] == "supported" else "-.->"
        source = node_names[_text(edge["from_node_id"])]
        target = node_names[_text(edge["to_node_id"])]
        emit(f'  {source} {arrow}|"{_mermaid_text(label)}"| {target}')
    for index, recommendation in enumerate(
        sorted(object_rows(value["recommendations"]), key=lambda item: _text(item["statement_id"]))
    ):
        statement_id = _text(recommendation["statement_id"])
        statement = statements[statement_id]
        parts = [
            f"Recommendation {statement_id}: {_text(statement['text'])}",
            f"statement kind {_text(statement['kind'])}",
            *_statement_context(statement),
            f"mechanism: {_text(recommendation['mechanism'])}",
            f"target nodes: {', '.join(_strings(recommendation['target_node_ids'])) or 'none'}",
            f"target edges: {', '.join(_strings(recommendation['target_edge_ids'])) or 'none'}",
        ]
        for action_id in sorted(_strings(recommendation["action_ids"])):
            action = actions[action_id]
            parts.append(
                f"action {action_id}: status {_text(action['status'])}; "
                f"recorded effectiveness_state {_text(action['effectiveness_state'])}"
            )
        if not recommendation["action_ids"]:
            parts.append("actions: none linked")
        parts.append("action completion does not establish effectiveness")
        emit(f'  recommendation_{index}["{_mermaid_text("; ".join(parts))}"]')
    review = value["review"]
    if is_object(review):
        label = (
            f"Declared review: {_text(review['disposition'])}; reviewer role {_text(review['reviewer_role_id'])}; "
            f"at {_text(review['reviewed_at'])}; rationale: {_text(review['rationale'])}; "
            "declaration is not authenticated human or organisational approval"
        )
        emit(f'  review_note["{_mermaid_text(label)}"]')
    for index, finding in enumerate(_strings(inspection["review_findings"])):
        emit(f'  finding_{index}["{_mermaid_text(finding)}"]')
    return "\n".join(lines) + "\n"


def connect_admitted_outputs(
    graph: object,
    record: object,
    links: object,
    *,
    extraction_case: object = None,
    extraction: object = None,
    timeline_case: object = None,
    timeline: object = None,
) -> JsonObject:
    """Bind explicit context links to replayed synthetic D1/D2 source spans.

    This retrospective view grants no D3 recipient/cutoff entitlement. Matching
    bytes do not verify semantic support or create contributory relationships.
    Canonical JSON-text fingerprints and raw source-byte SHA256 stay distinct.
    """
    if errors := validate_accimap(graph, record):
        raise ValueError("invalid AcciMap: " + "; ".join(errors))
    value = require_object(graph, context="graph")
    canonical = require_object(record, context="record")
    for label, supplied in (
        ("links", links),
        ("extraction_case", extraction_case),
        ("extraction", extraction),
        ("timeline_case", timeline_case),
        ("timeline", timeline),
    ):
        if errors := _json_errors(supplied, label):
            raise ValueError("; ".join(errors))
    if not is_array(links) or len(links) > 256:
        raise ValueError("links must be an array of at most 256 explicit bindings")
    canonical_sources = _index(canonical, "sources", "source_id")
    evidence = _index(canonical, "evidence", "evidence_id")
    admitted: JsonObject = {}
    sources: dict[tuple[str, str, int], JsonObject] = {}
    items: dict[tuple[str, str], JsonObject] = {}
    identities: JsonObject = {}
    for kind, case, supplied_output, verifier, collection, key in (
        (
            "extraction",
            extraction_case,
            extraction,
            verify_extraction,
            "observations",
            "observation_id",
        ),
        ("chronology", timeline_case, timeline, verify_timeline, "events", "id"),
    ):
        if (case is None) != (supplied_output is None):
            raise ValueError(f"{kind}: case and result must be supplied together")
        if case is None:
            continue
        case_value = require_object(case, context=f"{kind} case")
        if case_value.get("case_id") != canonical["case_id"]:
            raise ValueError(f"{kind}: canonical case identity mismatch")
        if not verifier(case, supplied_output):
            raise ValueError(f"{kind}: supplied output fails deterministic admission replay")
        output = require_object(supplied_output, context=f"{kind} result")
        admitted[kind] = output
        identities[kind] = {"input": fingerprint(case), "output": fingerprint(output)}
        for source in object_rows(case_value["sources"]):
            version = source["version"]
            if type(version) is not int:
                raise ValueError("source version must be an integer")
            source_id = _text(source["id"])
            canonical_source = canonical_sources.get(source_id)
            if (
                canonical_source is not None
                and canonical_source.get("screening_state") != "included"
            ):
                raise ValueError("admitted view includes a canonical source not marked included")
            if any(
                entry["source_id"] == source_id
                and (
                    entry["custody_state"] in {"withdrawn", "redacted", "transformed"}
                    or entry.get("redacted") is True
                    or "redaction" in entry
                    or "transformation" in entry
                    or "original_fingerprint" in entry
                )
                for entry in evidence.values()
            ):
                raise ValueError("retrospective view would bypass a canonical evidence restriction")
            sources[kind, source_id, version] = source
        for item in object_rows(output[collection]):
            items[kind, _text(item[key])] = item
    if not admitted:
        raise ValueError("at least one admitted extraction or chronology output is required")
    nodes = _index(value, "nodes", "node_id")
    checked: list[JsonObject] = []
    seen: set[tuple[str, str, str, str]] = set()
    required = {"node_id", "evidence_id", "output_kind", "item_id", "rationale"}
    for raw in links:
        link = require_object(raw, context="source link")
        if set(link) != required or any(
            not isinstance(item, str) or not item.strip() for item in link.values()
        ):
            raise ValueError("source link requires exact nonempty text fields")
        node_id, evidence_id = _text(link["node_id"]), _text(link["evidence_id"])
        kind, item_id = _text(link["output_kind"]), _text(link["item_id"])
        identity = node_id, evidence_id, kind, item_id
        if identity in seen:
            raise ValueError("duplicate source link")
        seen.add(identity)
        if node_id not in nodes or evidence_id not in evidence or (kind, item_id) not in items:
            raise ValueError("source link has an unknown node, evidence or admitted item")
        item = items[kind, item_id]
        span = (
            item if kind == "extraction" else require_object(item["evidence"], context="event span")
        )
        version = span["source_version"]
        if type(version) is not int:
            raise ValueError("span source version must be an integer")
        source_id = _text(span["source_id"])
        source = sources[kind, source_id, version]
        entry = evidence[evidence_id]
        canonical_source = canonical_sources.get(source_id)
        if (
            canonical_source is None
            or canonical_source.get("screening_state") != "included"
            or entry["source_id"] != source_id
            or entry["custody_state"] != "verified"
        ):
            raise ValueError(
                "source link requires included source and untransformed verified evidence"
            )
        if (
            canonical_source["fingerprint"] != fingerprint(source["content"])
            or source["fingerprint"] != span["source_sha256"]
            or entry.get("content") != span["text"]
            or entry["fingerprint"] != fingerprint(span["text"])
        ):
            raise ValueError("source link canonical text/raw-byte/span binding mismatch")
        checked.append(
            {
                **link,
                "source_binding": {
                    key: span[key]
                    for key in (
                        "source_id",
                        "source_version",
                        "source_sha256",
                        "coordinate_system",
                        "start_byte",
                        "end_byte",
                    )
                },
                "relationship": "caller_declared_context_not_semantic_support",
            }
        )
    action_ids = {
        identifier
        for recommendation in object_rows(value["recommendations"])
        for identifier in _strings(recommendation["action_ids"])
    }
    packet: JsonObject = {
        "schema_version": "accimap-source-links-1.0",
        "dataset": "generated-synthetic-only",
        "view": "retrospective-synthetic-not-a-D3-recipient-view",
        "record_binding": value["record_binding"],
        "graph_fingerprint": graph_fingerprint(value),
        "output_bindings": identities,
        "links": sorted(
            checked,
            key=lambda row: tuple(
                _text(row[key]) for key in ("node_id", "evidence_id", "output_kind", "item_id")
            ),
        ),
        "unlinked_node_ids": sorted(set(nodes) - {_text(row["node_id"]) for row in checked}),
        "admitted_outputs": admitted,
        "graph": value,
        "record": canonical,
        "action_register": [
            action
            for action in object_rows(canonical.get("actions"))
            if action["action_id"] in action_ids
        ],
        "limitations": [
            "Source-span binding is not semantic support, causation or source truth.",
            "Temporal asserted/interval edges stay in chronology and never create AcciMap edges.",
            "Action authority and transitions stay with the existing canonical action register.",
            "Synthetic engineering evidence does not qualify clinical or facilitator use.",
        ],
    }
    return deepcopy(packet)


def _extension_value(value: str | list[str]) -> str:
    """Match existing Track 18 JSON-token/text limits without truncation."""
    for text in [value] if isinstance(value, str) else value:
        if len(text.encode("utf-16-le")) // 2 > 2000 or any(
            not (
                ord(char) in (9, 10, 13)
                or (32 <= ord(char) <= 0xD7FF and ord(char) != 127)
                or 0xE000 <= ord(char) <= 0xFFFD
                or 0x10000 <= ord(char) <= 0x10FFFF
            )
            for char in text
        ):
            raise ValueError(
                "Track 18 text limit/XML boundary; use the complete native flowchart view"
            )
    token = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(token.encode("utf-16-le")) // 2 > 8000:
        raise ValueError("Track 18 token limit; use the complete native flowchart view")
    return token


def render_investigation_mermaid(graph: object, record: object) -> str:
    """Project a fully placed companion into the existing Track 18 AcciMap type.

    Reject unsupported placements/size rather than silently omitting evidence.
    The complete native-flowchart renderer remains the explicit fallback.
    """
    if errors := validate_accimap(graph, record):
        raise ValueError("invalid AcciMap: " + "; ".join(errors))
    value, canonical = (
        require_object(graph, context="graph"),
        require_object(record, context="record"),
    )
    nodes = sorted(object_rows(value["nodes"]), key=lambda row: _text(row["node_id"]))
    if any(node["level_id"] is None for node in nodes):
        raise ValueError(
            "Track 18 requires explicit placement; use the complete native flowchart view"
        )
    statements, factors = (
        _index(canonical, "statements", "statement_id"),
        _index(canonical, "factors", "factor_id"),
    )
    actions = _index(canonical, "actions", "action_id")
    profile = PROFILES[_text(value["profile_id"])]
    levels = {key: index + 1 for index, (key, _) in enumerate(profile)}
    names = {_text(node["node_id"]): f"n{index}" for index, node in enumerate(nodes)}
    description = [
        "DRAFT SYNTHETIC; analyst-declared links, structural checks only; no causal or organisational approval.",
        f"Case state {canonical['state']}; record {fingerprint(canonical)}; graph {graph_fingerprint(value)}.",
        f"Declared review (not authenticated): {json.dumps(value['review'], ensure_ascii=False)}.",
        *[f"Gap: {gap}" for gap in _strings(value["gaps"])],
    ]
    for recommendation in object_rows(value["recommendations"]):
        statement_id = _text(recommendation["statement_id"])
        statement = statements[statement_id]
        description.append(
            f"Recommendation {statement_id}: {statement['text']}; {'; '.join(_statement_context(statement))}; mechanism: {recommendation['mechanism']}; targets: {json.dumps([recommendation['target_node_ids'], recommendation['target_edge_ids']])}."
        )
        for action_id in _strings(recommendation["action_ids"]):
            description.append(
                f"Canonical action (completion is not effectiveness): {json.dumps(actions[action_id], ensure_ascii=False, separators=(',', ':'))}."
            )
        if not recommendation["action_ids"]:
            description.append("No implementation action is linked.")
    if not value["recommendations"]:
        description.append("No recommendations are linked.")
    lines = [
        "accimap-beta",
        "title " + _extension_value("DRAFT SYNTHETIC ACCIMAP: " + _text(value["question"])),
        "accTitle " + _extension_value("Synthetic AcciMap; profile " + _text(value["profile_id"])),
        "accDescr " + _extension_value(" ".join(description)),
        "option levels=" + _extension_value([label for _, label in profile]),
    ]
    for node in nodes:
        node_id, statement_id = _text(node["node_id"]), _text(node["statement_id"])
        statement = statements[statement_id]
        provenance = require_object(statement["provenance"], context="statement provenance")
        label = f"{node_id}: {statement['text']}; statement {statement_id}; kind {statement['kind']}; placement: {node['placement_rationale']}"
        if node["kind"] == "factor":
            factor_id = _text(node["factor_id"])
            label += f"; factor {factor_id}: {factors[factor_id]['status']}"
        kind = "factor" if node["kind"] == "factor" else "event"
        lines.append(
            f"node {names[node_id]} {kind} {_extension_value(label)} level={levels[_text(node['level_id'])]} canonicalId={_extension_value(node_id)} source={_extension_value(_text(provenance['source_id']))} status={_extension_value(_text(statement['kind']))} review={_extension_value(_text(provenance['review_state']))} uncertainty={_extension_value(_text(statement.get('uncertainty', 'none recorded')))}"
        )
    for index, edge in enumerate(
        sorted(object_rows(value["edges"]), key=lambda row: _text(row["edge_id"]))
    ):
        if re.fullmatch(r"[\s\ufeff]*", _text(edge["rationale"])):
            raise ValueError(
                "Track 18 label whitespace boundary; use the complete native flowchart view"
            )
        lines.append(
            f"edge e{index} {names[_text(edge['from_node_id'])]} -> {names[_text(edge['to_node_id'])]} {_extension_value(_text(edge['rationale']))} kind=causal canonicalId={_extension_value(_text(edge['edge_id']))} status={_extension_value(_text(edge['status']))} evidence={_extension_value(_strings(edge['evidence_ids']))} counterevidence={_extension_value(_strings(edge['conflicting_evidence_ids']))} uncertainty={_extension_value(_text(edge['uncertainty']))}"
        )
    output = "\n".join(lines) + "\n"
    if len(output.encode("utf-8")) > 262144 or len(output.encode("utf-16-le")) // 2 > 50000:
        raise ValueError("Track 18 source limit; use the complete native flowchart view")
    if re.search(r"%%[\s\ufeff]*\{|(?:^|[\n\r\u2028\u2029])[\s\ufeff]*---(?:[\s\ufeff]|$)", output):
        raise ValueError(
            "Track 18 standalone source policy boundary; use the complete native flowchart view"
        )
    return output


def _unique_object(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    raise ValueError(f"non-finite JSON number: {value}")


def _read_json(path: Path) -> object:
    if not path.is_file():
        raise ValueError("input must be a readable regular file")
    with path.open("rb") as stream:
        payload = stream.read(MAX_INPUT_BYTES + 1)
    if len(payload) > MAX_INPUT_BYTES:
        raise ValueError("input file exceeds 2 MiB")
    value: object = json.loads(
        payload.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_reject_constant
    )
    if errors := _json_errors(value, "input"):
        raise ValueError("; ".join(errors))
    return value


def main(argv: Sequence[str] | None = None) -> int:
    """Validate or render supplied synthetic files; never write or contact a service."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "render", "render-investigation"))
    parser.add_argument("graph", help="AcciMap companion JSON file")
    parser.add_argument(
        "--record", required=True, help="Bound canonical synthetic safety-work JSON"
    )
    args = parser.parse_args(argv)
    command: object = args.command
    graph_path: object = args.graph
    record_path: object = args.record
    try:
        graph = _read_json(Path(_text(graph_path)))
        record = _read_json(Path(_text(record_path)))
        if command in ("render", "render-investigation"):
            output = (render_mermaid if command == "render" else render_investigation_mermaid)(
                graph, record
            )
            print(output, end="")
            return 0
        inspection = inspect_accimap(graph, record)
    except (OSError, ValueError, RecursionError) as error:
        inspection = _invalid_inspection([f"input/render: {error}"])
    print(
        json.dumps(inspection, sort_keys=True),
        file=sys.stderr if command in ("render", "render-investigation") else sys.stdout,
    )
    return 0 if inspection["structurally_valid"] is True else 2


if __name__ == "__main__":
    raise SystemExit(main())
