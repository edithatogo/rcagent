"""Tests for bounded Track 17 DM06.1 terminology-task admission contracts."""

from __future__ import annotations

import pytest

from tools.decision_linking import NIL_ID
from tools.decision_terminology_admission import (
    SCHEMA_VERSION,
    ArtefactEntry,
    TaskRules,
    TerminologyTaskSpec,
    evaluate_terminology_admission,
)


def _valid_rules(
    *,
    mapping_mode: str = "exact_single_system",
    crosswalk_reference: str | None = None,
    nil_policy: str = "explicit_nil_slot",
    nil_id: str = NIL_ID,
    granularity: str = "concept",
    assertion_attributes: tuple[str, ...] = ("negated", "uncertain", "experiencer"),
) -> TaskRules:
    return TaskRules(
        mention_required=True,
        assertion_attributes=assertion_attributes,
        nil_policy=nil_policy,
        nil_id=nil_id,
        granularity=granularity,
        mapping_mode=mapping_mode,
        crosswalk_reference=crosswalk_reference,
    )


def _valid_spec(
    *,
    systems: tuple[str, ...] = ("SNOMED_CT",),
    edition: str = "2026-01-synthetic-fixture",
    rights_tier: str = "public",
    rules: TaskRules | None = None,
    artefacts: tuple[ArtefactEntry, ...] = (),
    combine_classifications: bool = False,
    equivalence_proof_ref: str | None = None,
) -> TerminologyTaskSpec:
    return TerminologyTaskSpec(
        task_id="dm06-1-example",
        use_case="synthetic safety-factor mention coding",
        systems=systems,
        edition=edition,
        rights_tier=rights_tier,
        licence_reference="synthetic-cc0-placeholder",
        rules=rules if rules is not None else _valid_rules(),
        artefacts=artefacts,
        combine_classifications=combine_classifications,
        equivalence_proof_ref=equivalence_proof_ref,
    )


