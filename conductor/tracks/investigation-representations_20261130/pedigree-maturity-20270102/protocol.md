# One-paper pedigree evaluation protocol

## Design and permitted claims

**Study ID:** `pedigree-conformance-interoperability-20270102`.
**Status:** prospective design; corpus/model freeze and empirical execution remain
required. **Publication count:** one integrated paper and supplements covering
all five experiments below.

**Question:** How faithfully does a versioned native Mermaid workflow preserve
declared family-history semantics across notation, graphical output and
analytical interchange, and how does it compare with established open tools on a
reproducible synthetic benchmark?

The original audit proposed clinical-reader and community studies. The owner's
new constraints change those questions. E1–E5 replace that prospective design;
they are not relabelled human observations. Agent interpretation measures agent
performance. Owner walkthroughs are developer verification and issue discovery,
not a clinical reader cohort or population usability/acceptability study.

## Data and ethics boundary

Use original synthetic families, explicitly synthetic public fixtures with
verified data/diagram rights, and original representations of abstract notation
conventions. Do not copy protected figure plates. Exclude patient records,
historical real families, specimens, identifiable public pedigrees, participant
recruitment, interviews and clinical deployment. Public real genomic datasets
are not automatically eligible.

Research objects are software, artificial cases and model outputs. This design
aims to avoid initiating human-participant research or a new ethics application.
It does not assert institutional exemption or invent an approval number. The
manuscript must state the actual inputs and absence of recruitment/clinical
records. If a journal/institution requires a formal determination, identify that
requirement before submission; do not admit real data to satisfy a journal's
preference. The primary NHMRC distinction and current sources are recorded in
[reuse-and-journal.md](reuse-and-journal.md).

The owner may inspect fictional outputs and record defects. Formal owner-as-
participant timing, workload or personal-experience outcome collection is outside
the primary design. Agents can review evidence and provide machine-reader
observations; they cannot grant clinical, ethics or cultural authority.

## Common freeze and accounting

1. Pin source/lock/runtime, comparator revisions/licences, requirement editions,
   generators/seeds, case families, endpoints, analysis and model configuration
   before held-out evaluation. Retain freeze timestamps and amendments. A later
   protocol document is not retrospective preregistration.
2. Split development and evaluation at family/topology-template level. Renaming,
   recolouring and annotation variants of one family stay in the same split.
   Keep a distinct stress set and disclose case-generation assumptions.
3. Write expected semantic assertions and small numerical oracles independently
   of production code. Comparator-generated SVGs are comparison outputs, not
   automatically correct references. Pixel identity is not semantic equivalence.
4. Maintain task-by-tool eligibility. Report both common-supported-task results
   and feature coverage across the full benchmark. Do not silently discard or
   count unsupported semantics as correct.
5. Retain every planned slot, attempt, invalid output, timeout, abstention,
   exclusion, loss diagnostic and amendment. Preserve failed retries.
6. Use deterministic checks first. Three agents review acceptance, evidence
   integrity and safety/privacy. For numerical/subjective scoring, freeze three
   blinded submissions before a separate adjudicator sees peer ratings. Record
   correlated-model, developer-authorship and contamination limits.

## Five experiments, one publication

| ID | Experiment | Primary endpoint | Additional required evidence |
| --- | --- | --- | --- |
| E1 | Source-derived notation and native API conformance | Requirement-level agreement with independent semantic/geometry expectations by profile | Correct diagnostics/rejection; ambiguity and unsupported counts; source→requirement→case→result traceability; repair all audited native gaps |
| E2 | Generated robustness, mutation and host qualification | Invariant violations on prespecified held-out/stress cases and detection of non-equivalent production mutants | Seeds, minimized cases, mutant scope/denominator/survivors, actual browser/font/zoom scope, accessibility checks, runtime/peak memory by family complexity |
| E3 | Comparative FOSS evaluation | Semantic preservation and critical graphical-error counts on paired supported tasks | Full unsupported-feature denominator, exact versions, runtime/resources, conversion losses and documented fairness restrictions |
| E4 | Interchange and analytical validation | Source-assertion preservation and agreement with independent numerical oracles | Canonical and explicit-loss round trips, supported format profiles, kinship/inbreeding checks and synthetic genomic pipeline example with known truth |
| E5 | Agent interpretation and workflow reproducibility | Recovery of prespecified semantic assertions on held-out cases by admitted machine readers | Relation/status errors, abstention/coverage, modality ablations, observed run costs/time; optional owner developer issue log kept separate |

Negative results and failed experiments must be reported. Calling an experiment
undertaken requires actual records: a runner, prepared instrument or blank form
is not completion. Preserve any blocker and resume execution before claiming
the full programme has been performed.

