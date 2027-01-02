#!/usr/bin/env python3
"""Bounded research qualification using frozen literal faults and existing Node tests.

Only isolated package copies are changed. No dependency installation, production
checkout modification, test modification, or blanket mutation-coverage claim.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import tempfile


PACKAGE = "packages/mermaid-clinical-diagrams"
PRODUCTION = "da2760e8381bcb409c442703941c242c178e1768"
ORACLE = PRODUCTION
OVERLAY = []
GENERATED_NAME = "E2 generated paired seed=27183: lossless source, equivariance, geometry and rejection"
TIMEOUT = 60


def target(identifier, label, source, before, after, test_file, name, rationale):
    return {
        "id": identifier, "label": label, "source_path": "src/" + source,
        "before": before, "after": after, "expected_literal_occurrences": 1,
        "test_file": "test/" + test_file, "test_name": name,
        "test_revision": ORACLE if identifier in ("M13", "M14") else PRODUCTION,
        "group": "oracle_control" if identifier in ("M13", "M14") else "original_protocol",
        "rationale": rationale,
    }


TARGETS = [
    target("M01", "duplicate identity", "pedigree.mjs",
           "if (ids.has(record.id))", "if (false)", "pedigree.test.mjs",
           "IDs remain globally unique across people, findings and source records",
           "Removing the global duplicate-ID rejection must violate the existing source-identity assertion."),
    target("M02", "cycle detection", "pedigree.mjs",
           "if (hasDirectedCycle(persons, relations))", "if (false)", "analysis.test.mjs",
           "directed cycles are rejected by the canonical validator before analysis",
           "Removing canonical cycle detection must violate the expected canonical diagnostic before projection."),
    target("M03", "reduced export loss acknowledgement", "interchange.mjs",
           "if (losses.length && options.allowLoss !== true)", "if (false)", "interchange.test.mjs",
           "reduced exports require explicit loss acknowledgement with field-level diagnostics",
           "Lossy export without acknowledgement must fail the existing rejection and field-ledger test."),
    target("M04", "analytical loss acknowledgement", "analysis.mjs",
           "if (options.allowLoss !== true)", "if (false)", "analysis.test.mjs",
           "analytical modelling assumptions and loss acknowledgement are mandatory",
           "Allowing projection without loss acknowledgement must fail the specific loss diagnostic assertion."),
    target("M05", "aggregate identity rejection", "analysis.mjs",
           "if (person.groupCount !== undefined)", "if (false)", "analysis.test.mjs",
           "an aggregate sibling glyph cannot become one analytical individual",
           "Both known-count and unspecified-count aggregates must be rejected as analytical individuals."),
    target("M06", "non-genetic analytical exclusion", "analysis.mjs",
           "else if (edge.kind !== 'genetic')", "else if (false)", "analysis.test.mjs",
           "non-genetic and mitochondrial assertions never enter an autosomal inheritance graph",
           "Including social or gestational assertions must disrupt the accepted autosomal projection or its exact exclusion ledger."),
    target("M07", "hypothesis selection", "analysis.mjs",
           "if ((document.parentageHypotheses ?? []).length && options.hypothesisId === undefined)",
           "if (false)", "analysis.test.mjs",
           "a hypothesis must be selected or excluded explicitly and retains source uncertainty",
           "Implicit hypothesis selection must fail the explicit-selection diagnostic assertion."),
    target("M08", "unresolved consanguinity", "analysis.mjs",
           "if (!firstAncestors || !secondAncestors || ![...firstAncestors].some(id => secondAncestors.has(id)))",
           "if (false)", "analysis.test.mjs",
           "consanguineous reconnection is supported when ancestry is explicit",
           "Removing the unresolved-consanguinity guard must fail the required rejection while the explicit ancestry control remains available."),
    target("M09", "notation conflict status", "conformance.mjs",
           "person.displaySymbol === expected ? 'conformant' : 'violation'",
           "person.displaySymbol === expected ? 'conformant' : 'conformant'", "conformance.test.mjs",
           "N01 woman/circle versus square preserves contradictory identity",
           "Misclassifying a supplied notation conflict as conformant must violate the expected status without rewriting source."),
    target("M10", "native font measuring", "layout.mjs",
           "const typography = nativeTypography(context);", "const typography = undefined;", "integration.test.mjs",
           "native supplied measurer changes wrapping and vertical bounds independently",
           "Bypassing the host measurer must fail its use or independently measured geometry assertions."),
    target("M11", "native identifier prefix", "renderer.mjs",
           "const prefix = `${ctx.idPrefix || document.id}-pedigree`;",
           "const prefix = `${document.id}-pedigree`;", "integration.test.mjs",
           "native child identifiers retain the exact context prefix and resolve accessible references",
           "Ignoring the host prefix must fail child-ID prefix and co-mounted identity assertions."),
    target("M12", "native whitespace preservation", "renderer.mjs",
           "'xml:space': 'preserve'", "'xml:space': 'default'", "integration.test.mjs",
           "native literal spacing keeps the SVG policy for repeated and wrap-edge spaces",
           "Changing the SVG whitespace policy must fail the exact XML namespace policy assertion."),
    target("M13", "coherent wrong-child geometry oracle control", "layout.mjs",
           "    parentageGeometry.push({ id: relation.id, parentId: relation.parentId, childId: relation.childId, certainty: relation.certainty,",
           "    const mutationChild = required(nodes.find(node => node.id !== relation.childId), 'mutation child');\n"
           "    points[points.length - 1] = { x: mutationChild.x, y: mutationChild.y - mutationChild.radius };\n"
           "    parentageGeometry.push({ id: relation.id, parentId: relation.parentId, childId: mutationChild.id, certainty: relation.certainty,",
           "generated-robustness.test.mjs", GENERATED_NAME,
           "Coherently changing an output child ID and endpoint must fail comparison against the canonical supplied parentage, even though output-internal consistency holds."),
    target("M14", "identity-dependent rank equivariance oracle control", "layout.mjs",
           "  return { width, height, textWidth, header, legend, nodes, unions: unionGeometry,",
           "  return { width, height, textWidth, header, legend, nodes: nodes.map(node => node.id.startsWith('Q') ? { ...node, rank: node.rank + 1 } : node), unions: unionGeometry,",
           "generated-robustness.test.mjs", GENERATED_NAME,
           "Changing returned node rank for the frozen same-length Q identities must fail inverse-normalized node/edge/union geometry comparison. Canvas size is outside that comparison."),
]


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save_json(path, value):
    # Preserve the previous durable state if an update is interrupted.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=path.name + ".", suffix=".partial", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    directory = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def git(repository, *arguments):
    return subprocess.run(["git", "-C", str(repository), *arguments], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TIMEOUT).stdout


def blob(repository, revision, path):
    return git(repository, "show", revision + ":" + PACKAGE + "/" + path)


def pattern(name):
    # Escape only JavaScript RegExp metacharacters; spaces remain literal.
    return "^" + re.sub(r"([\\^$.*+?()\[\]{}|])", r"\\\1", name) + "$"


def freeze(repository, output):
    if output.exists():
        raise ValueError("A frozen manifest must not be overwritten")
    git(repository, "diff", "--exit-code", PRODUCTION, ORACLE, "--", PACKAGE + "/src")
    paths = git(repository, "ls-tree", "-r", "--name-only", PRODUCTION, "--", PACKAGE).decode().splitlines()
    inventory = []
    for entry in paths:
        path = entry[len(PACKAGE) + 1:]
        revision = ORACLE if path in OVERLAY else PRODUCTION
        data = blob(repository, revision, path)
        inventory.append({"path": path, "revision": revision, "bytes": len(data), "sha256": digest(data)})
    frozen_targets = []
    for original in TARGETS:
        entry = dict(original)
        data = blob(repository, PRODUCTION, entry["source_path"])
        source = data.decode("utf-8")
        entry["source_sha256"] = digest(data)
        entry["actual_literal_occurrences_at_freeze"] = source.count(entry["before"])
        if entry["actual_literal_occurrences_at_freeze"] != 1:
            raise ValueError("Literal target is not unique: " + entry["id"])
        entry["mutated_source_sha256"] = digest(source.replace(entry["before"], entry["after"], 1).encode("utf-8"))
        test_data = blob(repository, entry["test_revision"], entry["test_file"])
        entry["test_sha256"] = digest(test_data)
        entry["command"] = ["node", "--test", "--test-reporter=tap", "--test-name-pattern=" + pattern(entry["test_name"]), entry["test_file"]]
        entry["expected_selected_tests"] = 1
        frozen_targets.append(entry)
    manifest = {
        "protocol": "pedigree-e2-bounded-mutation-current-source-v1", "version": "1.1.0",
        "frozen_at_utc": stamp(), "status_at_freeze": "not_executed",
        "production_revision": PRODUCTION, "oracle_revision": ORACLE,
        "package_path": PACKAGE, "oracle_overlay_paths": OVERLAY,
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "planned_targets": 14, "original_protocol_targets": 12, "added_oracle_controls": 2,
        "per_process_timeout_seconds": TIMEOUT,
        "baseline": "Each target uses the exact same selected named test on an unmodified isolated package copy before applying its one frozen replacement.",
        "execution": "Serial isolated package copies, inherited Node runtime and linked existing dependencies, no install or network step. Actual runtime/dependency versions and raw outputs are retained.",
        "kill_rule": "Baseline must pass. Mutant syntax check must pass. The exact selected named test must fail with AssertionError/ERR_ASSERTION or PedigreeInterchangeError/PedigreeSyntaxError/PedigreeValidationError. Import, harness, generic TypeError, skipped selection, timeout and unmatched source are not kills.",
        "accepted_named_failure_labels": ["AssertionError", "ERR_ASSERTION", "PedigreeInterchangeError", "PedigreeSyntaxError", "PedigreeValidationError"],
        "classification_denominator": "All 14 frozen targets, including every setup failure, baseline failure, unmatched target, timeout, unbuildable target and survivor. Report original twelve separately from two oracle controls. No post hoc equivalence exclusions.",
        "gate": "All fourteen baselines must pass and all fourteen functional mutants must be killed by the specified named-test criterion. Any other outcome requires retained investigation and an explicit new attempt; it must not be silently excluded.",
        "inference_limit": "Hand-selected fault sensitivity for these source predicates and two reviewed oracle controls only. Not general mutation coverage, clinical validation, security testing or independent human evidence.",
        "inventory": inventory, "targets": frozen_targets,
    }
    save_json(output, manifest)
    print(json.dumps({"manifest": str(output), "sha256": digest(output.read_bytes()), "targets": len(frozen_targets), "status": "frozen_not_executed"}), flush=True)


def process(command, cwd, output_prefix):
    stdout_path = output_prefix.with_suffix(".tap")
    stderr_path = output_prefix.with_suffix(".stderr")
    receipt = {"command": command, "cwd": str(cwd), "started_at_utc": stamp(), "timeout_seconds": TIMEOUT}
    receipt["stage"] = "launch_intent"
    save_json(output_prefix.with_suffix(".json"), receipt)
    start = time.monotonic()
    with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
        child = subprocess.Popen(command, cwd=cwd, stdout=stdout, stderr=stderr, start_new_session=True)
        receipt.update({"stage": "process_started", "pid": child.pid, "timed_out": False})
        save_json(output_prefix.with_suffix(".json"), receipt)
        try:
            child.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            receipt["timed_out"] = True
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
        stdout.flush(); os.fsync(stdout.fileno())
        stderr.flush(); os.fsync(stderr.fileno())
    receipt.update({"stage": "completed", "finished_at_utc": stamp(), "elapsed_seconds": time.monotonic() - start, "exit_code": child.returncode})
    for key, path in (("stdout", stdout_path), ("stderr", stderr_path)):
        data = path.read_bytes()
        receipt[key] = {"path": path.name, "bytes": len(data), "sha256": digest(data)}
    save_json(output_prefix.with_suffix(".json"), receipt)
    return receipt, stdout_path.read_text(errors="replace"), stderr_path.read_text(errors="replace")


def selection(tap, name):
    matches = []
    lines = tap.splitlines()
    for index, line in enumerate(lines):
        found = re.match(r"^(ok|not ok) \d+ - (.+)$", line)
        if not found:
            continue
        observed = re.split(r"\s+# (?:SKIP|TODO)\b", found.group(2))[0]
        if observed != name:
            continue
        next_result = next((i for i in range(index + 1, len(lines)) if re.match(r"^(?:ok|not ok) \d+ - ", lines[i])), len(lines))
        matches.append({"passed": found.group(1) == "ok", "skipped_or_todo": bool(re.search(r"# (SKIP|TODO)\b", line)), "diagnostic": "\n".join(lines[index + 1:next_result])})
    return matches


def outcome(receipt, tap, stderr, target_entry, baseline=False):
    if receipt["timed_out"]:
        return "baseline_timeout" if baseline else "timeout"
    named = selection(tap, target_entry["test_name"])
    if len(named) != target_entry["expected_selected_tests"]:
        return "baseline_selection_or_setup_failure" if baseline else "selection_or_setup_failure"
    result = named[0]
    if result["skipped_or_todo"]:
        return "baseline_selection_skipped" if baseline else "selection_skipped"
    if result["passed"] and receipt["exit_code"] == 0:
        return "baseline_passed" if baseline else "survived"
    if baseline:
        return "baseline_failed"
    if result["passed"] or receipt["exit_code"] == 0:
        return "inconsistent_harness_result"
    if receipt["exit_code"] != 1:
        return "abnormal_process_exit"
    # Inspect only top-level scalar fields inside this selected TAP diagnostic.
    # Nested causes, literal block text, stacks and other tests cannot supply a kill.
    lines = result["diagnostic"].splitlines()
    opening = next(((index, re.fullmatch(r"(\s*)---", line))
                    for index, line in enumerate(lines) if re.fullmatch(r"\s*---", line)), None)
    labels = []
    if opening is not None:
        first, marker = opening
        indentation = marker.group(1)
        closing = next((i for i in range(first + 1, len(lines))
                        if lines[i] == indentation + "..."), None)
        if closing is not None:
            field = re.compile(re.escape(indentation) + r"(?:name|code): ['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?\s*")
            for line in lines[first + 1:closing]:
                found = field.fullmatch(line)
                if found:
                    labels.append(found.group(1))
    accepted = {"AssertionError", "ERR_ASSERTION", "PedigreeInterchangeError", "PedigreeSyntaxError", "PedigreeValidationError"}
    return "killed" if accepted.intersection(labels) else "other_named_failure"


def materialize(repository, destination, manifest):
    archive = git(repository, "archive", PRODUCTION, PACKAGE)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as content:
        for member in content.getmembers():
            if not member.isfile():
                continue
            relative = Path(member.name).relative_to(PACKAGE)
            if ".." in relative.parts:
                raise ValueError("Archive path escapes the package")
            path = destination / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.extractfile(member).read())
    for relative in manifest["oracle_overlay_paths"]:
        (destination / relative).write_bytes(blob(repository, manifest["oracle_revision"], relative))
    for entry in manifest["inventory"]:
        data = (destination / entry["path"]).read_bytes()
        if len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise ValueError("Materialized package differs from frozen inventory: " + entry["path"])


def execute(repository, frozen, output, dependencies):
    if output.exists():
        raise ValueError("Attempt directory exists; retain it and choose a new attempt")
    manifest = json.loads(frozen.read_text())
    if digest(Path(__file__).read_bytes()) != manifest["runner_sha256"]:
        raise ValueError("Runner differs from the frozen method")
    if manifest["production_revision"] != PRODUCTION or manifest["oracle_revision"] != ORACLE:
        raise ValueError("Unexpected input revisions")
    output.mkdir(parents=True)
    shutil.copyfile(frozen, output / "frozen-manifest.json")
    pristine = output / "isolated-pristine"
    materialize(repository, pristine, manifest)
    dependencies = dependencies.resolve(strict=True)
    environment = {"started_at_utc": stamp(), "python": sys.version, "platform": sys.platform,
                   "node_executable": shutil.which("node"), "dependencies": str(dependencies),
                   "runner_sha256": manifest["runner_sha256"], "manifest_sha256": digest(frozen.read_bytes()),
                   "production_revision": PRODUCTION, "oracle_revision": ORACLE, "dependency_packages": []}
    for name in ("mermaid", "@mermaid-js/core", "jsdom"):
        path = dependencies / name / "package.json"
        data = path.read_bytes()
        environment["dependency_packages"].append({"name": name, "version": json.loads(data)["version"], "package_json_sha256": digest(data)})
    process(["node", "--version"], pristine, output / "node-version")
    save_json(output / "environment.json", environment)
    save_json(output / "planned-targets.json", {"denominator": manifest["planned_targets"], "targets": [{"id": e["id"], "status": "planned"} for e in manifest["targets"]]})
    results = []
    for entry in manifest["targets"]:
        case = output / entry["id"]
        case.mkdir()
        package = case / "isolated-package"
        shutil.copytree(pristine, package)
        (package / "node_modules").symlink_to(dependencies, target_is_directory=True)
        row = {"id": entry["id"], "label": entry["label"], "group": entry["group"], "test_name": entry["test_name"]}
        save_json(case / "result.json", {**row, "classification": "started_incomplete", "started_at_utc": stamp()})
        try:
            base, tap, stderr = process(entry["command"], package, case / "baseline")
            row["baseline_classification"] = outcome(base, tap, stderr, entry, baseline=True)
            if row["baseline_classification"] != "baseline_passed":
                row["classification"] = row["baseline_classification"]
            else:
                path = package / entry["source_path"]
                original = path.read_bytes()
                source = original.decode("utf-8")
                if digest(original) != entry["source_sha256"] or source.count(entry["before"]) != 1:
                    row["classification"] = "unmatched_source"
                else:
                    mutant = source.replace(entry["before"], entry["after"], 1).encode("utf-8")
                    row["mutated_source_sha256"] = digest(mutant)
                    if digest(mutant) != entry["mutated_source_sha256"]:
                        raise ValueError("Mutated source differs from frozen expectation")
                    path.write_bytes(mutant)
                    (case / (Path(entry["source_path"]).stem + ".mutated.mjs")).write_bytes(mutant)
                    syntax, _, _ = process(["node", "--check", entry["source_path"]], package, case / "syntax")
                    if syntax["timed_out"]:
                        row["classification"] = "syntax_timeout"
                    elif syntax["exit_code"] != 0:
                        row["classification"] = "unbuildable"
                    else:
                        run, tap, stderr = process(entry["command"], package, case / "mutant")
                        row["classification"] = outcome(run, tap, stderr, entry)
        except Exception as error:
            row["classification"] = "runner_error"
            row["error"] = {"name": type(error).__name__, "message": str(error)}
        finally:
            save_json(case / "result.json", row)
            results.append(row)
            print(json.dumps(row), flush=True)
            # Only task-owned isolated materialization is disposable. Logs,
            # frozen source replacements and actual mutated source remain.
            shutil.rmtree(package)
    shutil.rmtree(pristine)
    summary = {"finished_at_utc": stamp(), "manifest_sha256": digest(frozen.read_bytes()),
               "production_revision": PRODUCTION, "oracle_revision": ORACLE,
               "frozen_denominator": manifest["planned_targets"], "observed_targets": len(results),
               "counts": dict(Counter(row["classification"] for row in results)),
               "original_protocol_counts": dict(Counter(row["classification"] for row in results if row["group"] == "original_protocol")),
               "oracle_control_counts": dict(Counter(row["classification"] for row in results if row["group"] == "oracle_control")),
               "passing_baselines": sum(row.get("baseline_classification") == "baseline_passed" for row in results),
               "gate_passed": len(results) == manifest["planned_targets"] and all(row["classification"] == "killed" for row in results),
               "inference_limit": manifest["inference_limit"], "results": results}
    save_json(output / "summary.json", summary)
    print(json.dumps({key: value for key, value in summary.items() if key != "results"}), flush=True)
    return 0 if summary["gate_passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "execute"))
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dependencies", type=Path)
    args = parser.parse_args()
    if args.operation == "freeze":
        freeze(args.repository.resolve(), args.manifest.resolve())
        return 0
    if args.output is None or args.dependencies is None:
        parser.error("execute requires --output and --dependencies")
    return execute(args.repository.resolve(), args.manifest.resolve(), args.output.resolve(), args.dependencies)


if __name__ == "__main__":
    sys.exit(main())
