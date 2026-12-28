"""Independent numerical and missingness controls for generic decision scoring."""

from __future__ import annotations

import copy
import math
import unittest

import pytest

from tools.decision_benchmark import (
    apply_temperature,
    fit_temperature,
    multilabel_brier,
    ordinal_rps,
    paired_family_difference,
    score_decisions,
)
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, object_rows, require_object


def identity() -> JsonObject:
    return {
        "task_sha256": fingerprint("synthetic-task"),
        "model_revision": "1" * 40,
        "runtime_sha256": fingerprint("runtime"),
        "precision": "fp32",
        "rubric_sha256": fingerprint("rubric"),
        "candidate_procedure_sha256": fingerprint("labels-no-yes"),
        "population_sha256": fingerprint("invented-software-cases"),
    }


def manifest(count: int = 1, partition: str = "test") -> JsonObject:
    return {
        "identity": identity(),
        "labels": ["no", "yes"],
        "reference_origin": "authored_synthetic",
        "references": [
            {
                "case_id": f"case-{index}",
                "family_id": f"family-{index}",
                "partition": partition,
                "source_sha256": fingerprint(["source", index]),
                "view_sha256": fingerprint(["permitted-view", index]),
                "expected_id": "yes",
            }
            for index in range(count)
        ],
    }


def observations(source: JsonObject, probability: float = 0.8) -> JsonObject:
    return {
        "identity": copy.deepcopy(source["identity"]),
        "records": [
            {
                "case_id": row["case_id"],
                "source_sha256": row["source_sha256"],
                "view_sha256": row["view_sha256"],
                "status": "response",
                "probabilities": {"no": 1 - probability, "yes": probability},
                "selected_id": "yes" if probability >= 0.5 else "no",
            }
            for row in object_rows(source["references"])
        ],
    }


