from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import cast

import pytest

from tools.diagram_inventory import (
    METHODS,
    TEMPLATE_SYNTAX,
    InventoryError,
    build_inventory,
    main,
)

SKILL = Path("skills/rca-investigation")


def _repository(root: Path) -> Path:
    manifest_files: list[dict[str, str]] = []
    for method in METHODS:
        path = root / SKILL / "references/methods" / method.guide
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Synthetic guide {method.slug}\n", encoding="utf-8")
    for name, keyword in TEMPLATE_SYNTAX.items():
        path = root / SKILL / "assets/templates/mermaid" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        content = f"%% Synthetic diagram\n{keyword} LR\n    A --> B\n"
        if keyword in {"mindmap", "timeline", "quadrantChart"}:
            content = f"%% Synthetic diagram\n{keyword}\n"
        path.write_bytes(content.encode("utf-8"))
        manifest_files.append(
            {
                "path": f"assets/templates/mermaid/{name}",
                "sha256": hashlib.sha256(content.encode()).hexdigest(),
                "status": "admitted_portable_draft",
            }
        )
    manifest = {
        "schema_version": "1.0",
        "admission": "portable_draft_only",
        "revision": "synthetic-test",
        "files": manifest_files,
    }
    path = root / SKILL / "assets/template-admission.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return root


def _mutate_manifest(root: Path, change: str) -> None:
    path = root / SKILL / "assets/template-admission.json"
    data = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    if change == "status":
        data["admission"] = "unverified"
    elif change == "duplicate":
        files = cast(list[dict[str, object]], data["files"])
        files.append(dict(files[0]))
    elif change == "missing":
        files = cast(list[dict[str, object]], data["files"])
        files.pop()
    elif change == "duplicate-key":
        path.write_text('{"schema_version":"1.0","schema_version":"1.0"}', encoding="utf-8")
        return
    path.write_text(json.dumps(data), encoding="utf-8")


def test_inventory_reports_current_methods_templates_and_status(tmp_path: Path) -> None:
    report = build_inventory(_repository(tmp_path))
    assert report["schema_version"] == "diagram-inventory-1.0"
    assert report["admission_revision"] == "synthetic-test"
    assert len(report["methods"]) == 14
    assert len(report["templates"]) == 12
    assert report["native_diagram_claim"] == "not-established"
    assert any(t["role"] == "workflow" for t in report["templates"])
    assert all(t["status"] == "admitted_portable_draft" for t in report["templates"])
    assert all(t["syntax_checked"] for t in report["templates"])


def test_inventory_is_stably_sorted(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    a = build_inventory(root)
    b = build_inventory(root)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert [t["name"] for t in a["templates"]] == sorted(TEMPLATE_SYNTAX)


@pytest.mark.parametrize(
    ("fault", "message"),
    [
        ("status", "not admitted"),
        ("duplicate", "duplicate admitted template"),
        ("missing", "missing admitted template"),
        ("duplicate-key", "duplicate JSON key"),
    ],
)
def test_rejects_invalid_admission_manifest(tmp_path: Path, fault: str, message: str) -> None:
    root = _repository(tmp_path)
    _mutate_manifest(root, fault)
    with pytest.raises(InventoryError, match=message):
        build_inventory(root)


def test_rejects_modified_rendering_bytes(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/templates/mermaid/accimap-levels.mmd"
    path.write_text("flowchart LR\n    A-->C\n", encoding="utf-8")
    with pytest.raises(InventoryError, match="digest mismatch"):
        build_inventory(root)


def test_rejects_wrong_mermaid_keyword_even_with_valid_digest(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/templates/mermaid/accimap-levels.mmd"
    content = "timeline\n    title Not an AcciMap fallback\n"
    path.write_bytes(content.encode("utf-8"))
    manifest = root / SKILL / "assets/template-admission.json"
    data = cast(dict[str, object], json.loads(manifest.read_text(encoding="utf-8")))
    files = cast(list[dict[str, object]], data["files"])
    for item in files:
        item_path = item.get("path")
        if isinstance(item_path, str) and item_path.endswith("accimap-levels.mmd"):
            item["sha256"] = hashlib.sha256(content.encode()).hexdigest()
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(InventoryError, match="Mermaid keyword drift"):
        build_inventory(root)


def test_rejects_unregistered_template(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    (root / SKILL / "assets/templates/mermaid/new-diagram.mmd").write_text(
        "flowchart LR\n", encoding="utf-8"
    )
    with pytest.raises(InventoryError, match="unregistered Mermaid file"):
        build_inventory(root)


def test_rejects_missing_method_guide(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    (root / SKILL / "references/methods/accimap.md").unlink()
    with pytest.raises(InventoryError, match="missing method guide"):
        build_inventory(root)


def test_cli_returns_json_and_zero_exit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repository(tmp_path)
    assert main([str(root)]) == 0
    decoded = cast(dict[str, object], json.loads(capsys.readouterr().out))
    assert decoded["schema_version"] == "diagram-inventory-1.0"


def test_cli_fails_closed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path)]) == 1
    assert "missing" in capsys.readouterr().err


def test_actual_admitted_method_and_template_inventory() -> None:
    from tools.diagram_inventory import ROOT

    report = build_inventory(ROOT)
    assert len(report["methods"]) == 14
    assert len(report["templates"]) == 12
    assert report["admission_revision"] != "synthetic-test"


def test_synthetic_manifest_hashes_are_byte_stable(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    manifest_path = root / SKILL / "assets/template-admission.json"
    decoded = cast(dict[str, object], json.loads(manifest_path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], decoded["files"])
    for entry in entries:
        path_value = entry.get("path")
        digest = entry.get("sha256")
        assert isinstance(path_value, str)
        assert isinstance(digest, str)
        data = (root / SKILL / path_value).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest


@pytest.mark.parametrize("raw", [b"{", b"\xff"])
def test_rejects_malformed_manifest_json_and_encoding(tmp_path: Path, raw: bytes) -> None:
    root = _repository(tmp_path)
    (root / SKILL / "assets/template-admission.json").write_bytes(raw)
    with pytest.raises(InventoryError, match="invalid template admission manifest"):
        build_inventory(root)


@pytest.mark.parametrize("value", [None, [], "not-an-object"])
def test_manifest_root_must_be_an_object(tmp_path: Path, value: object) -> None:
    root = _repository(tmp_path)
    (root / SKILL / "assets/template-admission.json").write_text(
        json.dumps(value), encoding="utf-8"
    )
    with pytest.raises(InventoryError, match="manifest must be a JSON object"):
        build_inventory(root)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("schema_version", "2.0", "unsupported manifest schema version"),
        ("schema_version", 1, "unsupported manifest schema version"),
        ("revision", None, "missing manifest revision"),
        ("revision", "", "missing manifest revision"),
        ("revision", 1, "missing manifest revision"),
        ("files", None, "invalid manifest files"),
        ("files", {}, "invalid manifest files"),
        ("files", "templates", "invalid manifest files"),
    ],
)
def test_manifest_requires_supported_version_revision_and_file_list(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    manifest[field] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match=message):
        build_inventory(root)


@pytest.mark.parametrize("entry", [None, "not-an-entry", []])
def test_manifest_entries_must_be_objects(tmp_path: Path, entry: object) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    manifest["files"] = [entry]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match="entry must be a JSON object"):
        build_inventory(root)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", None),
        ("status", "proposed-not-implemented"),
        ("sha256", None),
        ("sha256", 42),
        ("sha256", "a" * 63),
        ("sha256", "g" * 64),
        ("sha256", "A" * 64),
    ],
)
def test_template_requires_admitted_status_and_exact_digest_encoding(
    tmp_path: Path, field: str, value: object
) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], manifest["files"])
    entries[0][field] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match="unadmitted or invalid template"):
        build_inventory(root)


