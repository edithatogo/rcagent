# CM01 lane B: standards and analytical interchange

**Final receiving report:** [final-report.md](final-report.md).
The qualified local source is `4f3fce928d781fa1d149ade8c2517d48353d1e0e`,
published with identical tree as `e731a602942d7492257b2ba53e61a9fa41a38a8d`.
All 521 Node tests pass; coverage is 99.80/97.33/98.50. Both the lane tarball
and isolated public-API candidate pass their actual package gates. The final
source-bound numerical/genomic run passes and was independently verified.
The 685-diagnostic shared typing failure, competing notation contract and
programme/scientific receiving gates remain explicit in the final report.

This is the lane-owned CM01.8/CM01.10 implementation and development evidence
for **E1 and E4**, contributing to the programme's single eventual E1–E5 paper.
Every fixture and genomic example is original synthetic data. No recruited
humans, clinical records, new ethics application, paid provider, release or
separate paper is introduced. Agents are engineering reviewers, not independent
human clinical raters.

## Scope and source identity

The work started from programme PR #386 at
`4e0cdf234dd07ef649bba0189ef6ed601071409e`, after live master
`207062da57d4df0cab83016afb815945d62142d7` was reconciled. During implementation,
the programme merged as master `5f4bc0cffb901cb0b666224dc27ca46ec7719128`.
PR #388 remains the separate native lane at
`cbb7205ab7f0e1684ea8086a855a4a0b36425ee0`. Its source and evidence are preserved.

The lane A reconciliation comment also identifies another notation candidate,
`f8d92e36e86561f60a92813a9a1f56be09c1ee6f`, already combined in a separate local
integration tree. This lane does not overwrite that candidate or choose the
programme's authoritative contract. The sole integrator must reconcile the
two rule maps before CM01.9 scoring. This lane's runtime contract is
`nsgc-2025corr-source-assertions`, revision 1, in
`packages/mermaid-clinical-diagrams/qualification/standards-interchange/notation-contract.json`.
Its corrected source-rule SHA-256 is
`12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c`.

Package 0.3.2 and canonical schema 0.3.0 are unchanged. Shared root exports,
declarations, workflow/package scripts, contract inventories, Conductor task
registers and Mermaid gitlink remain with the integrator. The concrete
`integration/public-api-and-acceptance.patch` proposes public exports/types and
extends, rather than relaxes, the independent API and installed-consumer checks.
It is not applied to this lane's shared files.

## What is implemented

| Requirements | Implementation and independent evidence |
| --- | --- |
| PM-C01–C04 | Fourteen edition/correction-linked atomic source rules; seven distinct diagnostic states; condition-specific proband/consultand and finding checks; fixed independent source-binding table |
| PM-C05 | Supplied identity, uncertainty, genetic/social/adoptive/gestational and reproductive assertions retained; geometry and clinical truth explicitly unassessed |
| PM-I01–I02 | Named categorical and quantitative FAM profiles, strict/compatible Phenopackets components, full canonical sidecars, field-specific losses, replay consistency and distinct enum mappings |
| PM-I03–I04 | GEDCOM BIRTH/HUSB/WIFE never create genetic edges or sex; exact profile revisions and unsupported PED/MAP/full Phenopackets/FHIR states |
| PM-A01 | Explicit supported genetic DAG/scenario projection; cycle rejection and consanguineous reconnection; nuclear versus mitochondrial/embryo distinctions |
| PM-A02 | Seven independent literal-rational and exhaustive-transmission families, unchanged external kinship2 release, fixed 1e-12 tolerance, phi/A/F and explicit MZ behavior |
| PM-A03 | Original synthetic family/person/sample/genotype/assembly/phenotype linkage, positive/negative segregation and identity failures, supplemental loss receipts |
| PM-A04 | Independent equal-observed-submatrix counterexample; unsupported inverse from matrix, genotype matrix or image |

The runtime diagnostics are source-assertion assessments, not whole-standard
rendered conformance or clinical truth. The analytical module is a projection
and result-validation boundary, not a reimplementation of a kinship algorithm.
Request identity and conversion replay are consistency checks, not authentication.

## Numerical reproduction

The independent Python oracle imports no production code. It enumerates 1,189
founder-allele transmission configurations and checks literal exact-rational
expectations for seven families and 221 matrix cells. The families cover a
founder, trio, full and half siblings, first-cousin and full-sibling offspring,
and MZ twins with descendants. They are disclosed development fixtures, not an
unseen scientific holdout. Do not reuse their variants in held-out scoring.

The programme's kinship2 development pin
`4fd94a14fd334a375788974d8cee6e5b86c923fb` fails an unchanged installation at
`R/alignped4.R:139`; that failure is retained. The separately registered CRAN
1.9.6.2 archive is used unchanged, outside the Apache production package:

- URL: https://cran.r-project.org/src/contrib/kinship2_1.9.6.2.tar.gz
- Bytes: 496124
- SHA-256: `85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`

With R, its existing dependencies and Python available, run from the repository:

```sh
node conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/evidence/cm01-b-standards-interchange/run-e4.mjs \
  --r /absolute/path/to/R \
  --engine-artifact /absolute/path/to/kinship2_1.9.6.2.tar.gz \
  --output /absolute/path/to/new-output-directory
```

Set R library paths for existing dependencies if needed. The runner refuses an
existing output directory or output inside the package source tree. It checks
the archive, installs it freshly in the output library, checks the loaded path
and installation identity, records raw results and preserves failures. It does
not download dependencies. Archive the completed evidence only after execution;
do not copy the generated `engine-library` into the repository or package.

## Verification and retained failures

`observed/` retains initial checks, failing counterexamples, reviewer-driven
repairs, the unchanged development-engine install failure, successful independent
engine execution, and the first two production pipeline runs. The first complete
Node run failed its source-integrity checks because its own output log was inside
the hashed source directory. No check was weakened. The first production-to-R
run failed all seven cases on character/numeric sex-code conversion; the second
passed seven families and the synthetic genomic demonstration. Later final
receipts must identify their exact source commit and unchanged file manifests.

`freeze.json` is the original prospective engineering scope. `freeze-amendments.md`
records source corrections, changed boundary cases, comparator release selection,
case-ID reconciliation and evidence relocation. The exact tolerance and planned
case families are preserved. Final source-bound gate and review receipts will
record executed outcomes separately from these historical attempts.

## Remaining programme gates

1. Sole-integrator reconciliation and freezing of the authoritative notation
   contract against the concurrent candidate; receive the public API/types patch.
2. Shared all-production implementation typing and native lane CM01.7 acceptance;
   lane-local strict checks do not discharge PM-N05 or qualify CM01.9.
3. Combined-head hosted browser/contract/distribution checks after receiving.
4. Prospectively frozen held-out E1–E5 experiments, generated/metamorphic and
   production-mutation/resource work, independent scoring and adjudication.
5. Publication/release/upstream decisions after the programme's remaining gates.

Do not promote these development results to 1.0 readiness or scientific/clinical
completion. No acceptance threshold is reduced.
