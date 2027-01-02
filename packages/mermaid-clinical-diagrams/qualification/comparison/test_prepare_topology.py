"""Independent checks for preparation-only exact family-template grouping."""

from __future__ import annotations

import unittest
from itertools import permutations

import pytest
from prepare_topology import (
    Family,
    IsomorphismLimitError,
    SourceFormatError,
    group_families,
    isomorphic,
    source_families,
)


def graph(count: int, edges: tuple[tuple[int, int], ...], path: str = "literal") -> Family:
    return Family(path, "synthetic", tuple(str(i) for i in range(count)), (True,) * count, edges)


def exhaustive_oracle(left: Family, right: Family) -> bool:
    if len(left.members) != len(right.members):
        return False
    target = set(right.edges)
    for order in permutations(range(len(left.members))):
        if any(left.represented[i] != right.represented[order[i]] for i in range(len(order))):
            continue
        if {(order[a], order[b]) for a, b in left.edges} == target:
            return True
    return False


class TopologyPreparationTests(unittest.TestCase):
    def test_source_header_aliases_never_become_people(self) -> None:
        for header in [
            "FID ID Father Mother Sex Phenotype",
            "family_id sample_id paternal_id maternal_id sex phenotype",
        ]:
            families = source_families(header + "\nF person 0 0 1 1\n", "header-alias")
            assert len(families) == 1
            assert families[0].members == ("person",)

    def test_renaming_rows_annotations_and_parent_slots_do_not_split(self) -> None:
        first = source_families("F a 0 0 1 1\nF b 0 0 2 1\nF c a b 2 2\n", "one")
        second = source_families(
            "fid\tiid\tfather\tmother\tsex\tphenotype\nG Δ R Q 0 -9\nG Q 0 0 0 2\nG R 0 0 0 2\n",
            "two",
        )
        assert isomorphic(first[0], second[0])
        assert len(group_families(first + second)) == 1

    def test_same_colour_signature_is_not_equality(self) -> None:
        cycle = graph(6, tuple((i, (i + 1) % 6) for i in range(6)))
        triangles = graph(6, ((0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)))
        assert not isomorphic(cycle, triangles)
        with pytest.raises(IsomorphismLimitError):
            isomorphic(cycle, triangles, max_states=0)

    def test_direction_is_preserved(self) -> None:
        assert not isomorphic(graph(3, ((0, 1), (0, 2))), graph(3, ((1, 0), (2, 0))))

    def test_all_four_node_dags_match_independent_permutation_oracle(self) -> None:
        choices = tuple((a, b) for a in range(4) for b in range(a + 1, 4))
        dags = [
            graph(4, tuple(edge for bit, edge in enumerate(choices) if mask & (1 << bit)))
            for mask in range(64)
        ]
        for index, left in enumerate(dags):
            for right in dags[index:]:
                assert isomorphic(left, right) == exhaustive_oracle(left, right)

    def test_missing_reference_is_not_promoted_to_a_represented_person(self) -> None:
        absent = source_families("F c p 0 1 1\n", "absent")[0]
        supplied = source_families("F p 0 0 2 1\nF c p 0 1 1\n", "supplied")[0]
        assert sum(absent.represented) == 1
        assert not isomorphic(absent, supplied)

    def test_unknown_zero_never_creates_phantom_parent(self) -> None:
        person = source_families("F c 0 0 0 -9\n", "literal")[0]
        assert person.members == ("c",)
        assert person.edges == ()

    def test_family_ids_are_separate_instances(self) -> None:
        families = source_families("F1 x 0 0 1 1\nF2 x 0 0 2 2\n", "two")
        assert len(families) == 2
        assert len(group_families(families)) == 1

    def test_malformed_input_is_retained_as_rejection(self) -> None:
        with pytest.raises(SourceFormatError, match="expected at least six"):
            source_families("F p 0 0\n", "bad")
        with pytest.raises(SourceFormatError, match="duplicate source person"):
            source_families("F p 0 0 1 1\nF p 0 0 1 1\n", "bad")
        with pytest.raises(SourceFormatError, match="repeated parent"):
            source_families("F p 0 0 1 1\nF c p p 2 2\n", "bad")

    def test_whole_graph_and_disconnected_extension_need_explicit_lineage(self) -> None:
        assert not isomorphic(graph(3, ((0, 2), (1, 2))), graph(4, ((0, 2), (1, 2))))
        # Whole-topology comparison intentionally does not invent generator lineages.


if __name__ == "__main__":
    unittest.main()
