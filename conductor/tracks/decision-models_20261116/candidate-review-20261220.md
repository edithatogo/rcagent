# Decision-model candidate review — 20 December 2026

## Receipt scope and reuse decision

This primary-source review updates the [candidate queue](./trial-candidates-20261216.json)
and [neurosymbolic assessment](../../reconciliation/20261214-neurosymbolic-reuse.md)
without changing their frozen inputs, model revisions or execution receipts.
It inspected Hugging Face metadata, exact-revision cards/licences and the existing
shared experiments. It downloaded no weights and performed no inference.

Reuse the received [native request/replay consumer](./dm03-native-v1/README.md),
`models-lang-decisions` at `ae72bcc2c39e2ea91319af5b11e29d69547ec987`, the shared
Rust policy gate, Python source checks and existing lexical retrieval. The native
consumer already accounts for 16 planned cases; its received software is not
evidence of an executed model. Do not create a second generic model wrapper.

The current owner instruction authorises local compute and suitable free public
runners. The earlier three-candidate runner restriction remains historical
context; it does not require renewed permission for this authorised local work.
Actual checkpoint, executable, use-rights and device evidence still identify what
was tested. No candidate below is promoted to a task-qualified recommendation.

## Exact candidates

Hugging Face metadata and the linked files were read on 20 December 2026. Parameter
storage estimates use the reported count and datatype, in decimal GB/MB; they
exclude inference overhead. These are not resident-memory, speed or free-runner
measurements. All listed model repositories were reported public and ungated.

