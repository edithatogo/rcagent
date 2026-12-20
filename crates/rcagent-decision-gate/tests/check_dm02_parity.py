"""Compare a real native binary with the frozen, unchanged DM02 Python policy."""

from __future__ import annotations

import inspect
import json
import platform
import sys
from copy import deepcopy
from dataclasses import replace
from hashlib import file_digest, sha256
from itertools import product
from pathlib import Path

from tools.decision_comparison import DecisionAttempt, compare_decisions, eligible_routes
from tools.decision_model_contracts import gate_disposition
from tools.rust_decision_gate import (
    EXPLANATION_CONTRACT,
    RustGate,
    explain_rust_gate,
    verify_rust_gate,
)

ORACLE_SHA256 = "171f198b334bdf54f510e9131362620503669c67e0b0e5694cd211751b38d8e0"
# Independently authored cases include competing lower-priority conditions.
# They are fixture expectations, not a second runtime reason-selection engine.
REASON_CASES = {
    "00001100": ("review_candidate",),
    "00001101": ("eligible_continue",),
    "00001000": ("uncalibrated",),
    "00000100": ("required_evidence_invalid",),
    "00000010": ("required_evidence_invalid", "uncalibrated", "uncertain"),
    "00001110": ("uncertain",),
    "10000011": ("hard_review",),
    "01001100": ("source_conflict",),
    "11001100": ("hard_review", "source_conflict"),
    "00101100": ("privacy_veto",),
    "00011100": ("authority_veto",),
    "11111111": ("privacy_veto", "authority_veto"),
}


