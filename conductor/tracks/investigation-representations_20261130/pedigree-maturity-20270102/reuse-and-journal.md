# Pedigree programme: reuse and publication recommendation

**Observation date:** 2 January 2027, Australia/Brisbane.  
**Scope:** read-only source inspection and official journal/ethics guidance. No Align or models_lang test suite was executed, no model was commissioned, no workflow was dispatched, and no repository was edited for this review. Test names below identify inspected executable contracts; they are not fresh pass claims.

## Recommendation

Develop one software-focused research paper provisionally aimed at **BMC Bioinformatics**, organized around five linked experiments: standards conformance; generated and mutation/host testing; paired comparator and resource analysis; loss-accounted interchange with an independent analytical oracle; and agent interpretation. Keep owner observations as formative developer review.

This design can establish a precise, reproducible technical contribution. It cannot establish clinician or patient usability, improved access or equity, safer clinical decisions, or general clinical effectiveness. A model answering questions about a diagram is a computational evaluation subject, not a proxy for independent human validation.

A suitable working title is **“Standards-traceable pedigree diagrams in Mermaid: conformance, interoperability and computational interpretation.”** The principal contribution should be the demonstrated connection between a versioned clinical notation contract, semantic preservation, interoperable diagrams and reproducible interpretation. A larger test count or use of agents alone is not a frontier claim.

## Inspected source identities

