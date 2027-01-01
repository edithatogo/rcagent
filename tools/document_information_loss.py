"""Measure synthetic ingestion changes through unchanged D1 and D2 interfaces.

Reference-parser retention is not clinical accuracy. Context co-occurrence,
reading order and chronology are separate. No extraction, model or I/O occurs.
"""

from __future__ import annotations

from collections import Counter
from hashlib import sha256

from tools import faw08_d1_extraction as d1
from tools import timeline_linkage
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw07_d0_demo import MAX_SOURCE_BYTES
from tools.json_shapes import JsonObject, is_array, is_object, require_object

ERROR = "invalid synthetic document comparison"
EXTRACTION_STATUSES = ("completed", "missing", "failed", "truncated", "unsupported")
DOWNSTREAM_STATUSES = ("not_attempted", "empty_text", "parsed", "rejected")
CHRONOLOGY_STATUSES = (
    "not_requested",
    "scored",
    "reference_identity_ambiguous",
    "derived_identity_ambiguous",
    "derived_unavailable",
    "no_reference_pairs",
)
FEATURES = (
    "date",
    "clock",
    "quantity_value",
    "unit",
    "polarity",
    "attribution",
    "observations",
    "contexts",
)


def _signature(value: object) -> str:
    return canonical_bytes(value).decode("utf-8")


def _source(text: str, case_id: str, identity: str) -> JsonObject:
    return {
        "id": identity,
        "version": 1,
        "case_id": case_id,
        "state": "present",
        "content": text,
        "fingerprint": "sha256:" + sha256(text.encode("utf-8")).hexdigest(),
    }


def _extract(source: JsonObject) -> d1.D1CaseObservation:
    return d1.extract_case(
        {
            "case_id": source["case_id"],
            "permitted_view": d1.VIEW,
            "date_order": "unknown",
            "sources": [source],
        }
    )


def _features(extraction: d1.D1CaseObservation | None) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {name: [] for name in FEATURES}
    groups: dict[tuple[int, int], list[str]] = {}
    for item in extraction["observations"] if extraction else []:
        normalized = item["normalized"]
        interpretation = [
            item["kind"],
            item["status"],
            normalized,
            item["reason"],
            item["text"] if normalized is None else None,
        ]
        signature = _signature(
            [*interpretation, item["polarity"], item["subject"], item["reporter"]]
        )
        values["observations"].append(signature)
        context = item["context"]
        groups.setdefault((context["start_byte"], context["end_byte"]), []).append(signature)
        if item["kind"] in ("date", "date_range"):
            values["date"].append(_signature(interpretation))
        if item["kind"] in ("time", "time_range", "relative_time"):
            values["clock"].append(_signature(interpretation))
        if item["kind"] in ("quantity", "quantity_range") and normalized is not None:
            values["quantity_value"].append(
                _signature(
                    [
                        item["kind"],
                        {key: value for key, value in normalized.items() if key != "unit"},
                    ]
                )
            )
            values["unit"].append(_signature(normalized["unit"]))
        if item["polarity"] != "unknown":
            values["polarity"].append(_signature([interpretation, item["polarity"]]))
        if item["subject"] is not None or item["reporter"] is not None:
            values["attribution"].append(
                _signature([interpretation, item["subject"], item["reporter"]])
            )
    values["contexts"] = [_signature(groups[key]) for key in sorted(groups)]
    return values


def _counts(reference: list[str], derived: list[str]) -> JsonObject:
    left, right = Counter(reference), Counter(derived)
    retained = sum((left & right).values())
    return {
        "reference": len(reference),
        "derived": len(derived),
        "retained": retained,
        "lost": len(reference) - retained,
        "introduced": len(derived) - retained,
        "retention_fraction": retained / len(reference) if reference else None,
    }


