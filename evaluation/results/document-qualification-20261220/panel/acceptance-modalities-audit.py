"""Independent acceptance audit; no page extraction or recognizer/model execution."""
from __future__ import annotations
import base64
from dataclasses import asdict
import hashlib
import importlib.metadata as metadata
import io
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path("/workspace/scratch/8cc474556c72/rcagent")
BASE = ROOT / "evaluation/results/document-modalities-20261220"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BASE))

def digest(path: Path, algorithm: str = "sha256") -> str:
    value = hashlib.new(algorithm)
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            value.update(block)
    return value.hexdigest()

def blob(path: Path) -> str:
    value = hashlib.sha1(usedforsecurity=False)
    value.update(b"blob " + str(path.stat().st_size).encode() + b"\0")
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            value.update(block)
    return value.hexdigest()

def read(path: Path):
    return json.loads(path.read_bytes())

def check(row: dict, path: Path | None = None) -> None:
    path = Path(row["path"]) if path is None else path
    assert path.stat().st_size == row["bytes"], str(path)
    assert digest(path) == row["sha256"], str(path)
    if "git_blob_sha" in row:
        assert blob(path) == row["git_blob_sha"], str(path)

expected = {
    "experiment.py": "c35f5c40fe6763d449ed5e96b643cb2084eb80af",
    "test_experiment.py": "626abf5314165c489300cb36db18b3a9dc5454dd",
    "ocr_produce.py": "7bea7cc440da95c629532edf5a9aff82304d75e2",
    "author_sources.py": "b586c32c47f5e4045fe8d1e3a55d6e32c5c4a530",
    "collect_runtime.py": "665daccf160ca41994e8e3657aab10e0fa5210ef",
    "plan-v2.json": "30dc27457a8fbe357159b185629789d482609082",
    "protocol-v2.json": "d9a9fa43069099d6dd3816a5b3dedc2ad8e9ed58",
    "preflight-rejection.json": "202f7fd53c024dab9acf71abeff53edd6a1c7091",
    "observed-v2/scored/summary.json": "8d4bd0fbd4b12884a817cdd3fd45feba36cb3cb1",
    "observed-v2/execution.json": "2e87089f520853270c06aa1efc819a12335c6f41",
    "observed-v2/execution-started.json": "9578041664ee2793463d5786e36f340a745d2962",
    "observed-v2/inspection.json": "f66af4b8354d66bc74c122ce728b8482c9eddf88",
}
for name, expected_blob in expected.items():
    assert blob(BASE / name) == expected_blob, name
assert blob(ROOT / "tools/document_information_loss.py") == "3ced03637de9e5fdf7f7da1e77e68341f03f31b5"
assert blob(ROOT / "adapters/blood_gas_evidence/imaging.py") == "012a6a69382fde2621ba3893aef2fcad8c2d4a6c"

plan = read(BASE / "plan-v2.json")
protocol = read(BASE / "protocol-v2.json")
summary = read(BASE / "observed-v2/scored/summary.json")
for row in protocol["frozen_artifacts_with_git_identities"]:
    check(row)
assert len(plan["artifacts"]) == 53
assert len(protocol["frozen_artifacts_with_git_identities"]) == 54
assert sum(row["bytes"] == 0 for row in protocol["frozen_artifacts_with_git_identities"]) == 1
for row in plan["artifacts"]:
    check(row)
assert all(row["bytes"] > 0 for row in plan["artifacts"])
assert blob(BASE / "preflight-rejected/experiment.py.txt") == "694688fac07ba9265cfd6293286684205f312dc6"
assert blob(BASE / "preflight-rejected/test_experiment.py.txt") == "ba4e399b24a53582dec2c8c494d9f47dcd364b90"
rejected = read(BASE / "preflight-rejection.json")
assert rejected["native_child_invocations"] == rejected["ocr_recognizer_calls"] == 0
assert len(rejected["all_slots"]) == 16
assert {row["disposition"] for row in rejected["all_slots"]} == {"not_attempted"}
assert not (BASE / "observed/capture/document-modalities-20261220").exists()

from tools.evidence_core import fingerprint
from tools.document_run import inspect_document_run
assert fingerprint(plan) == protocol["plan_fingerprint"]
assert summary["plan_sha256"] == digest(BASE / "plan-v2.json")
assert summary["protocol_sha256"] == digest(BASE / "protocol-v2.json")
ledger_dir = BASE / "observed-v2/capture" / plan["run_id"]
inspected = inspect_document_run(ledger_dir, expected_plan_fingerprint=protocol["plan_fingerprint"])
assert inspected == summary["inspection"] == read(BASE / "observed-v2/inspection.json")
assert len(inspected["attempts"]) == 16
assert {row["disposition"] for row in inspected["attempts"]} == {"captured"}
assert {row["attempt_id"] for row in inspected["attempts"]} == {row["id"] for row in protocol["attempts"]}

