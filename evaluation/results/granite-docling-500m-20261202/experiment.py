"""One frozen synthetic image-to-DocLang feasibility experiment, not qualification.

The producer reads the selected image and fixed run settings only. It never reads
the reference text/labels. All model artifacts are local, native, and hash checked.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import resource
import socket
import time
import traceback

ROOT = Path(__file__).resolve().parent
IMAGE_SHA256 = "c6779fed65abb397ae95fcd12a8b073dda178f60f58351a94f9662295fc0f05a"
PROCESSOR_KWARGS = {"fine_route": False, "min_patches": 1, "max_patches": 1, "dense_max_patches": 0}


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def deny_new_network_sockets() -> dict:
    lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_rule_add.restype = ctypes.c_int
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    context = lib.seccomp_init(0x7FFF0000)
    if not context:
        raise RuntimeError("seccomp_init failed")
    try:
        for name in ("socket", "socketpair", "connect"):
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number < 0 or lib.seccomp_rule_add(context, 0x50000 | errno.EPERM, number, 0):
                raise RuntimeError("seccomp rule failed: " + name)
        if lib.seccomp_load(context):
            raise RuntimeError("seccomp_load failed")
    finally:
        lib.seccomp_release(context)
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.socket(family, socket.SOCK_STREAM)
        except PermissionError as exc:
            if exc.errno != errno.EPERM:
                raise
        else:
            raise RuntimeError("network isolation probe failed")
    return {"mechanism": "kernel-seccomp", "denied_syscalls": ["socket", "socketpair", "connect"],
            "ipv4_and_ipv6_creation_probe": "EPERM", "inherited_socket_fds": "none passed by supervisor"}


def prepare_inputs():
    import torch
    from PIL import Image
    from transformers import AutoProcessor

    image_path = ROOT / "fixture/input-page-1.png"
    if digest_file(image_path) != IMAGE_SHA256:
        raise RuntimeError("selected image changed")
    with Image.open(image_path) as source:
        if source.size != (512, 384):
            raise RuntimeError("unexpected original image dimensions")
        original_mode = source.mode
        image = source.convert("RGB")
    processor = AutoProcessor.from_pretrained(ROOT / "model", local_files_only=True, trust_remote_code=False)
    messages = [{"role": "user", "content": [
        {"type": "image", "image": image}, {"type": "text", "text": "<doclang>"}]}]
    inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True,
        return_dict=True, return_tensors="pt", processor_kwargs=PROCESSOR_KWARGS)
    if list(inputs["pixel_values"].shape) != [1, 1, 3, 512, 512]:
        raise RuntimeError("processor exceeded the single-tile shape budget")
    if "tile_fine_mask" in inputs or inputs["input_ids"].shape[1] > 128:
        raise RuntimeError("processor route or input-token budget exceeded")
    if not bool(inputs["pixel_attention_mask"].all()):
        raise RuntimeError("unexpected padded tile")
    tensor_identity = {}
    for key, tensor in inputs.items():
        if not isinstance(tensor, torch.Tensor):
            raise RuntimeError("unexpected non-tensor model input: " + key)
        tensor_identity[key] = {"shape": list(tensor.shape), "dtype": str(tensor.dtype),
            "sha256": hashlib.sha256(tensor.detach().cpu().contiguous().numpy().tobytes()).hexdigest()}
    observation = {"image_sha256": IMAGE_SHA256, "image_dimensions": [512, 384],
        "original_mode": original_mode, "external_resize": None, "prompt": "<doclang>",
        "reference_labels_read_by_producer": False, "processor_kwargs": PROCESSOR_KWARGS,
        "processor_transform": "bicubic resize of full 512x384 image to one 512x512 tile, RGB normalisation",
        "source_to_model_pixel_scale": [1.0, 512 / 384], "tensor_identity": tensor_identity,
        "input_token_count": int(inputs["input_ids"].shape[1]), "router_execution": "not_called_forced_coarse"}
    observation["fingerprint"] = hashlib.sha256(canonical(observation)).hexdigest()
    return processor, inputs, observation


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("processor", "infer"))
    args = parser.parse_args()
    result = {"schema": "scratch-granite-execution-1.0", "phase": args.phase,
              "model_executed": False, "model_loaded": False, "clinical_qualification": "none"}
    started = time.perf_counter()
    failed = False
    try:
        result["network"] = deny_new_network_sockets()
        import torch
        import transformers
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        torch.manual_seed(0)
        if torch.__version__ != "2.14.1+cpu" or torch.version.cuda is not None:
            raise RuntimeError("CPU-only torch identity mismatch")
        if transformers.__version__ != "5.23.0":
            raise RuntimeError("Transformers identity mismatch")
        result["import_seconds"] = time.perf_counter() - started
        tick = time.perf_counter()
        processor, inputs, observed = prepare_inputs()
        result["processor_seconds"] = time.perf_counter() - tick
        result["processor"] = observed
        if args.phase == "processor":
            result["status"] = "processor_only_passed"
        else:
            frozen_bytes = (ROOT / "receipts/preregistered-manifest.json").read_bytes()
            frozen = json.loads(frozen_bytes)
            frozen_sha256 = hashlib.sha256(frozen_bytes).hexdigest()
            if frozen_sha256 != (ROOT / "receipts/preregistered-manifest.sha256").read_text().strip():
                raise RuntimeError("preregistered manifest changed")
            if frozen["processor_fingerprint"] != observed["fingerprint"]:
                raise RuntimeError("processor changed after freeze")
            for name, expected in frozen["script_sha256"].items():
                if digest_file(ROOT / name) != expected:
                    raise RuntimeError("script changed after freeze: " + name)
            for entry in frozen["model_artifacts"]:
                if digest_file(ROOT / "model" / entry["filename"]) != entry["sha256"]:
                    raise RuntimeError("model artifact changed after freeze")
            result["preregistered_manifest_sha256"] = frozen_sha256
            from transformers import AutoModelForImageTextToText
            tick = time.perf_counter()
            model = AutoModelForImageTextToText.from_pretrained(ROOT / "model", local_files_only=True,
                trust_remote_code=False, use_safetensors=True, dtype=torch.float32, attn_implementation="eager")
            model.eval()
            result["model_load_seconds"] = time.perf_counter() - tick
            result["model_loaded"] = True
            if model.device.type != "cpu" or model.dtype != torch.float32:
                raise RuntimeError("model device or dtype mismatch")
            result["parameter_count_loaded"] = sum(value.numel() for value in model.parameters())
            tick = time.perf_counter()
            with torch.inference_mode():
                generated = model.generate(**inputs, max_new_tokens=256, do_sample=False,
                                           num_beams=1, use_cache=True)
            result["generation_seconds"] = time.perf_counter() - tick
            result["model_executed"] = True
            tokens = generated[0, inputs["input_ids"].shape[1]:].tolist()
            if len(tokens) > 256:
                raise RuntimeError("generation exceeded frozen output budget")
            raw_text = processor.decode(tokens, skip_special_tokens=False)
            (ROOT / "outputs/raw-doclang.txt").write_text(raw_text, encoding="utf-8")
            (ROOT / "outputs/generated-token-ids.json").write_text(json.dumps(tokens) + "\n")
            result.update(status="generation_completed", generated_tokens=len(tokens),
                ended_with_eos=bool(tokens and tokens[-1] == processor.tokenizer.eos_token_id),
                hit_output_budget=len(tokens) == 256,
                raw_output_sha256=hashlib.sha256(raw_text.encode()).hexdigest(),
                raw_output_bytes=len(raw_text.encode()),
                tokens_per_generation_second=len(tokens) / result["generation_seconds"])
    except Exception as exc:
        failed = True
        result.update(status="failed", error_type=type(exc).__name__, error=str(exc))
        traceback.print_exc()
    finally:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        result.update(wall_seconds=time.perf_counter() - started,
            peak_rss_bytes=int(usage.ru_maxrss * 1024),
            cpu_user_seconds=usage.ru_utime, cpu_system_seconds=usage.ru_stime,
            process_execution_success=not failed,
            support_or_clinical_qualification=False)
        (ROOT / "receipts" / (args.phase + ".json")).write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps({key: result.get(key) for key in
            ("phase", "status", "model_executed", "wall_seconds", "peak_rss_bytes", "error")}), flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
