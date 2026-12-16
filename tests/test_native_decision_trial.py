"""Authored vectors test the native trial adapter; they are not model measurements."""

from __future__ import annotations

import copy
import hashlib
from collections.abc import Sequence
from pathlib import Path
from typing import cast

import pytest
from models_lang_decisions import contract as shared

from tools import decision_model_contracts as historical
from tools import native_decision_trial as native

MODEL = "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"


def obj(value: object) -> dict[str, object]:
    return shared.as_object(value)


def rows(value: object) -> list[dict[str, object]]:
    assert isinstance(value, list)
    return [obj(item) for item in cast("list[object]", value)]


@pytest.fixture
def shared_contract_lf() -> bytes:
    """Construct known source variants without normalising production inputs."""
    canonical = Path(shared.__file__).read_bytes().replace(b"\r\n", b"\n")
    frozen = shared.decode_object((native.ROOT / native.FROZEN).read_bytes())
    assert hashlib.sha256(canonical).hexdigest() == frozen["shared_contract_sha256"]
    return canonical


@pytest.mark.parametrize("line_ending", [b"\n", b"\r\n"], ids=["lf", "crlf"])
def test_shared_contract_accepts_exact_checkout_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    shared_contract_lf: bytes,
    line_ending: bytes,
) -> None:
    expected = native.bundle_bytes(native.build_bundle(MODEL))
    source = tmp_path / "contract.py"
    source.write_bytes(shared_contract_lf.replace(b"\n", line_ending))
    monkeypatch.setattr(shared, "__file__", str(source))
    assert native.bundle_bytes(native.build_bundle(MODEL)) == expected


@pytest.mark.parametrize("mutation", ["mixed", "bare_cr", "changed_lf", "changed_crlf"])
def test_shared_contract_rejects_unreviewed_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    shared_contract_lf: bytes,
    mutation: str,
) -> None:
    variants = {
        "mixed": shared_contract_lf.replace(b"\n", b"\r\n", 1),
        "bare_cr": shared_contract_lf.replace(b"\n", b"\r"),
        "changed_lf": shared_contract_lf + b"# unreviewed\n",
        "changed_crlf": shared_contract_lf.replace(b"\n", b"\r\n") + b"# unreviewed\r\n",
    }
    source = tmp_path / "contract.py"
    source.write_bytes(variants[mutation])
    monkeypatch.setattr(shared, "__file__", str(source))
    with pytest.raises(ValueError, match=r"^installed_shared_contract_mismatch$"):
        native.build_bundle(MODEL)


@pytest.mark.parametrize("relative", [native.PROTOCOL, native.FIXTURE])
def test_trial_input_newline_conversion_is_still_rejected(tmp_path: Path, relative: str) -> None:
    for source in (*native.FROZEN_FILES, native.FROZEN):
        target = tmp_path / source
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((native.ROOT / source).read_bytes())
    target = tmp_path / relative
    original = target.read_bytes()
    converted = original.replace(b"\n", b"\r\n")
    assert converted != original
    target.write_bytes(converted)
    with pytest.raises(ValueError, match=r"^frozen_input_changed$"):
        native.build_bundle(MODEL, tmp_path)


def mock_run(bundle: dict[str, object], unavailable: Sequence[int] = ()) -> dict[str, object]:
    records: list[dict[str, object]] = []
    entries = rows(bundle["requests"])
    cases = rows(native.load_fixture()["cases"])
    for index, (entry, case) in enumerate(zip(entries, cases, strict=True)):
        row: dict[str, object] = {
            "case_id": entry["case_id"],
            "request_sha256": entry["request_sha256"],
            "status": "error",
            "response": None,
            "normalized": None,
            "error": "missing_response",
            "latency_ms": None,
        }
        request = obj(entry["request"])
        if index not in unavailable:
            answers: dict[str, object] = {}
            for key, value in obj(request["questions"]).items():
                question = obj(value)
                target = obj(case["reference"])[key]
                if question["type"] == "noul":
                    answers[key] = {"type": "noul", "noul": 0.8 if target else 0.2}
                elif question["type"] == "score":
                    probabilities = {
                        str(level): 0.8 if level == target else 0.1 for level in range(3)
                    }
                    answers[key] = {
                        "type": "score",
                        "score": sum(level * probabilities[str(level)] for level in range(3)),
                        "probabilities": probabilities,
                        "confidence": 0.7,
                    }
                else:
                    answers[key] = {
                        "type": "choice",
                        "choice": target,
                        "confidence": 0.7,
                        "probabilities": {
                            label: 0.8 if label == target else 0.1
                            for label in obj(question["criteria"])
                        },
                    }
            response: dict[str, object] = {
                "model": bundle["candidate_id"],
                "answers": answers,
                "usage": {"input_tokens": 23, "output_tokens": 4},
            }
            row.update(
                status="response",
                response=response,
                error=None,
                normalized=shared.normalize_response(request, response),
            )
        records.append(row)
    return {
        **{
            key: bundle[key]
            for key in (
                "schema_version",
                "protocol_id",
                "protocol_sha256",
                "fixture_sha256",
                "candidate_id",
                "checkpoint_revision",
                "data_class",
            )
        },
        "evidence_kind": "native_decision_run",
        "execution_mode": "replay",
        "inference_executed": False,
        "qualification_status": "unqualified",
        "runtime": {},
        "provenance": {
            "bundle_sha256": hashlib.sha256(native.bundle_bytes(bundle)).hexdigest(),
            "source": "authored_unit_test_probabilities",
        },
        "records": records,
    }


