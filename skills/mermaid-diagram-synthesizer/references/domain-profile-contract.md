# Versioned domain-profile planning contract

## Purpose and ownership

The [planned domain registry](domain-profiles.json) records the clinical and
medical profiles owned by Track 18's
[programme](../../../conductor/tracks/investigation-representations_20261130/clinical-medical-programme-20261231.md)
and [machine registry](../../../conductor/tracks/investigation-representations_20261130/clinical-medical-programme.json).
It keeps a proposed domain contract separate from an implemented Mermaid type.
The twelve received external types remain in
[implementation-catalogue.json](implementation-catalogue.json); their independent
registration, file, example, rendering and execution requirements are unchanged.

An existing engine can have a planned clinical profile. Equally, a profile can
remain planned while its separate programme leaf has a partially implemented
model or validator. Neither situation establishes a renderer, upstream support,
clinical qualification or operational admission.

## Registry schema version 1

The dependency-free [inventory helper](../scripts/domain-profile-inventory.mjs)
validates the following exact fields. An unexpected field fails metadata
inventory rather than becoming an unreviewed extension to the contract.

| Object | Required fields and meaning |
| --- | --- |
| Registry | `schema_version=1`, `repository=edithatogo/rcagent`, exact `programme_document` and `programme_registry` paths, and `profiles`. The programme paths are navigation bindings, not verification of those files' content. |
| Profile | Unique current `id`, positive integer `revision`, `title`, `state=planned`, `route`, `target_runtime`, `source_basis`, `required_semantics`, `unsupported_semantics` and `acceptance_cases`. Preserve historical revisions in Git rather than duplicating one current profile ID. |
| Source | Profile-local `id`, absolute HTTPS `url`, explicit `edition`, `role`, declared `review_status` and `corrects`. Roles are `primary`, `correction` and `implementation`. Review states are `reviewed`, `metadata_only` and `not_reviewed`. |
| Correction | `role=correction` and `corrects` naming a primary source in the same profile. Other source roles require `corrects=null`. Retain the original edition and its correction together. |
| Planned acceptance case | Profile-local `id`, discriminating `purpose`, `expected` outcome and nonempty `source_refs` resolving to the same profile's source bundle. Expected outcomes are `accept`, `reject`, `preserve` and `render`; these describe a future case, not an execution result. |

Routes are `new_type`, `native_profile`, `existing_extension` and `deferred`.
`target_runtime` records the intended runtime boundary and outstanding
compatibility work; it is not a tested version assertion. IDs use lower-case
letters/digits separated by hyphens. Lists must be nonempty and bounded: at most
32 profiles, 32 sources per profile and 64 semantics or acceptance cases per list.
Duplicate source IDs, acceptance-case IDs and exact semantic-list entries fail
explicitly. The helper does not identify the same publication registered under
different source IDs.

Changing a standard edition, correction set, supported meaning or expected
outcome requires a profile revision and review of affected fixtures. A new
schema version is required before adding implementation or qualification states
to this planning contract. Actual implementation and evidence remain in the
owning programme leaf and their existing evidence contracts.

## How the existing audit reports profiles

`audit-implementations.mjs` exposes `profile_inventory` separately from the
twelve-type `inventory`. It records the registry's content hash and includes
the registry, helper and this contract in the existing skill source snapshot.
It also binds the running helper's content hash to the target checkout before
executing package gates.

A passing profile inventory establishes field shape, revision declarations,
unique identities and supplied reference consistency. It does not fetch or
assess the cited sources, execute the planned cases, inspect their eventual
fixtures, validate a domain model or qualify a clinical diagram. Every profile
retains `execution=not_run` and `domain_acceptance=not_established`, even when
the existing diagram package passes its engineering gates. Sources whose
declared review state is incomplete remain visible in `sources_requiring_review`.

A historical target with no profile registry, helper, contract or auditor import
is reported as `not_applicable`. This permits its original source inventory;
it does not permit a new auditor to execute a mismatched historical checkout.
A target declaring current profile support must contain its helper, this
contract and a valid registry. All three must be nonempty bounded source files.
Missing source components or malformed current metadata make the overall audit
incomplete, including in source-only mode.

## Turn a profile into an implementation

1. Freeze the source bundle, profile revision, declared semantics, exclusions and
   independent expected models before choosing a parser or layout. Test an
   existing native/profile route against the same information requirements.
