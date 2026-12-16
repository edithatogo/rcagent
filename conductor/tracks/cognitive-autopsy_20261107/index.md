# Track 12: Cognitive autopsy

Status: research in progress with bounded component implementation; no model or clinical capability is qualified by this track's creation.

[Track 13](../frontier-assurance_20261113/index.md) supplies defect remediation, strict engineering and D0–D8 demonstrations; [Track 14](../death-review_20261113/index.md) composes death reviews. This track retains CA01–CA12 / CAW01–CAW25 ownership. The [8 November model note](../local-model-cognitive-autopsy_20261108/index.md) is a candidate input, not a duplicate programme or admitted model list.

- [Specification](./spec.md)
- [Implementation plan](./plan.md)
- [16 November recommendations, reuse decisions and cross-track order](../frontier-assurance_20261113/recommendations-20261116.md)
- [Metadata](./metadata.json)
- [Evidence ledger](./evidence.jsonl)
- [Component matrix](../../research/cognitive-autopsy/component-matrix.md)
- [Evaluation design](../../research/cognitive-autopsy/evaluation-design.md)
- [Model experiment shortlist](../../research/cognitive-autopsy/model-selection.md)
- [Hybrid privacy architecture](../../research/cognitive-autopsy/hybrid-privacy.md)
- [Cross-repository and Hugging Face contract](../../research/cognitive-autopsy/integration-contract.md)
- [Programme, delivery and publication strategy](../../research/cognitive-autopsy/programme.md)
- [Dataset citations](../../research/cognitive-autopsy/dataset-citations.md)
- [Bibliography](../../research/cognitive-autopsy/datasets.bib)
- [Planning manifest](../../../evaluation/cognitive-autopsy/study-design.json)
- [Agent context pack](../../context-packs/cognitive-autopsy.md)
- [Owner scope record](../../decisions/20261107-001-cognitive-autopsy-programme.md)
- [GitHub issue 116](https://github.com/edithatogo/rcagent/issues/116)
- [16 December inference and dataset increment](../../context-packs/cognitive-autopsy-neurosymbolic-20261216.md)
- [16 December local inference continuation](../../context-packs/cognitive-autopsy-neural-20261216.md)

- [Planning verification receipt](./planning-evidence.md)

## Component research refinement

- [Small studies and conventional NLP comparators](../../research/cognitive-autopsy/component-studies.md)
- [Candidate component datasets and access status](../../research/cognitive-autopsy/component-datasets.json)
- [Component literature bibliography](../../research/cognitive-autopsy/component-references.bib)
- [Controlled cases and behavioural experiments](../../research/cognitive-autopsy/controlled-experiments.md)
- [Process reconstruction and conformance](../../research/cognitive-autopsy/process-mining.md)
- [Verification and dependency reuse](../../research/cognitive-autopsy/verification-and-reuse.md)
- [Bounded coding-agent work packages](./work-packages.md)
- [Unexecuted experiment catalogue](../../../evaluation/cognitive-autopsy/experiment-catalogue.json)
- [Component-refinement evidence and agent reviews](./refinement-evidence.md)
- [Recommendation incorporation and owner handoffs](./incorporation-map.md)
- [Owner-incorporation verification and review receipt](./incorporation-evidence.md)
- [Bounded observation-chart evidence increment](../../reconciliation/20261202-obs-chart.md)
  — deterministic synthetic extraction/rules for Track 13/14; scientific
  qualification and clinical source applicability remain open.


## Synthetic spirometry modality extension

- [ADR](../../../docs/adr/spirometry-adapter.md), written before implementation.
- [Bounded context](../../context-packs/spirometry-evidence.md) and
  [delivery evidence](./spirometry-evidence-20261202.md). This optional adapter
  separates extraction, technical quality, reference patterns and clinician
  interpretation. No patient input or model/clinical qualification is implied.
- [Dependency and review follow-up](./spirometry-dependency-followup-20261202.md)
  records adapter `0.1.2`, the merged validation scopes and the existing
  offline-security owner.
- [13 December integration receipt](./spirometry-integration-20261213.md)
  records reconciliation with the current CXR, observation-chart and validation
  changes, the retained source manifests and current receiving conditions.

## Optional synthetic image evidence

The [CXR adapter ADR](../../../docs/adr/cxr-evidence-adapter.md) and
[implementation receipt](./cxr-evidence-20261202.md) record the 2 December owner
request. The [hosted-validation follow-up](./cxr-hosted-20261202.md) records
PR #232, review repair, hosted Quality success and the queued optional security scan.
This is a bounded software contract under Track 12/13 ownership;
the image capability remains research-disabled and the qualified model set does
not change. Track 14 may consume it only after separate applicable qualification.

## Synthetic CTG modality increment — 2 December 2026

The owner-authorised [CTG adapter ADR](../../../docs/adr/ctg-evidence-adapter.md)
adds a bounded synthetic scan-to-waveform experiment under this track's component
ownership. The [engineering receipt](../../reconciliation/20261202-ctg-evidence.md)
records implementation, validation and remaining qualification. It does not
admit real traces, foundation models or clinical interpretation.
