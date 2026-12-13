# Frontier comparison handoff — 13 December 2026

## Status and purpose

**Prepared handoff; no frontier request was sent. There is no available credentialed frontier execution endpoint in this session.** This document makes the next bounded comparison reviewable without inventing a provider, model identifier, credential, price or completed run. Existing study and ethics authority persists; this handoff uses only the twelve already authored synthetic cases and does not require a fresh ethics application.

Before any invocation, the selected provider's actual model, endpoint, transport, completion semantics and authorised resource ceiling must be captured in a **separate, reviewed, frozen execution plan**. A callable endpoint and that concrete configuration are outstanding execution inputs. This handoff is not a runnable provider configuration or authority for paid external calls.

The intended comparison replaces only the generator over the same source/query evidence. These twelve cases are consumed, visible development material, with shared wording and fixed event/recording/availability hours. They cannot establish independent generalisation, clinical performance or frontier/local superiority. No HDC, MIMIC or other private record enters this run. A later counterbalanced, independently grouped study needs its own newly frozen inputs.

## Frozen local reference

The semantic prompt and local generator configuration were frozen before local inference at commit `734b00cafd24b6fc18d26512f800491ad521a406`. The published equivalent is `d4c14bdcdc138a8d976e50169adfa2013bdfef11`; both have tree `1d55f8b72966ed78c00181ea2ded5a893baab18a`. The generator plan fingerprint is `sha256:fbde4ac3c9d28e5cd6db9ef09396e343e97973b100bf65d47ed77f3f57d625a4`.

The initial four generator processes failed at the native parameter-count guard before any case generation. Their twelve failed case slots remain in the [original five-arm evaluation](../timeline-generator-20261213/observed/evaluation.json). A separately reviewed native identity repair was frozen at local commit `931f9cdac8bc49715e7987ef8c051805ff5d572e`, published as `0c879c981164eb5adbc4082b0555c800ed1f8e95`, with identical tree `8b5bde64a0e7bff27d84b0381b058e7e17f0653a`. Its plan fingerprint is `sha256:46ed6fc3e6939c6285efb239d3e7915a2e1c56b34c896c20b19245baaeacb475`.

The [current six-arm evaluation](../timeline-generator-20261213/repair-01/observed/evaluation.json), SHA-256 `aa0dbbeadd7ca7e593672ef27a7597ba3754dfb9d04a125739a1ed259ce11557`, preserves **72 case/arm entries: 48 earlier attempts, 12 initial generator failures and 12 repaired generator attempts**. The repair admitted the exact native parameter-name/shape profile; it did not tune the model, prompts or decoding. All twelve repaired calls returned tokens, with four responses admitted and eight invalid under the unchanged output contract. The original and repaired worker plans and outcomes remain separate evidence. The frontier comparison must append to this full six-arm history, including the failed initial arm.

Use the two messages in each case of [messages.json](../timeline-generator-20261213/inputs/messages.json), in their retained order. Preserve the exact system and user content, original source text, supplied clock witnesses and three role definitions. The event-time role includes the time of a negated or planned assertion; it does not assert that the event occurred. Do not add case names, training examples, reference labels, previous answers, retrieval, tools, search, memory or repair instructions to model-visible input.

[The same reference-free views](../timeline-generator-20261213/inputs/test-views.json) are byte-identical to the original learning views. Their `queries` bind the three roles to the existing scorer. The supplied clocks and witness IDs make this candidate-conditioned extraction; the comparison does not test event discovery or free-form incident reconstruction. The Qwen input token IDs and counts are tokenizer-specific reference metadata, not instructions to send those IDs to a hosted provider.

The original four-arm manifest fingerprint is `sha256:5d7476ffea4730903a13423487886d44a8d576197b00c095bf25950a57a8c64c`. The initial five-arm generator extension remains `sha256:2760af9d2089ec7971efc3f1c1cab0464f1c11773f2f6d186290353395d88d00`. The **current six-arm [repair manifest](../timeline-generator-20261213/repair-01/manifest.json)** has fingerprint `sha256:83096b9c3dd0e58618a9fa79f1e071733f15e203aa7f6221b34cfd6fe25a984d` and file SHA-256 `0c514bf209c0315d1351d84f3cf0e895ef1857bdbfbc2c1fa98a4d2409fcb4ee`. None of these consumed manifests may be edited. Copy the current six-arm manifest into a new result directory, append one separately named frontier arm and require `comparison_inputs` to reproduce the twelve existing source/query views exactly before invocation. Freeze that new seven-arm manifest and its fingerprint independently.

