"""Bounded terminology-task admission contract validator for Track 17 DM06.1.

Validates exact terminology system selection, edition and rights tier metadata,
mention/assertion/NIL/granularity/mapping rules, non-equivalence protection
against combining distinct classifications without an explicit proof reference,
and compartment isolation preventing restricted terminology or vectors from
appearing in public artefacts. Emits advisory-only records with canonical
SHA-256 digests and claims no terminology edition admission, licensing approval,
model execution, or clinical qualification.
"""

from __future__ import annotations

from dataclasses import dataclass

from tools.decision_linking import NIL_ID
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm06.1-terminology-admission-1"
SUPPORTED_SYSTEMS: frozenset[str] = frozenset({"SNOMED_CT", "ICD-10", "ICD-10-AM", "ICPS", "HFACS"})
VALID_RIGHTS_TIERS: frozenset[str] = frozenset({"public", "restricted", "local_only"})
VALID_ASSERTION_ATTRIBUTES: frozenset[str] = frozenset(
    {"negated", "uncertain", "experiencer", "temporality"}
)
VALID_GRANULARITIES: frozenset[str] = frozenset({"concept", "category", "factor", "chapter"})
VALID_MAPPING_MODES: frozenset[str] = frozenset(
    {"exact_single_system", "crosswalk_declared", "none"}
)
VALID_ARTEFACT_KINDS: frozenset[str] = frozenset(
    {"terminology_export", "embedding_vectors", "schema_only", "synthetic_fixture"}
)
VALID_COMPARTMENTS: frozenset[str] = frozenset({"public", "restricted", "local"})


@dataclass(frozen=True, slots=True)
class TaskRules:
    """Mention, assertion, NIL, granularity, and mapping rules for one task."""

    mention_required: bool
    assertion_attributes: tuple[str, ...]
    nil_policy: str
    granularity: str
    mapping_mode: str
    nil_id: str = NIL_ID
    crosswalk_reference: str | None = None


@dataclass(frozen=True, slots=True)
class ArtefactEntry:
    """One declared artefact associated with a terminology-task admission."""

    artefact_id: str
    kind: str
    compartment: str
    contains_restricted_terminology: bool
    contains_vectors: bool


@dataclass(frozen=True, slots=True)
class TerminologyTaskSpec:
    """Bounded specification submitted for DM06.1 admission evaluation."""

    task_id: str
    use_case: str
    systems: tuple[str, ...]
    edition: str
    rights_tier: str
    licence_reference: str
    rules: TaskRules
    artefacts: tuple[ArtefactEntry, ...] = ()
    combine_classifications: bool = False
    equivalence_proof_ref: str | None = None


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _validate_rules(rules: TaskRules) -> None:
    if not rules.assertion_attributes:
        raise ValueError("assertion_attributes must not be empty")
    for attr in rules.assertion_attributes:
        if attr not in VALID_ASSERTION_ATTRIBUTES:
            raise ValueError(f"unsupported assertion attribute: {attr}")
    if rules.nil_policy != "explicit_nil_slot":
        raise ValueError(f"unsupported nil_policy: {rules.nil_policy}")
    if rules.nil_id != NIL_ID:
        raise ValueError(f"nil_id must equal {NIL_ID}")
    if rules.granularity not in VALID_GRANULARITIES:
        raise ValueError(f"unsupported granularity: {rules.granularity}")
    if rules.mapping_mode not in VALID_MAPPING_MODES:
        raise ValueError(f"unsupported mapping_mode: {rules.mapping_mode}")
    if rules.mapping_mode == "crosswalk_declared":
        if rules.crosswalk_reference is None or not rules.crosswalk_reference.strip():
            raise ValueError(
                "crosswalk_reference must be non-empty when mapping_mode is crosswalk_declared"
            )
    elif rules.crosswalk_reference is not None:
        raise ValueError(
            "crosswalk_reference must be None unless mapping_mode is crosswalk_declared"
        )


