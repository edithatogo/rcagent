# FOSS pedigree comparators and public paired validation resources

Research cutoff: **2 January 2027**. This is a pinned-source evidence inventory, not an executed comparative benchmark or a systematic claim that every relevant tool has been found.

## Main findings

**A useful public synthetic input-plus-diagram corpus exists.** At pypedigree commit `3254662e3a0e8b05751e736911ad50a76d54848c`, the repository explicitly documents synthetic provenance, contains an MIT licence, and stores 47 exact-basename PED/PNG pairs. Those pairs represent 45 unique input blobs, so they must not be reported as 47 independent families. They are comparator-generated documentation references; the project expressly distinguishes them from its 35 visual-regression golden PNGs. Neither type is independently adjudicated clinical ground truth.

**Direct prior art is broader than a simple text-to-pedigree comparison suggests.** pedMermaid already maps pedigree data to Mermaid flowcharts. pypedigree 1.0.1, released in December 2026, is a recent direct competitor with clinical-symbol, complex-family and multi-trait fixtures. Pedixplorer, pedigreejs, DrawPed and Madeline also provide substantial clinical drawing capabilities. “First text-based pedigree tool,” “first Mermaid pedigree tool,” and “existing tools lack modern notation or extensive testing” are therefore unsafe novelty claims without careful qualification.

The contribution to test is a **native Mermaid clinical-pedigree language with a versioned standards contract, explicit uncertainty/loss handling, reproducible interoperability, and openly auditable conformance evidence**. This inventory does not establish that the plugin already achieves those properties.

## Evidence labels

“Inspected” means repository text, a file, or a complete pinned Git tree was retrieved. “Claimed” means a capability is described in the project's documentation or paper. **No comparator was installed, rendered, benchmarked, or visually adjudicated in this task.** File existence does not demonstrate rendering correctness; an undocumented feature is “unknown,” not “unsupported.” Licences were checked in repositories where accessible rather than inferred from papers.

## Feature and reuse matrix

Capabilities below are source/documentation evidence, not executed conformance scores. Source links are fixed revisions. The JSON registry records licence-file paths and blob identifiers.

