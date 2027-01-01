"""Tests for the bounded VA HFMEA decision-tree companion (IR09 / #170)."""

from __future__ import annotations

from copy import deepcopy
from typing import cast

import pytest

from tools.evidence_core import fingerprint
from tools.investigation_fmea import project_fmea
from tools.investigation_hfmea_decision import (
    HFMEA_DECISION_SCHEMA_VERSION,
    HFMEA_HAZARD_THRESHOLD,
    evaluate_hfmea_decision_tree,
    render_hfmea_decision_markdown,
)
from tools.json_shapes import JsonObject

_INSTANT = "2026-08-01T00:00:00Z"


def _claim(item_id: str, statement_id: str, **extra: object) -> JsonObject:
    row: JsonObject = {
        "id": item_id,
        "statement_id": statement_id,
        "author_role_id": "aut",
        "basis_statement_ids": [statement_id],
        "counterevidence_statement_ids": [],
        "uncertainty": "Synthetic development uncertainty",
    }
    row.update(extra)
    return row


def _common_ws() -> JsonObject:
    return {
        "scope_statement_id": "st-scope",
        "assumption_statement_ids": ["st-assump"],
        "review_ids": [],
        "decision_statement_ids": ["st-dec"],
        "action_ids": [],
    }


def _base_record() -> JsonObject:
    texts = {
        "st-scope": "Synthetic scope.",
        "st-assump": "Synthetic assumption.",
        "st-dec": "Synthetic recorded decision.",
        "st-1": "Synthetic step.",
        "st-3": "Synthetic failure mode.",
    }
    sources: list[JsonObject] = []
    statements: list[JsonObject] = []
    for sid, value in texts.items():
        src_id = f"src-{sid}"
        sources.append(
            {
                "source_id": src_id,
                "source_type": "record",
                "title": f"Synthetic {sid}",
                "fingerprint": fingerprint(value),
                "acquired_at": _INSTANT,
                "authority": "synthetic",
                "screening_state": "included",
            }
        )
        statements.append(
            {
                "statement_id": sid,
                "kind": "decision" if sid == "st-dec" else "hypothesis",
                "text": value,
                "provenance": {
                    "source_id": src_id,
                    "author_role_id": "aut",
                    "recorded_at": _INSTANT,
                    "review_state": "reviewed",
                },
            }
        )
    return {
        "schema_version": "1.1",
        "case_id": "case-ir09-hfmea-dt-synthetic",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic worksheet",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "syn-hfmea-001",
            "reconciled_at": _INSTANT,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic author"},
            {"role_id": "rev", "role_type": "synthetic reviewer"},
        ],
        "sources": sources,
        "artefacts": [],
        "evidence": [],
        "statements": statements,
        "relationships": [],
        "factors": [],
        "events": [],
        "actions": [],
        "reviews": [],
        "outcomes": [],
        "referrals": [],
    }


def _hfmea_view(
    failure_modes: list[JsonObject],
    *,
    scale_method: str = "hfmea_hazard_1_4",
) -> tuple[JsonObject, JsonObject]:
    record = _base_record()
    fp = fingerprint(record)
    spec: JsonObject = {
        "schema_version": "fmea-1",
        "scale_method": scale_method,
        **_common_ws(),
        "steps": [_claim("s1", "st-1")],
        "failure_modes": failure_modes,
    }
    view = cast(JsonObject, project_fmea(record, spec, expected_fingerprint=fp))
    return record, view


def _decision(
    fm_id: str,
    *,
    single_point_weakness: bool | None = None,
    effective_control_exists: bool | None = None,
    readily_apparent: bool | None = None,
    action_ids: list[str] | None = None,
    outcome_measure: str | None = None,
    uncertainty: str | None = None,
    basis_statement_ids: list[str] | None = None,
    counterevidence_statement_ids: list[str] | None = None,
) -> JsonObject:
    row: JsonObject = {
        "failure_mode_id": fm_id,
        "author_role_id": "aut",
        "basis_statement_ids": ["st-3"] if basis_statement_ids is None else basis_statement_ids,
        "counterevidence_statement_ids": (
            [] if counterevidence_statement_ids is None else counterevidence_statement_ids
        ),
        "single_point_weakness": single_point_weakness,
        "effective_control_exists": effective_control_exists,
        "readily_apparent": readily_apparent,
    }
    if action_ids is not None:
        row["action_ids"] = action_ids
    if outcome_measure is not None:
        row["outcome_measure"] = outcome_measure
    if uncertainty is not None:
        row["uncertainty"] = uncertainty
    return row


