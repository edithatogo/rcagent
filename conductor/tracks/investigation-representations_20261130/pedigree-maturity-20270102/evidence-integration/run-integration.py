"""Research-only adapter around exact existing Align and research-evidence APIs."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROGRAMME = "conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102"
ALIGN = "03ff83e050fa1e6fd6b386520e9bca4b6b4eec52"
CURRENT = "c977621e6246766c6d4c2d4f30b1fc3088dd8fb7"
HISTORICAL = "d88303bf133e887c68a05602c462b5f8fd3f894e"
RELEASE = "b1c9e10a9e715bcfba53e4652d2c4236ef88f775"
REQUIREMENTS = "5daeb2e96f6fbc2cf8f0e41662226d51ddaffae9"
PACKAGE = "4531d71676ba3725297b7332cdabbc31e09f7857"


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def write_json(path, record):
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def git_file(root, revision, relative):
    return subprocess.check_output(["git", "-C", str(root), "show", f"{revision}:{relative}"])


def check_checkout(root, revision):
    actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if actual != revision:
        raise ValueError("checkout revision differs from reviewed pin")
    subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"], check=True)


def run(output, name, command, cwd, expected=0, environment=None):
    started = now()
    try:
        result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, timeout=600)
    except subprocess.TimeoutExpired as error:
        # Keep the actual partial stream bytes before the outer attempt records
        # its failure. The timeout exception does not establish a final exit code.
        (output / f"{name}.stdout").write_bytes(error.stdout or b"")
        (output / f"{name}.stderr").write_bytes(error.stderr or b"")
        write_json(output / f"{name}.json", {
            "command": command, "cwd": str(cwd), "started_at": started,
            "completed_at": now(), "status": "timed_out",
            "timeout_seconds": error.timeout, "exit_code": None,
            "expected_exit": expected, "expectation_met": False,
        })
        raise
    (output / f"{name}.stdout").write_bytes(result.stdout)
    (output / f"{name}.stderr").write_bytes(result.stderr)
    receipt = {"command": command, "cwd": str(cwd), "started_at": started,
               "completed_at": now(), "exit_code": result.returncode, "expected_exit": expected,
               "expectation_met": result.returncode == expected}
    write_json(output / f"{name}.json", receipt)
    if result.returncode != expected:
        raise RuntimeError(f"{name} returned {result.returncode}; retained failure receipt")
    return result.stdout


def load_producer(root):
    sys.path.insert(0, str(root / "scripts"))
    spec = importlib.util.spec_from_file_location("pedigree_canonical_research", root / "scripts/research_evidence.py")
    if spec is None or spec.loader is None:
        raise ValueError("canonical producer unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def alignment(requirements, observations, configuration, timestamp):
    sources = {"project-source": requirements, "verification-source": observations}
    revisions = {key: "sha256:" + digest(raw) for key, raw in sources.items()}
    document = {"schema_version": 1,
                "frameworks": [{"id": "project-contract", "label": "Pedigree project acceptance requirements"},
                               {"id": "verification-records", "label": "Actual bounded engineering observations"}],
                "editions": [], "sources": [], "requirements": [], "evidence": [], "assertions": []}
    for source, framework, edition in [("project-source", "project-contract", "project-contract-v1"),
                                        ("verification-source", "verification-records", "verification-records-v1")]:
        document["editions"].append({"id": edition, "framework_id": framework, "revision": revisions[source],
                                     "source_id": source, "effective_at": None, "known_at": timestamp})
        document["sources"].append({"id": source, "revision": revisions[source], "sha256": digest(sources[source]),
                                    "byte_len": len(sources[source]), "rights": "public_cleared"})
    for item in json.loads(requirements)["requirements"]:
        document["requirements"].append({"id": item["id"], "edition_id": "project-contract-v1", "label": item["requirement"],
                                         "applicability": "applicable", "availability": "present"})
    requirement_map = {item["id"]: item for item in json.loads(requirements)["requirements"]}
    evidence = {}

    def span(identifier, source, edition, text):
        needle = json.dumps(text, ensure_ascii=False).encode("utf-8")
        raw = sources[source]
        if raw.count(needle) != 1:
            raise ValueError("source span is absent or ambiguous")
        start = raw.index(needle)
        evidence[identifier] = {"id": "span-" + identifier, "requirement_id": identifier,
                                "edition_id": edition, "source_id": source, "source_sha256": digest(raw),
                                "start": start, "end": start + len(needle), "span_sha256": digest(needle)}
        return "span-" + identifier

    for observed in json.loads(observations)["observations"]:
        identifier = observed["id"]
        requirement = observed["requirement_id"]
        document["requirements"].append({"id": identifier, "edition_id": "verification-records-v1", "label": observed["statement"],
                                         "applicability": "applicable", "availability": observed["availability"]})
        requirement_span = span(requirement, "project-source", "project-contract-v1", requirement_map[requirement]["requirement"])
        observed_span = span(identifier, "verification-source", "verification-records-v1", observed["statement"])
        document["assertions"].append({"id": "proposal-" + identifier, "source_ids": [requirement], "target_ids": [identifier],
                                       "relation": "partial", "applicability": "applicable", "confidence": None, "uncertain": False,
                                       "evidence_sets": [[requirement_span, observed_span]], "method_revision": "PM-R04-offline-consumer-v1",
                                       "configuration_sha256": digest(configuration), "model_revision": None})
    document["evidence"] = list(evidence.values())
    return document, revisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("align-root", "standards-root", "historical-standards-root", "release-root", "repository-root", "rust-bin", "prior-toolchain-failure", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = now()
    try:
        for root, revision in [(args.align_root, ALIGN), (args.standards_root, CURRENT),
                               (args.historical_standards_root, HISTORICAL)]:
            check_checkout(root, revision)
        producer = load_producer(args.standards_root)
        for name in ("protocol.json", "pipeline.json", "consume-align.rs", "run-integration.py"):
            shutil.copyfile(HERE / name, output / name)
        requirements = git_file(args.repository_root, REQUIREMENTS, PROGRAMME + "/requirements.json")
        (output / "requirements.json").write_bytes(requirements)
        configuration = {"align_revision": ALIGN, "canonical_producer_revision": CURRENT,
                         "historical_consumer_producer_revision": HISTORICAL, "requirements_revision": REQUIREMENTS,
                         "release_evidence_revision": RELEASE, "qualified_package_source": PACKAGE,
                         "rights": "Public project-owned Apache-2.0 requirements, original software receipts and adapter; no clinical records or publisher figures.",
                         "model_revision": None, "trusted_reviewers": [], "publication_authority": False}
        write_json(output / "configuration.json", configuration)
        environment = dict(os.environ)
        environment["PATH"] = str(args.rust_bin) + os.pathsep + environment.get("PATH", "")
        rust_version = run(output, "rust-version", [str(args.rust_bin / "rustc"), "--version"], args.align_root).decode().strip()
        if not rust_version.startswith("rustc 1.100.1 "):
            raise ValueError("unreviewed Rust toolchain")
        write_json(output / "environment.json", {"python": platform.python_version(), "rustc": rust_version,
                  "platform": platform.platform(), "producer_revision": CURRENT,
                  "python_scope": "Observed existing Python 3.15.2 environment; not an upstream full-toolchain qualification."})
        for root, revision, filename in [(args.standards_root, CURRENT, "current-producer.py"),
                                         (args.historical_standards_root, HISTORICAL, "historical-producer.py")]:
            (output / filename).write_bytes(git_file(root, revision, "scripts/research_evidence.py"))
        (output / "research-evidence-run.schema.json").write_bytes(git_file(args.standards_root, CURRENT, "schemas/research-evidence-run.schema.json"))
        (output / "prior-rust-extraction-failure.json").write_bytes(args.prior_toolchain_failure.read_bytes())

        run(output, "align-contracts", [str(args.rust_bin / "cargo"), "test", "--locked", "--offline", "--test", "contracts"], args.align_root, environment=environment)
        fixture = str(args.align_root / "tests/fixtures/evaluation/research_contracts.py")
        run(output, "historical-consumer", [sys.executable, fixture, "--standards-root", str(args.historical_standards_root), "--source-revision", ALIGN], args.align_root)
        run(output, "current-pin-refusal", [sys.executable, fixture, "--standards-root", str(args.standards_root), "--source-revision", ALIGN], args.align_root, expected=1)
        test_environment = dict(os.environ)
        test_environment["PYTHONPATH"] = str(args.standards_root / "scripts")
        run(output, "current-producer-tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_research_evidence.py", "-v"], args.standards_root, environment=test_environment)

        release_prefix = PROGRAMME + "/release/"
        for relative, name in [(release_prefix + "README.md", "release-protocol.md"),
                               (release_prefix + "release.json", "release-descriptor.json"),
                               (".github/scripts/clinical-pedigree-release.mjs", "release-helper.mjs"),
                               ("packages/mermaid-clinical-diagrams/scripts/verify-package.mjs", "release-consumer-verifier.mjs")]:
            (output / name).write_bytes(git_file(args.release_root, RELEASE, relative))
        qualification = git_file(args.release_root, RELEASE, release_prefix + "evidence/local-qualification.json")
        (output / "release-local-qualification.json").write_bytes(qualification)
        archive = git_file(args.release_root, RELEASE, release_prefix + "evidence/local-rehearsals.zip")
        if digest(archive) != json.loads(qualification)["rawEvidenceArchive"]["sha256"]:
            raise ValueError("retained release archive identity mismatch")
        with tempfile.TemporaryFile() as stream:
            stream.write(archive)
            stream.seek(0)
            with ZipFile(stream) as retained:
                receipt_raw = retained.read("rehearsal-4/release-receipt.json")
                distribution_raw = retained.read("rehearsal-4/before-publication/distribution-manifest.json")
                (output / "release-rehearsal-4.json").write_bytes(receipt_raw)
                (output / "release-consumer-manifest.json").write_bytes(distribution_raw)
                release_receipt = json.loads(receipt_raw)
                distribution = json.loads(distribution_raw)
                for command in distribution["commands"]:
                    (output / ("release-" + command["log"])).write_bytes(retained.read("rehearsal-4/before-publication/" + command["log"]))
        if release_receipt["status"] != "verified_not_published" or distribution["status"] != "passed" or len(distribution["commands"]) != 9:
            raise ValueError("release evidence is not the qualified retained rehearsal")
        if digest((output / "release-helper.mjs").read_bytes()) != release_receipt["verifierSha256"]:
            raise ValueError("release helper differs from executed historical bytes")
        if digest((output / "release-consumer-verifier.mjs").read_bytes()) != distribution["verifier"]["sha256"]:
            raise ValueError("consumer verifier differs from executed historical bytes")
        assets = []
        for asset in release_receipt["assets"]:
            raw = git_file(args.release_root, RELEASE, release_prefix + "assets/" + asset["name"])
            if len(raw) != asset["bytes"] or digest(raw) != asset["sha256"]:
                raise ValueError("qualified asset bytes differ")
            assets.append({**asset, "observed_sha256": digest(raw), "matches": True})
        write_json(output / "release-asset-verification.json", {"source_revision": RELEASE, "assets": assets,
                   "archive_sha256": digest(archive), "publication_verified": False, "consumer_rerun": False})

        observations = [
            {"id": "OBS-RELEASE", "requirement_id": "PM-D02", "availability": "present", "statement": "The hash-verified retained 0.3.2 rehearsal records nine successful installed-consumer commands and identical release assets; public download was not performed by that rehearsal."},
            {"id": "OBS-ALIGN-CONTRACTS", "requirement_id": "PM-R04", "availability": "present", "statement": "The unchanged pinned Align contracts executed successfully in this attempt; this is bounded engineering evidence."},
            {"id": "OBS-HISTORICAL-CONSUMER", "requirement_id": "PM-R04", "availability": "present", "statement": "The unchanged Align canonical consumer passed against its exact historical d88303b producer revision."},
            {"id": "OBS-CURRENT-PIN-REFUSAL", "requirement_id": "PM-R04", "availability": "negative", "statement": "The unchanged Align consumer refused the different c977621 producer pin with exit one; compatibility is not inferred from matching schema bytes."},
            {"id": "OBS-CURRENT-PRODUCER", "requirement_id": "PM-R04", "availability": "present", "statement": "The current canonical producer focused tests executed successfully; this adapter separately uses that exact producer for its envelopes."},
            {"id": "OBS-RUST-ENOSPC", "requirement_id": "PM-R04", "availability": "negative", "statement": "An earlier Rust extraction attempt failed with ENOSPC; its original failure receipt remains retained and is not replaced by the later pass."},
        ]
        write_json(output / "observations.json", {"scope": "Actual engineering observations with retrospective release receipt reuse; no approval", "observed_at": now(), "observations": observations})
        document, revisions = alignment(requirements, (output / "observations.json").read_bytes(), (output / "configuration.json").read_bytes(), int(datetime.now(timezone.utc).timestamp()))
        write_json(output / "alignment-document.json", document)
        write_json(output / "source-material.json", [{"id": key, "path": path, "revision": revisions[key], "rights": "public_cleared"} for key, path in [("project-source", "requirements.json"), ("verification-source", "observations.json")]])

        artifacts_raw = run(output, "align-build", [str(args.rust_bin / "cargo"), "build", "--locked", "--offline", "--lib", "--message-format=json"], args.align_root, environment=environment)
        artifacts = [json.loads(line) for line in artifacts_raw.splitlines() if line.startswith(b"{")]
        files = [name for artifact in artifacts if artifact.get("reason") == "compiler-artifact" for name in artifact["filenames"]]
        libraries = {artifact["target"]["name"]: next((name for name in artifact["filenames"] if name.endswith(".rlib")), None) for artifact in artifacts if artifact.get("reason") == "compiler-artifact"}
        with tempfile.TemporaryDirectory(prefix="pedigree-align-consumer-") as temporary:
            binary = Path(temporary) / "consume-align"
            command = [str(args.rust_bin / "rustc"), "--edition=2024", str(output / "consume-align.rs"), "-o", str(binary), "--extern", "align=" + libraries["align"], "--extern", "serde_json=" + libraries["serde_json"]]
            for directory in sorted({str(Path(name).parent) for name in files}):
                command += ["-L", "dependency=" + directory]
            run(output, "consumer-build", command, output, environment=environment)
            assessed = run(output, "align-consumer", [str(binary), str(output / "alignment-document.json"), str(output / "source-material.json")], output)
        (output / "alignment-assessment.json").write_bytes(assessed)
        assessment = json.loads(assessed)
        if assessment["reviewed_ids"] or assessment["trusted_reviewers_registered"] or not assessment["proposal_only"]:
            raise ValueError("documentary proposals acquired unsupported authority")

        graph = producer.load_json(output / "pipeline.json")
        diagrams = producer.render_pipeline(graph)
        if diagrams != producer.render_pipeline(graph):
            raise ValueError("nondeterministic canonical renderer")
        for name, content in zip(("pipeline.bpmn", "pipeline.mmd", "lineage.mmd"), diagrams, strict=True):
            (output / name).write_text(content, encoding="utf-8")

        def reference(role, name, revision="PM-R04-content-v1"):
            return {"role": role, "locator": name, "revision": revision, "sha256": digest((output / name).read_bytes()), "retention": "retained"}

        definition = {"repository": "edithatogo/rcagent", "source_revision": REQUIREMENTS,
                      "protocol": reference("protocol", "protocol.json"),
                      "inputs": [reference("requirements", "requirements.json", REQUIREMENTS), reference("canonical-producer", "current-producer.py", CURRENT), reference("align-consumer-source", "consume-align.rs"), reference("adapter-source", "run-integration.py")],
                      "pipeline": reference("pipeline", "pipeline.json"), "environment": reference("environment", "environment.json"), "parameters": reference("parameters", "configuration.json")}
        record = {"schema_version": 1, "experiment_id": "pedigree-offline-evidence-integration", "record_mode": "retrospective", "definition": definition,
                  "run_id": producer.definition_id(definition), "attempt": {"id": output.name, "observed_at": now(), "execution_status": "passed", "scientific_status": "not_assessed", "publication_status": "not_published",
                    "evidence": [reference("align-contracts", "align-contracts.json"), reference("align-contracts-output", "align-contracts.stdout"), reference("historical-consumer", "historical-consumer.json"), reference("current-pin-refusal", "current-pin-refusal.json"), reference("current-producer-tests", "current-producer-tests.stderr"), reference("prior-extraction-failure", "prior-rust-extraction-failure.json"), reference("release-asset-check", "release-asset-verification.json"), reference("release-rehearsal", "release-rehearsal-4.json"), reference("release-consumer-manifest", "release-consumer-manifest.json")],
                    "outputs": [reference("alignment-proposals", "alignment-document.json"), reference("source-context", "source-material.json"), reference("observations", "observations.json"), reference("align-assessment", "alignment-assessment.json")],
                    "limitations": ["Retrospective engineering receipt integration; no scientific protocol or clinical approval is inferred.", "Requirements source is an immutable input revision; new adapter source identity is content-hash bound and receiving commit is recorded separately.", "The historical Align consumer rejects the current producer pin. The new adapter uses the separately checked current producer without changing that consumer.", "The retained release rehearsal was not a public download; no fresh consumer run or publication is claimed here.", "No trusted reviewer, model revision, calibration record or fabricated standard edition is supplied.", "Small public artifacts are retained in the receiving repository candidate; durable remote preservation is not established by local verification."]},
                  "diagrams": {key: reference(key, filename) for key, filename in [("bpmn", "pipeline.bpmn"), ("mermaid", "pipeline.mmd"), ("erd", "lineage.mmd")]}}
        producer.validate(record)
        verified = producer.verify_artifacts(record, output)
        if verified["producer_authentication_verified"] or verified["scientific_status_verified"]:
            raise ValueError("canonical verification acquired unsupported authority")
        write_json(output / "attempt-envelope.json", record)
        write_json(output / "canonical-verification.json", verified)
        # Retain a negative control without altering any original artifact.
        changed = json.loads(json.dumps(record))
        changed["definition"]["protocol"]["sha256"] = digest(b"different protocol bytes")
        changed["run_id"] = producer.definition_id(changed["definition"])
        try:
            producer.verify_artifacts(changed, output)
        except ValueError as error:
            write_json(output / "canonical-negative-control.json", {"control": "changed actual artifact identity", "rejected": True, "diagnostic": str(error)})
        else:
            raise ValueError("canonical artifact mismatch accepted")
        run(output, "canonical-cli", [sys.executable, str(args.standards_root / "scripts/research_evidence.py"), "verify", str(output / "attempt-envelope.json"), "--artifact-root", str(output)], args.standards_root)
        # Wrap the actual historical release attempt separately. Its original
        # completion time, exact command receipts and source hashes are retained.
        release_graph = {"steps": [{"id": f"Stage{index:02}", "label": command["name"]} for index, command in enumerate(distribution["commands"], 1)],
                         "edges": [{"from": f"Stage{index:02}", "to": f"Stage{index + 1:02}"} for index in range(1, len(distribution["commands"]))]}
        write_json(output / "release-pipeline.json", release_graph)
        for name, content in zip(("release-pipeline.bpmn", "release-pipeline.mmd", "release-lineage.mmd"), producer.render_pipeline(release_graph), strict=True):
            (output / name).write_text(content, encoding="utf-8")
        release_definition = {"repository": "edithatogo/rcagent", "source_revision": PACKAGE,
                              "protocol": reference("protocol", "release-protocol.md", RELEASE),
                              "inputs": [reference("release-helper", "release-helper.mjs", RELEASE), reference("consumer-verifier", "release-consumer-verifier.mjs", RELEASE), reference("asset-integrity", "release-asset-verification.json")],
                              "pipeline": reference("pipeline", "release-pipeline.json"), "environment": reference("observed-consumer-environment", "release-consumer-manifest.json"), "parameters": reference("release-descriptor", "release-descriptor.json", RELEASE)}
        release_record = {"schema_version": 1, "experiment_id": "pedigree-release-rehearsal-0.3.2", "record_mode": "retrospective", "definition": release_definition,
                          "run_id": producer.definition_id(release_definition), "attempt": {"id": "retained-rehearsal-4", "observed_at": release_receipt["completedAt"], "execution_status": "passed", "scientific_status": "not_assessed", "publication_status": "not_published",
                            "evidence": [reference("release-receipt", "release-rehearsal-4.json")] + [reference(f"command-{index:02}", "release-" + command["log"]) for index, command in enumerate(distribution["commands"], 1)],
                            "outputs": [reference("distribution-manifest", "release-consumer-manifest.json")],
                            "limitations": ["Retrospective envelope of an actual retained successful local rehearsal; no new consumer execution is claimed.", "The earlier run had uncommitted automation changes; exact executed helper and consumer bytes are recorded separately from qualified package source.", "The published-download and hosted-release path had not run in this historical attempt.", "The graph is regenerated from the original nine sequential command receipts; it is not an executable release workflow or clinical evidence.", "No scientific, clinical, reviewer or publishing authority follows from integrity verification."]},
                          "diagrams": {key: reference(key, name) for key, name in [("bpmn", "release-pipeline.bpmn"), ("mermaid", "release-pipeline.mmd"), ("erd", "release-lineage.mmd")]}}
        producer.validate(release_record)
        write_json(output / "release-attempt-envelope.json", release_record)
        write_json(output / "release-canonical-verification.json", producer.verify_artifacts(release_record, output))
        write_json(output / "summary.json", {"status": "passed", "started_at": started, "completed_at": now(), "run_id": record["run_id"], "release_run_id": release_record["run_id"], "align_revision": ALIGN, "canonical_producer_revision": CURRENT, "project_requirements": len(json.loads(requirements)["requirements"]), "observed_records": len(observations), "reviewed_assertions": 0, "scientific_status": "not_assessed", "publication_status": "not_published", "retention": "local receiving candidate; remote receipt remains external"})
        print(json.dumps({"status": "passed", "output": str(output), "run_id": record["run_id"]}))
    except Exception as error:
        write_json(output / "attempt-failure.json", {"started_at": started, "completed_at": now(), "status": "failed", "error_type": type(error).__name__, "error": str(error), "scientific_status": "not_assessed"})
        raise


if __name__ == "__main__":
    main()
