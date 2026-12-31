"""Tests for the FAW18 / R07 derived capability status view."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.capability_status_view import (
    STATUS_AXES,
    build_capability_status_view,
    main,
    render_status_markdown,
)
from tools.json_shapes import JsonObject, is_array, object_rows


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _entries_map(view: JsonObject) -> dict[tuple[str, str], JsonObject]:
    rows = object_rows(view.get("entries"))
    result: dict[tuple[str, str], JsonObject] = {}
    for row in rows:
        item_id = row.get("id")
        source = row.get("source_registry")
        assert isinstance(item_id, str)
        assert isinstance(source, str)
        result[(item_id, source)] = row
    return result


def _warnings_list(view: JsonObject) -> list[str]:
    raw = view.get("warnings")
    assert is_array(raw)
    out: list[str] = []
    for item in raw:
        assert isinstance(item, str)
        out.append(item)
    return out


def _seed_minimal_repo(root: Path) -> None:
    _write_json(
        root / "conductor" / "capability-profiles.json",
        {
            "schema_version": "1.0",
            "default_profile": "core",
            "profiles": [
                {
                    "id": "core",
                    "class": "core",
                    "status": "implemented",
                    "default": True,
                    "owner_track": 0,
                },
                {
                    "id": "documents-ocr",
                    "class": "optional",
                    "status": "planned",
                    "default": False,
                    "owner_track": 6,
                },
                {
                    "id": "jurisdiction-nsw",
                    "class": "optional",
                    "status": "blocked",
                    "default": False,
                    "owner_track": 4,
                    "implementation": {
                        "entrypoint": "conductor/jurisdictions/registry.json",
                        "support_scope": "transition pending verification",
                    },
                },
            ],
        },
    )
    _write_json(
        root / "evaluation" / "runtime-lab" / "registry.json",
        {
            "schema_version": "1.0",
            "runtimes": [
                {
                    "id": "llama-cpp",
                    "support_state": "installed_unmeasured",
                    "interface": "generation",
                    "freshness_date": "2026-08-29",
                },
                {
                    "id": "openvino",
                    "support_state": "unavailable",
                    "interface": "generation-and-embedding",
                    "freshness_date": "2026-08-29",
                },
            ],
        },
    )
    _write_json(
        root / "evaluation" / "multimodal" / "registry.json",
        {
            "schema_version": "1.0",
            "registry_version": "0.1.0",
            "profiles": [
                {
                    "id": "documents-ocr",
                    "modality": "document",
                    "framework": "Docling",
                    "revision": "Docling 2.123.1",
                    "status": "contract_only",
                    "task": "synthetic ingestion and provenance contract",
                    "exclusions": ["clinical interpretation", "diagnosis"],
                },
            ],
        },
    )


def test_derives_distinct_axes_and_missing_evidence_is_unknown(tmp_path: Path) -> None:
    _seed_minimal_repo(tmp_path)

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")

    assert view["schema_version"] == "1.0"
    assert view["derived_only"] is True
    assert view["as_of_date"] == "2026-12-31"
    assert view["model_qualification"] == "unqualified"
    digest = view["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    assert len(digest) == 71

    by_id_and_registry = _entries_map(view)

    core = by_id_and_registry[("core", "conductor/capability-profiles.json")]
    assert core["implementation_state"] == "implemented"
    for axis in (
        "release_state",
        "synthetic_test_state",
        "benchmark_state",
        "workflow_state",
        "operational_state",
    ):
        assert core[axis] == "unknown"
    assert core["as_of_date"] == "2026-12-31"
    assert core["owner_track"] == 0

    planned = by_id_and_registry[("documents-ocr", "conductor/capability-profiles.json")]
    assert planned["implementation_state"] == "planned"
    assert planned["operational_state"] == "unknown"

    blocked = by_id_and_registry[("jurisdiction-nsw", "conductor/capability-profiles.json")]
    assert blocked["implementation_state"] == "blocked"
    config = blocked["configuration"]
    assert isinstance(config, str)
    assert "transition pending verification" in config

    llama = by_id_and_registry[("llama-cpp", "evaluation/runtime-lab/registry.json")]
    assert llama["implementation_state"] == "installed_unmeasured"
    assert llama["as_of_date"] == "2026-08-29"
    assert llama["synthetic_test_state"] == "unknown"

    mm = by_id_and_registry[("documents-ocr", "evaluation/multimodal/registry.json")]
    assert mm["implementation_state"] == "contract_only"
    assert mm["task"] == "synthetic ingestion and provenance contract"
    assert mm["exclusions"] == ["clinical interpretation", "diagnosis"]
    assert mm["benchmark_state"] == "unknown"


def test_receipts_populate_only_matching_axes_and_never_promote_operational(
    tmp_path: Path,
) -> None:
    _seed_minimal_repo(tmp_path)
    receipts: dict[str, dict[str, object]] = {
        "core": {
            "release_state": "released",
            "synthetic_test_state": "passed",
            "receipt_ref": "receipts/core-20261231.json",
            "task": "core evidence validation",
            "exclusions": ["clinical use"],
        },
        "llama-cpp": {
            "benchmark_state": "negative",
            "invalid_axis": "should_be_ignored",
            "workflow_state": 123,
        },
    }

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31", receipts=receipts)
    by_id_and_registry = _entries_map(view)

    core = by_id_and_registry[("core", "conductor/capability-profiles.json")]
    assert core["release_state"] == "released"
    assert core["synthetic_test_state"] == "passed"
    assert core["benchmark_state"] == "unknown"
    assert core["workflow_state"] == "unknown"
    assert core["operational_state"] == "unknown"
    evidence_refs = core["evidence_refs"]
    assert is_array(evidence_refs)
    assert "receipts/core-20261231.json" in evidence_refs
    assert core["exclusions"] == ["clinical use"]

    llama = by_id_and_registry[("llama-cpp", "evaluation/runtime-lab/registry.json")]
    assert llama["benchmark_state"] == "negative"
    assert llama["workflow_state"] == "unknown"
    assert llama["operational_state"] == "unknown"
    assert any("workflow_state" in w for w in _warnings_list(view))


def test_digest_is_deterministic_and_excludes_nothing_material(tmp_path: Path) -> None:
    _seed_minimal_repo(tmp_path)
    first = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    second = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    assert first["digest"] == second["digest"]
    assert first == second

    changed = build_capability_status_view(
        tmp_path,
        as_of_date="2026-12-31",
        receipts={"core": {"synthetic_test_state": "passed"}},
    )
    assert changed["digest"] != first["digest"]


def test_missing_registry_file_yields_warning_not_crash(tmp_path: Path) -> None:
    _write_json(
        tmp_path / "conductor" / "capability-profiles.json",
        {"schema_version": "1.0", "profiles": [{"id": "core", "status": "implemented"}]},
    )

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    assert len(object_rows(view.get("entries"))) == 1
    warnings = _warnings_list(view)
    assert any("evaluation/runtime-lab/registry.json" in w for w in warnings)
    assert any("evaluation/multimodal/registry.json" in w for w in warnings)


def test_malformed_registry_entry_records_warning(tmp_path: Path) -> None:
    _write_json(
        tmp_path / "conductor" / "capability-profiles.json",
        {"schema_version": "1.0", "profiles": ["not-an-object", {"status": "implemented"}]},
    )

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    assert view["entries"] == []
    assert len(_warnings_list(view)) >= 2


def test_rejects_empty_as_of_date(tmp_path: Path) -> None:
    _seed_minimal_repo(tmp_path)
    with pytest.raises(ValueError, match="as_of_date"):
        build_capability_status_view(tmp_path, as_of_date="   ")


def test_render_status_markdown_includes_axes_and_entries(tmp_path: Path) -> None:
    _seed_minimal_repo(tmp_path)
    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    md = render_status_markdown(view)

    assert "# Derived Capability Status View (FAW18 / R07)" in md
    assert "`unknown`" in md
    assert "core" in md
    assert "llama-cpp" in md
    assert "documents-ocr" in md
    for axis in STATUS_AXES:
        assert axis.replace("_state", "").replace("_", " ") in md.lower()


def test_malformed_json_and_non_array_sections_warn_without_crashing(tmp_path: Path) -> None:
    bad = tmp_path / "conductor" / "capability-profiles.json"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text("{not valid json", encoding="utf-8")
    _write_json(tmp_path / "evaluation" / "runtime-lab" / "registry.json", ["not-an-object"])
    _write_json(tmp_path / "evaluation" / "multimodal" / "registry.json", {"profiles": "bad"})

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    assert view["entries"] == []
    assert len(_warnings_list(view)) == 3
    md = render_status_markdown(view)
    assert "## Warnings" in md
    assert "Failed to read" in md


def test_malformed_runtime_and_multimodal_rows_warn(tmp_path: Path) -> None:
    _write_json(tmp_path / "conductor" / "capability-profiles.json", {"profiles": "bad"})
    _write_json(
        tmp_path / "evaluation" / "runtime-lab" / "registry.json",
        {"runtimes": ["bad", {"support_state": "unavailable"}]},
    )
    _write_json(
        tmp_path / "evaluation" / "multimodal" / "registry.json",
        {"profiles": ["bad", {"status": "contract_only"}]},
    )

    view = build_capability_status_view(tmp_path, as_of_date="2026-12-31")
    assert view["entries"] == []
    assert len(_warnings_list(view)) == 5


def test_cli_outputs_json_and_markdown(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _seed_minimal_repo(tmp_path)

    rc_json = main(["--root", str(tmp_path), "--as-of-date", "2026-12-31", "--format", "json"])
    assert rc_json == 0
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["derived_only"] is True
    assert parsed["as_of_date"] == "2026-12-31"

    rc_md = main(["--root", str(tmp_path), "--as-of-date", "2026-12-31", "--format", "markdown"])
    assert rc_md == 0
    md = capsys.readouterr().out
    assert "# Derived Capability Status View (FAW18 / R07)" in md


def test_runs_against_real_repository_registries() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    view = build_capability_status_view(repo_root, as_of_date="2026-12-31")

    assert view["derived_only"] is True
    assert view["warnings"] == []
    entries = object_rows(view.get("entries"))
    assert len(entries) >= 20
    for entry in entries:
        assert entry["operational_state"] == "unknown"
        for axis in STATUS_AXES:
            value = entry[axis]
            assert isinstance(value, str)
            assert value