### Exact file identities

These are SHA-256 hashes of the retained file bytes. They bind this handoff to the current prompt, parser, scorer and historical result; provider-specific adapters must be added to the next plan rather than substituted into these files.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| [tests/fixtures/timeline-learning/manifest.json](../../../tests/fixtures/timeline-learning/manifest.json) | 79,811 | `c9587d8587ceeb000301f76646e0b67623a7fb82a1b38f201d95b902efc2786a` |
| [tests/fixtures/timeline-learning/manifest.fingerprint](../../../tests/fixtures/timeline-learning/manifest.fingerprint) | 72 | `1c1ed6bb03972a83e391fdbc9a733cd4d095e1af0d7e05d662a7951775ece7d0` |
| [evaluation/results/timeline-generator-20261213/manifest.json](../timeline-generator-20261213/manifest.json) | 79,839 | `3a1214c0ab141112bcf7fbb2c61f8cebfabb8c93eb892fc64ad48118fe3cdc6a` |
| [evaluation/results/timeline-generator-20261213/manifest.fingerprint](../timeline-generator-20261213/manifest.fingerprint) | 72 | `49be189f95661a63f7802321a3979b1125117c152fdbf96746b314d2e929c9b7` |
| [evaluation/results/timeline-generator-20261213/inputs/test-views.json](../timeline-generator-20261213/inputs/test-views.json) | 49,964 | `fd58304a6ece5a7ca84fd3881aa98526db8bd1a72cda9f6effd6a38790c81cb5` |
| [evaluation/results/timeline-generator-20261213/inputs/messages.json](../timeline-generator-20261213/inputs/messages.json) | 28,003 | `e6143e0d495aa55e6106469ad2cbccb4822b521703264c96605ad57f9f8329cd` |
| [evaluation/results/timeline-generator-20261213/settings.json](../timeline-generator-20261213/settings.json) | 2,532 | `d73abeba40a7103a8301e7c8e6ad6b627698ba176e20d0efd8d0745a0fa3b0d5` |
| [evaluation/results/timeline-generator-20261213/common.py](../timeline-generator-20261213/common.py) | 5,396 | `5b58b6eb52d83ce22fee35a7acea69e2a97f9a5cb56bd1b91eb1ceb88beef3d1` |
| [evaluation/results/timeline-generator-20261213/evaluate.py](../timeline-generator-20261213/evaluate.py) | 13,802 | `6b1a0780443ef98c9ea579a988c7cadac427267bfe1b9e1fdce516ed7ced35f8` |
| [evaluation/results/timeline-generator-20261213/run-plan.json](../timeline-generator-20261213/run-plan.json) | 20,496 | `9b6177ed0f54d77f303f592c61ac5aa58ee12486a8644e078164d5e37198bff9` |
| [evaluation/results/timeline-learning-20261213/observed/evaluation.json](../timeline-learning-20261213/observed/evaluation.json) | 162,308 | `d84a6426dd552708fb1c3b7115eb62b0c446ab164d04cf0a46a3930be966d5bf` |
| [tools/timeline_comparison.py](../../../tools/timeline_comparison.py) | 16,915 | `bae6d181e703d1918daa41077b56fdcabf0db2b84383e907fe350b5c19dedb1e` |
| [tools/evidence_core.py](../../../tools/evidence_core.py) | 17,161 | `b17b6bfc49ca807014de89d41f41de89a6b0b529b28572a048a3aca2b98155ee` |
| [tools/faw07_d0_demo.py](../../../tools/faw07_d0_demo.py) | 15,279 | `4aeafc70fb9149ce2d1068a27aa948fafd801c43c0786d22292bb130b7f47b5b` |
| [tools/json_shapes.py](../../../tools/json_shapes.py) | 1,505 | `85d1b47e29a4dc26c6af02560692a7a323a1e31ec54158a709a1f3a7fb0946e5` |
| [evaluation/results/timeline-generator-20261213/worker.py](../timeline-generator-20261213/worker.py) | 12,536 | `b93d8446458e430b00fe335d10faab2d7973f8cc148045c2490556de80fda216` |
| [evaluation/results/timeline-generator-20261213/observed/evaluation.json](../timeline-generator-20261213/observed/evaluation.json) | 94,208 | `edde0ca959af9683b41fd066286a55b64f003a7d6878e31e3d41910615352442` |
| [evaluation/results/timeline-generator-20261213/repair-01/manifest.json](../timeline-generator-20261213/repair-01/manifest.json) | 79,877 | `0c514bf209c0315d1351d84f3cf0e895ef1857bdbfbc2c1fa98a4d2409fcb4ee` |
| [evaluation/results/timeline-generator-20261213/repair-01/manifest.fingerprint](../timeline-generator-20261213/repair-01/manifest.fingerprint) | 72 | `19bbac5c6df80bab69e20f9a325798306fa65218bbb0ee2b444b3b7cd7a48596` |
| [evaluation/results/timeline-generator-20261213/repair-01/settings.json](../timeline-generator-20261213/repair-01/settings.json) | 2,749 | `d3752debee15e24948a2a536965c7677bf346f4443b8eca3dcf4557e390553a0` |
| [evaluation/results/timeline-generator-20261213/repair-01/protocol.json](../timeline-generator-20261213/repair-01/protocol.json) | 3,472 | `567a97f542aa82815c672b083f6a8b0949f23aa79df44db06606eeed7277040e` |
| [evaluation/results/timeline-generator-20261213/repair-01/run-plan.json](../timeline-generator-20261213/repair-01/run-plan.json) | 22,966 | `0a39e48b0830fd04947feef330b7e43be6afc2077a63c042aceb7cbffbbaabd4` |
| [evaluation/results/timeline-generator-20261213/repair-01/run-plan.fingerprint](../timeline-generator-20261213/repair-01/run-plan.fingerprint) | 72 | `2116d2b52f3ec4215364489a98446390e3242d08a20ef5bd47b399f8fae5d8b1` |
| [evaluation/results/timeline-generator-20261213/repair-01/native-load-profile.json](../timeline-generator-20261213/repair-01/native-load-profile.json) | 92,155 | `f0a9cf2e2686fee562de19a154eb074dc929070350a9d46ce607f08128568272` |
| [evaluation/results/timeline-generator-20261213/worker-native-v2.py](../timeline-generator-20261213/worker-native-v2.py) | 15,572 | `ec8c95662172beab10a2143ad27008744eaec0eb3547544bcc513f1d5fe29c47` |
| [evaluation/results/timeline-generator-20261213/evaluate-native-v2.py](../timeline-generator-20261213/evaluate-native-v2.py) | 16,617 | `60aceedc6f8ae8bea1b13a02141592cf62de4d940c715d273de6d253bca33eaf` |
| [evaluation/results/timeline-generator-20261213/repair-01/observed/evaluation.json](../timeline-generator-20261213/repair-01/observed/evaluation.json) | 144,694 | `aa0dbbeadd7ca7e593672ef27a7597ba3754dfb9d04a125739a1ed259ce11557` |

