"""Derive an inspectable capability status view from existing registries (FAW18 / R07).

This module is strictly read-only and never maintains a second registry. It projects
distinct evidence axes (release, implementation, synthetic test, benchmark, workflow,
and operational) directly from the existing repository registries and optional
supplied receipts. Missing or invalid evidence always resolves to ``"unknown"`` and
never promotes implementation or synthetic test states into workflow or operational
claims.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object

CAPABILITY_PROFILES_PATH: Final = "conductor/capability-profiles.json"
RUNTIME_LAB_REGISTRY_PATH: Final = "evaluation/runtime-lab/registry.json"
MULTIMODAL_REGISTRY_PATH: Final = "evaluation/multimodal/registry.json"

STATUS_AXES: Final[tuple[str, ...]] = (
    "release_state",
    "implementation_state",
    "synthetic_test_state",
    "benchmark_state",
    "workflow_state",
    "operational_state",
)

UNKNOWN: Final = "unknown"

_RECEIPT_MUTABLE_AXES: Final[tuple[str, ...]] = (
    "release_state",
    "synthetic_test_state",
    "benchmark_state",
    "workflow_state",
    "operational_state",
)


def _string_or_none(value: object) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped:
            return stripped
    return None


def _string_list(value: object) -> list[str]:
    if not is_array(value):
        return []
    result: list[str] = []
    for item in value:
        text = _string_or_none(item)
        if text is not None:
            result.append(text)
    return result


def _load_json_object(path: Path, rel_path: str, warnings: list[str]) -> JsonObject | None:
    if not path.is_file():
        warnings.append(f"Missing registry file: {rel_path}")
        return None
    try:
        loaded: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        warnings.append(f"Failed to read {rel_path}: {exc}")
        return None
    if not is_object(loaded):
        warnings.append(f"Registry root must be a JSON object: {rel_path}")
        return None
    return loaded


def _base_entry(
    *,
    item_id: str,
    source_registry: str,
    implementation_state: str,
    owner_track: int | None,
    task: str,
    configuration: str,
    as_of_date: str,
    exclusions: list[str],
    evidence_refs: list[str],
) -> JsonObject:
    return {
        "id": item_id,
        "source_registry": source_registry,
        "owner_track": owner_track,
        "task": task,
        "configuration": configuration,
        "as_of_date": as_of_date,
        "exclusions": exclusions,
        "evidence_refs": evidence_refs,
        "release_state": UNKNOWN,
        "implementation_state": implementation_state,
        "synthetic_test_state": UNKNOWN,
        "benchmark_state": UNKNOWN,
        "workflow_state": UNKNOWN,
        "operational_state": UNKNOWN,
    }


def _apply_receipt(entry: JsonObject, receipt: Mapping[str, object], warnings: list[str]) -> None:
    item_id = entry["id"]
    for axis in _RECEIPT_MUTABLE_AXES:
        if axis not in receipt:
            continue
        raw_val = receipt[axis]
        parsed = _string_or_none(raw_val)
        if parsed is None:
            warnings.append(f"Invalid {axis} in receipt for '{item_id}'; left as '{UNKNOWN}'")
            continue
        entry[axis] = parsed

    receipt_ref = _string_or_none(receipt.get("receipt_ref"))
    if receipt_ref is not None and is_array(entry["evidence_refs"]):
        entry["evidence_refs"].append(receipt_ref)

    receipt_task = _string_or_none(receipt.get("task"))
    if receipt_task is not None and entry["task"] == UNKNOWN:
        entry["task"] = receipt_task

    receipt_exclusions = _string_list(receipt.get("exclusions"))
    if receipt_exclusions and is_array(entry["exclusions"]):
        for exc in receipt_exclusions:
            if exc not in entry["exclusions"]:
                entry["exclusions"].append(exc)


def _extract_capability_profiles(
    repo_root: Path,
    as_of_date: str,
    warnings: list[str],
) -> list[JsonObject]:
    data = _load_json_object(
        repo_root / CAPABILITY_PROFILES_PATH, CAPABILITY_PROFILES_PATH, warnings
    )
    if data is None:
        return []
    rows = data.get("profiles")
    if not is_array(rows):
        warnings.append(f"Missing or invalid 'profiles' array in {CAPABILITY_PROFILES_PATH}")
        return []
    entries: list[JsonObject] = []
    for idx, row in enumerate(rows):
        if not is_object(row):
            warnings.append(f"Non-object entry at {CAPABILITY_PROFILES_PATH} profiles[{idx}]")
            continue
        item_id = _string_or_none(row.get("id"))
        if item_id is None:
            warnings.append(f"Missing 'id' at {CAPABILITY_PROFILES_PATH} profiles[{idx}]")
            continue
        impl_state = _string_or_none(row.get("status")) or UNKNOWN
        raw_track = row.get("owner_track")
        owner_track = (
            raw_track if isinstance(raw_track, int) and not isinstance(raw_track, bool) else None
        )
        impl_meta = row.get("implementation")
        config_parts: list[str] = []
        profile_class = _string_or_none(row.get("class"))
        if profile_class is not None:
            config_parts.append(f"class={profile_class}")
        if is_object(impl_meta):
            scope = _string_or_none(impl_meta.get("support_scope"))
            if scope is not None:
                config_parts.append(scope)
        entries.append(
            _base_entry(
                item_id=item_id,
                source_registry=CAPABILITY_PROFILES_PATH,
                implementation_state=impl_state,
                owner_track=owner_track,
                task=UNKNOWN,
                configuration="; ".join(config_parts) if config_parts else UNKNOWN,
                as_of_date=as_of_date,
                exclusions=[],
                evidence_refs=[CAPABILITY_PROFILES_PATH],
            )
        )
    return entries


def _extract_runtime_lab(
    repo_root: Path,
    as_of_date: str,
    warnings: list[str],
) -> list[JsonObject]:
    data = _load_json_object(
        repo_root / RUNTIME_LAB_REGISTRY_PATH, RUNTIME_LAB_REGISTRY_PATH, warnings
    )
    if data is None:
        return []
    rows = data.get("runtimes")
    if not is_array(rows):
        warnings.append(f"Missing or invalid 'runtimes' array in {RUNTIME_LAB_REGISTRY_PATH}")
        return []
    entries: list[JsonObject] = []
    for idx, row in enumerate(rows):
        if not is_object(row):
            warnings.append(f"Non-object entry at {RUNTIME_LAB_REGISTRY_PATH} runtimes[{idx}]")
            continue
        item_id = _string_or_none(row.get("id"))
        if item_id is None:
            warnings.append(f"Missing 'id' at {RUNTIME_LAB_REGISTRY_PATH} runtimes[{idx}]")
            continue
        support_state = _string_or_none(row.get("support_state")) or UNKNOWN
        interface = _string_or_none(row.get("interface")) or UNKNOWN
        freshness = _string_or_none(row.get("freshness_date")) or as_of_date
        entries.append(
            _base_entry(
                item_id=item_id,
                source_registry=RUNTIME_LAB_REGISTRY_PATH,
                implementation_state=support_state,
                owner_track=None,
                task=interface,
                configuration=f"interface={interface}",
                as_of_date=freshness,
                exclusions=[],
                evidence_refs=[RUNTIME_LAB_REGISTRY_PATH],
            )
        )
    return entries


def _extract_multimodal(
    repo_root: Path,
    as_of_date: str,
    warnings: list[str],
) -> list[JsonObject]:
    data = _load_json_object(
        repo_root / MULTIMODAL_REGISTRY_PATH, MULTIMODAL_REGISTRY_PATH, warnings
    )
    if data is None:
        return []
    rows = data.get("profiles")
    if not is_array(rows):
        warnings.append(f"Missing or invalid 'profiles' array in {MULTIMODAL_REGISTRY_PATH}")
        return []
    entries: list[JsonObject] = []
    for idx, row in enumerate(rows):
        if not is_object(row):
            warnings.append(f"Non-object entry at {MULTIMODAL_REGISTRY_PATH} profiles[{idx}]")
            continue
        item_id = _string_or_none(row.get("id"))
        if item_id is None:
            warnings.append(f"Missing 'id' at {MULTIMODAL_REGISTRY_PATH} profiles[{idx}]")
            continue
        status = _string_or_none(row.get("status")) or UNKNOWN
        task = _string_or_none(row.get("task")) or UNKNOWN
        revision = _string_or_none(row.get("revision")) or UNKNOWN
        exclusions = _string_list(row.get("exclusions"))
        entries.append(
            _base_entry(
                item_id=item_id,
                source_registry=MULTIMODAL_REGISTRY_PATH,
                implementation_state=status,
                owner_track=None,
                task=task,
                configuration=revision,
                as_of_date=as_of_date,
                exclusions=exclusions,
                evidence_refs=[MULTIMODAL_REGISTRY_PATH],
            )
        )
    return entries


def build_capability_status_view(
    repo_root: Path,
    *,
    as_of_date: str,
    receipts: Mapping[str, Mapping[str, object]] | None = None,
) -> JsonObject:
    """Build a deterministic derived status view from existing registries and receipts."""
    clean_date = _string_or_none(as_of_date)
    if clean_date is None:
        raise ValueError("as_of_date must be a non-empty string")

    warnings: list[str] = []
    entries: list[JsonObject] = []
    entries.extend(_extract_capability_profiles(repo_root, clean_date, warnings))
    entries.extend(_extract_runtime_lab(repo_root, clean_date, warnings))
    entries.extend(_extract_multimodal(repo_root, clean_date, warnings))

    if receipts:
        for entry in entries:
            item_id = entry["id"]
            if isinstance(item_id, str) and item_id in receipts:
                _apply_receipt(entry, receipts[item_id], warnings)

    entries.sort(key=lambda item: (str(item["source_registry"]), str(item["id"])))

    payload: JsonObject = {
        "schema_version": "1.0",
        "derived_only": True,
        "as_of_date": clean_date,
        "model_qualification": "unqualified",
        "sources": [
            CAPABILITY_PROFILES_PATH,
            RUNTIME_LAB_REGISTRY_PATH,
            MULTIMODAL_REGISTRY_PATH,
        ],
        "status_axes": list(STATUS_AXES),
        "entries": entries,
        "warnings": warnings,
    }
    payload["digest"] = fingerprint(payload)
    return payload


def render_status_markdown(view: JsonObject) -> str:
    """Render a compact Markdown table for the derived capability status view."""
    lines: list[str] = [
        "# Derived Capability Status View (FAW18 / R07)",
        "",
        f"- **As of:** `{view['as_of_date']}`",
        f"- **Derived only:** `{view['derived_only']}`",
        f"- **Digest:** `{view['digest']}`",
        f"- **Model qualification:** `{view['model_qualification']}`",
        "",
        "| ID | Source registry | Release | Implementation | Synthetic test | Benchmark | Workflow | Operational |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    raw_entries = view.get("entries")
    if is_array(raw_entries):
        for item in raw_entries:
            if not is_object(item):
                continue
            lines.append(
                f"| `{item['id']}` | `{item['source_registry']}` "
                f"| `{item['release_state']}` | `{item['implementation_state']}` "
                f"| `{item['synthetic_test_state']}` | `{item['benchmark_state']}` "
                f"| `{item['workflow_state']}` | `{item['operational_state']}` |"
            )
    raw_warnings = view.get("warnings")
    if is_array(raw_warnings) and raw_warnings:
        lines.extend(["", "## Warnings", ""])
        for warning in raw_warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for inspecting the derived capability status view."""
    parser = argparse.ArgumentParser(
        description="Build the FAW18/R07 derived capability status view."
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root directory.")
    parser.add_argument(
        "--as-of-date", required=True, help="ISO date binding for the generated view."
    )
    parser.add_argument(
        "--format", choices=("json", "markdown"), default="json", help="Output format."
    )
    args = parser.parse_args(argv)

    view = build_capability_status_view(args.root, as_of_date=args.as_of_date)
    if args.format == "markdown":
        print(render_status_markdown(view), end="")
    else:
        print(json.dumps(view, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