def composition_smoke(gate: RustGate) -> dict[str, object]:
    """Exercise the public composition seam using existing synthetic fixtures.

    The fixture module needs the repository's already locked test extra.
    These are native policy calls over authored outputs, never model inference.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests"))
    from test_decision_model_contract_matrix import choice_decision, decision_payload, sample_decision

    outcomes: dict[str, str] = {}
    for name, probability, expected_state, expected_disposition in (
        ("agreement", 0.25, "agreement", "candidate_for_review"),
        ("conflict", 0.75, "conflict", "escalate"),
        ("tie_unknown", 0.5, "unknown", "abstain"),
        ("missing", None, "unknown", "abstain"),
    ):
        request, result, capability, context = sample_decision()
        context = replace(context, rust_gate=gate)
        other_result = deepcopy(result)
        if probability is not None:
            decision_payload(other_result)["p_yes"] = probability
        original = deepcopy((request, result, other_result, capability))
        first = DecisionAttempt(
            "first", "same-method-family", "same-source-family", request, result, capability
        )
        second = replace(
            first, method_id="second", result=None if probability is None else other_result
        )
        report = compare_decisions([first, second], context, expected_methods=("first", "second"))
        if (
            report["question_states"] != {"q-severe": expected_state}
            or report["disposition"] != expected_disposition
            or report["native_errors"] != []
            or report["planned"] != 2
            or report["valid"] != (1 if probability is None else 2)
            or report["missing"] != (1 if probability is None else 0)
            or report["authorises_action"] is not False
            or report["runtime_route_eligible"] is not False
            or report["independent_corroboration_claimed"] is not False
            or (request, result, other_result, capability) != original
        ):
            raise SystemExit(f"native composition smoke failed: {name}")
        outcomes[name] = expected_disposition

    request, result, capability, context = sample_decision()
    context = replace(choice_decision(request, result, context), rust_gate=gate)
    route = DecisionAttempt(
        "route", "same-method-family", "same-source-family", request, result, capability
    )
    for name, permitted, candidates, expected_disposition in (
        ("permitted_route", frozenset({"alpha"}), ["alpha"], "candidate_for_review"),
        ("forbidden_route", frozenset({"beta"}), [], "abstain"),
    ):
        report = eligible_routes(route, context, question_id="q-other", permitted_ids=permitted)
        if (
            report["disposition"] != expected_disposition
            or report["candidate_ids"] != candidates
            or report["native_errors"] != []
            or report["authorises_action"] is not False
            or report["runtime_route_eligible"] is not False
        ):
            raise SystemExit(f"native composition smoke failed: {name}")
        outcomes[name] = expected_disposition

    request, result, capability, context = sample_decision()
    attempt = DecisionAttempt(
        "boundary", "same-method-family", "same-source-family", request, result, capability
    )
    # An invalid native identity distinguishes native composition from silently
    # using the Python oracle. It also makes an attempted call after veto fail.
    wrong_gate = replace(gate, sha256="0" * 64)
    rejected = compare_decisions(
        [attempt],
        replace(context, rust_gate=wrong_gate),
        expected_methods=("boundary",),
    )
    if (
        rejected["disposition"] != "abstain"
        or rejected["native_errors"] != ["policy.rust_gate_identity"]
        or rejected["authorises_action"] is not False
    ):
        raise SystemExit("native composition smoke failed: native_identity_rejection")
    outcomes["native_identity_rejection"] = "abstain"
    for name in ("privacy_veto", "authority_veto"):
        report = compare_decisions(
            [attempt],
            replace(
                context,
                rust_gate=wrong_gate,
                hard_review=True,
                privacy_veto=name == "privacy_veto",
                authority_veto=name == "authority_veto",
            ),
            expected_methods=("boundary",),
        )
        if (
            report["disposition"] != "abstain"
            or report["native_errors"] != []
            or report["authorises_action"] is not False
        ):
            raise SystemExit(f"native composition smoke failed: {name}")
        outcomes[name] = "abstain"
    return {
        "scope": "synthetic_advisory_composition_only",
        "cases": len(outcomes),
        "outcomes": outcomes,
        "configured_native_positive_cases": 6,
        "native_identity_negative_cases": 1,
        "pre_native_admission_veto_cases": 2,
        "model_inference_executed": False,
        "clinical_qualification": False,
    }


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("provide the compiled rcagent-decision-gate executable")
    oracle_hash = sha256(inspect.getsource(gate_disposition).encode()).hexdigest()
    if oracle_hash != ORACLE_SHA256:
        raise SystemExit("DM02 oracle changed; review and requalify the shared policy")
    executable = Path(sys.argv[1]).resolve(strict=True)
    with executable.open("rb") as stream:
        binary_hash = file_digest(stream, "sha256").hexdigest()
    gate = RustGate(executable, binary_hash)
    comparisons = 0
    reason_cases = 0
    for flags in product((False, True), repeat=8):
        expected = gate_disposition(
            hard_review=flags[0],
            source_conflict=flags[1],
            privacy_veto=flags[2],
            authority_veto=flags[3],
            all_required_valid=flags[4],
            calibrated=flags[5],
            uncertain=flags[6],
            eligible_continue=flags[7],
        )
        error = verify_rust_gate(gate, flags, expected)
        if error is not None:
            raise SystemExit(f"native policy parity failed for {flags}: {error}")
        explanation = explain_rust_gate(gate, flags, expected)
        bits = "".join("1" if flag else "0" for flag in flags)
        if bits in REASON_CASES:
            if explanation.reasons != REASON_CASES[bits]:
                raise SystemExit(f"native explanation differs from the fixture for {bits}")
            reason_cases += 1
        comparisons += 1
    print(
        json.dumps(
            {
                "scope": "synthetic_dm02_gate_parity_only",
                "cases": comparisons,
                "composition_smoke": composition_smoke(gate),
                "explanation_disposition_cases": comparisons,
                "independent_reason_cases": reason_cases,
                "binary_sha256": binary_hash,
                "oracle_source_sha256": oracle_hash,
                "oracle_revision": "379669bbe71495bae9542cd4afa04dbd3edf7afc",
                "policy_provider_revision": "0de3d897364a89a327e19085e9a33e0cc588f3ec",
                "policy_contract": "evidence-gate.v1",
                "explanation_contract": EXPLANATION_CONTRACT,
                "operating_system": platform.system(),
                "machine": platform.machine(),
                "python": sys.version,
                "source_truth_verified": False,
                "clinical_qualification": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