| Exact model and observed revision | Licence | Resource and compatibility finding | Disposition |
| --- | --- | --- | --- |
| [baselabs/mammoth-1](https://huggingface.co/baselabs/mammoth-1/blob/858aab610d4d124315ebf72d2f36c5e7341f758f/README.md), `858aab610d4d124315ebf72d2f36c5e7341f758f` | [MIT modifications and Apache-2.0 base](https://huggingface.co/baselabs/mammoth-1/blob/858aab610d4d124315ebf72d2f36c5e7341f758f/LICENSE) | 27,356,728,560 BF16 parameters, approximately 54.7 GB. Publisher requires CUDA, pinned OneJev and `serve.patch` for block-bidirectional attention; native noul/choice/score, 16,384-token trained limit. | Existing frozen identity unchanged. Generic Qwen chat serving is not equivalent; local resource fit unmeasured. |
| [baselabs/elephant-1](https://huggingface.co/baselabs/elephant-1/blob/2e80345f1e41b2c1eaff8ae2538c0ac657210c44/README.md), `2e80345f1e41b2c1eaff8ae2538c0ac657210c44` | [MIT modifications and Apache-2.0 base](https://huggingface.co/baselabs/elephant-1/blob/2e80345f1e41b2c1eaff8ae2538c0ac657210c44/LICENSE) | 9,409,813,744 BF16 parameters, approximately 18.8 GB. Same publisher CUDA/OneJev/patch and decision interfaces. | Existing frozen identity unchanged; smaller large-model comparator, not a measured CPU-compatible route. |
| [nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/blob/cb83b363e8cbef0b2345a5f656eee0c5fc820146/README.md), current `cb83b363e8cbef0b2345a5f656eee0c5fc820146` | [OpenMDW-1.1](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/blob/cb83b363e8cbef0b2345a5f656eee0c5fc820146/LICENSE) | 8,489,553,920 BF16 parameters, approximately 17 GB plus overhead. Card specifies Ampere-or-newer CUDA, Transformers 5.23.0+ and custom decision code. Accuracy/throughput attention layouts are separate conditions. | Frozen trial retains `23d5cfcfa6df559b92b1d4be81c7d980055f829e`. Subsequent history lists explainability/bias document edits; do not silently rebind its source identity. |
| [LiquidAI/d1-2B-GGUF](https://huggingface.co/LiquidAI/d1-2B-GGUF/blob/929bede74eacc1f46df9785207e979717818c639/README.md), `929bede74eacc1f46df9785207e979717818c639` | [LFM Open Licence 1.0](https://huggingface.co/LiquidAI/d1-2B-GGUF/blob/929bede74eacc1f46df9785207e979717818c639/LICENSE); commercial-use limitation at USD10m annual revenue, with a defined non-profit research exemption | Official Q8_0 [file](https://huggingface.co/LiquidAI/d1-2B-GGUF/blob/929bede74eacc1f46df9785207e979717818c639/d1-2B-Q8_0.gguf): 1,846,242,048 bytes. Card documents CPU/GPU llama.cpp b13377+, native noul/choice/multiple-choice/score, number-range estimates and boxes. Text/date/number extraction without a range remains unsupported. | Small native System One qualification candidate. Pin an exact runtime and establish licence fit; do not transfer current capabilities to an older tuple. |
| [katanemo/Arch-Router-1.5B](https://huggingface.co/katanemo/Arch-Router-1.5B/blob/5b156890a91b1035a86f82faf1a651debf309009/README.md), `5b156890a91b1035a86f82faf1a651debf309009` | [Katanemo Community Licence](https://huggingface.co/katanemo/Arch-Router-1.5B/blob/5b156890a91b1035a86f82faf1a651debf309009/LICENSE); separate commercial licence and redistribution attribution specified | 1,543,714,304 F16 parameters, approximately 3.1 GB. Qwen2 causal generation of route output. | Conditional research comparator. Generated labels do not establish native calibrated probability vectors; operational licence fit unresolved. |
| [fastino/gliner2.5-small-v1](https://huggingface.co/fastino/gliner2.5-small-v1/blob/b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b/README.md), `b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b` | Apache-2.0 declared by card/metadata; no separate LICENSE in the inspected root listing | 73,881,879 F32 parameters; weight file 295,567,700 bytes. CPU/GPU through `gliner2` AutoExtractor boundary architecture; classification, entity, record and relation heads. | Small typed-extraction/classification challenger if that gap justifies selecting this runtime. Check character-to-byte offsets; ordinary `max_len` truncates and must be guarded. |
| [fastino/GLiNER2.5-Decide](https://huggingface.co/fastino/GLiNER2.5-Decide/blob/9d1bfb848cd16d93ee56ccbc59cd92bf0f284d90/README.md), `9d1bfb848cd16d93ee56ccbc59cd92bf0f284d90` | Apache-2.0 declared by card/metadata | 486,444,053 F32 parameters, approximately 1.95 GB. CPU/GPU `gliner2` operational classifier. Ordinal labels train as classes. | Classification comparator; no open-ended reasoning, explanation or continuous-risk claim. |
| [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/blob/233902d25c440f23af6f7d6e94d2946bac0bee0a/README.md), `233902d25c440f23af6f7d6e94d2946bac0bee0a` | Apache-2.0 declared by card/metadata | 22,714,113 parameters including an integer buffer, approximately 90.9 MB parameter storage. Transformers sequence-classification or Sentence Transformers CrossEncoder over query/document pairs. | Consider only after a lexical-retrieval gap is measured. Ranking logits are not calibrated support probabilities; reranking cannot recover a missing true candidate. |

No extra runtime is admitted by this table. The d1 path offers native decision
semantics; GLiNER small offers more direct extraction. Select one against the
actual next task. Preserve unsupported primitives instead of emulating them
through an unrelated interface. Calibration, licence applicability, weights/code
hashes, memory overhead, latency and target-device compatibility remain unmeasured
by this review.

## Formal inference and preserved negative results

Current upstream heads still match the inspected revisions: Lemmalog
[`9cc2cf1bc050ddd67cc1c6b644953377b0b9ef9d`](https://github.com/JordyZomer/lemmalog/commit/9cc2cf1bc050ddd67cc1c6b644953377b0b9ef9d)
and Kolibrie
[`3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902`](https://github.com/StreamIntelligenceLab/Kolibrie/commit/3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902).
Reuse the central executed evidence rather than repeating unchanged experiments:

| Existing exact-revision evidence | Result | Consequence |
| --- | --- | --- |
| [Lemmalog incremental conformance](https://github.com/edithatogo/repository-standards/blob/63bc3cb879fedd23a1f924a5b80913bf791d4702/experiments/lemmalog-conformance/README.md), 0.2.0/MIT, default features disabled, Rust 1.100.1 | 8 passed / 4 failed: Boolean retraction worked on the fixtures; descendant source receipts retained withdrawn/replaced sources or missed added support. | Do not make this profile the source-receipt or invalidation authority. |
| [Lemmalog fresh-rebuild conformance](https://github.com/edithatogo/repository-standards/blob/63bc3cb879fedd23a1f924a5b80913bf791d4702/experiments/lemmalog-recompute-conformance/README.md), same exact upstream revision | 2 passed / 2 failed: overlapping and recursive derivations omitted contributing sources even after full invalidation. | Full recomputation is not an established general workaround for this engine's provenance defect. |
| [Kolibrie core manifest](https://github.com/StreamIntelligenceLab/Kolibrie/blob/3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902/kolibrie/Cargo.toml) and [workspace manifest](https://github.com/StreamIntelligenceLab/Kolibrie/blob/3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902/Cargo.toml) | 0.3.4, MPL-2.0, Rust 1.85 minimum; core defaults empty, optional ML includes PyO3. Existing inspection found the cross-window SPARQL 1.2 RL proof/DRed combination unsupported. | No demonstrated RDF/stream-window gap here warrants adoption. No local build or conformance claim. |

Keep graphlib, explicit positive/refuting assertions and the existing source/time
validators. Formal requirements are: unknown when neither side is established;
conflict when both are established; full source/version/view/rule derivation
bindings; and removal or recomputation of affected conclusions after withdrawal.
Test independent supports, removal of the last support, source replacement, late
evidence and decision-time isolation. A consistent proof over encoded premises
does not prove textual support, causation or source truth. Track 12 retains the
clinical semantic-support experiments; Track 17 owns these generic contracts.

## Local observation, separate from candidate admission

A read-only check of this turn's active Python interpreter found no `torch`,
`transformers`, `gliner2` or `sentence_transformers`. PATH contained no
`llama-server`, `ollama` or `nvidia-smi`; the selected scratch workspace contained
no `.gguf` or `.safetensors` files. This bounded inventory does not describe the
owner's Mac or prove that no GPU exists. No model assets or runtimes were installed
by this review. Absence is a preparation observation, not a new approval gate or
evidence that any candidate has failed inference. Runtime/device qualification
must record the environment actually used.

Prepared by the candidate-research agent. This contribution must be disclosed if
the same agent later participates in the mandatory evidence-integrity panel; it
does not count as an independent review of its own source assessment.
