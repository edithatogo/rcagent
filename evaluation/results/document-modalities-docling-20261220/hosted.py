"""Compose one fixed public CPU experiment from the retained producer and runner.

No model, parser, conversion, tuning, retry or runtime-resolution implementation
lives here. Setup is optional and exclusively belongs to the labeled public PR
job. Every failed or unavailable derivative keeps its original denominator.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import sys
import time
from collections import Counter
from hashlib import sha256
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Protocol, cast

from tools.json_shapes import JsonObject, is_array, require_object

if TYPE_CHECKING:
    from tools.document_run import Artifact, Attempt, AttemptDisposition

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LEGACY = Path("evaluation/results/granite-docling-500m-20261202")
PILOT = Path("evaluation/results/document-timeline-pilot-20261213")
FIXTURES = Path("evaluation/results/document-modalities-20261220/fixtures")
PROTOCOL_SHA = "b61f4a6cfa7a717e1c9c2bfcf0b7555754d30be7f8542a99d983b8cfae130dae"
CASES = ("native-prose", "image-only", "mixed-page", "literal-table")
REVISION = "54ee27705cf09546fe711a6641a30fc65db52bf9"


class Setup(Protocol):
    ROOT: Path
    PYTHON: str

    def run(self, name: str, command: list[str], timeout: int) -> JsonObject: ...


class Download(Protocol):
    ROOT: Path

    def main(self) -> None: ...


class Evaluation(Protocol):
    def checked_output(self, path: Path, descriptor: JsonObject) -> bytes: ...
    def distance(self, left: str, right: str) -> int: ...


def obj(value: object) -> JsonObject:
    return require_object(value, context="hosted receipt")


def rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError("expected receipt rows")
    return [obj(row) for row in value]


def text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected receipt text")
    return value


def read(path: Path) -> JsonObject:
    value: object = json.loads(path.read_bytes())
    return obj(value)


def write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def digest(path: Path) -> str:
    value = sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            value.update(block)
    return value.hexdigest()


def load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("retained_" + path.stem, path)
    if spec is None or spec.loader is None:
        raise ValueError("retained module unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pins() -> list[JsonObject]:
    if digest(HERE / "protocol.json") != PROTOCOL_SHA:
        raise ValueError("frozen protocol changed")
    return rows(read(HERE / "protocol.json")["pins"])


def check_frozen(repo: Path) -> None:
    for row in pins():
        path = repo / text(row["path"])
        if (
            path.is_symlink()
            or path.stat().st_size != row["bytes"]
            or digest(path) != row["sha256"]
        ):
            raise ValueError("frozen input changed: " + text(row["path"]))


def setup_commands(work: Path, python: str, uv: str) -> list[tuple[str, list[str], int]]:
    stages: list[tuple[str, list[str], int]] = []
    for prefix, environment, lock in (
        ("", ".venv", "requirements.lock"),
        ("post-", ".post-venv", "requirements-post.lock"),
    ):
        executable = str(work / environment / "bin/python")
        stages += [
            (prefix + "venv", [uv, "venv", "--python", python, environment], 30),
            (
                prefix + "install",
                [uv, "pip", "sync", "--python", executable, "--require-hashes", "--no-cache", lock],
                420,
            ),
            (prefix + "freeze", [uv, "pip", "freeze", "--python", executable], 30),
        ]
    return stages


def check_runtime(observed: object, expected: object) -> None:
    actual, prior = obj(observed), obj(expected)
    left = rows(actual["distributions"])
    right = rows(prior["distributions"])
    identities = {(text(row["name"]).lower(), text(row["version"])) for row in left}
    pinned = {(text(row["name"]).lower(), text(row["version"])) for row in right}
    if actual["python"] != prior["python"] or identities != pinned or len(left) != len(right):
        raise ValueError("runtime distribution identities changed")
    for row in left:
        count = row.get("verified_record_hashed_files")
        if type(count) is not int or count <= 0:
            raise ValueError("runtime RECORD evidence missing")


def setup(work: Path) -> None:
    work.mkdir(mode=0o700)
    for name in (
        "tmp",
        "logs",
        "receipts",
        "source-review",
        "model",
        "outputs",
        "plans",
        "capture",
        "scored",
        "hf-empty",
        "torch-empty",
    ):
        (work / name).mkdir(mode=0o700)
    started = time.perf_counter()
    stages: list[JsonObject] = []
    receipt: JsonObject = {
        "schema_version": "document-modalities-hosted-setup-1.0",
        "protocol_sha256": PROTOCOL_SHA,
        "planned_inference_slots": 8,
        "planned_strict_post_slots": 8,
        "model_calls": 0,
        "python": platform.python_version(),
        "system": platform.platform(),
        "cpu_count": os.cpu_count(),
        "stages": stages,
        "status": "started",
        "disk_free_before": shutil.disk_usage(work).free,
        "hosted_context": {
            key: os.environ.get(key)
            for key in (
                "GITHUB_ACTIONS",
                "GITHUB_REPOSITORY",
                "GITHUB_RUN_ID",
                "GITHUB_RUN_ATTEMPT",
                "GITHUB_HEAD_REF",
                "GITHUB_SHA",
                "QUALIFICATION_HEAD_SHA",
                "RUNNER_OS",
                "RUNNER_ARCH",
                "ImageOS",
                "ImageVersion",
            )
        },
        "record_hash_limit": "Wheel RECORD integrity is self-consistency, not external execution attestation.",
    }
    write(work / "receipts/setup-started.json", receipt)
    try:
        if (
            os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_REPOSITORY") != "edithatogo/rcagent"
            or os.environ.get("GITHUB_HEAD_REF") != "codex/document-evidence-qualification-20261220"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or platform.python_version() != "3.12.16"
        ):
            raise ValueError("only the fixed first public hosted attempt is supported")
        check_frozen(REPO)
        shutil.copyfile(HERE / "protocol.json", work / "protocol.json")
        for name in ("cpuinfo", "meminfo"):
            shutil.copyfile(Path("/proc") / name, work / "receipts" / (name + ".txt"))
        for name in ("requirements.lock", "requirements-post.lock"):
            shutil.copyfile(REPO / LEGACY / name, work / name)
        uv = shutil.which("uv")
        if uv is None:
            raise ValueError("uv unavailable")
        receipt["installer"] = {
            "path": uv,
            "sha256": digest(Path(uv).resolve()),
            "requested_version": "0.13.8",
        }
        installer = cast("Setup", cast("object", load(REPO / LEGACY / "setup_env.py")))
        installer.ROOT, installer.PYTHON = work, sys.executable
        for name, command, timeout in setup_commands(work, sys.executable, uv):
            receipt["active_stage"] = name
            stages.append(installer.run(name, command, timeout))
        for prefix, environment in (("", ".venv"), ("post-", ".post-venv")):
            name = prefix + "runtime-inventory"
            receipt["active_stage"] = name
            stages.append(
                installer.run(
                    name,
                    [
                        str(work / environment / "bin/python"),
                        str(REPO / PILOT / "inspect_runtime.py"),
                    ],
                    120,
                )
            )
            shutil.copyfile(work / "logs" / (name + ".log"), work / "receipts" / (name + ".json"))
            check_runtime(
                read(work / "receipts" / (name + ".json")),
                read(REPO / PILOT / "setup" / (name + ".json")),
            )
        receipt["active_stage"] = "download-model"
        downloader = cast("Download", cast("object", load(REPO / LEGACY / "download_model.py")))
        downloader.ROOT = work
        downloader.main()
        check_model(work)
        receipt["status"] = "completed"
    except (Exception, SystemExit) as exc:
        receipt.update(
            status="failed",
            error=type(exc).__name__ + ": " + str(exc),
            remaining_slots="all 8 inference and 8 strict-post slots not invoked",
        )
        raise
    finally:
        receipt.update(
            wall_seconds=time.perf_counter() - started, disk_free_after=shutil.disk_usage(work).free
        )
        write(work / "receipts/setup.json", receipt)


def check_model(work: Path) -> list[Path]:
    acquired = read(work / "receipts/artifacts.json")
    expected = read(REPO / PILOT / "setup/artifacts.json")
    keys = ("filename", "bytes", "sha256")
    actual = rows(acquired["files"])
    if (
        acquired["failure"] is not None
        or acquired["revision"] != REVISION
        or [{key: row[key] for key in keys} for row in actual]
        != [{key: row[key] for key in keys} for row in rows(expected["files"])]
    ):
        raise ValueError("pinned model acquisition changed")
    result: list[Path] = []
    for row in actual:
        path = work / "model" / text(row["filename"])
        if (
            path.is_symlink()
            or path.stat().st_size != row["bytes"]
            or digest(path) != row["sha256"]
        ):
            raise ValueError("pinned model bytes changed")
        result.append(path)
    return result


def evaluator(repo: Path) -> Evaluation:
    return cast("Evaluation", cast("object", load(repo / PILOT / "evaluate.py")))


def make_attempts(repo: Path, work: Path, mode: str) -> tuple[list[Attempt], list[JsonObject]]:
    if mode not in ("infer", "post"):
        raise ValueError("unsupported experiment phase")
    environment = ".venv" if mode == "infer" else ".post-venv"
    executable = (work / environment / "bin/python").resolve()
    common = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "HF_HUB_DISABLE_XET": "1",
        "USE_HUB_KERNELS": "0",
        "TOKENIZERS_PARALLELISM": "false",
        "OMP_NUM_THREADS": "4",
        "MKL_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "NUMEXPR_NUM_THREADS": "4",
        "PYTHONHASHSEED": "0",
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "HF_HOME": str(work / "hf-empty"),
        "TORCH_HOME": str(work / "torch-empty"),
        "TMPDIR": str(work / "tmp"),
        "PYTHONPATH": str(work / environment / "lib/python3.12/site-packages"),
    }
    expected = {text(row["path"]): text(row["sha256"]) for row in pins()}
    attempts: list[Attempt] = []
    slots: list[JsonObject] = []
    for repeat in (1, 2):
        for case in CASES:
            identity = f"{mode}-r{repeat}-{case}"
            slot: JsonObject = {
                "id": identity,
                "case_id": case,
                "repeat": repeat,
                "status": "planned",
                "remains_in_denominator": True,
            }
            slots.append(slot)
            source = repo / FIXTURES / (case + ".png")
            source_sha = expected[str(FIXTURES / source.name)]
            if mode == "post":
                source = work / "outputs" / f"infer-r{repeat}-{case}" / "raw-doclang.txt"
                try:
                    prior = read(source.parent / "receipt.json")
                    if prior.get("mode") != "infer" or prior.get("input_sha256") != source_sha:
                        raise ValueError("raw output belongs to a different inference input")
                    raw = evaluator(repo).checked_output(source, obj(prior["raw_doclang"]))
                    if not raw:
                        raise ValueError("empty raw output")
                    source_sha = sha256(raw).hexdigest()
                except FileNotFoundError:
                    slot.update(
                        status="not_invoked", reason="missing_inference_raw_output_or_receipt"
                    )
                    continue
                except (ValueError, KeyError):
                    slot.update(status="not_invoked", reason="raw_output_identity_mismatch")
                    continue
            argv = [
                str(executable),
                "-S",
                str(repo / PILOT / "produce.py"),
                mode,
                "--input",
                str(source),
                "--input-sha256",
                source_sha,
                "--output",
                str(work / "outputs" / identity),
            ]
            if mode == "infer":
                argv += [
                    "--model",
                    str(work / "model"),
                    "--artifacts",
                    str(work / "receipts/artifacts.json"),
                ]
            attempts.append(
                {
                    "id": identity,
                    "argv": argv,
                    "environment": dict(common),
                    "timeout_seconds": 120 if mode == "infer" else 30,
                    "output_limit_bytes": 262144,
                }
            )
    return attempts, slots


def capture_state(work: Path, mode: str, attempt_id: str) -> AttemptDisposition:
    from tools.document_run import inspect_document_run

    identity = read(work / "plans" / (mode + "-plan-identity.json"))["fingerprint"]
    inspection = inspect_document_run(
        work / "capture" / ("document-modalities-docling-20261220-" + mode),
        expected_plan_fingerprint=identity,
    )
    for attempt in inspection["attempts"]:
        if attempt["attempt_id"] == attempt_id:
            return attempt
    raise ValueError("capture plan omitted the fixed attempt")


def score_slot(repo: Path, work: Path, case_id: str, repeat: int) -> JsonObject:
    from tools.doclang_projection import project_doclang_page
    from tools.document_information_loss import compare_document_text
    from tools.document_run import generation_measurement
    from tools.evidence_core import fingerprint

    case = next(
        row
        for row in rows(read(repo / FIXTURES / "reference.json")["cases"])
        if row["id"] == case_id
    )
    reference = text(case["reference_text"]).encode("utf-8")
    identity = f"r{repeat}-{case_id}"
    inferred, processed = (
        work / "outputs" / (phase + "-" + identity) for phase in ("infer", "post")
    )
    row: JsonObject = {"case_id": case_id, "repeat": repeat, "status": "missing", "reason": None}
    derived: bytes | None = None
    try:
        inference_capture = capture_state(work, "infer", "infer-" + identity)
        row["inference_capture"] = inference_capture
        if (
            inference_capture["disposition"] != "captured"
            or inference_capture["execution_observed"] is not True
        ):
            raise ValueError(
                "inference process capture not completed: " + inference_capture["disposition"]
            )
        inference = read(inferred / "receipt.json")
        row.update(
            status="failed",
            inference_receipt=inference,
            inference_receipt_sha256=digest(inferred / "receipt.json"),
        )
        if (
            inference["mode"] != "infer"
            or inference["status"] != "generation_completed"
            or inference["input_sha256"] != digest(repo / FIXTURES / (case_id + ".png"))
            or inference["model_revision"] != REVISION
            or inference["model_executed"] is not True
        ):
            raise ValueError("inference execution identity mismatch")
        raw = evaluator(repo).checked_output(
            inferred / "raw-doclang.txt", obj(inference["raw_doclang"])
        )
        row["generation"] = generation_measurement(
            raw,
            generated_tokens=inference["generated_tokens"],
            duration_seconds=inference["generation_seconds"],
        )
        if inference["ended_with_eos"] is not True or inference["hit_output_budget"] is not False:
            row.update(status="truncated", reason="model_terminal_EOS_absent_or_output_budget_hit")
        else:
            post_capture = capture_state(work, "post", "post-" + identity)
            row["post_capture"] = post_capture
            post = read(processed / "receipt.json")
            row.update(post_receipt=post, post_receipt_sha256=digest(processed / "receipt.json"))
            if post["mode"] != "post" or post["input_sha256"] != sha256(raw).hexdigest():
                raise ValueError("postprocessing execution identity mismatch")
            if post["status"] != "upstream_deserialization_completed":
                row.update(status="unsupported", reason="strict_upstream_post_failed")
            else:
                if (
                    post_capture["disposition"] != "captured"
                    or post_capture["execution_observed"] is not True
                ):
                    raise ValueError(
                        "post process capture not completed: " + post_capture["disposition"]
                    )
                export = evaluator(repo).checked_output(
                    processed / "docling-document.json", obj(post["export"])
                )
                document = (repo / FIXTURES / (case_id + ".pdf")).read_bytes()
                page = (repo / FIXTURES / (case_id + ".png")).read_bytes()
                profile: JsonObject = {
                    "schema_version": "doclang-projection-profile-1.1",
                    "case_id": case_id,
                    "privacy_mode": "generated-synthetic-only",
                    "transform": "full-page-resize-no-crop-padding-rotation",
                    "source_width_px": 1024,
                    "source_height_px": 1024,
                    "doclang_resolution": 512,
                    "document_sha256": sha256(document).hexdigest(),
                    "page_sha256": sha256(page).hexdigest(),
                    "export_sha256": sha256(export).hexdigest(),
                }
                row.update(status="unsupported", profile=profile)
                projection = project_doclang_page(
                    document,
                    page,
                    export,
                    profile=profile,
                    expected_profile_fingerprint=fingerprint(profile),
                )
                derived = projection["derived_text"].encode("utf-8")
                original_text, derived_text = reference.decode("utf-8"), derived.decode("utf-8")
                row.update(status="completed", projection=projection, character_edit_distance=None)
                if max(len(original_text), len(derived_text)) <= 4096:
                    row["character_edit_distance"] = evaluator(repo).distance(
                        original_text, derived_text
                    )
                else:
                    row["character_edit_distance_reason"] = "existing_metric_4096_character_budget"
    except FileNotFoundError as exc:
        row.update(status="missing", reason=str(exc))
    except (ValueError, KeyError) as exc:
        if row["status"] == "missing":
            row["status"] = "failed"
        row["reason"] = type(exc).__name__ + ": " + str(exc)
    row["comparison"] = compare_document_text(
        reference,
        derived,
        reference_sha256=sha256(reference).hexdigest(),
        derived_sha256=None if derived is None else sha256(derived).hexdigest(),
        case_id=case_id,
        extraction_status=row["status"],
        compare_chronology=True,
    )
    return row


def execute_batch(work: Path, mode: str, files: list[Path]) -> JsonObject:
    from tools.document_run import run_document_batch
    from tools.evidence_core import fingerprint

    attempts, slots = make_attempts(REPO, work, mode)
    write(work / "plans" / (mode + "-slots.json"), slots)
    if not attempts:
        return {
            "planned_slots": 8,
            "prepared_commands": 0,
            "invoked_commands": 0,
            "not_invoked_commands": 0,
            "execution_unknown_commands": 0,
            "unprepared_slots": 8,
            "reason": "no_bound_inference_outputs",
        }
    sources = list(dict.fromkeys([*files, *(Path(row["argv"][0]) for row in attempts)]))
    artifacts: list[Artifact] = [
        {
            "id": f"artifact-{index:02d}",
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        }
        for index, path in enumerate(sources, 1)
    ]
    plan = {
        "schema_version": "document-run-plan-1.0",
        "privacy_mode": "generated-synthetic-only",
        "run_id": "document-modalities-docling-20261220-" + mode,
        "artifacts": artifacts,
        "attempts": attempts,
    }
    identity = fingerprint(plan)
    write(work / "plans" / (mode + "-plan.json"), plan)
    write(work / "plans" / (mode + "-plan-identity.json"), {"fingerprint": identity})
    started = time.perf_counter()
    result = run_document_batch(
        plan, expected_plan_fingerprint=identity, output_root=work / "capture"
    )
    observation: JsonObject = {
        "inspection": result,
        "batch_elapsed_seconds": time.perf_counter() - started,
        "planned_slots": 8,
        "prepared_commands": len(attempts),
        "unprepared_slots": 8 - len(attempts),
        "invoked_commands": sum(row["execution_observed"] is True for row in result["attempts"]),
        "not_invoked_commands": sum(
            row["execution_observed"] is False for row in result["attempts"]
        ),
        "execution_unknown_commands": sum(
            row["execution_observed"] is None for row in result["attempts"]
        ),
    }
    write(work / "plans" / (mode + "-inspection.json"), observation)
    return observation


def run(work: Path) -> None:
    check_frozen(REPO)
    if read(work / "receipts/setup.json")["status"] != "completed":
        raise ValueError("hosted setup did not complete")
    models = check_model(work)
    files = [REPO / text(row["path"]) for row in pins()]
    files += [
        HERE / "hosted.py",
        HERE / "protocol.json",
        *(
            work / name
            for name in (
                "requirements.lock",
                "requirements-post.lock",
                "receipts/setup.json",
                "receipts/artifacts.json",
                "receipts/runtime-inventory.json",
                "receipts/post-runtime-inventory.json",
            )
        ),
    ]
    write(
        work / "receipts/execution-started.json",
        {"planned_inference_slots": 8, "planned_strict_post_slots": 8, "retries": 0},
    )
    inference = execute_batch(work, "infer", [*files, *models])
    post_inputs = [
        path
        for path in sorted((work / "outputs").glob("infer-*/*"))
        if path.name in ("raw-doclang.txt", "receipt.json") and path.stat().st_size
    ]
    post = execute_batch(
        work,
        "post",
        [
            *files,
            *post_inputs,
            work / "plans/infer-plan.json",
            work / "plans/infer-inspection.json",
        ],
    )
    scored = [score_slot(REPO, work, case, repeat) for repeat in (1, 2) for case in CASES]
    for row in scored:
        identity = f"r{row['repeat']}-{row['case_id']}"
        write(work / "scored" / (identity + ".json"), row)
        if row["status"] == "completed":
            with (work / "scored" / (identity + ".derived.txt")).open("xb") as stream:
                stream.write(text(obj(row["projection"])["derived_text"]).encode("utf-8"))
    write(
        work / "scored/summary.json",
        {
            "schema_version": "document-modalities-docling-results-1.0",
            "inference": inference,
            "strict_post": post,
            "scored_slots": len(scored),
            "statuses": dict(Counter(text(row["status"]) for row in scored)),
            "unique_pngs": 2,
            "authored_families": 1,
            "clinical_qualification": False,
            "retries": 0,
            "same_host_comparison_to_native_OCR": False,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("setup", "run"))
    parser.add_argument("--work", required=True, type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    if args.phase == "setup":
        setup(work)
    else:
        run(work)


if __name__ == "__main__":
    main()
