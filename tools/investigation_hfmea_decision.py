"""Bounded VA HFMEA decision-tree companion over one replay-valid HFMEA view."""

from __future__ import annotations

import html
from typing import cast

from tools.evidence_core import fingerprint
from tools.investigation_fmea import verify_fmea_view
from tools.investigation_representations import entity_index, json_object, text
from tools.investigation_worksheet import canonical_ids, shape
from tools.json_shapes import JsonObject, is_array

HFMEA_DECISION_SCHEMA_VERSION = "hfmea-decision-tree-1"
HFMEA_HAZARD_THRESHOLD = 8
MAX_DECISIONS = 256

_DECISION_REQUIRED = {
    "failure_mode_id",
    "author_role_id",
    "basis_statement_ids",
    "counterevidence_statement_ids",
    "single_point_weakness",
    "effective_control_exists",
    "readily_apparent",
}
_DECISION_OPTIONAL = {"action_ids", "outcome_measure", "uncertainty"}


def _optional_bool(value: object, context: str) -> bool | None:
    if value is None:
        return None
    if not isinstance(value, bool):
        raise ValueError(f"{context} must be a boolean or null")
    return value


def _optional_text(value: object, context: str) -> str | None:
    if value is None:
        return None
    return text(value, context)


def _escape_md(value: str) -> str:
    return html.escape(value, quote=False).replace("|", "\\|").replace("\n", " ")


def _evaluate_branch(
    *,
    hazard_score: int | None,
    single_point_weakness: bool | None,
    effective_control_exists: bool | None,
    readily_apparent: bool | None,
) -> tuple[str, str, list[str], list[str]]:
    if hazard_score is None:
        return ("incomplete", "missing_hazard_score", ["hazard_score_missing"], ["hazard_score"])

    path: list[str] = []
    if hazard_score >= HFMEA_HAZARD_THRESHOLD:
        path.append("hazard_ge_8")
    else:
        path.append("hazard_lt_8")
        if single_point_weakness is None:
            path.append("single_point_missing")
            return (
                "incomplete",
                "missing_single_point_weakness",
                path,
                ["single_point_weakness"],
            )
        if not single_point_weakness:
            path.append("single_point_no")
            return ("stop", "not_single_point_weakness", path, [])
        path.append("single_point_yes")

    if effective_control_exists is None:
        path.append("effective_control_missing")
        return (
            "incomplete",
            "missing_effective_control_exists",
            path,
            ["effective_control_exists"],
        )
    if effective_control_exists:
        path.append("effective_control_yes")
        return ("stop", "effective_control_exists", path, [])
    path.append("effective_control_no")

    if readily_apparent is None:
        path.append("readily_apparent_missing")
        return ("incomplete", "missing_readily_apparent", path, ["readily_apparent"])
    if readily_apparent:
        path.append("readily_apparent_yes")
        return ("stop", "readily_apparent", path, [])
    path.append("readily_apparent_no")
    return ("proceed", "action_required", path, [])


