# Pedigree domain review — initial implementation checkpoint

This is an independent agent engineering review of the developing 0.3.0 working
tree. It is not clinical validation or a final acceptance receipt. No production
or test files were changed by this reviewer. Original synthetic Node probes were
executed for adoption placement, mixed-multiple-birth connectors and adoptive
sibling ordering.

## Source baseline

- S08: Bennett et al. 2008, DOI 10.1007/s10897-008-9169-9, Figures 1–2.
- S22: Bennett et al. 2022, DOI 10.1002/jgc4.1621, sections 4.2–4.5.
- S25: French et al. 2025 correction, DOI 10.1002/jgc4.2020, corrected Figures 2–5.
- PP2: https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html
- PPS: https://phenopacket-schema.readthedocs.io/en/stable/sex.html
- FAM: https://www.cog-genomics.org/plink/1.9/formats#fam

Primary PDFs and their figures were inspected. No source figure is copied into
the implementation or this review. S25 is CC BY-NC-ND; the software needs its own
original geometry and linked attribution.

## Implementation-to-source matrix

| Requirement | Source | Owning implementation | Initial review result |
| --- | --- | --- | --- |
| Explicit display, gender and assigned-sex observations | S22 | schema, annotations | Separate supplied fields; no inference observed |
| Carrier/manifestation distinctions | S22 4.5 | glyphs, annotations | Independent observations; carrier hatching; no carrier dot |
| Multiple-condition identity | S22 4.5 | glyphs, annotations | Fixed-sector identity is a project mapping; document it explicitly |
| Condition-local presymptomatic marker | S25 Fig. 2 | glyphs | Local vertical segment present in inspected code |
| Pregnancy P | S25 Fig. 4 | renderer | Supplied ongoing outcome marker present |
| SAB/TOP/ECT distinction | S08/S25 | renderer | Must fix generic death slash on SAB; ECT-specific slash present |
| Stillbirth | S08/S25 | renderer | Ordinary shape, slash and SB implemented |
| Donor identity | S25 Fig. 5 | renderer | Explicit donor relation required; placement is outside symbol |
| Gestational-carrier identity | S25 correction | model, renderer | Must fix inference from missing genetic linkage |
| Pregnancy placement | S25 Figs. 4–5 | layout | Must centre on supplied carrier where applicable |
| Adoption brackets and line kinds | S08/S25 | renderer | Solid genetic/dashed adoptive present; candidate-only adoption must not create factual brackets |
| Adoption placement | S25 Fig. 3 | layout | Reproduced failure to place child under adoptive parents |
| Multiple-birth branches | S08/S25 | layout | Common origins and explicit zygosity retained |
| Mixed monozygotic subgroups | S25 plus explicit project extension | layout | Reproduced connector crossing a nonmember branch |
| Trizygotic births | S25 Fig. 3 | schema, parser | Missing from initial enum; parser owner notified |
| Supplied sibling order | S08/S25 | layout | Genetic order handled; adoptive order regression reproduced |
| Ended relationship | S08/S25 | renderer | Actual break implemented; named episode details retained in text |
| Evaluation and aggregate counts | S08/S25 | renderer, validator | Asterisk/count/n present; aggregate identity roles restricted |
| No-children/infertility observations | S08/S25 | renderer | One/two terminal bars; these are assertions, not inferred reproductive facts |
| Foster/social/hypothesis/episode annotations | Project extension | model, renderer | Keep explicit labels; candidate parentage must be visibly distinct |
| Interchange | PP2/PPS/FAM | interchange | Review separately against explicit mappings and loss reports |

## Reproduced findings

1. **Adoption positioning.** With top-row BIO1, BIO2, AD1, AD2 and a single CHILD,
   supplied genetic BIO1/BIO2 links and adoptive AD1/AD2 links, CHILD was x=164
   while the adoptive-parent midpoint was x=864. Sorting priorities alone do not
   implement parent-centred placement.
2. **Mixed-birth connector.** In C,D,E with monozygotic subgroup C,E, the connector
   spanned x=350.57 to 537.43 at y=749.37. Nonmember D's vertical branch was x=444
   through that ordinate. A visible joining line incorrectly includes D.
3. **Adoptive order.** Two adopted children supplied as YOUNGER birthOrder=2 and
   OLDER birthOrder=1 rendered at x=164 and x=444 respectively. General supplied
   order must be honoured for the displayed adoptive sibship.

## Source-inspected findings requiring repair

- G was derived from a reported gestational link and absence of a genetic link.
  Add explicit non-genetic carrier status rather than infer it from missing data.
- Any adoptive relation, including a hypothesis or uncertain assertion, caused
  unqualified adoption brackets. Require a reported non-hypothesis relationship
  or explicit adopted observation.
- Hypotheses had semantic classes/ARIA but ordinary solid visual edges. Add
  visible hypothesis identity to avoid presenting alternatives as one genealogy.
- The general deceased overlay applied to a spontaneous-loss triangle, changing
  its visual meaning to the termination-style slashed triangle. Outcome-specific
  glyph logic must own that slash.

## Initial inspected source hashes

These identify a development checkpoint, not the final integrated source.

| File in packages/mermaid-clinical-diagrams/src | SHA-256 |
| --- | --- |
| layout.mjs | ae9490653bc72fbd7c5973c1d838d9fb5b5ff2fc983f812c90c430802293dcc3 |
| renderer.mjs | 143dec6274b977d0c074504f1961a2df1ef7319883708544f142085b8eb1df9a |
| glyphs.mjs | e2f26ff91d07e1d7ad1b8ed8afdc07acc9f875ecba1bc457e7775c40af10df15 |
| annotations.mjs | 69502fa19c2d5f8a403e9c32302fbb7d2c3638b4ab4c7bac8b468823a6029d24 |

All findings were sent to the integration owner and relevant parser/harness
owner. Re-review repaired source and retained regressions before acceptance.
