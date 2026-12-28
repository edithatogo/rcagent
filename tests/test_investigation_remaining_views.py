"""Source-bound tests for remaining Track 18 IR08-IR12 canonical views."""

from __future__ import annotations

import json
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import fingerprint
from tools.investigation_bpmn import project_bpmn, verify_bpmn_view
from tools.investigation_causalloop import project_causalloop, verify_causalloop_view
from tools.investigation_cynefin import project_cynefin, verify_cynefin_view
from tools.investigation_decision_display import (
    project_decision_display,
    verify_decision_display_view,
)
from tools.investigation_domainstorytelling import (
    project_domainstorytelling,
    verify_domainstorytelling_view,
)
from tools.investigation_eventmodeling import (
    project_eventmodeling,
    verify_eventmodeling_view,
)
from tools.investigation_eventtree import project_eventtree, verify_eventtree_view
from tools.investigation_fmea import project_fmea, verify_fmea_view
from tools.investigation_fram import project_fram, verify_fram_view
from tools.investigation_learning import (
    project_organisational_learning,
    verify_organisational_learning_view,
)
from tools.investigation_participation import (
    project_participation,
    verify_participation_view,
)
from tools.investigation_representations import View
from tools.investigation_review_routes import (
    project_review_routes,
    verify_review_routes_view,
)
from tools.investigation_xmrchart import project_xmrchart, verify_xmrchart_view
from tools.json_shapes import JsonObject, is_array, is_object

INSTANT = "2026-12-28T00:00:00Z"


def _claim(identity: str, statement_id: str, **extra: object) -> JsonObject:
    return {
        "id": identity,
        "statement_id": statement_id,
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "uncertainty": "Generated synthetic assumption.",
        **extra,
    }


