# Clinical programme and pedigree foundation receipt

**Date:** 31 December 2026, Australia/Brisbane.  
**Base:** `29c4ad9fc9bceddf047137f60a7f3b2ea0bd7068` on `master`.  
**Branch:** `feat/clinical-diagrams-pedigree-20261231`.  
**Owner:** Track 18, catalogue [#162](https://github.com/edithatogo/rcagent/issues/162).  
**Machine evidence:** [clinical-medical-evidence-20261231.json](./clinical-medical-evidence-20261231.json).

## Delivered candidate

The [programme](./clinical-medical-programme-20261231.md) and
[machine state](./clinical-medical-programme.json) register eleven medical
profiles under the existing track, with CM01 pedigree highest priority. The
Conductor index, registry, specification, plan, metadata, integration map and
skill context point to the same programme. Historical receiving fields and the
twelve-type implementation catalogue remain unchanged.

The optional pedigree foundation provides a project-owned JSON contract,
deterministic semantic validator and eight original synthetic fixture documents.
It separates person identity, union membership, explicit genetic parentage,
display symbols, observations and sources. It rejects directed ancestry cycles
while allowing valid consanguineous reconnection. The source profile includes
NSGC 2008, 2022 and the 2025 correction.

The engineering skill and harness now inventory planned domain metadata
separately. Source editions/corrections and proposed acceptance cases do not
become executed conformance evidence. The workflow adds a dependency-free
clinical-foundation job and retains its TAP output as an Actions artifact.

## Executed checks

Executed from a bounded source snapshot fetched through the GitHub connector;
this local directory is not a full Git checkout. The base branch was reread
before publication. No local clone, full dependency installation or native
existing-package acceptance is claimed.

```sh
node --test --test-reporter=tap \
  packages/mermaid-clinical-diagrams/test/pedigree.test.mjs \
  packages/mermaid-investigation-diagrams/test/domain-profile-inventory.test.mjs
```

On **Node v24.24.0** the combined result was **54 passed, 0 failed, 0 skipped**:
20 pedigree checks and 34 profile-inventory checks. The TAP SHA-256 is
`a1b4953716be51bf6d4ae94ea35e5c163e5de2ca273ca0a68a911dd7a30b5af1`.
The attached machine receipt binds changed source files and the observed command.

The pedigree lane separately measured 98.18% line, 95.52% branch and 100% function
coverage for `src/pedigree.mjs`; these are bounded development measurements, not
the existing package's full coverage gate. All candidate JSON files and the
workflow YAML parse. Historical metadata fields were compared directly and
preserved. Relative links are checked against the inspected repository tree
plus candidate files, because this is a bounded snapshot.

## Review and concrete refinements

- **Acceptance/integration review:** the integrator checked current source,
  ownership, historical metadata preservation, the candidate diff and actual
  combined test output. It found a source-completeness gap in the first harness
  candidate: a declared current profile could lack its helper or contract.
- **Independent engineering review:** the harness reviewer inspected and reran
  the source-completeness changes. Two failing missing-file regressions were
  retained, then both passed after bounded reads of required files were added.
  The final 34-test harness run passed independently. Historical no-profile
  targets still report `not_applicable` without gaining execution acceptance.
- **Standards, evidence and privacy review:** a separate agent reviewed the
  programme, source bundle, schema, validator, fixtures and scope boundaries.
  It found no remaining concrete defect. The DICOM edition label was reconciled
  to the observed PS3.16 2026e current page; CID 3014 remains version 20260320.
  The review did not rerun tests or provide browser/clinical acceptance.

These are engineering agent reviews under the repository's standing review
policy. They are not independent clinical studies, professional certification
or human clinical approval. The prior two-failure harness evidence remains part
of the retained development record rather than being replaced with a pass-only
history.

## Remaining gates and permitted claims

| Layer | State of this increment |
| --- | --- |
| Planning and source | Eleven profiles registered; existing catalogue preserved |
| Bounded engineering | 54 focused functional checks passed on the stated Node runtime |
| Pedigree DSL/layout/renderer | Not implemented |
| Mermaid 13 registration | Not implemented or qualified |
| Existing locked package and hosted browser suite | Not executed in the bounded local snapshot; receiving workflow remains authoritative |
| NSGC symbol/nomenclature conformance | Not established |
| New clinical diagram engines | Zero registered by this increment |
| Clinical data, model execution and release | None performed |
| Repository receiving and upstream acceptance | Actual PR state/checks remain authoritative; not established by this local receipt |

The next diagram milestone is CM01.2: freeze the exact runtime and end-to-end
supported subset, then implement the production grammar against this canonical
model. CM01.3 and CM01.4 supply original symbols/layout, accessible output and
actual Mermaid/browser/standards qualification. Expand existing issues with
the real PR and bounded results while keeping their unmet criteria open.