runtime = read(BASE / "runtime/identity.json")
for row in runtime["tesseract"]["artifacts"]:
    check(row)
check(runtime["python_executable"])
for row in runtime["licences"]:
    check(row["source"])
    check(row["retained"])
    assert Path(row["source"]["path"]).read_bytes() == Path(row["retained"]["path"]).read_bytes()
assert runtime["tesseract"]["immutable_upstream_traineddata_git_revision"] is None
assert runtime["new_installs"] == 0
inventory = read(BASE / "runtime/installed-runtime-verification.stdout.json")
record_files = record_bytes = 0
for item in inventory["distributions"]:
    dist = metadata.distribution(item["name"])
    assert dist.version == item["version"]
    count = size = 0
    found_record = False
    for entry in dist.files or []:
        path = Path(dist.locate_file(entry))
        if str(entry).endswith(".dist-info/RECORD"):
            assert digest(path) == item["record_sha256"]
            found_record = True
        if entry.hash is not None:
            assert entry.hash.mode == "sha256"
            observed = base64.urlsafe_b64encode(bytes.fromhex(digest(path))).decode().rstrip("=")
            assert observed == entry.hash.value, str(path)
            count += 1
            size += path.stat().st_size
    assert found_record
    assert count == item["verified_record_hashed_files"]
    assert size == item["verified_record_hashed_bytes"]
    record_files += count
    record_bytes += size

from PIL import Image
authoring = read(BASE / "fixtures/authoring.json")
references = {row["id"]: row for row in read(BASE / "fixtures/reference.json")["cases"]}
png_hashes = set()
for row in authoring["files"]:
    for kind in ("pdf", "png"):
        check(row[kind], BASE / "fixtures" / row[kind]["path"])
    assert hashlib.sha256(references[row["case_id"]]["reference_text"].encode()).hexdigest() == row["reference_text_sha256"]
    with Image.open(BASE / "fixtures" / row["png"]["path"]) as image:
        assert image.size == (1024, 1024)
    png_hashes.add(row["png"]["sha256"])
assert len(authoring["files"]) == 4 and len(png_hashes) == 2
assert (BASE / "fixtures/native-prose.png").read_bytes() == (BASE / "fixtures/image-only.png").read_bytes() == (BASE / "fixtures/mixed-page.png").read_bytes()
check(authoring["mixed_source_crop"], BASE / "fixtures/mixed-source-crop.png")
assert authoring["source_image_embedding"]["mixed-page"]["source_crop_pixels"] == [0, 260, 1024, 440]
assert authoring["source_image_embedding"]["mixed-page"]["pdf_box"] == [0, 292, 512, 382]

from adapters.blood_gas_evidence.imaging import parse_tsv
rows = []
ocr_words_or_lines = 0
for declared in summary["all_attempt_details"]:
    check(declared)
    row = read(Path(declared["path"]))
    assert row["disposition"] == "captured" and row["producer_completed"]
    assert row["acquisition_error"] is None and row["scoring_error"] is None
    check(row["raw_output"])
    check(row["producer_receipt"])
    check(row["input"])
    raw = Path(row["raw_output"]["path"]).read_bytes()
    receipt = read(Path(row["producer_receipt"]["path"]))
    directory = Path(row["output_directory"])
    assert receipt["input_sha256"] == row["input"]["sha256"]
    assert receipt["output"]["bytes"] == len(raw)
    assert receipt["output"]["sha256"] == hashlib.sha256(raw).hexdigest()
    comparison = row["comparison"]
    reference = references[row["case_id"]]["reference_text"].encode()
    assert comparison["reference"]["sha256"] == hashlib.sha256(reference).hexdigest()
    assert comparison["derived"]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert comparison["reference"]["text"].encode() == reference
    assert comparison["derived"]["text"].encode() == raw
    assert comparison["clinical_accuracy_established"] is False
    assert row["fidelity"]["downstream_scored_on_whitespace_view"] is False
    capture = read(ledger_dir / (row["id"] + ".result.json"))["capture"]
    assert capture["returncode"] == 0
    assert capture["execution_observed"] and capture["stdout_complete"] and capture["stderr_complete"]
    stdout = base64.b64decode(capture["raw_stdout_base64"])
    assert json.loads(stdout) == receipt
    assert capture["stderr_bytes_retained"] == 0
    if row["arm"] == "tesseract-psm6":
        assert row["recognizer_execution_observed"] is True
        sidecar = read(directory / "lines.json")
        assert sidecar == receipt["extraction"]
        assert sidecar["source_sha256"] == row["input"]["sha256"]
        processed = directory / "ocr-evidence/processed.png"
        tsv = directory / "ocr-evidence/ocr.tsv"
        assert digest(processed) == sidecar["processed_sha256"]
        assert digest(tsv) == sidecar["tsv_sha256"]
        assert sidecar["transcript_sha256"] == hashlib.sha256(raw).hexdigest()
        with Image.open(processed) as image:
            assert image.size == (sidecar["width"], sidecar["height"]) == (1024, 1024)
        parsed = parse_tsv(tsv.read_bytes().decode(), width=sidecar["width"], height=sidecar["height"])
        assert json.loads(json.dumps([asdict(line) for line in parsed])) == sidecar["lines"]
        assert "\n".join(line.text for line in parsed).encode() == raw
        assert receipt["geometry"]["source_pixel_alignment_verified"] is False
        assert sidecar["ocr_configuration"] == "--oem 1 --psm 6 -l eng"
        assert sidecar["preprocessing_version"] == "thermal-local-mean-1.0"
        assert sidecar["simulation"] == "none"
        ocr_words_or_lines += len(parsed)
    rows.append(row)
