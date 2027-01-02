# Independent pedigree follow-through review

**2 January 2027. Read-only source/instrument review; no GitHub writes or code edits.** Scope: eight synthetic interpretation cases, their fixed expected-reading key, the protocol and `docs/upstream-proposal.md`. Scripts/tests remain in progress; this is not the final runtime review or clinical qualification.

## Verdict and actionable issue

All **26 keyed choices** match the supplied source semantics. The eight cases are separate original synthetic interpretation exercises. The protocol distinguishes them from arbitrary-combination regression fixtures. The proposal separates the optional external API from a future first-party port.

**REV-01 — Missing response context (medium).** Protocol step 3 requests theme and host/browser, but the reviewed preparation script generated only reviewer identifier, role, date and reading mode, plus choice/comments. Add initially null theme/host/browser fields, preferably per-case when readers change context; extend blank-response assertions. Do not infer a human environment from the build machine. The finding was sent to the parent and clinical-instrument owner. The owner confirmed they are adding blank per-case theme, host, browser and readingMode fields and tests. Verify that repair in the final pass.

## Source/key assessment

| Case | Independent assessment |
| --- | --- |
| Uncertainty and roles | C is proband; A is consultand. AC is uncertain, not adoptive. Partnership does not supply B-to-C parentage. UC/UD are separate unidentified slots, without claiming known different people. |
| Multiple births | MIX contains C/D/E; only C/E form the supplied monozygotic subgroup. D remains in MIX. F/G zygosity is explicitly unknown. No sex or zygosity is inferred from diamonds. |
| Adoption and support | AC genetic and BC adoptive are distinct. DF foster and EF social remain labelled extensions. Only C has adopted-in status; F's support links do not create adoption. |
| Assisted reproduction | AE explicitly has donor=true, BE donor=false; CE explicitly supplies gestationalRole=carrier. Non-genetic carriage follows that documented role, not absence of an edge. DE supplies social parentage. |
| Pregnancy outcomes | B spontaneous loss, C termination, D ectopic and E stillbirth follow literal declarations. No gestational age, parental history or extra life-state claim is added. Geometry explanations follow the profile. |
| Condition observations | K's carrier/symptomatic observations remain independent. L's non-carrier/presymptomatic data is read literally, without inventing a genotype or disease model. M unknown differs from absent N data; the molecular string is not reclassified. Abstract observation-reading examples are not presented as disease-specific exemplars. |
| Dates and history | Unknown age retains its assessment date and separate DATE provenance; no age is calculated. Ended relationship/episode retain year precision, without invented month/day. |
| Alternative parentage | AC/H1 and BC/H2 remain separate uncertain candidates. DC is the sole reported genetic relationship outside a hypothesis. Candidates are not promoted to simultaneous established ancestry. |

A structural check confirmed eight cases, 26 unique questions, an exact 26-entry key and valid choice bindings. This complements manual semantic review; it does not make parser/rendering output the answer oracle.

## Proposal assessment

Correctly uses **Part of #1589**, retains #8839 as the broader programme and requests header/scope/notation decisions. It states private/unpublished status, exact Mermaid/core 13.0.0 compatibility and explicit registration. The first-party table covers parser/language, measurement/theme, common syntax, generated registry and upstream qualification without presenting those requirements as current external-plugin failures. SVG-only support, maintainer acceptance and clinical qualification are distinguished accurately.

The proposal's synthetic example was accepted by the current public parser and contains the described three persons, one union and two parentage records. This establishes syntax compatibility, not visual quality or first-party acceptance. No issue assignment or external message was performed.

## Reviewed content identities

| Package-relative path | SHA-256 |
| --- | --- |
| `qualification/interpretation-cases.json` | `515d514de80e8b8e5ed33b455c24e533518b4b5c643cb9cd03dbfb745f553955` |
| `qualification/expected-readings.json` | `f74c25300e3fe048693ec7e2e28665c77a634019805d0f10c2ad875f48d40e25` |
| `docs/upstream-proposal.md` | `fb50b5927e9febca007ed4a35b464fd6061baf1a1ecb71e8e7d6f01c6c62e0ee` |
| `docs/clinical-interpretation-exercise.md` | `cf1ddc6a20810a0950196a6daa13b32fae8f2dd747a8aa167afc29c7231eefe6` |

Source basis: listed files; package `docs/pedigree-v0.md` and `docs/symbol-profile.md`; pinned upstream source audit in `/workspace/scratch/32465a5b8472/pedigree-upstream-gap-review-20270102.md`. Later edits require the final source/evidence pass requested by the parent.
