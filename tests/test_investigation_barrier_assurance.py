"""Source-preserving barrier tables over the existing IR06 replay contract."""

from __future__ import annotations

import html
import json
from copy import deepcopy
from pathlib import Path

import pytest

from tests.test_investigation_bowtie import fixture as bowtie_fixture
from tests.test_investigation_defences import fixture as swiss_fixture
from tools import investigation_barrier_assurance as assurance
from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_barrier_assurance import main, render_barrier_assurance_matrix
from tools.investigation_bowtie import project_bowtie
from tools.investigation_defences import project_swiss_cheese
from tools.investigation_representations import MAX_VIEW_BYTES, json_object
from tools.json_shapes import JsonObject, object_rows, require_object

EXAMPLES = Path(__file__).resolve().parents[1] / "packages/mermaid-investigation-diagrams/examples"


def _view(filename: str = "bowtie_sre.json") -> JsonObject:
    value: object = json.loads((EXAMPLES / "canonical" / filename).read_text(encoding="utf-8"))
    return json_object(value, "synthetic fixture", limit=MAX_VIEW_BYTES)


def _context(report: str) -> JsonObject:
    payload = report.split("```json\n", 1)[1].split("\n```", 1)[0]
    value: object = json.loads(payload)
    return require_object(value, context="literal source appendix")


def _rows(report: str, heading: str) -> list[list[str]]:
    section = report.split("## " + heading + "\n", 1)[1].split("\n## ", 1)[0].lstrip("\n")
    table = next(block for block in section.split("\n\n") if block.startswith("| "))
    lines = table.splitlines()
    return [
        [html.unescape(value) for value in line.removeprefix("| ").removesuffix(" |").split(" | ")]
        for line in lines[2:]
    ]


@pytest.mark.parametrize(
    "filename",
    ["bowtie_sre.json", "bowtie_clinical.json", "swiss_cheese.json", "swiss_cheese_flowchart.json"],
)
def test_existing_views_replay_to_complete_deterministic_source_context(filename: str) -> None:
    view = _view(filename)
    original = deepcopy(view)
    report = render_barrier_assurance_matrix(view)
    assert render_barrier_assurance_matrix(view) == report
    assert view == original
    reading = require_object(view["reading"], context="reading")
    assert _context(report) == {
        key: reading[key] for key in ("canonical_record", "method_spec", "barrier_bindings")
    }
    assert "3 selected barrier identities; 5 selected placements." in report
    assert "not independent controls" in report
    identities = dict(_rows(report, "Source identity"))
    assert identities["Canonical record fingerprint"] == view["record_fingerprint"]
    assert identities["Source input fingerprint"] == view["input_fingerprint"]
    assert identities["Source view fingerprint"] == view["view_fingerprint"]
    bindings = object_rows(reading["barrier_bindings"])
    assert all("status" not in row for row in bindings)
    for row in bindings:
        assert str(row["binding_fingerprint"]) in report
    inventory = _rows(report, "Selected barrier inventory")
    assert len(inventory) == 3
    assert sorted(row[0] for row in inventory) == sorted(str(row["barrier_id"]) for row in bindings)


def test_conflicting_placement_assessments_retain_authors_and_counterevidence() -> None:
    report = render_barrier_assurance_matrix(_view())
    placements = {row[0]: row for row in _rows(report, "Scoped placement assessments")}
    assert placements["prev-a"] == [
        "prev-a",
        "sre-primary",
        "preventive_control",
        '["prevention"]',
        "failed",
    ]
    assert placements["prev-b"] == [
        "prev-b",
        "sre-primary",
        "preventive_control",
        '["elimination", "prevention"]',
        "effective",
    ]
    assessments = {row[0]: row for row in _rows(report, "Assessment evidence")}
    assert assessments["prev-a"][1:4] == ["aut", '["stf"]', '["stc"]']
    assert assessments["prev-b"][1:4] == ["alt", '["stc"]', '["stf"]']
    assert (
        assessments["prev-b"][4] == "Supplied effectiveness claim; withdrawn basis remains visible."
    )
    record = require_object(_context(report)["canonical_record"], context="record")
    contrary = next(
        row for row in object_rows(record["statements"]) if row["statement_id"] == "stc"
    )
    assert contrary["withdrawn"] is True
    assert (
        require_object(contrary["provenance"], context="provenance")["review_state"] == "withdrawn"
    )
    source = next(row for row in object_rows(record["sources"]) if row["source_id"] == "src-stc")
    assert source["screening_state"] == "excluded"
    assert source["late"] is True
    statements = {row[0]: row for row in _rows(report, "Selected statement and source context")}
    assert statements["stc"][2] == contrary["text"]
    assert "author_role_id: alt" in statements["stc"][3]
    assert "review_state: withdrawn" in statements["stc"][3]
    assert "withdrawn: true" in statements["stc"][3]
    assert "recorded_at: 2026-12-20T00:00:00Z" in statements["stc"][3]
    assert "source_id: src-stc" in statements["stc"][4]
    assert "screening_state: excluded" in statements["stc"][4]
    assert "late: true" in statements["stc"][4]
    assert {"rcm", "stp", "sth", "sta", "stf", "stc"} <= set(statements)


