# Frozen E4 projection, genomic identity and inverse supplement

The candidate is `5daeb2e96f6fbc2cf8f0e41662226d51ddaffae9`. These inputs, expected answers and methods are frozen before execution through that candidate. They extend the already frozen numerical reference experiment; the earlier five successful R executions do not establish projection or genomic fidelity.

## Projection binding

Six canonical fixtures in `projection-inputs.json` encode the previously frozen numerical rows, explicit genetic parental roles and supplied external sex mappings. Neutral diamonds do not supply biological sex. Compare actual candidate projection IDs, parent slots, sex, topological ordering, relation IDs, MZ assertions, assumptions, source immutability, exact retained canonical round trip and visible loss acknowledgement to the frozen source. Pass actual projected rows and MZ groups to the unchanged pinned kinship2 runner, retaining the same hand-derived numerical oracles and unknown-sex MZ exclusion. Preserve every rejection and failure.

## PM-A03 synthetic genomic identity demonstration

The five-subject fixture has four genetic parent-child assertions, five sample identities, two artificial variants and ten supplied unphased genotype observations. Its assembly, contig, gene, variant and phenotype identifiers are explicitly artificial. Two synthetic children have prespecified compatible parental allele contributions at both variants. Checking those four facts verifies the fixture's known truth; it does not infer parental phase or establish clinical validity.

Canonical schema 0.3.0 remains unchanged. A separate, immutable research sidecar retains subject→sample→genotype links, artificial reference assembly/contig, phenotype/variant identifiers and provenance. Exact canonical and sidecar JSON round trips are checked separately, together with identity uniqueness and cross-component links. Six-column categorical FAM and the Phenopackets v2 Pedigree component are exported, imported and re-exported. Their represented fields and external subject mappings must round-trip exactly; molecular and source-provenance losses must remain explicit. The external sidecar remains separately retained and is never claimed to have travelled inside these reduced formats.

Explicit rejection endpoints are: loss without acknowledgement, genotype-bearing PED presented as six-column FAM, and a relationship matrix presented as a supported import format. No full Phenopacket, VCF, PED/MAP, FHIR or diagnostic pipeline conformance is claimed.

## PM-A04 non-identifiable inverse

Use the observed kinship2 E4-01 matrix after actual projection. Its parent-child pair A/C and full-sibling pair C/D should both have the phi submatrix `[[0.5, 0.25], [0.25, 0.5]]`, while the supplied relationship types differ. This is a concrete counterexample to determining the relationship type from this pairwise matrix alone. It does not assert that all complete matrices or richer genotype evidence are indistinguishable.

## Analysis and preservation

All endpoints are deterministic exact field checks except the existing 1e-12 numerical tolerance. Report planned and executed cases, every check and explicit unsupported outcome. Preserve the candidate revision, input/file hashes, commands, stdout/stderr, projected records, reduced formats, external mappings and loss reports. A failure requires retained evidence and a versioned correction; no post hoc deletion or clinical-validation claim is permitted.
