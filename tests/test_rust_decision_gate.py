"""The optional Rust gate fails closed; these process stubs do not execute Rust."""

from __future__ import annotations

import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
from unittest.mock import patch

import pytest

from tools.rust_decision_gate import RustGate, RustGateError, explain_rust_gate, verify_rust_gate

FLAGS = (False, False, False, False, True, True, False, False)


class TestRustDecisionGate:
    def test_matching_output_sends_only_checked_flags(self) -> None:
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"synthetic executable identity")
            gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())

            def process(
                argv: list[str],
                *,
                capture_output: bool,
                check: bool,
                timeout: float,
                env: dict[str, str],
                stdin: int,
            ) -> subprocess.CompletedProcess[bytes]:
                assert argv == [str(executable), "rcagent-dm02-gate-v1", "00001100"]
                assert capture_output is True
                assert check is False
                assert timeout == 2.0
                assert env == {}
                assert stdin == subprocess.DEVNULL
                return subprocess.CompletedProcess(argv, 0, b"candidate_for_review\n", b"")

            with patch("tools.rust_decision_gate.subprocess.run", new=process):
                assert verify_rust_gate(gate, FLAGS, "candidate_for_review") is None

    def test_identity_mismatch_never_executes(self) -> None:
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"wrong executable")
            gate = RustGate(executable, "0" * 64)
            with patch("tools.rust_decision_gate.subprocess.run", side_effect=AssertionError):
                diagnostic = verify_rust_gate(gate, FLAGS, "candidate_for_review")
                assert diagnostic == "policy.rust_gate_identity"

    def test_missing_binary_never_falls_back(self) -> None:
        with TemporaryDirectory() as directory:
            gate = RustGate(Path(directory) / "missing", "0" * 64)
            diagnostic = verify_rust_gate(gate, FLAGS, "candidate_for_review")
            assert diagnostic == "policy.rust_gate_identity"

    def test_missing_extra_or_non_boolean_flags_are_rejected(self) -> None:
        with TemporaryDirectory() as directory:
            gate = RustGate(Path(directory) / "missing", "0" * 64)
            invalid_type = cast(tuple[bool, ...], (1, *FLAGS[1:]))
            for flags in (FLAGS[:-1], (*FLAGS, False), invalid_type):
                diagnostic = verify_rust_gate(gate, flags, "candidate_for_review")
                assert diagnostic == "policy.rust_gate_input"

    def test_invalid_configuration_is_rejected(self) -> None:
        for executable, digest in ((Path("relative"), "0" * 64), (Path.cwd(), "bad")):
            with pytest.raises(
                ValueError, match=r"^Rust gate requires an absolute path and SHA-256$"
            ):
                RustGate(executable, digest)

    def test_unreadable_binary_never_executes(self) -> None:
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"synthetic executable identity")
            gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())
            with patch("pathlib.Path.open", side_effect=PermissionError("unreadable")):
                diagnostic = verify_rust_gate(gate, FLAGS, "candidate_for_review")
                assert diagnostic == "policy.rust_gate_identity"

    def test_symlink_is_not_a_pinned_binary(self) -> None:
        with TemporaryDirectory() as directory:
            gate = RustGate(Path(directory) / "symlink", "0" * 64)
            with patch("pathlib.Path.is_symlink", return_value=True):
                diagnostic = verify_rust_gate(gate, FLAGS, "candidate_for_review")
                assert diagnostic == "policy.rust_gate_identity"

    def test_failure_output_and_disagreement_are_distinct(self) -> None:
        cases = (
            (1, b"abstain\n", b"", "policy.rust_gate_failed"),
            (0, b"approved\n", b"", "policy.rust_gate_output"),
            (0, b"candidate_for_review\nextra", b"", "policy.rust_gate_output"),
            (0, b"candidate_for_review\n", b"warning", "policy.rust_gate_output"),
            (0, b"continue_bounded_step\n", b"", "policy.rust_gate_disagreement"),
        )
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"synthetic executable identity")
            gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())
            for returncode, stdout, stderr, expected in cases:
                result = subprocess.CompletedProcess([str(executable)], returncode, stdout, stderr)
                with patch("tools.rust_decision_gate.subprocess.run", return_value=result):
                    assert verify_rust_gate(gate, FLAGS, "candidate_for_review") == expected

    def test_process_unavailable_and_timeout_are_explicit(self) -> None:
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"synthetic executable identity")
            gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())
            for error, expected in (
                (OSError("unavailable"), "policy.rust_gate_unavailable"),
                (subprocess.TimeoutExpired(str(executable), 2), "policy.rust_gate_timeout"),
            ):
                with patch("tools.rust_decision_gate.subprocess.run", side_effect=error):
                    assert verify_rust_gate(gate, FLAGS, "candidate_for_review") == expected


@pytest.mark.parametrize(
    "output",
    [
        b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate",
        b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate\n\n",
        b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate\r\n",
        b"evidence-gate-explanation.v1\tcandidate_for_review\t\xff\n",
        b"evidence-gate-explanation.v2\tcandidate_for_review\treview_candidate\n",
        b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate\textra\n",
        b"evidence-gate-explanation.v1\tcandidate_for_review\t\n",
        b"evidence-gate-explanation.v1\tcandidate_for_review\treview_candidate,review_candidate\n",
        b"evidence-gate-explanation.v1\tabstain\tprivacy_veto,uncertain\n",
        b"evidence-gate-explanation.v1\tabstain\tauthority_veto,privacy_veto\n",
        b"evidence-gate-explanation.v1\tabstain\tunknown_reason\n",
        b"evidence-gate-explanation.v1\tapproved\treview_candidate\n",
        b"x" * 512 + b"\n",
    ],
)
def test_explanation_closed_grammar_rejects_malformed_output(output: bytes, tmp_path: Path) -> None:
    executable = tmp_path / "synthetic-gate"
    executable.write_bytes(b"synthetic executable identity")
    gate = RustGate(executable, sha256(executable.read_bytes()).hexdigest())
    result = subprocess.CompletedProcess([str(executable)], 0, output, b"")
    with (
        patch("tools.rust_decision_gate.subprocess.run", return_value=result),
        pytest.raises(RustGateError, match=r"^policy.rust_gate_output$"),
    ):
        explain_rust_gate(gate, FLAGS, "candidate_for_review")


def test_explanation_requires_the_selected_binary_without_fallback(tmp_path: Path) -> None:
    gate = RustGate(tmp_path / "missing-gate", "0" * 64)
    with pytest.raises(RustGateError, match=r"^policy.rust_gate_identity$"):
        explain_rust_gate(gate, FLAGS, "candidate_for_review")