assert len(rows) == 16
assert {(row["case_id"], row["arm"], row["repeat"]) for row in rows} == {
    (case, arm, repeat)
    for case in references for arm in ("native-pdfium", "tesseract-psm6") for repeat in (1, 2)
}
lookup = {(row["case_id"], row["arm"], row["repeat"]): row for row in rows}
for case in references:
    for arm in ("native-pdfium", "tesseract-psm6"):
        assert lookup[case, arm, 1]["raw_output"]["sha256"] == lookup[case, arm, 2]["raw_output"]["sha256"]
for arm, arm_summary in summary["summaries"].items():
    group = [row for row in rows if row["arm"] == arm]
    assert len(group) == arm_summary["planned_attempts"] == arm_summary["completed"] == arm_summary["comparisons"] == 8
    for name, metrics in arm_summary["features"].items():
        for key in ("reference", "derived", "retained", "lost", "introduced"):
            assert metrics[key] == sum(row["comparison"]["features"][name][key] for row in group)
        assert metrics["unscorable_reference"] == 0
        assert metrics["retention_fraction"] == metrics["retained"] / metrics["reference"]
    chron = arm_summary["chronology"]
    for key in ("reference_pairs", "retained_pairs", "lost_pairs", "unscorable_pairs", "certainty_changes"):
        assert chron[key] == sum(row["comparison"]["chronology"][key] for row in group)
    assert chron["introduced_pairs_unavailable_comparisons"] == sum(row["comparison"]["chronology"]["introduced_pairs"] is None for row in group)
    for row in group:
        for feature in ("polarity", "attribution"):
            if row["case_id"] == "literal-table":
                assert row["comparison"]["features"][feature]["reference"] == 0
                assert row["comparison"]["features"][feature]["retention_fraction"] is None
    seconds = sum(row["measurement"]["producer_wall_seconds"] for row in group)
    assert seconds == arm_summary["producer_wall_seconds_sum_all_eight"]
    assert arm_summary["completed_pages_per_producer_second"] == 8 / seconds

import experiment
assert experiment.summarize(rows) == summary["summaries"]
stream = io.StringIO()
suite = unittest.defaultTestLoader.discover(str(BASE), pattern="test_experiment.py")
test_result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
assert test_result.testsRun == 6 and test_result.wasSuccessful(), stream.getvalue()
print(json.dumps({
    "status": "passed",
    "execution_scope": "artifact/ledger/RECORD audit and six existing boundary tests only; no page extraction, OCR, model generation or corpus rescoring",
    "frozen_inventory_entries": 54,
    "execution_artifacts": 53,
    "installed_tesseract_artifacts": len(runtime["tesseract"]["artifacts"]),
    "installed_distributions": len(inventory["distributions"]),
    "verified_record_hashed_files": record_files,
    "verified_record_hashed_bytes": record_bytes,
    "planned_ledger_slots": 16,
    "completed_ledger_slots": 16,
    "scored_comparisons": 16,
    "ocr_evidence_bundles": 8,
    "verified_tsv_lines": ocr_words_or_lines,
    "pdf_variants": 4,
    "unique_rendered_pngs": 2,
    "authored_content_families": 1,
    "repeat_hashes_identical_for_all_pairs": True,
    "boundary_tests": {"run": test_result.testsRun, "passed": test_result.wasSuccessful(), "output": stream.getvalue()},
    "summary_blob": blob(BASE / "observed-v2/scored/summary.json"),
}, indent=2))