@pytest.mark.parametrize("filename", ["../outside.mmd", "nested/file.mmd", "nested\\file.mmd"])
def test_template_path_cannot_escape_the_registered_flat_directory(
    tmp_path: Path, filename: str
) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], manifest["files"])
    entries[0]["path"] = f"assets/templates/mermaid/{filename}"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match="invalid Mermaid template path"):
        build_inventory(root)


@pytest.mark.parametrize("replacement", [None, "assets/templates/markdown/synthetic.md"])
def test_non_mermaid_path_cannot_replace_required_template_admission(
    tmp_path: Path, replacement: object
) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], manifest["files"])
    entries[0]["path"] = replacement
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match="missing admitted template"):
        build_inventory(root)


def test_unrelated_admitted_asset_does_not_promote_diagram_support(tmp_path: Path) -> None:
    root = _repository(tmp_path)
    before = build_inventory(root)
    relative = "assets/templates/markdown/synthetic.md"
    other = root / SKILL / relative
    other.parent.mkdir(parents=True)
    raw = b"# Synthetic non-diagram template\n"
    other.write_bytes(raw)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], manifest["files"])
    entries.append(
        {
            "path": relative,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "status": "admitted_portable_draft",
        }
    )
    path.write_text(json.dumps(manifest), encoding="utf-8")
    after = build_inventory(root)
    assert after == before
    assert after["native_diagram_claim"] == "not-established"
    assert all(item["status"] == "proposed-not-implemented" for item in after["proposed_diagrams"])


@pytest.mark.parametrize("replacement", ["missing", "directory"])
def test_admitted_template_requires_an_actual_file(tmp_path: Path, replacement: str) -> None:
    root = _repository(tmp_path)
    path = root / SKILL / "assets/templates/mermaid/accimap-levels.mmd"
    path.unlink()
    if replacement == "directory":
        path.mkdir()
    with pytest.raises(InventoryError, match="missing Mermaid file"):
        build_inventory(root)


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (b"\xff", "invalid template UTF-8"),
        (b"", "Mermaid keyword drift"),
        (b"\n  %% Synthetic comment only\n\t%% No diagram body\n", "Mermaid keyword drift"),
    ],
)
def test_valid_digest_does_not_admit_invalid_encoding_or_absent_keyword(
    tmp_path: Path, raw: bytes, message: str
) -> None:
    root = _repository(tmp_path)
    relative = "assets/templates/mermaid/accimap-levels.mmd"
    (root / SKILL / relative).write_bytes(raw)
    path = root / SKILL / "assets/template-admission.json"
    manifest = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    entries = cast(list[dict[str, object]], manifest["files"])
    matching = [entry for entry in entries if entry["path"] == relative]
    assert len(matching) == 1
    matching[0]["sha256"] = hashlib.sha256(raw).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(InventoryError, match=message):
        build_inventory(root)