def _selection(view: JsonObject, decisions: list[JsonObject]) -> JsonObject:
    return {
        "schema_version": HFMEA_DECISION_SCHEMA_VERSION,
        "source_view_fingerprint": view["view_fingerprint"],
        "decisions": decisions,
    }


@pytest.mark.parametrize(
    (
        "severity",
        "probability",
        "spw",
        "effective",
        "apparent",
        "expected_disposition",
        "expected_reason",
        "expected_branch_tail",
    ),
    [
        # Hazard >= 8 (skips single-point weakness check)
        (2, 4, None, True, None, "stop", "effective_control_exists", "effective_control_yes"),
        (3, 4, False, False, True, "stop", "readily_apparent", "readily_apparent_yes"),
        (4, 4, None, False, False, "proceed", "action_required", "readily_apparent_no"),
        # Hazard < 8 (requires single-point weakness check)
        (1, 3, False, None, None, "stop", "not_single_point_weakness", "single_point_no"),
        (2, 3, True, True, None, "stop", "effective_control_exists", "effective_control_yes"),
        (2, 2, True, False, True, "stop", "readily_apparent", "readily_apparent_yes"),
        (1, 1, True, False, False, "proceed", "action_required", "readily_apparent_no"),
    ],
)
def test_hfmea_decision_tree_exercises_every_branch(
    severity: int,
    probability: int,
    spw: bool | None,
    effective: bool | None,
    apparent: bool | None,
    expected_disposition: str,
    expected_reason: str,
    expected_branch_tail: str,
) -> None:
    _, view = _hfmea_view(
        [_claim("fm1", "st-3", step_id="s1", severity=severity, probability=probability)]
    )
    selection = _selection(
        view,
        [
            _decision(
                "fm1",
                single_point_weakness=spw,
                effective_control_exists=effective,
                readily_apparent=apparent,
                action_ids=[],
                outcome_measure="Zero wrong-dose administrations"
                if expected_disposition == "proceed"
                else None,
            )
        ],
    )
    result = evaluate_hfmea_decision_tree(view, selection)
    assert result["hazard_threshold"] == HFMEA_HAZARD_THRESHOLD == 8
    assert result["scale_method"] == "hfmea_hazard_1_4"
    assert result["observed_event_claimed"] is False
    assert result["cross_scale_conversion_performed"] is False
    assert result["approval_inferred"] is False
    assert result["complete_analysis_established"] is False

    decisions = cast(list[JsonObject], result["decisions"])
    assert len(decisions) == 1
    row = decisions[0]
    assert row["hazard_score"] == severity * probability
    assert row["disposition"] == expected_disposition
    assert row["disposition_reason"] == expected_reason
    assert row["missing_inputs"] == []
    assert cast(list[str], row["branch_path"])[-1] == expected_branch_tail
    assert row["observed_event_claimed"] is False
    assert row["approval_inferred"] is False


@pytest.mark.parametrize(
    ("severity", "probability", "spw", "effective", "apparent", "expected_missing"),
    [
        (None, 4, None, False, False, ["hazard_score"]),
        (3, None, True, False, False, ["hazard_score"]),
        (2, 2, None, False, False, ["single_point_weakness"]),
        (3, 3, None, None, False, ["effective_control_exists"]),
        (2, 3, True, None, True, ["effective_control_exists"]),
        (4, 2, None, False, None, ["readily_apparent"]),
        (1, 2, True, False, None, ["readily_apparent"]),
    ],
)
def test_hfmea_decision_tree_preserves_missing_inputs_as_incomplete(
    severity: int | None,
    probability: int | None,
    spw: bool | None,
    effective: bool | None,
    apparent: bool | None,
    expected_missing: list[str],
) -> None:
    _, view = _hfmea_view(
        [_claim("fm1", "st-3", step_id="s1", severity=severity, probability=probability)]
    )
    selection = _selection(
        view,
        [
            _decision(
                "fm1",
                single_point_weakness=spw,
                effective_control_exists=effective,
                readily_apparent=apparent,
            )
        ],
    )
    result = evaluate_hfmea_decision_tree(view, selection)
    row = cast(list[JsonObject], result["decisions"])[0]
    assert row["disposition"] == "incomplete"
    assert row["missing_inputs"] == expected_missing


