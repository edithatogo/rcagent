"""Bounded service-boundary specification validator for Track 17 DM10.1.

Prefers the existing worker/CLI boundary by default. When an optional local
service adapter (for example FastAPI/Pydantic in a separate optional profile)
is proposed, validates justification, schema-version parity, local-only bind
host, authentication, caller scopes, bounded concurrency/queue/request budgets,
health and capability negotiation, cancellation, safe logging, local-only data
boundaries, and ONNX parity-receipt declarations. Emits advisory-only records
with canonical SHA-256 digests and adds no optional runtime dependencies.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm10.1-service-contract-1"
VALID_MODES: frozenset[str] = frozenset({"worker_cli", "optional_local_service"})
VALID_JUSTIFICATIONS: frozenset[str] = frozenset(
    {"process_isolation", "multi_caller_consumer", "warm_model_lifecycle"}
)
VALID_AUTH_SCHEMES: frozenset[str] = frozenset({"bearer_token", "mtls", "unix_socket_peer"})
LOCAL_BIND_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "::1", "localhost"})
_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class ServiceBoundarySpec:
    """Bounded specification for a worker/CLI or optional local service adapter."""

    contract_id: str
    mode: str
    expected_schema_version: str
    adapter_schema_version: str
    justification: str | None = None
    bind_host: str = "127.0.0.1"
    approved_internal_interface: bool = False
    auth_required: bool = True
    auth_scheme: str | None = "bearer_token"
    caller_scopes: tuple[str, ...] = ()
    max_concurrency: int = 1
    max_queue_depth: int = 0
    request_budget_bytes: int = 65536
    deadline_s: float = 30.0
    health_endpoint_enabled: bool = True
    capability_negotiation_enabled: bool = True
    cancellation_supported: bool = True
    raw_payload_logging: bool = False
    secret_logging: bool = False
    egress_allowed: bool = False
    trust_remote_code: bool = False
    telemetry_enabled: bool = False
    onnx_requested: bool = False
    onnx_parity_receipt_sha256: str | None = None


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_sha256(value: str, label: str) -> str:
    if not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{label} must match sha256:<64 lowercase hex>")
    return value


def _validate_spec(spec: ServiceBoundarySpec) -> None:
    _require_non_empty(spec.contract_id, "contract_id")
    if spec.mode not in VALID_MODES:
        raise ValueError(f"unsupported mode: {spec.mode}")
    _require_non_empty(spec.expected_schema_version, "expected_schema_version")
    _require_non_empty(spec.adapter_schema_version, "adapter_schema_version")
    if spec.justification is not None and spec.justification not in VALID_JUSTIFICATIONS:
        raise ValueError(f"unsupported justification: {spec.justification}")
    _require_non_empty(spec.bind_host, "bind_host")
    if spec.auth_scheme is not None and spec.auth_scheme not in VALID_AUTH_SCHEMES:
        raise ValueError(f"unsupported auth_scheme: {spec.auth_scheme}")
    seen_scopes: set[str] = set()
    for scope in spec.caller_scopes:
        clean = _require_non_empty(scope, "caller_scopes")
        if clean in seen_scopes:
            raise ValueError(f"duplicate caller scope: {clean}")
        seen_scopes.add(clean)
    if spec.max_concurrency < 1:
        raise ValueError("max_concurrency must be at least 1")
    if spec.max_queue_depth < 0:
        raise ValueError("max_queue_depth must be non-negative")
    if spec.request_budget_bytes < 1:
        raise ValueError("request_budget_bytes must be at least 1")
    if not math.isfinite(spec.deadline_s) or spec.deadline_s <= 0.0:
        raise ValueError("deadline_s must be finite and positive")
    if spec.onnx_parity_receipt_sha256 is not None:
        _require_sha256(spec.onnx_parity_receipt_sha256, "onnx_parity_receipt_sha256")


def _onnx_parity_status(spec: ServiceBoundarySpec) -> str:
    if not spec.onnx_requested:
        return "not_requested"
    if spec.onnx_parity_receipt_sha256 is None:
        return "unverified"
    return "receipt_declared_unverified"


def _service_blocking_reasons(spec: ServiceBoundarySpec) -> list[str]:
    reasons: list[str] = []
    if spec.justification is None:
        reasons.append("missing_service_justification")
    host = spec.bind_host.strip().lower()
    if host not in LOCAL_BIND_HOSTS and not spec.approved_internal_interface:
        reasons.append("non_local_bind_host")
    if not spec.auth_required:
        reasons.append("auth_not_required")
    if spec.auth_scheme is None:
        reasons.append("missing_auth_scheme")
    if not spec.caller_scopes:
        reasons.append("missing_caller_scopes")
    if not spec.health_endpoint_enabled:
        reasons.append("health_endpoint_disabled")
    if not spec.capability_negotiation_enabled:
        reasons.append("capability_negotiation_disabled")
    if not spec.cancellation_supported:
        reasons.append("cancellation_unsupported")
    if spec.raw_payload_logging:
        reasons.append("raw_payload_logging_enabled")
    if spec.secret_logging:
        reasons.append("secret_logging_enabled")
    return reasons


def evaluate_service_contract(spec: ServiceBoundarySpec) -> JsonObject:
    """Evaluate a DM10.1 service-boundary specification without deploying a service."""
    _validate_spec(spec)
    blocking_reasons: list[str] = []

    if spec.expected_schema_version != spec.adapter_schema_version:
        blocking_reasons.append("schema_version_mismatch")
    if spec.egress_allowed:
        blocking_reasons.append("egress_allowed")
    if spec.trust_remote_code:
        blocking_reasons.append("trust_remote_code_enabled")
    if spec.telemetry_enabled:
        blocking_reasons.append("telemetry_enabled")
    if spec.onnx_requested and spec.onnx_parity_receipt_sha256 is None:
        blocking_reasons.append("onnx_parity_receipt_missing")

    service_required = spec.mode == "optional_local_service"
    if service_required:
        blocking_reasons.extend(_service_blocking_reasons(spec))

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "contract_id": spec.contract_id,
        "mode": spec.mode,
        "service_required": service_required,
        "expected_schema_version": spec.expected_schema_version,
        "adapter_schema_version": spec.adapter_schema_version,
        "justification": spec.justification,
        "bind_host": spec.bind_host,
        "approved_internal_interface": spec.approved_internal_interface,
        "auth_required": spec.auth_required,
        "auth_scheme": spec.auth_scheme,
        "caller_scopes": list(spec.caller_scopes),
        "max_concurrency": spec.max_concurrency,
        "max_queue_depth": spec.max_queue_depth,
        "request_budget_bytes": spec.request_budget_bytes,
        "deadline_s": spec.deadline_s,
        "health_endpoint_enabled": spec.health_endpoint_enabled,
        "capability_negotiation_enabled": spec.capability_negotiation_enabled,
        "cancellation_supported": spec.cancellation_supported,
        "raw_payload_logging": spec.raw_payload_logging,
        "secret_logging": spec.secret_logging,
        "egress_allowed": spec.egress_allowed,
        "trust_remote_code": spec.trust_remote_code,
        "telemetry_enabled": spec.telemetry_enabled,
        "onnx_requested": spec.onnx_requested,
        "onnx_parity_receipt_sha256": spec.onnx_parity_receipt_sha256,
        "onnx_parity": _onnx_parity_status(spec),
        "admitted": not blocking_reasons,
        "blocking_reasons": blocking_reasons,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "service_deployed": False,
        "runtime_qualification": "unqualified",
    }
    payload["digest"] = fingerprint(payload)
    return payload