def _base_record() -> JsonObject:
    texts = {
        "st-1": "Synthetic initiating condition.",
        "st-2": "Synthetic detection step.",
        "st-3": "Synthetic outcome A.",
        "st-4": "Synthetic outcome B.",
        "st-scope": "Synthetic non-operational scope.",
        "st-assump": "Synthetic worksheet assumption.",
        "st-dec": "Synthetic recorded decision.",
        "st-rec": "Synthetic recommendation.",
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
                "acquired_at": INSTANT,
                "authority": "synthetic",
                "screening_state": "included",
            }
        )
        statements.append(
            {
                "statement_id": sid,
                "kind": (
                    "decision"
                    if sid == "st-dec"
                    else "recommendation"
                    if sid == "st-rec"
                    else "hypothesis"
                ),
                "text": value,
                "provenance": {
                    "source_id": src_id,
                    "author_role_id": "aut",
                    "recorded_at": INSTANT,
                    "review_state": "reviewed",
                },
            }
        )
    return {
        "schema_version": "1.1",
        "case_id": "case-ir08-12-synthetic",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic worksheet",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "syn-001",
            "reconciled_at": INSTANT,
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


def _common_ws() -> JsonObject:
    return {
        "scope_statement_id": "st-scope",
        "assumption_statement_ids": ["st-assump"],
        "review_ids": [],
        "decision_statement_ids": ["st-dec"],
        "action_ids": [],
    }


def _all_views() -> list[tuple[str, View]]:
    record = _base_record()
    fp = fingerprint(record)
    ws = _common_ws()

    eta_spec: JsonObject = {
        "schema_version": "eventtree-1",
        **ws,
        "stages": ["Detection"],
        "nodes": [
            _claim("init", "st-1", kind="initiating"),
            _claim("b1", "st-2", kind="branch", stage=1, exhaustive=True),
            _claim("o1", "st-3", kind="outcome"),
            _claim("o2", "st-4", kind="outcome"),
        ],
        "links": [
            _claim(
                "e0",
                "st-1",
                from_id="init",
                to_id="b1",
                branch_label="starts",
                status="hypothesis",
                probability=1,
            ),
            _claim(
                "e1",
                "st-2",
                from_id="b1",
                to_id="o1",
                branch_label="detected",
                status="hypothesis",
                probability=0.8,
                numerator=8,
                denominator=10,
            ),
            _claim(
                "e2",
                "st-4",
                from_id="b1",
                to_id="o2",
                branch_label="missed",
                status="hypothesis",
                probability=0.2,
                numerator=2,
                denominator=10,
            ),
        ],
    }
    cld_spec: JsonObject = {
        "schema_version": "causalloop-1",
        **ws,
        "nodes": [
            _claim("v1", "st-1", version="v1"),
            _claim("v2", "st-2"),
        ],
        "links": [
            _claim(
                "l1", "st-3", from_id="v1", to_id="v2", sign="+", status="hypothesis", delay="lag"
            ),
            _claim("l2", "st-4", from_id="v2", to_id="v1", sign="?", status="hypothesis"),
        ],
        "loops": [{"id": "loop1", "link_ids": ["l1", "l2"]}],
    }
    fram_spec: JsonObject = {
        "schema_version": "fram-1",
        **ws,
        "functions": [
            _claim(
                "f1",
                "st-1",
                input="Req",
                output="Notice",
                precondition="Addr",
                resource="Staff",
                control="SOP",
                time="Shift",
                variability="Timing unknown",
            ),
            _claim(
                "f2",
                "st-2",
                input="Notice",
                output="Receipt",
                precondition="Net",
                resource="Tool",
                control="Rule",
                time="Handover",
            ),
        ],
        "couplings": [
            _claim(
                "c1",
                "st-3",
                from_id="f1",
                to_id="f2",
                from_aspect="O",
                to_aspect="I",
                status="hypothesis",
            ),
        ],
    }
    fmea_spec: JsonObject = {
        "schema_version": "fmea-1",
        "scale_method": "fmea_rpn_1_10",
        **ws,
        "steps": [_claim("s1", "st-1"), _claim("s2", "st-2")],
        "failure_modes": [
            _claim("fm1", "st-3", step_id="s1", severity=5, occurrence=3, detection=2),
            _claim("fm2", "st-4", step_id="s2", severity=4, occurrence=None, detection=2),
        ],
    }
    xmr_spec: JsonObject = {
        "schema_version": "xmrchart-1",
        **ws,
        "series_name": "Synthetic processing time",
        "units": "minutes",
        "values": [10, 12, 11, 13, 12, 20, None, 14, 13],
        "baseline": 5,
        "baseline_stable": False,
        "denominator": "none",
    }
    dst_spec: JsonObject = {
        "schema_version": "domainstorytelling-1",
        "mode": "as_done",
        **ws,
        "actors": [_claim("a1", "st-1", icon="person"), _claim("a2", "st-2", icon="system")],
        "work_objects": [_claim("w1", "st-3", icon="email")],
        "sentences": [_claim("sent1", "st-4", step=1, subject_id="a1", object_id="w1")],
    }
    em_spec: JsonObject = {
        "schema_version": "eventmodeling-1",
        **ws,
        "elements": [
            _claim("cmd1", "st-1", kind="command", time_order="t1"),
            _claim("ev1", "st-2", kind="event", time_order="unknown"),
            _claim("rm1", "st-3", kind="read_model"),
        ],
        "links": [
            _claim("em1", "st-3", from_id="cmd1", to_id="ev1", kind="produces"),
            _claim("em2", "st-4", from_id="ev1", to_id="rm1", kind="updates"),
        ],
    }
    bpmn_spec: JsonObject = {
        "schema_version": "bpmn-1",
        "direction": "LR",
        **ws,
        "elements": [
            _claim("start1", "st-1", kind="event", keyword="start", qualifier="none"),
            _claim("task1", "st-2", kind="activity", keyword="task", qualifier="user"),
            _claim("end1", "st-3", kind="event", keyword="end", qualifier="message"),
        ],
        "flows": [
            _claim("fl1", "st-3", from_id="start1", to_id="task1", kind="sequence"),
            _claim("fl2", "st-4", from_id="task1", to_id="end1", kind="sequence", label="done"),
        ],
    }
    cyn_spec: JsonObject = {
        "schema_version": "cynefin-1",
        **ws,
        "placements": [
            _claim("p1", "st-1", domain="complex", proposed_method="narrative_and_fram"),
            _claim("p2", "st-2", domain="complicated", proposed_method="fault_tree"),
        ],
    }
    rr_spec: JsonObject = {
        "schema_version": "review-routes-1",
        **ws,
        "routes": [
            _claim(
                "r1",
                "st-1",
                route_kind="heaps",
                route_state="active",
                authority_status="pending_local_verification",
            ),
            _claim(
                "r2",
                "st-2",
                route_kind="mortality",
                route_state="proposed",
                authority_status="unverified",
            ),
        ],
    }
    part_spec: JsonObject = {
        "schema_version": "participation-1",
        **ws,
        "entries": [
            _claim(
                "pt1",
                "st-1",
                participant_role="patient_family",
                consent_state="pending",
                context_type="open_disclosure",
            ),
            _claim(
                "pt2",
                "st-2",
                participant_role="clinician",
                consent_state="recorded",
                context_type="just_culture",
            ),
        ],
    }
    ol_spec: JsonObject = {
        "schema_version": "organisational-learning-1",
        **ws,
        "items": [
            _claim(
                "i1",
                "st-1",
                item_kind="cluster",
                source_system="ims_synthetic",
                effectiveness_state="not_evaluated",
            ),
            _claim(
                "i2",
                "st-2",
                item_kind="learning_action",
                source_system="action_register_synthetic",
                effectiveness_state="ineffective_reported",
            ),
        ],
        "links": [
            _claim("ll1", "st-3", from_id="i1", to_id="i2", relation="informed_action"),
        ],
    }
    dd_spec: JsonObject = {
        "schema_version": "decision-display-1",
        **ws,
        "decision_points": [
            _claim(
                "d1",
                "st-1",
                compartment="available_at_decision_time",
                assistance_state="abstained",
                uncertainty_note="Insufficient evidence",
                human_authority_role_id="rev",
            ),
            _claim(
                "d2",
                "st-2",
                compartment="retrospective_only",
                assistance_state="human_only",
                uncertainty_note="Post-event context",
            ),
        ],
    }

    return [
        ("eventtree", project_eventtree(record, eta_spec, expected_fingerprint=fp)),
        ("causalloop", project_causalloop(record, cld_spec, expected_fingerprint=fp)),
        ("fram", project_fram(record, fram_spec, expected_fingerprint=fp)),
        ("fmea", project_fmea(record, fmea_spec, expected_fingerprint=fp)),
        ("xmrchart", project_xmrchart(record, xmr_spec, expected_fingerprint=fp)),
        (
            "domainstorytelling",
            project_domainstorytelling(record, dst_spec, expected_fingerprint=fp),
        ),
        ("eventmodeling", project_eventmodeling(record, em_spec, expected_fingerprint=fp)),
        ("bpmn", project_bpmn(record, bpmn_spec, expected_fingerprint=fp)),
        ("cynefin", project_cynefin(record, cyn_spec, expected_fingerprint=fp)),
        ("review_routes", project_review_routes(record, rr_spec, expected_fingerprint=fp)),
        ("participation", project_participation(record, part_spec, expected_fingerprint=fp)),
        (
            "organisational_learning",
            project_organisational_learning(record, ol_spec, expected_fingerprint=fp),
        ),
        ("decision_display", project_decision_display(record, dd_spec, expected_fingerprint=fp)),
    ]


VERIFIERS = {
    "eventtree": verify_eventtree_view,
    "causalloop": verify_causalloop_view,
    "fram": verify_fram_view,
    "fmea": verify_fmea_view,
    "xmrchart": verify_xmrchart_view,
    "domainstorytelling": verify_domainstorytelling_view,
    "eventmodeling": verify_eventmodeling_view,
    "bpmn": verify_bpmn_view,
    "cynefin": verify_cynefin_view,
    "review_routes": verify_review_routes_view,
    "participation": verify_participation_view,
    "organisational_learning": verify_organisational_learning_view,
    "decision_display": verify_decision_display_view,
}


def test_all_13_remaining_views_project_and_replay_verify() -> None:
    views = _all_views()
    assert len(views) == 13
    for method, view in views:
        assert view["method"] == method
        assert view["schema_version"] == "investigation-view-1"
        assert view["data_class"] == "generated_synthetic"
        assert view["mermaid"].strip()
        assert VERIFIERS[method](view) is True
        tampered = deepcopy(dict(view))
        tampered["mermaid"] = view["mermaid"] + "\n%% tampered\n"
        assert VERIFIERS[method](tampered) is False


def test_fmea_and_hfmea_scales_are_strictly_separated() -> None:
    record = _base_record()
    fp = fingerprint(record)
    hfmea_spec: JsonObject = {
        "schema_version": "fmea-1",
        "scale_method": "hfmea_hazard_1_4",
        **_common_ws(),
        "steps": [_claim("s1", "st-1")],
        "failure_modes": [_claim("fm1", "st-3", step_id="s1", severity=3, probability=4)],
    }
    view = project_fmea(record, hfmea_spec, expected_fingerprint=fp)
    assert verify_fmea_view(view) is True
    assert view["reading"]["cross_scale_conversion_performed"] is False

    bad_spec = deepcopy(hfmea_spec)
    fms = bad_spec["failure_modes"]
    assert isinstance(fms, list)
    assert isinstance(fms[0], dict)
    fms[0]["severity"] = 5
    with pytest.raises(ValueError, match=r"1\.\.4"):
        project_fmea(record, bad_spec, expected_fingerprint=fp)


def test_xmr_preserves_null_gaps_without_bridging() -> None:
    record = _base_record()
    fp = fingerprint(record)
    spec: JsonObject = {
        "schema_version": "xmrchart-1",
        **_common_ws(),
        "series_name": "Gap series",
        "units": "min",
        "values": [10, 12, 11, 13, 12, None, 14, 15],
        "baseline": 5,
        "baseline_stable": False,
        "denominator": "fixed",
    }
    view = project_xmrchart(record, spec, expected_fingerprint=fp)
    summary = view["reading"]["xmr_summary"]
    assert is_object(summary)
    mrs = summary["movingRanges"]
    assert is_array(mrs)
    assert mrs[5] is None
    assert mrs[6] is None
    assert mrs[7] == 1.0


def test_all_13_views_pass_typescript_canonical_method_validator(tmp_path: Path) -> None:
    pkg = Path(__file__).resolve().parent.parent / "packages" / "mermaid-investigation-diagrams"
    if not (pkg / "dist" / "canonical-view.js").exists():
        pytest.skip("Mermaid package dist/ not built")
    views_payload = dict(_all_views())
    payload_file = tmp_path / "views.json"
    payload_file.write_text(json.dumps(views_payload), encoding="utf-8")
    script = (
        "import fs from 'node:fs';"
        f"import {{ validateCanonicalMethodView }} from {json.dumps((pkg / 'dist' / 'canonical-view.js').as_uri())};"
        f"const data = JSON.parse(fs.readFileSync({json.dumps(str(payload_file))}, 'utf8'));"
        "for (const [method, view] of Object.entries(data)) {"
        "  await validateCanonicalMethodView(view);"
        "  console.log('OK', method);"
        "}"
    )
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"TS validation failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    for method in views_payload:
        assert f"OK {method}" in result.stdout
