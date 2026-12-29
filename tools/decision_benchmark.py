"""Bounded synthetic decision metrics with source/view and attempt binding.

This is a research adapter, not source admission or a runtime policy gate. Callers
must first admit source bytes and permitted views through the existing evidence
interfaces. Hash equality here does not establish source truth or access rights.
The existing native consumer and its frozen scores remain unchanged.
"""

from __future__ import annotations

import math
import re
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

_IDENTITY = {
    "task_sha256",
    "model_revision",
    "runtime_sha256",
    "precision",
    "rubric_sha256",
    "candidate_procedure_sha256",
    "population_sha256",
}
_STATUSES = ("response", "prediction", "abstain", "error", "unavailable", "invalid")


@dataclass(frozen=True, slots=True)
class _Reference:
    case_id: str
    family_id: str
    partition: str
    source_sha256: str
    view_sha256: str
    expected_id: str


@dataclass(frozen=True, slots=True)
class _Scored:
    reference: _Reference
    status: str
    selected_id: str | None
    probabilities: dict[str, float] | None

    @property
    def correct(self) -> bool | None:
        return None if self.selected_id is None else self.selected_id == self.reference.expected_id


def _text(value: object) -> str:
    if not isinstance(value, str) or not value or len(value) > 256:
        raise ValueError("invalid bounded identity")
    return value


def _digest(value: object) -> str:
    text = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", text) is None:
        raise ValueError("invalid source/view or identity digest")
    return text


def _identity(value: object) -> JsonObject:
    row = require_object(value, context="decision identity")
    if set(row) != _IDENTITY:
        raise ValueError("incomplete decision identity")
    for key, item in row.items():
        if key.endswith("_sha256"):
            _digest(item)
        elif key == "model_revision":
            if re.fullmatch(r"(?:[0-9a-f]{40}|sha256:[0-9a-f]{64})", _text(item)) is None:
                raise ValueError("invalid immutable model revision")
        else:
            _text(item)
    return dict(row)


def _labels(value: object) -> list[str]:
    if not is_array(value) or not 2 <= len(value) <= 128:
        raise ValueError("invalid labels")
    labels = [_text(item) for item in value]
    if len(set(labels)) != len(labels):
        raise ValueError("duplicate labels")
    return labels


def _manifest(value: object) -> tuple[JsonObject, list[str], list[_Reference]]:
    manifest = require_object(value, context="reference manifest")
    if set(manifest) != {"identity", "labels", "reference_origin", "references"}:
        raise ValueError("invalid reference manifest fields")
    identity = _identity(manifest["identity"])
    labels = _labels(manifest["labels"])
    if manifest["reference_origin"] != "authored_synthetic":
        raise ValueError("only authored synthetic references admitted")
    rows = manifest["references"]
    if not is_array(rows) or len(rows) > 4096:
        raise ValueError("invalid bounded references")
    references: list[_Reference] = []
    cases: set[str] = set()
    families: dict[str, str] = {}
    bindings: dict[str, str] = {}
    for item in rows:
        row = require_object(item, context="reference")
        if set(row) != {
            "case_id",
            "family_id",
            "partition",
            "source_sha256",
            "view_sha256",
            "expected_id",
        }:
            raise ValueError("invalid reference fields")
        reference = _Reference(
            _text(row["case_id"]),
            _text(row["family_id"]),
            _text(row["partition"]),
            _digest(row["source_sha256"]),
            _digest(row["view_sha256"]),
            _text(row["expected_id"]),
        )
        if reference.partition not in {"train", "calibration", "test"}:
            raise ValueError("invalid reference partition")
        if reference.expected_id not in labels:
            raise ValueError("unknown reference label")
        if reference.case_id in cases:
            raise ValueError("duplicate reference case")
        if families.get(reference.family_id, reference.partition) != reference.partition:
            raise ValueError("case-family split leakage")
        for digest in (reference.source_sha256, reference.view_sha256):
            if bindings.get(digest, reference.family_id) != reference.family_id:
                raise ValueError("source/view family binding leakage")
            bindings[digest] = reference.family_id
        cases.add(reference.case_id)
        families[reference.family_id] = reference.partition
        references.append(reference)
    return identity, labels, references


