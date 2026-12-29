"""Explicit baseline, source attribution and replay checks for the A2 companion."""

from __future__ import annotations

import html
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from tests.test_investigation_seips import fixture_2_0, fixture_3_0
from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_change_comparison import (
    OBSERVATION_LIMITATION,
    main,
    render_change_analysis_comparison,
)
from tools.investigation_representations import MAX_EDGES, MAX_NODES, MAX_VIEW_BYTES, json_object
from tools.investigation_seips import project_seips, verify_seips_view
from tools.json_shapes import JsonObject, object_rows, require_object

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "packages/mermaid-investigation-diagrams/examples"
EXAMPLE_SELECTION = EXAMPLES / "change-analysis/seips_2_0_selection.json"
EXAMPLE_REPORT = EXAMPLES / "change-analysis/seips_2_0_comparison.md"


def _view(filename: str = "seips_2_0.json") -> JsonObject:
    value: object = json.loads((EXAMPLES / "canonical" / filename).read_text(encoding="utf-8"))
    return json_object(value, "synthetic SEIPS view", limit=MAX_VIEW_BYTES)


def _selection(view: JsonObject) -> JsonObject:
    selection = require_object(
        json.loads(EXAMPLE_SELECTION.read_text("utf-8")), context="selection"
    )
    selection["source_view_fingerprint"] = view["view_fingerprint"]
    return selection


def _context(report: str) -> JsonObject:
    payload = report.split("```json\n", 1)[1].split("\n```", 1)[0]
    return require_object(json.loads(payload), context="literal source appendix")


def _table_rows(report: str, heading: str) -> list[list[str]]:
    section = report.split("## " + heading + "\n", 1)[1].split("\n## ", 1)[0].lstrip("\n")
    table = next(block for block in section.split("\n\n") if block.startswith("| "))
    return [
        [html.unescape(value) for value in line.removeprefix("| ").removesuffix(" |").split(" | ")]
        for line in table.splitlines()[2:]
    ]


def _baseline(selection: JsonObject) -> JsonObject:
    return object_rows(selection["baselines"])[0]


def _pair(selection: JsonObject) -> JsonObject:
    return object_rows(selection["rows"])[0]


def _project(source: JsonObject, spec: JsonObject, case: JsonObject | None = None) -> JsonObject:
    return dict(
        project_seips(source, spec, expected_fingerprint=fingerprint(source), timeline_case=case)
    )


def test_existing_source_and_literal_selection_survive_deterministically_without_mutation() -> None:
    view = _view()
    selection = _selection(view)
    before = deepcopy((view, selection))
    report = render_change_analysis_comparison(view, selection)
    assert render_change_analysis_comparison(view, selection) == report
    assert (view, selection) == before
    reading = require_object(view["reading"], context="reading")
    assert _context(report) == {
        **{
            key: reading[key]
            for key in (
                "canonical_record",
                "method_spec",
                "presentation",
                "source_profile",
                "timeline_case",
                "timeline",
            )
        },
        "selection": selection,
    }
    identities = dict(_table_rows(report, "Source identity"))
    for label, key in (
        ("Canonical record fingerprint", "record_fingerprint"),
        ("Source input fingerprint", "input_fingerprint"),
        ("Source view fingerprint", "view_fingerprint"),
    ):
        assert identities[label] == view[key]
    assert identities["Selection fingerprint"] == fingerprint(selection)
    assert OBSERVATION_LIMITATION in report
    assert "No D2 event clocks are supplied" in report
    assert "action effectiveness" in report
    assert "## Inherited source limitations" in report


@pytest.mark.parametrize(
    ("kind", "source_view"),
    [("prior", "as_done"), ("typical", "as_done"), ("designed", "as_imagined")],
)
def test_baseline_kind_does_not_redefine_seips_view_or_require_a_comparison_edge(
    kind: str, source_view: str
) -> None:
    source, spec, _ = fixture_2_0()
    object_rows(spec["snapshots"])[1]["view"] = source_view
    spec["relations"] = [
        row for row in object_rows(spec["relations"]) if row["kind"] != "comparison"
    ]
    view = _project(source, spec)
    selection = _selection(view)
    _baseline(selection)["kind"] = kind
    report = render_change_analysis_comparison(view, selection)
    contexts = {row[0]: row for row in _table_rows(report, "Incident and named baselines")}
    assert contexts["incident designation"][3] == "as_done"
    assert contexts["baseline design-plan"][3] == source_view
    assert "declared kind: " + kind in contexts["baseline design-plan"][1]
    assert _context(report)["method_spec"] == spec
    assert all(row["kind"] != "comparison" for row in object_rows(spec["relations"]))
    assert "not temporal proof" in report