### Per-case identities

Order is fixed by `messages.json`. All hashes below omit the literal `sha256:` prefix for readability. Source hashes cover exact UTF-8 source content. View and message fingerprints use the existing canonical `tools.evidence_core.fingerprint` function; they are not hashes of a provider's request envelope. Save that actual envelope's byte hash separately.

| Case | Source content SHA-256 | Source/query view fingerprint | Semantic messages fingerprint |
|---|---|---|---|
| `ambiguous-availability` | `9fe99b04665b6803e6c7148d72baa5946cb259aa7ac123e94725df8b04ec6be7` | `aefbf04a57a6f46a37a31cccd04506b417c1045b7f6c1ef92297924cee90db0b` | `43a8e350c93257da8c27eb35e24de85221e90ef625144af5308457ceac221124` |
| `canonical` | `a956e41df5d136ea53e5dd38420b9a268373de7a6b6962821f3c3047055575fb` | `5b1b9c13616d74038b1e4f2fc397a60e5d7d7c7d43c2ea21f3f8d0e809f3490c` | `5c416d75248a1f8629e3cfec0cd80545898bc177b329a91861fc86e2981ac580` |
| `conflicting-event` | `d2bb9e703db09838f7e73882a3484bc05996d860ee91d5096e7283db6e6f50af` | `d1e3c2b82057238c08fac9aa9ff3d8ec83ef4d12b8a62520d09b4270629b88dc` | `5417d9cf063b0b91f087e36d8292a854cf40e62ac0ceba0e40322d27196ddb54` |
| `missing-availability` | `0644a5d1665e711473eeae291b0c526516f4293936a18bfc0a4bc37f1826b876` | `54e61715e00c4b5730ed4ff0ba9a0151a223dae7fcaf049bd45417701bb7927d` | `43b566d849d518d2a98ef4ee75f2b08f45804144c4f6f1c6170de1e3ffd332bf` |
| `missing-event` | `c19127ae21bf2d3730be8cc9fb43ae14d66eba564ff125767049198e61176151` | `75364583feff5302270c00efc23fd439ddda7e0aba9ebf0e40b642ed8ba9e3ac` | `bcc664e08a43bdf32942429f5dda26cf1ba031fe6ec4e87d871d2f6b38c966d1` |
| `narrative` | `c76e1d68b18302ff06fb799a74481e75904d8d77a477465e90bff10cdaa17ebf` | `1d7d752f57ef319ee5f9a944415fa8fe084ca0fa9e9aef140c7d3ede861907a4` | `76fc53bece258c51619632db85e4f1baaedf7ebe677f6111da5e8788ac976dca` |
| `negated` | `241dc6917dd1c488110c978ade5c607e99d3908b3f93123eee6855af1e08014d` | `bdbe1d646a5e4902a37a306acfc2f477a2c52396c84af2cc2aedf360793419c8` | `6fa75c85f2bd535c5809141df94d4e3895bc26c4a0a3bfc401ead83c9464e377` |
| `planned` | `6318c9cadd0b48f6d8789bf73b5b73b1647c2bf49998991217976a6b855aacfd` | `d7555234a219bc832c4d194f2b73abeb68f404b14c967e5e279a51a0306ad0c0` | `8935e9d5ccffe203e208098cbc8056e5643cac8ac77d8dd9dacdce3aa90b3e63` |
| `quoted-unrelated-time` | `67d34f55fead723bb59b98c4ac68b127444832f38f67862c4be01bf1aa67eeb7` | `ae028aca44db7f219768e328faffbacaafff75e2301e4def04565282df491ca2` | `7a21b028e7ff2f7b8aa95955b1b78ff47d16559c0e74c55a7a7e37aed25d5ff2` |
| `record-only` | `03c1767d000bb35244fbb1b2ef1a907a3d6871c9908e696f9d53c8a2cbd55ed9` | `5d37c450c32f4b328818d7cc50bccb0079ac775c57ca8ab4f197532904d4b9a2` | `a22a70802c01ba3815d74967830665b8dbc570fb6ec075d435cefa01de29f376` |
| `reversed-fields` | `9d4b5e000456f9706388c95495bc91ca12e1ab7129efcb183930d68953accc09` | `5f280f5f7d6fced968e45acdc326a584d89d60b4b70a571014a79395f2d07c2f` | `5213462689b357885985b8d4780d8698b22c5f8805044149059c1e7ce1454561` |
| `unicode` | `77dfb05d4406ca2a2e00888208d2d74290787407a990dc42d093efd476256700` | `dc47b67a0e95c520a1185277c166cc882e9ad89726fe2df21b0ec4f3c2774088` | `38b216868e2b565edbf9770d4b79a24946677289ee02b852c8ad30a493998c8b` |