def test_native_primitive_mapping_preserves_confidence_and_expected_score() -> None:
    bundle = native.build_bundle(MODEL)
    result = native.score_run(native.bundle_bytes(bundle), mock_run(bundle))
    assert (result["planned"], result["available"], result["unavailable"]) == (16, 16, 0)
    first = rows(result["cases"])[0]
    answers = obj(first["answers"])
    choice = obj(answers["taxonomy"])
    assert obj(choice["native"])["provider_confidence"] == 0.7
    assert choice["selected_probability"] == 0.8
    assert obj(choice["canonical_primitive"])["selected_ids"] == ["alpha"]
    noul = obj(answers["source_complete"])
    assert obj(noul["native"])["type"] == "noul"
    assert obj(noul["canonical_primitive"]) == {"kind": "noul", "p_yes": 0.8}
    ordinal = obj(answers["qa_completeness"])
    primitive = obj(ordinal["canonical_primitive"])
    assert primitive["ordered_level_ids"] == ["none", "partial", "complete"]
    assert primitive["native_summary"] == pytest.approx(1.7)
    assert primitive["native_semantics"] == "weighted_position"
    assert obj(primitive["probabilities"])["complete"] == 0.8
    metrics = obj(result["questions"])
    assert obj(metrics["source_complete"])["mean_brier"] == pytest.approx(0.04)
    assert obj(metrics["qa_completeness"])["mean_brier"] == pytest.approx(0.06)
    assert obj(metrics["qa_completeness"])["mean_absolute_expected_score_error"] == pytest.approx(
        0.1875
    )
    assert result["authority"] == "advisory_candidate"
    assert result["runtime_route_eligible"] is False
    assert historical.runtime_route_eligible({}, {}) is False
    assert result["inference_executed_by_consumer"] is False
    assert result["source_claimed_inference_executed"] is False
    assert result["source_execution_mode"] == "replay"
    assert result["qualification_status"] == "unqualified"
    assert result["clinical_fit"] is False
    assert obj(first["usage"])["output_tokens"] == 4
    assert obj(result["usage"])["input_tokens"] == 16 * 23


def test_unavailable_responses_remain_in_denominators() -> None:
    bundle = native.build_bundle(MODEL)
    result = native.score_run(native.bundle_bytes(bundle), mock_run(bundle, (0,)))
    assert (result["planned"], result["available"], result["unavailable"]) == (16, 15, 1)
    assert obj(obj(result["questions"])["source_complete"])["coverage"] == 15 / 16
    assert obj(result["joint_rendering_sensitivity"])["comparable_pairs"] == 28
    assert rows(result["cases"])[0]["answers"] is None
    empty = native.score_run(native.bundle_bytes(bundle), mock_run(bundle, range(16)))
    assert obj(obj(empty["questions"])["source_complete"])["mean_brier"] is None
    assert obj(empty["usage"])["input_tokens"] is None
    assert obj(empty["joint_rendering_sensitivity"])["conditional_change_rate"] is None


@pytest.mark.parametrize(
    ("mutation", "reason"),
    [
        ("missing", "record_denominator"),
        ("duplicate", "record_order"),
        ("reorder", "record_order"),
        ("digest", "record_digest_mismatch"),
        ("checkpoint", "run_identity_mismatch"),
        ("inference", "nonlive_inference_claim"),
    ],
)
def test_ledger_binding_rejects_invalid_provenance(mutation: str, reason: str) -> None:
    bundle = native.build_bundle(MODEL)
    run = mock_run(bundle)
    records = rows(run["records"])
    if mutation == "missing":
        records.pop()
    elif mutation == "duplicate":
        records[1] = copy.deepcopy(records[0])
    elif mutation == "reorder":
        records.reverse()
    elif mutation == "digest":
        records[0]["request_sha256"] = "0" * 64
    elif mutation == "checkpoint":
        run["checkpoint_revision"] = "0" * 40
    else:
        run["inference_executed"] = True
    run["records"] = records
    with pytest.raises(ValueError, match=reason):
        native.score_run(native.bundle_bytes(bundle), run)