def test_hfmea_decision_tree_rejects_generic_rpn_scale_without_conversion() -> None:
    _, view = _hfmea_view(
        [_claim("fm1", "st-3", step_id="s1", severity=8, occurrence=5, detection=4)],
        scale_method="fmea_rpn_1_10",
    )
    selection = _selection(
        view,
        [
            _decision(
                "fm1",
                single_point_weakness=True,
                effective_control_exists=False,
                readily_apparent=False,
            )
        ],
    )
    with pytest.raises(ValueError, match="hfmea_hazard_1_4"):
        evaluate_hfmea_decision_tree(view, selection)


def test_hfmea_decision_tree_rejects_tampered_view_and_invalid_selections() -> None:
    _, view = _hfmea_view([_claim("fm1", "st-3", step_id="s1", severity=3, probability=4)])
    valid = _selection(view, [_decision("fm1", effective_control_exists=True)])

    tampered = deepcopy(view)
    tampered["mermaid"] = str(tampered["mermaid"]) + "\n%% tampered\n"
    with pytest.raises(ValueError, match="replay"):
        evaluate_hfmea_decision_tree(tampered, valid)

    bad_fp = deepcopy(valid)
    bad_fp["source_view_fingerprint"] = "sha256:" + "0" * 64
    with pytest.raises(ValueError, match="fingerprint"):
        evaluate_hfmea_decision_tree(view, bad_fp)

    bad_ver = deepcopy(valid)
    bad_ver["schema_version"] = "hfmea-decision-tree-99"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_hfmea_decision_tree(view, bad_ver)

    bad_fm = deepcopy(valid)
    cast(list[JsonObject], bad_fm["decisions"])[0]["failure_mode_id"] = "fm-absent"
    with pytest.raises(ValueError, match="absent"):
        evaluate_hfmea_decision_tree(view, bad_fm)

    dup_fm = deepcopy(valid)
    rows = cast(list[JsonObject], dup_fm["decisions"])
    rows.append(deepcopy(rows[0]))
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_hfmea_decision_tree(view, dup_fm)

    bad_bool = deepcopy(valid)
    cast(list[JsonObject], bad_bool["decisions"])[0]["effective_control_exists"] = "yes"
    with pytest.raises(ValueError, match="boolean"):
        evaluate_hfmea_decision_tree(view, bad_bool)

    bad_role = deepcopy(valid)
    cast(list[JsonObject], bad_role["decisions"])[0]["author_role_id"] = "role-missing"
    with pytest.raises(ValueError, match="role"):
        evaluate_hfmea_decision_tree(view, bad_role)

    bad_extra = deepcopy(valid)
    bad_extra["extra"] = 1
    with pytest.raises(ValueError, match="fields"):
        evaluate_hfmea_decision_tree(view, bad_extra)


def test_hfmea_decision_tree_is_deterministic_nonmutating_and_renders_mermaid_markdown() -> None:
    _, view = _hfmea_view(
        [
            _claim("fm1", "st-3", step_id="s1", severity=3, probability=4),
            _claim("fm2", "st-3", step_id="s1", severity=1, probability=2),
        ]
    )
    selection = _selection(
        view,
        [
            _decision(
                "fm1",
                effective_control_exists=False,
                readily_apparent=False,
                action_ids=[],
                outcome_measure="Check rate | <target>",
                uncertainty="Pilot assumption only",
            ),
            _decision("fm2", single_point_weakness=None, effective_control_exists=None),
        ],
    )
    view_before = deepcopy(view)
    selection_before = deepcopy(selection)

    first = evaluate_hfmea_decision_tree(view, selection)
    second = evaluate_hfmea_decision_tree(view, selection)
    assert first == second
    assert view == view_before
    assert selection == selection_before

    md = render_hfmea_decision_markdown(view, selection)
    assert "```mermaid" in md
    assert "flowchart TD" in md
    assert "proceed" in md
    assert "incomplete" in md
    assert "single_point_weakness" in md
    assert "Check rate \\| &lt;target&gt;" in md
    assert "no RPN-to-HFMEA conversion" in md
    assert md == render_hfmea_decision_markdown(view, selection)
