"""Read-only adjudication of retained synthetic observations; no product execution."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
RAW = OUT.parent / "heldout-generated-v2-attempt-1"
PREP = OUT.parents[1] / "generated-v2-preparation/evaluation/pedigree/generated-v2"
CANDIDATE = Path("/tmp/pedigree-evaluation-candidate-4e2")
PACKAGE = CANDIDATE / "packages/mermaid-clinical-diagrams"
EXPECTED_HEAD = "4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a"
EXPECTED_FREEZE = "35fd06f379b7c953c84d0533d0f5b054fd943b3cd532df81539a77ba83fd92ea"


def read(path):
    return json.loads(path.read_text())


def digest(path):
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": sha256(data).hexdigest()}


def save(name, value):
    with (OUT / name).open("x") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def git(*args):
    return subprocess.run(["git", "-C", str(CANDIDATE), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def snapshot():
    raw = [{**digest(path), "path": str(path.relative_to(RAW))}
           for path in sorted(RAW.rglob("*")) if path.is_file()]
    freeze = read(PREP / "freeze.json")
    frozen = [digest(PREP / item["path"]) for item in freeze["files"]]
    assert all(item["sha256"] == actual["sha256"] and item["bytes"] == actual["bytes"]
               for item, actual in zip(freeze["files"], frozen))
    assert digest(PREP / "freeze.json")["sha256"] == EXPECTED_FREEZE
    source = [digest(CANDIDATE / item["path"])
              for item in read(RAW / "binding-closure.json")["expected"]["sourceFiles"]]
    assert all(item["sha256"] == actual["sha256"]
               for item, actual in zip(read(RAW / "binding-closure.json")["expected"]["sourceFiles"], source))
    contracts = [digest(PACKAGE / path) for path in [
        "docs/pedigree-v0.md", "docs/interchange-and-admission.md",
        "docs/contract-testing.md", "docs/symbol-profile.md",
        "test/generated-robustness.test.mjs"]]
    return {"head": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
            "gitStatus": git("status", "--porcelain=v1"),
            "rawFileCount": len(raw),
            "rawTreeDigestMethod": "SHA-256 of compact JSON sorted list of relative path, byte count and SHA-256",
            "rawTreeSha256": sha256(json.dumps(raw, separators=(",", ":")).encode()).hexdigest(),
            "rawFiles": raw, "freeze": digest(PREP / "freeze.json"),
            "frozenPreparationFiles": frozen, "boundProductionFiles": source,
            "preExistingContractFiles": contracts}


def difference(left, right, location=""):
    if isinstance(left, dict) and isinstance(right, dict):
        return [entry for key in sorted(left.keys() | right.keys())
                for entry in difference(left.get(key), right.get(key), location + "/" + key)]
    if left != right:
        return [{"path": location, "original": left, "permuted": right}]
    return []


def nodes(layout):
    fields = ["id", "x", "y", "radius", "width", "height", "box", "rank", "symbol"]
    return {node["id"]: {key: node[key] for key in fields} for node in layout["nodes"]}


def reverse_declarations(source):
    lines = source.split("\n")
    for prefix in ["person ", "parent "]:
        positions = [number for number, line in enumerate(lines) if line.startswith(prefix)]
        replacements = list(reversed([lines[number] for number in positions]))
        for number, replacement in zip(positions, replacements):
            lines[number] = replacement
    return "\n".join(lines)


def inspect():
    completions = [read(path) for path in sorted((RAW / "attempt-records").glob("*/*.completion.json"))
                   if path.name != "_slot.completion.json"]
    assert len(completions) == 258
    assert len({(entry["slot"], entry["endpoint"]) for entry in completions}) == 258
    counts = dict(Counter(entry["status"] for entry in completions))
    assert counts == {"pass": 252, "fail": 6}
    summary = read(RAW / "summary.json")
    families = []
    for family in ["H01", "H02", "H03", "H04", "H05", "H06"]:
        original = RAW / (family + "-original")
        permuted = RAW / (family + "-permuted")
        base = read(original / "layout.json")
        altered = read(permuted / "layout.json")
        base_nodes, altered_nodes = nodes(base), nodes(altered)
        delta = difference(base_nodes, altered_nodes)
        parsed = read(original / "parsed.json")
        parsed["persons"].reverse()
        parsed["parentages"].reverse()
        ordered_fields_equal = parsed == read(permuted / "parsed.json")
        oracle = read(original / "independent-oracle.json")
        person_glyphs = difference(
            {item["id"]: item for item in read(original / "default-observations.json")["persons"]},
            {item["id"]: item for item in read(permuted / "default-observations.json")["persons"]})
        checks = [{"left": left, "right": right,
                   "original": base_nodes[left]["x"] < base_nodes[right]["x"],
                   "permuted": altered_nodes[left]["x"] < altered_nodes[right]["x"]}
                  for left, right in oracle["leftOf"]]
        endpoints = [{"endpoint": item["endpoint"], "status": item["status"]}
                     for item in read(permuted / "receipt.json")["endpoints"]]
        families.append({"family": family,
            "primaryStatus": "fail",
            "classification": "overstrict-exact-coordinate-expectation-for-a-source-order-changing-transformation",
            "personCount": len(base_nodes),
            "movedPersonCount": len({item["path"].split("/")[1] for item in delta}),
            "changedNodeFields": sorted({"/".join(item["path"].split("/")[2:]) for item in delta}),
            "nodeDifferences": delta, "retainedSvgPersonDifferences": person_glyphs,
            "originalCanvas": {"width": base["width"], "height": base["height"]},
            "permutedCanvas": {"width": altered["width"], "height": altered["height"]},
            "parsedExactlyMatchesPersonsAndParentagesArrayReversal": ordered_fields_equal,
            "inputExactlyMatchesFrozenPermutation": reverse_declarations((original / "input.mmd").read_text()) == (permuted / "input.mmd").read_text(),
            "birthOrderChecks": checks, "recordedEndpointStatuses": endpoints})
        assert ordered_fields_equal
        assert all(item["original"] and item["permuted"] for item in checks)
        assert families[-1]["changedNodeFields"] == ["box/x", "x"]
        assert families[-1]["inputExactlyMatchesFrozenPermutation"]
    return {"mode": "post hoc read-only inspection of retained observations; no rescoring",
            "candidateCommit": EXPECTED_HEAD, "freezeSha256": EXPECTED_FREEZE,
            "rawSummarySha256": digest(RAW / "summary.json")["sha256"],
            "rawPrimarySlots": summary["primarySlots"], "rawBoundarySlots": summary["boundarySlots"],
            "rawFamilyResults": summary["familyResults"],
            "durableEndpointCounts": counts, "rawQualificationEligible": summary["qualificationEligible"],
            "families": families}


if __name__ == "__main__":
    phase = sys.argv[1]
    current = snapshot()
    assert current["head"] == EXPECTED_HEAD and current["gitStatus"] == ""
    if phase == "before":
        save("inputs-before.json", current)
        observations = inspect()
        save("recorded-observations.json", observations)
        print(json.dumps({"phase": phase, "rawFileCount": current["rawFileCount"],
                          "rawTreeSha256": current["rawTreeSha256"],
                          "durableEndpointCounts": observations["durableEndpointCounts"]}))
    elif phase == "after":
        before = read(OUT / "inputs-before.json")
        save("input-integrity-closure.json", {
            "recordedAt": datetime.now(timezone.utc).isoformat(), "unchanged": current == before,
            "beforeManifest": "inputs-before.json", "beforeManifestSha256": digest(OUT / "inputs-before.json")["sha256"],
            "beforeRawTreeSha256": before["rawTreeSha256"], "afterRawTreeSha256": current["rawTreeSha256"],
            "candidateHead": current["head"], "candidateTree": current["tree"], "candidateGitStatus": current["gitStatus"],
            "rawFiles": current["rawFileCount"], "frozenPreparationFiles": len(current["frozenPreparationFiles"]),
            "boundProductionFiles": len(current["boundProductionFiles"]),
            "preExistingContractFiles": len(current["preExistingContractFiles"]),
            "limitations": "Content hashes and working-tree state only; no filesystem-complete dependency attestation."})
        assert current == before
        print(json.dumps({"phase": phase, "unchanged": True, "rawFileCount": current["rawFileCount"]}))
    else:
        raise ValueError("Expected before or after")