class DecisionBenchmarkTests(unittest.TestCase):
    def test_binary_numerical_controls_and_scaling(self) -> None:
        source = manifest()
        result = score_decisions(source, observations(source), binary_positive="yes")
        assert math.isclose(float(str(result["mean_brier"])), 0.08, rel_tol=0.0, abs_tol=1e-14)
        assert math.isclose(float(str(result["binary_brier"])), 0.04, rel_tol=0.0, abs_tol=1e-14)
        assert math.isclose(float(str(result["ece"])), 0.2, rel_tol=0.0, abs_tol=1e-14)
        assert (result["brier_scaling"]) == ("sum_over_classes")
        assert (result["probability_cases"]) == (1)
        assert (result["conditional_accuracy"]) == (1.0)
        assert (result["qualification_status"]) == ("unqualified")

    def test_multiclass_control_keeps_labels_in_declared_order(self) -> None:
        source = manifest()
        source["labels"] = ["a", "b", "c"]
        object_rows(source["references"])[0]["expected_id"] = "b"
        ledger = observations(source)
        record = object_rows(ledger["records"])[0]
        record["probabilities"] = {"c": 0.1, "b": 0.3, "a": 0.6}
        record["selected_id"] = "a"
        result = score_decisions(source, ledger)
        assert math.isclose(float(str(result["mean_brier"])), 0.86, rel_tol=0.0, abs_tol=1e-14)
        assert (result["conditional_accuracy"]) == (0.0)
        assert (result["binary_brier"]) is None

    def test_every_status_stays_in_attempt_denominator(self) -> None:
        source = manifest(6)
        ledger = observations(source)
        rows = object_rows(ledger["records"])
        statuses = ["abstain", "error", "unavailable", "invalid", "prediction"]
        for row, status in zip(rows[1:], statuses, strict=True):
            row.update(status=status, probabilities=None, selected_id=None)
        rows[-1]["selected_id"] = "no"
        result = score_decisions(source, ledger)
        assert (result["planned_cases"]) == (6)
        assert (result["answered_cases"]) == (2)
        assert (result["probability_cases"]) == (1)
        assert math.isclose(float(str(result["coverage"])), 2 / 6, rel_tol=0.0, abs_tol=1e-14)
        assert (result["conditional_accuracy"]) == (0.5)
        assert (result["status_counts"]) == (
            {
                "response": 1,
                "prediction": 1,
                "abstain": 1,
                "error": 1,
                "unavailable": 1,
                "invalid": 1,
            }
        )

    def test_hard_labels_do_not_become_probabilities(self) -> None:
        source = manifest()
        ledger = observations(source)
        object_rows(ledger["records"])[0].update(status="prediction", probabilities=None)
        result = score_decisions(source, ledger)
        assert (result["conditional_accuracy"]) == (1.0)
        assert (result["probability_coverage"]) == (0.0)
        assert (result["mean_brier"]) is None
        assert (result["ece"]) is None

    def test_invalid_probability_responses_are_retained(self) -> None:
        values: list[object] = [
            {"no": 0.2},
            {"no": 0.4, "yes": 0.8},
            {"no": False, "yes": 1},
            {"no": 0.0, "yes": math.nan},
            {"no": -0.2, "yes": 1.2},
            {"no": 10**1000, "yes": 0},
        ]
        for probabilities in values:
            with self.subTest(probabilities=probabilities):
                source = manifest()
                ledger = observations(source)
                object_rows(ledger["records"])[0]["probabilities"] = probabilities
                result = score_decisions(source, ledger)
                assert (require_object(result["status_counts"], context="counts")["invalid"]) == (1)
                assert (result["planned_cases"]) == (1)
                assert (result["mean_brier"]) is None

    def test_inconsistent_selected_class_and_unknown_status_are_invalid(self) -> None:
        source = manifest()
        for field, value in (("selected_id", "no"), ("status", "imaginary")):
            ledger = observations(source)
            object_rows(ledger["records"])[0][field] = value
            assert (score_decisions(source, ledger)["answered_cases"]) == (0)

    def test_empty_and_all_abstain_have_undefined_conditional_scores(self) -> None:
        for count in (0, 2):
            source = manifest(count)
            ledger = observations(source)
            for row in object_rows(ledger["records"]):
                row.update(status="abstain", probabilities=None, selected_id=None)
            result = score_decisions(source, ledger)
            assert (result["conditional_accuracy"]) is None
            assert (result["mean_brier"]) is None
            assert (result["ece"]) is None
            assert (result["planned_cases"]) == (count)

    def test_missing_duplicate_and_reordered_attempts_are_rejected(self) -> None:
        source = manifest(2)
        original = observations(source)
        records = object_rows(original["records"])
        for changed in (records[:1], list(reversed(records)), [records[0], records[0]]):
            ledger = copy.deepcopy(original)
            ledger["records"] = changed
            with pytest.raises(ValueError, match="attempt ledger"):
                score_decisions(source, ledger)

    def test_source_view_and_identity_mismatch_are_rejected(self) -> None:
        source = manifest()
        for field in ("source_sha256", "view_sha256"):
            ledger = observations(source)
            object_rows(ledger["records"])[0][field] = fingerprint("other")
            with pytest.raises(ValueError, match="source/view binding"):
                score_decisions(source, ledger)
        ledger = observations(source)
        require_object(ledger["identity"], context="identity")["precision"] = "int8"
        with pytest.raises(ValueError, match="identity mismatch"):
            score_decisions(source, ledger)

    def test_family_and_source_leakage_are_rejected(self) -> None:
        for field in ("family_id", "source_sha256", "view_sha256"):
            source = manifest(2)
            rows = object_rows(source["references"])
            rows[1][field] = rows[0][field]
            rows[1]["partition"] = "calibration"
            with pytest.raises(ValueError, match=r"leakage|family binding"):
                score_decisions(source, observations(source))

    def test_shared_source_cannot_create_new_independent_family(self) -> None:
        source = manifest(2)
        rows = object_rows(source["references"])
        rows[1]["source_sha256"] = rows[0]["source_sha256"]
        with pytest.raises(ValueError, match="family binding"):
            score_decisions(source, observations(source))

    def test_scoring_cannot_pool_train_calibration_and_test_partitions(self) -> None:
        source = manifest(2)
        object_rows(source["references"])[1]["partition"] = "calibration"
        ledger = observations(source)
        with pytest.raises(ValueError, match="single partition"):
            score_decisions(source, ledger)
        with pytest.raises(ValueError, match="single partition"):
            paired_family_difference(source, ledger, ledger)

    def test_unknown_reference_duplicate_label_and_invalid_bins_rejected(self) -> None:
        source = manifest()
        source["labels"] = ["yes", "yes"]
        with pytest.raises(ValueError, match="labels"):
            score_decisions(source, observations(source))
        source = manifest()
        object_rows(source["references"])[0]["expected_id"] = "unknown"
        with pytest.raises(ValueError, match="reference label"):
            score_decisions(source, observations(source))
        source = manifest()
        for bins in ((0.1, 1.0), (0.0, 0.5, 0.5, 1.0), (0.0, math.nan, 1.0)):
            with pytest.raises(ValueError, match="bins"):
                score_decisions(source, observations(source), bins=bins)

    def test_log_loss_keeps_zero_target_probability_explicit(self) -> None:
        source = manifest()
        result = score_decisions(source, observations(source, 0.0))
        assert (result["zero_probability_targets"]) == (1)
        assert (result["log_loss_status"]) == ("infinite")
        assert (result["mean_log_loss"]) is None

    def test_probability_and_label_symmetry_controls(self) -> None:
        for probability in (0.0, 0.1, 0.5, 0.9, 1.0):
            for label in ("no", "yes"):
                source = manifest()
                object_rows(source["references"])[0]["expected_id"] = label
                ledger = observations(source, probability)
                original = score_decisions(source, ledger, binary_positive="yes")
                source["labels"] = ["yes", "no"]
                permuted = score_decisions(source, ledger, binary_positive="no")
                assert math.isclose(
                    float(str(original["mean_brier"])),
                    2 * (probability - float(label == "yes")) ** 2,
                    rel_tol=0.0,
                    abs_tol=1e-14,
                )
                for metric in ("mean_brier", "binary_brier", "ece", "conditional_accuracy"):
                    assert math.isclose(
                        float(str(original[metric])),
                        float(str(permuted[metric])),
                        rel_tol=0.0,
                        abs_tol=1e-14,
                    )

    def test_ece_bin_boundary_and_nonresponse_payload_are_explicit(self) -> None:
        source = manifest()
        ledger = observations(source, 0.5)
        bins = object_rows(score_decisions(source, ledger)["reliability_bins"])
        assert ([row["count"] for row in bins]) == ([0, 1])
        object_rows(ledger["records"])[0]["status"] = "abstain"
        result = score_decisions(source, ledger)
        assert (require_object(result["status_counts"], context="counts")["invalid"]) == (1)

    def test_temperature_is_selected_only_on_calibration_partition(self) -> None:
        source = manifest(3, "calibration")
        fit = fit_temperature(source, observations(source, 0.7))
        assert (fit["status"]) == ("fitted_synthetic_only")
        assert (fit["temperature"]) == (0.5)
        assert (fit["fitted_cases"]) == (3)
        assert (fit["fitted_families"]) == (3)
        adjusted = apply_temperature(fit, identity(), ["no", "yes"], {"no": 0.3, "yes": 0.7})
        assert math.isclose(adjusted["yes"], 0.49 / 0.58, rel_tol=0.0, abs_tol=1e-14)
        source = manifest(1, "test")
        with pytest.raises(ValueError, match="calibration partition"):
            fit_temperature(source, observations(source))

    def test_calibration_identity_and_class_order_cannot_drift(self) -> None:
        source = manifest(2, "calibration")
        fitted = fit_temperature(source, observations(source))
        changed = identity()
        changed["model_revision"] = "2" * 40
        with pytest.raises(ValueError, match="calibration binding"):
            apply_temperature(fitted, changed, ["no", "yes"], {"no": 0.2, "yes": 0.8})
        with pytest.raises(ValueError, match="calibration binding"):
            apply_temperature(fitted, identity(), ["yes", "no"], {"no": 0.2, "yes": 0.8})
        changed_fit = copy.deepcopy(fitted)
        changed_fit["temperature"] = 2.0
        with pytest.raises(ValueError, match="calibration binding"):
            apply_temperature(changed_fit, identity(), ["no", "yes"], {"no": 0.2, "yes": 0.8})

    def test_no_probability_data_cannot_fit_calibration(self) -> None:
        source = manifest(2, "calibration")
        ledger = observations(source)
        for row in object_rows(ledger["records"]):
            row.update(status="unavailable", probabilities=None, selected_id=None)
        fitted = fit_temperature(source, ledger)
        assert (fitted["status"]) == ("insufficient_probability_data")
        assert (fitted["temperature"]) is None
        with pytest.raises(ValueError, match="calibration binding"):
            apply_temperature(fitted, identity(), ["no", "yes"], {"no": 0.2, "yes": 0.8})

    def test_calibration_grid_is_bounded_and_includes_identity(self) -> None:
        source = manifest(2, "calibration")
        ledger = observations(source)
        for temperatures in ((0.5, 2.0), (1.0, 1.0), (0.0, 1.0), (1.0, math.inf)):
            with pytest.raises(ValueError, match="temperature grid"):
                fit_temperature(source, ledger, temperatures=temperatures)

    def test_complete_family_pairs_and_missing_denominators(self) -> None:
        source = manifest(3)
        refs = object_rows(source["references"])
        refs[1]["family_id"] = refs[0]["family_id"]
        first = observations(source, 0.8)
        second = observations(source, 0.2)
        require_object(second["identity"], context="identity")["model_revision"] = "2" * 40
        object_rows(second["records"])[1].update(
            status="error", probabilities=None, selected_id=None
        )
        result = paired_family_difference(source, first, second)
        assert (result["planned_families"]) == (2)
        assert (result["complete_families"]) == (1)
        assert (result["incomplete_families"]) == (1)
        assert (result["paired_cases"]) == (2)
        assert (result["mean_family_error_difference_first_minus_second"]) == (-1.0)
        assert (result["uncertainty_interval"]) is None
        require_object(second["identity"], context="identity")["rubric_sha256"] = fingerprint(
            "other"
        )
        with pytest.raises(ValueError, match="comparison task binding"):
            paired_family_difference(source, first, second)

    def test_inputs_are_not_modified(self) -> None:
        source = manifest(2, "calibration")
        ledger = observations(source)
        before = copy.deepcopy((source, ledger))
        score_decisions(source, ledger)
        fit_temperature(source, ledger)
        paired_family_difference(source, ledger, ledger)
        assert ((source, ledger)) == (before)

    def test_ordinal_rps_numerical_controls_and_validation(self) -> None:
        labels = ["low", "medium", "high"]
        # Perfect prediction -> 0.0
        assert math.isclose(
            ordinal_rps(labels, {"low": 0.0, "medium": 0.0, "high": 1.0}, "high"),
            0.0,
            rel_tol=0.0,
            abs_tol=1e-14,
        )
        # Maximal tail error -> 1.0
        assert math.isclose(
            ordinal_rps(labels, {"low": 1.0, "medium": 0.0, "high": 0.0}, "high"),
            1.0,
            rel_tol=0.0,
            abs_tol=1e-14,
        )
        # Ordered intermediate error is strictly less than tail error
        # pred CDF: [0.2, 0.7, 1.0]; true CDF for "high": [0, 0, 1]
        # RPS = (0.2^2 + 0.7^2) / 2 = (0.04 + 0.49) / 2 = 0.265
        assert math.isclose(
            ordinal_rps(labels, {"low": 0.2, "medium": 0.5, "high": 0.3}, "high"),
            0.265,
            rel_tol=0.0,
            abs_tol=1e-14,
        )
        with pytest.raises(ValueError, match="unknown reference label"):
            ordinal_rps(labels, {"low": 0.2, "medium": 0.5, "high": 0.3}, "critical")
        with pytest.raises(ValueError, match="probabilities do not sum to one"):
            ordinal_rps(labels, {"low": 0.5, "medium": 0.5, "high": 0.5}, "high")

    def test_multilabel_brier_numerical_controls_and_validation(self) -> None:
        labels = ["harm", "delay", "escalation"]
        # Mean squared error across 3 independent binary labels:
        # harm: (0.8 - 1)^2 = 0.04
        # delay: (0.2 - 0)^2 = 0.04
        # escalation: (0.5 - 1)^2 = 0.25
        # mean = 0.33 / 3 = 0.11
        assert math.isclose(
            multilabel_brier(
                labels,
                {"harm": 0.8, "delay": 0.2, "escalation": 0.5},
                {"harm", "escalation"},
            ),
            0.11,
            rel_tol=0.0,
            abs_tol=1e-14,
        )
        # Empty expected set is valid (all negative)
        assert math.isclose(
            multilabel_brier(labels, {"harm": 0.0, "delay": 0.0, "escalation": 0.0}, set()),
            0.0,
            rel_tol=0.0,
            abs_tol=1e-14,
        )
        with pytest.raises(ValueError, match="unknown reference label"):
            multilabel_brier(
                labels, {"harm": 0.8, "delay": 0.2, "escalation": 0.5}, {"unknown"}
            )
        with pytest.raises(ValueError, match="probability labels mismatch"):
            multilabel_brier(labels, {"harm": 0.8, "delay": 0.2}, {"harm"})
        with pytest.raises(ValueError, match="invalid probability"):
            multilabel_brier(
                labels, {"harm": 1.2, "delay": 0.2, "escalation": 0.5}, {"harm"}
            )


if __name__ == "__main__":
    unittest.main()
