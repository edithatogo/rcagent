"""Source-linked BPMN 2.0 collaboration subset views using the existing extension."""

from __future__ import annotations

from tools.investigation_representations import (
    MAX_EDGES,
    MAX_SOURCE_BYTES,
    View,
    admit_record,
    entity_index,
    json_object,
    make_view,
    text,
)
from tools.investigation_worksheet import (
    CLAIM_FIELDS,
    WORKSHEET_NODE_LIMIT,
    assessed_label,
    canonical_ids,
    make_claim,
    optional_statement,
    replay_verify,
    resolve_worksheet,
    rows,
    shape,
)
from tools.json_shapes import JsonObject

BPMN_PROFILE = "bpmn-review-process-1"
DIRECTIONS = frozenset({"LR", "TB"})
EVENT_KEYWORDS = frozenset({"start", "intermediate", "boundary", "end", "throw"})
EVENT_TRIGGERS = frozenset({"none", "message", "timer", "signal"})
GATEWAY_KEYWORDS = frozenset({"xor", "and", "or", "event-gateway", "complex"})
TASK_TYPES = frozenset({"user", "service", "send", "receive", "manual", "script", "business-rule"})
FLOW_KINDS = frozenset({"sequence", "message"})
TITLE = "Supplied BPMN cross-team review workflow"
DESCRIPTION = (
    "Generated synthetic source-linked BPMN collaboration subset. Flows express supplied "
    "process design, not automated execution, observed performance or effectiveness."
)


def _bpmn_quote(value: str) -> str:
    cleaned = value.replace("\n", " ").replace("\r", " ").replace("\\", "/").replace('"', "'")
    return f'"{cleaned}"'


def _bpmn_meta(value: str) -> str:
    return value.replace("\n", " ").replace("\r", " ").strip()


def project_bpmn(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "BPMN worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "direction",
            "scope_statement_id",
            "assumption_statement_ids",
            "elements",
            "flows",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "BPMN worksheet",
    )
    if supplied["schema_version"] != "bpmn-1":
        raise ValueError("bpmn schema_version must be bpmn-1")
    direction = text(supplied["direction"], "BPMN direction")
    if direction not in DIRECTIONS:
        raise ValueError(f"unsupported BPMN direction: {direction}")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="BPMN scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    elem_rows = rows(supplied["elements"], "BPMN element", WORKSHEET_NODE_LIMIT)
    if not elem_rows:
        raise ValueError("BPMN worksheet requires at least one element")

    lines = [
        f"bpmn-beta {direction}",
        f"title {_bpmn_meta(TITLE)}",
        f"accTitle: {_bpmn_meta(TITLE)}",
        f"accDescr: {_bpmn_meta(DESCRIPTION)}",
    ]
    generated: dict[str, str] = {}
    bindings: list[JsonObject] = []
    for idx, row in enumerate(elem_rows):
        shape(
            row,
            set(CLAIM_FIELDS) | {"kind", "keyword"},
            {"qualifier"},
            "BPMN element",
        )
        claim = make_claim(row, indexed, context="BPMN element")
        kind = text(row["kind"], "BPMN element kind")
        keyword = text(row["keyword"], "BPMN element keyword")
        qualifier = text(row["qualifier"], "BPMN element qualifier") if "qualifier" in row else None
        nid = f"n{idx}"
        generated[claim["id"]] = nid
        label = text(assessed_label(keyword.title(), claim, indexed), "BPMN element label")
        if kind == "event":
            if keyword not in EVENT_KEYWORDS:
                raise ValueError(f"unsupported BPMN event keyword: {keyword}")
            if qualifier is not None and qualifier not in EVENT_TRIGGERS:
                raise ValueError(f"unsupported BPMN event trigger: {qualifier}")
            trig = f" {qualifier}" if qualifier and qualifier != "none" else ""
            lines.append(f"{keyword}{trig} {nid} {_bpmn_quote(label)}")
        elif kind == "activity":
            if keyword != "task":
                raise ValueError(f"unsupported BPMN activity keyword: {keyword}")
            if qualifier is not None and qualifier not in TASK_TYPES:
                raise ValueError(f"unsupported BPMN task type: {qualifier}")
            ttype = f"{qualifier} " if qualifier else ""
            lines.append(f"{ttype}task {nid} {_bpmn_quote(label)}")
        elif kind == "gateway":
            if keyword not in GATEWAY_KEYWORDS:
                raise ValueError(f"unsupported BPMN gateway keyword: {keyword}")
            lines.append(f"{keyword} {nid} {_bpmn_quote(label)}")
        else:
            raise ValueError(f"unsupported BPMN element kind: {kind}")
        bindings.append(
            {
                "id": nid,
                "kind": kind,
                "keyword": keyword,
                "qualifier": qualifier,
                "declaration_id": claim["id"],
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )

    flow_rows = rows(supplied["flows"], "BPMN flow", MAX_EDGES)
    relationships: list[JsonObject] = []
    for idx, row in enumerate(flow_rows):
        shape(
            row,
            set(CLAIM_FIELDS) | {"from_id", "to_id", "kind"},
            {"label"},
            "BPMN flow",
        )
        claim = make_claim(row, indexed, context="BPMN flow")
        from_id = text(row["from_id"], "BPMN flow from_id")
        to_id = text(row["to_id"], "BPMN flow to_id")
        if from_id not in generated or to_id not in generated:
            raise ValueError("BPMN flow references an absent element")
        fkind = text(row["kind"], "BPMN flow kind")
        if fkind not in FLOW_KINDS:
            raise ValueError(f"unsupported BPMN flow kind: {fkind}")
        flabel = _bpmn_meta(text(row["label"], "BPMN flow label")) if "label" in row else ""
        src, dst = generated[from_id], generated[to_id]
        if fkind == "message":
            lines.append(f"{src} -.-> {dst}" if not flabel else f"{src} -. {flabel} .-> {dst}")
        else:
            lines.append(f"{src} --> {dst}" if not flabel else f"{src} -- {flabel} --> {dst}")
        relationships.append(
            {
                "id": f"e{idx}",
                "from_id": src,
                "to_id": dst,
                "from_declaration_id": from_id,
                "to_declaration_id": to_id,
                "kind": fkind,
                "label": flabel,
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
            }
        )

    mermaid = "\n".join(lines) + "\n"
    if len(mermaid.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("BPMN Mermaid source exceeds byte limit")
    worksheet, missing = resolve_worksheet(
        scope_statement_id=scope_id,
        assumption_statement_ids=assumptions,
        review_ids=review_ids,
        decision_statement_ids=decision_ids,
        action_ids=action_ids,
        indexed=indexed,
    )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied,
        "direction": direction,
        "bindings": bindings,
        "relationships": relationships,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "parseBpmn / validateBpmn in the public TypeScript consumer",
        "execution_engine": False,
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="bpmn",
        profile=BPMN_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=mermaid,
        reading=reading,
        limitations=[
            "Supplied BPMN 2.0 notation subset only; not an executable process engine or workflow authorisation.",
            "Python admission replays canonical references; parseBpmn and validateBpmn own syntax and structural validation.",
        ],
    )


def verify_bpmn_view(view: object) -> bool:
    return replay_verify(view, method="bpmn", profile=BPMN_PROFILE, projector=project_bpmn)