def _number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid finite number")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("invalid finite number") from None
    if not math.isfinite(number):
        raise ValueError("invalid finite number")
    return number


def _single_partition(references: list[_Reference]) -> str | None:
    partitions = {row.partition for row in references}
    if len(partitions) > 1:
        raise ValueError("scoring requires a single partition")
    return next(iter(partitions), None)


def _probabilities(value: object, labels: list[str]) -> dict[str, float]:
    raw = require_object(value, context="probabilities")
    if set(raw) != set(labels):
        raise ValueError("probability labels mismatch")
    result = {label: _number(raw[label]) for label in labels}
    if any(not 0 <= number <= 1 for number in result.values()):
        raise ValueError("invalid probability")
    if not math.isclose(math.fsum(result.values()), 1.0, abs_tol=1e-9, rel_tol=0):
        raise ValueError("probabilities do not sum to one")
    return result


def _ledger(
    identity: JsonObject, labels: list[str], references: list[_Reference], value: object
) -> list[_Scored]:
    ledger = require_object(value, context="attempt ledger")
    if set(ledger) != {"identity", "records"}:
        raise ValueError("invalid attempt ledger fields")
    if _identity(ledger["identity"]) != identity:
        raise ValueError("decision identity mismatch")
    rows = ledger["records"]
    if not is_array(rows) or len(rows) != len(references):
        raise ValueError("incomplete attempt ledger")
    scored: list[_Scored] = []
    for reference, item in zip(references, rows, strict=True):
        row = require_object(item, context="attempt")
        if set(row) != {
            "case_id",
            "source_sha256",
            "view_sha256",
            "status",
            "probabilities",
            "selected_id",
        }:
            raise ValueError("invalid attempt ledger fields")
        if row["case_id"] != reference.case_id:
            raise ValueError("attempt ledger order or identity mismatch")
        if (
            row["source_sha256"] != reference.source_sha256
            or row["view_sha256"] != reference.view_sha256
        ):
            raise ValueError("attempt source/view binding mismatch")
        status = row["status"]
        selected = row["selected_id"]
        probabilities: dict[str, float] | None = None
        try:
            if not isinstance(status, str) or status not in _STATUSES:
                raise ValueError("invalid status")
            if status == "response":
                probabilities = _probabilities(row["probabilities"], labels)
                if (
                    not isinstance(selected, str)
                    or selected not in labels
                    or probabilities[selected] != max(probabilities.values())
                ):
                    raise ValueError("selected class disagrees with probabilities")
            elif status == "prediction":
                if (
                    row["probabilities"] is not None
                    or not isinstance(selected, str)
                    or selected not in labels
                ):
                    raise ValueError("invalid hard-label prediction")
            elif row["probabilities"] is not None or selected is not None:
                raise ValueError("nonresponse contains a prediction")
        except ValueError:
            status, selected, probabilities = "invalid", None, None
        scored.append(
            _Scored(
                reference,
                str(status),
                selected if isinstance(selected, str) else None,
                probabilities,
            )
        )
    return scored


def _brier(probabilities: dict[str, float], expected: str) -> float:
    return math.fsum(
        (probability - float(label == expected)) ** 2
        for label, probability in probabilities.items()
    )