def _objects(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError(ERROR)
    return [require_object(row, context="timeline result") for row in value]


def _string(value: object) -> str:
    if type(value) is not str:
        raise ValueError(ERROR)
    return value


def _pairs(linkage: JsonObject) -> tuple[dict[tuple[str, str], str], bool, int]:
    annotations = _objects(linkage["annotations"])
    identities = {
        _string(row["event_id"]): _signature([row["actor"], row["action"], row["assertion"]])
        for row in annotations
    }
    pairs = _objects(require_object(linkage["timeline"], context="timeline")["pairs"])
    duplicate = len(set(identities.values())) != len(identities)
    values: dict[tuple[str, str], str] = {}
    if not duplicate:
        for pair in pairs:
            left = identities[_string(pair["left_event_id"])]
            right = identities[_string(pair["right_event_id"])]
            order = _string(pair["order"])
            if left > right:
                left, right = right, left
                order = {"before": "after", "after": "before"}.get(order, order)
            values[left, right] = order
    return values, duplicate, len(pairs)


def _link(source: JsonObject) -> JsonObject:
    return timeline_linkage.link_narrative(
        {
            "case_id": source["case_id"],
            "permitted_view": timeline_linkage.VIEW,
            "sources": [source],
        }
    )


def _chronology(reference: JsonObject, derived: JsonObject | None) -> JsonObject:
    left, ambiguous, planned = _pairs(reference)
    result: JsonObject = {
        "status": "scored",
        "reference_pairs": planned,
        "retained_pairs": 0,
        "lost_pairs": planned,
        "unscorable_pairs": 0,
        "introduced_pairs": 0,
        "certainty_changes": 0,
        "reference_linkage": reference,
        "derived_linkage": derived,
        "display_order_used_as_chronology": False,
    }
    if ambiguous:
        result.update(
            status="reference_identity_ambiguous",
            unscorable_pairs=planned,
            lost_pairs=0,
            introduced_pairs=None,
        )
        return result
    if derived is None:
        result["status"] = "derived_unavailable" if left else "no_reference_pairs"
        result["introduced_pairs"] = None
        return result
    right, ambiguous, _ = _pairs(derived)
    if ambiguous:
        result.update(
            status="derived_identity_ambiguous",
            unscorable_pairs=planned,
            lost_pairs=0,
            introduced_pairs=None,
        )
        return result
    if not left:
        result["status"] = "no_reference_pairs"
    retained = sum(right.get(key) == value for key, value in left.items())
    result.update(
        retained_pairs=retained,
        lost_pairs=planned - retained,
        introduced_pairs=sum(key not in left for key in right),
        certainty_changes=sum(
            value == "unknown" and key in right and right[key] != "unknown"
            for key, value in left.items()
        ),
    )
    return result


def _decode(raw: object, expected: object) -> tuple[bytes, str]:
    if (
        type(raw) is not bytes
        or len(raw) > MAX_SOURCE_BYTES
        or type(expected) is not str
        or sha256(raw).hexdigest() != expected
    ):
        raise ValueError(ERROR)
    try:
        return raw, raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(ERROR) from None


def compare_document_text(
    reference: object,
    derived: object,
    *,
    reference_sha256: object,
    derived_sha256: object,
    case_id: object,
    extraction_status: object = "completed",
    compare_chronology: object = False,
) -> JsonObject:
    """Compare supplied synthetic text witnesses, keeping every reference slot.

    Hashes are caller-held expected identities, not a synthetic-data detector.
    Producers must not receive reference text. All strings remain unchanged.
    Failure/truncation/unsupported output bytes may be retained but are not scored
    as a completed extraction. D1/D2 limits remain unchanged.
    """
    if (
        type(case_id) is not str
        or not case_id
        or len(case_id.encode("utf-8")) > 128
        or type(extraction_status) is not str
        or extraction_status not in ("completed", "missing", "failed", "truncated", "unsupported")
        or type(compare_chronology) is not bool
    ):
        raise ValueError(ERROR)
    reference_raw, original = _decode(reference, reference_sha256)
    if not original:
        raise ValueError(ERROR)
    if derived is None:
        if derived_sha256 is not None or extraction_status == "completed":
            raise ValueError(ERROR)
        derivative_raw, text = None, None
    else:
        derivative_raw, text = _decode(derived, derived_sha256)
        if extraction_status == "missing":
            raise ValueError(ERROR)
    reference_source = _source(original, case_id, "reference")
    original_extraction = _extract(reference_source)
    derived_source = None if text is None else _source(text, case_id, "derived")
    derived_extraction: d1.D1CaseObservation | None = None
    downstream_status = "not_attempted"
    error: str | None = None
    if extraction_status == "completed":
        if not text:
            downstream_status = "empty_text"
        elif derived_source is not None:
            try:
                derived_extraction = _extract(derived_source)
                downstream_status = "parsed"
            except ValueError as exc:
                downstream_status, error = "rejected", str(exc)
    left, right = _features(original_extraction), _features(derived_extraction)
    reading_order: bool | None = None
    reading_order_reason: str | None = None
    if not left["contexts"]:
        reading_order_reason = "no_reference_contexts"
    elif downstream_status != "parsed":
        reading_order_reason = "derived_contexts_unavailable"
    elif Counter(left["contexts"]) != Counter(right["contexts"]):
        reading_order_reason = "context_content_changed"
    else:
        reading_order = left["contexts"] == right["contexts"]
    chronology: JsonObject = {"status": "not_requested"}
    if compare_chronology:
        original_linkage = _link(reference_source)
        derived_linkage = None
        if derived_source is not None and text and extraction_status == "completed":
            try:
                derived_linkage = _link(derived_source)
            except ValueError:
                derived_linkage = None
        chronology = _chronology(original_linkage, derived_linkage)
    result: JsonObject = {
        "schema_version": "document-information-loss-1.0",
        "case_id": case_id,
        "privacy_mode": "generated-synthetic-only",
        "reference": {
            "sha256": reference_sha256,
            "bytes": len(reference_raw),
            "text": original,
            "d1": original_extraction,
        },
        "derived": None
        if derivative_raw is None
        else {
            "sha256": derived_sha256,
            "bytes": len(derivative_raw),
            "text": text,
            "d1": derived_extraction,
        },
        "extraction_status": extraction_status,
        "downstream_status": downstream_status,
        "downstream_error": error,
        "features": {name: _counts(left[name], right[name]) for name in FEATURES},
        "reading_order_preserved": reading_order,
        "reading_order_basis": "unchanged_D1_context_signatures",
        "reading_order_unavailable_reason": reading_order_reason,
        "chronology": chronology,
        "text_fidelity": {
            "exact": original == text if text is not None else None,
            "reference_characters": len(original),
            "derived_characters": None if text is None else len(text),
            "normalisation": "none",
        },
        "clinical_accuracy_established": False,
        "limitations": [
            "Reference-parser retention, not authored clinical gold or clinical accuracy.",
            "D1 lexical uncertainty and unsupported observations remain explicit.",
            "Contexts preserve local co-occurrence; they do not assemble clinical events.",
            "Reading order is not event chronology; D2 is used only for supported clauses.",
            "No field alignment is guessed and duplicate event identities are unscorable.",
            "No original-document rendering, transcription, runtime or model is authenticated.",
        ],
    }
    result["result_fingerprint"] = fingerprint(result)
    return result


def _nonneg_int(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(ERROR)
    return value


def _receipt(value: object) -> JsonObject:
    if not is_object(value) or type(value) is not dict:
        raise ValueError(ERROR)
    row = value
    if (
        row.get("schema_version") != "document-information-loss-1.0"
        or row.get("privacy_mode") != "generated-synthetic-only"
        or row.get("clinical_accuracy_established") is not False
    ):
        raise ValueError(ERROR)
    expected_fp = row.get("result_fingerprint")
    if type(expected_fp) is not str:
        raise ValueError(ERROR)
    body = {key: item for key, item in row.items() if key != "result_fingerprint"}
    if fingerprint(body) != expected_fp:
        raise ValueError(ERROR)
    case_id = row.get("case_id")
    if type(case_id) is not str or not case_id or len(case_id.encode("utf-8")) > 128:
        raise ValueError(ERROR)
    if (
        row.get("extraction_status") not in EXTRACTION_STATUSES
        or row.get("downstream_status") not in DOWNSTREAM_STATUSES
    ):
        raise ValueError(ERROR)
    return row


def summarise_document_loss(receipts: object) -> JsonObject:
    """Aggregate fingerprinted document-information-loss receipts without dropping failures."""
    if not is_array(receipts) or type(receipts) is not list or not receipts:
        raise ValueError(ERROR)
    seen_cases: set[str] = set()
    extraction_counts: Counter[str] = Counter()
    downstream_counts: Counter[str] = Counter()
    chrono_counts: Counter[str] = Counter()
    reason_counts: Counter[str] = Counter()
    exact_matches = 0
    exact_mismatches = 0
    exact_unavailable = 0
    order_preserved = 0
    order_changed = 0
    order_unavailable = 0
    feature_totals: dict[str, dict[str, int]] = {
        name: {"reference": 0, "derived": 0, "retained": 0, "lost": 0, "introduced": 0}
        for name in FEATURES
    }
    chrono_ref = 0
    chrono_retained = 0
    chrono_lost = 0
    chrono_unscorable = 0
    chrono_introduced = 0
    chrono_introduced_unavailable = 0
    chrono_certainty_changes = 0

    for item in receipts:
        row = _receipt(item)
        case_id = _string(row["case_id"])
        if case_id in seen_cases:
            raise ValueError(ERROR)
        seen_cases.add(case_id)
        extraction_counts[_string(row["extraction_status"])] += 1
        downstream_counts[_string(row["downstream_status"])] += 1

        fidelity = require_object(row.get("text_fidelity"), context="text_fidelity")
        exact = fidelity.get("exact")
        if exact is True:
            exact_matches += 1
        elif exact is False:
            exact_mismatches += 1
        elif exact is None:
            exact_unavailable += 1
        else:
            raise ValueError(ERROR)

        order = row.get("reading_order_preserved")
        if order is True:
            order_preserved += 1
        elif order is False:
            order_changed += 1
        elif order is None:
            order_unavailable += 1
            reason = row.get("reading_order_unavailable_reason")
            if type(reason) is not str or not reason:
                raise ValueError(ERROR)
            reason_counts[reason] += 1
        else:
            raise ValueError(ERROR)

        features = require_object(row.get("features"), context="features")
        if set(features) != set(FEATURES):
            raise ValueError(ERROR)
        for name in FEATURES:
            entry = require_object(features[name], context=name)
            totals = feature_totals[name]
            for metric in ("reference", "derived", "retained", "lost", "introduced"):
                totals[metric] += _nonneg_int(entry.get(metric))

        chronology = require_object(row.get("chronology"), context="chronology")
        c_status = chronology.get("status")
        if type(c_status) is not str or c_status not in CHRONOLOGY_STATUSES:
            raise ValueError(ERROR)
        chrono_counts[c_status] += 1
        if c_status != "not_requested":
            chrono_ref += _nonneg_int(chronology.get("reference_pairs"))
            chrono_retained += _nonneg_int(chronology.get("retained_pairs"))
            chrono_lost += _nonneg_int(chronology.get("lost_pairs"))
            chrono_unscorable += _nonneg_int(chronology.get("unscorable_pairs"))
            chrono_certainty_changes += _nonneg_int(chronology.get("certainty_changes"))
            introduced = chronology.get("introduced_pairs")
            if introduced is None:
                chrono_introduced_unavailable += 1
            else:
                chrono_introduced += _nonneg_int(introduced)

    feature_summary: JsonObject = {
        name: {
            **totals,
            "retention_fraction": (
                totals["retained"] / totals["reference"] if totals["reference"] else None
            ),
        }
        for name, totals in feature_totals.items()
    }
    summary: JsonObject = {
        "schema_version": "document-information-loss-summary-1.0",
        "privacy_mode": "generated-synthetic-only",
        "cases": len(seen_cases),
        "extraction_statuses": {
            status: extraction_counts[status] for status in EXTRACTION_STATUSES
        },
        "downstream_statuses": {
            status: downstream_counts[status] for status in DOWNSTREAM_STATUSES
        },
        "text_fidelity": {
            "exact_matches": exact_matches,
            "exact_mismatches": exact_mismatches,
            "unavailable": exact_unavailable,
        },
        "reading_order": {
            "preserved": order_preserved,
            "changed": order_changed,
            "unavailable": order_unavailable,
            "unavailable_reasons": {key: reason_counts[key] for key in sorted(reason_counts)},
        },
        "features": feature_summary,
        "chronology": {
            "not_requested": chrono_counts["not_requested"],
            "statuses": {status: chrono_counts[status] for status in CHRONOLOGY_STATUSES},
            "reference_pairs": chrono_ref,
            "retained_pairs": chrono_retained,
            "lost_pairs": chrono_lost,
            "unscorable_pairs": chrono_unscorable,
            "introduced_pairs": chrono_introduced,
            "introduced_pairs_unavailable_cases": chrono_introduced_unavailable,
            "certainty_changes": chrono_certainty_changes,
            "retention_fraction": chrono_retained / chrono_ref if chrono_ref else None,
        },
        "clinical_accuracy_established": False,
    }
    summary["summary_fingerprint"] = fingerprint(summary)
    return summary
