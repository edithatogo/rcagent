# Pedigree domain review — repaired 0.3.0 checkpoint

## Verdict

**Approve the declared expanded drawing profile from the standards/semantic
engineering review perspective. No unresolved material finding remains in the
reviewed feature set.** This is an independent agent review, not clinical
validation, source-record verification, deployment authority, public release
approval or NSGC software certification.

The initial review is retained in `pedigree-domain-review-initial-20270101.md`.
The final source hashes, synthetic probe results and source-stability observation
are in `pedigree-domain-review-final-probes-20270101.json`. The independent
executable probes are in `pedigree-standards-final-probes.mjs`.

No production or test files were changed by this reviewer. The review used only
original synthetic records. Nine additional independent probes passed, with no
failures, and the relevant source/document hashes were unchanged throughout the
probe execution. These nine probes are separate review evidence, not additional
package-suite test cases to be added to its reported total.

## Repaired findings and executed evidence

| Requirement | Re-review evidence | Result |
| --- | --- | --- |
| Adoption positioning | One child x=864 equals the supplied adoptive-parent midpoint x=864 | Pass |
| Adoptive sibling order | Older child x=584 precedes younger x=864; their midpoint matches the adoptive-parent centre | Pass |
| Mixed-birth membership | C/E connector omits the intermediate D branch | Pass |
| Larger mixed groups | Six interleaved monozygotic subgroups; all 60 nonmember-crossing checks passed; SVG uses the segmented geometry | Pass |
| Pregnancy placement | Pregnancy x=724 equals explicitly supplied carrying person's x=724 | Pass |
| Gestational role | Generic gestation does not produce G; explicit non-genetic carrier does; the marker is inside the symbol | Pass |
| Candidate adoption | Visible candidate ?1 and matching legend; no unconditional adoption brackets | Pass |
| Spontaneous loss | Explicit deceased life observation leaves the SAB triangle unslashed | Pass |
| Trizygotic grouping | Three explicit branches; no monozygotic connector or unknown-zygosity marker | Pass |
| Multiple conditions | Four selected identities have distinct presence patterns; carrier hatching remains separate; the presymptomatic line belongs only to its stated condition | Pass |

SVG checks in these probes ran in both default and dark themes. They inspect
native SVG structure and mathematical geometry; they are not browser-layout
measurements. The existing hosted browser gate remains the authority for actual
font, viewport and clipping observations.

## Source conformance interpretation

The implementation and `docs/symbol-profile.md` consistently distinguish:

- The NSGC 2008 baseline, 2022 revisions and 2025 corrections.
- Original geometry implementing the referenced pedigree conventions.
- Project schema/DSL choices, explicit foster/social styles, temporal episodes,
  candidate-parentage identities, polyzygotic generalisation and molecular text.
- Source observations versus biological, diagnostic or risk inference.

The reviewed repairs address the important correction-linked rules: explicit
non-genetic G rather than S or missing-edge inference; actual donor status for D;
ectopic slash; modern carrier presentation; adoption and pregnancy placement;
and condition-local presymptomatic interpretation. Original source plates are
not redistributed or adapted. Labels and legends retain the chosen visual
mapping rather than presenting it as an official NSGC machine schema.

No-children and infertility remain explicitly supplied reproductive-history
observations; neither automatically erases or prohibits prior/adoptive children.
An aggregate count cannot silently substitute for an affected individual or an
identified parent, partner, proband, consultand or multiple-birth member.

## Documentation and scope checks

The README, grammar contract, symbol profile, interchange/admission documentation
and machine contract were read. They accurately retain these boundaries:

- Canonical JSON preserves admitted records; reduced formats disclose losses.
- PLINK .fam is explicitly six-column categorical pedigree/sample exchange, not
  genotype-bearing PED/MAP support.
- Phenopackets exchange is its v2 Pedigree component, not a full Phenopacket.
- External sex values and parental slots are explicitly mapped, not derived
  from drawn symbols, gender or partner relationships.
- Clinical admission is a default-denied host interface. Tests labelled clinical
  contain synthetic placeholders. The interface supplies no clinical, privacy,
  consent or deployment decision of its own.
- SVG accessibility and metadata preserve the complete canonical source, making
  the host's disclosure/retention responsibilities material and visible.
- Calculations, EHR retrieval, frozen-embryo-storage symbols, clinical validation
  and public release remain separate capabilities or decisions.

The machine contract still said verification was pending at this review's source
checkpoint. The integration owner may reconcile it with actual final hosted and
receiving evidence; this review alone does not close those gates.

## Review limitations

The reviewer had access to the same project context as the implementation agents,
so this is a separately executed agent review with correlated-error limitations,
not an independent human clinical evaluation. The synthetic probes discriminate
the reported defects and several nearby cases. They do not establish all possible
pedigree layouts, every future standard revision or real-record accuracy.

The primary references and initial source mapping are retained in the initial
review. The definitive reviewed bytes are the SHA-256 map in the final JSON
receipt. Any later change to those source files requires scoped reassessment.
