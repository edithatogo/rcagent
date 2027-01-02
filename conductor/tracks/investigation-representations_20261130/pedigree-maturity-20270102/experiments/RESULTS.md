# Executed bounded pedigree research results

These results are automated experiments on original artificial families. They do not establish clinical validation, human usability, diagnostic accuracy, or a population-wide software ranking. The original `protocol-v1.md` and every versioned amendment are retained. E1/E2 native qualification, large-family resource evidence, E5 blinded interpretation and protected receiving remain separate gates.

## E3: two pinned FOSS comparators

The twelve designed templates contain six common-support families and six boundary families. All 36 planned case/tool slots were executed with three cold invocations each. The primary corrected evidence therefore contains 108 attempts, including all three unsuccessful 30-second attempts for the first-cousin ped_draw case. The exposed simple-trio development pilot and equivalent three-person topologies were excluded.

| Tool | Common families passing | Boundary families passing | Boundary semantic/graphic failures | Boundary execution errors |
| --- | ---: | ---: | ---: | ---: |
| rcagent 0.3.2 standalone API | 6/6 | 6/6 | 0 | 0 |
| pypedigree 1.0.1 | 6/6 | 6/6 | 0 | 0 |
| ped_draw | 6/6 | 2/6 | 3 | 1 |

The recorded outcomes concern exact source identities, explicit genetic edges, categorical findings and limited automated SVG checks. For ped_draw, machine-recoverable rendered parentage is an additional endpoint. Other engines have source-model edge checks and rendered source-glyph checks; this experiment does not establish equivalent full visible-edge coverage for all engines. Unknown/absent glyph appearance was not an executed primary endpoint, even where a receipt contains a source-derived annotation about it.

The three ped_draw boundary failures were observable in the retained outputs: children of one represented parent were absent from the rendered graph; multiple parent pairs retained the parsed source but changed three displayed parent links; hyphens were removed from six supplied identifiers. Its first-cousin template exceeded the frozen 30-second command ceiling in every attempt. The nine-child family passed the limited checks; that does not rebut the tool's documented concerns about visual overlap because this study did not measure every line crossing or label intersection.

An initial pypedigree research adapter incorrectly counted explicit layout aliases as additional people in the single-parent and multiple-union cases. Independent review confirmed that this violated the frozen rule that duplicate layout instances do not create new subjects. The correction uses the comparator's `is_duplicate` and `duplicate_of` metadata, without parsing ID spelling or modifying comparator code. All twelve pypedigree families were rerun under the frozen correction and passed. The original 10/12 outcome is retained as a failed scoring experiment and must not be reported as a pypedigree defect.

The corrected composite receipt is [evidence/e3-composite-receipt.json](evidence/e3-composite-receipt.json); the [case table](evidence/e3-case-table.csv) retains every denominator and outcome. Original and corrected raw outputs, including all SVGs, process streams and resource records, are in the separately hashed ZIP archives and their per-file manifests.

### Instrumented timing observations

| Tool | Median of six common-family median cold pipeline times | Largest observed common-family single-process RSS |
| --- | ---: | ---: |
| rcagent | 0.268 seconds | 55,236 KiB |
| pypedigree | 0.281 seconds | 18,164 KiB |
| ped_draw | 0.163 seconds | 9,984 KiB |

These are descriptive costs of the particular adapters on a shared Linux host. They include process startup and repeated extraction/layout operations. The ped_draw pipeline invokes Python and Graphviz separately, and its RSS is the largest individual process value, not total simultaneous memory. These figures are unsuitable for renderer-only speed rankings, latency guarantees or scalability claims. No existing performance acceptance threshold was weakened or replaced.

### Pinned sources and rights

| Component | Exact source revision | Licence / disposition |
| --- | --- | --- |
| rcagent standalone package | `420e989666e28370d2a694aef4072bb82345a821` receiving tree; package 0.3.2 source identities recorded per run | Existing repository package; no production edits in this lane |
| pypedigree | `3254662e3a0e8b05751e736911ad50a76d54848c` | MIT; separate unmodified test runtime |
| ped_draw | `ebd8bee87f5228452c541d50162741f7d71abde3` | MIT; separate unmodified test runtime |
| kinship2 | `4fd94a14fd334a375788974d8cee6e5b86c923fb` | GPL-2-or-later; separate unmodified test runtime, no code copied into the production package |

See [sources/pinned-runtimes.json](sources/pinned-runtimes.json) for source-file hashes and retained rights information. No public patient pedigrees or protected reference diagrams were materialised. Synthetic validation fixtures are not evidence about real clinical cases.

## E4: actual analytical projection and numerical reference

The initial completed analytical supplement evaluated `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`. A subsequent frozen applicability rerun on integrated candidate `5b1849dd56059c9b2ac2d155174824d413445c43` passed the same 86 projection/identity and 48 numerical checks; see [integrated applicability](INTEGRATED-APPLICABILITY.md). Six canonical inputs were projected through its actual `projectPedigreeAnalysis` implementation. All 54 original projection checks passed, covering identities, explicit parent slots and external sex mappings, relation IDs, topological order, assumptions, explicit MZ groups, source immutability, canonical source restoration and visible loss acknowledgement. Two prespecified valid canonical aggregate-sibling inputs were explicitly rejected by the analytical profile, bringing this portion to 56 passing checks.

The generated rows, rather than a separately authored surrogate, were then passed to unmodified pinned kinship2 functions executed in R 4.5.0. Five supported cases passed 48 checks: 19 hand-derived phi entries, 14 inbreeding values, and 15 structural checks for ordered IDs, symmetry and finite values. The sixth case had unknown external sex for MZ members and remained explicitly unsupported; no sex mapping was invented. Supported examples covered full siblings, half siblings, first-cousin offspring, explicit MZ siblings and two children with one represented parent under the stated missing-parent assumptions. Numerical agreement used the frozen absolute tolerance of 1e-12.

