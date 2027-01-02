# Preparation-only source topology inventory

This directory contains a standalone utility for CM01.11 source preparation.
It imports no production/comparator implementation and makes no rendering,
benchmark, provider or scoring call.

Run from the repository root with Python 3.14:

```bash
python3.14 packages/mermaid-clinical-diagrams/qualification/comparison/prepare_topology.py \
  --root evaluation/pedigree/comparators/preparation-20270102 \
  --output evaluation/pedigree/comparators/preparation-20270102/topology-inventory.json \
  --overlap-output evaluation/pedigree/comparators/preparation-20270102/corpus/overlap-audit.json
python3.14 -m pytest -q packages/mermaid-clinical-diagrams/qualification/comparison/test_prepare_topology.py
```

The tests compare the exact matcher against an independent exhaustive permutation
oracle for 2,080 pairs of four-node ordered DAGs, and cover header aliases,
direction, color-refinement collisions, missing references, unknown parents,
separate family IDs, malformed inputs and the limits of whole-topology grouping.

The inventory groups supplied directed parent graphs while ignoring identifying
names, row order, sex/phenotype/annotation variants and parent-slot order. Missing
referenced people remain distinct from represented rows. This is a conservative
source-template grouping rule, not a pedigree validator, biological inference,
clinical conformance oracle or proof of distinct generator ancestry.

See the [preparation dossier](../../../../evaluation/pedigree/comparators/preparation-20270102/README.md)
for source rights, excluded lineages, the retained first-attempt failure, frozen
comparison definitions and the unfulfilled implementation/receiving gates.