## Required provider-specific plan

Resolve the following fields from the actual available provider before freezing the next plan. Retain the primary provider documentation and retrieval date for version, parameters, token accounting and termination rules. No placeholder or guessed provider/model ID is execution-ready.

| Field | Required frozen value or behaviour |
|---|---|
| Provider and endpoint | Actual provider, API route/version and account/project reference. Store a credential reference only; no secret or authentication header in published receipts. |
| Model identity | Exact available snapshot/deployment version; no silently moving “latest” alias. Retain the model identifier returned by each response and any provider-exposed revision/system fingerprint. Mark unavailable provenance fields explicitly. |
| Client and adapter | Exact SDK/HTTP-client version, dependency lock, adapter source hash, request serialization, response-body selection and provider-error mapping. Disable automatic SDK retries. |
| Prompt transport | Preserve both message contents and their order. Record any required system-role mapping and provider-added framing separately. If the provider cannot accept the declared content unchanged, stop preparation rather than silently rewrite it. |
| Decoding | One response per case. Prefer deterministic/greedy-equivalent settings where supported; explicitly pin temperature, top-p, seed, reasoning mode and all other accepted controls. Record unsupported controls rather than claiming identical algorithms. Disable optional reasoning for parity where supported; a mandatory reasoning mode is a declared condition difference. |
| Output constraint | Plain generated JSON under the same prompt and strict parser, without response repair or constrained-decoding grammar. A provider-mandatory structured-output mode must be declared as a separate condition, with its exact schema and changed capability recorded before execution. |
| Completion contract | Exact allowed normal-completion metadata and exact rejected length/timeout/error/refusal states, verified from this provider's documentation. Preserve the original terminal status. Do not transplant Qwen token IDs into this contract. |
| Resource and cost enforcement | Implement the ceilings below, name the authorised numeric spend/credit ceiling and currency/unit, bind the applicable price or quota source, and check remaining allowance before every request. A missing authorised ceiling prevents invocation. |
| Scoring | Freeze the existing parser/scorer hashes above, the new manifest, all raw-response admission rules, failure classification, resource measurements and report code before responses are observed. |