def test_multiple_baselines_repeated_pairs_and_source_attribution_remain_separate() -> None:
    source, spec, _ = fixture_2_0()
    done = object_rows(spec["snapshots"])[0]
    spec["snapshots"] = [
        *object_rows(spec["snapshots"]),
        {**done, "id": "earlier", "author_role_id": "rvb", "basis_statement_ids": ["ctr"]},
    ]
    tool = next(row for row in object_rows(spec["placements"]) if row["id"] == "tool")
    tool["uncertainty"] = "Original source placement uncertainty remains."
    spec["placements"] = [
        *object_rows(spec["placements"]),
        {**tool, "id": "tool-earlier", "snapshot_id": "earlier"},
    ]
    view = _project(source, spec)
    selection = _selection(view)
    incident = require_object(selection["incident"], context="incident")
    incident["author_role_id"] = "rvb"
    original_baseline = _baseline(selection)
    selection["baselines"] = [
        original_baseline,
        *[
            {
                **original_baseline,
                "id": kind,
                "label": "Supplied " + kind + " baseline",
                "kind": kind,
                "snapshot_id": "earlier",
                "author_role_id": "rva" if kind == "prior" else "rvb",
            }
            for kind in ("prior", "typical")
        ],
    ]
    original_pair = _pair(selection)
    selection["rows"] = [
        *object_rows(selection["rows"]),
        *[
            {
                **original_pair,
                "id": "tool-" + kind,
                "baseline_id": kind,
                "baseline_placement_id": "tool-earlier",
            }
            for kind in ("prior", "typical")
        ],
    ]
    report = render_change_analysis_comparison(view, selection)
    assert len(_table_rows(report, "Incident and named baselines")) == 4
    assert len(_table_rows(report, "Selected placement pairs")) == 6
    claims = {row[0]: row for row in _table_rows(report, "Selection attribution")}
    assert claims["incident designation"][1] == "rvb"
    assert claims["pair tool-account-a"][1:4] == ["rva", '["tol"]', '["ctr"]']
    assert claims["pair tool-account-b"][1:4] == ["rvb", '["ctr"]', '["tol"]']
    original = {row[0]: row for row in _table_rows(report, "Original source attribution")}
    assert original["snapshot done"][1:3] == ["rva", "[]"]
    assert original["placement tool"][3] == tool["uncertainty"]
    pair_rows = {row[0]: row for row in _table_rows(report, "Selected placement pairs")}
    for key in ("tool-account-a; baseline design-plan", "tool-account-b; baseline design-plan"):
        assert "factor_id: ftl" in pair_rows[key][1]
        assert "factor_id: ftl" in pair_rows[key][2]
        assert "no comparison verdict computed" in pair_rows[key][-1]
    assert "not independent evidence" in report
    assert _context(report)["selection"] == selection


@pytest.mark.parametrize("side", ["incident_placement_id", "baseline_placement_id"])
@pytest.mark.parametrize("assessments", [[], ["tol"]])
def test_a_null_side_stays_unresolved_even_with_supplied_assessment(
    side: str, assessments: list[str]
) -> None:
    view = _view()
    selection = _selection(view)
    pair = _pair(selection)
    pair[side] = None
    pair["assessment_statement_ids"] = assessments
    selection["rows"] = [pair]
    report = render_change_analysis_comparison(view, selection)
    row = _table_rows(report, "Selected placement pairs")[0]
    assert row[3] == json.dumps(assessments)
    assert "Unresolved: one side has no selected placement." in row[4]
    assert "no comparison verdict computed" not in row[4]
    assert "No placement selected; unresolved" in row[1 if side == "incident_placement_id" else 2]
    assert ("Unassessed" in row[4]) == (not assessments)


