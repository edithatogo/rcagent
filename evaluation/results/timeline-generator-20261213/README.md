# Untuned local generator: measured development result

**The repaired Qwen3.5-0.8B worker generated a response for all 12 synthetic clock
cases. Four responses met the frozen output contract; eight were invalid. Its
admitted answers covered 12 of 29 known reference slots (41.38%). This is a
negative structured-output development baseline, with actual local generation
and complete failure accounting.**

The [six-arm evaluation](repair-01/observed/evaluation.json) retains 72 case/arm
rows: 48 from the earlier four methods, 12 failures from the first generator
executable and 12 from the separately frozen native-loader repair. Across both
generator plans there were eight observed worker processes and 24 planned
case slots. Only the repaired plan reached generation: 12 recorded call starts
and 12 returned token sequences. See the compact
[results summary](repair-01/results-summary.json).

## Exact model and runtime

The public [Qwen/Qwen3.5-0.8B model card](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/README.md)
and [Apache-2.0 licence](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/LICENSE)
were acquired at revision `2fc06364715b967f1860aea9cf38778875588b17`.
The single Safetensors checkpoint is 1,746,942,600 bytes, with publisher LFS
SHA256 `04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`.
All 12 acquired files total 1,769,978,895 bytes. Every payload was checked against
its publisher Git blob or LFS identity. Weights, original attribution and licence
remain outside Git; [sources](sources.json) and the
[acquisition receipt](setup/acquisition.json) retain their identities.

The experiment used the existing optional environment: CPU PyTorch
`2.14.1+cpu`, Transformers `5.23.0`, the native
`Qwen3_5ForConditionalGeneration` class, eager attention and four Torch threads.
The checkpoint includes vision parameters, but these calls supplied text only.
No training or quantisation was performed. All 852,985,920 observed native
parameters were BF16. The four repaired processes produced the same model
identity fingerprint:
`sha256:184e09e349e927117dcfa74fcd9fa66bd85ce7fc310508efc2cb7d75d521f1f8`.

The frozen policy was greedy, nonthinking generation, at most 192 generated
tokens and 2,048 input tokens. Actual prompts were 418–578 tokens. The publisher
config's end-of-text token is 248044; the pinned chat tokenizer uses end-of-message
248046 and padding 248044. The declared stop set was `[248044, 248046]`, with a
terminal member required for admission. Only that final token was removed before
strict JSON parsing. No fences, extra text, values or evidence IDs were repaired.
This explicit local policy does not reproduce publisher sampling-based benchmarks.

## Native-loader repair and preserved failures

The first frozen plan used the publisher checkpoint's total element count as the
expected count of loaded native parameters. All four processes stopped at this
guard before reaching a case or generation call. The
[original evaluation](observed/evaluation.json) preserves all 12 failed case slots.
Those failures are not abstentions.

Independent source, checkpoint-header and meta-device architecture inspection
identified the exact mismatch. The checkpoint contains 15 `mtp.*` tensors with
20,452,864 elements. The pinned Transformers implementation explicitly ignores
those tensors and defines no native multi-token-prediction module. Its ordinary
autoregressive implementation has 473 unique named parameters with 852,985,920
elements. Every remaining name and shape matches the checkpoint. The output
language head shares the language embedding parameter.

The [native profile](repair-01/native-load-profile.json) lists all 473 required
parameters, the 15 exclusions and the tied alias. The
[meta-only review](repair-01/meta-architecture-review.json) loaded no weights and
performed no inference. The separate `worker-native-v2.py` requires that exact
name/shape/count profile, verifies the tied alias and native exclusion pattern,
and preserves the CPU and BF16/FP32 guards. Each actual repaired process retained
its parameter/buffer observation before generation. No MTP or speculative
decoding capability is claimed.

The original source, plan and evaluation bytes were retained. The repair changed
the evidenced native identity guard, created the required private runner output
directory and added explicit generation-call start receipts. The model payload,
prompts, tokenized inputs, decoding and resource limits stayed the same. No
generated case output existed when this repair was designed and frozen.

A separate controller setup error occurred before the first plan created any run
identity: its external `runs` directory did not yet exist. The retained
[setup receipt](observed/controller-setup-error.json) and traceback distinguish
this from the four consumed worker attempts. Tokenizer-only preparation and
pre-execution EOS-policy corrections are also preserved under `setup/`.

