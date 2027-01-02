# Pedigree symbol and relationship profile

## Source hierarchy and rights

The profile `nsgc-pedigree-2008-2022-2025corr` is project-owned. Its source order is
[Bennett et al. 2008](https://doi.org/10.1007/s10897-008-9169-9),
[Bennett et al. 2022](https://doi.org/10.1002/jgc4.1621), then
[French et al. 2025 correction](https://doi.org/10.1002/jgc4.2020).
The latter corrects reproductive nomenclature as well as figure details.
These resources do not certify software or authorise patient-data use.
Original SVG geometry implements the recorded conventions. No publisher figure
plate is copied or adapted; the correction's CC BY-NC-ND artwork licence is not
the Apache-2.0 software licence.

The [versioned application profile](normative-profile-v1.md) separates canonical
validity from source-assertion diagnostics, rendered geometry and clinical truth.
Its machine-readable source-to-rule map is
[notation-profile-v1.json](../qualification/notation-profile-v1.json).
Preserving a supplied symbol does not certify that it follows the notation
recommendation. The optional assessor reports conflicts without changing source;
it never converts unknown findings into globally unaffected status.

## Source-to-implementation matrix

| Feature | Source baseline | Implementation rule |
| --- | --- | --- |
| Display and identity | 2022, sections 4.2–4.4 | Supplied square/circle/diamond; gender and assigned-sex observations stay independent |
| Proband / consultand | 2008 / corrected figures | Arrow with P / distinct unlettered arrow; preserve coincident roles |
| Deceased | 2008 | Lower-left to upper-right slash on an ordinary person glyph |
| Evaluation / grouped counts | 2008 / corrected figures | Supplied asterisk; count or n; no affected-person aggregation |
| Partners / consanguinity | 2008 | Supplied partner line; explicit consanguinity adds a second line |
| Ended relationship | 2008 | Visible break plus supplied status/date text |
| No children / infertility | 2008 | One / two terminal bars from the stated person or union |
| Multiple births | 2008 / corrected figure 3 | Shared birth origin, explicit zygosity and a connector restricted to monozygotic members |
| Sibling order | 2008 | Honour supplied order within declared family grouping; no inferred chronology |
| Adoption | Corrected figure 3 | Brackets, dashed adoptive descent, separate solid genetic links; prioritise adoptive placement |
| Gestational carriage | 2025 correction | G requires explicit non-genetic carrier status; absence of a genetic edge is insufficient |
| Donation | 2025 correction | D requires an actual supplied donor role; intended parenthood does not establish donation |
| Pregnancy / outcomes | 2008 / corrected figure 4 | P; SAB triangle; TOP slashed triangle; ectopic slashed triangle plus ECT; stillbirth ordinary glyph with slash/SB |
| Carrier findings | 2022, section 4.5 | Distinct condition/result presentation; no historical central carrier dot |
| Presymptomatic finding | Corrected figure 2 | Explicit vertical marker scoped to its selected condition |
| Multiple findings | 2022, section 4.5 | Named partitions and a legend; keep carrier, manifestation and missingness separate |

A generic death observation must not add a termination-style slash to a
spontaneous-loss triangle. Pregnancy outcomes own their special glyphs; all
supplied life/outcome observations remain readable. Unknown or hypothetical
adoption does not acquire an unqualified adopted marker. D/G markers require
reported roles, and per-child relationships remain independently readable.

## Project mappings and extensions

The canonical schema and DSL are project designs, not an NSGC machine schema.
Foster and social relationships use explicit labelled dotted/dash-dot paths.
Alternative hypotheses have visible candidate identities and retain separate
scenario validation. Temporal episodes, partial dates, molecular-result strings,
polyzygotic groups and explicit mixed-group records add structured annotations
without claiming new NSGC symbols. No frozen-embryo-storage symbol is invented.

The four selected condition sectors have explicit clockwise identities. Their
presence patterns are solid, horizontal stripes, vertical stripes and crosshatch;
carrier status adds independently identified diagonal hatching. Presence,
carrier and clinical observations are independent; all findings remain in text
and metadata. Open, uncertain, unknown and not-recorded states stay distinct.
Colour alone must not carry condition meaning. The symbol profile does not infer
identity, reproductive roles, genotype, phenotype or biological relationships.

## Relationship integrity and accessibility

Every person appears once. Unions and parentage are independent. A family descent
junction requires explicit compatible genetic parents; missing parentage never
creates another parent. Null slots retain distinct relationship IDs. Additional
contributions, adoption and gestation retain their typed edges. Parentage
hypotheses do not create established ancestry or force a preferred alternative.

The renderer reserves space for the complete reading alternative: supplied
identity observations, every relationship and certainty, source references,
findings, dates, ages, outcomes, episodes, molecular strings and selected display
meaning. SVG embeds the full canonical source. Clinical host admission therefore
covers metadata and accessibility as well as visible output.

## Independent acceptance

The independent domain matrix, synthetic counterexamples and expanded tests cover
glyph identity, birth-group membership, subgroup connectors, adopted and gestated
placement, source-preserving annotations, mutually exclusive hypotheses, exact
interchange mappings and default-denied clinical paths. Node checks do not replace
hosted browser measurement or source review. Exact executed results, source hashes,
review findings and protected receiving belong in the
[received Conductor increment](https://github.com/edithatogo/rcagent/blob/a3a3da25ccfc9b2c3b10b8c3e7d925d1856e795a/conductor/tracks/investigation-representations_20261130/pedigree-expansion-20270101.md).
Clinical validation and public release retain separate authority.