| Tool | Workflow | Relevant capability or boundary | Public fixture evidence | Licence and Apache-only core reuse route | Primary source |
| --- | --- | --- | --- | --- | --- |
| rcagent pedigree 0.3.2 | Native Mermaid 13 / CLI / canonical JSON | Versioned NSGC profile; expanded family semantics; native-context audit gaps remain | Prior 477 Node / 183 Chromium tests; one external synthetic development pilot added separately | Apache-2.0; existing core | [audited package](https://github.com/edithatogo/rcagent/tree/4531d71676ba3725297b7332cdabbc31e09f7857/packages/mermaid-clinical-diagrams) |
| pedMermaid | R → Mermaid flowchart | ID/SIRE/DAM data; configurable links/colours | 3 diagrams of one constructed tutorial family | GPL-3.0-or-later; External GPL comparator | [source @ aa8d3084](https://github.com/nilforooshan/pedMermaid/tree/aa8d30843713b2f27dab4a9635c42b495e154c5a) |
| pedigreejs | Browser JavaScript editor | Clinical traits/symbols; cancer-risk formats | HTML examples and Jasmine tests; no verified paired gold corpus | GPL-3.0-or-later; External GPL comparator | [source @ daa9faa6](https://github.com/CCGE-BOADICEA/pedigreejs/tree/daa9faa61634b4f57279c7478cc918ee3fe0274c) |
| DrawPed | Text/web/Perl → SVG | Extended PED and clinical flags; FAQ states layout/trait limitations | 6 example sections with PED and SVG; provenance/rights unresolved | Unverified; Compare if locally available; no incorporation yet | [official examples](https://www.genecascade.org/DrawPed/examples.html) |
| Pedixplorer | R/Bioconductor → graphics | Rich relations, traits and complex layout | Explicit fictive sampleped + SVG regression snapshots | GPL-3.0-only; External GPL comparator; separate fixture licence | [source @ c879acd7](https://github.com/LouisLeNezet/Pedixplorer/tree/c879acd718077eddd6a49095df0a69f2fed62006) |
| kinship2 | R → pedigree graphics | Kinship, twins, inbreeding; shared algorithm lineage | Sample data + snapshots; synthetic mapping not fully established | GPL-2.0-or-later; External GPL comparator | [source @ 4fd94a14](https://github.com/mayoverse/kinship2/tree/4fd94a14fd334a375788974d8cee6e5b86c923fb) |
| Madeline 2.0 Pedigree Drawing Engine | C++ → SVG | Complex consanguinity and multiple unions/founders | 38 CI input/expected XML pairs; provenance unresolved | GPLv2 text; version option unresolved; External GPL comparator | [source @ fda8fd8b](https://github.com/piratical/Madeline_2.0_PDE/tree/fda8fd8bc0a61f2180429f85d73d7e7690f321c4) |
| ped_draw | Python + Graphviz | Minimal PED; documented twins/single-parent/large-sibship limitations | 37 PED/PNG pairs, mixed real or unconfirmed origin | MIT; MIT source candidate after file/dependency review | [source @ ebd8bee8](https://github.com/mvelinder/ped_draw/tree/ebd8bee87f5228452c541d50162741f7d71abde3) |
| pedtools | R constructors and analysis | Synthetic construction, markers, pedigree manipulation | Constructed vignette cases; no independent paired gold corpus | GPL-3.0-only; External GPL generator/comparator | [source @ f0c346cc](https://github.com/magnusdv/pedtools/tree/f0c346cc3176eda82cda1f2ab2317362273e57d1) |
| pedtricks | R quantitative genetics | Population simulation/statistics; kinship2 dependency | Fictional gryphons, 4,918 rows; no paired diagram | MIT; MIT original-file candidates; inspect ancestry/dependencies | [source @ 7cd0cf47](https://github.com/JulienGAMartin/pedtricks/tree/7cd0cf4747f2da9aedf352ad2f8ccffd7e9bf9d3) |
| Gramps | Python/GTK genealogy | GEDCOM, rich family records, events and reports | Examples not admitted; performance data redistribution restricted | GPL-2.0-or-later; External GPL interchange comparison | [source @ 0803a9c5](https://github.com/gramps-project/gramps/tree/0803a9c5258de8e184c3b3362af1e57d8dd6905b) |
| pypedigree | Python API/CLI/browser | Modern clinical and multi-trait fixture categories | 47 PED/PNG pairs; 45 unique input blobs; 35 visual goldens | MIT; MIT code and explicit synthetic-fixture candidate | [source @ 3254662e](https://github.com/bourgeron-lab/pypedigree/tree/3254662e3a0e8b05751e736911ad50a76d54848c) |
| Open Pedigree (PhenoTips) | Browser JavaScript editor | Complex relationships, genes, PED/GEDCOM/FHIR import | Templates advertised; exact paired corpus not verified | LGPL2.1; version option not established; LGPL component or comparator; no Apache relicensing | [source @ 2951aa0d](https://github.com/phenotips/open-pedigree/tree/2951aa0d038fee44ec99ea866a0cec3cbc4b23d1) |
| PED / PEdigree Drawing | Name needs disambiguation | PED format ≠ one software product | Historical PEdigree Drawing product not verified FOSS | Unverified; Not admitted | Unresolved |

### Licence decisions

The promising permissive sources are **pypedigree and ped_draw**, with **pedtricks subject to closer inherited-file and dependency checks**. Preserve the relevant copyright and permission notices, inspect the particular files selected, and check dependency licences. No source was copied into the plugin during this audit.

GPL projects are useful scientific comparators without copying their source into the Apache-only core. If their fixtures or snapshots are redistributed, preserve their own terms in a clearly separated benchmark collection. The [Apache Software Foundation's compatibility explanation](https://www.apache.org/licenses/GPL-compatibility.html) describes why the fact that Apache code can enter a GPLv3 work does not allow the reverse transformation into an Apache-only work. Merely naming a process boundary is not a complete legal analysis of every distribution.

Open Pedigree can be retained as a separately licensed LGPL component subject to its obligations; it cannot be relabelled Apache. DrawPed's paper reports CC BY-SA 4.0, but the official repository and licence were inaccessible in this audit. Its incorporation remains on hold until the actual revision and grant are verified. CC licences also are not a substitute for analysing software-specific licensing obligations.

For Madeline, the GPLv2 text is verified but the inspected header does not establish whether later versions are permitted. The registry deliberately preserves that uncertainty. For kinship2 and Gramps, inspected grants expressly permit GPLv2 or later. PedMermaid and pedigreejs expressly permit GPLv3 or later; Pedixplorer and pedtools declare GPL-3.

## Best exact public pair

Repository: [pypedigree at the inspected commit](https://github.com/bourgeron-lab/pypedigree/tree/3254662e3a0e8b05751e736911ad50a76d54848c).

| Role | Exact file | Git blob SHA | What was verified |
| --- | --- | --- | --- |
| Input | [tests/data/basic/simple_trio.ped](https://github.com/bourgeron-lab/pypedigree/blob/3254662e3a0e8b05751e736911ad50a76d54848c/tests/data/basic/simple_trio.ped) | `e4af712e7c4342f6784d50360e548f72ce75ee36` | Content inspected: two unaffected parents and an affected daughter, with explicit parent IDs |
| Diagram | [tests/data/basic/simple_trio.png](https://github.com/bourgeron-lab/pypedigree/blob/3254662e3a0e8b05751e736911ad50a76d54848c/tests/data/basic/simple_trio.png) | `9e3439a356c3b22e880ba0c0c0e806dc36925e67` | Matching filename, nonzero 25,426-byte image in pinned tree; image itself not visually adjudicated |
| Provenance | [tests/data/README.md](https://github.com/bourgeron-lab/pypedigree/blob/3254662e3a0e8b05751e736911ad50a76d54848c/tests/data/README.md) | `342355d6f3e1eabcf33325085f6281651029e7ff` | Explicit synthetic-only policy; distinguishes documentation references from assertions |
| Licence | [LICENSE](https://github.com/bourgeron-lab/pypedigree/blob/3254662e3a0e8b05751e736911ad50a76d54848c/LICENSE) | `79b729dbf67fef302bd744611797bd4a18882b0f` | MIT, copyright 2026 Freddy Cliquet |

This is an independently published **input corpus relative to the user's plugin**, but the diagram remains pypedigree's output. It can test whether the plugin preserves the family's semantics and provide a comparative rendering; it cannot by itself certify either tool against the clinical standard.

### Strong second source

Pedixplorer's [R/data.R](https://github.com/LouisLeNezet/Pedixplorer/blob/c879acd718077eddd6a49095df0a69f2fed62006/R/data.R) explicitly identifies sampleped and relped as fictive. The input [inst/extdata/sampleped.tab](https://github.com/LouisLeNezet/Pedixplorer/blob/c879acd718077eddd6a49095df0a69f2fed62006/inst/extdata/sampleped.tab) is connected to [tests/testthat/_snaps/align/sampleped-norel.svg](https://github.com/LouisLeNezet/Pedixplorer/blob/c879acd718077eddd6a49095df0a69f2fed62006/tests/testthat/_snaps/align/sampleped-norel.svg) by [test-align.R](https://github.com/LouisLeNezet/Pedixplorer/blob/c879acd718077eddd6a49095df0a69f2fed62006/tests/testthat/test-align.R). A second snapshot adds an inline relation table. Preserve that recipe; blindly substituting relped.tab would change the case. These GPL-licensed materials should not be labelled Apache-only.

Two of Pedixplorer's 28 SVG snapshots are zero bytes, as is one kinship2 snapshot. The fixture registry lists them explicitly. An admission pipeline must reject empty diagrams before computing coverage or sample counts.

## Resources to exclude or hold

**Exclude real human family data from the current programme.** Pedixplorer/kinship2's minnbreast data are documented as a breast-cancer family study, not synthetic. ped_draw contains 27 CEPH-labelled pairs and a Platinum-labelled example; these cannot be admitted on a synthetic assumption. A public file, a pseudonym, or an application licence does not establish that the underlying family data meet the intended no-new-human-data boundary.

Madeline's 38 CI pairs are promising, but their individual origins were not established. DrawPed publishes PED-plus-SVG examples, but their synthetic provenance and redistribution rights remain unresolved. Nine non-CEPH/non-Platinum ped_draw pairs have generic example names; names alone are insufficient provenance evidence. These resources remain on hold rather than being silently counted as available gold data.

Gramps is useful for genealogy interchange context, but its [performance dataset page](https://gramps-project.org/wiki/index.php/Gramps_Performance) explicitly restricts publication and sharing. Do not import those downloads into a public benchmark. The application's GPL licence does not override a dataset-specific restriction. The proposed programme needs none of these real or restricted families.

Pedtricks' [gryphons manual](https://github.com/JulienGAMartin/pedtricks/blob/7cd0cf4747f2da9aedf352ad2f8ccffd7e9bf9d3/man/gryphons.Rd) documents a fictional population of 4,918 rows. It is useful as a scale input, but no matching stored reference diagram was verified.

## How to turn this into one credible study

1. **Freeze the standards contract before evaluating held-out cases.** Create fresh synthetic families from independently specified semantic requirements. Record each requirement's source/version, applicability, mandatory assertion, optional display choice, and uncertainty. Owner review can check this contract, but is not independent human validation.

2. **Admit public synthetic fixtures with a manifest.** Record input, transformations, licence, provenance, tool version, expected semantic graph, reference output, and hashes. Deduplicate identical files and isomorphic family topologies. Keep authoring and held-out cases separate; never select only examples that favour the plugin.

3. **Use a manageable but defensible comparator set.** Include pedMermaid for Mermaid integration prior art, pypedigree for a modern permissive clinical comparator, pedigreejs for interactive browser workflows, Pedixplorer for richer R notation, and Madeline for complex layout if provenance and installation permit. ped_draw supplies a simple Graphviz baseline. Broader matrix tools can remain contextual comparisons. Freeze this choice prospectively, with exclusions and capabilities stated.

4. **Measure semantics separately from layout.** Report person/parent/union preservation, symbol and relationship assertions, unknown-value preservation, diagnostics for malformed or unrepresentable input, deterministic output, and conversion losses. Then measure clipping, overlaps, crossings, disconnected branches, readability proxies, render time and memory. Pixel equality is suitable for regression within one pinned renderer; it is not a fair correctness criterion across layouts.

5. **Test specified fault families.** Use semantic mutation and metamorphic tests: rename IDs, permute record order, add disconnected families, increase generations/sibship size, change declared twin/consanguinity relationships, omit optional fields, and transform between supported formats. Distinguish invalid input from unusual but valid pedigrees. Report mutation operator coverage, equivalent mutants, survival reasons and uncertainty; a single mutation score is insufficient.

6. **Evaluate agents as agents.** Use blinded/randomized tool labels and fixed tasks; record model/version, prompt, sampling settings, repeated runs and reference answers. Measure their graph extraction or error-detection performance against the frozen machine-readable contract. Correlated outputs from the same model, shared training knowledge, or kinship2-derived renderers must not be presented as independent clinical raters. Owner-only formative review may describe usability observations without population-level inference.

7. **Keep the combined paper's claim technical.** It can present a standards implementation, reproducible comparator benchmark, licensed synthetic corpus, mutation study, accessibility checks and agent-assisted error analysis in one article. Without recruited clinicians or families, do not claim demonstrated clinical safety, improved counselling outcomes, patient comprehension, or community effectiveness. A future clinical study is a distinct possible extension, not an invented completed result.

The benchmark's fundamental unit should be a **case family plus its semantic requirement**, not individual screenshots or repeated agent answers. Report coverage by feature stratum and failure category; use uncertainty intervals that respect clustering by topology/case. For a finite exhaustive grammar fragment, describe exactly that bounded fragment instead of claiming all possible pedigrees.

## Files and provenance

- `tools-registry.json`: 13 named entries, pinned repositories, licence evidence, reuse decisions, source URLs and retrievable web reference IDs.
- `datasets-registry.json`: 13 corpus/resource entries; 47 pypedigree, 38 Madeline and 37 ped_draw filename pairs with blob identifiers and admission decisions.
- This matrix: concise interpretation and the single-study path.

Git blob identifiers above identify source objects; they are not a substitute for a later downloaded-artifact SHA-256 manifest. No third-party code was incorporated, no comparator executed, and no remote message sent during this task.


## Current integration increment

The [CSV feature matrix](feature-matrix.csv) includes the current plugin alongside the researched tools. The root integrator subsequently admitted one MIT pypedigree synthetic trio and executed the existing plugin import/export/render path: see [the bounded pilot](pilot/README.md). No pypedigree runtime was executed. The earlier inventory statement that images had not been inspected describes its source-research phase; the pilot PNG was subsequently viewed by an agent, without clinical adjudication. E1–E5 remain prospective.
