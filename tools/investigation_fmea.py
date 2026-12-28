"""Source-linked FMEA prospective failure-mode worksheet using native Mermaid."""

from __future__ import annotations

from tools.investigation_representations import (
    View,
    admit_record,
    entity_index,
    flowchart,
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

FMEA_PROFILE = "fmea-scale-worksheet-1"
SCALE_METHODS = frozenset({"fmea_rpn_1_10", "hfmea_hazard_1_4"})
TITLE = "Supplied FMEA prospective failure-mode worksheet"


def _optional_score(value: object, *, max_value: int, context: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= max_value):
        raise ValueError(f"{context} must be null or an integer in 1..{max_value}")
    return value


def project_fmea(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "FMEA worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scale_method",
            "scope_statement_id",
            "assumption_statement_ids",
            "steps",
            "failure_modes",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "FMEA worksheet",
    )
    if supplied["schema_version"] != "fmea-1":
        raise ValueError("fmea schema_version must be fmea-1")
    scale_method = text(supplied["scale_method"], "FMEA scale_method")
    if scale_method not in SCALE_METHODS:
        raise ValueError(f"unsupported FMEA scale_method: {scale_method}")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="FMEA scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    step_rows = rows(supplied["steps"], "FMEA process step", 64)
    if not step_rows:
        raise ValueError("FMEA worksheet requires at least one process step")
    nodes: list[tuple[str, str]] = []
    edges: list[tuple[str, str, str]] = []
    bindings: list[JsonObject] = []
    step_ids: set[str] = set()
    prev_step: str | None = None
    for row in step_rows:
        shape(row, set(CLAIM_FIELDS), set(), "FMEA process step")
        claim = make_claim(row, indexed, context="FMEA process step")
        step_ids.add(claim["id"])
        label = assessed_label("Process step", claim, indexed)
        nodes.append((claim["id"], label))
        bindings.append(
            {
                "id": claim["id"],
                "kind": "process_step",
                "canonical_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "display_label": label,
            }
        )
        if prev_step is not None:
            edges.append((prev_step, claim["id"], "declared sequence"))
        prev_step = claim["id"]

    fm_rows = rows(supplied["failure_modes"], "FMEA failure mode", WORKSHEET_NODE_LIMIT)
    failure_summaries: list[JsonObject] = []
    for row in fm_rows:
        if scale_method == "fmea_rpn_1_10":
            shape(
                row,
                set(CLAIM_FIELDS) | {"step_id", "severity", "occurrence", "detection"},
                {"action_ids"},
                "FMEA failure mode",
            )
            sev = _optional_score(row["severity"], max_value=10, context="FMEA severity")
            occ = _optional_score(row["occurrence"], max_value=10, context="FMEA occurrence")
            det = _optional_score(row["detection"], max_value=10, context="FMEA detection")
            rpn: int | None = sev * occ * det if (sev and occ and det) else None
            scores: JsonObject = {
                "scale_method": scale_method,
                "severity": sev,
                "occurrence": occ,
                "detection": det,
                "rpn": rpn,
            }
            score_label = (
                f"RPN={rpn if rpn is not None else 'incomplete'} (S={sev}, O={occ}, D={det})"
            )
        else:
            shape(
                row,
                set(CLAIM_FIELDS) | {"step_id", "severity", "probability"},
                {"action_ids"},
                "HFMEA failure mode",
            )
            sev = _optional_score(row["severity"], max_value=4, context="HFMEA severity")
            prob = _optional_score(row["probability"], max_value=4, context="HFMEA probability")
            hazard: int | None = sev * prob if (sev and prob) else None
            scores = {
                "scale_method": scale_method,
                "severity": sev,
                "probability": prob,
                "hazard_score": hazard,
            }
            score_label = (
                f"Hazard={hazard if hazard is not None else 'incomplete'} (S={sev}, P={prob})"
            )

        claim = make_claim(row, indexed, context="FMEA failure mode")
        step_id = text(row["step_id"], "FMEA failure mode step_id")
        if step_id not in step_ids:
            raise ValueError("FMEA failure mode references an absent process step")
        linked_actions = (
            canonical_ids(row["action_ids"], "actions", indexed) if "action_ids" in row else []
        )
        label = assessed_label("Potential failure mode", claim, indexed) + f" | {score_label}"
        nodes.append((claim["id"], label))
        edges.append((step_id, claim["id"], "potential failure mode"))
        failure_summaries.append(
            {
                "id": claim["id"],
                "step_id": step_id,
                "statement_id": claim["statement_id"],
                "assessment": claim["assessment"],
                "scores": scores,
                "action_ids": linked_actions,
                "observed_event_claimed": False,
            }
        )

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
        "scale_method": scale_method,
        "bindings": bindings,
        "failure_modes": failure_summaries,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "complete_analysis_established": False,
        "causation_established": False,
        "observed_events_claimed": False,
        "cross_scale_conversion_performed": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="fmea",
        profile=FMEA_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=flowchart(TITLE, nodes, edges, direction="TB"),
        reading=reading,
        limitations=[
            "Potential failure modes are prospective declarations, not observed clinical events.",
            "Generic FMEA RPN (1-10) and VA HFMEA hazard score (1-4) remain strictly separate and are never converted between scales.",
            "Missing ordinal assessments remain null and produce incomplete scores rather than imputed defaults.",
        ],
    )


def verify_fmea_view(view: object) -> bool:
    return replay_verify(view, method="fmea", profile=FMEA_PROFILE, projector=project_fmea)
