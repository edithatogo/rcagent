# Comparator source, licence and asset provenance

The [machine-readable source register](comparator-sources.json) records inspected
licence files, blob identities and retrieved document hashes. These are source
rights/provenance observations, not legal advice or runtime qualification.

| Comparator | Pinned source | Version at pin | Declared licence |
| --- | --- | --- | --- |
| [pedMermaid](https://github.com/nilforooshan/pedMermaid/tree/aa8d30843713b2f27dab4a9635c42b495e154c5a) | `aa8d30843713b2f27dab4a9635c42b495e154c5a` | 1.0.2 | GPL-3.0-or-later |
| [pypedigree](https://github.com/bourgeron-lab/pypedigree/tree/3254662e3a0e8b05751e736911ad50a76d54848c) | `3254662e3a0e8b05751e736911ad50a76d54848c` | 1.0.1 | MIT |
| [pedigreejs](https://github.com/CCGE-BOADICEA/pedigreejs/tree/daa9faa61634b4f57279c7478cc918ee3fe0274c) | `daa9faa61634b4f57279c7478cc918ee3fe0274c` | 5.0.2 | README grants GPL v3 or later; package label is GPL-3.0 |
| [Pedixplorer](https://github.com/LouisLeNezet/Pedixplorer/tree/c879acd718077eddd6a49095df0a69f2fed62006) | `c879acd718077eddd6a49095df0a69f2fed62006` | 1.9.3 source version; not asserted a released version | GPL-3.0-only |

## Material retained here

The 54 pypedigree PED fixture files are copied byte-for-byte from the pinned
`tests/data/` tree. The upstream data README explicitly describes fictional test
data. Its exact bytes are retained as
[PROVENANCE.md](fixtures/pypedigree/PROVENANCE.md), together with the unchanged
[MIT licence and copyright notice](fixtures/pypedigree/LICENSE.txt).
The [asset manifest](sources-manifest.json) records each upstream path, URL, Git
blob SHA-1, local SHA-256 and byte count.

The 47 nonempty matching PNG references are source-tree metadata only. No image
bytes are copied and no comparator image is treated as clinical truth.
The external fixture set is development-only, including variants of the consumed
simple-trio pilot and the malformed negative fixture.

The six original common-case candidates are authored synthetic inputs.
The 12 consumed historical E3 inputs derive from the user's existing synthetic
research corpus. Their exact source commit, original file hashes and original
partition labels remain in [the provenance receipt](corpus/consumed-e3-provenance.json).
Their role in this new preparation is exclusion/development only. This does not
rewrite their historical study classification.

## Material not admitted

pedMermaid's demonstration contains one seven-person family illustrated in three
pictures; three pictures are not three independent templates. This preparation
does not copy its tutorial figures.

pedigreejs examples do not have a blanket synthetic-data declaration in the
inspected sources. They inform source capability claims only. Any execution
must use the original synthetic inputs or separately admitted material.

Pedixplorer explicitly describes `sampleped` and `relped` as fictive. Those
GPL-covered data are not copied here. Its real breast-family dataset is excluded;
no software licence or public availability is treated as authority to use real
families. Two zero-byte example SVG entries are retained as source inventory
observations, not counted as valid reference outputs.

## Runtime and reuse preparation

- pedMermaid generates generic Mermaid flowchart text. Its eventual rendering
  engine/version must be pinned separately; R output alone is not an image.
- pypedigree has a pinned `uv.lock`; its runtime uses Python, matplotlib, numpy
  and click. Model/layout aliases and generated parents need explicit accounting.
- pedigreejs's pinned tree includes a versioned browser bundle. Its package
  export paths and absent lockfile need an installability check; source inspection
  is not an observed installation failure. Pin jQuery, jQuery UI and d3 for any
  browser condition.
- Pedixplorer declares R >= 4.5 and R/Bioconductor dependencies. Source-version
  availability does not prove a runnable environment. Its unknown-sex code is
  3, and `fix_parents` must not silently alter source identities or sex assertions.

No GPL implementation source is vendored into the Apache-licensed production
package. Future separate comparator environments and any redistributed source,
data or figures must carry their own notices and rights receipts. The production
package, adapters, public release and licence choices remain under the existing
programme's receiving process.
