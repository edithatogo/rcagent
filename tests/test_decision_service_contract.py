"""Tests for the bounded DM10.1 service-boundary contract validator."""

from __future__ import annotations

from dataclasses import replace

import pytest

from tools.decision_service_contract import (
    SCHEMA_VERSION,
    ServiceBoundarySpec,
    evaluate_service_contract,
)
from tools.json_shapes import is_array

_WORKER_CLI = ServiceBoundarySpec(
    contract_id="dm10-worker-1",
    mode="worker_cli",
    expected_schema_version="decision-models-0.1",
    adapter_schema_version="decision-models-0.1",
)

_SERVICE = ServiceBoundarySpec(
    contract_id="dm10-service-1",
    mode="optional_local_service",
    expected_schema_version="decision-models-0.1",
    adapter_schema_version="decision-models-0.1",
    justification="process_isolation",
    bind_host="127.0.0.1",
    auth_required=True,
    auth_scheme="bearer_token",
    caller_scopes=("rcagent:decision:read",),
    max_concurrency=4,
    max_queue_depth=16,
    request_budget_bytes=65536,
    deadline_s=10.0,
    health_endpoint_enabled=True,
    capability_negotiation_enabled=True,
    cancellation_supported=True,
    raw_payload_logging=False,
    secret_logging=False,
    egress_allowed=False,
    trust_remote_code=False,
    telemetry_enabled=False,
)


def _reasons(result: dict[str, object]) -> list[str]:
    raw = result["blocking_reasons"]
    assert is_array(raw)
    return [item for item in raw if isinstance(item, str)]


def test_worker_cli_default_is_preferred_and_admitted() -> None:
    result = evaluate_service_contract(_WORKER_CLI)
    assert result["schema_version"] == SCHEMA_VERSION
    assert result["mode"] == "worker_cli"
    assert result["admitted"] is True
    assert _reasons(result) == []
    assert result["service_required"] is False
    assert result["service_deployed"] is False
    assert result["onnx_parity"] == "not_requested"
    assert result["authority_label"] == "advisory_candidate"
    assert result["authorises_action"] is False
    assert result["runtime_qualification"] == "unqualified"
    assert isinstance(result["digest"], str)
    assert result["digest"].startswith("sha256:")


def test_digest_is_deterministic() -> None:
    first = evaluate_service_contract(_SERVICE)
    second = evaluate_service_contract(_SERVICE)
    assert first["digest"] == second["digest"]


def test_optional_local_service_with_all_controls_is_admitted() -> None:
    result = evaluate_service_contract(_SERVICE)
    assert result["admitted"] is True
    assert _reasons(result) == []
    assert result["service_required"] is True
    assert result["service_deployed"] is False
    assert result["onnx_parity"] == "not_requested"


def test_optional_local_service_without_justification_is_blocked() -> None:
    result = evaluate_service_contract(replace(_SERVICE, justification=None))
    assert result["admitted"] is False
    assert "missing_service_justification" in _reasons(result)


def test_schema_version_mismatch_is_blocked() -> None:
    result = evaluate_service_contract(
        replace(_SERVICE, adapter_schema_version="decision-models-0.2")
    )
    assert result["admitted"] is False
    assert "schema_version_mismatch" in _reasons(result)


def test_public_bind_host_is_blocked() -> None:
    for host in ("0.0.0.0", "::", "example.com"):
        result = evaluate_service_contract(replace(_SERVICE, bind_host=host))
        assert result["admitted"] is False
        assert "non_local_bind_host" in _reasons(result)


def test_ipv6_loopback_and_localhost_are_allowed() -> None:
    for host in ("::1", "localhost"):
        result = evaluate_service_contract(replace(_SERVICE, bind_host=host))
        assert result["admitted"] is True


def test_approved_internal_interface_requires_explicit_flag() -> None:
    blocked = evaluate_service_contract(replace(_SERVICE, bind_host="10.0.0.5"))
    assert blocked["admitted"] is False
    assert "non_local_bind_host" in _reasons(blocked)

    allowed = evaluate_service_contract(
        replace(_SERVICE, bind_host="10.0.0.5", approved_internal_interface=True)
    )
    assert allowed["admitted"] is True


def test_auth_and_caller_scope_vetoes() -> None:
    no_auth = evaluate_service_contract(replace(_SERVICE, auth_required=False))
    assert "auth_not_required" in _reasons(no_auth)

    no_scheme = evaluate_service_contract(replace(_SERVICE, auth_scheme=None))
    assert "missing_auth_scheme" in _reasons(no_scheme)

    no_scopes = evaluate_service_contract(replace(_SERVICE, caller_scopes=()))
    assert "missing_caller_scopes" in _reasons(no_scopes)


