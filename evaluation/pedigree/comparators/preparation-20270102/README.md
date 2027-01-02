# CM01.11 comparator and corpus preparation

This is lane C's **source, licence, corpus and comparison-design preparation** for
Track 18, CM01. It does not execute or complete E3/E5. The implementation slot was
requested in [PR #386](https://github.com/edithatogo/rcagent/pull/386#issuecomment-8301883618);
no affirmative allocation or accepted CM01.9/10 receiving identity had been
received when this preparation was frozen.

The parent programme is the [single-publication protocol](../../../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/protocol.md),
delivered by PR #386 at `5f4bc0cffb901cb0b666224dc27ca46ec7719128`.
D owns integration, shared contracts, Conductor records and merge order. A and B
retain their production implementation lanes. This change adds only the C-owned
preparation directories and its standalone source-topology utility.

## What is prepared

| Item | Executed preparation result |
| --- | --- |
| Priority sources | Four exact source commits and licence evidence |
| External fixture intake | 54 explicitly fictional pypedigree PED files; all bytes match upstream Git blobs |
| External input bytes | 16,886; 52 distinct file contents |
| Figure accounting | 47 nonempty PED/PNG basename pairs in source metadata; no PNGs copied or admitted as truth |
| Topology parsing | 53 accepted files, 55 family-ID instances; one malformed negative fixture retained |
| Exact topology groups | 24, ignoring names, sex/annotation variants and parent-slot order |
| Consumed trio closure | 11 family instances, all development-only |
| Original common-task candidates | Six explicitly authored families, 12–17 represented people |
| Overlap checks | 423 exact whole-topology comparisons against imported/consumed cases and each other |
| Original candidate admission | Zero admitted to held-out scoring; required exclusion catalogues are incomplete |
| Prospective common comparison | 6 cases × 5 tools = 30 planned slots; 3 repetitions = 90 planned attempts |
| Complete-capability catalogue | 52 atomic tasks × 5 tools = 260 cells; every execution outcome is `not_run` |
| New E3 comparator executions | 0 |
| New E5 reader/scoring/adjudication executions | 0 |

The common cases have no match in the **checked** catalogue. That is not proof
of independent template ancestry, novelty or full held-out eligibility.
All external fixtures are assigned to development. None is promoted to a
held-out example because it has a different name, sex code, phenotype, annotation,
row order or image.

## Files and evidence

- [Source and licence records](comparator-sources.json),
  [live source-head observations](source-head-observations.json),
  [asset-level fixture manifest](sources-manifest.json), and
  [rights and provenance](licences-and-provenance.md).
- [Exact topology inventory](topology-inventory.json), including every rejected
  file, source hash, family instance, group and pilot exclusion.
- [Common-case candidates](corpus/common-candidates.json),
  [consumed E3 provenance](corpus/consumed-e3-provenance.json), and
  [bounded overlap audit](corpus/overlap-audit.json).
- [Comparison design v1](comparison-design-v1.json),
  [task-by-tool catalogue](capability-matrix.csv), and
  [all planned common slots](planned-common-slots.csv).
- [Historical reconciliation](historical-reconciliation.json). Historical results
  keep their original implementation, endpoint and study scope.
- [Preparation utility](../../../../packages/mermaid-clinical-diagrams/qualification/comparison/README.md)
  and [retained first-attempt failure](attempts/preparation-v1-header-detection/receipt.json).
- [CM01.12 coordination boundary](../../agent-interpretation/preparation-20270102/README.md).

## Two distinct comparisons

The **common-task comparison** measures verbatim short identities and explicit
parent endpoints on inputs whose parent identities are all supplied. It does not
require unrecorded sex, unknown parent creation, affectedness inference or a
social/gestational relationship to be converted into a genetic edge. A source
support claim is only an eligibility candidate; the runtime, profiles and actual
output must still be qualified. Two tools using the same input does not make
their rendered outputs semantically equivalent.

The **complete-capability comparison** retains the full 52-task denominator,
including supported, limited, unresolved, excluded, failed and unavailable cells.
The catalogue includes comparator-native capabilities: graphical and text
editing; separate CanRisk and legacy BOADICEA profiles; numerical phenotypes and
scalar annotations; analytical methods; family selection and within-family
pruning. These context/analytical endpoints remain separate from E3 graphical
accuracy. This is a complete accounting of the frozen catalogue, not a claim to
enumerate every feature of every tool. No omnibus ranking is planned.

The design was refined from 47 draft tasks to 52 before any comparator/model
execution, because the source review identified mixed scopes. The amendment is
recorded in the design. A separate **execution freeze** must bind accepted
CM01.8/9/10 identities, task-specific synthetic challenge cases, conversions,
runtimes, renderer, seed, resource limits, oracle version and exact commands.
This preparation freeze is not that admission receipt.

## Independence and loss rules

The topology utility examines supplied identity/parent columns only. It treats
parent columns as source assertions for grouping, not a biological conclusion.
It does not call production or comparator code, render a pedigree, execute a
benchmark, invoke a model or score a reader.

Directed adjacency and represented versus referenced-only nodes are preserved.
Colour refinement only prunes an exact bijection search; it never substitutes a
colour/hash match for isomorphism. Search-budget exhaustion raises an error.
Whole-topology equality is only one leakage check: declared generator ancestry,
minimized/stress variants and conceptual template derivations must also share a
partition. Adding a disconnected person is not sufficient evidence of an
independent lineage.

The imported fixtures and the 12 historical E3 cases are consumed-development
exclusions. The historical 12 cases contain 13 family-ID instances; those counts
must not be conflated. The original candidates must still be checked against
CM01.9 stress/generator/minimized cases, all production-development lineages and
the existing E5 coordinator's catalogue. E5 answers remain withheld.

For actual comparisons, source assertion preservation and rendered graphical
errors require separate, equivalent endpoint receipts. Layout aliases do not
automatically constitute extra source people. Generated missing parents, inferred
roles/sex and lost fields must be recorded. Unsupported semantics and unmeasured
geometry cannot be reported as successful preservation or zero graphical errors.
Failures may have multiple causes while each planned slot has one primary state.
All original failed attempts, retries, timeouts, abstentions and exclusions remain
in the denominator.

## Historical executed evidence retained

The earlier research branch was read at immutable
`21d19dd9bed30e2a89f09c41786cf41c7e2513dd`; it is another owner's work and was not
edited. Its E3 study contains 12 cases, 36 case/tool slots and 108 primary cold
attempts:

| Historical tool | Common cases | Boundary cases |
| --- | --- | --- |
| rcagent 0.3.2 standalone | 6/6 passed | 6/6 passed |
| pypedigree | 6/6 passed | 6/6 passed after retained scoring repair |
| ped_draw | 6/6 passed | 2/6 passed; 3 failed; 1 execution error |

These are the earlier study's actual narrow endpoints, not the new four-priority-
comparator experiment. Its source-model, SVG structure/glyph checks and additional
ped_draw parent-edge checks were not a uniform full rendered-semantic oracle.
Do not promote these counts into a comparative graphical-accuracy ranking,
integrated 0.4 qualification or completion of the new E3 catalogue.

The pypedigree repair corrected the scorer's treatment of layout aliases;
it was not a pypedigree defect. Earlier missing timing-tool, interrupted execution
and first-cousins timeout attempts remain in the original archive. Historical
E5 v2c preparation recorded eight families, 26 questions and zero reader
submissions. It supplies no actual E5 recovery, agreement or adjudication result.

## Preparation failure retained

The first inventory recognized only one header spelling and misread four header
aliases as people. It produced an invalid 59-instance/25-group inventory.
The exact initial utility, invalid output and failing regression logs are retained
under `attempts/preparation-v1-header-detection/`. The repaired reader recognizes
the explicit source header forms and yields 55 instances/24 groups. No comparator
or model result was changed by this preparation repair.

## Receiving and remaining gates

1. D allocates an implementation slot and supplies accepted CM01.9/10 receiving
   identities plus the authoritative CM01.8 notation contract.
2. Reconcile the existing research/E5 coordinator and union all consumed-template
   and lineage exclusions before admitting any held-out cases.
3. Bind and freeze every executable profile, challenge case, independent oracle,
   dependency/runtime, resource budget, conversion loss and command.
4. Execute paired common tasks and the declared capability tasks. Preserve all
   planned slots, all attempts, errors, unsupported/unavailable cells and losses.
5. Run CM01.12 only with verified visual/text modalities, withheld answers,
   fresh reader contexts, blind scoring and separate adjudication.
6. Receive actual E3/E5 receipts through D's compatible evidence adapter. E1–E5
   remain one eventual manuscript and supplement. Merge, package release,
   manuscript submission and clinical deployment are distinct decisions.

All input families in this preparation are synthetic. No recruited participants,
clinical records, new ethics application or paid provider were used. Agent
engineering review is not human clinical or community validation.
