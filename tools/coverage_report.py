"""Export one source-bound report from the required matrix's fresh coverage JSON."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import cast
from xml.etree import ElementTree as ET  # nosec B405 # Output-only XML construction; no XML parsing.

from coverage import Coverage

SOURCE_ROOTS = (
    "tools/",
    "adapters/blood_gas_evidence/",
    "adapters/ctg_evidence/",
    "adapters/cxr_evidence/",
    "adapters/obs_chart_evidence/",
    "adapters/spirometry_evidence/",
)
MAX_REPORT_BYTES = 32 * 1024 * 1024


def _object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    mapping = cast("dict[object, object]", value)
    if any(not isinstance(key, str) for key in mapping):
        raise ValueError(f"{label} keys must be strings")
    return cast("dict[str, object]", mapping)


def _integer(value: object, label: str, *, minimum: int = 0) -> int:
    if type(value) is not int or not minimum <= value <= 2**63 - 1:
        raise ValueError(f"{label} must be a bounded integer")
    return value


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _constant(value: str) -> object:
    raise ValueError(f"non-finite JSON number: {value}")


def _report_files(value: object) -> dict[str, object]:
    """Map one canonical native path syntax to Git paths without aliases."""
    files = _object(value, "files")
    result: dict[str, object] = {}
    styles: set[bool] = set()
    for name, measurement in files.items():
        windows = "\\" in name
        path = PureWindowsPath(name) if windows else PurePosixPath(name)
        if (
            path.root
            or path.drive
            or ".." in path.parts
            or str(path) != name
            or ":" in name
            or (windows and "/" in name)
        ):
            raise ValueError(
                "report files differ from the complete tracked source inventory: invalid path"
            )
        canonical = path.as_posix()
        if canonical in result:
            raise ValueError(
                "report files differ from the complete tracked source inventory: duplicate path alias"
            )
        result[canonical] = measurement
        styles.add(windows)
    if len(styles) > 1:
        raise ValueError(
            "report files differ from the complete tracked source inventory: mixed path syntax"
        )
    return result


def read_report(path: Path) -> object:
    """Read bounded JSON and canonicalize unambiguous native report paths."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("report must be a regular file")
    if not 0 < path.stat().st_size <= MAX_REPORT_BYTES:
        raise ValueError("report size is invalid")
    result: object = json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=_pairs, parse_constant=_constant
    )
    document = _object(result, "coverage report")
    return {**document, "files": _report_files(document.get("files"))}


def _git(repository: Path, *arguments: str) -> bytes:
    command = ["git", "-C", str(repository), *arguments]
    result = subprocess.run(command, check=True, capture_output=True, timeout=30)  # nosec B603 # Fixed Git argv with validated local revision/path; shell is not used.
    return result.stdout


