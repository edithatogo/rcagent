"""Frozen non-identifiability witness using actual independently calculated phi."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--numerical-result", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
source = args.numerical_result / "E4-01" / "phi.csv"
with source.open() as handle:
    data = list(csv.reader(handle))
ids = data[0][1:]
matrix = [[float(value) for value in row[1:]] for row in data[1:]]


def submatrix(pair):
    return [[matrix[ids.index(a)][ids.index(b)] for b in pair] for a in pair]


parent_child = submatrix(["A", "C"])
full_siblings = submatrix(["C", "D"])
expected = [[0.5, 0.25], [0.25, 0.5]]
receipt = {"schemaVersion": 1, "requirement": "PM-A04", "inputSha256": hashlib.sha256(source.read_bytes()).hexdigest(), "sourceCase": "E4-01", "parentChildIds": ["A", "C"], "fullSiblingIds": ["C", "D"], "observedPhiParentChild": parent_child, "observedPhiFullSiblings": full_siblings, "expectedPhi": expected, "distinctSourceRelations": "A is an explicit parent of C; C and D have the same two explicit parents and no parent-child edge.", "outcome": "passed" if parent_child == full_siblings == expected else "failed", "inference": "This pairwise relatedness submatrix cannot uniquely identify whether the relationship is parent-child or full-sibling. The complete source graph retains the distinction.", "scope": "A concrete non-identifiability counterexample, not a claim that every complete pedigree matrix has the same ambiguity. No inverse graph reconstruction algorithm is introduced."}
with args.output.open("x") as handle:
    handle.write(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"outcome": receipt["outcome"]}))
