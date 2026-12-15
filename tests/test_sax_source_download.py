"""Keep public source-acquisition console output separate from local diagnostics."""

from __future__ import annotations

import hashlib
import io
import json
import runpy
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest

from tests.prospective_fixture_types import mapping, sequence, text_value

SCRIPT = (
    Path(__file__).parents[1] / "research/evidence/sax-patient-complaints/download_originals.py"
)


def test_failed_acquisition_keeps_exception_detail_out_of_console(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    detail = "synthetic private response detail\nsecond diagnostic line"
    failure = urllib.error.URLError(detail)
    download = Mock(side_effect=failure)
    monkeypatch.setattr(urllib.request, "urlopen", download)
    monkeypatch.setattr(time, "sleep", Mock())
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--output-dir", str(tmp_path)])

    with pytest.raises(SystemExit, match=r"^1$") as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    assert stopped.value.code == 1
    captured = capsys.readouterr()
    assert "synthetic private response detail" not in captured.out + captured.err
    assert "second diagnostic line" not in captured.out + captured.err
    assert captured.err == ""
    records = sequence(
        mapping(json.loads((tmp_path / "source_manifest.json").read_text()))["sources"]
    )
    assert len(records) == 3
    assert download.call_count == 9
    for item in records:
        record = mapping(item)
        assert record["status"] == "failed"
        assert record["error"] == str(failure)
        assert f"failed: {record['filename']}: acquisition_failed" in captured.out.splitlines()


def test_successful_acquisition_preserves_status_and_verified_digest_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pdf = b"%PDF-1.7\nsynthetic publisher fixture\n%%EOF"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    docx = buffer.getvalue()

    def response(request: urllib.request.Request, **_kwargs: object) -> io.BytesIO:
        return io.BytesIO(docx if request.full_url.endswith(".docx") else pdf)

    download = Mock(side_effect=response)
    monkeypatch.setattr(urllib.request, "urlopen", download)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--output-dir", str(tmp_path)])

    with pytest.raises(SystemExit, match=r"^0$") as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    assert stopped.value.code == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    records = sequence(
        mapping(json.loads((tmp_path / "source_manifest.json").read_text()))["sources"]
    )
    assert len(records) == 3
    assert download.call_count == 3
    for item in records:
        record = mapping(item)
        name = text_value(record["filename"])
        expected = hashlib.sha256(docx if name.endswith(".docx") else pdf).hexdigest()
        assert record["status"] == "downloaded"
        assert record["sha256"] == expected
        assert f"downloaded: {name}: {expected}" in captured.out.splitlines()
