"""Declared native-generate bridge over the immutable historical D3 worker.

The free arm delegates with its original arguments. The constrained arm adds a
checked native prefix processor. Neither arm alters returned tensors or the old
parser. Separate receipts bind each call to the exact historical start event;
identical prompt tokens alone cannot identify the hidden-outcome case pair.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEGACY = ROOT / "evaluation/results/cognitive-autopsy-neural-20261216/worker.py"
LEGACY_SHA256 = "9d06c81f53f4cc732e668c1200fa604d7fcac0a280ef377db7e2dbc9ad0230ee"
sys.path.insert(0, str(ROOT))

from tools.cognitive_autopsy_constraints import (
    ERROR,
    LOGITS_PROCESSOR_SHA256,
    RECEIPT_SCHEMA,
    allowed_next,
    call_binding,
    validate_policy,
)
from tools.cognitive_autopsy_generation import MAX_NEW_TOKENS
from tools.evidence_core import fingerprint


def load_legacy():
    if hashlib.sha256(LEGACY.read_bytes()).hexdigest() != LEGACY_SHA256:
        raise ValueError("historical D3 wrapper source changed")
    name = "cognitive_structured_legacy_wrapper"
    if name in sys.modules:
        raise ValueError("historical D3 wrapper import name occupied")
    spec = importlib.util.spec_from_file_location(name, LEGACY)
    if spec is None or spec.loader is None:
        raise ValueError("historical D3 wrapper import unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def checked_processor(case, torch, processor_type):
    """Wrap native masking with fail-closed finite input/output checks.

    Runtime objects are supplied only after the old wrapper's early socket
    denial. This entry is also exercised using native tensors without a model.
    """

    class CheckedPrefixProcessor:
        def __init__(self):
            self.steps = []
            self.native = processor_type(self.allowed, num_beams=1)

        def prefix(self, ids):
            if not isinstance(ids, torch.Tensor) or ids.ndim != 1 or ids.dtype != torch.int64:
                raise ValueError(ERROR)
            values = ids.tolist()
            if tuple(values[: len(case.input_ids)]) != case.input_ids:
                raise ValueError(ERROR)
            return values[len(case.input_ids) :]

        def allowed(self, batch_id, ids):
            if type(batch_id) is not int or batch_id != 0:
                raise ValueError(ERROR)
            return allowed_next(case, self.prefix(ids))

        def __call__(self, input_ids, scores):
            if (
                not isinstance(input_ids, torch.Tensor)
                or input_ids.ndim != 2
                or input_ids.shape[0] != 1
                or not isinstance(scores, torch.Tensor)
                or tuple(scores.shape) != (1, case.vocabulary_size)
                or not scores.is_floating_point()
                or not torch.isfinite(scores).all().item()
            ):
                raise ValueError(ERROR)
            prefix = self.prefix(input_ids[0])
            if len(prefix) != len(self.steps) or len(self.steps) >= MAX_NEW_TOKENS:
                raise ValueError(ERROR)
            allowed = allowed_next(case, prefix)
            original_allowed = scores[0, allowed].clone()
            processed = self.native(input_ids, scores)
            forbidden = torch.ones_like(scores, dtype=torch.bool)
            forbidden[0, allowed] = False
            if (
                not isinstance(processed, torch.Tensor)
                or processed.shape != scores.shape
                or not torch.equal(processed[0, allowed], original_allowed)
                or not torch.isneginf(processed[forbidden]).all().item()
            ):
                raise ValueError(ERROR)
            self.steps.append(
                {
                    "prefix_token_ids": prefix,
                    "allowed_token_ids": allowed,
                    "allowed_scores": original_allowed.tolist(),
                    "global_incoming_scores_finite": True,
                    "native_mask_verified": True,
                }
            )
            return processed

    return CheckedPrefixProcessor()


class GenerationBridge:
    def __init__(self, *, arm, policy, cases, selected, output, native_worker):
        self.arm, self.policy, self.cases = arm, policy, cases
        self.selected, self.output = selected, output
        self.native_worker = native_worker
        self.original_write = native_worker.write
        self.active = None
        self.seen = set()
        self.called = set()
        self.original_generate = None
        self.model_class = None
        self.model_fingerprint = None

    def observe_write(self, path, value):
        if path == self.output / "model.json":
            if (
                self.model_class is not None
                or type(value) is not dict
                or value.get("model_fingerprint")
                != fingerprint(
                    {key: item for key, item in value.items() if key != "model_fingerprint"}
                )
                or fingerprint(value.get("generation_config"))
                != fingerprint(self.policy["generation_config"])
            ):
                raise ValueError(ERROR)
            self.original_write(path, value)
            self.model_fingerprint = value["model_fingerprint"]
            self.install_generate()
            return
        starts = {
            self.output / (case_id + ".generation-started.json"): case_id
            for case_id in self.selected
        }
        results = {self.output / (case_id + ".json"): case_id for case_id in self.selected}
        if path in starts:
            case_id = starts[path]
            if (
                self.active is not None
                or case_id in self.seen
                or self.model_class is None
                or type(value) is not dict
                or value.get("model_fingerprint") != self.model_fingerprint
            ):
                raise ValueError(ERROR)
            case = self.cases[case_id]
            call_binding(
                arm=self.arm,
                policy_fingerprint=self.policy["policy_fingerprint"],
                case=case,
                generation_started=value,
                generation_config=self.policy["generation_config"],
            )
            self.original_write(path, value)
            self.active = (case, value)
            self.seen.add(case_id)
            return
        self.original_write(path, value)
        if path in results and self.active is not None:
            if self.active[0].case_id != results[path]:
                raise ValueError(ERROR)
            self.active = None

    def write_new(self, path, value):
        if path.exists():
            raise ValueError("decoding receipt already exists")
        self.original_write(path, value)

    def install(self):
        # Pure observer only: preserve the native worker's watchdog/import/load
        # order. model.json installs the generation adapter after native loading.
        self.native_worker.write = self.observe_write

    def install_generate(self):
        # The old worker already imported and verified this runtime under its
        # watchdog and early socket denial before writing model.json.
        import torch
        from transformers import Qwen3_5ForConditionalGeneration
        from transformers.generation.logits_process import (
            LogitsProcessorList,
            PrefixConstrainedLogitsProcessor,
        )
        from transformers.generation.utils import GenerationMixin

        source = Path(inspect.getfile(PrefixConstrainedLogitsProcessor))
        if hashlib.sha256(source.read_bytes()).hexdigest() != LOGITS_PROCESSOR_SHA256:
            raise ValueError("native prefix processor source changed")
        original = Qwen3_5ForConditionalGeneration.generate
        if (
            original is not GenerationMixin.generate
            or "generate" in Qwen3_5ForConditionalGeneration.__dict__
        ):
            raise ValueError("unexpected native generation implementation")
        self.original_generate, self.model_class = original, Qwen3_5ForConditionalGeneration

        def generate(model, *args, **kwargs):
            if self.active is None or args or type(model) is not Qwen3_5ForConditionalGeneration:
                raise ValueError(ERROR)
            case, started = self.active
            if case.case_id in self.called or set(kwargs) != {
                "input_ids",
                "attention_mask",
                "generation_config",
            }:
                raise ValueError(ERROR)
            input_ids, attention_mask = kwargs["input_ids"], kwargs["attention_mask"]
            if (
                not isinstance(input_ids, torch.Tensor)
                or input_ids.dtype != torch.int64
                or tuple(input_ids.shape) != (1, len(case.input_ids))
                or input_ids[0].tolist() != list(case.input_ids)
                or not isinstance(attention_mask, torch.Tensor)
                or attention_mask.shape != input_ids.shape
                or not torch.eq(attention_mask, 1).all().item()
            ):
                raise ValueError(ERROR)
            config = kwargs["generation_config"].to_dict()
            call = call_binding(
                arm=self.arm,
                policy_fingerprint=self.policy["policy_fingerprint"],
                case=case,
                generation_started=started,
                generation_config=config,
            )
            self.write_new(self.output / (case.case_id + ".decoding-started.json"), call)
            self.called.add(case.case_id)
            processor = None
            forwarded = kwargs
            if self.arm == "constrained":
                processor = checked_processor(case, torch, PrefixConstrainedLogitsProcessor)
                forwarded = {**kwargs, "logits_processor": LogitsProcessorList([processor])}
            try:
                result = original(model, **forwarded)
                if (
                    not isinstance(result, torch.Tensor)
                    or result.ndim != 2
                    or result.shape[0] != 1
                    or result.dtype != torch.int64
                    or result[0, : len(case.input_ids)].tolist() != list(case.input_ids)
                ):
                    raise ValueError(ERROR)
                ids = result[0, len(case.input_ids) :].tolist()
                receipt = {
                    "schema_version": RECEIPT_SCHEMA,
                    "call": call,
                    "status": "returned",
                    "steps": [] if processor is None else processor.steps,
                    "generated_token_ids": ids,
                    "return_unmodified": True,
                }
                receipt["receipt_fingerprint"] = fingerprint(receipt)
                self.write_new(self.output / (case.case_id + ".decoding.json"), receipt)
                # Preserve even incomplete native returns. The unchanged worker
                # records/parses them; external replay admits or rejects the
                # decoding trace without replacing a returned tensor by an error.
                return result
            except Exception as exc:
                failure = {
                    "schema_version": RECEIPT_SCHEMA,
                    "call": call,
                    "status": "failed",
                    "steps": [] if processor is None else processor.steps,
                    "generated_token_ids": [],
                    "return_unmodified": False,
                    "error": f"{type(exc).__name__}: {exc}"[:512],
                }
                failure["receipt_fingerprint"] = fingerprint(failure)
                self.write_new(self.output / (case.case_id + ".decoding.json"), failure)
                raise

        Qwen3_5ForConditionalGeneration.generate = generate

    def restore(self):
        self.native_worker.write = self.original_write
        if self.model_class is not None:
            delattr(self.model_class, "generate")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--decoding-arm", choices=("free", "constrained"), required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--batch", type=int, required=True)
    names = ("inputs", "messages", "settings", "model", "acquisition", "native-profile", "output")
    for name in names:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    legacy = load_legacy()
    inputs, messages, settings, policy = [
        legacy.read(path) for path in (args.inputs, args.messages, args.settings, args.policy)
    ]
    cases = validate_policy(policy, inputs, messages, settings)
    if not 0 <= args.batch < len(settings["batches"]):
        raise ValueError(ERROR)
    selected = settings["batches"][args.batch]
    original_load, original_argv = legacy.load_pinned, sys.argv
    bridges = []

    def load_pinned(name):
        module = original_load(name)
        if name == "cognitive_native_worker":
            if bridges:
                raise ValueError(ERROR)
            bridge = GenerationBridge(
                arm=args.decoding_arm,
                policy=policy,
                cases=cases,
                selected=selected,
                output=args.output,
                native_worker=module,
            )
            bridges.append(bridge)
            bridge.install()
        return module

    legacy.load_pinned = load_pinned
    sys.argv = [str(LEGACY), "--batch", str(args.batch)]
    for name in names:
        sys.argv.extend(["--" + name, str(getattr(args, name.replace("-", "_")))])
    try:
        legacy.main()
    finally:
        for bridge in reversed(bridges):
            bridge.restore()
        legacy.load_pinned, sys.argv = original_load, original_argv


if __name__ == "__main__":
    main()