def test_option_order_is_bound_to_the_frozen_plan() -> None:
    bundle = native.build_bundle(MODEL)
    run = mock_run(bundle)
    entry = rows(bundle["requests"])[0]
    request = obj(entry["request"])
    question = obj(obj(request["questions"])["taxonomy"])
    before = shared.request_bytes(request)
    criteria = obj(question["criteria"])
    question["criteria"] = dict(reversed(tuple(criteria.items())))
    after = shared.request_bytes(request)
    assert hashlib.sha256(before).hexdigest() != hashlib.sha256(after).hexdigest()
    entry["request_sha256"] = hashlib.sha256(after).hexdigest()
    with pytest.raises(ValueError, match="bundle_differs_from_frozen_plan"):
        native.score_run(native.bundle_bytes(bundle), run)


def test_raw_bundle_bytes_and_missing_usage() -> None:
    bundle = native.build_bundle(MODEL)
    run = mock_run(bundle)
    with pytest.raises(ValueError, match="bundle_bytes_digest_mismatch"):
        native.score_run(native.bundle_bytes(bundle) + b"\n", run)
    first = rows(run["records"])[0]
    response = obj(first["response"])
    del response["usage"]
    first["normalized"] = shared.normalize_response(
        obj(rows(bundle["requests"])[0]["request"]), response
    )
    result = native.score_run(native.bundle_bytes(bundle), run)
    assert result["available"] == 16
    assert obj(result["usage"])["input_tokens"] is None
    assert obj(result["usage"])["input_token_observations"] == 15
    assert obj(result["usage"])["observed_input_tokens"] == 15 * 23


def test_all_candidates_and_primitive_types_are_explicit() -> None:
    protocol = shared.decode_object((native.ROOT / native.PROTOCOL).read_bytes())
    candidates = rows(protocol["candidates"])
    assert len(candidates) == 3
    for candidate in candidates:
        candidate_id = candidate["candidate_id"]
        assert isinstance(candidate_id, str)
        bundle = native.build_bundle(candidate_id)
        assert bundle["checkpoint_revision"] == candidate["checkpoint_revision"]
        assert len(rows(bundle["requests"])) == 16
        for entry in rows(bundle["requests"]):
            request = obj(entry["request"])
            assert set(request) == {"model", "state", "questions"}
            assert {obj(q)["type"] for q in obj(request["questions"]).values()} == {
                "choice",
                "noul",
                "score",
            }
    with pytest.raises(ValueError, match="candidate_not_in_frozen_protocol"):
        native.build_bundle("unregistered/model")
    with pytest.raises(ValueError, match="unmapped_native_type"):
        native.map_native_answer({"type": "continuous_risk", "probabilities": {}})


def test_frozen_input_changes_fail_closed(tmp_path: Path) -> None:
    for relative in (*native.FROZEN_FILES, native.FROZEN):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((native.ROOT / relative).read_bytes())
    assert native.build_bundle(MODEL, tmp_path)["candidate_id"] == MODEL
    fixture = tmp_path / native.FIXTURE
    fixture.write_bytes(fixture.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="frozen_input_changed"):
        native.build_bundle(MODEL, tmp_path)


def test_invalid_ordinal_expectation_cannot_be_rounded_into_validity() -> None:
    bundle = native.build_bundle(MODEL)
    run = mock_run(bundle)
    response = obj(rows(run["records"])[0]["response"])
    answer = obj(obj(response["answers"])["qa_completeness"])
    answer["score"] = 2
    with pytest.raises(ValueError, match="score_expectation_mismatch"):
        native.score_run(native.bundle_bytes(bundle), run)


def test_cli_roundtrip_and_fixed_failure_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert native.main(["plan", MODEL]) == 0
    raw = capsys.readouterr().out.encode()
    bundle = shared.decode_object(raw)
    bundle_path = tmp_path / "bundle.json"
    bundle_path.write_bytes(raw)
    run_path = tmp_path / "run.json"
    run_path.write_bytes(native.bundle_bytes(mock_run(bundle)))
    assert native.main(["score", str(bundle_path), str(run_path)]) == 0
    result = shared.decode_object(capsys.readouterr().out)
    assert result["source_execution_mode"] == "replay"
    assert result["inference_executed_by_consumer"] is False
    assert native.main([]) == 2
    assert "usage:" in capsys.readouterr().err
    assert native.main(["score", str(tmp_path / "absent"), str(run_path)]) == 2
    assert "rejected" in capsys.readouterr().err
    run_path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
    assert native.main(["score", str(bundle_path), str(run_path)]) == 2
    assert "duplicate_key" in capsys.readouterr().err


def test_successful_record_may_omit_optional_error_field() -> None:
    bundle = native.build_bundle(MODEL)
    run = mock_run(bundle)
    del rows(run["records"])[0]["error"]
    result = native.score_run(native.bundle_bytes(bundle), run)
    assert result["available"] == 16
    assert rows(result["cases"])[0]["error"] is None