def ordinal_rps(labels: list[str], probabilities: object, expected_id: str) -> float:
    """Ranked Probability Score normalized by the number of ordered intervals.

    ``labels`` defines the ascending ordinal scale. Returns a score in ``[0, 1]``
    where ``0.0`` is a perfect prediction and ``1.0`` is maximal tail error.
    """
    ordered = _labels(labels)
    target = _text(expected_id)
    if target not in ordered:
        raise ValueError("unknown reference label")
    checked = _probabilities(probabilities, ordered)
    pred_cdf = 0.0
    true_cdf = 0.0
    squared_diffs: list[float] = []
    for label in ordered[:-1]:
        pred_cdf += checked[label]
        true_cdf += float(label == target)
        squared_diffs.append((pred_cdf - true_cdf) ** 2)
    return math.fsum(squared_diffs) / (len(ordered) - 1)


def multilabel_brier(
    labels: list[str],
    probabilities: object,
    expected_ids: set[str] | frozenset[str],
) -> float:
    """Mean squared error across independent binary labels in ``[0, 1]``."""
    ordered = _labels(labels)
    label_set = set(ordered)
    if not expected_ids.issubset(label_set):
        raise ValueError("unknown reference label")
    raw = require_object(probabilities, context="probabilities")
    if set(raw) != label_set:
        raise ValueError("probability labels mismatch")
    checked = {label: _number(raw[label]) for label in ordered}
    if any(not 0 <= number <= 1 for number in checked.values()):
        raise ValueError("invalid probability")
    return math.fsum(
        (checked[label] - float(label in expected_ids)) ** 2 for label in ordered
    ) / len(ordered)


def score_decisions(
    manifest: object,
    observations: object,
    *,
    bins: tuple[float, ...] = (0.0, 0.5, 1.0),
    binary_positive: str | None = None,
) -> JsonObject:
    """Score complete ordered attempts; absent probabilities remain undefined.

    ECE uses [lower, upper) bins, with 1 included in the final bin. Hard-label
    predictions contribute only to accuracy/coverage, never calibration metrics.
    Malformed responses stay as invalid cases; structural/binding failures reject
    the ledger. No raw malformed payload is repeated in this derived report.
    """
    identity, labels, references = _manifest(manifest)
    partition = _single_partition(references)
    records = _ledger(identity, labels, references, observations)
    try:
        checked_bins = tuple(_number(value) for value in bins)
        valid_bins = (
            2 <= len(checked_bins) <= 101
            and checked_bins[0] == 0
            and checked_bins[-1] == 1
            and all(a < b for a, b in pairwise(checked_bins))
        )
    except ValueError:
        valid_bins = False
    if not valid_bins:
        raise ValueError("invalid prespecified ECE bins")
    if binary_positive is not None and (len(labels) != 2 or binary_positive not in labels):
        raise ValueError("invalid binary positive label")
    counts: dict[str, int] = dict.fromkeys(_STATUSES, 0)
    answered = [row for row in records if row.correct is not None]
    vectors = [row for row in records if row.probabilities is not None]
    buckets: list[list[tuple[float, bool]]] = [[] for _ in bins[:-1]]
    brier: list[float] = []
    binary: list[float] = []
    logs: list[float] = []
    zero_targets = 0
    for row in records:
        counts[row.status] += 1
        probabilities = row.probabilities
        if probabilities is None:
            continue
        brier.append(_brier(probabilities, row.reference.expected_id))
        if binary_positive is not None:
            binary.append(
                (
                    probabilities[binary_positive]
                    - float(row.reference.expected_id == binary_positive)
                )
                ** 2
            )
        target = probabilities[row.reference.expected_id]
        if target == 0:
            zero_targets += 1
        else:
            logs.append(-math.log(target))
        confidence = max(probabilities.values())
        index = min(bisect_right(bins, confidence) - 1, len(buckets) - 1)
        buckets[index].append((confidence, bool(row.correct)))
    reliability: list[JsonObject] = []
    ece = 0.0
    for lower, upper, bucket in zip(bins[:-1], bins[1:], buckets, strict=True):
        confidence = math.fsum(value[0] for value in bucket) / len(bucket) if bucket else None
        accuracy = sum(value[1] for value in bucket) / len(bucket) if bucket else None
        if confidence is not None and accuracy is not None:
            ece += len(bucket) * abs(confidence - accuracy)
        reliability.append(
            {
                "lower": lower,
                "upper": upper,
                "count": len(bucket),
                "mean_confidence": confidence,
                "accuracy": accuracy,
            }
        )
    correct = sum(bool(row.correct) for row in answered)
    return {
        "schema_version": "decision-benchmark-1.0",
        "manifest_fingerprint": fingerprint(manifest),
        "identity": identity,
        "labels": labels,
        "partition": partition,
        "planned_cases": len(records),
        "planned_families": len({row.family_id for row in references}),
        "answered_cases": len(answered),
        "probability_cases": len(vectors),
        "status_counts": counts,
        "coverage": len(answered) / len(records) if records else None,
        "probability_coverage": len(vectors) / len(records) if records else None,
        "conditional_accuracy": correct / len(answered) if answered else None,
        "success_rate_all_planned": correct / len(records) if records else None,
        "selective_risk": 1 - correct / len(answered) if answered else None,
        "brier_scaling": "sum_over_classes",
        "mean_brier": math.fsum(brier) / len(brier) if brier else None,
        "binary_brier": math.fsum(binary) / len(binary) if binary else None,
        "mean_log_loss": math.fsum(logs) / len(logs) if logs and not zero_targets else None,
        "zero_probability_targets": zero_targets,
        "log_loss_status": "infinite" if zero_targets else "finite" if logs else "undefined",
        "ece": ece / len(vectors) if vectors else None,
        "reliability_bins": reliability,
        "qualification_status": "unqualified",
        "authority": "research_metrics_only",
    }