def evaluate_hfmea_decision_tree(view: object, selection: object) -> JsonObject:
    """Replay-verify an HFMEA view and deterministically evaluate decision-tree branches."""
    if not verify_fmea_view(view):
        raise ValueError("FMEA view failed replay verification")
    view_obj = json_object(view, "HFMEA view")
    reading = json_object(view_obj["reading"], "HFMEA view reading")
    if reading.get("scale_method") != "hfmea_hazard_1_4":
        raise ValueError(
            "HFMEA decision tree requires scale_method 'hfmea_hazard_1_4'; "
            "generic FMEA RPN is never converted"
        )

    source_view_fp = text(view_obj["view_fingerprint"], "HFMEA view fingerprint")
    supplied = json_object(selection, "HFMEA decision selection")
    shape(
        supplied,
        {"schema_version", "source_view_fingerprint", "decisions"},
        set(),
        "HFMEA decision selection",
    )
    if supplied["schema_version"] != HFMEA_DECISION_SCHEMA_VERSION:
        raise ValueError(f"HFMEA decision schema_version must be {HFMEA_DECISION_SCHEMA_VERSION}")
    if supplied["source_view_fingerprint"] != source_view_fp:
        raise ValueError("HFMEA decision source_view_fingerprint mismatch")

    canonical_record = json_object(reading["canonical_record"], "HFMEA canonical record")
    indexed = entity_index(canonical_record)

    fm_by_id: dict[str, JsonObject] = {}
    raw_fms = reading.get("failure_modes")
    if is_array(raw_fms):
        for item in raw_fms:
            fm = json_object(item, "HFMEA failure mode")
            fm_by_id[text(fm["id"], "HFMEA failure mode id")] = fm

    raw_decisions = supplied["decisions"]
    if not is_array(raw_decisions) or len(raw_decisions) > MAX_DECISIONS:
        raise ValueError("HFMEA decisions must be a bounded array")
    decision_rows = [json_object(item, "HFMEA decision") for item in raw_decisions]
    seen_fm_ids: set[str] = set()
    evaluated: list[JsonObject] = []

    for row in decision_rows:
        shape(row, _DECISION_REQUIRED, _DECISION_OPTIONAL, "HFMEA decision")
        fm_id = text(row["failure_mode_id"], "HFMEA decision failure_mode_id")
        if fm_id not in fm_by_id:
            raise ValueError(f"HFMEA decision references an absent failure mode: {fm_id}")
        if fm_id in seen_fm_ids:
            raise ValueError(f"HFMEA decision contains duplicate failure_mode_id: {fm_id}")
        seen_fm_ids.add(fm_id)

        author_role_id = text(row["author_role_id"], "HFMEA decision author_role_id")
        entry = indexed.get(author_role_id)
        if entry is None or entry[0] != "roles":
            raise ValueError(f"HFMEA decision references an invalid role: {author_role_id}")

        basis_ids = canonical_ids(row["basis_statement_ids"], "statements", indexed)
        counter_ids = canonical_ids(row["counterevidence_statement_ids"], "statements", indexed)
        action_ids = (
            canonical_ids(row["action_ids"], "actions", indexed) if "action_ids" in row else []
        )
        spw = _optional_bool(row["single_point_weakness"], "single_point_weakness")
        effective = _optional_bool(row["effective_control_exists"], "effective_control_exists")
        apparent = _optional_bool(row["readily_apparent"], "readily_apparent")
        outcome_measure = (
            _optional_text(row["outcome_measure"], "outcome_measure")
            if "outcome_measure" in row
            else None
        )
        uncertainty = (
            _optional_text(row["uncertainty"], "uncertainty") if "uncertainty" in row else None
        )

        fm = fm_by_id[fm_id]
        scores = json_object(fm["scores"], "HFMEA failure mode scores")
        raw_hazard = scores.get("hazard_score")
        hazard_score = (
            raw_hazard if isinstance(raw_hazard, int) and not isinstance(raw_hazard, bool) else None
        )

        disposition, reason, branch_path, missing_inputs = _evaluate_branch(
            hazard_score=hazard_score,
            single_point_weakness=spw,
            effective_control_exists=effective,
            readily_apparent=apparent,
        )
        evaluated.append(
            {
                "failure_mode_id": fm_id,
                "statement_id": fm["statement_id"],
                "author_role_id": author_role_id,
                "basis_statement_ids": basis_ids,
                "counterevidence_statement_ids": counter_ids,
                "severity": scores.get("severity"),
                "probability": scores.get("probability"),
                "hazard_score": hazard_score,
                "single_point_weakness": spw,
                "effective_control_exists": effective,
                "readily_apparent": apparent,
                "disposition": disposition,
                "disposition_reason": reason,
                "branch_path": branch_path,
                "missing_inputs": missing_inputs,
                "action_ids": action_ids,
                "outcome_measure": outcome_measure,
                "uncertainty": uncertainty,
                "observed_event_claimed": False,
                "approval_inferred": False,
            }
        )

    evaluated.sort(key=lambda item: str(item["failure_mode_id"]))
    selection_fp = fingerprint(supplied)
    counts = {
        "proceed": sum(1 for item in evaluated if item["disposition"] == "proceed"),
        "stop": sum(1 for item in evaluated if item["disposition"] == "stop"),
        "incomplete": sum(1 for item in evaluated if item["disposition"] == "incomplete"),
    }
    payload: JsonObject = {
        "schema_version": HFMEA_DECISION_SCHEMA_VERSION,
        "source_view_fingerprint": source_view_fp,
        "selection_fingerprint": selection_fp,
        "scale_method": "hfmea_hazard_1_4",
        "hazard_threshold": HFMEA_HAZARD_THRESHOLD,
        "decisions": evaluated,
        "counts": counts,
        "observed_event_claimed": False,
        "cross_scale_conversion_performed": False,
        "approval_inferred": False,
        "complete_analysis_established": False,
    }
    payload["digest"] = fingerprint(payload)
    return payload


