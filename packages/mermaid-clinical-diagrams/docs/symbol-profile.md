# Pedigree symbol and relationship profile

This document specifies the bounded renderer's interpretation of supplied
pedigree data. The examples in [the independent domain cases](../test/domain-cases.mjs)
are original synthetic material. Their expected people, relationships, roles and
condition states were authored independently of the parser and renderer.

## Sources, status and rights

The project profile `nsgc-pedigree-2008-2022-2025corr` identifies a source bundle,
not an NSGC-issued machine schema or a claim of complete conformance:

- [NSGC 2008 nomenclature update](https://doi.org/10.1007/s10897-008-9169-9).
- [NSGC 2022 focused practice resource](https://doi.org/10.1002/jgc4.1621).
- [21 March 2025 correction](https://doi.org/10.1002/jgc4.2020), including corrected
  figures 1–3 for identity symbols, clinical annotations and relationship lines.

The [official NSGC resource index](https://www.nsgc.org/Research-and-Publications/Practice-Guidelines-Practice-Resources)
lists both the focused resource and its correction. These are professional
nomenclature resources. They do not certify software or establish clinical-data
admission or operational approval.

The implementation uses original SVG primitives and original synthetic families.
It does not include or adapt the source figure plates. The correction's published
figures carry CC BY-NC-ND terms; that licence does not become the software licence.
The source-to-symbol rules below record conventional meanings and the project's
supported subset, not a reproduction of the published tables.

## Supported symbol rules

The corrected source uses square, circle and diamond forms, with gender and
assigned-sex annotations treated separately. It distinguishes a proband's arrow
with `P` from a consultand's arrow; deceased individuals have a diagonal slash.
Consanguinity uses two relationship lines. The source also requires interpretable
shading and left-to-right birth order when that order is known. Those conventions
are implemented only where corresponding data are explicitly supplied.

| Supplied contract field | Renderer obligation | Inference prohibited |
| --- | --- | --- |
| `displaySymbol` | Draw exactly the supplied square, circle or diamond | Inferring sex, gender, chromosome complement, parental role or clinical state from geometry |
| `gender`, `sexAssignedAtBirth` | Preserve separate supplied status/value/source observations in the reading alternative and applicable annotations | Overwriting a supplied shape or deriving one observation from the other |
| `probandId` | Arrow with a visible `P`; role stated in the reading alternative | Inferring a diagnosis, affected state or reason for ascertainment |
| `consultandId` | Distinct consultand role, without converting it to proband | Assuming the person is affected |
| Both role IDs identify one person | Preserve both roles; one proband-marked arrow may serve the combined case | Rejecting coincident roles or dropping either role |
| `lifeStatus: deceased` | Slash from lower left to upper right, with supplied status in text | Deriving cause, date or age at death |
| `shadingFinding` | An exact selected finding label controls fill; all other findings remain readable | Treating another finding or the proband role as selected-condition presence |
| Selected finding `present` | Apply the selected-condition fill and name its meaning in a legend | Extending the finding to relatives |
| Selected finding `absent`, `uncertain`, `unknown`, or missing | Keep those states individually readable; do not fill as present | Treating missing data as an assessed negative |

The model permits a supplied symbol that differs from what an observer might
expect from the observation text. That preserves user-authored data; it is not an
automatic standards-conformance decision. A project legend must identify this
explicit-shape contract. The renderer performs no clinical interpretation.

## Relationship and layout rules

Unions and genetic parentage are independent records. A two-member union permits
a relationship line, but it never supplies a child. A shared descent junction is
justified only by explicit parentage. If only one member has supplied parentage,
the descent must originate from that individual. Two parents associated with
different unions must not manufacture a new partnership or connect their partners
to the child. Each declared identified person appears once.

Each null-parent row is a separate unidentified parent slot. Repeated slots must
not become a shared invented person. Uncertain genetic parentage is explicitly
identified as uncertain. It must not use an unlabelled adoption convention:
corrected NSGC figure 3 reserves dashed adoptive descent and brackets for adoption.

Consanguinity is displayed only when supplied as present. An unknown declaration
does not justify a double line. Valid reconnecting ancestry must be retained;
directed ancestry cycles remain invalid. No kinship coefficient is calculated.

The renderer positions each known parent above its child. Supplied `birthOrder`
is relative ordering metadata, not a date or inferred age. Its applicable
sibship and any conflicts must be explicit. It must not be globally unique
across unrelated families or separate complete genetic-parent sets. Incomplete
parentage must not silently establish full-sibling identity. When order is not
supplied, stable presentation order does not claim known chronology.

Long labels and disconnected branches are ordinary accepted cases. The layout
must reserve readable space and contain its output within the declared canvas.
Testing checks geometric bounds and relationship memberships, rather than merely
the existence of an SVG image.

## Reading alternative and acceptance

The SVG includes a title and a complete document description. The reading
alternative preserves person IDs and labels, supplied observations and findings,
life status, both roles, unions, every parentage row, unknown slots, certainty,
source identities and references, the selected shading meaning, and declared
ordering. Colour alone is insufficient for a role, condition or relationship.

Independent acceptance covers core families, role overlap, partial and split-union
parentage, half siblings, consanguinity, unknown slots, all selected-finding states,
legacy 0.1.0 documents, Unicode and long labels, and explicit unsupported cases.
Dedicated geometric regressions cover a sibling whose partner has deeper ancestry,
skipped-generation routes beside unrelated people, intergenerational unions and
maximum-length identifiers. Assertions inspect glyph attachments, unrelated
person/text-box intersections, generation and birth-order constraints, deceased
slash direction, double consanguinity lines and visible text baselines.
Runtime acceptance additionally requires actual registered Mermaid parsing and
rendering, repeated/interleaved diagrams and the qualified browser themes and
viewports. A passing data-model test alone does not meet those gates.

## Unsupported nomenclature

Twins and zygosity, adoption and fostering, pregnancy/loss, donor and gestational
relationships, detailed carrier/molecular glyphs and condition-partitioned symbols
remain outside this initial renderer contract. Their fields are rejected rather
than converted to ordinary genetic parentage. The 2025 reproductive corrections
remain recorded for their future implementation; this plugin does not claim to
render them. PED/Phenopackets interchange and clinical calculations are also
outside the bounded renderer. Completing this subset does not imply complete
NSGC nomenclature support or clinical validation.