def _inventory(repository: Path, commit: str) -> dict[str, str]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("source revision must be a full Git SHA")
    if _git(repository, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("source revision differs from tested checkout")
    result: dict[str, str] = {}
    for entry in _git(repository, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not entry:
            continue
        metadata, name_bytes = entry.split(b"\t", 1)
        name = name_bytes.decode("utf-8")
        if not name.startswith(SOURCE_ROOTS) or not name.endswith(".py"):
            continue
        mode, kind, sha = metadata.decode().split()
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError("measured source must be a regular tracked file")
        result[name] = sha
    if not result:
        raise ValueError("tracked authored source inventory is empty")
    return result


def _source(repository: Path, name: str, blob: str) -> tuple[bytes, int]:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or str(path) != name or "\\" in name:
        raise ValueError("source path is not canonical and relative")
    local = repository / name
    if local.is_symlink() or not local.is_file() or local.resolve() != local:
        raise ValueError("source path is not a contained regular file")
    raw = local.read_bytes()
    if raw != _git(repository, "cat-file", "blob", blob):
        raise ValueError("source bytes differ from tested Git tree")
    return raw, len(raw.decode("utf-8").splitlines())


def _lines(value: object, label: str, limit: int) -> set[int]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list")
    result: set[int] = set()
    for item in cast("list[object]", value):
        number = _integer(item, label, minimum=1)
        if number > limit or number in result:
            raise ValueError(f"{label} contains duplicate or out-of-source lines")
        result.add(number)
    return result


def _arcs(value: object, label: str, lines: set[int], limit: int) -> set[tuple[int, int]]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list")
    result: set[tuple[int, int]] = set()
    for item in cast("list[object]", value):
        if not isinstance(item, list):
            raise ValueError(f"{label} must contain branch pairs")
        pair = cast("list[object]", item)
        if len(pair) != 2:
            raise ValueError(f"{label} must contain branch pairs")
        start = _integer(pair[0], label, minimum=1)
        target = _integer(pair[1], label, minimum=-limit)
        arc = (start, target)
        if start not in lines or target == 0 or target > limit or arc in result:
            raise ValueError(f"{label} contains an invalid or duplicate branch")
        result.add(arc)
    return result


def _summary(value: object, expected: dict[str, int], label: str) -> None:
    summary = _object(value, label)
    for key, number in expected.items():
        if _integer(summary.get(key), f"{label}.{key}") != number:
            raise ValueError(f"{label}.{key} differs from measurements")


def normalise(value: object, *, repository: Path, commit: str) -> tuple[bytes, dict[str, object]]:
    """Preserve exact paths and branch states; reject omitted or changed source."""
    repository = repository.resolve()
    if Path.cwd().resolve() != repository:
        raise ValueError("normalise from the tested repository root")
    document = _object(value, "coverage report")
    meta = _object(document.get("meta"), "meta")
    if type(meta.get("format")) is not int or meta["format"] != 3:
        raise ValueError("coverage JSON format 3 is required")
    if meta.get("branch_coverage") is not True:
        raise ValueError("executed branch coverage is required")
    version = meta.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", version):
        raise ValueError("coverage version is invalid")
    files = _report_files(document.get("files"))
    inventory = _inventory(repository, commit)
    if files.keys() != inventory.keys():
        raise ValueError("report files differ from the complete tracked source inventory")
    configuration = repository / "pyproject.toml"
    configuration_blob = _git(repository, "rev-parse", f"{commit}:pyproject.toml").decode().strip()
    configuration_bytes, _ = _source(repository, "pyproject.toml", configuration_blob)
    database = repository / ".coverage"
    if database.is_symlink() or not database.is_file():
        raise ValueError("combined coverage database must be a regular file")
    database_hash = hashlib.sha256(database.read_bytes()).hexdigest()
    analyser = Coverage(data_file=str(database), config_file=str(configuration))
    analyser.load()
    if not analyser.get_data().has_arcs():
        raise ValueError("combined coverage database lacks branch measurements")
    root = ET.Element("coverage", version=version, complexity="0")
    ET.SubElement(ET.SubElement(root, "sources"), "source").text = "."
    package = ET.SubElement(ET.SubElement(root, "packages"), "package", name="authored-python")
    classes = ET.SubElement(package, "classes")
    totals: Counter[str] = Counter()
    source_files: list[dict[str, object]] = []
    for name in sorted(files):
        raw, length = _source(repository, name, inventory[name])
        data = _object(files[name], name)
        executed = _lines(data.get("executed_lines"), "executed_lines", length)
        missing = _lines(data.get("missing_lines"), "missing_lines", length)
        # coverage.py can exclude the virtual EOF token after a Protocol/ellipsis.
        # Only exclusions admit that token; analysis2 must confirm the exact set.
        excluded = _lines(data.get("excluded_lines"), "excluded_lines", length + 1)
        lines = executed | missing
        if executed & missing or lines & excluded:
            raise ValueError("executed, missing and excluded lines overlap")
        _, statements, actual_excluded, actual_missing, _ = analyser.analysis2(
            str(repository / name)
        )
        if lines != set(statements) or excluded != set(actual_excluded):
            raise ValueError("report lines differ from executable source statements")
        if missing != set(actual_missing) or executed != set(statements) - set(actual_missing):
            raise ValueError("report execution differs from combined coverage database")
        covered_arcs = _arcs(data.get("executed_branches"), "executed_branches", lines, length)
        missing_arcs = _arcs(data.get("missing_branches"), "missing_branches", lines, length)
        if covered_arcs & missing_arcs or any(start not in executed for start, _ in covered_arcs):
            raise ValueError("executed and missing branch measurements conflict")
        expected = {
            "num_statements": len(lines),
            "covered_lines": len(executed),
            "missing_lines": len(missing),
            "excluded_lines": len(excluded),
            "num_branches": len(covered_arcs | missing_arcs),
            "covered_branches": len(covered_arcs),
            "missing_branches": len(missing_arcs),
        }
        _summary(data.get("summary"), expected, f"{name}.summary")
        totals.update(expected)
        branch_counts = Counter(start for start, _ in covered_arcs | missing_arcs)
        branch_hits = Counter(start for start, _ in covered_arcs)
        actual_branches = analyser.branch_stats(str(repository / name))
        reported_branches = {
            number: (count, branch_hits[number]) for number, count in branch_counts.items()
        }
        if reported_branches != actual_branches:
            raise ValueError("report branches differ from combined coverage database")
        element = ET.SubElement(classes, "class", name=name, filename=name, complexity="0")
        output_lines = ET.SubElement(element, "lines")
        for number in sorted(lines):
            attributes = {"number": str(number), "hits": str(int(number in executed))}
            if number in branch_counts:
                covered, total = branch_hits[number], branch_counts[number]
                attributes.update(
                    branch="true",
                    **{"condition-coverage": f"{100 * covered // total}% ({covered}/{total})"},
                )
            ET.SubElement(output_lines, "line", attributes)
        source_files.append(
            {
                "path": name,
                "git_blob_sha": inventory[name],
                "sha256": hashlib.sha256(raw).hexdigest(),
                "source_lines": length,
                "executable_lines": len(lines),
            }
        )
    _summary(document.get("totals"), dict(totals), "totals")
    if hashlib.sha256(database.read_bytes()).hexdigest() != database_hash:
        raise ValueError("combined coverage database changed during validation")
    if not totals["num_statements"] or not totals["covered_lines"] or not totals["num_branches"]:
        raise ValueError("report lacks nonempty executed source and branch coverage")
    root.attrib.update(
        {
            "lines-valid": str(totals["num_statements"]),
            "lines-covered": str(totals["covered_lines"]),
            "branches-valid": str(totals["num_branches"]),
            "branches-covered": str(totals["covered_branches"]),
            "line-rate": str(totals["covered_lines"] / totals["num_statements"]),
            "branch-rate": str(totals["covered_branches"] / totals["num_branches"]),
        }
    )
    ET.indent(root)
    report = ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"
    receipt: dict[str, object] = {
        "schema_version": 1,
        "source_sha": commit,
        "measurement": "required_matrix_python_branch_coverage",
        "coverage_version": version,
        "combined_database_sha256": database_hash,
        "configuration_git_blob_sha": configuration_blob,
        "configuration_sha256": hashlib.sha256(configuration_bytes).hexdigest(),
        "report": {
            "file": "coverage.xml",
            "sha256": hashlib.sha256(report).hexdigest(),
            "bytes": len(report),
        },
        "totals": {"files": len(source_files), **dict(totals)},
        "source_files": source_files,
    }
    return report, receipt


def main(argv: list[str] | None = None) -> int:
    """Create a new two-file artifact only after complete validation succeeds."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report, receipt = normalise(
        read_report(args.input), repository=args.repository, commit=args.source_sha
    )
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "coverage.xml").write_bytes(report)
    (args.output / "receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(receipt["totals"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