@pytest.mark.parametrize("residual", [None, "", " \t ", "Unresolved synthetic risk."])
def test_action_implementation_effectiveness_and_literal_residual_risk_stay_separate(
    residual: str | None,
) -> None:
    record, spec = swiss_fixture()
    action = object_rows(record["actions"])[0]
    action["effectiveness_state"] = "ineffective"
    if residual is None:
        del action["residual_risk"]
    else:
        action["residual_risk"] = residual
    view = project_swiss_cheese(record, spec, expected_fingerprint=fingerprint(record))
    report = render_barrier_assurance_matrix(view)
    assert _rows(report, "Bound canonical actions") == [
        ["act", "implemented", "ineffective", "own", '["evi"]']
    ]
    placements = {row[0]: row for row in _rows(report, "Scoped placement assessments")}
    assert placements["layer-c"][-1] == "unknown"
    assert placements["layer-e"][-1] == "effective"
    stored_record = require_object(_context(report)["canonical_record"], context="record")
    assert stored_record == record
    assert object_rows(stored_record["actions"])[0] == action
    assert _rows(report, "Assessment evidence")[0][1] == "aut"
    assert "not a barrier owner" in report
    assert "not an assessment date" in report


def test_literal_markdown_html_unicode_and_presence_wording_do_not_create_new_assessments() -> None:
    record, spec = swiss_fixture()
    label = "Synthetic | <em>Δ check</em> [link](https://example.invalid) & #35; `literal`\r\nnext\tline"
    barrier = object_rows(spec["barriers"])[0]
    barrier["label"] = label
    statement = object_rows(record["statements"])[0]
    statement["text"] = (
        "Synthetic barrier described as present, unused and degraded.\n```\n<em>Literal</em>"
    )
    view = project_swiss_cheese(
        record, spec, expected_fingerprint=fingerprint(record), presentation="flowchart"
    )
    report = render_barrier_assurance_matrix(view)
    inventory_section = report.split("## Selected barrier inventory\n", 1)[1].split("\n## ", 1)[0]
    assert "<em>" not in inventory_section
    assert "[link]" not in inventory_section
    assert "`literal`" not in inventory_section
    assert "&#124;" in inventory_section
    assert "&#38;" in inventory_section
    displayed_label = _rows(report, "Selected barrier inventory")[0][1]
    assert displayed_label == label.replace("\r\n", "<br>")
    statement_rows = {row[0]: row for row in _rows(report, "Selected statement and source context")}
    assert statement_rows["stf"][2] == str(statement["text"]).replace("\n", "<br>")
    assert "withdrawn: not supplied" in statement_rows["stf"][3]
    assert "late: not supplied" in statement_rows["stf"][4]
    context = _context(report)
    assert context["canonical_record"] == record
    assert context["method_spec"] == spec
    placements = {row[0]: row for row in _rows(report, "Scoped placement assessments")}
    assert placements["layer-a"][-1] == "failed"
    assert (
        "Structured barrier presence, use/bypass, degradation, assessment date and barrier owner: not supplied"
        in report
    )
    assert "2026-12-20T00:00:00Z" in report
    assert "## Inherited source limitations" in report


