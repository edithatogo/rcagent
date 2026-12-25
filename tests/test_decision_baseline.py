"""Engineering controls for the existing benchmark CLI decision-baseline bridge."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import re
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pytest

from tools import benchmark_harness
from tools.decision_baseline import FIXTURE, explicit_fact_baseline, run_baseline
from tools.json_shapes import JsonObject, object_rows, require_object


class TestDecisionBaseline:
    def fixture(self) -> JsonObject:
        value: object = json.loads(FIXTURE.read_text(encoding="utf-8"))
        return require_object(value, context="test reference fixture")

    def run_changed(self, fixture: JsonObject) -> JsonObject:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "references.json"
            path.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
            return run_baseline(path)

    def test_authored_reference_run_retains_unanswered_case_and_no_probabilities(self) -> None:
        report = run_baseline()
        manifest = require_object(report["reference_manifest"], context="manifest")
        ledger = require_object(report["observations"], context="observations")
        records = object_rows(ledger["records"])
        assert [row["selected_id"] for row in records] == [
            "ready",
            "ready",
            "insufficient",
            "insufficient",
            "insufficient",
            "review",
            "review",
            "review",
            "review",
            "insufficient",
            "insufficient",
            None,
        ]
        assert all(row["probabilities"] is None for row in records)
        assert records[-1]["status"] == "abstain"
        metrics = require_object(report["metrics"], context="metrics")
        assert metrics["planned_cases"] == 12
        assert metrics["planned_families"] == 9
        assert metrics["answered_cases"] == 11
        assert metrics["probability_cases"] == 0
        assert metrics["coverage"] == 11 / 12
        assert metrics["success_rate_all_planned"] == 11 / 12
        assert metrics["conditional_accuracy"] == 1.0
        assert metrics["partition"] == "train"
        for metric in ("mean_brier", "binary_brier", "mean_log_loss", "ece"):
            assert metrics[metric] is None
        assert metrics["qualification_status"] == "unqualified"
        assert report["model_inference_executed"] is False
        assert report["authorises_action"] is False
        sources = object_rows(self.fixture()["cases"])
        for source, reference, observation in zip(
            sources, object_rows(manifest["references"]), records, strict=True
        ):
            source_text = source["source_text"]
            assert isinstance(source_text, str)
            digest = "sha256:" + hashlib.sha256(source_text.encode("utf-8")).hexdigest()
            assert reference["source_sha256"] == digest
            assert reference["view_sha256"] == digest
            assert observation["view_sha256"] == digest

    def test_reference_labels_do_not_enter_the_baseline(self) -> None:
        original = run_baseline()
        changed = self.fixture()
        object_rows(changed["cases"])[0]["expected_id"] = "review"
        changed_report = self.run_changed(changed)
        original_records = require_object(original["observations"], context="original")["records"]
        changed_records = require_object(changed_report["observations"], context="changed")[
            "records"
        ]
        assert changed_records == original_records
        metrics = require_object(changed_report["metrics"], context="metrics")
        assert metrics["conditional_accuracy"] == 10 / 11
        assert changed_report["reference_file_sha256"] != original["reference_file_sha256"]

    def test_changed_source_bytes_require_a_new_source_digest(self) -> None:
        changed = self.fixture()
        first = object_rows(changed["cases"])[0]
        first["source_text"] = str(first["source_text"]) + "\n"
        with pytest.raises(ValueError, match=r"^baseline\.source_digest_mismatch$"):
            self.run_changed(changed)

    def test_non_synthetic_input_is_not_admitted(self) -> None:
        changed = self.fixture()
        changed["data_class"] = "clinical"
        with pytest.raises(ValueError, match=r"^baseline\.reference_contract$"):
            self.run_changed(changed)

    def test_malformed_reference_rows_are_rejected_without_silent_omission(self) -> None:
        empty_cases: list[object] = []
        empty_case: JsonObject = {}
        malformed: tuple[tuple[object, str], ...] = (
            (empty_cases, "baseline.reference_cases"),
            ([None], "baseline reference case must be a string-keyed object"),
            ([empty_case], "baseline.reference_case_fields"),
        )
        for replacement, message in malformed:
            changed = self.fixture()
            changed["cases"] = replacement
            with pytest.raises(ValueError, match=re.escape(message)):
                self.run_changed(changed)
        changed = self.fixture()
        object_rows(changed["cases"])[0]["source_text"] = 12
        with pytest.raises(ValueError, match=r"^baseline\.source_text$"):
            self.run_changed(changed)

    def test_family_split_leakage_is_rejected_by_existing_metrics(self) -> None:
        changed = self.fixture()
        object_rows(changed["cases"])[1]["partition"] = "calibration"
        with pytest.raises(ValueError, match="case-family split leakage"):
            self.run_changed(changed)

    def test_unknown_and_contradictory_observations_are_not_false(self) -> None:
        for source, expected in (
            ("hazard: present\n", "review"),
            ("hazard: absent\nhazard: present\n", "review"),
            ("hazard: present\nhazard: unknown\n", "review"),
            ("hazard: unknown\n", "insufficient"),
            ("", "insufficient"),
            ("hazard: perhaps\n", None),
            ("unrecognised: present\n", None),
            ("a natural-language record", None),
        ):
            assert explicit_fact_baseline(source) == expected

    def test_runner_does_not_mutate_reference_source(self) -> None:
        before = FIXTURE.read_bytes()
        document = self.fixture()
        snapshot = copy.deepcopy(document)
        self.run_changed(document)
        assert document == snapshot
        assert FIXTURE.read_bytes() == before

    def test_existing_cli_exposes_the_separate_decision_baseline(self) -> None:
        output = io.StringIO()
        with (
            patch("sys.argv", ["benchmark_harness", "decision-baseline"]),
            patch("tools.benchmark_harness.load_registry", return_value={}),
            redirect_stdout(output),
        ):
            assert benchmark_harness.main() == 0
        value: object = json.loads(output.getvalue())
        report = require_object(value, context="CLI report")
        assert report["schema_version"] == "decision-baseline/0.1"
        assert require_object(report["metrics"], context="metrics")["planned_cases"] == 12