def test_empty_pairs_and_missing_basis_remain_explicit_without_an_absence_finding() -> None:
    view = _view()
    selection = _selection(view)
    selection["rows"] = []
    _baseline(selection)["basis_statement_ids"] = []
    report = render_change_analysis_comparison(view, selection)
    assert "No pairs selected. This does not establish that no differences exist." in report
    assert (
        "An empty basis list leaves this selection unassessed against supporting statements."
        in report
    )
    assert _context(report)["selection"] == selection


def test_withdrawal_review_exclusion_contrary_evidence_and_recording_times_are_readable() -> None:
    view = _view()
    selection = _selection(view)
    _baseline(selection)["counterevidence_statement_ids"] = ["ctr"]
    report = render_change_analysis_comparison(view, selection)
    statements = {
        row[0]: row for row in _table_rows(report, "Selected statement and source context")
    }
    assert statements["tol"][1] == "hypothesis"
    assert statements["tol"][2] == "Synthetic queue availability is uncertain."
    assert "withdrawn: true" in statements["tol"][3]
    assert '"review_state": "reviewed"' in statements["tol"][3]
    assert '"recorded_at": "2026-12-20T00:10:00Z"' in statements["tol"][3]
    assert "withdrawn: not supplied" in statements["ctr"][3]
    assert "screening_state: excluded" in statements["ctr"][4]
    assert "late: true" in statements["ctr"][4]
    relationships = _table_rows(report, "Directly related canonical relationships")
    assert relationships == [
        ["ev-ctr", "contradicts", "tol", "Two original synthetic accounts disagree."]
    ]
    related_section = html.unescape(
        report.split("## Directly related canonical relationships\n", 1)[1].split("\n## ", 1)[0]
    )
    assert "custody_state: withdrawn" in related_section
    assert "Another synthetic account describes an available queue." in related_section
    side_rows = {
        row[0]: row for row in _table_rows(report, "Per-side source and recording context")
    }
    assert (
        "source src-tol; statement recorded_at 2026-12-20T00:10:00Z"
        in side_rows["pair tool-account-a / incident"][3]
    )
    assert "Recording and source acquisition dates are not observation windows." in report
    stored_record = require_object(_context(report)["canonical_record"], context="record")
    assert object_rows(stored_record["actions"])[0]["effectiveness_state"] == "ineffective"


def test_optional_d2_clocks_and_full_input_are_retained_without_new_observation_windows() -> None:
    source, spec, case = fixture_3_0()
    view = _project(source, spec, case)
    selection = _selection(view)
    require_object(selection["incident"], context="incident")["snapshot_id"] = "service"
    baseline = _baseline(selection)
    baseline.update(snapshot_id="home-before", kind="prior", label="Supplied earlier home context")
    pair = _pair(selection)
    pair.update(
        incident_placement_id="person-service",
        baseline_placement_id="person-home",
        assessment_statement_ids=[],
    )
    selection["rows"] = [pair]
    report = render_change_analysis_comparison(view, selection)
    reading = require_object(view["reading"], context="reading")
    timeline = require_object(reading["timeline"], context="timeline")
    assert _context(report)["timeline_case"] == case
    assert _context(report)["timeline"] == timeline
    events = {str(row["id"]): row for row in object_rows(timeline["events"])}
    clocks = _table_rows(report, "Supplied D2 clocks")
    assert {row[0] for row in clocks} == {"home-before", "service"}
    for row in clocks:
        event = events[row[2]]
        assert json.loads(row[3]) == event["event_time"]
        assert json.loads(row[4]) == event["recording_time"]
        assert json.loads(row[5]) == event["availability"]
    assert "They are not snapshot observation windows." in report
    assert (
        "Step order, interfaces and display_order are not additional temporal evidence." in report
    )
    assert "snapshot_observed_at" not in report
    assert "observation_start" not in report
    assert _context(report)["method_spec"] == spec


