"""Scoped three-way support assessment over the existing synthetic D3 packet.

The controlled-language baseline is deliberately narrow. Supplied probabilities
and calibration identities are declarations, not evidence of model execution,
empirical calibration, clinical truth or an independently observed account.
"""

from __future__ import annotations

import re
from collections import Counter
from copy import deepcopy
from math import isclose, isfinite

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

LABELS = ("supported", "contradicted", "insufficient")
STATES = ("completed", "failed", "timeout", "invalid", "abstained")
_ERROR = "invalid or inadmissible support assessment"
_ATOM = r"(\[[A-Za-z][A-Za-z0-9 _-]{0,63}\])"
_ASSERTION = re.compile(_ATOM + r" (has|does not have) " + _ATOM + r" at " + _ATOM + r"\.")


def _budget(value: object) -> None:
    """Bound allocation before canonicalisation; domain checks remain below."""
    pending: list[tuple[object, int]] = [(value, 0)]
    size = 0
    while pending:
        current, depth = pending.pop()
        if depth > 20:
            raise ValueError(_ERROR)
        if current is None or type(current) is bool:
            size += 5
        elif type(current) is str and isinstance(current, str):
            if len(current) > 65_536:
                raise ValueError(_ERROR)
            size += len(current.encode("utf-8")) * 6 + 2
        elif type(current) in (int, float) and isinstance(current, (int, float)):
            if not isfinite(current) or abs(current) > 2**63:
                raise ValueError(_ERROR)
            size += 32
        elif type(current) is list and is_array(current) and len(current) <= 512:
            pending.extend((child, depth + 1) for child in current)
            size += len(current) + 2
        elif type(current) is dict and is_object(current) and len(current) <= 64:
            for key, child in current.items():
                if len(key) > 128:
                    raise ValueError(_ERROR)
                pending.extend(((key, depth + 1), (child, depth + 1)))
            size += len(current) + 2
        else:
            raise ValueError(_ERROR)
        if size > 2_097_152 or len(pending) > 4096:
            raise ValueError(_ERROR)


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    if type(value) is not dict or not is_object(value) or (keys is not None and set(value) != keys):
        raise ValueError(_ERROR)
    return value


def _rows(value: object, maximum: int = 64) -> list[JsonObject]:
    if type(value) is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return [_object(row) for row in value]


def _text(value: object, maximum: int = 128) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > maximum:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    result = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", result) is None:
        raise ValueError(_ERROR)
    return result


def _packet(case: object, packet: object) -> D3Packet:
    actual = assemble_decision_packet(case)
    if canonical_bytes(actual) != canonical_bytes(packet):
        raise ValueError(_ERROR)
    return actual


def _inputs(case: object, packet: object, claims: object) -> list[JsonObject]:
    _budget([case, packet, claims])
    actual = _packet(case, packet)
    events = {event["event_id"]: event for event in actual["events"]}
    claim_rows = _rows(claims)
    if len(canonical_bytes(actual["events"])) * len(claim_rows) > 2_097_152:
        raise ValueError(_ERROR)
    result: list[JsonObject] = []
    identities: set[str] = set()
    for row in claim_rows:
        claim = _object(row, {"id", "text", "citations"})
        identity, statement = _text(claim["id"]), _text(claim["text"], 4096)
        if identity in identities:
            raise ValueError(_ERROR)
        identities.add(identity)
        citations = _rows(claim["citations"])
        seen: set[str] = set()
        verified = bool(citations)
        for value in citations:
            citation = _object(value, {"event_id", "evidence"})
            eid = _text(citation["event_id"])
            if eid in seen:
                raise ValueError(_ERROR)
            seen.add(eid)
            event = events.get(eid)
            verified = (
                verified
                and event is not None
                and (canonical_bytes(citation["evidence"]) == canonical_bytes(event["evidence"]))
            )
        item: JsonObject = {
            "schema_version": "cognitive-autopsy-support-input-1.0",
            "mode": "full",
            "claim_id": identity,
            "claim_text": statement,
            "source_view_fingerprint": actual["view_fingerprint"],
            "recipient_id": actual["recipient_id"],
            "cutoff_utc": actual["cutoff_utc"],
            "events": deepcopy(actual["events"]),
            "citation_status": "exact_visible_binding" if verified else "unresolved_binding",
            "cited_event_ids": sorted(seen) if verified else [],
        }
        item["input_fingerprint"] = fingerprint(item)
        result.append(item)
    if not result:
        raise ValueError(_ERROR)
    return result