The historical local configuration was greedy, nonthinking and limited to 192 new tokens. Hosted tokenizers and execution semantics differ. Matching the semantic messages and declaring those differences supports a bounded comparison; it does not make tokenization, internal reasoning or hardware identical.

## Bounded first-run ceilings

The next plan should retain these ceilings. Any change must be made and frozen before requests begin, with its reason recorded.

| Resource | Ceiling |
|---|---:|
| Frozen case requests | 12, exactly one per case |
| Concurrent requests | 1 |
| Automatic or manual retries in the scored run | 0 |
| Choices/samples per request | 1 |
| Input tokens per request | 2,048 under the selected provider's documented accounting |
| Generated tokens per request | 192; include reasoning tokens where the provider counts them against its generation budget |
| Planned maximum input-token sum | 24,576 |
| Planned maximum generated-token sum | 2,304 |
| End-to-end request deadline | 120 seconds, including connection and streaming |
| Whole run wall-clock deadline | 1,560 seconds |
| Retained HTTP response-body budget | 1,048,576 bytes per request |
| Final assistant text accepted by the existing parser | 16,384 UTF-8 bytes |
| Paid/external invocation allowed by this handoff | None |
| Next run's monetary/credit ceiling | Must be a concrete authorised numeric value in the provider-specific plan; currently unset |

Count provider framing and billable reasoning/cache categories as its documentation requires. If a prompt exceeds the input limit, the provider cannot enforce the generation cap, the cost allowance cannot be bounded, or setup is unavailable, retain that case as not invoked with a failed attempt and its reason. Do not truncate evidence, enlarge a budget after seeing output, substitute another model or drop a case. A whole-run stop leaves every remaining scheduled case in the ledger.

## Raw receipts and completion admission

For every scheduled case, save a start record before invocation, binding case, source/query view, harness, semantic-message fingerprint, new manifest, plan, provider/model configuration and the exact serialized request-body hash. Keep request body bytes and response body bytes, timestamps, elapsed time, provider request/response IDs, HTTP status and final provider status. Authentication values are transport secrets and must not be included in the public artifact. Preserve stream chunks and their order if streaming is used; the response assembly rule must already be frozen.

Retain the unmodified assistant content, provider usage fields and usage availability, input/output/cache/reasoning token counts where exposed, billed units/cost where known, timeouts, rate-limit/auth/server errors, refusals, disconnections and output-limit failures. Do not fabricate token IDs, token counts, EOS evidence or zero cost when the provider does not expose them. Requested output limits are configuration, not measured usage. Report request latency and cost separately from the local model's process RSS and CPU timing; a hosted API does not expose comparable device-memory measurements.