def test_outcome_without_a_statement_retains_its_direct_evidence_and_source_dates() -> None:
    source, spec, _ = fixture_2_0()
    source["outcomes"] = [
        {
            "outcome_id": "observed-outcome",
            "kind": "balancing",
            "status": "harm_detected",
            "evidence_ids": ["ev-ctr"],
        }
    ]
    outcome = next(row for row in object_rows(spec["placements"]) if row["id"] == "outcome")
    outcome["canonical_id"] = "observed-outcome"
    spec["placements"] = [
        *object_rows(spec["placements"]),
        {**outcome, "id": "outcome-plan", "snapshot_id": "plan"},
    ]
    view = _project(source, spec)
    selection = _selection(view)
    pair = _pair(selection)
    pair.update(
        incident_placement_id="outcome",
        baseline_placement_id="outcome-plan",
        assessment_statement_ids=[],
    )
    selection["rows"] = [pair]
    report = render_change_analysis_comparison(view, selection)
    evidence = _table_rows(report, "Selected outcome evidence")[0]
    assert evidence[0] == "ev-ctr"
    assert "custody_state: withdrawn" in evidence[1]
    assert "Another synthetic account describes an available queue." in evidence[1]
    assert "screening_state: excluded" in evidence[2]
    assert "late: true" in evidence[2]
    sides = {row[0]: row for row in _table_rows(report, "Per-side source and recording context")}
    for side in ("incident", "baseline"):
        assert (
            "Outcome evidence ev-ctr; source src-ctr; source acquired_at 2026-12-20T00:00:00Z"
            in sides["pair tool-account-a / " + side][3]
        )
    assert _context(report)["canonical_record"] == source
    assert OBSERVATION_LIMITATION in report


def test_literal_markdown_unicode_dates_and_source_array_order_survive() -> None:
    source, spec, _ = fixture_2_0()
    content = "Synthetic observation dated 2026-01-01 | <em>Δ</em> [note](https://example.invalid) & `literal`\r\nnext\tline"
    statement = next(
        row for row in object_rows(source["statements"]) if row["statement_id"] == "tol"
    )
    statement["text"] = content
    source["statements"] = list(reversed(object_rows(source["statements"])))
    view = _project(source, spec)
    selection = _selection(view)
    label = "Design | <b>δ</b> & [source](https://example.invalid)\n```"
    _baseline(selection)["label"] = label
    report = render_change_analysis_comparison(view, selection)
    section = report.split("## Incident and named baselines\n", 1)[1].split("\n## ", 1)[0]
    assert "<b>" not in section
    assert "[source]" not in section
    assert "```" not in section
    assert "&#124;" in section
    baseline_row = next(
        row
        for row in _table_rows(report, "Incident and named baselines")
        if row[0] == "baseline design-plan"
    )
    assert baseline_row[1].startswith(label.replace("\n", "<br>"))
    displayed = {
        row[0]: row for row in _table_rows(report, "Selected statement and source context")
    }
    assert displayed["tol"][2] == content.replace("\r\n", "<br>")
    assert "2026-12-20T00:10:00Z" in displayed["tol"][3]
    assert _context(report)["canonical_record"] == source
    assert _context(report)["selection"] == selection
    assert OBSERVATION_LIMITATION in report


@pytest.mark.parametrize("field", ["mermaid", "bindings", "limitations", "data_class"])
@pytest.mark.parametrize("rehash", [False, True])
def test_source_changes_fail_complete_replay_even_after_rehash(field: str, *, rehash: bool) -> None:
    view = _view()
    selection = _selection(view)
    reading = require_object(view["reading"], context="reading")
    if field == "bindings":
        object_rows(reading["bindings"])[0]["display_label"] = "Changed source interpretation"
    elif field == "mermaid":
        view[field] = str(view[field]) + "\n"
    elif field == "limitations":
        view[field] = []
    else:
        view[field] = "private"
    if rehash:
        view["reading_json"] = canonical_bytes(reading).decode("utf-8")
        view["view_fingerprint"] = fingerprint(
            {
                key: value
                for key, value in view.items()
                if key not in {"reading", "view_fingerprint"}
            }
        )
        selection["source_view_fingerprint"] = view["view_fingerprint"]
    with pytest.raises(ValueError, match="requires a replay-valid SEIPS source view"):
        render_change_analysis_comparison(view, selection)


@pytest.mark.parametrize("value", [None, [], {"method": "bowtie"}, {"method": "seips"}])
def test_invalid_source_is_rejected_before_selection_validation(value: object) -> None:
    with pytest.raises(ValueError, match="requires a replay-valid SEIPS source view"):
        render_change_analysis_comparison(value, None)


