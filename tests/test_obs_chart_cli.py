"""Real image-to-receipt acceptance and strict synthetic input boundaries."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from adapters.obs_chart_evidence import __main__ as cli
from adapters.obs_chart_evidence.rules import QADDS_PROFILE
from tools.json_shapes import is_array, is_object

NATIVE_OCR = pytest.mark.skipif(
    shutil.which("tesseract") is None,
    reason="native Tesseract unavailable; no actual OCR qualification claimed",
)


def evidence(path: Path, **changes: object) -> Path:
    record: dict[str, object] = {
        "evidence_id": "call1",
        "column_id": "c2",
        "response_level": "clinical_review",
        "requested_at": "2000-01-01T08:27:00+10:00",
        "attended_at": None,
    }
    record.update(changes)
    path.write_text(
        json.dumps({"data_class": "generated_synthetic_only", "records": [record]}),
        encoding="utf-8",
    )
    return path


def test_strict_escalation_json_binds_exact_source_bytes(tmp_path: Path) -> None:
    path = evidence(tmp_path / "synthetic.json")
    records = cli.load_escalations(path)
    assert records[0].source_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert records[0].source_location == "json:records[0]"
    assert records[0].requested_at is not None
    assert records[0].requested_at.isoformat() == "2000-01-01T08:27:00+10:00"
    assert records[0].attended_at is None


@pytest.mark.parametrize("level", ["document", "record"])
def test_duplicate_json_keys_preserve_conflict_by_rejection(tmp_path: Path, level: str) -> None:
    path = evidence(tmp_path / "conflict.json")
    original = path.read_text()
    if level == "record":
        altered = original.replace(
            '"requested_at":', '"requested_at": "2000-01-01T08:10:00+10:00", "requested_at":'
        )
    else:
        altered = original.replace('"data_class":', '"data_class": "unapproved", "data_class":')
    path.write_text(altered)
    with pytest.raises(ValueError, match="duplicate JSON"):
        cli.load_escalations(path)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"evidence_id": ""}, "bounded non-empty"),
        ({"column_id": True}, "bounded non-empty"),
        ({"response_level": "MET-imputed"}, "unsupported documented"),
        ({"requested_at": "08:27"}, "ISO 8601"),
        ({"requested_at": "2000-01-01T08:27"}, "explicit offset"),
        ({"requested_at": "2000-01-01 08:27+10:00"}, "explicit offset"),
        ({"extra": "untrusted"}, "strict input contract"),
    ],
)
def test_escalation_json_rejects_unqualified_fields(
    tmp_path: Path, changes: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        cli.load_escalations(evidence(tmp_path / "invalid.json", **changes))


@pytest.mark.parametrize(
    "category", ["team_leader", "nurse_in_charge", "senior_review", "rapid_response"]
)
def test_explicit_documented_categories_are_preserved(tmp_path: Path, category: str) -> None:
    path = evidence(tmp_path / "synthetic.json", response_level=category, requested_at=None)
    assert cli.load_escalations(path)[0].response_level == category


@pytest.mark.parametrize(
    "content",
    [
        [],
        {"records": []},
        {"data_class": "real", "records": []},
        {"data_class": "generated_synthetic_only", "records": {}},
        {"data_class": "generated_synthetic_only", "records": [None]},
    ],
)
def test_escalation_document_shape_and_privacy_contract(tmp_path: Path, content: object) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(ValueError):
        cli.load_escalations(path)
    path.write_bytes(b" " * 131073)
    with pytest.raises(ValueError, match="128 KiB"):
        cli.load_escalations(path)


def test_unacknowledged_input_fails_before_image_processing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        cli.main(["audit", "--image", str(tmp_path / "not-read.png"), "--profile", QADDS_PROFILE])
        == 2
    )
    assert "--synthetic" in capsys.readouterr().err
    assert cli.main(["demo", "--output-dir", str(tmp_path / "not-created")]) == 2
    assert not (tmp_path / "not-created").exists()


@NATIVE_OCR
def test_complete_native_demo_receipt_and_read_only_audit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    directory = tmp_path / "demo"
    assert cli.main(["demo", "--output-dir", str(directory), "--synthetic"]) == 0
    printed: object = json.loads(capsys.readouterr().out)
    assert is_object(printed)
    stored: object = json.loads((directory / "obs-chart-receipt.json").read_text())
    assert stored == printed
    audits = printed["audits"]
    assert is_array(audits)
    assert is_object(audits[0])
    assert audits[0]["calculated_total"] == 0
    assert is_object(audits[1])
    assert audits[1]["calculated_total"] == 4
    assert audits[1]["written_total"] == 2
    assert audits[1]["discrepancy"] == 2
    assert is_object(audits[3])
    assert audits[3]["calculated_total"] is None
    columns = printed["columns"]
    assert is_array(columns)
    assert is_object(columns[3])
    assert columns[3]["points"] == []
    blurred = columns[3]["gaps"]
    assert is_array(blurred)
    assert len([gap for gap in blurred if is_object(gap) and gap["code"] == "plot_illegible"]) == 9
    breaches = printed["breaches"]
    assert is_array(breaches)
    review = next(
        item for item in breaches if is_object(item) and item["response_level"] == "clinical_review"
    )
    assert is_object(review)
    assert review["seconds_to_request"] == 720
    assert review["documented_request_at"] == "2000-01-01T08:27:00+10:00"
    timings = printed["response_timings"]
    assert is_array(timings)
    review_time = next(
        item for item in timings if is_object(item) and item["response_level"] == "clinical_review"
    )
    assert is_object(review_time)
    assert review_time["timing_basis"] == "observation"
    assert review_time["elapsed_seconds"] == 35 * 60
    assert review_time["status"] == "exceeds_target"
    assert printed["clinical_use"] is False
    assert printed["network_used"] is False

    # Re-reading the same bytes with unknown applicability cannot silently score.
    output = tmp_path / "withheld.json"
    arguments = [
        "audit",
        "--image",
        str(directory / "synthetic-observation-chart.png"),
        "--profile",
        QADDS_PROFILE,
        "--synthetic",
        "--output",
        str(output),
    ]
    assert cli.main(arguments) == 0
    withheld: object = json.loads(output.read_text())
    assert is_object(withheld)
    values = withheld["audits"]
    assert is_array(values)
    assert all(is_object(value) and value["score_status"] == "withheld" for value in values)
    previous = output.read_bytes()
    assert cli.main(arguments) == 2
    assert output.read_bytes() == previous
    assert "could not" in capsys.readouterr().err
    assert cli.main(["demo", "--output-dir", str(directory), "--synthetic"]) == 2
    assert "already exist" in capsys.readouterr().err


@NATIVE_OCR
def test_sago_demo_keeps_conditional_review_separate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        cli.main(
            ["demo", "--output-dir", str(tmp_path / "sago"), "--profile", "sago", "--synthetic"]
        )
        == 0
    )
    result: object = json.loads(capsys.readouterr().out)
    assert is_object(result)
    timings = result["response_timings"]
    assert is_array(timings)
    review = next(
        item for item in timings if is_object(item) and item["response_level"] == "clinical_review"
    )
    assert is_object(review)
    assert review["timing_basis"] == "request"
    assert review["elapsed_seconds"] == 23 * 60
    assert review["status"] == "within_target"
    assert review["target_minutes"] == 30
