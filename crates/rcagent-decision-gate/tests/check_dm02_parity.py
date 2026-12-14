"""Compare a real native binary with the frozen, unchanged DM02 Python policy."""

from __future__ import annotations

import inspect
import json
import sys
from hashlib import file_digest, sha256
from itertools import product
from pathlib import Path

from tools.decision_model_contracts import gate_disposition
from tools.rust_decision_gate import RustGate, verify_rust_gate

ORACLE_SHA256 = "171f198b334bdf54f510e9131362620503669c67e0b0e5694cd211751b38d8e0"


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
        comparisons += 1
    print(
        json.dumps(
            {
                "scope": "synthetic_dm02_gate_parity_only",
                "cases": comparisons,
                "binary_sha256": binary_hash,
                "oracle_source_sha256": oracle_hash,
                "oracle_revision": "379669bbe71495bae9542cd4afa04dbd3edf7afc",
                "policy_provider_revision": "45a7726d06d90de487e44ddbb58e6aaf170e8928",
                "policy_contract": "evidence-gate.v1",
                "python": sys.version,
                "source_truth_verified": False,
                "clinical_qualification": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