These calculations are pedigree-expected diploid autosomal relationships under unrelated, non-inbred founder and unrelated-unobserved-parent assumptions. They are not genotype-estimated genomic relatedness, X-linked inheritance, mitochondrial inheritance or disease-risk calculations. Sourcing the required unmodified R functions is narrower than validating every kinship2 package capability.

The earlier candidate `5daeb2e96f6fbc2cf8f0e41662226d51ddaffae9` also passed the original fixtures, but independent receiving review subsequently identified that an aggregate sibling glyph could be treated as one analytical individual. Those earlier results remain retained and do not substitute for impact requalification. An initial added rejection fixture put an aggregate count on a parent; the canonical validator correctly rejected it earlier with `AGGREGATE_IDENTITY_ROLE`, causing the expected analytical-diagnostic check to fail. This fixture-stage mistake is retained. The versioned correction uses valid canonical sibling aggregates and reaches the intended `UNSUPPORTED_AGGREGATE_IDENTITY` gate.

Final receipts: [projection and rejection checks](evidence/e4-projection-v3/projection-receipt.json), [actual R calculation](evidence/e4-projected-numerical-v3/receipt.json). Earlier successful and failed receipts remain alongside them and in the immutable raw archive.

## PM-A03: synthetic genomic identity and reduced interchange

A separate five-subject fixture supplies five samples, two artificial variants, ten unphased genotypes, one artificial reference assembly/contig, explicit phenotype identifiers and provenance. It is entirely hand-authored synthetic material; its assembly, gene, variant and phenotype names intentionally do not imply recognised human reference data.

All 30 checks passed. Canonical pedigree JSON and the explicit research sidecar each round-tripped exactly. Subject→sample→genotype links, assembly/variant identity, phenotype/condition links and provenance were retained. Four prespecified parental allele compatibility facts matched the artificial truth. This does not infer phase from unphased calls or establish clinical segregation evidence.

Six-column categorical FAM and the Phenopackets v2 Pedigree component each exported, imported and re-exported their represented fields exactly. Returned mappings preserved external subject identities. Both reductions reported molecular and source-provenance losses. The genomic sidecar remained separately retained; it did not silently become part of either reduced format or canonical schema 0.3.0. Loss without acknowledgement, genotype-bearing PED presented as FAM, and a relationship matrix presented as an import format were explicitly rejected.

The [identity receipt](evidence/e4-projection-v3/genomics-identity-receipt.json) and raw exported/imported records support this bounded demonstration. It does not claim support for full Phenopackets, VCF, PED/MAP, FHIR, a genomics workflow engine or diagnostic use.

## PM-A04: a concrete non-identifiable inverse

The actual R result for E4-01 yielded the same pairwise phi matrix for an explicit parent-child pair and for an explicit full-sibling pair: `[[0.5, 0.25], [0.25, 0.5]]`. The source relations differ. Thus this reduced pairwise matrix cannot uniquely recover that relationship type, while the retained canonical graph preserves the distinction. This is a specific counterexample, not a claim that every complete matrix or richer evidence is indistinguishable. The [inverse receipt](evidence/e4-projected-numerical-v3/inverse-receipt.json) records observed values and the exact input hash.

## Failure retention and remaining scope

The first E3 invocation could not launch because `/usr/bin/time` was absent. A signed Debian package was privately extracted and its identity frozen before retry. A later full run was interrupted with host exit code 120 after 17 completed slots, without a Python completion receipt. Root subsequently reported concurrent disk exhaustion; this is a plausible contextual explanation, not an established causal trace. Its partial outputs remain intact. The fixed complete corpus was then executed in bounded calls. The scoring correction and aggregate fixture-stage failure are likewise retained rather than relabelled as successful first attempts.

No human participants were recruited. Engineering agent review is distinct from blinded machine interpretation, and neither is owner clinical assessment. E5 has now executed its own frozen instrument and retained its original responses and separate primary output, as detailed below. A defensible 1.0 decision still depends on integrated host/resource/notation gates, protected receiving, actual release workflow evidence, accessibility limitations and any required owner clinical assessment.


## E5: frozen synthetic agent interpretation

The fresh eight-family, 26-question instrument was rendered from exact integrated source `5b1849dd56059c9b2ac2d155174824d413445c43` and assigned across three no-history sessions of the same reported model family. All three original submissions were frozen before unchanged primary scoring. Each representation had 26/26 exact-choice matches and 0/17 critical misreads; every reader had 26/26. All 24 family-by-representation scores were at ceiling, and observed paired differences were zero. This small ceiling-limited instrument does not establish equivalence or general superiority.

Image use is supported by reader and session-final attestations matching all 16 assigned image-case exposures. An independently exportable raw subagent tool-call trace was unavailable, so these attestations must not be presented as independent tool-call verification. Images retain ordinary production labels and legends; this is not isolated glyph recognition. No human, clinical, accessibility-certification or owner-assessment claim follows from the result.

An independent post-primary recount found no discrepancy among the 78 planned slots, 51 critical exposures, frozen key, allocations and original responses. No answer, key or denominator changed. The [consolidated E5 report](evidence/e5-reading-v2/REPORT.md), [immutable primary output](evidence/e5-reading-v2/primary/analysis.json), [separate adjudication](evidence/e5-reading-v2/adjudication.json), [failure/limitation log](evidence/e5-reading-v2/failure-log.json), machine-readable tables and reproducible figure retain both successful outcomes and material limitations.