The local reference preserves generated token IDs and requires its last token to be one of the separately frozen terminal IDs `[248044, 248046]`, removing only that terminal token before strict JSON parsing. A hosted endpoint commonly provides terminal metadata instead of raw token IDs. Its adapter must require the provider's documented normal terminal completion, retain that evidence and extract the documented final assistant-content field without rewriting its text. A length-limited response is invalid for this comparison even if its visible prefix happens to parse. Unknown or absent completion evidence is not successful completion. Declare this provenance difference rather than inventing a local-style EOS receipt.

Apply `parse_predictions` from the frozen [common.py](../timeline-generator-20261213/common.py) to the exact final content. It requires exactly `event_time`, `recording_time` and `availability_time`; each has exactly `value` and `evidence_ids`. Unknowns use null with an empty list. Duplicate keys, nonfinite constants, malformed shapes, oversized responses and unknown witness IDs are rejected. Do not strip Markdown fences, search for a JSON substring, repair syntax, normalise a timestamp or replace an incorrect witness. The existing scorer decides value/witness correctness; a syntactically valid wrong answer must stay wrong.

The frozen original [evaluate.py](../timeline-generator-20261213/evaluate.py) and repair [evaluate-native-v2.py](../timeline-generator-20261213/evaluate-native-v2.py) bind the two separate local worker plans and retain their combined history. They are evidence for local admission and ledger preservation, not drop-in hosted API adapters. Their tokenizer, worker, native-parameter and process checks are local-specific. The next adapter must bind the corresponding provider request/response chain and reuse the unchanged parsing and `compare_timeline_attempts` semantics, with its new code independently reviewed before invocation. Preserve both the [initial plan](../timeline-generator-20261213/run-plan.json) and the [repair plan](../timeline-generator-20261213/repair-01/run-plan.json); a repaired local result does not erase the initial guard failures.

Map transport/provider failures to failed attempts, evidenced request deadlines to timeouts and malformed/truncated/unsupported responses to invalid attempts. Preserve provider refusal and interruption reasons alongside those dispositions. Valid all-null JSON records semantic abstention even if the transport completed. Every missing or failed case retains its fixed denominator and no invented predictions. Preserve each complete raw response before scoring; never select a more favourable attempt.

## Scoring and delivery contract

The new frontier arm has **12 cases, 36 queried slots, 29 known slots and 7 unknown slots**, regardless of failures. Retain the complete current six-arm, 72-entry ledger as an unchanged prefix: 48 earlier attempts, 12 initial generator failures under `qwen35-08b-generator`, and 12 repaired attempts under `qwen35-08b-generator-native-v2`. Verify the exact current evaluation file hash above and require the first 72 entries in the new ledger to be canonically byte-equivalent to its `attempt_ledger`, using the frozen `tools.evidence_core.canonical_bytes`. Preserve the full source evaluation file unchanged as evidence; do not relabel, remove, merge or replace the initial failed arm.

Append the twelve frontier entries to produce a **seven-arm report with 84 case/arm entries**. Reproduce the existing six-arm score before extension and score the new seven-arm manifest with the same references. If either historical evaluation, frozen plan, current manifest or preserved prefix is unavailable or fails identity verification, fail report construction rather than silently omit an arm. The initial sixty-entry evaluation must remain an unchanged prefix of the current seventy-two-entry evaluation, as already verified in the retained local result chain.

Report exact known-slot recovery, unanswered/incorrect known slots, unsupported answers on the seven unknown slots, evidence-support validity, JSON/termination validity, complete attempt dispositions and resource use. Keep per-case paired results and the visible-development/fixed-hour limitations alongside any aggregate. Higher known recovery does not cancel unknown overclaims. Raw confidence, if supplied, is not calibrated risk. Do not tune prompts, thresholds, budget, repair, model or role definitions on these observed cases.

The next result directory must include the new plan and freeze identity, exact provider/model/source configuration, copied or digest-bound input messages, request/response ledgers, raw receipts, immutable historical-result hashes, adapter/scorer code, full-denominator comparison, resource/cost accounting, independent review and checksums. Carry its actual outcome into TC05/TC06 only after execution evidence exists. No frontier calls, success rate, price or capability qualification are asserted by this handoff.
