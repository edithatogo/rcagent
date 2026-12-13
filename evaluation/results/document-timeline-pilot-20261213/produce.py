"""One reference-free native extraction or frozen CPU image-to-DocLang attempt.

The caller runs this one-shot producer through tools.document_run. Inputs are
only the selected source artifact and pinned local runtime/model files. Exact
outputs and resource observations are written exclusively under a new attempt.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import resource
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEGACY = ROOT / "evaluation/results/granite-docling-500m-20261202"
sys.path.insert(0, str(LEGACY))
from experiment import deny_new_network_sockets

PROCESSOR = {"fine_route": False, "min_patches": 1, "max_patches": 1, "dense_max_patches": 0}
MEMORY_CEILING = 5 * 1024**3
MEMORY_RESERVE = 1024**3


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def write(path: Path, raw: bytes) -> dict:
    if len(raw) > 262_144:
        raise RuntimeError("producer artifact exceeds 256 KiB")
    with path.open("xb") as stream:
        stream.write(raw)
    return {"filename": path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def watch_memory(stopped: threading.Event) -> None:
    import psutil

    process = psutil.Process()
    while not stopped.wait(0.2):
        if (
            process.memory_info().rss > MEMORY_CEILING
            or psutil.virtual_memory().available < MEMORY_RESERVE
        ):
            print(
                json.dumps(
                    {
                        "status": "memory_budget_terminated",
                        "rss_ceiling_bytes": MEMORY_CEILING,
                        "available_reserve_bytes": MEMORY_RESERVE,
                    }
                ),
                flush=True,
            )
            os._exit(86)


def native(args: argparse.Namespace, output: Path) -> dict:
    import pypdfium2

    raw = args.input.read_bytes()
    with pypdfium2.PdfDocument(raw) as document:
        if len(document) != 1:
            raise RuntimeError("expected one authored page")
        page = document[0]
        try:
            if page.get_size() != (512.0, 512.0) or page.get_rotation() != 0:
                raise RuntimeError("authored page geometry changed")
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_bounded(errors="strict")
            finally:
                textpage.close()
        finally:
            page.close()
    payload = text.encode("utf-8")
    return {
        "status": "native_extraction_completed",
        "raw_text": text,
        "output": write(output / "native-text.txt", payload),
        "versions": {
            "pypdfium2": importlib.metadata.version("pypdfium2"),
            "pdfium": str(pypdfium2.PDFIUM_INFO),
        },
        "labels_read_by_producer": False,
    }


def infer(args: argparse.Namespace, output: Path) -> dict:
    if args.model is None or args.artifacts is None:
        raise RuntimeError("model and artifact receipt required")
    artifacts = json.loads(args.artifacts.read_text())
    if (
        artifacts["failure"] is not None
        or artifacts["revision"] != "54ee27705cf09546fe711a6641a30fc65db52bf9"
    ):
        raise RuntimeError("model acquisition identity failed")
    for entry in artifacts["files"]:
        path = args.model / entry["filename"]
        if path.stat().st_size != entry["bytes"] or digest(path) != entry["sha256"]:
            raise RuntimeError("model artifact changed")
    stopped = threading.Event()
    monitor = threading.Thread(target=watch_memory, args=(stopped,), daemon=True)
    monitor.start()
    try:
        import torch
        import transformers
        from PIL import Image
        from transformers import AutoModelForImageTextToText, AutoProcessor

        if (
            torch.__version__ != "2.14.1+cpu"
            or torch.version.cuda is not None
            or transformers.__version__ != "5.23.0"
        ):
            raise RuntimeError("CPU runtime changed")
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        torch.manual_seed(0)
        with Image.open(args.input) as source:
            if source.size != (1024, 1024):
                raise RuntimeError("source image dimensions changed")
            image = source.convert("RGB")
        processor = AutoProcessor.from_pretrained(
            args.model, local_files_only=True, trust_remote_code=False
        )
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": "<doclang>"},
                ],
            }
        ]
        inputs = processor.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
            processor_kwargs=dict(PROCESSOR),
        )
        if (
            list(inputs["pixel_values"].shape) != [1, 1, 3, 512, 512]
            or "tile_fine_mask" in inputs
            or inputs["input_ids"].shape[1] > 128
            or not bool(inputs["pixel_attention_mask"].all())
        ):
            raise RuntimeError("single-tile processor budget changed")
        tensors = {
            key: {
                "shape": list(value.shape),
                "dtype": str(value.dtype),
                "sha256": hashlib.sha256(
                    value.detach().cpu().contiguous().numpy().tobytes()
                ).hexdigest(),
            }
            for key, value in inputs.items()
        }
        load_started = time.perf_counter()
        model = (
            AutoModelForImageTextToText.from_pretrained(
                args.model,
                local_files_only=True,
                trust_remote_code=False,
                use_safetensors=True,
                dtype=torch.float32,
                attn_implementation="eager",
            )
            .to("cpu")
            .eval()
        )
        load_seconds = time.perf_counter() - load_started
        generation_started = time.perf_counter()
        with torch.inference_mode():
            generated = model.generate(
                **inputs, max_new_tokens=512, do_sample=False, num_beams=1, use_cache=True
            )
        generation_seconds = time.perf_counter() - generation_started
        token_ids = generated[0, inputs["input_ids"].shape[1] :].tolist()
        raw = processor.decode(token_ids, skip_special_tokens=False)
        eos = model.generation_config.eos_token_id
        endings = eos if isinstance(eos, list) else [eos]
        ended = bool(token_ids and token_ids[-1] in endings)
        return {
            "status": "generation_completed",
            "model_loaded": True,
            "model_executed": True,
            "labels_read_by_producer": False,
            "model_revision": artifacts["revision"],
            "processor_kwargs": PROCESSOR,
            "tensor_identity": tensors,
            "input_token_count": int(inputs["input_ids"].shape[1]),
            "model_load_seconds": load_seconds,
            "generation_seconds": generation_seconds,
            "generated_tokens": len(token_ids),
            "ended_with_eos": ended,
            "hit_output_budget": len(token_ids) == 512 and not ended,
            "raw_doclang": write(output / "raw-doclang.txt", raw.encode("utf-8")),
            "token_ids": write(
                output / "generated-token-ids.json", (json.dumps(token_ids) + "\n").encode()
            ),
            "parameter_count_loaded": sum(parameter.numel() for parameter in model.parameters()),
        }
    finally:
        stopped.set()
        monitor.join(timeout=1)


def post(args: argparse.Namespace, output: Path) -> dict:
    from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer

    if (
        importlib.metadata.version("docling-core") != "2.109.0"
        or importlib.metadata.version("doclang") != "0.10.1"
    ):
        raise RuntimeError("postprocessing runtime changed")
    raw = args.input.read_bytes()
    if len(raw) > 16_384 or not raw.endswith(b"<|end_of_text|>"):
        raise RuntimeError("DocLang output truncated, over budget or terminal EOS absent")
    text = raw.decode("utf-8").removesuffix("<|end_of_text|>")
    options = {
        "page_no": 1,
        "max_xml_bytes": 16_384,
        "max_xml_depth": 16,
        "max_xml_elements": 256,
        "repair_unescaped_text": False,
    }
    document = DocLangDocDeserializer().deserialize_str(text, **options)
    export = (
        json.dumps(document.export_to_dict(), indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()
    return {
        "status": "upstream_deserialization_completed",
        "model_executed": False,
        "labels_read_by_producer": False,
        "parser_options": options,
        "transformation": "remove exactly one terminal <|end_of_text|>; no XML repair",
        "export": write(output / "docling-document.json", export),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("native", "infer", "post"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--artifacts", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    started = time.perf_counter()
    result = {
        "schema_version": "document-timeline-producer-1.0",
        "mode": args.mode,
        "input_sha256": args.input_sha256,
        "model_executed": False,
        "python": platform.python_version(),
        "device": "cpu",
        "dtype": "float32" if args.mode == "infer" else None,
        "host": {"system": platform.system(), "machine": platform.machine()},
        "consumer_laptop_or_actions_measurement": False,
        "clinical_qualification": False,
    }
    failed = False
    try:
        if digest(args.input) != args.input_sha256:
            raise RuntimeError("input artifact changed")
        result["network"] = deny_new_network_sockets()
        resource.setrlimit(resource.RLIMIT_FSIZE, (262_144, 262_144))
        result.update(
            {"native": native, "infer": infer, "post": post}[args.mode](args, args.output)
        )
    except Exception as exc:
        failed = True
        result.update(
            status="failed",
            error_type=type(exc).__name__,
            error=str(exc),
            model_executed=None if args.mode == "infer" else False,
        )
        traceback.print_exc()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    result.update(
        wall_seconds=time.perf_counter() - started,
        peak_rss_bytes=usage.ru_maxrss * 1024,
        cpu_user_seconds=usage.ru_utime,
        cpu_system_seconds=usage.ru_stime,
    )
    write(
        args.output / "receipt.json",
        (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode(),
    )
    print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