## E2: generators, mutation and presentation

Cover multiple unions, disconnected components, shared ancestors, consanguinity,
multiple births, adoption, donation/gestation, uncertain/conflicting assertions,
selective findings, long Unicode labels and admitted count/byte boundaries.
Directed ancestry cycles are invalid; consanguineous reconnections alone are not.
Record the feature-combination strategy. No finite test suite proves all cases.

Metamorphic checks include identity-preserving renaming, permutations where order
is not semantic, a disconnected component, theme changes and canonical round trips.
Preserve explicit birth order and authored layout constraints.

Mutation receipts identify production files/operators, baseline pass, generated,
killed, survived, non-covered, invalid and timed-out mutants, plus independently
reviewed equivalences. Report raw and adjusted scores. Freeze module thresholds
prospectively after a disclosed development pilot. Critical identity, genetic-edge
and loss predicates should have zero surviving known non-equivalent mutants; this
is a bounded acceptance rule, not universal correctness. Never shrink scope after
seeing survivors to manufacture a pass.

Freeze resource budgets from development measurements on a declared host. CSS
zoom/Chromium emulation does not establish native zoom, Firefox, WebKit, screen-
reader usability or accessibility certification. Record actual engine/version,
font availability, sizes, themes and assistive checks separately.

## E4: analytical and bidirectional meaning

Project explicitly supported genetic relationships into a separate analytical
DAG with source IDs, chosen hypothesis, missingness and assumptions. Social,
legal, gestational and ambiguous genealogical claims cannot silently become
genetic edges. Unresolved alternatives yield scenarios or abstention.

For diploid autosomal tabular relationship calculations, verify founder
assumptions, ordering, symmetry, diagonal/inbreeding conventions and hand-derived
parent–child/sibling/consanguinity examples. Use maintained analytical software
as a differential comparator plus small independent oracles. Genotype-estimated
relatedness is a different quantity and cannot be inferred from a drawn family.

Any synthetic segregation example must retain subject→sample→genotype links,
assembly, phenotype/variant identifiers and provenance. PED genotype columns,
quantitative traits, full Phenopackets, FHIR and GEDCOM are distinct capabilities;
the current six-column categorical FAM and Phenopackets Pedigree component do not
establish their complete support. Report loss at field/assertion level.

Canonical records can reconstruct their display. A flat image, genotype matrix
or relatedness matrix generally cannot uniquely recover the original family
history. Image extraction would require a separate uncertainty-aware protocol
and is not necessary for this paper.

## E5: agent conditions and analysis

Image-only conditions require an admitted visual model. Text-only agents cannot
be described as picture readers. Separate graphical-only, graphical-plus-reading-
alternative and canonical-text/data conditions. Remove embedded canonical answer
metadata from graphical-only inputs and retain the exact pixels supplied.
Blinded readers receive neither reference answers nor peer ratings.

Record model/provider/revision when exposed, parameters, modality, prompts,
tools, context, randomness, retries and output schema. Repeated runs of one model
are not independent clinicians. Missing model/asset hashes remain unavailable;
do not satisfy an incompatible identity contract with invented values. A new
paid provider or data egress is not implicit in experiment preparation.

Analyse per-case and per-family-cluster errors and paired differences. Report
uncertainty intervals with sampling assumptions; account for correlated family
variants and model repetitions. Use confidence calibration only when genuine
probability outputs are available. Agent agreement and adjudication are separate
from accuracy against independent expectations. Preserve all-failure and
no-admissible-model states. Make no clinical noninferiority or human-comprehension
claim from these results.

## Reuse and reporting

Use `align` for atomised documentary source/requirement/evidence correspondence
where its real binary assertion contract applies. Its scores do not measure
clinical correctness or kinship. Reuse repository-standards evidence through a
thin adapter, not a renderer dependency. See the [pinned reuse assessment](reuse-and-journal.md).

Provisional target: **BMC Bioinformatics**, conditional on the achieved contribution
and current author requirements. Bioinformatics/Bioinformatics Advances may need
a stronger real biological application; preserve the synthetic-only boundary.
Journal of Community Genetics is less closely matched after removal of human/
community evaluation. This is editorial judgement, not an acceptance prediction.

Working title: *An executable pedigree conformance profile for reproducible
visualisation and analytical interchange: a comparative synthetic benchmark*.

One manuscript contains prior art, requirements/design, shared methods, E1–E5
results, limitations, reproducibility, licensing and an accurate ethics/data
statement. Supplements retain complete source mapping, corpus, outputs, errors,
loss reports, model receipts and rerun instructions. Agents are disclosed as
tools, not human authors or validators. Journal submission remains a separate
external action after the concrete manuscript and evidence are ready.
