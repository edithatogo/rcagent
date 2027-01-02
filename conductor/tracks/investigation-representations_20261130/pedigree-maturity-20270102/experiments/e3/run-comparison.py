"""Frozen synthetic, test-only comparator orchestration; no production imports."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--package", type=Path, required=True)
parser.add_argument("--pypedigree", type=Path, required=True)
parser.add_argument("--ped-draw", type=Path, required=True)
parser.add_argument("--time-executable", type=Path, default=Path("/usr/bin/time"))
parser.add_argument("--case-id", action="append", help="Execute only named frozen cases; all expected answers and repetitions remain fixed.")
parser.add_argument("--tool", action="append", choices=("rcagent", "pypedigree", "ped_draw"), help="Execute a named tool on the unchanged frozen cases.")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
pins = {"pypedigree": "3254662e3a0e8b05751e736911ad50a76d54848c", "ped_draw": "ebd8bee87f5228452c541d50162741f7d71abde3"}
for tool, directory in (("pypedigree", args.pypedigree), ("ped_draw", args.ped_draw)):
    head = subprocess.check_output(["git", "-C", str(directory), "rev-parse", "HEAD"], text=True).strip()
    if head != pins[tool]:
        raise SystemExit("Unexpected comparator revision: " + tool)
corpus = json.loads((HERE / "corpus.json").read_text())
eligibility = json.loads((HERE / "eligibility.json").read_text())
selected = set(args.case_id or [case["id"] for case in corpus["cases"]])
if not selected <= {case["id"] for case in corpus["cases"]}:
    raise SystemExit("Unknown frozen case selection")
args.output.mkdir(parents=True, exist_ok=False)


def compare(expected, observed):
    wanted, found = {tuple(x) for x in expected}, {tuple(x) for x in observed}
    return {"expectedCount": len(wanted), "observedCount": len(found), "missing": sorted(wanted - found), "extra": sorted(found - wanted), "preserved": wanted == found}


# Discriminating scoring checks prevent successful execution being equated with equality.
assert compare([["A", "B"]], [["A", "C"]])["preserved"] is False
assert compare([["A", "B"]], [])['missing'] == [("A", "B")]
assert compare([], [["A", "B"]])['extra'] == [("A", "B")]


def execute(command, destination, name, stdout_path=None):
    rss_file = destination / (name + ".resource.json")
    wrapped = [str(args.time_executable), "-f", '{"maxRssKiB":%M,"userSeconds":%U,"systemSeconds":%S,"elapsedSeconds":%e}', "-o", str(rss_file), *command]
    began = time.perf_counter()
    try:
        run = subprocess.run(wrapped, text=True, capture_output=True, timeout=30, check=False)
        (stdout_path or destination / (name + ".stdout.txt")).write_text(run.stdout)
        (destination / (name + ".stderr.txt")).write_text(run.stderr)
        resource = json.loads(rss_file.read_text().splitlines()[-1]) if rss_file.exists() else None
        return {"command": command, "exitCode": run.returncode, "wallSeconds": time.perf_counter() - began, "resource": resource}
    except subprocess.TimeoutExpired as error:
        (destination / (name + ".stderr.txt")).write_text(str(error))
        return {"command": command, "exitCode": None, "wallSeconds": time.perf_counter() - began, "outcome": "timeout"}


def graphical_checks(tool, destination, semantics):
    svg = ET.parse(destination / "result.svg").getroot()
    viewbox = [float(x) for x in svg.attrib["viewBox"].replace(",", " ").split()]
    finite = len(viewbox) == 4 and all(math.isfinite(x) for x in viewbox) and viewbox[2] > 0 and viewbox[3] > 0
    nodes = []
    for element in svg.iter():
        classes = element.attrib.get("class", "").split()
        if (tool == "rcagent" and "pedigree-person" in classes) or (tool == "pypedigree" and "node" in classes):
            nodes.append(element.attrib.get("data-id"))
        elif tool == "ped_draw" and "node" in classes:
            title = element.find("{http://www.w3.org/2000/svg}title")
            if title is not None:
                nodes.append(title.text)
    glyphs = compare([[x] for x in semantics["sourceGlyphIds"]], [[x] for x in nodes if x in semantics["sourceGlyphIds"]])
    positions = semantics.get("positions", [])
    collisions = []
    for i, a in enumerate(positions):
        for b in positions[i + 1:]:
            if a["familyId"] == b["familyId"] and a["id"] != b["id"] and abs(a["x"] - b["x"]) < 1e-6 and abs(a["y"] - b["y"]) < 1e-6:
                collisions.append([a["id"], b["id"]])
    return {"finitePositiveViewBox": finite, "sourceGlyphPresence": glyphs, "coincidentSourceCentres": collisions, "criticalErrorCount": int(not finite) + len(glyphs["missing"]) + len(collisions), "scope": "Limited deterministic graphical checks, not complete geometric or clinical interpretation validation"}


def graphviz_semantics(destination, semantics):
    graph = json.loads((destination / "graph.json").read_text())
    objects = {node["_gvid"]: node for node in graph.get("objects", [])}
    adjacency = {node["name"]: set() for node in objects.values()}
    for edge in graph.get("edges", []):
        a, b = objects[edge["tail"]]["name"], objects[edge["head"]]["name"]
        adjacency[a].add(b)
        adjacency[b].add(a)
    family_by_person = {person: family for family, person in semantics["persons"]}
    visible = {node["name"]: node for node in objects.values() if node.get("shape") in ("box", "oval", "diamond")}
    edges = []
    for name, neighbours in adjacency.items():
        if not name.startswith("children_"):
            continue
        spouse = "spouse_" + name.removeprefix("children_")
        parents = adjacency.get(spouse, set()) & visible.keys()
        children = neighbours & visible.keys()
        edges.extend([[family_by_person.get(child, "unmapped"), parent, child] for parent in sorted(parents) for child in sorted(children)])
    semantics["renderedGeneticEdges"] = edges
    semantics["positions"] = [{"familyId": family_by_person.get(name, "unmapped"), "id": name, "x": float(node["pos"].split(",")[0]), "y": float(node["pos"].split(",")[1])} for name, node in visible.items()]
    semantics["renderedFindingDistinctness"] = "White glyphs conflate unknown and absent in this tool; parsed statuses are reported separately."


records = []
for case in corpus["cases"]:
    if case["id"] not in selected:
        continue
    case_root = args.output / case["id"]
    case_root.mkdir()
    text = "".join("\t".join(str(row[field]) for field in ("familyId", "individualId", "paternalId", "maternalId", "sex", "phenotype")) + "\n" for row in case["rows"])
    (case_root / "input.fam").write_text(text)
    (case_root / "input-header.ped").write_text("FID\tIID\tPAT\tMAT\tSEX\tPHENO\n" + text)
    for tool in (args.tool or ("rcagent", "pypedigree", "ped_draw")):
        slot = {"caseId": case["id"], "templateId": case["templateId"], "stratum": case["stratum"], "tool": tool, "attempts": [], "outcome": "not_run"}
        for attempt in range(1, eligibility["timingRepetitions"] + 1):
            destination = case_root / tool / f"attempt-{attempt}"
            destination.mkdir(parents=True)
            if tool == "rcagent":
                command = ["node", str(HERE / "rcagent-run.mjs"), str(args.package), str(case_root / "input.fam"), str(destination)]
            elif tool == "pypedigree":
                command = [sys.executable, str(HERE / "pypedigree-run.py"), str(args.pypedigree), str(case_root / "input.fam"), str(destination)]
            else:
                command = [sys.executable, str(HERE / "peddraw-run.py"), str(args.ped_draw), str(case_root / "input-header.ped"), str(destination)]
            calls = [execute(command, destination, "model-render")]
            if tool == "ped_draw" and calls[-1]["exitCode"] == 0:
                calls.append(execute(["dot", "-Tsvg", str(destination / "result.dot")], destination, "svg", destination / "result.svg"))
                calls.append(execute(["dot", "-Tjson", str(destination / "result.dot")], destination, "graph", destination / "graph.json"))
            attempt_record = {"attempt": attempt, "calls": calls, "wallSeconds": sum(c["wallSeconds"] for c in calls), "outcome": "completed" if all(c["exitCode"] == 0 for c in calls) else "execution_error"}
            attempt_record["maxProcessRssKiB"] = max((c.get("resource", {}).get("maxRssKiB", 0) for c in calls if c.get("resource")), default=None)
            slot["attempts"].append(attempt_record)
            if attempt != 1:
                continue
            if attempt_record["outcome"] != "completed":
                slot["outcome"] = "execution_error"
                continue
            try:
                semantics = json.loads((destination / "semantics.json").read_text())
                if tool == "ped_draw":
                    graphviz_semantics(destination, semantics)
                    (destination / "semantics.json").write_text(json.dumps(semantics, indent=2) + "\n")
                expected_edges = [edge[:3] for edge in case["expected"]["geneticEdges"]]
                checks = {"persons": compare(case["expected"]["persons"], semantics["persons"]), "geneticEdges": compare(expected_edges, semantics["geneticEdges"]), "findings": compare(case["expected"]["findings"], semantics["findings"])}
                if "renderedGeneticEdges" in semantics:
                    checks["renderedGeneticEdges"] = compare(expected_edges, semantics["renderedGeneticEdges"])
                graphics = graphical_checks(tool, destination, semantics)
                slot.update(outcome="passed" if all(c["preserved"] for c in checks.values()) and graphics["criticalErrorCount"] == 0 else "failed", semanticChecks=checks, graphicalChecks=graphics)
            except (KeyError, ValueError, ET.ParseError, OSError) as error:
                slot.update(outcome="scoring_error", error=str(error))
        slot["medianWallSeconds"] = statistics.median(a["wallSeconds"] for a in slot["attempts"])
        slot["maximumProcessRssKiB"] = max((a["maxProcessRssKiB"] for a in slot["attempts"] if a["maxProcessRssKiB"] is not None), default=None)
        records.append(slot)
        (case_root / tool / "receipt.json").write_text(json.dumps(slot, indent=2) + "\n")
sources = {"rcagentPackage": {str(p.relative_to(args.package)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.package.rglob("*")) if p.is_file() and (p.parent == args.package / "src" or p.name in ("package.json", "package-lock.json")) and "node_modules" not in p.parts}}
receipt = {"schemaVersion": 1, "studyId": corpus["studyId"], "finishedAt": datetime.now(timezone.utc).isoformat(), "corpusSha256": hashlib.sha256((HERE / "corpus.json").read_bytes()).hexdigest(), "eligibilitySha256": hashlib.sha256((HERE / "eligibility.json").read_bytes()).hexdigest(), "comparatorRevisions": pins, "sourceHashes": sources, "runtime": {"python": sys.version, "platform": platform.platform(), "node": subprocess.check_output(["node", "--version"], text=True).strip(), "graphviz": subprocess.run(["dot", "-V"], capture_output=True, text=True, check=False).stderr.strip()}, "measurementScope": "Instrumented cold pipelines including model/output extraction; peak RSS is maximum single process, not simultaneous total or renderer-only performance", "plannedSlots": eligibility["plannedSlots"], "records": records}
(args.output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"plannedSlots": eligibility["plannedSlots"], "recordedSlots": len(records), "outcomes": {state: sum(r["outcome"] == state for r in records) for state in sorted({r["outcome"] for r in records})}}))