@pytest.mark.parametrize(
    ("target", "key", "value", "error"),
    [
        (
            "selection",
            "schema_version",
            "change-comparison-selection-2",
            "unsupported change comparison selection version",
        ),
        (
            "selection",
            "source_view_fingerprint",
            "sha256:stale",
            "selection source view fingerprint mismatch",
        ),
        ("selection", "extra", True, "selection fields are invalid or incomplete"),
        ("incident", "extra", True, "incident fields are invalid or incomplete"),
        ("incident", "snapshot_id", "unknown", "incident references an unknown snapshot"),
        ("incident", "author_role_id", "tol", "unknown or wrong-type canonical roles reference"),
        (
            "baseline",
            "snapshot_id",
            "done",
            "baseline must name a known snapshot distinct from the incident",
        ),
        (
            "baseline",
            "snapshot_id",
            "unknown",
            "baseline must name a known snapshot distinct from the incident",
        ),
        ("baseline", "kind", "before", "baseline kind must be prior, typical or designed"),
        ("baseline", "label", "  ", "baseline label must be non-empty bounded text"),
        (
            "baseline",
            "basis_statement_ids",
            ["pat"],
            "unknown or wrong-type canonical statements reference",
        ),
        (
            "baseline",
            "counterevidence_statement_ids",
            ["missing"],
            "unknown or wrong-type canonical statements reference",
        ),
        ("baseline", "uncertainty", None, "uncertainty must be non-empty bounded text"),
        ("baseline", "observed_at", "2026-01-01", "baseline fields are invalid or incomplete"),
        ("pair", "baseline_id", "unknown", "pair references an unknown baseline"),
        (
            "pair",
            "incident_placement_id",
            "tool-plan",
            "placement must belong to its designated snapshot",
        ),
        (
            "pair",
            "baseline_placement_id",
            "tool",
            "placement must belong to its designated snapshot",
        ),
        (
            "pair",
            "incident_placement_id",
            "unknown",
            "placement must belong to its designated snapshot",
        ),
        (
            "pair",
            "baseline_placement_id",
            "process-plan",
            "paired placements must have the same supplied kind",
        ),
        (
            "pair",
            "assessment_statement_ids",
            ["pat"],
            "unknown or wrong-type canonical statements reference",
        ),
        (
            "pair",
            "assessment_statement_ids",
            ["tol", "tol"],
            "assessment_statement_ids contains duplicate identifiers",
        ),
        (
            "pair",
            "basis_statement_ids",
            ["tol", "tol"],
            "basis_statement_ids contains duplicate identifiers",
        ),
        (
            "pair",
            "counterevidence_statement_ids",
            "ctr",
            "counterevidence_statement_ids must be a bounded array",
        ),
        ("pair", "verdict", "different", "pair row fields are invalid or incomplete"),
    ],
)
def test_selection_rejects_unsupported_shapes_and_wrong_typed_membership(
    target: str, key: str, value: object, error: str
) -> None:
    view = _view()
    selection = _selection(view)
    targets = {
        "selection": selection,
        "incident": require_object(selection["incident"], context="incident"),
        "baseline": _baseline(selection),
        "pair": _pair(selection),
    }
    targets[target][key] = value
    with pytest.raises(ValueError, match=error):
        render_change_analysis_comparison(view, selection)


def test_both_null_empty_baselines_duplicate_rows_and_omitted_fields_are_rejected() -> None:
    view = _view()
    selection = _selection(view)
    _pair(selection).update(incident_placement_id=None, baseline_placement_id=None)
    with pytest.raises(ValueError, match="a pair must select at least one placement"):
        render_change_analysis_comparison(view, selection)
    selection = _selection(view)
    selection["baselines"] = []
    with pytest.raises(ValueError, match="at least one explicit baseline is required"):
        render_change_analysis_comparison(view, selection)
    for collection, error in (
        ("baselines", "duplicate baseline id"),
        ("rows", "duplicate pair row id"),
    ):
        selection = _selection(view)
        selection[collection] = [object_rows(selection[collection])[0]] * 2
        with pytest.raises(ValueError, match=error):
            render_change_analysis_comparison(view, selection)
    selection = _selection(view)
    del _pair(selection)["baseline_placement_id"]
    with pytest.raises(ValueError, match="pair row fields are invalid or incomplete"):
        render_change_analysis_comparison(view, selection)


