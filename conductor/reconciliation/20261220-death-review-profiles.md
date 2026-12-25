# NSW and Queensland death-review profile increment — 20 December 2026

## Delivery and qualification boundary

This increment for [issue #126](https://github.com/edithatogo/rcagent/issues/126) is published in [PR #298](https://github.com/edithatogo/rcagent/pull/298), stacked on the concern-tracing dependency [PR #290](https://github.com/edithatogo/rcagent/pull/290) at `5cf637410cb8d9472d7f4075f3686ca180e93ed6`. Other agents own integration. No merge, branch pruning, protection change or private clinical processing was performed.

The delivered code composes existing D0–D3, CAW20 concern tracing, D1 extraction, D4 classifiers and the shared action lifecycle. It is a synthetic development extension, not a separate review application or policy engine. Track 18 canonical representations remain an external dependency where their contracts are not yet available; this increment preserves the existing D3 partial-order representation.

[Execution and review evidence](../../evaluation/results/death-review-profiles-20261220/implementation.json) separates actual observations from remaining gates. [Complete development results](../../evaluation/results/death-review-20261220/evaluation.json) retain every case, source attempt, classifier prediction, discrepancy and abstention.

## Policy observations and unresolved authority

The [20 December JSON source watch](../research/death-review/policy-watch-20261220.json) and [readable source report](../research/death-review/policy-watch-20261220.md) retain 20 observations from official sources. The historical register is unchanged. Packet routes expose both registered observations and the later watch, with separate fingerprints, exact observed versions, unresolved discrepancies and missing instruments.

- NSW Incident Management PD2026_036 text is accessible again. The observed cover states publication on 9 November 2026, Active status, replacement of PD2020_047 and review on 9 November 2031. Current PDF bytes were not captured, so equivalence with the retained earlier hash is unestablished. Effective arrangements, incident-time applicability and conflicting historical locators remain unresolved.
- NSW Open Disclosure PD2026_053 remains a source hold: the revised directive is identified, but its complete text, replacement/effective arrangements, roles and timings remain unverified.
- Queensland QH-HSDGDL-032-2 version 4.0, dated 13 March 2026, retains a header effective date of 1 July 2024 and a section 6 date of 1 July 2027. Authorising and notification identifiers also conflict. No date or identifier is silently chosen.
- The observed Queensland Form 1A is version 12 dated 10 December 2024. Its historical 1 July 2024 URL/date remains separately traceable; no universal replacement chronology or reportability decision follows.
- Specialty observations cover NSW maternal/perinatal, CHASM and SCIDUA, and Queensland maternal/perinatal, anaesthetic, paediatric and surgical routes. A scheduled CHASM pilot does not prove actual rollout. Exact destinations and local applicability remain questions where unsupported.

The missing-source register identifies the applicable controlled CHHHS mortality/screening instrument; CHHHS M&M terms, action/acceptance and effectiveness arrangements; CHHHS incident/disclosure/coronial procedures; the controlled NSW screening tool and completion definitions; full PD2026_053; current NSW transition destinations; controlled Queensland specialty instruments and CHHHS instructions; and future data/clinical/operational authority. Formal local document numbers and editions have not been supplied and are not invented. Retrieval or an engineering review supplies no deadline or operational permission.

## Packet behavior

The [contract](../research/death-review/packet-contract.md) and [schema](../schemas/death-review-profile.schema.json) bind a profile to the D3 case, recipient, availability cutoff and view fingerprint. Exact source versions, UTF-8 evidence spans and event/document/availability clocks remain D3 records.

Ten sections retain expectedness, care trajectory, deterioration/escalation, transfers, resuscitation/goals, symptom care, family concerns, culture/access, missing evidence and competing explanations. Source-linked quotations and caller-declared links remain distinct from semantic findings. All visible family concerns are included even if the caller omits a topic link. Unlisted concern-inventory entries remain visible discrepancies. Unknown or inadmissible evidence uses opaque positional slots without rejected content or identifiers.

An empty topic means `no_caller_linked_evidence`; it does not establish documentary absence. Evidence outside selected topics remains in the packet. Mortality screening, care quality, causal hypotheses and preventability have separate questions and null findings. Statutory decisions stay empty. Expectedness never removes a case from learning.

The M&M outline is original discussion guidance. The action register uses the shared recommendation/approval/implementation/effectiveness contract. Entries remain proposals, unsupported proposals are opaque, missing fields remain gaps, and scheduling is unresolved or an explicit caller proposal. No policy deadline, accepted action or demonstrated benefit is manufactured.

## Actual development evidence

The frozen development fixture contains three original cases in one authored construction family:

1. An expected death with unresolved symptom/family concerns.
2. An unexpected death with insufficient evidence and unknown chronology.
3. Conflicting family/staff accounts, uncertain timing, access considerations and competing explanations.

Later information is excluded at the earlier decision cutoff. Reference labels are authored or derived through existing D3 contracts. The schema/tests preceded the initial composer; the fixtures were first committed with that initial composer. The evaluator protocol and fixtures precede evaluator implementation. None of these sequences establishes an independently adjudicated clinical holdout.

All three packet attempts completed in the retained evaluator run. It retained 25 successful per-source D1 audits, 22 visible events and three visible family concerns. D1 audits use whole sources in a separate developer compartment and never feed the recipient-facing packet or classifiers. A completed audit does not establish extraction recall.

| Development method | Covered events | Incorrect non-abstaining labels | Abstentions |
| --- | ---: | ---: | ---: |
| Regex baseline | 22 / 22 | 3 | 0 |
| Context baseline | 11 / 22 | 3 | 11 |

The context method has 14 stored differences comprising three incorrect labels and eleven abstentions. These are comparisons with authored development labels, not clinical severe-error estimates. The deliberately unlisted `family-symptom` inventory entry remains explicit while its packet evidence stays present.

The prospective protocol records patient-relevant error categories: invented facts, wrong source/actor, later-information leakage, false temporal precision, material/family omission, suppressed conflict, absent-record/absent-care confusion, unsupported causal/preventability promotion, unauthorised statutory decisions, invented cultural or consultation facts, and action completion misrepresented as benefit. Independent semantic error rates, uncertainty intervals and clinician correction time remain null. Future burden observations must identify reviewer class, exact case/view revision, active and elapsed time, correction category, source support, materiality and the accepted output revision.

## DR01–DR20 reconciliation

| Work packages | Delivered increment | Remaining gate or limitation |
| --- | --- | --- |
| DR01–03 | Dated official observations, exact observed versions, explicit conflicts and specialty questions | Current local instruments, source gaps, transition destinations and incident-time applicability |
| DR04 | Minimal versioned profile schema and contract; bound development fixtures | Full contract qualification/receiving; no claim that fixtures were an independent pre-development holdout |
| DR05, DR07 | Existing deterministic chronology used in all three cases; three clocks, conflicts, unknowns and unavailable later results retained | Synthetic scope only; no actual clinical chart qualification |
| DR06 | D1 whole-source audits and existing regex/context classifier comparison with every difference retained | Broader date/negation/unit/medication/escalation/goals extraction parity is not established by classification results |
| DR08 | Focused schema, rejection, source-invariance, permutation and Hypothesis tests; existing assurance controls reused | Mutation/performance qualification and the full repository gate remain pending |
| DR09–10 | Ten-topic packet, exact source support, renderer replay, schema rejection and distinct authority channels | Exact support and agent review are not independent semantic or clinical adjudication |
| DR11 | Existing synthetic consumer remains unchanged; new profile retains concurrent unresolved route questions | Existing receiving gates and controlled source admission remain separate |
| DR12 | M&M outline and evidence-linked proposals using shared lifecycle gates | Human owner/acceptance, real implementation, measured effectiveness and correction burden remain unobserved |
| DR13–16 | Synthetic-only eligibility, one-family grouping, prospective evaluator protocol, full-attempt accounting and patient-relevant error/burden preparation | No clinical dataset, trained baseline, model run, holdout, semantic risk estimate or qualified clinician measurement |
| DR17–19 | Existing-source/availability and rejection tests retained; modality/model comparisons explicitly unattempted | No observed defect yet justifies a new OCR/model arm; broader adversarial and joint-error studies remain open |
| DR20 | Exact source and authority gaps recorded; clinical/operational qualification explicitly withheld | Controlled instruments, authorised data access and actual scope-specific qualification |

DR21–23 remain the existing future practice/outcomes/research work and are not completed by this increment.

## Review, validation and next integration checks

The three agent roles are acceptance, evidence integrity and safety/privacy. Initial and amended receipts retain exact reviewed revisions, findings, repairs, reviewer authorship and abstentions. The reviews found and corrected source-watch omission, mutable action aliasing, an empty-topic absence overclaim, a test's route-fixture mismatch and stale contract wording. A failed-source-dependency regression now preserves failed/unscored evaluator slots. Agent reviewers share context/model-family limits; their agreement does not establish clinical truth.

The final focused run passed all **49 profile/evaluator tests under full-source coverage instrumentation** in 30.63 seconds. Its diagnostic coverage floor of zero is explicit and does not waive or satisfy the unchanged complete-repository coverage gate. The original 36/13 focused runs, independent 32-test acceptance run and failing development attempts remain separately preserved. Scoped Ruff, formatting, ty and strict basedpyright passed. The final source blobs and all three packet renderer replays were verified; see the [packet replay receipt](../../evaluation/results/death-review-profiles-20261220/packet-replay.json) and [expected-death packet example](../../evaluation/results/death-review-profiles-20261220/expected-concern-packet.json).

The first full repository command stopped at two missing `models_lang_decisions` imports. The existing lock requires `edithatogo/models_lang@ae72bcc2c39e2ea91319af5b11e29d69547ec987`. All five package/build files were recovered through the connector, verified against their Git blob identities and installed locally without changing the lock or TLS checks. The unchanged gate then passed all static checks and seven regression benchmarks. Its 7,146-test run was interrupted at approximately 49% after failure markers in existing AcciMap and blood-gas modules and the new profile property. No complete-repository pass or coverage result is claimed; other module failure causes remain undetermined.

The profile property failure was independently reproduced with full-source instrumentation: 253.06 ms on one call and 88.43 ms on replay exceeded/fluctuated around Hypothesis's default 200 ms deadline. Its finite deadline is now 1,000 ms; example count, input domain, assertions and health checks are unchanged. The repaired focused run passed all 49 tests. The supplementary mutation pass attempted all 38 generated mutations: 32 real kills and six errors, with no pardons. The six errors are downgraded timeouts because unmutated tests exceed half the unchanged ten-second limit. They are not kills; the wrapper's exit zero does not establish mutation-gate success. The [complete mutation receipt](../../evaluation/results/death-review-20261220/assurance/mutation-receipt.json) and raw report retain every result. Existing required release-boundary gates are unchanged. The [Scalene receipt](../../evaluation/results/death-review-20261220/assurance/profile-receipt.json) records one invocation of the existing evaluator: exit zero, byte-identical evaluation output, six files with CPU samples and nine allocation samples. All 18 bound input hashes remained unchanged. The reported 4.081 MB is sampled allocation footprint, not peak RSS. The short run includes imports and sampled no separate evaluator line; it establishes neither a latency budget nor steady-state performance. The complete raw profile is preserved losslessly as gzip, with raw and compressed identities. The required 300-iteration profile gate remains separate.

Before integration, resolve the remaining complete-repository validation failures, complete the new-profile mutation/profile gate assessment, rerun the unchanged full gate against the final candidate, and inspect the public CI results. Preserve the PR's stacked dependency and all source/clinical holds. This increment does not authorise a merge or any operational deployment.