def support_inputs(case: object, packet: object, claims: object) -> list[JsonObject]:
    """Project all visible event spans, never rejected citations or source text."""
    try:
        return _inputs(case, packet, claims)
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def support_control_inputs(
    case: object,
    packet: object,
    claims: object,
    *,
    control: str,
    donor_case: object = None,
    donor_packet: object = None,
) -> list[JsonObject]:
    """Prepare diagnostic controls that cannot bind a normal assessment.

    Shuffling replaces the evidence with a separately admitted synthetic D3
    donor packet. It does not move hidden evidence into the original view.
    """
    try:
        _budget([donor_case, donor_packet])
        if control not in ("hypothesis_only", "evidence_only", "shuffled_evidence"):
            raise ValueError(_ERROR)
        if control != "shuffled_evidence" and (donor_case is not None or donor_packet is not None):
            raise ValueError(_ERROR)
        donor = _packet(donor_case, donor_packet) if control == "shuffled_evidence" else None
        result = _inputs(case, packet, claims)
        if donor is not None and len(canonical_bytes(donor["events"])) * len(result) > 2_097_152:
            raise ValueError(_ERROR)
        for item in result:
            item.pop("input_fingerprint")
            original_view = item.pop("source_view_fingerprint")
            item.pop("recipient_id")
            item.pop("cutoff_utc")
            item["mode"] = control
            item["citation_status"] = "diagnostic_only"
            item["cited_event_ids"] = []
            if control == "hypothesis_only":
                item["events"] = []
            elif control == "evidence_only":
                item["claim_text"] = ""
            elif donor is not None:
                if donor["view_fingerprint"] == original_view:
                    raise ValueError(_ERROR)
                item["events"] = deepcopy(donor["events"])
                item["evidence_view_fingerprint"] = donor["view_fingerprint"]
                item["evidence_recipient_id"] = donor["recipient_id"]
                item["evidence_cutoff_utc"] = donor["cutoff_utc"]
            item["input_fingerprint"] = fingerprint(item)
        return result
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def _baseline(item: JsonObject) -> tuple[str, str]:
    if item["citation_status"] != "exact_visible_binding":
        return "insufficient", "unresolved_citation"
    claim = _ASSERTION.fullmatch(_text(item["claim_text"], 4096))
    if claim is None:
        return "insufficient", "outside_controlled_assertion_language"
    polarities: set[bool] = set()
    cited = item["cited_event_ids"]
    if not is_array(cited):
        raise ValueError(_ERROR)
    matched_citation = False
    for event in _rows(item["events"]):
        text = _text(_object(event["evidence"])["text"], 65_536)
        match = _ASSERTION.fullmatch(text)
        if match and (match[1], match[3], match[4]) == (claim[1], claim[3], claim[4]):
            polarities.add(match[2] == claim[2])
            matched_citation = matched_citation or event["event_id"] in cited
    if len(polarities) == 2:
        return "insufficient", "conflicting_visible_assertions"
    if not polarities:
        return "insufficient", "no_matching_visible_assertion"
    if not matched_citation:
        return "insufficient", "no_cited_matching_assertion"
    return ("supported" if True in polarities else "contradicted"), "controlled_assertion"


def _probability(value: object) -> float:
    if type(value) not in (int, float) or not isinstance(value, (int, float)):
        raise ValueError(_ERROR)
    result = float(value)
    if not isfinite(result) or not 0 <= result <= 1:
        raise ValueError(_ERROR)
    return result


def _profile(profile: object, expected: object) -> JsonObject:
    result = _object(
        profile,
        {
            "schema_version",
            "model_fingerprint",
            "calibration_fingerprint",
            "calibration_status",
            "minimum_probability",
            "minimum_margin",
        },
    )
    if (
        result["schema_version"] != "cognitive-autopsy-support-profile-1.0"
        or result["calibration_status"] != "declared_not_empirically_verified"
        or fingerprint(result) != _digest(expected)
        or _probability(result["minimum_probability"]) < 0.5
        or _probability(result["minimum_margin"]) == 0
    ):
        raise ValueError(_ERROR)
    _digest(result["model_fingerprint"])
    _digest(result["calibration_fingerprint"])
    return result