def test_overlapping_supplied_basis_and_counterevidence_are_not_reconciled() -> None:
    view = _view()
    selection = _selection(view)
    _pair(selection)["counterevidence_statement_ids"] = ["tol"]
    report = render_change_analysis_comparison(view, selection)
    row = next(
        row
        for row in _table_rows(report, "Selection attribution")
        if row[0] == "pair tool-account-a"
    )
    assert row[2:4] == ['["tol"]', '["tol"]']
    assert _context(report)["selection"] == selection


@pytest.mark.parametrize(
    ("collection", "limit", "error"),
    [
        ("baselines", MAX_NODES, "baseline must be a bounded array"),
        ("rows", MAX_EDGES, "pair row must be a bounded array"),
    ],
)
def test_declaration_count_limits_fail_without_truncation(
    collection: str, limit: int, error: str
) -> None:
    view = _view()
    selection = _selection(view)
    first = object_rows(selection[collection])[0]
    selection[collection] = [
        {**first, "id": "declaration-" + str(index)} for index in range(limit + 1)
    ]
    with pytest.raises(ValueError, match=error):
        render_change_analysis_comparison(view, selection)


def test_statement_and_input_byte_limits_are_explicit() -> None:
    view = _view()
    selection = _selection(view)
    _pair(selection)["assessment_statement_ids"] = ["tol"] * (MAX_EDGES + 1)
    with pytest.raises(ValueError, match="assessment_statement_ids must be a bounded array"):
        render_change_analysis_comparison(view, selection)
    selection = _selection(view)
    selection["extra"] = "x" * MAX_VIEW_BYTES
    with pytest.raises(
        ValueError, match="change comparison selection exceeds the representation byte limit"
    ):
        render_change_analysis_comparison(view, selection)


def test_complete_markdown_over_actual_two_mib_limit_fails_instead_of_dropping_context() -> None:
    view = _view()
    selection = _selection(view)
    pair = _pair(selection)
    selection["rows"] = [
        {**pair, "id": "pair-" + str(index), "uncertainty": "<>|&" * 1024} for index in range(100)
    ]
    assert len(json.dumps(selection).encode("utf-8")) < MAX_VIEW_BYTES
    with pytest.raises(
        ValueError, match="change comparison Markdown exceeds the representation byte limit"
    ):
        render_change_analysis_comparison(view, selection)


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        (b'{"schema_version":1,"schema_version":2}', "duplicate object key"),
        (b"{", "Expecting property name"),
        (b"\xff", "utf-8"),
        (b'{"unbounded":NaN}', "finite UTF-8 JSON"),
        (b" " * (MAX_VIEW_BYTES + 1), "input file exceeds"),
    ],
)
def test_cli_invalid_local_selection_has_no_partial_stdout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], payload: bytes, error: str
) -> None:
    selection_path = tmp_path / "selection.json"
    selection_path.write_bytes(payload)
    assert main([str(EXAMPLES / "canonical/seips_2_0.json"), str(selection_path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert error in captured.err


def test_cli_missing_file_and_semantic_failure_do_not_emit_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(tmp_path), str(EXAMPLE_SELECTION)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "readable regular file" in captured.err
    selection = _selection(_view())
    selection["source_view_fingerprint"] = "sha256:stale"
    path = tmp_path / "selection.json"
    path.write_text(json.dumps(selection), encoding="utf-8")
    assert main([str(EXAMPLES / "canonical/seips_2_0.json"), str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "source view fingerprint mismatch" in captured.err


def test_committed_example_is_reproducible_through_the_public_module_cli() -> None:
    assert verify_seips_view(_view())
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.investigation_change_comparison",
            str(EXAMPLES / "canonical/seips_2_0.json"),
            str(EXAMPLE_SELECTION),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.stderr == ""
    assert result.stdout == EXAMPLE_REPORT.read_text(encoding="utf-8")
    assert result.stdout == render_change_analysis_comparison(_view(), _selection(_view()))
