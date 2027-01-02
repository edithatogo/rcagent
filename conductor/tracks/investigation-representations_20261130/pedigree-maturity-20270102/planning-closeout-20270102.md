# Pedigree planning closeout and execution handoff

Date: 2 January 2027 (Australia/Brisbane).

## Closed scope

The owner requested incorporation of the assessment recommendations and closure
of this planning conversation. The recommendations are already registered in
[programme.json](programme.json), [requirements.json](requirements.json) and
[protocol.md](protocol.md): CM01.7–CM01.14, 30 prospective requirements and five
experiments feeding one publication. The standards, tool, dataset and reuse
registries remain the detailed source records.

This closes assessment, planning and handoff only. It does not close runtime
findings, milestone acceptance, E1–E5 execution, release, upstream acceptance,
journal submission or clinical deployment. Preserve their evidence-dependent
states and historical receipts. The one-case/eight-assertion-group development pilot
remains development evidence, excluded with all variants from held-out E1–E5.

## Existing execution ownership

| Lane | Responsibility |
| --- | --- |
| A | CM01.7 native integration, then CM01.9 qualification after contract receiving. |
| B | CM01.8 notation/conformance contract, then CM01.10 analytical interchange. |
| C | CM01.11 corpus and comparator preparation; later admitted E3/E5 execution through available implementation slots. |
| D | Sole shared-record and receiving integrator; compatible Align/evidence reuse; CM01.13 one-paper synthesis and CM01.14 distribution/maintenance. |

Use the existing [parallel prompts](parallel-prompts.md). Retain the limit of
two implementation lanes plus one integrator. Additional research and review
must not take over shared schemas, workflows or another lane's branch.

### Contract dependency clarification

CM01.8 is a deliverable produced by lane B and received/frozen by lane D.
The planning requirements and existing 0.3.2 contract are inputs; their presence
does not establish completion of that new notation contract. Its handoff needs
versioned source-to-rule mappings, profile/applicability decisions, independent
positive/negative cases and review/execution evidence.

Lane A can complete CM01.7 and prepare non-overlapping qualification work.
CM01.9 acceptance waits for the admitted CM01.8 contract. Coordinate that
producer/consumer dependency through B and D; do not ask the owner to locate an
artifact that the programme has assigned an implementation lane to produce.

## Recommendation clarifications retained for execution

- Build a proposed application profile and executable conformance suite first.
  Ontology development requires explicit semantics, competency questions and
  mappings. No recognised-standard or external-endorsement claim follows from
  agent agreement.
- Reduced categorical FAM and Phenopackets Pedigree-component interchange exists.
  Numerical kinship/inbreeding projections and the synthetic genomics
  demonstration remain subject to their own implementation and qualification.
  Use supplied genetic assertions under declared hypotheses/assumptions, not
  assumed independently confirmed biological facts. Reduced matrices/images
  do not have a guaranteed unique pedigree inverse.
- Qualify compatible Align/repository-standards adapters offline. Existing
  models_lang D03 intake profiles and functional records do not establish
  pedigree or visual-model qualification. Do not invent model hashes or edition
  partitions to satisfy unrelated contracts.
- Preserve all five experiments, negative results, unsupported cases and losses
  in one publication. Use original/verified synthetic families and disclosed
  agents; no additional human participants, new ethics application, real-family
  data admission or new paid provider is introduced.
- BMC Bioinformatics remains the provisional target; confirm its actual
  submission category before drafting. Both
  [Bioinformatics](https://academic.oup.com/bioinformatics/pages/author-guidelines)
  and [Bioinformatics Advances](https://academic.oup.com/bioinformaticsadvances/pages/author-guidelines)
  restrict prompted manuscript drafting by LLMs while permitting specified,
  disclosed research/evaluation/code assistance. Recheck the selected journal's
  policy before manuscript preparation. A journal's real-data preference does
  not authorise expansion of this synthetic-only programme.

## Dated receiving snapshot

At the closeout inspection on 2 January 2027, master was
`207062da57d4df0cab83016afb815945d62142d7`.
[Programme PR #386](https://github.com/edithatogo/rcagent/pull/386) was open at
`4e0cdf234dd07ef649bba0189ef6ed601071409e`, with protected receiving owned by D.
[Lane A PR #388](https://github.com/edithatogo/rcagent/pull/388) was open at
`cbb7205ab7f0e1684ea8086a855a4a0b36425ee0`.
These are observations, not permanent current-head declarations or acceptance.

D receives this small documentation handoff through its existing ownership,
reconciles current heads and checks, and continues the registered programme.
This planning chat does not create another receiving integrator, change runtime
code or reset live execution records.