def test_health_capability_and_cancellation_controls() -> None:
    result = evaluate_service_contract(
        replace(
            _SERVICE,
            health_endpoint_enabled=False,
            capability_negotiation_enabled=False,
            cancellation_supported=False,
        )
    )
    assert result["admitted"] is False
    assert set(_reasons(result)) >= {
        "health_endpoint_disabled",
        "capability_negotiation_disabled",
        "cancellation_unsupported",
    }


def test_logging_and_local_boundary_vetoes() -> None:
    result = evaluate_service_contract(
        replace(
            _SERVICE,
            raw_payload_logging=True,
            secret_logging=True,
            egress_allowed=True,
            trust_remote_code=True,
            telemetry_enabled=True,
        )
    )
    assert result["admitted"] is False
    assert set(_reasons(result)) >= {
        "raw_payload_logging_enabled",
        "secret_logging_enabled",
        "egress_allowed",
        "trust_remote_code_enabled",
        "telemetry_enabled",
    }


def test_onnx_conversion_requires_parity_receipt_and_stays_unqualified() -> None:
    missing = evaluate_service_contract(replace(_SERVICE, onnx_requested=True))
    assert missing["admitted"] is False
    assert "onnx_parity_receipt_missing" in _reasons(missing)
    assert missing["onnx_parity"] == "unverified"

    with_receipt = evaluate_service_contract(
        replace(
            _SERVICE,
            onnx_requested=True,
            onnx_parity_receipt_sha256="sha256:" + "a" * 64,
        )
    )
    assert with_receipt["admitted"] is True
    assert with_receipt["onnx_parity"] == "receipt_declared_unverified"


def test_worker_cli_blocks_schema_mismatch_and_egress_or_remote_code() -> None:
    result = evaluate_service_contract(
        replace(
            _WORKER_CLI,
            adapter_schema_version="other",
            egress_allowed=True,
            trust_remote_code=True,
            telemetry_enabled=True,
        )
    )
    assert result["admitted"] is False
    assert set(_reasons(result)) == {
        "schema_version_mismatch",
        "egress_allowed",
        "trust_remote_code_enabled",
        "telemetry_enabled",
    }


def test_validation_rejects_malformed_inputs() -> None:
    with pytest.raises(ValueError, match="contract_id"):
        evaluate_service_contract(replace(_WORKER_CLI, contract_id="  "))
    with pytest.raises(ValueError, match="mode"):
        evaluate_service_contract(replace(_WORKER_CLI, mode="grpc"))
    with pytest.raises(ValueError, match="expected_schema_version"):
        evaluate_service_contract(replace(_WORKER_CLI, expected_schema_version=""))
    with pytest.raises(ValueError, match="adapter_schema_version"):
        evaluate_service_contract(replace(_WORKER_CLI, adapter_schema_version=""))
    with pytest.raises(ValueError, match="justification"):
        evaluate_service_contract(replace(_SERVICE, justification="faster_vibes"))
    with pytest.raises(ValueError, match="auth_scheme"):
        evaluate_service_contract(replace(_SERVICE, auth_scheme="none"))
    with pytest.raises(ValueError, match="caller_scopes"):
        evaluate_service_contract(replace(_SERVICE, caller_scopes=("  ",)))
    with pytest.raises(ValueError, match="duplicate caller scope"):
        evaluate_service_contract(replace(_SERVICE, caller_scopes=("a", "a")))
    with pytest.raises(ValueError, match="max_concurrency"):
        evaluate_service_contract(replace(_SERVICE, max_concurrency=0))
    with pytest.raises(ValueError, match="max_queue_depth"):
        evaluate_service_contract(replace(_SERVICE, max_queue_depth=-1))
    with pytest.raises(ValueError, match="request_budget_bytes"):
        evaluate_service_contract(replace(_SERVICE, request_budget_bytes=0))
    with pytest.raises(ValueError, match="deadline_s"):
        evaluate_service_contract(replace(_SERVICE, deadline_s=float("inf")))
    with pytest.raises(ValueError, match="deadline_s"):
        evaluate_service_contract(replace(_SERVICE, deadline_s=0.0))
    with pytest.raises(ValueError, match="bind_host"):
        evaluate_service_contract(replace(_SERVICE, bind_host="  "))
    with pytest.raises(ValueError, match="onnx_parity_receipt_sha256"):
        evaluate_service_contract(
            replace(_SERVICE, onnx_requested=True, onnx_parity_receipt_sha256="not-a-hash")
        )
