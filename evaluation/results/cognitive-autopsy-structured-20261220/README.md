# Cognitive autopsy: matched structured generation

## Question and current status

The [previous model run](../cognitive-autopsy-neural-20261216/README.md)
returned five incomplete answers and failed nine other slots at the unchanged
pre-load memory gate. This fresh study asks whether an explicit output language
allows the same model and prompts to produce useful, checkable temporal answers.
The previous results and consumed source files remain unchanged.

Implementation is complete; hosted preparation and exact-plan review remain. No model calls have
been performed for this study. Completed local preparation concerns only the
runtime, tokenizer and reference-free token/policy preflight. The final native
bridge check will run in the prepare-only hosted phase; its latest local
attempt was terminated before completion. Current source
integration, hosted preparation, exact-plan review and observed execution are
separate states; a passing software check is not model qualification.

## Matched development design

| Item | Fixed design |
|---|---|
| Model | `Qwen/Qwen3.5-0.8B`, revision `2fc06364715b967f1860aea9cf38778875588b17` |
| Runtime | Existing hash-locked Torch 2.14.1+cpu / Transformers 5.23.0 environment |
| Inputs | Same complete D3-visible prompts and token sequences as the previous study |
| Material | 14 authored scenarios in one shared family; references previously visible |
| Free arm | Fresh unrestricted native greedy generation, delegated unchanged |
| Constrained arm | Native greedy generation restricted to five complete canonical answers, with finite-score and native-mask checks |
| Language | `before`, `after`, `same_reported_time`, `unknown`, `inconsistent`, always available for the one visible query |
| Denominators | 14 slots per neural arm, 28 planned model slots; one 14-scenario rules baseline |
| Order | Free arm then constrained arm; five sequential workers per arm, at most three cases each |
| Budgets | 120 seconds per worker, 2,048 input tokens, 192 output tokens, four CPU threads |
| Memory controls | 4 GiB available before loading; sampled 4.5 GiB process RSS ceiling |
| Repetition | One authorized attempt per frozen slot; no retry, output repair, tuning or selection |

All five canonical answers are tokenized and replayed before execution. The
language depends only on the query ID, not event evidence, reference labels or
symbolic conclusions. It includes an explicit `unknown` answer. Token scores
determine the native greedy selection. This is a finite canonical
multiple-choice generation task, not calibrated class probabilities.

Syntax validity is enforced by construction in the constrained arm. Evaluate
semantic correctness, answered coverage, overclaims and unknown preservation
separately. The existing symbolic checker can retain or withhold a candidate;
it does not substitute a rule answer or rescue failed output. All failed,
invalid and timed-out slots remain visible. A fixed block order and one run do
not establish between-run variability or remove host/resource confounding.

The 14 scenarios are not independent cases. There are no clinical data, held-out
references, model training, clinical claims, or target-device qualification in
this experiment. The hidden-outcome inputs remain identical; the visible
amendment changes its input. Output comparisons are meaningful only when both
relevant answers are admitted, with the full planned denominator still shown.

## Source reuse and additional evidence

The dated worker wraps the historical source-pinned native worker. It retains
the native loader, parameter/profile checks, early socket denial, time/memory
controls, strict parser, raw tokens and returned text. It adds a separately
identified decoding bridge to the public native `generate` call. Historical
task-harness identity is retained; the new decoding arm is bound separately.

The bridge uses the installed native `PrefixConstrainedLogitsProcessor` rather
than a new grammar dependency. Its v5.23 implementation has an all-allowed
negative-infinity fallback. The constrained arm therefore requires every
incoming score to be finite and verifies the actual native mask. The retained
step trace binds the prefix, available IDs, allowed scores, native greedy tie
rule and returned sequence. These extra checks belong to the constrained
treatment. The free arm records unchanged delegation and raw return identity.

The evaluator reuses the earlier model/profile/call/return replay, then requires
the new policy, case binding and decoding receipts. Case identity comes from
the native generation-started event, because two cases intentionally have
identical input tokens. Complete `GenerationConfig` identity alone cannot attest
to an injected logits processor; its installed source and invocation trace are
also checked. Receipts are source-bound observations, not tamper-resistant
hardware attestation or an independently measured probability calibration.

## Hosted preparation and execution

Use only the standard public Ubuntu CPU runner with read-only repository
permissions. Model/runtime downloads use public fixed identities and hash
verification. Workers deny new network sockets before native threads; memory
is sampled rather than hard-contained. No model weights or caches are uploaded.

The dated workflow has two phases:

1. The owned PR opening admits **preparation only**. Install the existing locked
   runtime, acquire the pinned public model, validate the reviewed token/policy
   preflight, and freeze both exact plans. This makes zero model calls.
2. Retrieve and independently review those plans. Commit the unchanged frozen
   bundle and a source-bound execution review, then transition the authorization
   from `prepare` to `execute`, identifying both exact plan fingerprints.
3. The next eligible PR event consumes the already frozen plans at their exact
   paths. It never prepares replacement plans. Runtime, source and artifact
   mismatches fail. Other updates, merge/push events and workflow reruns do not
   authorize another study invocation.

Fresh acquisition timestamps remain in their original receipts. The plan uses
a separate stable artifact-identity projection, so the second acquisition can
verify the same bytes without rewriting old observations. A different runner
path/runtime binary fails the frozen identity check; it is not silently rebound.

A bounded compressed JSON/text bundle is retained in the existing job log,
including raw execution evidence if evaluation fails. It contains no weights,
runtime cache or private content and uses no new artifact-storage service.
The bundle has a complete byte count and SHA256 for retrieval verification.

## HDC source status

The [20 December metadata refresh](setup/hdc-refresh.json) found unchanged HF
and origin revisions and no newly admitted HDC case-text/annotation snapshot.
The origin GitHub repository is currently private; only its metadata was read.
The prior synthetic-parser-fixture conflict remains documented. Existing ethics
approval stands; usable exact source data and annotations remain the dependency.

## Reproduction

The portable implementation is `tools/cognitive_autopsy_constraints.py` plus
the dated bridge. Normal repository tests require no model download. The
optional tokenizer preflight uses the preserved requirements lock and accepts
only the previously pinned public metadata/tokenizer artifacts. See
[runtime setup](setup/README.md) for acquisition and outage evidence.

The hosted plans are exact execution records. A future run needs a distinct
prospective identity and review; it must not overwrite, repair or rerun this
study as though it were the original observation.
