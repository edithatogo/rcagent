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

PROTOCOL = "rcagent-dm02-gate-v1"
_OUTPUTS = frozenset(
    {
        b"abstain\n",
        b"escalate\n",
        b"candidate_for_review\n",
        b"continue_bounded_step\n",
    }
)


@dataclass(frozen=True, slots=True)
class RustGate:
    """Trusted broker configuration; never copied from a provider response."""

    executable: Path
    sha256: str

    def __post_init__(self) -> None:
        if not self.executable.is_absolute() or re.fullmatch(r"[0-9a-f]{64}", self.sha256) is None:
            raise ValueError("Rust gate requires an absolute path and SHA-256")


def verify_rust_gate(gate: RustGate, flags: tuple[bool, ...], expected: str) -> str | None:
    """Reject failed native checks instead of silently choosing the Python result.

    Flag order is hard review, source conflict, privacy veto, authority veto,
    all required valid, calibrated, uncertain, eligible continuation. The
    caller retains the original evidence and the independent Python oracle.
    """

    if len(flags) != 8 or any(type(flag) is not bool for flag in flags):
        return "policy.rust_gate_input"
    try:
        if gate.executable.is_symlink() or not gate.executable.is_file():
            return "policy.rust_gate_identity"
        with gate.executable.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if actual != gate.sha256:
            return "policy.rust_gate_identity"
    except OSError:
        return "policy.rust_gate_identity"
    argv = [str(gate.executable), PROTOCOL, "".join("1" if flag else "0" for flag in flags)]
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
        return "policy.rust_gate_timeout"
    except OSError:
        return "policy.rust_gate_unavailable"
    if result.returncode != 0:
        return "policy.rust_gate_failed"
    if result.stderr or result.stdout not in _OUTPUTS:
        return "policy.rust_gate_output"
    if result.stdout != (expected + "\n").encode("ascii"):
        return "policy.rust_gate_disagreement"
    return None
