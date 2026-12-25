"""Public-interface controls for missing HEAPS attribution and follow-up views."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from tests.prospective_fixture_types import ObjectMap, mapping, sequence
from tools.heaps import PacketResult, assemble_packet

FIXTURES = Path(__file__).parent / "fixtures" / "heaps"


def _documents() -> tuple[ObjectMap, ObjectMap]:
    return (
        mapping(json.loads((FIXTURES / "canonical/base-case.json").read_bytes())),
        mapping(json.loads((FIXTURES / "packet/base-profile.json").read_bytes())),
    )


def _run(case: ObjectMap, profile: ObjectMap) -> PacketResult:
    canonical = json.dumps(
        case, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()
    mapping(profile["case_binding"])["fingerprint"] = (
        "sha256:" + hashlib.sha256(canonical).hexdigest()
    )
    result = assemble_packet(
        json.dumps(case, ensure_ascii=False).encode(),
        json.dumps(profile, ensure_ascii=False).encode(),
        {
            path.relative_to(FIXTURES).as_posix(): path.read_bytes()
            for path in FIXTURES.rglob("*")
            if path.is_file()
        },
        evaluated_at="2030-01-07T02:00:00Z",
        template_path="packet/template-v1.md",
    )
    assert result.preparation_disposition == "prepare_draft", result.errors
    return result


def _visible(result: PacketResult, filename: str = "report.md") -> str:
    return re.sub(r"\\([^\w\s])", r"\1", result.files[filename].decode())


@pytest.mark.parametrize("authority", ["Synthetic owner can only arrange fixture follow-up.", None])
def test_canonical_role_and_declared_authority_are_visible_in_report_and_action_register(
    authority: str | None,
) -> None:
    case, profile = _documents()
    role = mapping(sequence(case["roles"])[-1])
    role["role_type"] = "synthetic_follow_up_custodian"
    if authority is None:
        del role["authority"]
    else:
        role["authority"] = authority
    result = _run(case, profile)
    for filename in ("report.md", "actions.md"):
        view = _visible(result, filename)
        assert "| syn-role-owner | synthetic_follow_up_custodian |" in view
        assert (authority or "Not supplied; authority remains unverified") in view
    assert mapping(result.status)["actual_authority"] == "unverified"


def test_statement_author_is_retained_with_source_and_review_state() -> None:
    case, profile = _documents()
    report = _visible(_run(case, profile))
    account = next(line for line in report.splitlines() if line.startswith("| syn-stmt-consumer |"))
    assert "| syn-src-consumer | syn-role-consumer | unreviewed |" in account


def test_participant_links_preserve_account_response_and_disagreement_without_pairing() -> None:
    case, profile = _documents()
    participant = mapping(sequence(profile["participation"])[1])
    participant["response_refs"] = [{"kind": "hypothesis", "id": "syn-stmt-recall"}]
    report = _visible(_run(case, profile))
    section = report.split("## Participant-linked statements\n", 1)[1].split("\n## ", 1)[0]
    assert "| syn-role-consumer | account | syn-stmt-consumer | reported_account |" in section
    assert "| syn-role-consumer | response | syn-stmt-recall | hypothesis |" in section
    assert "| syn-role-consumer | disagreement | syn-stmt-staff | reported_account |" in section
    assert "[Carer C] recalls that the acknowledgement prompt was not visible" in section
    assert "| syn-role-staff | response | None recorded; no response is inferred |" in section
    assert "do not establish that a response addresses each account" in section
    assert "Unverified recollection; conflicts with syn-stmt-staff." in section


def test_missing_finding_and_action_sidecars_remain_case_specific_gaps() -> None:
    case, profile = _documents()
    profile["finding_context"] = []
    profile["action_context"] = []
    result = _run(case, profile)
    report = _visible(result)
    actions = _visible(result, "actions.md")
    assert "syn-stmt-finding: HEAPS finding context not supplied" in report
    assert "syn-action-mockup: HEAPS action plan and evaluation timing not supplied" in actions
    assert mapping(result.status)["clinical_review"] == "not_established"


def test_action_evaluation_time_gap_does_not_complete_follow_up_or_infer_outcomes() -> None:
    case, profile = _documents()
    action = mapping(sequence(case["actions"])[0])
    action["status"] = "implemented"
    mapping(sequence(profile["action_context"])[0])["evaluation_at"] = None
    outcome = mapping(sequence(case["outcomes"])[0])
    outcome["kind"] = "balancing"
    outcome["status"] = "pending"
    result = _run(case, profile)
    actions = _visible(result, "actions.md")
    assert "syn-action-mockup: evaluation time not supplied" in actions
    assert "| status | implemented |" in actions
    assert "| effectiveness_state | pending_evidence |" in actions
    assert "| kind | balancing |" in actions
    assert "| status | pending |" in actions
    assert mapping(result.status)["submission"] == "not_submitted"