| Repository | Inspected main revision | Role |
| --- | --- | --- |
| [align](https://github.com/edithatogo/align/tree/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52) | `03ff83e050fa1e6fd6b386520e9bca4b6b4eec52` | Documentary correspondence, evidence, coverage, evaluation |
| [repository-standards](https://github.com/edithatogo/repository-standards/tree/c977621e6246766c6d4c2d4f30b1fc3088dd8fb7) | `c977621e6246766c6d4c2d4f30b1fc3088dd8fb7` | Existing canonical research envelope and artifact verifier |
| [models_lang](https://github.com/edithatogo/models_lang/tree/19fc48a69610b7d6b4232ea4071bf4f649c30362) | `19fc48a69610b7d6b4232ea4071bf4f649c30362` | Optional dataset preparation and narrow model-response contracts |
| [kairos](https://github.com/edithatogo/kairos/tree/a11e18450ce652d12f58298a9df630a9961a9a91) | `a11e18450ce652d12f58298a9df630a9961a9a91` | Examined and excluded: simulation capability not required here |

The companion JSON records 31 inspected source files with their Git blob identities and permanent links. Align's AGENTS.md, capability map, Conductor index and relevant A09/A10 track scopes were read. They require reuse, source-bound evidence and separation of implementation from scientific acceptance; the recommendations preserve those boundaries.

## Reuse map

### Align: useful for standards correspondence

Align already has the right documentary abstractions for tracing a particular edition and clause to a project requirement, its evidence and its reviewed status. Use it as an **offline research/assurance consumer**, without adding Rust or Align to the browser renderer's runtime dependency chain.

The inspected [contract documentation](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/docs/contracts.md) describes `AlignmentDocument`, `DecisionHistory::propose`, scoped review, source/span checks and `ReviewedSelection::from_histories`. [Graph coverage](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/docs/graph.md) keeps full, partial, unresolved, missing, negative and inapplicable requirements distinct. [Lineage](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/docs/lineage.md) can identify which correspondences require reconsideration after a source or implementation revision.

A small export from the existing pedigree standards matrix is sufficient. It should carry standard edition, clause locator, applicability, implementation/test evidence, method revision and the owner's actual documentary review disposition. Automated suggestions must remain automated/proposed. A successful review establishes a scoped documentary correspondence, not clinical certification. Licensed standard text should remain in its authorized store; public evidence can use permitted identifiers and authored summaries.

Align's graph is a graph of requirements and assertions. It must not be reused as though it computes pedigree kinship or inbreeding. Those are different semantics.

### Align: evaluation is specific, not a generic scoring framework

The actual [evaluation API](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/src/evaluation.rs) includes:

```rust
pub fn evaluate(
    dataset: &EvaluationDataset,
    method_revision: &str,
    predictions: &[Prediction],
    partition: Partition,
    threshold: f64,
) -> Result<EvaluationSummary, ContractError>
```

`EvaluationDataset::from_json/validate/digest`, `risk_coverage` and `calibrate` are also implemented. They provide useful completeness and missingness controls for **binary directional support questions**. [Tests](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/tests/evaluation_contracts.rs) inspect group leakage, all confusion/abstention cells, incomplete predictions, zero denominators, threshold isolation and declared label provenance.

Two fit gaps matter. First, the pedigree interpretation task may require typed relations, graph reconstruction, exact numeric values and loss categories, which are richer than binary support. Retain its domain scoring in the pedigree consumer and use binary projections only when the question and denominator are explicitly defined.

Second, Align rejects a group, source family, edition or content identity crossing development, calibration and evaluation partitions. A pedigree benchmark may correctly use the same clinical-standard edition throughout. Do not invent different edition identifiers to pass the check. Keep the clinical edition as a shared contract and freeze a pedigree-specific manifest with genuine generator/template/family partitions. Link it through the canonical research envelope. Any additional adapter should preserve the shared core's existing meaning.

The [model API](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/src/models.rs), `check_model_run`, checks structured documentary proposals against independently supplied expectations. Its `ModelIdentity` requires model asset and tokenizer digests. Hosted vision/chat services may not expose these; unknown identities must remain unknown rather than receiving invented hashes. This API is not a ready-made generic VLM response validator.

### Repository Standards: use the existing research envelope

[Align already consumes](https://github.com/edithatogo/align/blob/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52/docs/research-experiments.md) Repository Standards' `schemas/research-evidence-run.schema.json` and `scripts/research_evidence.py`. Reuse this route instead of introducing another experiment ledger or scheduler.

The [actual functions](https://github.com/edithatogo/repository-standards/blob/c977621e6246766c6d4c2d4f30b1fc3088dd8fb7/scripts/research_evidence.py) are `definition_id`, `validate`, `verify_artifacts` and `render_pipeline`. The CLI is:

```sh
python3 scripts/research_evidence.py verify RESEARCH_RECORD --artifact-root ARTIFACT_DIRECTORY
```

Use distinct immutable definition and attempt identities. A change to method, corpus, split, environment or decision rule creates a new definition; a repeat of the same frozen definition creates another attempt. Retain failures, partial execution and unavailable measurements. Attach the existing conformance, browser, mutation, comparator and agent reports as bounded artifacts. The shared renderer can describe the same pipeline in BPMN, Mermaid and lineage sources.

A compatibility detail requires attention: Align currently pins Repository Standards `d88303bf133e887c68a05602c462b5f8fd3f894e`, whereas the inspected current head is `c977621e...`. The schema's blob is unchanged (`2ff1768199004e1eed3ec912cf796f32fe82ea83`); verifier implementation blobs differ. Select and review the intended producer revision, then run the existing consumer fixture against it. Do not claim current interoperability solely because the schema matches.

The [canonical tests](https://github.com/edithatogo/repository-standards/blob/c977621e6246766c6d4c2d4f30b1fc3088dd8fb7/tests/test_research_evidence.py) cover definition identity, artifact bytes, retained authority limitations and CLI compatibility. Verification establishes local representation/integrity, not scientific truth, editorial acceptance or independent replication.

### models_lang: selectively reusable preparation, limited direct fit

The existing [dataset implementation](https://github.com/edithatogo/models_lang/blob/19fc48a69610b7d6b4232ea4071bf4f649c30362/src/models_lang_decisions/dataset.py) exposes `validate_dataset(value, root)` and `freeze_dataset(value, root, output)`, with the `qualification-dataset validate/freeze` CLI. It binds source, label definitions, grouping, metrics, configuration and file bytes; its [tests](https://github.com/edithatogo/models_lang/blob/19fc48a69610b7d6b4232ea4071bf4f649c30362/tests/test_dataset.py) cover disjoint groups, normalized/near duplicate screens, preserved controls and immutable freezes.

This is a useful optional preparation route if the pedigree manifest fits its existing contract. It does not score answers. Its declared independent-label requirements will remain unsatisfied in an authored synthetic study; preserve that truthful task-qualification status. A reproducible synthetic benchmark can still be useful without pretending to meet a clinical model-admission standard. The current screen is bounded to 2,000 cases; a much larger generated corpus needs an appropriate documented partition audit.

The [native response contract](https://github.com/edithatogo/models_lang/blob/19fc48a69610b7d6b4232ea4071bf4f649c30362/docs/native-decision-trials.md) is for choice, noul and score primitives, not chat or multimodal input. The [consumer intake](https://github.com/edithatogo/models_lang/blob/19fc48a69610b7d6b4232ea4071bf4f649c30362/src/models_lang_decisions/consumer_evaluation.py) currently accepts exact D03 profiles. No pedigree profile was found. Its `load_intake` cannot simply accept a new evaluator under an existing profile. The registry documentation reports no passing task qualifications; existing functional runs do not qualify pedigree interpretation.

### Kairos: exclude from this study

The [README](https://github.com/edithatogo/kairos/blob/a11e18450ce652d12f58298a9df630a9961a9a91/README.md) describes discrete-event and agent-based simulation. Static pedigree rendering, conversion and interpretation do not require such an engine. A future service-access or longitudinal disease simulation would be another research question, not necessary integration for this paper.

## One paper, five linked experiments

| Experiment | Primary question | Essential design |
| --- | --- | --- |
| E1: standards and contract | Which declared clinical and host requirements are met? | Versioned scope; clause-to-evidence map; explicit unsupported/unknown states; independently authored expected semantics |
| E2: generation, mutation and host | Do the contracts survive controlled changes and supported environments? | Seeded pedigrees; metamorphic relations; code and semantic mutants separately; actual Mermaid/browser/package tuples; all planned runs |
| E3: comparators and resources | What improves over available tools on representable cases? | Paired inputs; common-denominator capabilities; extension-only cases separately; semantic and geometry endpoints; observed latency/memory |
| E4: interchange and oracle | Are relationships preserved and quantitative outputs correct? | Explicit conversion-loss report; an independent deterministic analytical oracle; assumptions that separate biological and social/gestational links |
| E5: agents and owner QA | How do frozen models interpret alternative representations? | Typed questions against oracle answers; locked representations/prompts/models; family-level splits; all abstentions/failures; owner design notes outside performance estimates |

Freeze the common pedigree semantic representation first. Generate display formats from it and derive expected answers independently of the renderer. Otherwise the renderer and its “oracle” can share the same defect.

For E3/E5, the base pedigree or generator family should be the dependence unit, not every question, rendered image, repeated seed or model response. Pair representations on the same case; preserve intended unsupported controls. Separate schema validity, complete answers, correct semantics, serious false assertions and abstentions. Missing costs remain missing. Provider confidence is not calibrated probability of correctness.

A practical E5 representation comparison is native DSL, normalized semantic JSON, accessible textual description and rendered image, using appropriate models for each available modality. This can identify where information is lost or misinterpreted. It cannot isolate the renderer's human readability, because model modality, training and representation-specific information differ. Label any evaluation where the answer is directly supplied in metadata, and do not mix it with image-only interpretation.

Maintain a frozen main analysis and a transparent exploratory appendix. Exact corpus size, model count, repetition count, uncertainty method and practical success margins should follow the independent-family design and available resources, not a ceremonial large number. Multiple agents judging one another do not replace a deterministic oracle or independent source adjudication.

## Journal comparison

These are fit assessments, not acceptance predictions. All official pages were checked on the observation date; the companion JSON supplies retrieval references.

| Venue | Verified format/scope facts | Fit for this constrained paper |
| --- | --- | --- |
| [BMC Bioinformatics](https://link.springer.com/journal/12859/aims-and-scope) | Computational tools and biological-data visualization are in scope; editorial assessment emphasizes scientific validity. | **Preferred provisional target.** A full software-focused Research article can keep the five experiments together. The current [submission page](https://link.springer.com/journal/12859/submission-guidelines) did not expose article-type contents, so exact type/word limits remain to verify before submission. [Software precedent](https://link.springer.com/article/10.1186/s12859-017-1934-z) exists, but an old precedent is not a current format rule. |
| [Bioinformatics](https://academic.oup.com/bioinformatics/pages/author-guidelines) | Original Papers: up to seven pages; Application Notes: up to four. Original Papers expect actual biological data; simulations supplement it, with synthetic-only exceptions requiring strong justification. Molecular/genomic contribution is central. | A stretch under the current synthetic-only design: a strongly justified exception and substantive methodological advance would be needed. The short Application Note is less suited to the combined study. |
| [Bioinformatics Advances](https://academic.oup.com/bioinformaticsadvances/pages/author-guidelines) | Original Articles: eight pages; Application Notes: four. Both expect state-of-art comparison on real biological data, with rare synthetic-only exceptions. | A conditional alternative only if the synthetic-only rationale is accepted; real-data expansion is outside this programme. The current policy permits disclosed AI research/evaluation/code assistance but restricts prompted drafting of papers; human authorship and policy review matter. |
| [Journal of Community Genetics](https://link.springer.com/journal/12687/aims-and-scope) | Community application, access, primary care and ethical/economic questions fit its scope. [Guidance](https://link.springer.com/journal/12687/submission-guidelines) allows Original Articles and short categories; short categories are too compact for five substantial experiments. | Possible Original Article framed around accessible reproducible genetics documentation, but owner QA and agents cannot demonstrate community benefit. It is a weaker direct fit than BMC for this technical-only evidence package. |
| [JOSS](https://joss.theoj.org/about) | Reviews substantive open research software, research application and evidence of impact/use. | Useful alternative if the main deliverable becomes the software artifact, but its concise software-paper model does not serve the requested single comprehensive evaluation as well. |

Choosing an OUP journal must not cause synthetic pedigrees to be relabelled “real biological data.” The present programme excludes real-family data; journal fit is assessed against its synthetic technical scope.

## Ethics and claim boundary

The [current NHMRC page](https://www.nhmrc.gov.au/research-policy/ethics/national-statement-ethical-conduct-human-research) confirms the 2025 Statement took effect on 23 June 2026. Its [scope and secondary-use provisions](https://www.nhmrc.gov.au/sites/default/files/documents/attachments/publications/National-Statement-on-Ethical-Conduct-Human-Research-25.pdf) distinguish nonhuman research from institutionally exempted human research. Specified published/consented public-data and aggregate-data work can be outside human research; internet availability alone does not establish permission. Exemption for eligible human research is an institutional decision, not a label the researcher can automatically apply.

For this programme, use wholly fictional pedigrees, software/model outputs and owner development review. Do not collect patient histories or treat timed/measured owner performance as an automatically exempt human experiment. Describe the actual data and review activities precisely and follow any existing applicable institutional scope determination. A new ethics application is not an intended work item; neither is a blanket promise that no institutional process could apply.

## Smallest integration deliverables

1. Extend the existing pedigree contract matrix with source-edition identities, evidence pointers and explicit applicability/loss states; export an optional Align document.
2. Add a bounded pedigree experiment manifest and consumer adapter inside the existing research/test workflow. Reuse the canonical research envelope and its verifier.
3. Preserve current renderer/unit/browser/packaging checks. Add the missing scientific comparator/oracle/interpretation reports as linked outputs, without a replacement runner.
4. Keep model records truthful about observed revisions, unknown assets, modalities and execution state. Use models_lang only where an actual compatible contract is present.
5. Freeze one protocol and release candidate; retain every attempt and negative result. Assemble the paper and reproducibility supplement from the same evidence inventory.

The manuscript should distinguish demonstrated results from planned validation. None of the source inspection in this memo is itself evidence that the proposed five experiments have run.


## Controlling scope clarification

Real biological/family-data routes mentioned in the journal comparison are outside this programme. No venue requirement authorises changing the synthetic-only design. The current alternatives depend on a journal accepting the justified synthetic technical study. Owner developer review may be reported only when an actual log exists; no such owner observations are established by this registration.