def _temperature(probabilities: dict[str, float], temperature: float) -> dict[str, float]:
    logits = {
        key: math.log(value) / temperature for key, value in probabilities.items() if value > 0
    }
    maximum = max(logits.values())
    weights = {
        key: math.exp(logits[key] - maximum) if key in logits else 0.0 for key in probabilities
    }
    total = math.fsum(weights.values())
    return {key: value / total for key, value in weights.items()}


def fit_temperature(
    manifest: object,
    observations: object,
    *,
    temperatures: tuple[float, ...] = (0.5, 1.0, 2.0),
) -> JsonObject:
    """Select a prespecified temperature by equal-family calibration-set Brier.

    This finite-grid numerical control establishes no population calibration.
    The caller freezes the candidate grid before observing the calibration set;
    test/holdout data are rejected. Missing native probabilities remain missing.
    """
    identity, labels, references = _manifest(manifest)
    records = _ledger(identity, labels, references, observations)
    if any(row.partition != "calibration" for row in references):
        raise ValueError("fit requires calibration partition only")
    try:
        checked = tuple(_number(value) for value in temperatures)
        valid_grid = (
            1 <= len(checked) <= 32
            and 1.0 in checked
            and all(0.05 <= value <= 20 for value in checked)
            and all(a < b for a, b in pairwise(checked))
        )
    except ValueError:
        valid_grid = False
    if not valid_grid:
        raise ValueError("invalid prespecified temperature grid")
    vectors = [row for row in records if row.probabilities is not None]
    candidates: list[tuple[float, float]] = []
    for temperature in temperatures:
        families: dict[str, list[float]] = defaultdict(list)
        for row in vectors:
            if row.probabilities is not None:
                families[row.reference.family_id].append(
                    _brier(_temperature(row.probabilities, temperature), row.reference.expected_id)
                )
        if families:
            loss = math.fsum(math.fsum(values) / len(values) for values in families.values()) / len(
                families
            )
            candidates.append((loss, temperature))
    selected = (
        min(candidates, key=lambda item: (item[0], abs(item[1] - 1.0), item[1]))[1]
        if candidates
        else None
    )
    # A derived-ledger fingerprint excludes malformed raw payloads. The caller
    # retains the original ledger separately; this is not its raw-byte digest.
    scored_ledger = [
        {
            "case_id": row.reference.case_id,
            "status": row.status,
            "selected_id": row.selected_id,
            "probabilities": row.probabilities,
        }
        for row in records
    ]
    receipt: JsonObject = {
        "schema_version": "decision-temperature-1.0",
        "status": "fitted_synthetic_only" if candidates else "insufficient_probability_data",
        "identity": identity,
        "labels": labels,
        "calibration_manifest_fingerprint": fingerprint(manifest),
        "scored_ledger_fingerprint": fingerprint(scored_ledger),
        "temperature": selected,
        "candidate_temperatures": list(temperatures),
        "candidate_family_mean_brier": [
            {"temperature": temperature, "brier": loss} for loss, temperature in candidates
        ],
        "planned_cases": len(records),
        "fitted_cases": len(vectors),
        "fitted_families": len({row.reference.family_id for row in vectors}),
        "missing_probability_cases": len(records) - len(vectors),
        "qualification_status": "unqualified",
    }
    return {**receipt, "calibrator_fingerprint": fingerprint(receipt)}


