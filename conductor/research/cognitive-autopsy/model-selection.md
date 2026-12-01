# Local model experiment shortlist

## Selection policy

These are priorities for experiments, not qualified models or supported hardware recommendations. No candidate was executed by this planning update. The best model is the one that passes a specified task/context evaluation with acceptable resource use, not the one with the strongest unrelated leaderboard result.

Use a short development tournament, then freeze finalists. Do not benchmark every available model on the final test set. Exact Hub commit, weight hashes, tokenizer/template, licence, runtime/build, quantisation, hardware, reasoning budget and context envelope are required before execution.

## Current qualification queue — 1 December 2026

The [pinned timeline candidate register](./timeline-model-candidates.json) records
exact publisher revisions, native formats, rights, role and evidence limits.
These are current candidates for qualification; none has executed in this update.
The earlier November shortlist remains in Git history and is not silently promoted.

| Priority | Type / exact model family | Intended experiment |
|---|---|---|
| First | GLiNER2.5-small-v1 (74M card label) | Event/entity/span proposals against regex and classical NLP |
| First | Qwen3-Embedding-0.6B and Qwen3-Reranker-0.6B | Separate retrieval-recall and ranking ablations after lexical retrieval |
| First | MiniCPM5-2B, official Q4_K_M | Small local structured language fallback under the same evidence budget |
| Next | GLiNER2.5-Decide | Native decision/routing probabilities through the existing DM02 contract |
| Next | BioClinical-ModernBERT-base | Supervised medical-encoder comparison, with a matched general encoder control |
| Next | K2-Horizon-3.7B, official Q4_K_M | Alternate language architecture; verify custom runtime before use |
| Conditional | Qwen3.5-4B; LiquidAI/d1-2B; Inkling-2-Mini | Existing-family alternative, separately licensed decision model, or 32 GB capacity ceiling |

A model name is not its resident size. Observed official Q4 weight files are
1,561,318,368 bytes for MiniCPM5 and 3,156,598,144 bytes for K2; these are Hub file
metadata, not downloaded hashes or RAM measurements. MiniCPM5 has about 2.52B
total parameters and K2 about 5.06B total, despite the shorter core-size names.
Inkling's 26.4B total weights are a different resource category from its 3.4B
active parameters. Preserve card/metadata discrepancies in the register.

TypeSafe Jev1.14 and Liquid d1.2-ultra are documented hosted/API offerings in the
checked sources, not verified downloadable local weights. LiquidAI/d1-2B is a
separate checkpoint with conditional LFM Open License terms. These names must
not substitute for each other in runtime, price, capability or licence claims.

Use a short development tournament with at most two language finalists. First
measure the rules, ConText-style/classical and lexical baselines; then add each
component only where it improves a specified residual error. Native decision
models, encoders, generators, embedders and rerankers have separate outputs and
calibration tasks. No component can grant evidence access or clinical authority.
General leaderboard results, trending ranks and publisher hardware timings are
not incident-timeline SOTA evidence. No proprietary Google API is required.

## Practical local combinations

1. **CPU baseline:** deterministic extraction, exact source verification, lexical
   retrieval and a calibrated regularised linear classifier. GitHub Actions runs
   synthetic regression and bounded optional encoder smoke tests only after
   dependencies/weights are admitted.
2. **16 GB laptop candidate:** GLiNER extraction and optional embedding/reranking,
   loaded sequentially, with MiniCPM5 as a bounded language fallback. Device fit
   and useful coverage remain to measure; standard Actions is not a GPU service.
3. **32 GB laptop challenger:** test K2 or another admitted language finalist
   against the lean system. Consider Inkling only for a stated capacity question
   and after measuring total memory with the intended context.
4. **Medical adaptation ablation:** BioClinical-ModernBERT versus the matched
   general ModernBERT checkpoint, with identical task-head training, splits and
   labelled examples. The general control is pinned alongside the medical checkpoint in the register;
   both still require admitted artefacts and a task head before any run. Medical vocabulary
   adaptation is not proof of better timeline reconstruction.

Ablate clustering, reranking, semantic verification and fallback separately.
Preserve negation, units, time, actors and source versions; duplicate or copied
notes are one provenance family. Clusters propose candidate links, never merge
independent accounts or prove that repeated statements are separate evidence.

## Hardware and runtime evaluation

As arithmetic lower bounds, four-bit storage is roughly 0.5 bytes per parameter: about 0.6 GB for 1.2B, 2 GB for 4B, 4.5 GB for 9B and 13.5 GB for 27B. These are decimal weight-only approximations, not deployment memory requirements; quantisation metadata, unquantised modules, activation/KV caches, context, runtime and operating system add memory. Measure actual peak RSS/VRAM and wall time on the intended device. Do not claim a fit from model size alone.

Reuse llama.cpp for supported GGUF/CPU/GPU configurations, MLX for supported Apple silicon configurations, and Transformers/vLLM when the available GPU and architecture support justify them. ONNX/OpenVINO are candidates for compatible small-model paths, not assumed universally interchangeable.

Record cold load and warm inference separately; test short and long source contexts, batch size one first, then intended concurrency. Fix source evidence and cap generated tokens/reasoning budget. A model that silently truncates a critical cue is a failed configuration even if its output is valid JSON.

Pin acquisition outside the sensitive execution environment. [Hugging Face offline mode](https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables) and [Ollama local-only configuration](https://docs.ollama.com/faq) supplement, but do not replace, the enforced network boundary.

## Existing user adapters

- [qwen3-4b-hermes-lora-peft-converted](https://huggingface.co/edithatogo/qwen3-4b-hermes-lora-peft-converted): a candidate tool-format adapter. The card's format instructions and small pilot examples do not establish clinical value. Compare it against its exact Qwen3 base for tool/schema tasks before considering it in this programme.
- [lfm2.5-1.2b-intel-lora](https://huggingface.co/edithatogo/lfm2.5-1.2b-intel-lora): the card describes synthetic smoke-test weights, not a fully trained LFM clinical model. It must not be treated as the official Liquid model or a clinically fine-tuned candidate.

## Fine-tuning value test

Start untuned. Fix source preparation, retrieval, prompts, output constraints and decoding first. Trigger one bounded adaptation only for a reproducible residual error with adequate authorised labels. Use the paired, case-family-held-out decision rule in the [evaluation design](./evaluation-design.md). Compare against the strongest untuned system, not an intentionally weak prompt.

If fine-tuning produces no reliable patient-relevant quality improvement, worsens abstention/grounding, memorises source text or adds unjustified maintenance cost, retain the untuned model. This negative result is part of the research contribution.

## Non-generative comparators and verification

Before choosing or adapting an LLM, run the rules/medspaCy and scikit-learn classical baselines in [component studies](./component-studies.md). A compact local encoder is a separate optional category. Use comparable annotation access, held-out families and measured resources. A general medical benchmark is not evidence for HDC account attribution or information availability.

A verifier is an independently evaluated component with its own false rejection, missed-error and coverage results. Distinct model names or agent consensus do not establish error independence. Compare a bounded critic with deterministic checks and the best single model before adding another model to the local system.

## Document components added on 2 December 2026

[Granite document candidates](./document-models.md) extend the same pinned
register: Docling v2 500M first, 2B as accuracy challenger, Vision 5.0 4B for
selected charts/tables/forms, and Embedding 748M Vision R2 for visual-page
retrieval. Their roles precede timeline reasoning. Runtime/artefact/device
qualification remains open; no document model is installed or supported by this
registration. Compare native/lexical baselines and measure downstream ingestion
loss before adding a component to the local system.
