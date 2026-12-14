"""The optional Rust gate fails closed; these process stubs do not execute Rust."""

from __future__ import annotations

import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tools.rust_decision_gate import RustGate, verify_rust_gate

FLAGS = (False, False, False, False, True, True, False, False)


class TestRustDecisionGate(TestCase):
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
                assert capture_output is True and check is False and timeout == 2.0
                assert env == {} and stdin == subprocess.DEVNULL
                return subprocess.CompletedProcess(argv, 0, b"candidate_for_review\n", b"")

            with patch("tools.rust_decision_gate.subprocess.run", new=process):
                assert verify_rust_gate(gate, FLAGS, "candidate_for_review") is None

    def test_identity_mismatch_never_executes(self) -> None:
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "synthetic-gate"
            executable.write_bytes(b"wrong executable")
            gate = RustGate(executable, "0" * 64)
            with patch("tools.rust_decision_gate.subprocess.run", side_effect=AssertionError):
                assert verify_rust_gate(gate, FLAGS, "candidate_for_review") == "policy.rust_gate_identity"

    def test_missing_binary_never_falls_back(self) -> None:
        with TemporaryDirectory() as directory:
            gate = RustGate(Path(directory) / "missing", "0" * 64)
            assert verify_rust_gate(gate, FLAGS, "candidate_for_review") == "policy.rust_gate_identity"

    def test_missing_or_extra_flags_are_rejected(self) -> None:
        with TemporaryDirectory() as directory:
            gate = RustGate(Path(directory) / "missing", "0" * 64)
            for flags in (FLAGS[:-1], (*FLAGS, False)):
                assert verify_rust_gate(gate, flags, "candidate_for_review") == "policy.rust_gate_input"

    def test_invalid_configuration_is_rejected(self) -> None:
        for executable, digest in ((Path("relative"), "0" * 64), (Path.cwd(), "bad")):
            try:
                RustGate(executable, digest)
            except ValueError as error:
                assert str(error) == "Rust gate requires an absolute path and SHA-256"
            else:
                raise AssertionError("invalid configuration was accepted")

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
