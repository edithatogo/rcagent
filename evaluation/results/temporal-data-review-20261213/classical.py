"""Execute the frozen MAVEN-ERE positive-candidate development comparison.

This optional script requires the separately pinned scikit-learn environment.
It publishes only aggregate scores, opaque hashes and runtime observations.
The archive and all feature/reference/prediction arrays stay outside git.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import resource
import time
import warnings
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from inspect_archive import annotation_inventory, no_duplicates
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, log_loss
from threadpoolctl import threadpool_limits

CLASSES = ["BEFORE", "BEGINS-ON", "CONTAINS", "ENDS-ON", "OVERLAP", "SIMULTANEOUS"]
ABSTAIN = "ABSTAIN"


def encode(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def save(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(
            json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8") + b"\n"
        )


def load_split(
    archive: Path, split: str, selected_count: int
) -> tuple[list[str], list[str], list[str], list[str], list[dict[str, object]]]:
    features, labels, documents, source_order = [], [], [], []
    ledger = []
    with zipfile.ZipFile(archive) as source, source.open(f"MAVEN_ERE/{split}.jsonl") as stream:
        for ordinal in range(selected_count):
            line = stream.readline(2 * 1024 * 1024 + 1)
            if not line or len(line) > 2 * 1024 * 1024:
                raise ValueError("Missing or oversized selected source row")
            row = json.loads(line, object_pairs_hook=no_duplicates)
            inspection = annotation_inventory(row)
            document_hash = digest(row["id"].encode("utf-8"))
            record = {
                "split": split,
                "ordinal_zero_based": ordinal,
                "document_id_sha256": document_hash,
                "raw_row_sha256": digest(line),
                "title_sha256": digest(row["title"].encode("utf-8")),
                "sentences_sha256": digest(encode(row["sentences"])),
                "raw_candidate_counts": inspection.get("raw_temporal_relation_counts", {}),
                "rejection_reasons": dict(inspection["reasons"]),
            }
            endpoints = {}
            if inspection["eligible_structure"]:
                for event in row["events"]:
                    mention = min(
                        event["mention"],
                        key=lambda item: (
                            item["sent_id"],
                            item["offset"][0],
                            item["offset"][1],
                            item["id"],
                        ),
                    )
                    endpoints[event["id"]] = (
                        "event",
                        mention["trigger_word"],
                        mention["sent_id"],
                        mention["offset"][0],
                        mention["offset"][1],
                    )
                for timex in row["TIMEX"]:
                    endpoints[timex["id"]] = (
                        "time",
                        timex["mention"],
                        timex["sent_id"],
                        timex["offset"][0],
                        timex["offset"][1],
                    )
            candidates = []
            seen = set()
            if inspection["eligible_structure"]:
                for relation in CLASSES:
                    for left_id, right_id in row["temporal_relations"][relation]:
                        if (left_id, right_id) in seen:
                            record["rejection_reasons"][
                                "duplicate_or_conflicting_oriented_pair"
                            ] = (
                                record["rejection_reasons"].get(
                                    "duplicate_or_conflicting_oriented_pair", 0
                                )
                                + 1
                            )
                        seen.add((left_id, right_id))
                        left, right = endpoints[left_id], endpoints[right_id]
                        feature = "\n".join(
                            (
                                f"left_kind: {left[0]}",
                                f"left_trigger: {left[1]}",
                                f"right_kind: {right[0]}",
                                f"right_trigger: {right[1]}",
                                f"left_sentence: {row['sentences'][left[2]]}",
                                f"right_sentence: {row['sentences'][right[2]]}",
                            )
                        )
                        order = "BEFORE" if left[2:4] < right[2:4] else ABSTAIN
                        candidates.append((feature, relation, order))
            record["eligible_candidates"] = 0
            if not record["rejection_reasons"]:
                record["eligible_candidates"] = len(candidates)
                for feature, label, order in candidates:
                    features.append(feature)
                    labels.append(label)
                    documents.append(document_hash)
                    source_order.append(order)
            ledger.append(record)
    return features, labels, documents, source_order, ledger


def metrics(
    reference: list[str], predictions: list[str], probabilities: np.ndarray | None
) -> dict[str, object]:
    covered = [index for index, label in enumerate(predictions) if label != ABSTAIN]
    correct = sum(left == right for left, right in zip(reference, predictions, strict=True))
    result = {
        "reference_count": len(reference),
        "correct": correct,
        "incorrect_or_abstained": len(reference) - correct,
        "covered": len(covered),
        "coverage": len(covered) / len(reference),
        "accuracy_all_candidates": float(accuracy_score(reference, predictions)),
        "accuracy_covered": correct / len(covered) if covered else None,
        "macro_f1_six_labels": float(
            f1_score(reference, predictions, labels=CLASSES, average="macro", zero_division=0)
        ),
        "confusion_rows": CLASSES,
        "confusion_columns": [*CLASSES, ABSTAIN],
        "confusion": confusion_matrix(reference, predictions, labels=[*CLASSES, ABSTAIN]).tolist()[
            : len(CLASSES)
        ],
        "prediction_sha256": digest(encode(predictions)),
    }
    if probabilities is not None:
        if (
            probabilities.shape != (len(reference), len(CLASSES))
            or not np.isfinite(probabilities).all()
            or not np.allclose(probabilities.sum(axis=1), 1.0)
        ):
            raise ValueError("Invalid probability matrix")
        indices = np.asarray([CLASSES.index(value) for value in reference])
        gold = np.eye(len(CLASSES))[indices]
        confidence = probabilities.max(axis=1)
        correct_array = np.asarray(
            [a == b for a, b in zip(reference, predictions, strict=True)], dtype=float
        )
        bins = []
        ece = 0.0
        for index in range(10):
            lower, upper = index / 10, (index + 1) / 10
            selected = (confidence >= lower) & (
                confidence <= upper if index == 9 else confidence < upper
            )
            count = int(selected.sum())
            mean_confidence = float(confidence[selected].mean()) if count else None
            accuracy = float(correct_array[selected].mean()) if count else None
            if count:
                ece += count / len(reference) * abs(mean_confidence - accuracy)
            bins.append(
                {
                    "lower_inclusive": lower,
                    "upper": upper,
                    "upper_inclusive": index == 9,
                    "count": count,
                    "mean_confidence": mean_confidence,
                    "accuracy": accuracy,
                }
            )
        result["probability_columns"] = CLASSES
        result["brier_multiclass_sum_squared"] = float(
            np.mean(np.sum((probabilities - gold) ** 2, axis=1))
        )
        result["log_loss"] = float(log_loss(reference, probabilities, labels=CLASSES))
        result["ece_10_equal_width_bins"] = ece
        result["confidence_bins"] = bins
        result["probability_sha256_float64_native_bytes"] = digest(
            np.asarray(probabilities, dtype=np.float64).tobytes()
        )
    return result


def execute(archive: Path, output: Path, plan: dict[str, object]) -> dict[str, object]:
    versions = {name: importlib.metadata.version(name) for name in plan["runtime_versions"]}
    if versions != plan["runtime_versions"]:
        raise ValueError("Optional runtime versions differ from frozen plan")
    train_x, train_y, _, _, train_ledger = load_split(archive, "train", 128)
    valid_x, valid_y, valid_documents, order, valid_ledger = load_split(archive, "valid", 32)
    for field in ("document_id_sha256", "title_sha256", "sentences_sha256"):
        if {row[field] for row in train_ledger} & {row[field] for row in valid_ledger}:
            raise ValueError("Selected train/validation family identity overlap")
    if set(train_y) != set(CLASSES) or not valid_y:
        raise ValueError("Training class coverage or validation denominator incomplete")
    save(output / "document-ledger.json", train_ledger + valid_ledger)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    model = LogisticRegression(
        solver="lbfgs",
        C=1.0,
        class_weight="balanced",
        max_iter=1000,
        tol=0.0001,
        random_state=0,
        fit_intercept=True,
    )
    start_fit = time.monotonic()
    with threadpool_limits(limits=2), warnings.catch_warnings(record=True) as observed_warnings:
        warnings.simplefilter("always")
        train_matrix = vectorizer.fit_transform(train_x)
        model.fit(train_matrix, train_y)
        fit_elapsed = time.monotonic() - start_fit
        start_predict = time.monotonic()
        valid_matrix = vectorizer.transform(valid_x)
        predictions = model.predict(valid_matrix).tolist()
        probabilities = model.predict_proba(valid_matrix)
        predict_elapsed = time.monotonic() - start_predict
    if model.classes_.tolist() != CLASSES:
        raise ValueError("Unexpected class/probability order")
    train_counts = Counter(train_y)
    majority = min(CLASSES, key=lambda label: (-train_counts[label], label))
    majority_predictions = [majority] * len(valid_y)
    priors = np.asarray([train_counts[label] / len(train_y) for label in CLASSES])
    scores = {
        "tfidf_logistic_balanced": metrics(valid_y, predictions, probabilities),
        "training_majority_prior": metrics(
            valid_y, majority_predictions, np.tile(priors, (len(valid_y), 1))
        ),
        "source_order_before_else_abstain": metrics(valid_y, order, None),
    }
    per_document = []
    for document in dict.fromkeys(valid_documents):
        indices = [index for index, value in enumerate(valid_documents) if value == document]
        correct = {
            arm: sum(values[index] == valid_y[index] for index in indices)
            for arm, values in (
                ("tfidf_logistic_balanced", predictions),
                ("training_majority_prior", majority_predictions),
                ("source_order_before_else_abstain", order),
            )
        }
        per_document.append(
            {
                "document_id_sha256": document,
                "candidate_count": len(indices),
                "correct_counts": correct,
            }
        )
    rng = np.random.default_rng(0)
    paired = {}
    for control in ("training_majority_prior", "source_order_before_else_abstain"):
        differences = np.asarray(
            [
                (row["correct_counts"]["tfidf_logistic_balanced"] - row["correct_counts"][control])
                / row["candidate_count"]
                for row in per_document
            ]
        )
        estimates = np.asarray(
            [
                rng.choice(differences, size=len(differences), replace=True).mean()
                for _ in range(1000)
            ]
        )
        paired[control] = {
            "documents": len(differences),
            "mean_document_accuracy_difference": float(differences.mean()),
            "bootstrap_95_percentile_interval": np.quantile(estimates, [0.025, 0.975]).tolist(),
            "resamples": 1000,
            "rng": "numpy.default_rng(0), one stream in declared control order",
            "independence_limit": "Exact document/title groups, not guaranteed independent topics; development-only interval",
        }
    save(output / "per-document-scores.json", per_document)
    return {
        "schema_version": "maven-ere-classical-results-1.0",
        "runtime_versions": versions,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numerical_thread_limit": 2,
        "selected_train_documents": len(train_ledger),
        "selected_validation_documents": len(valid_ledger),
        "rejected_train_documents": sum(bool(row["rejection_reasons"]) for row in train_ledger),
        "rejected_validation_documents": sum(
            bool(row["rejection_reasons"]) for row in valid_ledger
        ),
        "train_candidates": len(train_y),
        "validation_candidates": len(valid_y),
        "train_class_counts": dict(sorted(train_counts.items())),
        "validation_class_counts": dict(sorted(Counter(valid_y).items())),
        "feature_vocabulary_size": len(vectorizer.vocabulary_),
        "train_sparse_shape": list(train_matrix.shape),
        "train_sparse_nonzero": int(train_matrix.nnz),
        "validation_sparse_nonzero": int(valid_matrix.nnz),
        "training_feature_texts_sha256": digest(encode(train_x)),
        "validation_feature_texts_sha256": digest(encode(valid_x)),
        "training_reference_sha256": digest(encode(train_y)),
        "validation_reference_sha256": digest(encode(valid_y)),
        "vocabulary_sha256": digest(
            encode({key: int(value) for key, value in vectorizer.vocabulary_.items()})
        ),
        "idf_sha256_float64_native_bytes": digest(vectorizer.idf_.tobytes()),
        "coefficients_sha256_float64_native_bytes": digest(model.coef_.tobytes()),
        "intercepts_sha256_float64_native_bytes": digest(model.intercept_.tobytes()),
        "classifier_iterations": model.n_iter_.tolist(),
        "warnings": [
            {"category": row.category.__name__, "message": str(row.message)}
            for row in observed_warnings
        ],
        "fit_including_vectorization_seconds": fit_elapsed,
        "prediction_including_vectorization_seconds": predict_elapsed,
        "process_peak_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "peak_rss_scope": "Whole Python process including imports/data preparation and fit; Linux ru_maxrss, no cold-cache or laptop guarantee",
        "scores": scores,
        "paired_document_analysis": paired,
        "qualification": plan["qualification"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-plan-sha256", required=True)
    parser.add_argument("--expected-script-sha256", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan_bytes = (root / "classical-plan.json").read_bytes()
    script_sha = digest(Path(__file__).read_bytes())
    if digest(plan_bytes) != args.expected_plan_sha256 or script_sha != args.expected_script_sha256:
        raise ValueError("Frozen plan/script identity mismatch")
    plan = json.loads(plan_bytes)
    if digest((root / "inspect_archive.py").read_bytes()) != plan["inspection_script_sha256"]:
        raise ValueError("Inspection dependency changed")
    if digest(args.archive.read_bytes()) != plan["archive_sha256"]:
        raise ValueError("Archive identity mismatch")
    args.output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(UTC).isoformat()
    binding = {
        "started_at_utc": started,
        "plan_sha256": args.expected_plan_sha256,
        "script_sha256": script_sha,
        "archive_sha256": plan["archive_sha256"],
    }
    save(args.output / "start.json", binding)
    try:
        result = execute(args.archive, args.output, plan)
        unchanged = digest(args.archive.read_bytes()) == plan["archive_sha256"]
        if not unchanged:
            raise ValueError("Archive changed during execution")
        result.update(binding)
        result["ended_at_utc"] = datetime.now(UTC).isoformat()
        result["archive_unchanged"] = unchanged
        save(args.output / "summary.json", result)
        print(
            json.dumps(
                {
                    "train_candidates": result["train_candidates"],
                    "validation_candidates": result["validation_candidates"],
                    "scores": {
                        arm: {
                            key: value[key]
                            for key in (
                                "accuracy_all_candidates",
                                "macro_f1_six_labels",
                                "coverage",
                            )
                        }
                        for arm, value in result["scores"].items()
                    },
                    "fit_seconds": result["fit_including_vectorization_seconds"],
                    "peak_rss_kib": result["process_peak_rss_kib_linux"],
                },
                indent=2,
            )
        )
    except Exception as error:
        save(
            args.output / "failure.json",
            {
                **binding,
                "ended_at_utc": datetime.now(UTC).isoformat(),
                "error_type": type(error).__name__,
                "error": str(error),
            },
        )
        raise


if __name__ == "__main__":
    main()
