"""Preparation-only pedigree topology inventory.

This module imports no production or comparator code and performs no model,
rendering, benchmark or scoring invocation. It groups source assertions
conservatively, without interpreting parental roles as genetic truth.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


class SourceFormatError(ValueError):
    """A fixture cannot be admitted by the narrow topology reader."""


class IsomorphismLimitError(RuntimeError):
    """Exact comparison exceeded its declared bounded search."""


@dataclass(frozen=True)
class Family:
    """Source nodes and directed supplied-parent references, with no sex inference."""

    source_path: str
    family_id: str
    members: tuple[str, ...]
    represented: tuple[bool, ...]
    edges: tuple[tuple[int, int], ...]

    @property
    def identity(self) -> str:
        return self.source_path + "::" + self.family_id

    def adjacency(self) -> tuple[tuple[frozenset[int], ...], tuple[frozenset[int], ...]]:
        incoming: list[set[int]] = [set() for _ in self.members]
        outgoing: list[set[int]] = [set() for _ in self.members]
        for parent, child in self.edges:
            incoming[child].add(parent)
            outgoing[parent].add(child)
        return tuple(map(frozenset, incoming)), tuple(map(frozenset, outgoing))


def source_families(text: str, path: str) -> tuple[Family, ...]:
    """Read PED identity/parent columns only; retain malformed rows as failures."""
    by_family: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    saw_header = False
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cells = line.split("\t") if "\t" in line else line.split()
        header = tuple(cell.lower() for cell in cells[:5])
        if (
            len(header) == 5
            and header[0] in {"fid", "family_id"}
            and header[1] in {"iid", "id", "sample_id"}
            and header[2] in {"father", "pat", "paternal_id"}
            and header[3] in {"mother", "mat", "maternal_id"}
            and header[4] == "sex"
        ):
            if by_family or saw_header:
                raise SourceFormatError(f"{path}:{number}: header is not the first record")
            saw_header = True
            continue
        if len(cells) < 6:
            raise SourceFormatError(
                f"{path}:{number}: expected at least six PED columns, got {len(cells)}"
            )
        fid, person, parent1, parent2 = cells[:4]
        if not fid or not person or person == "0":
            raise SourceFormatError(f"{path}:{number}: missing family/person identity")
        by_family[fid].append((person, parent1, parent2))
    if not by_family:
        raise SourceFormatError(f"{path}: no source people")
    families: list[Family] = []
    for fid, rows in sorted(by_family.items()):
        represented_ids = [row[0] for row in rows]
        if len(represented_ids) != len(set(represented_ids)):
            raise SourceFormatError(f"{path}:{fid}: duplicate source person")
        referenced = {parent for _, p1, p2 in rows for parent in (p1, p2) if parent != "0"}
        members = tuple(sorted(set(represented_ids) | referenced))
        index = {member: number for number, member in enumerate(members)}
        edges: set[tuple[int, int]] = set()
        for child, p1, p2 in rows:
            parents = [parent for parent in (p1, p2) if parent != "0"]
            if len(parents) != len(set(parents)):
                raise SourceFormatError(f"{path}:{fid}: repeated parent reference")
            if child in parents:
                raise SourceFormatError(f"{path}:{fid}: self-parent reference")
            edges.update((index[parent], index[child]) for parent in parents)
        families.append(
            Family(
                path,
                fid,
                members,
                tuple(m in represented_ids for m in members),
                tuple(sorted(edges)),
            )
        )
    return tuple(families)


def isomorphic(left: Family, right: Family, *, max_states: int = 100_000) -> bool:
    """Exact directed graph equality modulo names; colours only prune the search.

    Sex, affectedness, annotations, row order, parent-slot ordering and names are
    deliberately ignored for leakage grouping. Missing referenced rows remain
    distinct from represented people. A colour match alone never proves equality.
    """
    n = len(left.members)
    if n != len(right.members) or len(left.edges) != len(right.edges):
        return False
    li, lo = left.adjacency()
    ri, ro = right.adjacency()
    first_l = [(left.represented[i], len(li[i]), len(lo[i])) for i in range(n)]
    first_r = [(right.represented[i], len(ri[i]), len(ro[i])) for i in range(n)]
    palette = {value: i for i, value in enumerate(sorted(set(first_l + first_r)))}
    lc = tuple(palette[value] for value in first_l)
    rc = tuple(palette[value] for value in first_r)
    if Counter(lc) != Counter(rc):
        return False
    for _ in range(n + 1):
        sl = [
            (lc[i], tuple(sorted(lc[j] for j in li[i])), tuple(sorted(lc[j] for j in lo[i])))
            for i in range(n)
        ]
        sr = [
            (rc[i], tuple(sorted(rc[j] for j in ri[i])), tuple(sorted(rc[j] for j in ro[i])))
            for i in range(n)
        ]
        refined = {value: i for i, value in enumerate(sorted(set(sl + sr)))}
        nl, nr = tuple(refined[value] for value in sl), tuple(refined[value] for value in sr)
        if Counter(nl) != Counter(nr):
            return False
        if len(set(nl)) == len(set(lc)):
            lc, rc = nl, nr
            break
        lc, rc = nl, nr
    possible = {i: tuple(j for j in range(n) if lc[i] == rc[j]) for i in range(n)}
    mapping: dict[int, int] = {}
    used: set[int] = set()
    states = 0

    def visit() -> bool:
        nonlocal states
        states += 1
        if states > max_states:
            raise IsomorphismLimitError(f"exact comparison exceeded {max_states} states")
        if len(mapping) == n:
            return True
        node = min(
            (i for i in range(n) if i not in mapping),
            key=lambda i: (
                sum(j not in used for j in possible[i]),
                -sum(j in mapping for j in li[i] | lo[i]),
                i,
            ),
        )
        for candidate in possible[node]:
            if candidate in used:
                continue
            if any(
                (other in li[node]) != (mapped in ri[candidate])
                or (other in lo[node]) != (mapped in ro[candidate])
                for other, mapped in mapping.items()
            ):
                continue
            mapping[node] = candidate
            used.add(candidate)
            if visit():
                return True
            used.remove(candidate)
            del mapping[node]
        return False

    return visit()


def group_families(families: tuple[Family, ...]) -> tuple[tuple[Family, ...], ...]:
    groups: list[list[Family]] = []
    for family in sorted(families, key=lambda f: f.identity):
        for group in groups:
            if isomorphic(family, group[0]):
                group.append(family)
                break
        else:
            groups.append([family])
    return tuple(tuple(group) for group in groups)


def inventory(root: Path) -> dict[str, object]:
    """Account for every input, exact topology group and pilot closure."""
    fixture_root = root / "fixtures" / "pypedigree" / "tests" / "data"
    paths = sorted(fixture_root.rglob("*.ped"))
    families: list[Family] = []
    errors: list[dict[str, object]] = []
    file_records: list[dict[str, object]] = []
    for path in paths:
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        try:
            parsed = source_families(data.decode("utf-8"), relative)
            families.extend(parsed)
            file_records.append(
                {
                    "path": relative,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "family_instances": len(parsed),
                    "topology_read": "accepted",
                    "split": "development_external",
                }
            )
        except SourceFormatError as error:
            failure: dict[str, object] = {
                "path": relative,
                "sha256": hashlib.sha256(data).hexdigest(),
                "family_instances": 0,
                "topology_read": "rejected",
                "diagnostic": str(error),
                "split": "development_negative",
            }
            errors.append(failure)
            file_records.append(failure)
    groups = group_families(tuple(families))
    pilot_path = "fixtures/pypedigree/tests/data/basic/simple_trio.ped"
    pilot = next(f for f in families if f.source_path == pilot_path)
    clusters: list[dict[str, object]] = []
    for number, group in enumerate(groups, start=1):
        representative = group[0]
        clusters.append(
            {
                "cluster_id": f"PYP-T{number:03d}",
                "representative": representative.identity,
                "represented_person_count": sum(representative.represented),
                "referenced_missing_person_count": sum(not x for x in representative.represented),
                "supplied_parent_edge_count": len(representative.edges),
                "member_family_instances": [f.identity for f in group],
                "split": "development_external",
                "pilot_topology": isomorphic(representative, pilot),
            }
        )
    unique_hashes = {hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    return {
        "schema_version": 1,
        "record_type": "preparation_only_exact_topology_inventory",
        "method": "directed_colour_refinement_then_exact_bijection_v1",
        "scope": "whole family-ID graphs; no production, comparator or scoring code invoked",
        "ignored_for_leakage_grouping": [
            "identity spelling",
            "family ID",
            "sex/gender/symbol",
            "parent slot",
            "phenotype",
            "annotation",
            "row order",
        ],
        "preserved_for_leakage_grouping": [
            "directed supplied-parent adjacency",
            "represented versus referenced-only nodes",
        ],
        "limits": [
            "Exact whole-topology equality does not prove distinct conceptual/generator lineages.",
            "All imported public fixtures are development-only, so no external family crosses into a held-out split.",
            "Future held-out originals require union with all consumed-corpus lineage exclusions before admission.",
        ],
        "input_files": len(paths),
        "unique_file_bytes": len(unique_hashes),
        "family_instances": len(families),
        "exact_topology_clusters": len(groups),
        "rejected_files": errors,
        "files": file_records,
        "clusters": clusters,
        "pilot_exclusion_closure": sorted(f.identity for f in families if isomorphic(f, pilot)),
        "held_out_cases_admitted": 0,
        "comparator_executions": 0,
        "model_executions": 0,
    }


def overlap_inventory(root: Path) -> dict[str, object]:
    """Compare frozen original candidates to the retained consumed-input catalogue."""
    external_paths = sorted((root / "fixtures/pypedigree/tests/data").rglob("*.ped"))
    consumed_paths = sorted((root / "corpus/consumed-e3").glob("*.ped"))
    candidate_paths = sorted((root / "corpus/original").glob("*.ped"))
    external: list[Family] = []
    rejected: list[str] = []
    for path in external_paths:
        try:
            external.extend(
                source_families(path.read_text(encoding="utf-8"), path.relative_to(root).as_posix())
            )
        except SourceFormatError:
            rejected.append(path.relative_to(root).as_posix())
    consumed = tuple(
        family
        for path in consumed_paths
        for family in source_families(
            path.read_text(encoding="utf-8"), path.relative_to(root).as_posix()
        )
    )
    candidates = tuple(
        family
        for path in candidate_paths
        for family in source_families(
            path.read_text(encoding="utf-8"), path.relative_to(root).as_posix()
        )
    )
    results: list[dict[str, object]] = []
    for index, family in enumerate(candidates):
        matches = [
            other.identity
            for other in (*external, *consumed, *candidates[:index])
            if isomorphic(family, other)
        ]
        results.append(
            {
                "case_id": family.family_id,
                "whole_topology_matches": matches,
                "result": "overlap_retain_and_exclude"
                if matches
                else "no_match_in_checked_catalogue",
            }
        )
    return {
        "record_type": "preparation_only_pairwise_exact_topology_audit",
        "external_family_instances": len(external),
        "external_rejected_files": rejected,
        "consumed_E3_cases": len(consumed_paths),
        "consumed_E3_family_instances": len(consumed),
        "consumed_catalogue_provenance_sha256": hashlib.sha256(
            (root / "corpus/consumed-e3-provenance.json").read_bytes()
        ).hexdigest(),
        "original_candidates": len(candidates),
        "checked_pairs": len(candidates) * (len(external) + len(consumed))
        + len(candidates) * (len(candidates) - 1) // 2,
        "cases": results,
        "full_holdout_admission": False,
        "missing_exclusion_catalogues": [
            "CM01.9 generator/stress/seed/minimized cases",
            "all production-development template lineages",
            "existing E5 coordinator catalogue; answers remain withheld",
        ],
        "no_comparator_or_model_invocations": True,
    }


def main() -> None:
    import argparse

    class PreparationArgs(argparse.Namespace):
        root: Path
        output: Path
        overlap_output: Path | None = None

    parser = argparse.ArgumentParser(
        description="Preparation-only synthetic source topology inventory"
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overlap-output", type=Path)
    args = parser.parse_args(namespace=PreparationArgs())
    report = inventory(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if args.overlap_output is not None:
        args.overlap_output.parent.mkdir(parents=True, exist_ok=True)
        args.overlap_output.write_text(
            json.dumps(overlap_inventory(args.root), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "input_files",
                    "unique_file_bytes",
                    "family_instances",
                    "exact_topology_clusters",
                    "held_out_cases_admitted",
                    "comparator_executions",
                    "model_executions",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
