"""Opt-in native parity check for DM02's already validated policy facts.

The broker selects a local executable and its expected digest. Only eight
booleans leave this process; no case, source, model output or credential does.
The digest is a local identity check, not sandboxing or binary attestation.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path

from tools.json_shapes import JsonObject

PROTOCOL = "rcagent-dm02-gate-v1"
EXPLANATION_PROTOCOL = "rcagent-dm02-explain-v1"
EXPLANATION_CONTRACT = "evidence-gate-explanation.v1"
_OUTPUTS = frozenset(
    {
        b"abstain\n",
        b"escalate\n",
        b"candidate_for_review\n",
        b"continue_bounded_step\n",
    }
)
_REASON_GROUPS = (
    ("abstain", ("privacy_veto", "authority_veto")),
    ("escalate", ("hard_review", "source_conflict")),
    ("abstain", ("required_evidence_invalid", "uncalibrated", "uncertain")),
    ("continue_bounded_step", ("eligible_continue",)),
    ("candidate_for_review", ("review_candidate",)),
)


@dataclass(frozen=True, slots=True)
class RustGate:
    """Trusted broker configuration; never copied from a provider response."""

    executable: Path
    sha256: str

    def __post_init__(self) -> None:
        if not self.executable.is_absolute() or re.fullmatch(r"[0-9a-f]{64}", self.sha256) is None:
            raise ValueError("Rust gate requires an absolute path and SHA-256")


class RustGateError(ValueError):
    """A fixed value-free diagnostic; native execution never has a fallback."""


@dataclass(frozen=True, slots=True)
class GateExplanation:
    """One native assessment; reasons describe only the selected precedence tier."""

    disposition: str
    reasons: tuple[str, ...]

    def as_json(self) -> JsonObject:
        """Return a fresh report, without sharing mutable receipt fields."""
        return {
            "contract_version": EXPLANATION_CONTRACT,
            "disposition": self.disposition,
            "reasons": list(self.reasons),
            "reason_scope": "selected_precedence_tier",
        }


def _invoke_gate(gate: RustGate, flags: tuple[bool, ...], protocol: str) -> bytes:
    """Send exactly eight checked Boolean facts to the digest-selected executable."""

    if len(flags) != 8 or any(type(flag) is not bool for flag in flags):
        raise RustGateError("policy.rust_gate_input")
    try:
        if gate.executable.is_symlink() or not gate.executable.is_file():
            raise RustGateError("policy.rust_gate_identity")
        with gate.executable.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if actual != gate.sha256:
            raise RustGateError("policy.rust_gate_identity")
    except OSError:
        raise RustGateError("policy.rust_gate_identity") from None
    argv = [str(gate.executable), protocol, "".join("1" if flag else "0" for flag in flags)]
    try:
        result = subprocess.run(  # nosec B603 # broker-selected digest-checked local gate; fixed argv, no shell
            argv,
            capture_output=True,
            check=False,
            timeout=2.0,
            env={},
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        raise RustGateError("policy.rust_gate_timeout") from None
    except OSError:
        raise RustGateError("policy.rust_gate_unavailable") from None
    if result.returncode != 0:
        raise RustGateError("policy.rust_gate_failed")
    if result.stderr:
        raise RustGateError("policy.rust_gate_output")
    return result.stdout


def verify_rust_gate(gate: RustGate, flags: tuple[bool, ...], expected: str) -> str | None:
    """Reject failed native checks instead of silently choosing the Python result.

    Flag order is hard review, source conflict, privacy veto, authority veto,
    all required valid, calibrated, uncertain, eligible continuation. The
    caller retains the original evidence and the independent Python oracle.
    """
    try:
        output = _invoke_gate(gate, flags, PROTOCOL)
    except RustGateError as exc:
        return str(exc)
    if output not in _OUTPUTS:
        return "policy.rust_gate_output"
    if output != (expected + "\n").encode("ascii"):
        return "policy.rust_gate_disagreement"
    return None


def explain_rust_gate(gate: RustGate, flags: tuple[bool, ...], expected: str) -> GateExplanation:
    """Read the separate explanation protocol and require frozen-oracle parity.

    This adapter validates the closed wire grammar, not another implementation of
    the reason policy. The pinned native provider owns reason selection; native
    conformance tests cover its truth table independently of this parser.
    """
    output = _invoke_gate(gate, flags, EXPLANATION_PROTOCOL)
    if len(output) > 512 or not output.endswith(b"\n") or output.count(b"\n") != 1:
        raise RustGateError("policy.rust_gate_output")
    try:
        columns = output[:-1].decode("ascii").split("\t")
    except UnicodeDecodeError:
        raise RustGateError("policy.rust_gate_output") from None
    if len(columns) != 3 or columns[0] != EXPLANATION_CONTRACT:
        raise RustGateError("policy.rust_gate_output")
    disposition, reasons = columns[1], tuple(columns[2].split(","))
    if not any(
        disposition == allowed_disposition
        and reasons == tuple(code for code in group if code in reasons)
        for allowed_disposition, group in _REASON_GROUPS
    ):
        raise RustGateError("policy.rust_gate_output")
    if disposition != expected:
        raise RustGateError("policy.rust_gate_disagreement")
    return GateExplanation(disposition, reasons)
