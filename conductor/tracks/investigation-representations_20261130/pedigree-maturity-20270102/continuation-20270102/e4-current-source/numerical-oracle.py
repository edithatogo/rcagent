"""Independent CM01.10 research oracle: exact finite allele transmission.

Original synthetic fixtures and hand-specified rational expectations. No
production module, numerical recurrence, patient data or third-party source is
imported. This is an engineering oracle, not clinical or comparator execution.
All loci are diploid autosomal, founders unrelated and noninbred, transmission
equiprobable, and mutation absent. MZ aliases share the same two inherited
founder alleles. The script is intentionally bounded to tiny pedigrees.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import json


@dataclass(frozen=True)
class Case:
    identifier: str
    rows: tuple[tuple[str, tuple[str, str] | None], ...]
    expected: tuple[tuple[str, ...], ...]
    mz_aliases: tuple[tuple[str, str], ...] = ()


CASES = (
    Case(
        "single_noninbred_founder",
        (("A", None),),
        (("1/2",),),
    ),
    Case(
        "trio",
        (("A", None), ("B", None), ("C", ("A", "B"))),
        (
            ("1/2", "0", "1/4"),
            ("0", "1/2", "1/4"),
            ("1/4", "1/4", "1/2"),
        ),
    ),
    Case(
        "full_siblings",
        (("A", None), ("B", None), ("C", ("A", "B")), ("D", ("A", "B"))),
        (
            ("1/2", "0", "1/4", "1/4"),
            ("0", "1/2", "1/4", "1/4"),
            ("1/4", "1/4", "1/2", "1/4"),
            ("1/4", "1/4", "1/4", "1/2"),
        ),
    ),
    Case(
        "half_siblings",
        (("A", None), ("B", None), ("E", None), ("C", ("A", "B")), ("D", ("A", "E"))),
        (
            ("1/2", "0", "0", "1/4", "1/4"),
            ("0", "1/2", "0", "1/4", "0"),
            ("0", "0", "1/2", "0", "1/4"),
            ("1/4", "1/4", "0", "1/2", "1/8"),
            ("1/4", "0", "1/4", "1/8", "1/2"),
        ),
    ),
    Case(
        "first_cousin_child",
        (
            ("G1", None), ("G2", None), ("U1", None), ("U2", None),
            ("S1", ("G1", "G2")), ("S2", ("G1", "G2")),
            ("C1", ("S1", "U1")), ("C2", ("S2", "U2")), ("J", ("C1", "C2")),
        ),
        (
            ("1/2", "0", "0", "0", "1/4", "1/4", "1/8", "1/8", "1/8"),
            ("0", "1/2", "0", "0", "1/4", "1/4", "1/8", "1/8", "1/8"),
            ("0", "0", "1/2", "0", "0", "0", "1/4", "0", "1/8"),
            ("0", "0", "0", "1/2", "0", "0", "0", "1/4", "1/8"),
            ("1/4", "1/4", "0", "0", "1/2", "1/4", "1/4", "1/8", "3/16"),
            ("1/4", "1/4", "0", "0", "1/4", "1/2", "1/8", "1/4", "3/16"),
            ("1/8", "1/8", "1/4", "0", "1/4", "1/8", "1/2", "1/16", "9/32"),
            ("1/8", "1/8", "0", "1/4", "1/8", "1/4", "1/16", "1/2", "9/32"),
            ("1/8", "1/8", "1/8", "1/8", "3/16", "3/16", "9/32", "9/32", "17/32"),
        ),
    ),
    Case(
        "full_sibling_child",
        (("A", None), ("B", None), ("C", ("A", "B")), ("D", ("A", "B")), ("E", ("C", "D"))),
        (
            ("1/2", "0", "1/4", "1/4", "1/4"),
            ("0", "1/2", "1/4", "1/4", "1/4"),
            ("1/4", "1/4", "1/2", "1/4", "3/8"),
            ("1/4", "1/4", "1/4", "1/2", "3/8"),
            ("1/4", "1/4", "3/8", "3/8", "5/8"),
        ),
    ),
    Case(
        "mz_with_descendants",
        (
            ("A", None), ("B", None), ("U", None), ("V", None),
            ("T1", ("A", "B")), ("T2", ("A", "B")),
            ("C1", ("T1", "U")), ("C2", ("T2", "V")),
        ),
        (
            ("1/2", "0", "0", "0", "1/4", "1/4", "1/8", "1/8"),
            ("0", "1/2", "0", "0", "1/4", "1/4", "1/8", "1/8"),
            ("0", "0", "1/2", "0", "0", "0", "1/4", "0"),
            ("0", "0", "0", "1/2", "0", "0", "0", "1/4"),
            ("1/4", "1/4", "0", "0", "1/2", "1/2", "1/4", "1/4"),
            ("1/4", "1/4", "0", "0", "1/2", "1/2", "1/4", "1/4"),
            ("1/8", "1/8", "1/4", "0", "1/4", "1/4", "1/2", "1/8"),
            ("1/8", "1/8", "0", "1/4", "1/4", "1/4", "1/8", "1/2"),
        ),
        (("T2", "T1"),),
    ),
)


def enumerate_founder_alleles(case: Case) -> tuple[list[list[Fraction]], int]:
    """Average literal allele-label identity over all independent transmissions."""
    aliases = dict(case.mz_aliases)
    ids = [person for person, _ in case.rows]
    assert len(set(ids)) == len(ids)
    transmissions = [person for person, parents in case.rows if parents is not None and person not in aliases]
    configurations = 4 ** len(transmissions)
    assert configurations <= 4096, "Research oracle is deliberately bounded."
    accumulators = [[Fraction(0) for _ in ids] for _ in ids]
    for choices in product(range(4), repeat=len(transmissions)):
        selections = dict(zip(transmissions, choices, strict=True))
        alleles: dict[str, tuple[str, str]] = {}
        for person, parents in case.rows:
            if person in aliases:
                assert parents == dict(case.rows)[aliases[person]], "MZ identities require matching parentage."
                alleles[person] = alleles[aliases[person]]
            elif parents is None:
                alleles[person] = (f"{person}:founder-allele-1", f"{person}:founder-allele-2")
            else:
                first, second = parents
                choice = selections[person]
                alleles[person] = (alleles[first][choice // 2], alleles[second][choice % 2])
        for row, first in enumerate(ids):
            for column, second in enumerate(ids):
                matches = sum(a == b for a in alleles[first] for b in alleles[second])
                accumulators[row][column] += Fraction(matches, 4)
    return [[value / configurations for value in row] for row in accumulators], configurations


def receipt() -> dict[str, object]:
    observed: list[dict[str, object]] = []
    cells = 0
    configurations_total = 0
    for case in CASES:
        phi, configurations = enumerate_founder_alleles(case)
        expected = [[Fraction(value) for value in row] for row in case.expected]
        assert phi == expected, f"Hand oracle disagreement: {case.identifier}"
        assert all(phi[i][j] == phi[j][i] for i in range(len(phi)) for j in range(len(phi)))
        cells += len(phi) ** 2
        configurations_total += configurations
        observed.append({
            "case": case.identifier,
            "ids": [person for person, _ in case.rows],
            "parents": {person: parents for person, parents in case.rows},
            "mz_aliases": dict(case.mz_aliases),
            "transmission_configurations": configurations,
            "phi_exact": [[str(value) for value in row] for row in phi],
            "phi": [[float(value) for value in row] for row in phi],
            "A_exact": [[str(2 * value) for value in row] for row in phi],
            "F_exact": [str(2 * phi[i][i] - 1) for i in range(len(phi))],
            "result": "pass_against_independently_specified_rational_matrix",
        })
    trio, _ = enumerate_founder_alleles(CASES[1])
    siblings, _ = enumerate_founder_alleles(CASES[2])
    trio_pair = [[trio[i][j] for j in (0, 2)] for i in (0, 2)]
    sibling_pair = [[siblings[i][j] for j in (2, 3)] for i in (2, 3)]
    assert trio_pair == sibling_pair
    return {
        "oracle_id": "cm01-original-founder-allele-enumeration-v1",
        "reviewer_class": "agent_engineering_research",
        "production_imports": [],
        "third_party_source_copied": False,
        "data_classification": "original_synthetic",
        "assumptions": [
            "diploid_autosomal_single_locus",
            "unrelated_noninbred_founders_with_distinct_allele_labels",
            "independent_equiprobable_meiotic_transmission",
            "no_mutation_or_error",
            "declared_MZ_aliases_share_inherited_allele_pair",
        ],
        "cases_passed": len(observed),
        "matrix_cells_checked": cells,
        "transmission_configurations_enumerated": configurations_total,
        "numeric_comparison_absolute_tolerance": 1e-12,
        "cases": observed,
        "inverse_counterexample": {
            "result": "NON_IDENTIFIABLE_INVERSE",
            "parent_child_pair": ["trio.A", "trio.C"],
            "sibling_pair": ["full_siblings.C", "full_siblings.D"],
            "equal_observed_submatrices_exact": [[str(value) for value in row] for row in trio_pair],
            "scope": "identified_observed_pairs_with_unrepresented_ancestors; not equal full pedigrees",
        },
        "maintained_comparator_execution": "not_performed_by_this_oracle",
        "holdout_status": "development_oracle_not_a_frozen_held_out_experiment",
    }


if __name__ == "__main__":
    print(json.dumps(receipt(), indent=2))