def apply_temperature(
    calibrator: object, identity: object, labels: list[str], probabilities: object
) -> dict[str, float]:
    """Apply only to the exact identity and ordered classes used in fitting.

    The content fingerprint detects changes; it is not a signature or authority.
    """
    row = require_object(calibrator, context="calibrator")
    temperature = row.get("temperature")
    if (
        row.get("schema_version") != "decision-temperature-1.0"
        or row.get("status") != "fitted_synthetic_only"
        or row.get("identity") != _identity(identity)
        or row.get("labels") != _labels(labels)
        or row.get("calibrator_fingerprint")
        != fingerprint(
            {key: value for key, value in row.items() if key != "calibrator_fingerprint"}
        )
        or isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not math.isfinite(temperature)
        or not 0.05 <= temperature <= 20
    ):
        raise ValueError("calibration binding mismatch or fit unavailable")
    return _temperature(_probabilities(probabilities, labels), float(temperature))


def paired_family_difference(manifest: object, first: object, second: object) -> JsonObject:
    """Describe equal-family error differences; incomplete families are retained.

    Methods can differ in model/runtime/precision. Task/rubric/candidate/population
    and source/view bindings remain identical. No uncertainty, independence or
    significance is inferred. Only fully paired families enter the mean.
    """
    identity, labels, references = _manifest(manifest)
    alternate = _identity(require_object(second, context="second arm").get("identity"))
    partition = _single_partition(references)
    if any(
        alternate[key] != identity[key]
        for key in _IDENTITY - {"model_revision", "runtime_sha256", "precision"}
    ):
        raise ValueError("comparison task binding mismatch")
    first_rows = _ledger(identity, labels, references, first)
    second_rows = _ledger(alternate, labels, references, second)
    families: dict[str, list[float | None]] = defaultdict(list)
    paired = 0
    for left, right in zip(first_rows, second_rows, strict=True):
        difference = None
        if left.correct is not None and right.correct is not None:
            difference = float(right.correct) - float(left.correct)
            paired += 1
        families[left.reference.family_id].append(difference)
    means: list[float] = []
    for values in families.values():
        complete = [value for value in values if value is not None]
        if len(complete) == len(values):
            means.append(math.fsum(complete) / len(complete))
    return {
        "manifest_fingerprint": fingerprint(manifest),
        "first_identity": identity,
        "second_identity": alternate,
        "partition": partition,
        "planned_cases": len(references),
        "paired_cases": paired,
        "unpaired_cases": len(references) - paired,
        "planned_families": len(families),
        "complete_families": len(means),
        "incomplete_families": len(families) - len(means),
        "mean_family_error_difference_first_minus_second": (
            math.fsum(means) / len(means) if means else None
        ),
        "uncertainty_interval": None,
        "qualification_status": "unqualified",
    }
