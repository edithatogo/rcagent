"""Reanalyse exact frozen outputs without fitting or loading any model.

Run from the repository root with PYTHONPATH=. and a new --output directory.
The plan is deliberately post-hoc: all original results were already visible.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from collections import Counter
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path
from time import perf_counter

from tools.timeline_analysis import (
    analyse_cognitive_autopsy,
    analyse_timeline_attempts,
    paired_family_summary,
    summarise_resources,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_inputs(root, plan):
    inputs = {}
    for name, item in sorted(plan["inputs"].items()):
        relative = Path(item["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("invalid frozen input path")
        raw = (root / relative).read_bytes()
        if len(raw) != item["bytes"] or digest(raw) != item["sha256"]:
            raise ValueError("frozen input mismatch: " + name)
        if item["format"] == "json":
            inputs[name] = json.loads(raw)
    return inputs


def process_measurement(identity, summary):
    return {
        "measurement_id": identity,
        "scope": "process",
        "status": summary["status"],
        "wall_seconds": summary.get("total_seconds", summary.get("elapsed_seconds")),
        "peak_rss_bytes": summary.get("process_peak_rss_bytes"),
        "generated_tokens": None,
    }


def case_measurement(row, seconds_field):
    return {
        "measurement_id": row["case_id"],
        "scope": "case",
        "status": row["status"],
        "wall_seconds": row.get(seconds_field),
        # Worker RSS is cumulative process high-water, not memory attributable
        # to a single case. It is reported only in the process collection.
        "peak_rss_bytes": None,
        "generated_tokens": row.get("generated_tokens"),
    }


def resources(inputs):
    result = {}
    for name, method in inputs["learning_observed"]["methods"].items():
        result[name] = {
            "process": summarise_resources([process_measurement(name, method["worker_summary"])]),
            "cases": summarise_resources(
                [case_measurement(row, "prediction_seconds") for row in method["worker_cases"]]
            ),
        }
    for name, source, batch_key, case_key in (
        ("clock_generator_initial", "clock_initial", "generator_batches", "generator_case_ledger"),
        (
            "clock_generator_repaired",
            "clock_observed",
            "generator_batches",
            "generator_case_ledger",
        ),
        ("oracle_neural", "neural_execution", "batch_ledger", "case_ledger"),
    ):
        observed = inputs[source]
        result[name] = {
            "process": summarise_resources(
                [
                    process_measurement(str(row["batch"]), row["summary"])
                    for row in observed[batch_key]
                ]
            ),
            "cases": summarise_resources(
                [case_measurement(row, "generation_seconds") for row in observed[case_key]]
            ),
        }
    maven = inputs["maven_summary"]
    result["maven_classical"] = {
        "process_peak_rss_bytes": maven["process_peak_rss_kib_linux"] * 1024,
        "fit_including_vectorization_seconds": maven["fit_including_vectorization_seconds"],
        "prediction_including_vectorization_seconds": maven[
            "prediction_including_vectorization_seconds"
        ],
        "scope": maven["peak_rss_scope"],
    }
    return result


def maven_analysis(inputs, settings):
    summary = inputs["maven_summary"]
    documents = inputs["maven_document_scores"]
    ledger = inputs["maven_document_ledger"]
    validation = [row for row in ledger if row["split"] == "valid"]
    training = [row for row in ledger if row["split"] == "train"]
    fields = ("document_id_sha256", "raw_row_sha256", "title_sha256", "sentences_sha256")
    cross_split = {
        field: len({row[field] for row in training} & {row[field] for row in validation})
        for field in fields
    }
    within_validation = {
        field: len(validation) - len({row[field] for row in validation}) for field in fields
    }
    if any(cross_split.values()) or any(within_validation.values()):
        raise ValueError("MAVEN selected document grouping requires further reconciliation")
    by_id = {row["document_id_sha256"]: row for row in validation}
    if len(documents) != len(by_id) or {row["document_id_sha256"] for row in documents} != set(
        by_id
    ):
        raise ValueError("incomplete MAVEN document score ledger")
    for row in documents:
        if row["candidate_count"] != by_id[row["document_id_sha256"]]["eligible_candidates"]:
            raise ValueError("MAVEN candidate denominator mismatch")
    arms = sorted(summary["scores"])
    for arm in arms:
        if (
            sum(row["correct_counts"][arm] for row in documents)
            != summary["scores"][arm]["correct"]
        ):
            raise ValueError("MAVEN correct-count reconciliation failed")
    pairs = []
    for left, right in combinations(arms, 2):
        differences = [
            {
                "case_id": row["document_id_sha256"],
                "root_family_id": row["document_id_sha256"],
                "difference": (row["correct_counts"][right] - row["correct_counts"][left])
                / row["candidate_count"],
            }
            for row in documents
        ]
        pairs.append(
            {
                "left_arm": left,
                "right_arm": right,
                "direction": "right_minus_left",
                **paired_family_summary(differences, **settings),
            }
        )
    return {
        "scope": "Gold endpoint/span/orientation supplied, positive relation typing; no event or pair discovery.",
        "training_documents": len(training),
        "validation_documents": len(validation),
        "validation_candidates": sum(row["candidate_count"] for row in documents),
        "scores_retained_unchanged": summary["scores"],
        "original_paired_analysis_retained_unchanged": summary["paired_document_analysis"],
        "new_post_hoc_paired_analysis": pairs,
        "cross_split_exact_shared_identifiers": cross_split,
        "within_validation_exact_shared_identifiers": within_validation,
        "cluster_definition": "Exact document unit after selected title/text/ID separation; shared topics, paraphrases and pretrained contamination are unmeasured.",
        "calibration_scope": "Original descriptive Brier, log loss and ECE only; no risk threshold selected or clinically calibrated.",
    }


def document_analysis(inputs, settings):
    original = inputs["document_evaluation"]
    rows = original["observations"]
    arms = sorted(original["summaries"])
    cases = sorted({row["case_id"] for row in rows})
    by_key = {(row["arm"], row["case_id"]): row for row in rows}
    if len(rows) != len(by_key) or set(by_key) != {(arm, case) for arm in arms for case in cases}:
        raise ValueError("incomplete document condition ledger")
    pairs = []
    for left, right in combinations(arms, 2):
        differences = []
        for case in cases:
            first, second = by_key[left, case], by_key[right, case]
            if first["expected"] != second["expected"]:
                raise ValueError("unmatched document reference")
            known = sum(value is not None for value in first["expected"].values())
            counts = [Counter(row["slot_classifications"].values()) for row in (first, second)]
            differences.append(
                {
                    "case_id": case,
                    "root_family_id": "one-authored-document-style",
                    "difference": (counts[1]["known_correct"] - counts[0]["known_correct"]) / known
                    if known
                    else None,
                }
            )
        pairs.append(
            {
                "left_arm": left,
                "right_arm": right,
                "direction": "right_minus_left",
                **paired_family_summary(differences, **settings),
            }
        )
    return {
        "scope": "Retained Track19 page-to-parser development ablation; original/native/Docling inputs, same downstream parser.",
        "cases": len(cases),
        "condition_rows": len(rows),
        "authored_style_families": original["authored_style_families"],
        "summaries_retained_unchanged": original["summaries"],
        "paired_differences": pairs,
        "family_interval_95": None,
        "interval_unavailable_reason": "fewer_than_two_declared_families",
        "new_document_or_parser_execution": False,
        "limitations": original["limitations"],
    }


def build_report(inputs, plan):
    settings = plan["resampling"]
    clock = analyse_timeline_attempts(
        inputs["clock_manifest"],
        inputs["clock_observed"]["attempt_ledger"],
        expected_fingerprint=inputs["clock_protocol"]["extended_manifest_fingerprint"],
        **settings,
    )
    authored = analyse_cognitive_autopsy(
        inputs["cognitive_manifest"],
        inputs["authored_observations"],
        expected_fingerprint=inputs["authored_protocol"]["manifest_fingerprint"],
        **settings,
    )
    neural = analyse_cognitive_autopsy(
        inputs["cognitive_manifest"],
        inputs["neural_observations"],
        expected_fingerprint=inputs["neural_protocol"]["manifest_fingerprint"],
        **settings,
    )
    for result, original in (
        (clock, inputs["clock_observed"]["comparison"]),
        (authored, inputs["authored_evaluation"]),
        (neural, inputs["neural_evaluation"]),
    ):
        if result["comparison_fingerprint"] != original["receipt_fingerprint"]:
            raise ValueError("original comparison replay differs")
    return {
        "schema_version": "timeline-frozen-reanalysis-1.0",
        "analysis_kind": "post_hoc_visible_development",
        "new_model_calls": 0,
        "new_statistical_fits": 0,
        "clinical_qualification": "none",
        "clock_extraction": clock,
        "authored_oracle_reasoning": authored,
        "authored_prediction_provenance": "Injected authored observations, not a learned-model experiment.",
        "observed_neural_oracle_reasoning": neural,
        "gold_endpoint_relation_typing": maven_analysis(inputs, settings),
        "document_ingestion": document_analysis(inputs, settings),
        "resources": resources(inputs),
        "whole_system_clinical_reconstruction": None,
        "frontier_model_substitution": None,
        "unavailable_reasons": {
            "whole_system_clinical_reconstruction": "No admitted clinical multi-source timeline references and independently adjudicated case outcomes.",
            "frontier_model_substitution": "No approved no-cost endpoint and pinned configuration supplied; existing frontier handoff remains open.",
            "material_errors_and_correction_burden": "No independently adjudicated material-error labels or observed reviewer time.",
            "retraction": "No explicit retracted-source contract in the consumed D2/D3 interface; source-version revision tests do not qualify source retraction.",
        },
        "pooling": "None: oracle reasoning, supplied-slot extraction, gold-endpoint relation typing and page-ingestion ablation have different estimands.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists")
    start = datetime.now(UTC).isoformat()
    timer = perf_counter()
    raw_plan = (HERE / "analysis-plan.json").read_bytes()
    plan = json.loads(raw_plan)
    inputs = verify_inputs(args.input_root, plan)
    report = build_report(inputs, plan)
    report_raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    receipt = {
        "schema_version": "timeline-reanalysis-receipt-1.0",
        "status": "completed",
        "started_at_utc": start,
        "ended_at_utc": datetime.now(UTC).isoformat(),
        "analysis_elapsed_seconds": perf_counter() - timer,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "plan_sha256": digest(raw_plan),
        "recipe_sha256": digest(Path(__file__).read_bytes()),
        "report_sha256": digest(report_raw),
        "inputs": plan["inputs"],
        "original_comparison_replays_match": True,
        "new_model_calls": 0,
        "new_statistical_fits": 0,
        "scope": "Reproduction of scoring and post-hoc analysis; historical execution authenticity is carried by the original receipts, not independently re-established here.",
    }
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "comparison.json").write_bytes(report_raw)
    (args.output / "receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {"status": "completed", "report_sha256": receipt["report_sha256"], "new_model_calls": 0}
        )
    )


if __name__ == "__main__":
    main()