def assess_support(
    case: object,
    packet: object,
    claims: object,
    *,
    predictions: object = None,
    profile: object = None,
    expected_profile_fingerprint: object = None,
) -> JsonObject:
    """Return controlled rules and separately gated supplied semantic judgments."""
    try:
        _budget([predictions, profile, expected_profile_fingerprint])
        inputs = _inputs(case, packet, claims)
        configured = predictions is not None
        if not configured and (profile is not None or expected_profile_fingerprint is not None):
            raise ValueError(_ERROR)
        active = _profile(profile, expected_profile_fingerprint) if configured else None
        by_id = {_text(item["claim_id"]): item for item in inputs}
        observed: dict[str, JsonObject] = {}
        for row in _rows(predictions if configured else []):
            row = _object(
                row,
                {"claim_id", "input_fingerprint", "profile_fingerprint", "state", "probabilities"},
            )
            identity = _text(row["claim_id"])
            if (
                identity not in by_id
                or identity in observed
                or row["input_fingerprint"] != by_id[identity]["input_fingerprint"]
                or row["profile_fingerprint"] != expected_profile_fingerprint
                or row["state"] not in STATES
            ):
                raise ValueError(_ERROR)
            if row["state"] == "completed":
                scores = _object(row["probabilities"], set(LABELS))
                values = {label: _probability(scores[label]) for label in LABELS}
                if not isclose(sum(values.values()), 1, rel_tol=0, abs_tol=1e-9):
                    raise ValueError(_ERROR)
                row = {**row, "probabilities": values}
            elif row["probabilities"] is not None:
                raise ValueError(_ERROR)
            observed[identity] = row
        results: list[JsonObject] = []
        counts: Counter[str] = Counter()
        for item in inputs:
            identity = _text(item["claim_id"])
            baseline, reason = _baseline(item)
            observation = observed.get(identity)
            state = _text(observation["state"]) if observation else "unattempted"
            counts[state] += 1
            candidate = "insufficient"
            checked = "insufficient"
            gate = "no_completed_assessment"
            if observation and state == "completed" and active is not None:
                scores = _object(observation["probabilities"])
                ranked = sorted(LABELS, key=lambda label: -_probability(scores[label]))
                top, second = (_probability(scores[label]) for label in ranked[:2])
                confident = top >= _probability(
                    active["minimum_probability"]
                ) and top - second >= _probability(active["minimum_margin"])
                candidate = ranked[0] if confident else "insufficient"
                gate = "low_confidence_or_insufficient"
                if item["citation_status"] != "exact_visible_binding":
                    gate = "unresolved_citation"
                elif reason in ("conflicting_visible_assertions", "no_cited_matching_assertion"):
                    gate = reason
                elif baseline != "insufficient" and candidate not in ("insufficient", baseline):
                    gate = "assessor_disagrees_with_controlled_assertion"
                else:
                    checked = candidate
                    gate = "declared_semantic_assessment" if candidate != "insufficient" else gate
            results.append(
                {
                    "claim_id": identity,
                    "input_fingerprint": item["input_fingerprint"],
                    "baseline_label": baseline,
                    "baseline_reason": reason,
                    "candidate_state": state,
                    "candidate_label": candidate,
                    "checked_candidate_label": checked,
                    "gate_reason": gate,
                    "probabilities": observation["probabilities"] if observation else None,
                }
            )
        result: JsonObject = {
            "schema_version": "cognitive-autopsy-support-result-1.0",
            "data_class": "caller-declared-synthetic-only",
            "planned_claims": len(inputs),
            "supplied_attempts": len(observed),
            "attempt_states": dict(sorted(counts.items())),
            "assessment_scope": "all_visible_event_spans",
            "profile_fingerprint": expected_profile_fingerprint,
            "model_execution_verified": False,
            "empirical_calibration_verified": False,
            "semantic_or_clinical_truth_verified": False,
            "results": results,
        }
        result["result_fingerprint"] = fingerprint(result)
        return result
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
