"""One fixed three-case local generator batch, executed by document_run only."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import resource
import sys
import threading
import time
import traceback
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from common import EOS_IDS, PAD_ID, REVISION, digest, parse_predictions, write

ARM = "qwen35-08b-generator-native-v2"

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evaluation/results/granite-docling-500m-20261202"))


def peak_rss() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def guard_memory(output: Path, limit: int, stop: threading.Event) -> None:
    """Sample resident memory and terminate on observed excess; not a cgroup."""
    import psutil

    process = psutil.Process()
    while not stop.wait(0.05):
        rss = process.memory_info().rss
        if rss > limit:
            try:
                write(
                    output / "memory-limit.json",
                    {
                        "status": "observed_rss_limit_exceeded",
                        "rss_bytes": rss,
                        "limit_bytes": limit,
                        "exit_code": 73,
                        "hard_memory_containment": False,
                    },
                )
            finally:
                os._exit(73)


def main() -> None:
    from experiment import deny_new_network_sockets

    from tools.evidence_core import fingerprint

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--messages", type=Path, required=True)
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--acquisition", type=Path, required=True)
    parser.add_argument("--native-profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False, parents=True)
    began = time.perf_counter()
    settings = json.loads(args.settings.read_text())
    selected = settings["batches"][args.batch]
    if not 1 <= len(selected) <= 3:
        raise ValueError("batch size outside frozen bound")
    write(
        args.output / "started.json",
        {
            "started_at_utc": datetime.now(UTC).isoformat(),
            "batch": args.batch,
            "case_ids": selected,
            "settings_sha256": digest(args.settings),
            "inputs_sha256": digest(args.inputs),
            "messages_sha256": digest(args.messages),
        },
    )
    stop = threading.Event()
    watchdog = threading.Thread(
        target=guard_memory,
        args=(args.output, settings["resource_limits"]["rss_bytes"], stop),
        daemon=True,
    )
    watchdog.start()
    summary = {"batch": args.batch, "case_ids": selected, "cases": [], "status": "started"}
    try:
        deny_new_network_sockets()
        import psutil
        import torch
        from transformers import AutoTokenizer, GenerationConfig, Qwen3_5ForConditionalGeneration

        runtime = {
            name: importlib.metadata.version(name)
            for name in ("torch", "transformers", "tokenizers", "safetensors", "psutil")
        }
        if runtime != settings["runtime"] or torch.version.cuda is not None:
            raise ValueError("frozen CPU runtime identity changed")
        if (
            psutil.virtual_memory().available
            < settings["resource_limits"]["minimum_host_available_bytes"]
        ):
            raise ValueError("insufficient host memory before model loading")
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        torch.manual_seed(0)
        inputs = json.loads(args.inputs.read_text())
        views = {row["case_id"]: row for row in inputs["test_views"]}
        prompt_rows = {
            row["case_id"]: row for row in json.loads(args.messages.read_text())["cases"]
        }
        acquisition = json.loads(args.acquisition.read_text())
        if acquisition["repo_id"] != "Qwen/Qwen3.5-0.8B" or acquisition["revision"] != REVISION:
            raise ValueError("frozen public model identity changed")
        for row in acquisition["artifacts"]:
            path = args.model / row["filename"]
            if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
                raise ValueError("model artifact changed")
        loaded = time.perf_counter()
        tokenizer = AutoTokenizer.from_pretrained(
            str(args.model), local_files_only=True, trust_remote_code=False
        )
        model, loading_info = Qwen3_5ForConditionalGeneration.from_pretrained(
            str(args.model),
            local_files_only=True,
            trust_remote_code=False,
            use_safetensors=True,
            use_kernels=False,
            dtype=torch.bfloat16,
            attn_implementation="eager",
            output_loading_info=True,
        )
        model.eval()
        loading_info = {key: [str(item) for item in value] for key, value in loading_info.items()}
        write(args.output / "loading-info.json", loading_info)
        if any(
            loading_info.get(key)
            for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")
        ):
            raise ValueError("native checkpoint loading reported unmatched parameters")
        profile = json.loads(args.native_profile.read_text())
        parameters = dict(model.named_parameters())
        expected_shapes = {row["name"]: row["shape"] for row in profile["native_parameters"]}
        observed_shapes = {name: list(parameter.shape) for name, parameter in parameters.items()}
        count = sum(parameter.numel() for parameter in parameters.values())
        dtype_counts = Counter()
        for parameter in parameters.values():
            dtype_counts[str(parameter.dtype)] += parameter.numel()
        alias_matches = {
            alias: model.get_parameter(alias) is model.get_parameter(target)
            for alias, target in profile["tied_parameter_aliases"].items()
        }
        native_observation = {
            "profile_sha256": digest(args.native_profile),
            "observed_parameter_count": count,
            "observed_unique_parameter_tensors": len(parameters),
            "parameter_dtypes": dict(dtype_counts),
            "parameters": [
                {
                    "name": name,
                    "shape": list(parameter.shape),
                    "dtype": str(parameter.dtype),
                    "device": str(parameter.device),
                    "elements": parameter.numel(),
                }
                for name, parameter in parameters.items()
            ],
            "buffers": [
                {
                    "name": name,
                    "shape": list(buffer.shape),
                    "dtype": str(buffer.dtype),
                    "device": str(buffer.device),
                    "elements": buffer.numel(),
                }
                for name, buffer in model.named_buffers()
            ],
            "native_ignored_checkpoint_patterns": sorted(model._keys_to_ignore_on_load_unexpected),
            "tied_alias_matches": alias_matches,
            "inference_performed": False,
        }
        write(args.output / "native-load-observation.json", native_observation)
        if (
            profile["revision"] != REVISION
            or profile["expected_native_parameter_count"] != 852_985_920
            or profile["expected_native_unique_tensor_count"] != 473
            or profile["excluded_checkpoint_element_count"] != 20_452_864
            or profile["excluded_checkpoint_tensor_count"] != 15
            or count != profile["expected_native_parameter_count"]
            or len(parameters) != profile["expected_native_unique_tensor_count"]
            or observed_shapes != expected_shapes
            or not all(alias_matches.values())
            or set(model._keys_to_ignore_on_load_unexpected) != {"^mtp.*"}
            or any(
                parameter.device.type != "cpu"
                or parameter.dtype not in (torch.bfloat16, torch.float32)
                for parameter in parameters.values()
            )
        ):
            raise ValueError("native parameter profile, tied alias, CPU device or dtype mismatch")
        del parameters
        if (
            tokenizer.eos_token_id != 248046
            or tokenizer.pad_token_id != PAD_ID
            or model.config.text_config.eos_token_id != 248044
            or model.use_kernels
        ):
            raise ValueError("unexpected tokenizer EOS or enabled Hub kernels")
        generation = GenerationConfig(
            do_sample=False,
            num_beams=1,
            num_return_sequences=1,
            max_new_tokens=192,
            use_cache=True,
            disable_compile=True,
            eos_token_id=list(EOS_IDS),
            pad_token_id=PAD_ID,
            bos_token_id=None,
        )
        identity = {
            "arm_id": ARM,
            "repo_id": acquisition["repo_id"],
            "revision": REVISION,
            "artifacts": [
                {key: row[key] for key in ("filename", "bytes", "sha256")}
                for row in acquisition["artifacts"]
            ],
            "class": type(model).__name__,
            "parameter_count": count,
            "publisher_checkpoint_elements": 873_438_784,
            "excluded_native_mtp_elements": 20_452_864,
            "native_profile_sha256": digest(args.native_profile),
            "native_load_observation_sha256": digest(args.output / "native-load-observation.json"),
            "parameter_dtypes": dict(dtype_counts),
            "device": "cpu",
            "attn_implementation": "eager",
            "use_kernels": False,
            "training_performed": False,
            "quantisation": "none",
            "vision_input": False,
            "runtime": runtime,
            "generation_config": generation.to_dict(),
            "settings_sha256": digest(args.settings),
        }
        identity["model_fingerprint"] = fingerprint(identity)
        write(args.output / "model.json", identity)
        summary.update(
            model_fingerprint=identity["model_fingerprint"],
            loading_seconds=time.perf_counter() - loaded,
            model_loaded=True,
        )
        for case_id in selected:
            view, prepared = views[case_id], prompt_rows[case_id]
            record = {
                "case_id": case_id,
                "view_fingerprint": view["view_fingerprint"],
                "harness_fingerprint": view["harness_fingerprint"],
                "model_fingerprint": identity["model_fingerprint"],
                "messages_fingerprint": prepared["messages_fingerprint"],
            }
            write(args.output / (case_id + ".started.json"), record)
            try:
                if fingerprint(prepared["messages"]) != prepared["messages_fingerprint"]:
                    raise ValueError("prepared prompt identity changed")
                encoded = tokenizer.apply_chat_template(
                    prepared["messages"],
                    tokenize=True,
                    add_generation_prompt=True,
                    enable_thinking=False,
                    return_dict=True,
                    return_tensors="pt",
                )
                input_ids = encoded["input_ids"][0].tolist()
                if (
                    len(input_ids) > 2048
                    or fingerprint(input_ids) != prepared["input_token_ids_fingerprint"]
                ):
                    raise ValueError("tokenized input identity or length changed")
                write(
                    args.output / (case_id + ".generation-started.json"),
                    {**record, "input_tokens": len(input_ids), "maximum_new_tokens": 192},
                )
                started = time.perf_counter()
                with torch.inference_mode():
                    generated = model.generate(**encoded, generation_config=generation)
                seconds = time.perf_counter() - started
                generated_ids = generated[0, len(input_ids) :].tolist()
                if not generated_ids or len(generated_ids) > 192:
                    raise ValueError("invalid generated token count")
                raw_text = tokenizer.decode(
                    generated_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
                )
                ended = generated_ids[-1] in EOS_IDS
                json_ids = generated_ids[:-1] if ended else generated_ids
                json_text = tokenizer.decode(
                    json_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False
                )
                record.update(
                    generation_returned=True,
                    generation_completed=ended,
                    generated_token_ids=generated_ids,
                    generated_tokens=len(generated_ids),
                    generation_seconds=seconds,
                    tokens_per_second=len(generated_ids) / seconds,
                    raw_response=raw_text,
                    json_response=json_text,
                    framing="Remove only one terminal EOS token before JSON parsing; no other stripping or repair.",
                    stop_reason="eos" if ended else "token_budget",
                    input_tokens=len(input_ids),
                )
                try:
                    if not ended:
                        raise ValueError("generation reached token budget without terminal EOS")
                    record["predictions"] = parse_predictions(json_text, view)
                except (ValueError, TypeError, KeyError) as exc:
                    record.update(
                        status="invalid", predictions=[], error=f"{type(exc).__name__}: {exc}"
                    )
                else:
                    record["status"] = "completed"
            except (
                ValueError,
                TypeError,
                KeyError,
                RuntimeError,
                OSError,
                MemoryError,
                OverflowError,
                AttributeError,
                IndexError,
            ) as exc:
                record.update(status="failed", predictions=[], error=f"{type(exc).__name__}: {exc}")
                traceback.print_exc()
            record["process_peak_rss_bytes"] = peak_rss()
            write(args.output / (case_id + ".json"), record)
            summary["cases"].append({"case_id": case_id, "status": record["status"]})
            print(
                json.dumps(
                    {"case_id": case_id, "status": record["status"], "peak_rss_bytes": peak_rss()}
                ),
                flush=True,
            )
        summary["status"] = "completed"
    except Exception as exc:
        summary.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        traceback.print_exc()
        raise
    finally:
        stop.set()
        watchdog.join(timeout=1)
        summary.update(total_seconds=time.perf_counter() - began, process_peak_rss_bytes=peak_rss())
        write(args.output / "summary.json", summary)


if __name__ == "__main__":
    main()
