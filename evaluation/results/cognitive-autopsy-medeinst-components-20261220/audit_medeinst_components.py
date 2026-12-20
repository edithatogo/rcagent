"""Dataset-specific exact-input grouping audit; raw data and inventory stay local."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from tools import cognitive_autopsy_datasets as admitted_parser
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, require_object

EXPECTED_BYTES = 23_136_893
EXPECTED_SHA256 = "f3e8a72d321d9dff7b9d0fda5bf28bb5ecdf5705bfa0ba088acabb9ea1712de8"
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


def family_components(
    links: list[tuple[str, str, str]],
) -> tuple[list[JsonObject], JsonObject]:
    """Join declared families through identical input hashes; retain every family."""
    if not links or len(links) > admitted_parser.MAX_SOURCE_ROWS:
        raise ValueError("record budget")
    families = sorted({family for family, _, _ in links})
    input_families: dict[str, set[str]] = defaultdict(set)
    input_references: dict[str, set[str]] = defaultdict(set)
    family_input_references: dict[tuple[str, str], set[str]] = defaultdict(set)
    for family, input_id, reference in links:
        input_families[input_id].add(family)
        input_references[input_id].add(reference)
        family_input_references[family, input_id].add(reference)
    shared = [sorted(group) for group in input_families.values() if len(group) > 1]
    shared_families = {family for group in shared for family in group}
    if len(shared_families) > 512:
        raise ValueError("shared family budget")
    edges: set[tuple[str, str]] = set()
    for group in shared:
        for family in group[1:]:
            edges.add((group[0], family))
            edges.add((family, group[0]))
    # SQLite is the maintained standard-library transitive-closure implementation.
    # Parameterised values never enter query text; UNION terminates cyclic reachability.
    with closing(sqlite3.connect(":memory:")) as database:
        database.execute("CREATE TABLE families (id TEXT PRIMARY KEY)")
        database.execute(
            "CREATE TABLE edges (origin TEXT, target TEXT, PRIMARY KEY(origin, target))"
        )
        database.executemany("INSERT INTO families VALUES (?)", [(family,) for family in families])
        database.executemany("INSERT INTO edges VALUES (?, ?)", sorted(edges))
        assignments = database.execute("""
            WITH RECURSIVE reach(root, node) AS (
                SELECT id, id FROM families
                UNION
                SELECT reach.root, edges.target
                FROM reach JOIN edges ON reach.node = edges.origin
            )
            SELECT node, MIN(root) FROM reach GROUP BY node ORDER BY node
        """).fetchall()
    groups: dict[str, list[str]] = defaultdict(list)
    for family, component in assignments:
        groups[component].append(family)
    memberships = {
        family: (
            fingerprint({"namespace": "medeinst-exact-input-component-1", "families": members}),
            len(members),
        )
        for members in groups.values()
        for family in members
    }
    conflicts = {
        input_id for input_id, references in input_references.items() if len(references) > 1
    }
    affected = {family for input_id in conflicts for family in input_families[input_id]}
    rows: list[JsonObject] = [
        {
            "family_id": family,
            "component_id": memberships[family][0],
            "component_family_count": memberships[family][1],
            "has_conflicting_input_reference": family in affected,
        }
        for family in families
    ]
    summary: JsonObject = {
        "records_retained": len(links),
        "declared_families": len(families),
        "exact_input_components": len(groups),
        "cross_family_input_groups": len(shared),
        "families_in_shared_input_components": len(shared_families),
        "non_singleton_component_sizes": sorted(
            len(group) for group in groups.values() if len(group) > 1
        ),
        "input_groups_with_conflicting_reference_digests": len(conflicts),
        "cross_family_conflicting_input_groups": sum(
            len(input_families[key]) > 1 for key in conflicts
        ),
        "within_family_conflicting_input_groups": sum(
            len(references) > 1 for references in family_input_references.values()
        ),
        "families_with_conflicting_input_references": len(affected),
        "automatic_exclusions": 0,
    }
    return rows, summary


def _write(path: Path, payload: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(payload)


def audit(source: Path, output: Path) -> JsonObject:
    """Validate the immutable train source and emit a new private metadata inventory."""
    if output.resolve().is_relative_to(REPOSITORY_ROOT):
        raise ValueError("inventory must stay outside the repository")
    if source.stat().st_size != EXPECTED_BYTES:
        raise ValueError("pinned source size")
    with source.open("rb") as stream:
        payload = stream.read(EXPECTED_BYTES + 1)
    if len(payload) != EXPECTED_BYTES or sha256(payload).hexdigest() != EXPECTED_SHA256:
        raise ValueError("pinned source bytes")
    # This public adapter already validates every source row and every control/trap
    # pair. Its one-family in-memory selection is unused; no producer/scorer export.
    validated = admitted_parser.prepare_medeinst_train(
        source, expected_sha256=EXPECTED_SHA256, family_limit=1
    )
    records: list[JsonObject] = [
        require_object(json.loads(line), context="validated MedEinst row")
        for line in payload.decode("utf-8").splitlines()
    ]
    links = [
        (
            fingerprint({"namespace": "medeinst-family-1", "id": record["case_id"]}),
            fingerprint({key: record[key] for key in ("narrative", "age", "sex")}),
            fingerprint({"diagnosis": record["ground_truth"]}),
        )
        for record in records
    ]
    rows, summary = family_components(links)
    inventory = b"".join(canonical_bytes(row) + b"\n" for row in rows)
    receipt: JsonObject = {
        "schema_version": "medeinst-exact-input-components-audit-1.0",
        "dataset": admitted_parser.MEDEINST_REPOSITORY,
        "revision": admitted_parser.MEDEINST_REVISION,
        "source_split": "train",
        "source_sha256": EXPECTED_SHA256,
        "source_bytes": len(payload),
        "source_rows": validated.source_row_count,
        **summary,
        "inventory_rows": len(rows),
        "inventory_sha256": sha256(inventory).hexdigest(),
        "inventory_bytes": len(inventory),
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "reused_validator_sha256": sha256(Path(admitted_parser.__file__).read_bytes()).hexdigest(),
        "sqlite_version": sqlite3.sqlite_version,
        "frozen_development_slice_exported_or_overwritten": False,
        "raw_text_or_reference_labels_in_inventory": False,
        "heldout_files_read": [],
        "model_executed": False,
        "collection_admitted": False,
        "split_independence_established": False,
        "clinical_qualification": False,
        "limitations": [
            "Exact predictor input includes narrative, age and sex; equality is not semantic equivalence.",
            "Components constrain future grouping but do not establish independent DDXPlus parent cases.",
            "Conflicting publisher references remain unadjudicated and no family is silently excluded.",
            "No holdout, near-duplicate, upstream-parent or cross-version linkage audit was performed.",
            "The prior complete-file quality audit and first32-family development slice remain unchanged.",
        ],
    }
    output.mkdir(mode=0o700, exist_ok=False)
    _write(output / "families.jsonl", inventory)
    _write(output / "receipt.json", canonical_bytes(receipt) + b"\n")
    return receipt


def main(arguments: list[str] | None = None) -> None:
    source, output = sys.argv[1:] if arguments is None else arguments
    print(json.dumps(audit(Path(source), Path(output)), sort_keys=True))


if __name__ == "__main__":
    main()
