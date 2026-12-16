"""DM03 native v1: offline specialist trials with no runtime-route admission."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

from models_lang_decisions import contract as shared

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "conductor/tracks/decision-models_20261116/dm03-native-v1/protocol.json"
FIXTURE = "evaluation/decision-models/native-v1/fixture.json"
FROZEN = "conductor/tracks/decision-models_20261116/dm03-native-v1/frozen-inputs.json"
ADAPTER = "tools/native_decision_trial.py"
FROZEN_FILES = (PROTOCOL, FIXTURE, ADAPTER, "pyproject.toml", "uv.lock")
QUESTIONS = ("source_complete", "advisory_route", "taxonomy", "qa_completeness")
ORDINAL_LEVEL_IDS = ("none", "partial", "complete")


def _object(value: object) -> dict[str, object]:
    return shared.as_object(value)


def _rows(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise ValueError("expected_array")
    return [_object(item) for item in cast("list[object]", value)]


def _number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected_number")
    return float(value)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(root: Path, relative: str) -> dict[str, object]:
    return shared.decode_object((root / relative).read_bytes())


def _verify_freeze(root: Path) -> None:
    frozen = _read(root, FROZEN)
    files = _object(frozen["files"])
    if set(files) != set(FROZEN_FILES):
        raise ValueError("frozen_file_inventory_mismatch")
    for relative in FROZEN_FILES:
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError("frozen_input_not_regular")
        if _digest(path.read_bytes()) != files[relative]:
            raise ValueError("frozen_input_changed")
    if _digest(Path(__file__).read_bytes()) != files[ADAPTER]:
        raise ValueError("installed_adapter_mismatch")
    # Only the two reviewed Git checkout artifacts are accepted; do not normalise
    # source text or any frozen protocol, fixture, bundle or request bytes.
    shared_contract_hashes = (
        frozen["shared_contract_sha256"],
        frozen["shared_contract_crlf_sha256"],
    )
    if _digest(Path(shared.__file__).read_bytes()) not in shared_contract_hashes:
        raise ValueError("installed_shared_contract_mismatch")


def load_fixture(root: Path = ROOT) -> dict[str, object]:
    """Read frozen synthetic engineering cases without model execution."""
    _verify_freeze(root)
    return _read(root, FIXTURE)


def build_bundle(candidate_id: str, root: Path = ROOT) -> dict[str, object]:
    """Export ordered native requests, excluding all reference labels."""
    fixture = load_fixture(root)
    protocol = _read(root, PROTOCOL)
    candidates = _rows(protocol["candidates"])
    candidate = next((row for row in candidates if row["candidate_id"] == candidate_id), None)
    if candidate is None:
        raise ValueError("candidate_not_in_frozen_protocol")
    requests: list[dict[str, object]] = []
    for case in _rows(fixture["cases"]):
        request: dict[str, object] = {
            "model": candidate_id,
            "state": case["state"],
            "questions": copy.deepcopy(case["questions"]),
        }
        requests.append(
            {
                "case_id": case["case_id"],
                "request_sha256": _digest(shared.request_bytes(request)),
                "request": request,
            }
        )
    bundle: dict[str, object] = {
        "schema_version": 1,
        "evidence_kind": "native_decision_request_bundle",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": _digest((root / PROTOCOL).read_bytes()),
        "fixture_sha256": _digest((root / FIXTURE).read_bytes()),
        "candidate_id": candidate_id,
        "checkpoint_revision": candidate["checkpoint_revision"],
        "data_class": "synthetic",
        "requests": requests,
    }
    shared.validate_bundle(bundle)
    return bundle


def bundle_bytes(bundle: Mapping[str, object]) -> bytes:
    """Preserve insertion order, including each criterion permutation."""
    return (json.dumps(bundle, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode(
        "utf-8"
    )


def map_native_answer(answer: Mapping[str, object]) -> dict[str, object]:
    """Map a validated native answer to a DM02 primitive, without capability admission."""
    kind = answer["type"]
    if kind == "noul":
        return {"kind": "noul", "p_yes": answer["noul"]}
    probabilities = _object(answer["probabilities"])
    if kind == "choice":
        return {
            "kind": "choice",
            "multiple": False,
            "probabilities": dict(probabilities),
            "selected_ids": [answer["choice"]],
        }
    if kind == "score":
        return {
            "kind": "score",
            "ordered_level_ids": list(ORDINAL_LEVEL_IDS),
            "probabilities": {
                label: probabilities[str(index)] for index, label in enumerate(ORDINAL_LEVEL_IDS)
            },
            "native_summary": answer["score"],
            "native_semantics": "weighted_position",
        }
    raise ValueError("unmapped_native_type")


def _measure(
    answer: Mapping[str, object], reference: object
) -> tuple[float, bool, float | None, object]:
    kind = answer["type"]
    if kind == "noul":
        probability = _number(answer["noul"])
        prediction = probability >= 0.5
        expected = _number(reference)
        return (probability - expected) ** 2, prediction == bool(expected), None, prediction
    probabilities = _object(answer["probabilities"])
    target = str(reference) if kind == "score" else reference
    brier = sum(
        (_number(value) - float(label == target)) ** 2 for label, value in probabilities.items()
    )
    if kind == "score":
        expected_score = _number(answer["score"])
        selected = max(probabilities, key=lambda key: _number(probabilities[key]))
        return brier, selected == target, abs(expected_score - _number(reference)), expected_score
    return brier, answer["choice"] == reference, None, answer["choice"]


def _usage_value(usage: Mapping[str, object]) -> int | None:
    value = usage.get("input_tokens", usage.get("prompt_tokens"))
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def score_run(raw_bundle: bytes, run: Mapping[str, object], root: Path = ROOT) -> dict[str, object]:
    """Score a complete saved ledger; unavailable responses stay in denominators."""
    bundle = shared.decode_object(raw_bundle)
    candidate_id = bundle.get("candidate_id")
    if not isinstance(candidate_id, str) or bundle != build_bundle(candidate_id, root):
        raise ValueError("bundle_differs_from_frozen_plan")
    if _object(run.get("provenance")).get("bundle_sha256") != _digest(raw_bundle):
        raise ValueError("bundle_bytes_digest_mismatch")
    checked = shared.validate_run(bundle, run)
    cases = _rows(load_fixture(root)["cases"])
    requests = _rows(bundle["requests"])
    records = _rows(checked["records"])
    measures: dict[str, list[tuple[float, bool, float | None, object]]] = {
        key: [] for key in QUESTIONS
    }
    predictions: dict[tuple[int, int, str], object] = {}
    reports: list[dict[str, object]] = []
    token_values: list[int] = []
    available = 0
    for case, request_row, record in zip(cases, requests, records, strict=True):
        report: dict[str, object] = {
            "case_id": case["case_id"],
            "status": record["status"],
            "error": record.get("error"),
            "answers": None,
            "raw_response_object_sha256": None,
            "usage": None,
        }
        if record["status"] == "response":
            raw = _object(record["response"])
            normalized = shared.normalize_response(_object(request_row["request"]), raw)
            answers = _object(normalized["answers"])
            references = _object(case["reference"])
            mapped: dict[str, object] = {}
            for question in QUESTIONS:
                answer = _object(answers[question])
                measure = _measure(answer, references[question])
                measures[question].append(measure)
                family = case["family"]
                variant = case["variant"]
                if not isinstance(family, int) or not isinstance(variant, int):
                    raise ValueError("invalid_fixture_family")
                predictions[(family, variant, question)] = measure[3]
                result: dict[str, object] = {
                    "native": answer,
                    "canonical_primitive": map_native_answer(answer),
                    "selected_probability": None,
                }
                if answer["type"] == "choice":
                    selected = answer["choice"]
                    if not isinstance(selected, str):
                        raise ValueError("invalid_selected_label")
                    result["selected_probability"] = _object(answer["probabilities"])[selected]
                mapped[question] = result
            report["answers"] = mapped
            report["raw_response_object_sha256"] = _digest(shared.canonical_bytes(raw))
            report["usage"] = normalized["usage"]
            token_value = _usage_value(_object(normalized["usage"]))
            if token_value is not None:
                token_values.append(token_value)
            available += 1
        reports.append(report)
    planned = len(cases)
    metrics: dict[str, object] = {}
    for question, values in measures.items():
        count = len(values)
        errors = [value[2] for value in values if value[2] is not None]
        metrics[question] = {
            "planned": planned,
            "available": count,
            "unavailable": planned - count,
            "coverage": count / planned,
            "conditional_accuracy": sum(value[1] for value in values) / count if count else None,
            "mean_brier": sum(value[0] for value in values) / count if count else None,
            "mean_absolute_expected_score_error": sum(errors) / len(errors) if errors else None,
        }
    comparable = 0
    changed = 0
    for family in range(8):
        for question in QUESTIONS:
            first = (family, 0, question)
            second = (family, 1, question)
            if first in predictions and second in predictions:
                comparable += 1
                changed += predictions[first] != predictions[second]
    return {
        "schema_version": 1,
        "evidence_kind": "dm03_native_v1_saved_response_score",
        "protocol_id": bundle["protocol_id"],
        "protocol_sha256": bundle["protocol_sha256"],
        "fixture_sha256": bundle["fixture_sha256"],
        "candidate_id": candidate_id,
        "checkpoint_revision": bundle["checkpoint_revision"],
        "bundle_sha256": _digest(raw_bundle),
        "source_run_object_sha256": _digest(shared.canonical_bytes(run)),
        "source_execution_mode": run["execution_mode"],
        "source_claimed_inference_executed": run["inference_executed"],
        "inference_executed_by_consumer": False,
        "qualification_status": "unqualified",
        "authority": "advisory_candidate",
        "runtime_route_eligible": False,
        "clinical_fit": False,
        "planned": planned,
        "available": available,
        "unavailable": planned - available,
        "questions": metrics,
        "joint_rendering_sensitivity": {
            "planned_pairs": 32,
            "comparable_pairs": comparable,
            "unavailable_pairs": 32 - comparable,
            "changed_pairs": changed,
            "conditional_change_rate": changed / comparable if comparable else None,
        },
        "usage": {
            "input_tokens": sum(token_values)
            if available and len(token_values) == available
            else None,
            "observed_input_tokens": sum(token_values) if token_values else None,
            "input_token_observations": len(token_values),
            "response_count": available,
        },
        "cases": reports,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Print an offline request bundle or score; redirects choose output files."""
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if len(args) == 2 and args[0] == "plan":
            output = build_bundle(args[1])
        elif len(args) == 3 and args[0] == "score":
            output = score_run(
                Path(args[1]).read_bytes(),
                shared.decode_object(Path(args[2]).read_bytes(), maximum_bytes=8 * 1024 * 1024),
            )
        else:
            raise ValueError("usage: plan CANDIDATE_ID | score BUNDLE_JSON RUN_JSON")
        print(bundle_bytes(output).decode("utf-8"), end="")
    except (OSError, ValueError) as exc:
        print(f"Native DM03 trial rejected: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
