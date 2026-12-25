# Track 12 implementation and evidence handoff

Date: 20 December 2026 (Australia/Brisbane). Repository: `edithatogo/rcagent`. Track: `cognitive-autopsy_20261107`. Issue: [#116](https://github.com/edithatogo/rcagent/issues/116).

## Delivered status

Twelve open draft PRs are published: seven implementation slices and five dataset audits. Their source-level acceptance, evidence-integrity and safety/privacy agent reviews are complete. The seven implementation modules have **270 focused passing tests**; the five audits have **67 additional passing tests and four subtests**: **337 focused tests in total, plus four subtests**. All twelve explicit scoped strict checks report zero errors and warnings. This does not mark the work packages scientifically complete or confer whole-repository receiving acceptance.

This version 2 handoff adds evidence and documentation to PR #304 only. It does not merge or combine any implementation branch. There were **four actual native process-engine calls** in the separately reviewed #316 fixture and **zero new language-model calls**. No dataset raw text or individual audit inventory was published.

## Implementation slices

| PR | Work packages | Focused tests | Combined line/branch coverage | Implemented behaviour |
| --- | --- | ---: | ---: | --- |
| [#292](https://github.com/edithatogo/rcagent/pull/292) | CAW09 | 61 | 93.73% | Source-bound three-way assessment: a finite deterministic baseline requires cited witnesses; externally supplied semantic declarations have probability, claim/input/profile and attempt accounting checks without independent truth verification. |
| [#293](https://github.com/edithatogo/rcagent/pull/293) | CAW20, CAW21, CAW22 | 54 | 94.12% | Frozen concern/omission and generator/verifier observations, complete attempt denominators, paired equal-family estimates and seeded family bootstrap. |
| [#302](https://github.com/edithatogo/rcagent/pull/302) | CAW12 | 21 | 94.07% | Immutable at-decision A and separate later-evidence B/appraisal C views over the six existing outcome/availability cells; 18 unattempted planned slots, 14 distinct producer inputs. |
| [#304](https://github.com/edithatogo/rcagent/pull/304) | CAW13 | 36 | 94.90% | Four exactly equivalent Fraction-based risk encodings and six paired comparisons; correctness separated from invariance and all attempt states retained. |
| [#306](https://github.com/edithatogo/rcagent/pull/306) | CAW16, CAW18 | 28 | 98.35% | Thin source-to-trace projection preserving canonical intervals/partial order, explicit ordinary-alignment capability limits and export loss ledger. |
| [#309](https://github.com/edithatogo/rcagent/pull/309) | CAW11 | 32 | 98.90% | Bounded pre-dispatch ledger around unchanged #291 validator: five synthetic planned candidates retain one admitted, one invalid, one rejected and two unattempted; two actual preparation calls. |
| [#316](https://github.com/edithatogo/rcagent/pull/316) | CAW17 | 38 | 94.86% | Pinned optional r4pm 0.7.1 consumer of unchanged #306 projection; six retained controls, four native calls, costs 0/1/1 and explicit resource/order/runtime outcomes. |

Original exact commands, red/green diagnostics, source/test digests, coverage and three-role receipts remain in each PR's `evaluation/results/cognitive-autopsy-*-20261220/` directory. Rounded coverage here is for display; original receipts are authoritative.

### CAW09 support verification

PR #292 checks exact admitted D3 source/citation binding. Its deterministic controlled-language baseline requires a matching cited witness, accepts a deliberately finite subject/property/time grammar, checks all visible contrary evidence and returns insufficient evidence for unrestricted language, missing matches or conflicting polarities. Outside that grammar, a bound supplied semantic assessment can pass the declaration gate; the adapter does not independently establish a semantic witness.

The supplied-assessment adapter checks three-way probabilities, claim/input/profile binding and declared model/calibration identity fields, then emits a fingerprinted result with complete attempt denominators. Model execution, calibration and semantic truth remain unverified. Hypothesis-only, evidence-only and shuffled controls use a separate diagnostic namespace without withheld-source fingerprints. A common admitted source-support reference corpus, qualified runtime and matched baseline observations are still required before deterministic, classical NLP, encoder and neuro-symbolic approaches can be compared empirically. Protected #289 experiments were not restarted.

### CAW11–13 controlled experiments

PR #309 wraps the unchanged #291 preparation validator with a bounded candidate ledger. Its synthetic demonstration retains five planned candidates: one admitted, one invalid, one caller-rejected and two unattempted; only two preparation calls actually occurred. Invalid envelopes and conflicting source ownership are rejected without losing the attempt denominator.

PR #302 keeps original decision-time evidence A immutable and separates later evidence B from appraisal C. Across the six preserved outcome/availability cells, it prepares 18 planned unattempted slots and 14 distinct producer inputs. Caller-provided appraisal is not an expert reference. Independent field-level rubrics and actual isolated judgments remain prerequisites.

PR #304 creates four exactly equivalent stipulated risk encodings using standard-library Fraction, then scores correctness separately from invariance across all six pairs. Population, horizon, denominator and uncertainty remain fixed. A consistently wrong answer may be invariant but earns no correctness credit. This is a synthetic arithmetic control; treatment-choice optimality requires explicit options and utilities.

### CAW20–22 scoring and CAW16–18 trace boundary

PR #293 separates documented-concern recall, documentary omissions, unsupported attribution, misleading learning, useful coverage, verifier false blocks and non-support references. Failed/missing outputs remain unassessed rather than being counted as observed omissions. Natural and injected error strata remain separate. Paired differences are calculated within declared families, with equal family weighting and a seeded whole-family bootstrap; fewer than two families receive no interval. Synthetic intervals are descriptive software checks, not population inference.

PR #306 is a thin D3 trace consumer. It preserves intervals, partial order, activity/occurrence uncertainty and source lineage. Ordinary sequence export requires consistent evidence, single asserted activities and explicit strict order for every pair. Unsupported cases keep the canonical packet and a loss ledger. The reviewed Rust4PM 0.7.1 ordinary `align_trace(PetriNet, Vec<String>)` interface does not carry those uncertainty fields; this is a scoped interface observation, not a claim about all upstream capabilities. PR #306 itself does not call the native engine; #316 supplies the separate ordinary-alignment fixture below. No uncertain-conformance experiment was executed.

### CAW17 actual native fixture

PR #316 uses the existing source projection and the published synthetic `handmade_net` from `aarkue/r4pm`, fixed independently of the test traces. The optional r4pm 0.7.1 wheel and loaded native binary have exact retained byte counts and hashes. No additional generic process engine or runner was introduced.

| Planned control | Observed outcome | Actual native calls |
| --- | --- | ---: |
| Fitting trace `a,b,e` | Aligned, cost 0; four visited states | 1 |
| Extra-activity trace `a,z,e` | Aligned, cost 1; seven visited states | 1 |
| Missing-activity trace `b,d,e` | Aligned, cost 1; five visited states | 1 |
| Search limited to one state | Expected native resource-limit outcome retained | 1 |
| Unresolved source order | Unsupported projection; canonical packet retained | 0 |
| Separate Python without optional wheel | Runtime unavailable; retained denominator slot | 0 |

This is six planned controls, five eligible trace slots, four engine attempts and three alignments. All six expected control outcomes were observed. The unavailable-runtime check used a separate interpreter; unit tests use explicit doubles and do not substitute for these recorded native observations.

The profile fixes one thread, a 16 MiB search budget and a maximum of 10,000 search states. These are search controls, not whole-process memory isolation or a hard subprocess timeout. Version/variant/binary identity checks happen after Python import. Output-shape, index, label and default-cost checks are not independent Petri-net firing replay or optimality proof. Direct licence texts are retained, but the 492-entry declared Cargo.lock is not a realized SBOM or full transitive licence audit. One synthetic net does not qualify arbitrary or clinical processes.

## Complete-file dataset observations

These are ingestion/structural observations on exact acquired training payloads. They are not independent medical correctness labels or comparative model results. No new collection/evaluation admission flag was enabled.

| Audit | Exact source revision | Observed result | Remaining limitation |
| --- | --- | --- | --- |
| [#300 original MEDEC MS](https://github.com/edithatogo/rcagent/pull/300) | `abachaa/MEDEC@e9173f861b39706946b6a127394992c00535b1e3` | 2,189 rows: 970 clean, 1,219 error-labelled. Exact one-sentence replacement reconstructed 1,039/1,219 corrections; 180 differences, 13 remaining after recorded NFKC/whitespace normalization. Two numbering gaps; 336 rows with continuation lines. | 460 reference-masked candidate pairs plus 1,269 singletons are candidate grouping only; source-family independence and reference adjudication remain unresolved. |
| [#310 MedEinst components](https://github.com/edithatogo/rcagent/pull/310) | `zhui711/MedEinst@354f4b527e764a8f2bebea8f71be55e0a6966402` | All 21,218 records and 10,609 declared families retained. Nine cross-family duplicate-input groups connect ten families into five two-family components: 10,604 exact-input components overall. Twenty-eight within-family reference conflicts retained. | Exact narrative/age/sex identity is not proof of parent-case independence. The existing frozen 32-family development slice is unchanged. |
| [#311 corrected MEDEC MS](https://github.com/edithatogo/rcagent/pull/311) | `mkieffer/MEDEC-MS@b7427f3f80c36f5a4f81173ff6e28bb333156db5` | Same aggregate 2,189-row count, with 1,212/1,219 exact replacements; seven differences, six remaining after normalization. Two corrected sentences are absent from corrected text. No numbering gaps or continuation lines. | A distinct corrected-release condition; no silent original/corrected row-equivalence or truth claim. 495 candidate pairs plus 1,199 singletons are not authoritative families. |
| [#313 BioScope abstracts](https://github.com/edithatogo/rcagent/pull/313) | `tasksource/bioscope-spans@042825641b80ee236d1df7be6e260cbbf573b875` | 22,563 question rows, 9,535 sentence groups, 1,019 declared document tokens, 7,043 answer spans and 3,550 scope-cue spans. No invalid/unmatched spans; three exact contexts cross declared document tokens. | Structural offset checks do not establish clinical correctness, independent original-document identity or cross-split independence. Only public abstracts training was acquired. |
| [#317 FOLIO author v0.0](https://github.com/edithatogo/rcagent/pull/317) | `Yale-LILY/FOLIO@5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d` | All 1,004 rows and 340 declared stories retained; True/False/Unknown counts 388/286/330. Two premise/formula cardinality mismatches, four blank natural-premise and six blank formula slots; all 1,004 rows lack the README-described conclusion formula. One duplicate-input pair, no label conflict. | A separately licensed legacy author condition, not the selected HF mirror or corrected gated v2. Declared stories are not independently qualified case families. No formula was inferred and no solver was run. |

The corrected MEDEC clean reference fields use `NA.` in 970 error/corrected-sentence fields, and corrected-text uses `NA` in 969 rows plus one other representation. These are representation observations, not 970 clinical errors.

Both MEDEC audits now use explicit new private output directories and exclusive file creation. Their final optimized full-source replays preserved every prior aggregate except the changed script digest, and kept the prior complete inventory bytes unchanged. Historical failure/fix/review receipts remain available. The MEDEC scripts have guard/accounting regression tests and complete-source replay evidence; no full-script unit-coverage percentage is claimed.

FOLIO v0.0 was admitted only to verified acquisition and structural ingestion audit under the pinned author CC-BY-SA-4.0 notice, with attribution and the author's newer-release correction notice retained. Its source formulas, labels and anomalies remain unchanged. The complete private row inventory is hashed; no individual records were published. BioScope's source Parquet and separate pinned lossless JSONL were audited; the audit itself does not rederive their conversion relationship.

Exact payload paths, byte sizes, hashes and private inventory digests are in [track12-implementation-handoff.json](track12-implementation-handoff.json) and the corresponding PR receipts. Raw records and individual inventories remain outside the public repository. Public MS conditions were checked against the relevant CC-BY-4.0 declarations; controlled UW data was not accessed. MedEinst retains MedEinst/DDXPlus attribution and is synthetic. BioScope acquisition was restricted to public abstracts under the recorded research permission/mirror terms; clinical CMC, full-paper and held-out payloads were not acquired.

## Other dataset prerequisites

- **NLI4CT:** pinned candidate `araag2/SemEval_NLI4CT@75b856c3d91273bb9e3b1ac245c467e77eae9ace`. Separate pinned 2023 and 2024 author repository READMEs and complete nine-entry trees were checked. A primary permitted-use notice for the exact annotation release was not established. Embedded archive notices were not inspected. ClinicalTrials.gov provenance does not supply the annotation release's licence. Binary entailment/contradiction does not supply an insufficient-evidence class.
- **ProofWriter:** pinned candidate `tasksource/proofwriter@ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd`. The author pointer resolves to the V2020.12.3 archive, but a release-specific data permission notice and exact OWA training-member identity were not established. The related RuleTaker software/older-dataset notice is not inherited. Grouping by parent theory remains a subsequent qualification requirement.
- **FOLIO author corrected release:** `yale-nlp/FOLIO@4c1f14bf39ca6a6de242bd8f75ef313b4b436818` remains access-gated; access/account-sharing terms were not accepted.
- **FOLIO public mirror:** metadata-only follow-through found that `tasksource/folio@04c740613c4973cdecfce8b198d12dda85828e1d` uses a generic `cc` card and a selected train object that differs from the primary author's public v0.0 path, bytes and Git object. The author's pinned v0.0 repository has CC-BY-SA-4.0, but that does not establish the mirror's exact derivation/licence. [folio-provenance-blocker.json](folio-provenance-blocker.json) is the original unchanged reviewer receipt, Git blob `1e9d25d8102635f9bd53b3e0180e28c3644103ca`. The mirror remains metadata-only. Separately, #317 acquired and audited the primary author's explicitly pinned v0.0 training file under its own notice; no corrected v2 or held-out payload was acquired.

These are precise missing admission evidence items, not assertions that the datasets are globally unusable or unlawfully distributed. The unchanged [remaining-dataset-provenance-reassessment.json](remaining-dataset-provenance-reassessment.json), blob `d42f6123cfa1eb623882d51d14b266cdaf687b3d`, records the bounded primary checks.

**Transport scope exception:** the ProofWriter author webpage redirected directly to a ZIP. Two intended metadata probes followed that redirect and read capped response prefixes of 1,000,001 and 2,500,001 bytes, totaling 3,500,002 bytes, before the mismatch was recognised and access stopped. The complete archive was not saved or decompressed; no dataset records were parsed and no model/evaluation ran. Limited compressed-byte excerpts appeared in the tool result; those bytes are excluded from the public receipt. This investigation was not entirely metadata-only, and zero payload transfer is not claimed.

## HDC snapshot

The authorised bounded HF metadata inventory and repository investigation did not locate a usable immutable HDC case-text snapshot with corresponding annotations. A bounded Library metadata/technical-document check located a proposed study and research/reporting assets, not the matched snapshot. [hdc-prerequisite-review.json](hdc-prerequisite-review.json) records the sanitised scope without private identifiers.

The first missing items are pinned source text and extraction offsets, the corresponding event-time/recipient-availability/concern-reference/family annotations, and snapshot-specific access/rights evidence within the existing approved scope. **Existing ethics approval is preserved.** Historical two-row parser fixtures remain synthetic. A bounded search does not prove the snapshot does not exist.

## Remaining work and prerequisites

The following distinguishes unfinished design/implementation from actual empirical prerequisites. CAW14–15 and part of CAW19 are not labelled externally blocked merely because they remain unimplemented.

| Work package | Remaining work or prerequisite |
| --- | --- |
| CAW09 | An admitted common source-support reference corpus, frozen family/calibration split and task mapping, qualified local model/runtime tuple, and matched deterministic/classical NLP/encoder/neuro-symbolic observations. Frozen #289 experiments remain with their owner. No learned semantic-verifier calibration or comparative model benefit established. |
| CAW11, CAW12, CAW13 | Source-linked family corpus, frozen field-level expected-output rubric and selected method, isolated randomized run observations. Risk-based action optimality also needs explicit options/utilities. Prepared synthetic controls and scoring are not completed empirical outcome/availability/framing experiments. |
| CAW14, CAW15 | Specify and implement a justified seeded mechanism, hidden world/oracle, observable projection and renderer/round-trip qualification. This is remaining design/implementation work, not a demonstrated external access blocker. No invented clinical causal mechanism or second generic renderer. |
| CAW17 | Beyond the completed one-net r4pm 0.7.1 synthetic profile: qualify further source-provenanced reference models, realized/transitive dependency and licence evidence and platform/resource/failure profiles as required by the intended study. Four actual native calls are observed. The 492-entry declared Cargo.lock is not a realized SBOM; no independent Petri replay, optimality proof, hard subprocess timeout or clinical model qualification is claimed. |
| CAW18 | A qualified published uncertain-conformance method/runtime and matched uncertain traces for replication. The ordinary-alignment boundary preserves rather than flattens uncertainty. No uncertain-conformance experiment or blanket claim about upstream capabilities. |
| CAW19 | Implement the bounded downstream/comparator slice and supply reference/rules/LLM trace observations with a frozen downstream model and matched-context raw-text comparator. No downstream propagation effect measured. |
| CAW20, CAW21, CAW22 | Human-reviewed documented-concern/materiality references, natural generator errors and matched verifier observations, frozen contrasts/margins and sufficient case-family pilot data. Implemented scores and synthetic family resampling do not supply empirical precision or generalisable effect estimates. |
| CAW23 | Repeated measured residual errors with authorised labels and a strongest untuned comparator under predeclared gates. No adaptation or PEFT study started. |
| CAW24 | CAW14/CAW22 prerequisites plus explicit states, priors, likelihoods, utilities and evidence-acquisition costs, or a separately frozen empirical question-ranking reference task. The native synthetic process net is not a decision model and does not supply numerical value of evidence. |
| CAW25 | Verified empirical CAW22 results, primary citations and negative findings for a coherent research report. Engineering and evidence handoff supplied; scientific paper conclusions remain held. |

No comparative model ranking, clinical effect, adaptation benefit or numerical value-of-evidence estimate is inferred from the synthetic checks.

## Validation and review limits

Focused pytest, Ruff check/format, explicit-environment ty, strict basedpyright, Bandit and Vulture at confidence 80 passed for the final reviewed source. Three distinct agent roles reviewed each PR; original reviewer blobs and subsequent exact-source addenda are retained unchanged. Shared model/context can correlate review errors. No independent human/clinical adjudication is claimed.

Test-first commits and observed failure/repair cycles are attributed separately. **CAW09 does not have a retained executed initial red run:** its test-only commit is `f15c7197a55dbdf7df8ab8e71f531f78acc98d29`, but the interpreter was absent after an executor reset and pytest did not start. A later post-implementation D3 fixture failure and subsequent 61-pass run are a separate repair cycle. The missing-red status receipt `f591fdd35370d4bfba03cada60ac2a89d1906469` is retained. No failure was reconstructed or relabelled as initial red.

Local repository-pinned **Gitleaks 8.30.1** scanned the twelve introduced committed ranges at the recorded heads: **eleven returned exit 0 with no findings; #317 returned exit 1 with one finding**. The flagged `shared_duplicate_key_helper` value is public Git blob `fc53fb0c071eff1308cb775493ced1319c11e893`, independently matched to `tools/evaluation_preflight.py` at #317's final commit. It is a verified public-source-identity false positive. The original exit 1, report hash and review receipt are retained; no ignore, baseline, configuration weakening or history rewrite was added. [scoped-secret-scan-validation.json](scoped-secret-scan-validation.json) records exact commands and scopes; [gitleaks-public-identifier-triage.json](gitleaks-public-identifier-triage.json) is the unchanged independent classification. A later PR #304 documentation head requires its own receiving scan.

The full locked repository suite, platform matrix, mutation gate and full current-head hosted receiving remain outstanding. The observed workflow snapshots contain queued/pending jobs and cancelled offline-security runs; bounded-study jobs were skipped. No workflow/experiment was manually restarted. Skipped jobs are not evidence of empirical qualification.

The source panels cover their exact source identities. The prior `handoff-consistency-review.json` remains historical v1 evidence. The separate [handoff-v2-consistency-review.json](handoff-v2-consistency-review.json) binds this revised handoff; old review receipts are not relabelled as review of new text.

## Exact published heads and dependencies

| PR | Verified published head before v2 documentation handoff | Branch | Base |
| --- | --- | --- | --- |
| [#292](https://github.com/edithatogo/rcagent/pull/292) | `33d8607a2c5fee7b83b409d285622d0d30a84392` | `codex/caw09-support-20261220` | master |
| [#293](https://github.com/edithatogo/rcagent/pull/293) | `d47df0472a81c5da95fc42d585a60c218313c114` | `codex/caw20-22-scoring-20261220` | master |
| [#300](https://github.com/edithatogo/rcagent/pull/300) | `ebe60e231dfe00160ee7c387d84d98df5de3dc65` | `codex/caw09-dataset-audit-20261220` | master |
| [#302](https://github.com/edithatogo/rcagent/pull/302) | `7d5916221178438392ea891b1aed3a7a3dbce3da` | `codex/caw12-compartments-20261220` | PR #291 |
| [#304](https://github.com/edithatogo/rcagent/pull/304) | `e526385d9e416055bebb41b78f93ffce74c27a59` | `codex/caw13-risk-framing-20261220` | master |
| [#306](https://github.com/edithatogo/rcagent/pull/306) | `b149f0273379852c51336615592400a3e4a2b2bf` | `codex/caw16-trace-projection-20261220` | master |
| [#309](https://github.com/edithatogo/rcagent/pull/309) | `0c807d91b41a773baf938403f9e1ba8838921144` | `codex/caw11-mutation-admission-20261220` | PR #291 |
| [#310](https://github.com/edithatogo/rcagent/pull/310) | `f2e7bd21aaa1568b91be699975cd551641d2df12` | `codex/caw03-medeinst-components-20261220` | master |
| [#311](https://github.com/edithatogo/rcagent/pull/311) | `a5b94337289902b83c7b18f2c60dabd745176d20` | `codex/medec-ms-corrected-audit-20261220` | master |
| [#313](https://github.com/edithatogo/rcagent/pull/313) | `94886112838970a109901f1f6ef504c014e27ba4` | `codex/caw-bioscope-audit-20261220` | master |
| [#316](https://github.com/edithatogo/rcagent/pull/316) | `df55385279b50e8ab022395475aecbaef0ace8f6` | `codex/caw17-rust4pm-consumer-20261220` | PR #306 |
| [#317](https://github.com/edithatogo/rcagent/pull/317) | `342e3e8cb557625c46e120053936fcf9fa8fbe1a` | `codex/folio-author-v0-audit-20261220` | master |

Only PR #304 subsequently adds this handoff; its tested source `8f44693c3844186f32052db1f8d53f63dd8e9041` and tests `d058e5d818c5134771dfe58ec94a1fbf31688293` are unchanged. The enclosing commit is the final handoff identity.

Protected heads were re-read unchanged: #289 `9fa08e1d630ca2c4b2ac3aabd482d07c02ec1a02`, #290 `5cf637410cb8d9472d7f4075f3686ca180e93ed6`, #291 `083a7b0e5df88a1dd81c5fecd00c245f72770f41`. Master remained `d67809c75f63098746b282b7cbc45c784ffc74ee`. PRs #302 and #309 explicitly depend on #291; #316 explicitly depends on #306. Receiving owners should preserve those relationships.

No merge, integration, branch pruning, repository-protection change, paid compute, new credentials, raw-data publication or clinical deployment was performed.