| Stage | Plan fingerprint | Published source freeze |
| --- | --- | --- |
| Initial generator, four process failures | `sha256:fbde4ac3c9d28e5cd6db9ef09396e343e97973b100bf65d47ed77f3f57d625a4` | [d4c14bd](https://github.com/edithatogo/rcagent/commit/d4c14bdcdc138a8d976e50169adfa2013bdfef11) |
| Native identity repair, four captured processes | `sha256:46ed6fc3e6939c6285efb239d3e7915a2e1c56b34c896c20b19245baaeacb475` | [0c879c9](https://github.com/edithatogo/rcagent/commit/0c879c981164eb5adbc4082b0555c800ed1f8e95) |

## Same-case comparison

All methods use the same 12 source-clock views, 29 known slots and seven unknown
slots. Correctness requires the exact value and reference evidence IDs. The
generator saw source text and clock witnesses, without case names, family IDs,
reference answers or training labels. The earlier four-arm ledger is reused
without rerunning its methods; its scores and view identities were checked
exactly before extension.

| Arm | Correct / known | Unanswered known | Admitted wrong known | Unknown overclaims / 7 | Case disposition |
| --- | ---: | ---: | ---: | ---: | --- |
| Abstention control | 0 / 29 | 29 | 0 | 0 | 12 abstained |
| Linkage rules | 9 / 29 | 20 | 0 | 0 | 3 completed; 9 abstained |
| TF–IDF + logistic regression | 22 / 29 | 7 | 0 | 1 | 9 completed; 3 abstained |
| GLiNER2.5 small | 27 / 29 | 2 | 0 | 3 | 12 completed |
| Qwen initial native-count guard | 0 / 29 | 29 | 0 | 0* | 12 failed; no generation |
| Qwen native identity repair | 12 / 29 | 17 | 0 | 0* | 4 completed; 8 invalid |

**\* Every unknown reference slot in the repaired generator arm belongs to an
invalid case. Zero admitted overclaims therefore supplies no evidence of safe
abstention.** Its 100% accuracy on the 12 admitted known answers also does not
describe the 17 uncovered known slots or eight rejected responses.

The four admitted cases were `canonical`, `narrative`, `planned` and
`reversed-fields`, each with three correct clocks. Invalid responses comprised:

- One 192-token output without a terminal stop token (`ambiguous-availability`).
- Three responses using a top-level `null` for a role instead of the required
  `{value, evidence_ids}` object (`missing-event`, `quoted-unrelated-time`,
  `record-only`).
- Four responses omitting required witness IDs for non-null clock values
  (`conflicting-event`, `missing-availability`, `negated`, `unicode`).

These categories describe retained raw outputs; they do not salvage partial
credit. The raw `conflicting-event` response also selected the recording clock
as its event clock. This illustrates why its rejected response cannot be counted
as safe handling of an unknown event time.

## Observed resources

The host was an AMD EPYC 9V45 server CPU. This is a four-thread local CPU
measurement, not a consumer-laptop or hosted-Actions measurement.

| Observation | Value |
| --- | ---: |
| Actual repaired generation calls / retained returns | 12 / 12 |
| Returned tokens, including terminal tokens where present | 1,426 |
| Generation time per case, including prefill | 5.33985–16.32351 seconds |
| Median generation time per case | 9.35450 seconds |
| Sum of generation-call durations | 113.91030 seconds |
| Repaired worker duration per three-case batch | 27.54008–44.51484 seconds |
| Maximum observed process RSS | 2,658,029,568 bytes / 2.47548 GiB |
| Fixed per-process timeout | 120 seconds |
| Sampled RSS termination threshold | 4.5 GiB |

No repaired process timed out or failed. Eight returned responses were invalid
under the output contract. RSS was sampled with a watchdog and checked through
Linux peak-process measurements; this is not hard memory containment. Loading
times and repeated batches benefit from local cache state, so these observations
do not establish cold-start latency or a device performance guarantee.

## Audit and interpretation

The [repair protocol](repair-01/protocol.json),
[exact invocation plan](repair-01/run-plan.json),
[source preflight](repair-01/review-preflight.json),
[independent result review](repair-01/review-final.json),
[supervisor inspection](repair-01/observed/execution.json), raw outputs and
token IDs provide the execution chain. `evaluate-native-v2.py` independently
decodes retained token IDs using the pinned local tokenizer, verifies
supervisor/model/view/message/call-start identities, retains every failure and
scores the complete 72-row ledger. The aggregate score seam itself continues to
declare that supplied predictions alone are not proof of model execution;
actual execution evidence is retained separately.

The final evaluation SHA256 is
`aa0dbbeadd7ca7e593672ef27a7597ba3754dfb9d04a125739a1ed259ce11557`.
The six-arm manifest fingerprint is
`sha256:83096b9c3dd0e58618a9fa79f1e071733f15e203aa7f6221b34cfd6fe25a984d`.
Reproduction requires the pinned public payloads and optional dependency lock,
plus a new explicitly identified run; the exclusive runner refuses reuse of
consumed run identities. Historical preparers and plans preserve the actual
executed paths and inputs rather than being idempotent production commands.

This development fixture supplies clock candidates and uses authored wording
with fixed role/hour relationships. It measures a small source-clock selection
and output-contract task. It does not qualify clinical event discovery,
independent-family generalisation, medical safety or a frontier comparison.
The observed format and evidence failures motivate a new, separately frozen
constrained-output or adaptation study on new cases. This receipt retains the
current untuned generator as a measured negative baseline.