def _validate_spec(spec: TerminologyTaskSpec) -> None:
    _require_non_empty(spec.task_id, "task_id")
    _require_non_empty(spec.use_case, "use_case")
    _require_non_empty(spec.edition, "edition")
    _require_non_empty(spec.licence_reference, "licence_reference")
    if not spec.systems:
        raise ValueError("systems must not be empty")
    seen_systems: set[str] = set()
    for system in spec.systems:
        if system not in SUPPORTED_SYSTEMS:
            raise ValueError(f"unsupported terminology system: {system}")
        if system in seen_systems:
            raise ValueError(f"duplicate terminology system: {system}")
        seen_systems.add(system)
    if spec.rights_tier not in VALID_RIGHTS_TIERS:
        raise ValueError(f"unsupported rights_tier: {spec.rights_tier}")
    _validate_rules(spec.rules)
    seen_artefacts: set[str] = set()
    for artefact in spec.artefacts:
        artefact_id = _require_non_empty(artefact.artefact_id, "artefact_id")
        if artefact_id in seen_artefacts:
            raise ValueError(f"duplicate artefact_id: {artefact_id}")
        seen_artefacts.add(artefact_id)
        if artefact.kind not in VALID_ARTEFACT_KINDS:
            raise ValueError(f"unsupported artefact kind: {artefact.kind}")
        if artefact.compartment not in VALID_COMPARTMENTS:
            raise ValueError(f"unsupported artefact compartment: {artefact.compartment}")


def evaluate_terminology_admission(spec: TerminologyTaskSpec) -> JsonObject:
    """Evaluate a terminology-task admission spec without claiming qualification."""
    _validate_spec(spec)
    blocking_reasons: list[str] = []

    if len(spec.systems) > 1:
        if spec.rules.mapping_mode == "exact_single_system":
            blocking_reasons.append("missing_crosswalk_for_multi_system")
        if spec.combine_classifications and (
            spec.equivalence_proof_ref is None or not spec.equivalence_proof_ref.strip()
        ):
            blocking_reasons.append("non_equivalent_classifications_combined")

    for artefact in spec.artefacts:
        if artefact.compartment != "public":
            continue
        if artefact.contains_restricted_terminology or (
            spec.rights_tier != "public" and artefact.kind == "terminology_export"
        ):
            blocking_reasons.append(
                f"restricted_terminology_in_public_artefact:{artefact.artefact_id}"
            )
        if artefact.contains_vectors and spec.rights_tier != "public":
            blocking_reasons.append(f"restricted_vectors_in_public_artefact:{artefact.artefact_id}")

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "task_id": spec.task_id,
        "use_case": spec.use_case,
        "systems": list(spec.systems),
        "edition": spec.edition,
        "rights_tier": spec.rights_tier,
        "licence_reference": spec.licence_reference,
        "combine_classifications": spec.combine_classifications,
        "equivalence_proof_ref": spec.equivalence_proof_ref,
        "rules": {
            "mention_required": spec.rules.mention_required,
            "assertion_attributes": list(spec.rules.assertion_attributes),
            "nil_policy": spec.rules.nil_policy,
            "nil_id": spec.rules.nil_id,
            "granularity": spec.rules.granularity,
            "mapping_mode": spec.rules.mapping_mode,
            "crosswalk_reference": spec.rules.crosswalk_reference,
        },
        "artefacts": [
            {
                "artefact_id": a.artefact_id,
                "kind": a.kind,
                "compartment": a.compartment,
                "contains_restricted_terminology": a.contains_restricted_terminology,
                "contains_vectors": a.contains_vectors,
            }
            for a in spec.artefacts
        ],
        "admitted": not blocking_reasons,
        "blocking_reasons": blocking_reasons,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "terminology_qualification": "unqualified",
        "clinical_qualification": "unqualified",
    }
    payload["digest"] = fingerprint(payload)
    return payload
