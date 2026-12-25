"""Generated-public lexical candidate bridge; no terminology or model admission.

The caller retains source spans and assertion context in its existing DM02
request. These helpers neither detect mentions nor infer assertion attributes.
FTS scores remain retrieval scores, never model probabilities or code validity.
A real terminology edition, reference corpus and learned re-ranking remain open.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from copy import deepcopy

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, object_rows
from tools.retrieval_system import (
    PROFILE_REVISION,
    LexicalIndex,
    RetrievalManifest,
    validate_manifest,
)

NIL_ID = "linking.nil"
_NIL_DESCRIPTION = "No matching concept in this release."


def _settings(release_hash: object, k: object) -> str:
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 31:
        raise ValueError("k must be between 1 and 31, leaving one Choice slot for NIL")
    if (
        not isinstance(release_hash, str)
        or re.fullmatch(r"sha256:[0-9a-f]{64}", release_hash) is None
    ):
        raise ValueError("invalid release hash")
    return fingerprint({"profile": PROFILE_REVISION, "mode": "literal", "k": k, "nil": NIL_ID})


def _query(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError("query must contain between 1 and 512 characters")
    return value


def _snapshot(corpus: RetrievalManifest, release_hash: str) -> RetrievalManifest:
    snapshot = deepcopy(corpus)
    if fingerprint(snapshot) != release_hash:
        raise ValueError("release hash mismatch")
    errors = validate_manifest(snapshot)
    if errors:
        raise ValueError("; ".join(errors))
    units = snapshot["units"]
    if len(units) > 4096:
        raise ValueError("bounded synthetic corpus exceeds 4096 units")
    if snapshot["compartment"] != "public" or any(unit["rights"] != "generated" for unit in units):
        raise ValueError("only generated-public units admitted")
    if len({unit["version"] for unit in units}) != 1:
        raise ValueError("mixed release versions")
    if any(
        unit["id"] == NIL_ID or len(unit["id"]) > 128 or len(unit["content"]) > 512
        for unit in units
    ):
        raise ValueError("reserved ID or candidate outside existing Choice bounds")
    return snapshot


def lexical_candidates(
    corpus: RetrievalManifest, query: str, *, release_hash: str, k: int
) -> JsonObject:
    """Freeze current FTS5 hits for existing exclusive Choice contracts.

    Only authored public units are supported. The whole manifest binds edition,
    descriptions, rights and lifecycle state. Hash equality is an identity check,
    not proof of rights or reference truth. An empty search abstains; it does not
    establish that no concept in the release matches the source.
    """
    procedure_hash = _settings(release_hash, k)
    query = _query(query)
    snapshot = _snapshot(corpus, release_hash)
    # ponytail: rebuild the bounded fixture index; reuse managed indexes only after profiling.
    with LexicalIndex(compartment="public") as index:
        index.ingest(snapshot)
        receipt = index.search(query, limit=k)
    by_id = {unit["id"]: unit for unit in snapshot["units"]}
    candidates: list[JsonObject] = [
        {"candidate_id": hit["unit_id"], "description": by_id[hit["unit_id"]]["content"]}
        for hit in receipt["results"]
    ]
    if candidates:
        candidates.append({"candidate_id": NIL_ID, "description": _NIL_DESCRIPTION})
    return {
        "status": "ready" if candidates else "abstained",
        "reason": None if candidates else "empty_retrieval",
        "k": k,
        "ontology_release_hash": release_hash,
        "candidates": candidates,
        "candidate_set_hash": fingerprint(candidates),
        "candidate_procedure_sha256": procedure_hash,
        "retrieval_receipt": receipt,
    }


def recall_at_k(
    corpus: RetrievalManifest,
    references: Mapping[str, tuple[str, str | None]],
    retrieved: Mapping[str, JsonObject | None],
    *,
    release_hash: str,
    k: int,
) -> JsonObject:
    """Check recorded attempts against trusted corpus/query/gold references.

    Each reference is (query, expected concept ID); None is genuine authored NIL.
    Exact replay through the current lexical implementation checks source and
    procedure binding, not independent retrieval correctness, rights/source truth
    or cross-runtime equivalence. Every planned non-NIL case remains in recall's
    denominator, including missing or invalid attempts. No re-ranking is run.
    """
    procedure_hash = _settings(release_hash, k)
    snapshot = _snapshot(corpus, release_hash)
    plan = dict(references)
    if len(plan) > 64:
        raise ValueError("bounded reference plan exceeds 64 cases")
    if set(retrieved) - set(plan):
        raise ValueError("unexpected retrieval case")
    current_ids = {unit["id"] for unit in snapshot["units"] if unit["status"] == "current"}
    cases: list[JsonObject] = []
    found = unavailable = invalid = non_nil = lost = 0
    for case_id, (query, expected) in plan.items():
        if not 1 <= len(case_id) <= 128:
            raise ValueError("invalid bounded case ID")
        query = _query(query)
        if expected is not None and expected not in current_ids:
            raise ValueError("non-NIL reference must be a current concept in the trusted release")
        non_nil += int(expected is not None)
        attempt = retrieved.get(case_id)
        identifiers: list[str] = []
        if attempt is None:
            status = "unavailable"
            unavailable += 1
        else:
            replay = lexical_candidates(snapshot, query, release_hash=release_hash, k=k)
            # Python equality equates True and 1; the existing JSON encoding distinguishes them.
            recorded_hash: str | None
            try:
                recorded_hash = fingerprint(attempt)
            except (TypeError, ValueError, RecursionError):
                recorded_hash = None
            if recorded_hash != fingerprint(replay):
                status = "invalid"
                invalid += 1
            else:
                identifiers = [
                    identifier
                    for item in object_rows(replay["candidates"])
                    if isinstance(identifier := item["candidate_id"], str) and identifier != NIL_ID
                ]
                status = "ready" if identifiers else "abstained"
        rank = (
            identifiers.index(expected) + 1
            if expected is not None and expected in identifiers
            else None
        )
        lost += int(expected is not None and rank is None and status in {"ready", "abstained"})
        found += int(rank is not None)
        cases.append({"case_id": case_id, "status": status, "gold_rank": rank})
    return {
        "ontology_release_hash": release_hash,
        "reference_set_sha256": fingerprint(list(plan.items())),
        "k": k,
        "planned": len(plan),
        "non_nil_references": non_nil,
        "nil_references": len(plan) - non_nil,
        "retrieved_gold": found,
        "retrieval_lost": lost,
        "not_recalled": non_nil - found,
        "unavailable": unavailable,
        "invalid": invalid,
        "recall_at_k": found / non_nil if non_nil else None,
        "denominator": "all_planned_non_nil_including_unavailable_invalid",
        "candidate_procedure_sha256": procedure_hash,
        "binding_validation": "exact_replay_current_fts5",
        "reranking": "not_run",
        "cases": cases,
    }