def test_admits_single_system_public_synthetic_task() -> None:
    artefact = ArtefactEntry(
        artefact_id="fixture-01",
        kind="synthetic_fixture",
        compartment="public",
        contains_restricted_terminology=False,
        contains_vectors=False,
    )
    result = evaluate_terminology_admission(_valid_spec(artefacts=(artefact,)))

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["task_id"] == "dm06-1-example"
    assert result["admitted"] is True
    assert result["blocking_reasons"] == []
    assert result["authority_label"] == "advisory_candidate"
    assert result["authorises_action"] is False
    assert result["terminology_qualification"] == "unqualified"
    assert result["clinical_qualification"] == "unqualified"
    digest = result["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    assert result == evaluate_terminology_admission(_valid_spec(artefacts=(artefact,)))


def test_blocks_combining_non_equivalent_classifications_without_proof() -> None:
    spec = _valid_spec(
        systems=("ICD-10-AM", "HFACS"),
        rules=_valid_rules(
            mapping_mode="crosswalk_declared",
            crosswalk_reference="crosswalk-ref-v1",
        ),
        combine_classifications=True,
    )
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "non_equivalent_classifications_combined" in reasons


def test_allows_multi_system_with_declared_crosswalk_without_combining() -> None:
    spec = _valid_spec(
        systems=("ICPS", "HFACS"),
        rules=_valid_rules(
            mapping_mode="crosswalk_declared",
            crosswalk_reference="crosswalk-icps-hfacs-v1",
        ),
        combine_classifications=False,
    )
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is True
    assert result["blocking_reasons"] == []


def test_blocks_multi_system_with_exact_single_system_mapping() -> None:
    spec = _valid_spec(
        systems=("SNOMED_CT", "ICD-10"),
        rules=_valid_rules(mapping_mode="exact_single_system"),
    )
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "missing_crosswalk_for_multi_system" in reasons


def test_allows_combining_when_equivalence_proof_is_declared() -> None:
    spec = _valid_spec(
        systems=("ICD-10", "ICD-10-AM"),
        rules=_valid_rules(
            mapping_mode="crosswalk_declared",
            crosswalk_reference="crosswalk-icd10-am-v1",
        ),
        combine_classifications=True,
        equivalence_proof_ref="equivalence-audit-2026-01",
    )
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is True
    assert result["blocking_reasons"] == []


def test_blocks_restricted_terminology_and_vectors_in_public_artefacts() -> None:
    export = ArtefactEntry(
        artefact_id="snomed-export",
        kind="terminology_export",
        compartment="public",
        contains_restricted_terminology=True,
        contains_vectors=False,
    )
    vectors = ArtefactEntry(
        artefact_id="sapbert-vectors",
        kind="embedding_vectors",
        compartment="public",
        contains_restricted_terminology=False,
        contains_vectors=True,
    )
    spec = _valid_spec(rights_tier="restricted", artefacts=(export, vectors))
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "restricted_terminology_in_public_artefact:snomed-export" in reasons
    assert "restricted_vectors_in_public_artefact:sapbert-vectors" in reasons


def test_allows_restricted_terminology_and_vectors_in_restricted_compartment() -> None:
    export = ArtefactEntry(
        artefact_id="snomed-export",
        kind="terminology_export",
        compartment="restricted",
        contains_restricted_terminology=True,
        contains_vectors=False,
    )
    vectors = ArtefactEntry(
        artefact_id="sapbert-vectors",
        kind="embedding_vectors",
        compartment="local",
        contains_restricted_terminology=False,
        contains_vectors=True,
    )
    spec = _valid_spec(rights_tier="restricted", artefacts=(export, vectors))
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is True
    assert result["blocking_reasons"] == []


def test_rejects_public_export_when_rights_tier_is_not_public() -> None:
    export = ArtefactEntry(
        artefact_id="local-icps",
        kind="terminology_export",
        compartment="public",
        contains_restricted_terminology=False,
        contains_vectors=False,
    )
    spec = _valid_spec(rights_tier="local_only", artefacts=(export,))
    result = evaluate_terminology_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "restricted_terminology_in_public_artefact:local-icps" in reasons


def test_structural_validation_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="task_id"):
        evaluate_terminology_admission(
            TerminologyTaskSpec(
                task_id=" ",
                use_case="u",
                systems=("HFACS",),
                edition="e1",
                rights_tier="public",
                licence_reference="lic",
                rules=_valid_rules(),
            )
        )
    with pytest.raises(ValueError, match="systems"):
        evaluate_terminology_admission(_valid_spec(systems=()))
    with pytest.raises(ValueError, match="unsupported terminology system"):
        evaluate_terminology_admission(_valid_spec(systems=("MESH",)))
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_terminology_admission(_valid_spec(systems=("HFACS", "HFACS")))
    with pytest.raises(ValueError, match="rights_tier"):
        evaluate_terminology_admission(_valid_spec(rights_tier="commercial"))
    with pytest.raises(ValueError, match="assertion_attributes"):
        evaluate_terminology_admission(_valid_spec(rules=_valid_rules(assertion_attributes=())))
    with pytest.raises(ValueError, match="unsupported assertion"):
        evaluate_terminology_admission(
            _valid_spec(rules=_valid_rules(assertion_attributes=("sentiment",)))
        )
    with pytest.raises(ValueError, match="nil_policy"):
        evaluate_terminology_admission(_valid_spec(rules=_valid_rules(nil_policy="silent_drop")))
    with pytest.raises(ValueError, match="nil_id"):
        evaluate_terminology_admission(_valid_spec(rules=_valid_rules(nil_id="wrong.nil")))
    with pytest.raises(ValueError, match="granularity"):
        evaluate_terminology_admission(_valid_spec(rules=_valid_rules(granularity="word")))
    with pytest.raises(ValueError, match="mapping_mode"):
        evaluate_terminology_admission(_valid_spec(rules=_valid_rules(mapping_mode="guess")))
    with pytest.raises(ValueError, match="crosswalk_reference"):
        evaluate_terminology_admission(
            _valid_spec(rules=_valid_rules(mapping_mode="crosswalk_declared"))
        )
    with pytest.raises(ValueError, match="crosswalk_reference must be None"):
        evaluate_terminology_admission(
            _valid_spec(
                rules=_valid_rules(
                    mapping_mode="exact_single_system",
                    crosswalk_reference="unexpected",
                )
            )
        )
    with pytest.raises(ValueError, match="artefact_id"):
        evaluate_terminology_admission(
            _valid_spec(
                artefacts=(
                    ArtefactEntry(
                        artefact_id="",
                        kind="schema_only",
                        compartment="public",
                        contains_restricted_terminology=False,
                        contains_vectors=False,
                    ),
                )
            )
        )
    with pytest.raises(ValueError, match="kind"):
        evaluate_terminology_admission(
            _valid_spec(
                artefacts=(
                    ArtefactEntry(
                        artefact_id="a1",
                        kind="raw_dump",
                        compartment="public",
                        contains_restricted_terminology=False,
                        contains_vectors=False,
                    ),
                )
            )
        )
    with pytest.raises(ValueError, match="compartment"):
        evaluate_terminology_admission(
            _valid_spec(
                artefacts=(
                    ArtefactEntry(
                        artefact_id="a1",
                        kind="schema_only",
                        compartment="external",
                        contains_restricted_terminology=False,
                        contains_vectors=False,
                    ),
                )
            )
        )
    dup = ArtefactEntry(
        artefact_id="dup-1",
        kind="schema_only",
        compartment="public",
        contains_restricted_terminology=False,
        contains_vectors=False,
    )
    with pytest.raises(ValueError, match="duplicate artefact_id"):
        evaluate_terminology_admission(_valid_spec(artefacts=(dup, dup)))