2. Give every planned acceptance case an original synthetic input and a literal
   expected model, relation, number or layout invariant. The production parser,
   renderer or formatter must not generate its own expected answer. Preserve the
   profile/source identifiers with the fixture and execution receipt.
3. Keep distinct data meanings explicit in the model and reading alternative.
   Missing information remains unknown. Layout order, glyph choice and colours
   must not introduce an unstated relationship, finding or probability.
4. Test actual source parsing, semantic validation, projection and rendering as
   separate layers. For a plugin, use the chosen runtime's public registration
   contract and qualify it there; Mermaid 12 external definitions do not establish
   Mermaid 13 plugin compatibility.
5. Add exact expected fixture identities to the owning execution matrix. The
   existing twelve-type, 24-render and 173-cases-per-browser-project gates remain
   intact until a reviewed implementation deliberately changes their scope.
   A total test count alone does not establish coverage of the new semantics.
6. Record software/model, renderer, hosted execution, domain review and upstream
   receiving separately. Planned profiles are never added to the implemented
   catalogue to satisfy a feature count.

## Pedigree source and acceptance requirements

The initial pedigree profile must retain the NSGC 2022 practice resource and
the [2025 correction](https://doi.org/10.1002/jgc4.2020) as one versioned source
bundle. At least one acceptance case must explicitly reference the correction;
the checked-in registry regression enforces that relationship.

The correction distinguishes gestational carriage from egg contribution,
repairs the corresponding `G`/`D` annotations and restores a missing slash in
the ectopic-pregnancy symbol. A gestational carrier can be genetically related
to the intended parent; absence of egg contribution must not be translated
into absence of all genetic relatedness. Bind the corrected symbol meanings
to original synthetic fixtures. Link to the publication rather than copying
or adapting its figure plates into this repository.

The first model and renderer contract must separately exercise person identity,
parentage, partnership/union, gestation, gamete contribution and declared
clinical attributes. Test multiple unions, shared ancestors, explicit unknowns,
repeated person references and unsupported constructs without inferring missing
parents, biological relationships, carrier status or recurrence risks. Freeze
the exact supported subset before promising complete pedigree or genogram
coverage. A clinically meaningful glyph must have an equivalent textual meaning.

## Domain distinctions that need their own fixtures

| Candidate | Concrete distinction to preserve |
| --- | --- |
| Cohort and study flow | Participants, records, reports and studies have different counting units. Exclusions, duplicates, repeat observations and overlapping analysis groups cannot share an unconditional conservation rule. CONSORT and PRISMA need distinct versioned profiles. |
| Clinical course | Points, activity durations, uncertain occurrence windows and unknown times are different objects. Existing D2 occurrence windows must not become duration bars; occurrence, recording and recipient availability remain separate clocks. |
| Decision analysis | Chosen alternatives, chance branches and terminal outcomes have distinct meanings. Conditional probabilities, costs/utilities, cycle lengths and supplied assumptions must survive projection. An event tree is not automatically a decision model. |
| SBGN pathways | Select a named language and bounded subset. Consumption, production, modulation and compartment membership have different endpoint and glyph rules. A causal-loop arrow does not substitute for a biochemical reaction. |
| Coronary schematic | Declared vessel identity, branch topology, laterality and projection remain explicit. A schematic does not infer patient anatomy or lesion severity. |
| Left-ventricular polar map | Preserve the adopted segment model, index/orientation and supplied measurement units. A coloured sector does not establish viability, ischaemia or a quantitative threshold. |
| Body map | Surface, laterality, viewpoint and region identity remain explicit; position on an illustrative outline is not a measured anatomical coordinate. |
| Cortical homunculus | Separate a teaching schematic from individual functional localisation; preserve declared ordering and variation. |
| Gene/variant tracks | Declare reference assembly/accession, strand and coordinate convention. Zero-based half-open intervals and one-based closed intervals need discriminating conversion fixtures. |
| Compartments | Distinguish state/stock identity, directed transfer, rates, units and boundary conditions. Structural layout does not establish a solved or calibrated physiological model. |

These are specification requirements. This inventory increment supplies no
clinical renderer, patient-data pathway, inference model or standard-conformance
claim. The programme owns each concrete implementation and its evidence.
