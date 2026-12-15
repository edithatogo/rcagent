"""Compare a real native binary with the frozen, unchanged DM02 Python policy."""

from __future__ import annotations

import inspect
import json
import platform
import sys
from hashlib import file_digest, sha256
from itertools import product
from pathlib import Path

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