def _mermaid_decision_tree() -> str:
    return (
        "```mermaid\n"
        "flowchart TD\n"
        '    START["HFMEA Potential Failure Mode (1-4 x 1-4)"] --> HS{"Hazard score >= 8?"}\n'
        '    HS -- "Missing" --> INC1["Incomplete: missing hazard_score"]\n'
        '    HS -- "Yes (>= 8)" --> CTRL{"Effective control exists?"}\n'
        '    HS -- "No (< 8)" --> SPW{"Single-point weakness?"}\n'
        '    SPW -- "Missing" --> INC2["Incomplete: missing single_point_weakness"]\n'
        '    SPW -- "No" --> STOP1["Stop: not single-point weakness"]\n'
        '    SPW -- "Yes" --> CTRL\n'
        '    CTRL -- "Missing" --> INC3["Incomplete: missing effective_control_exists"]\n'
        '    CTRL -- "Yes" --> STOP2["Stop: effective control exists"]\n'
        '    CTRL -- "No" --> APP{"So obvious / readily apparent?"}\n'
        '    APP -- "Missing" --> INC4["Incomplete: missing readily_apparent"]\n'
        '    APP -- "Yes" --> STOP3["Stop: readily apparent"]\n'
        '    APP -- "No" --> PROC["Proceed: action and outcome measure required"]\n'
        "```"
    )


def render_hfmea_decision_markdown(view: object, selection: object) -> str:
    """Render the evaluated HFMEA decision tree as native Mermaid plus a Markdown table."""
    result = evaluate_hfmea_decision_tree(view, selection)
    decisions = cast(list[JsonObject], result["decisions"])
    counts = cast(dict[str, int], result["counts"])
    lines = [
        "# VA HFMEA Decision-Tree Companion",
        "",
        f"- **Schema:** `{result['schema_version']}`",
        f"- **Source view fingerprint:** `{result['source_view_fingerprint']}`",
        f"- **Selection fingerprint:** `{result['selection_fingerprint']}`",
        f"- **Result digest:** `{result['digest']}`",
        f"- **Scale method:** `{result['scale_method']}` (hazard threshold `>= {result['hazard_threshold']}`; no RPN-to-HFMEA conversion)",
        f"- **Counts:** proceed={counts['proceed']}, stop={counts['stop']}, incomplete={counts['incomplete']}",
        "",
        _mermaid_decision_tree(),
        "",
        "| Failure mode | Hazard (SxP) | Disposition | Reason | Missing inputs | Actions | Outcome measure | Uncertainty |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in decisions:
        fm_id = _escape_md(str(row["failure_mode_id"]))
        sev = row["severity"]
        prob = row["probability"]
        hs = row["hazard_score"]
        hazard_text = f"{hs} ({sev}x{prob})" if hs is not None else f"incomplete ({sev}x{prob})"
        missing = ", ".join(cast(list[str], row["missing_inputs"])) or "none"
        actions = ", ".join(cast(list[str], row["action_ids"])) or "none"
        outcome = (
            _escape_md(str(row["outcome_measure"])) if row["outcome_measure"] else "unspecified"
        )
        uncertainty = _escape_md(str(row["uncertainty"])) if row["uncertainty"] else "none"
        lines.append(
            f"| {fm_id} | {hazard_text} | {row['disposition']} | {row['disposition_reason']} | "
            f"{_escape_md(missing)} | {_escape_md(actions)} | {outcome} | {uncertainty} |"
        )
    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "- Potential failure modes are prospective declarations, not observed clinical events.",
            "- Missing assessments stay `incomplete` and are never imputed.",
            "- Generic FMEA RPN (1-10) and VA HFMEA hazard score (1-4) remain strictly separate; no RPN-to-HFMEA conversion is performed.",
            "- This companion confers no clinical, legal, safety, or operational approval.",
        ]
    )
    return "\n".join(lines) + "\n"