def test_empty_bowtie_selection_does_not_claim_absent_real_controls() -> None:
    record, spec = bowtie_fixture("sre")
    spec["barriers"] = []
    spec["controls"] = []
    spec["elements"] = [
        row for row in object_rows(spec["elements"]) if row["kind"] != "escalation_factor"
    ]
    template = object_rows(spec["links"])[0]
    spec["links"] = [
        {**template, "id": identity, "from_id": start, "to_id": end, "kind": kind}
        for identity, start, end, kind in (
            ("context", "hazard", "top", "context"),
            ("direct-a", "threat-a", "top", "threat_path"),
            ("direct-b", "threat-b", "top", "threat_path"),
            ("outcome-a", "top", "consequence-a", "consequence_path"),
            ("outcome-b", "top", "consequence-b", "consequence_path"),
        )
    ]
    report = render_barrier_assurance_matrix(
        project_bowtie(record, spec, expected_fingerprint=fingerprint(record))
    )
    assert "0 selected barrier identities; 0 selected placements." in report
    assert "No controls selected in this view." in report
    assert "does not establish that real barriers are absent" in report
    assert "No placement assessments selected." in report
    assert "No canonical actions bound" in report
    assert _context(report)["canonical_record"] == record


@pytest.mark.parametrize("method", [None, "timeline", "Bowtie", ["bowtie", "swiss_cheese"]])
def test_wrong_or_multiple_methods_are_rejected(method: object) -> None:
    view = _view()
    view["method"] = method
    with pytest.raises(ValueError, match="requires one bowtie or swiss_cheese view"):
        render_barrier_assurance_matrix(view)


@pytest.mark.parametrize("field", ["bindings", "unique_barrier_count", "mermaid", "limitations"])
@pytest.mark.parametrize("rehash", [False, True])
def test_changed_interpretations_are_rejected_even_with_fresh_envelope_hashes(
    field: str, *, rehash: bool
) -> None:
    view = _view()
    reading = require_object(view["reading"], context="reading")
    if field == "bindings":
        object_rows(reading["bindings"])[0]["display_label"] = "Changed interpretation"
    elif field == "unique_barrier_count":
        reading[field] = 99
    elif field == "mermaid":
        view[field] = str(view[field]) + "\n"
    else:
        view[field] = []
    if rehash:
        view["reading_json"] = canonical_bytes(reading).decode("utf-8")
        view["view_fingerprint"] = fingerprint(
            {
                key: value
                for key, value in view.items()
                if key not in {"reading", "view_fingerprint"}
            }
        )
    with pytest.raises(ValueError, match="requires a replay-valid source view"):
        render_barrier_assurance_matrix(view)


def test_stale_source_and_unsupported_source_class_are_rejected() -> None:
    view = _view()
    reading = require_object(view["reading"], context="reading")
    record = require_object(reading["canonical_record"], context="record")
    object_rows(record["actions"])[0]["effectiveness_state"] = "ineffective"
    with pytest.raises(ValueError, match="requires a replay-valid source view"):
        render_barrier_assurance_matrix(view)
    view = _view()
    view["data_class"] = "private"
    with pytest.raises(ValueError, match="requires a replay-valid source view"):
        render_barrier_assurance_matrix(view)


def test_input_and_output_limits_fail_without_partial_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError, match="view exceeds the representation byte limit"):
        render_barrier_assurance_matrix({"padding": "x" * MAX_VIEW_BYTES})
    view = _view()
    report_bytes = len(render_barrier_assurance_matrix(view).encode("utf-8"))
    monkeypatch.setattr(assurance, "MAX_MARKDOWN_BYTES", report_bytes)
    assert len(render_barrier_assurance_matrix(view).encode("utf-8")) == report_bytes
    monkeypatch.setattr(assurance, "MAX_MARKDOWN_BYTES", report_bytes - 1)
    with pytest.raises(ValueError, match="Markdown exceeds the representation byte limit"):
        render_barrier_assurance_matrix(view)


def test_cli_and_committed_example_match_the_unchanged_sre_source(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([str(EXAMPLES / "canonical" / "bowtie_sre.json")]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == render_barrier_assurance_matrix(_view())
    assert captured.out == (EXAMPLES / "barrier-assurance-sre.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b"{", "Expecting property name"),
        (b"\xff", "utf-8"),
        (b'{"method":"bowtie","method":"swiss_cheese"}', "duplicate object key"),
        (b'{"method":NaN}', "finite UTF-8 JSON"),
        (b"[]", "must be a string-keyed object"),
        (b"x" * (MAX_VIEW_BYTES + 1), "input file exceeds"),
    ],
)
def test_cli_failure_has_no_partial_stdout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], payload: bytes, message: str
) -> None:
    path = tmp_path / "supplied-view.json"
    path.write_bytes(payload)
    assert main([str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert message in captured.err
    assert path.read_bytes() == payload


def test_cli_missing_file_has_no_partial_stdout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(tmp_path / "absent.json")]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "input must be a readable regular file" in captured.err
