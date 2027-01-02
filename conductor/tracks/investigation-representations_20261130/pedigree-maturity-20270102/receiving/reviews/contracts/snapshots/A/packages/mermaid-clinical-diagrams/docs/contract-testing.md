# Pedigree implementation contract and acceptance tests

The package's [contract.json](../contract.json) is the machine-readable declaration
of supported inputs, schema versions, public source entry points, runtime,
capabilities and qualification boundaries. Canonical schema/contract version
**0.3.0** remains compatible with the original 0.1 and 0.2 field contracts.
`implementation_version` identifies package **0.4.0** independently of the data
format. A runtime repair does not itself change the canonical schema.

Run the dedicated suite from this package in a source checkout, which includes
the lockfile and test sources:

```sh
npm ci --ignore-scripts
npm run test:contracts
```

The suite imports `@rcagent/mermaid-clinical-diagrams` through its public package
export. Its fixed handler registry is independent of the manifest. It checks
that every requirement has one executable handler and that all 21 capability
keys belong to exactly one specified requirement. Removing a manifest entry
cannot silently remove its test. Supported capability states, exports, package
and lockfile versions, source paths, runtime and qualification declarations are
checked against independent expectations.

## Requirement map

Every entry supplies a guarantee and positive and negative acceptance criteria.
The executable handlers exercise public behaviour; the declaration guard checks
claims and bindings that cannot establish clinical authority by execution.

| Requirement | Acceptance responsibility |
| --- | --- |
| `PED-CONTRACT-001` | Package/schema/runtime consistency; exact capability and requirement bindings; clinical, release and source-review claim boundaries |
| `PED-MODEL-001` | Synthetic model validation, legacy field compatibility, reference and directed-ancestry rejection, source preservation |
| `PED-GRAMMAR-001` | Production text parsing and unsupported-syntax rejection |
| `PED-LAYOUT-001` | Person identities, finite geometry and explicit family placement |
| `PED-SVG-001` | Exact canonical SVG metadata and readable observations; invalid input/theme rejection |
| `PED-NATIVE-001` | Actual Mermaid 13 registration, isolated preparations and recovery after invalid input |
| `PED-BIRTH-001` | Supplied multiple-birth zygosity and subgroup connectors |
| `PED-PARENTAGE-001` | Typed social, genetic and reproductive relationships with explicit donor/carrier roles |
| `PED-PREGNANCY-001` | Distinct outcome notation without inferred death or outcome |
| `PED-FINDINGS-001` | Supplied condition partitions and molecular strings; condition limits/references |
| `PED-HISTORY-001` | Supplied dates, ages, assessment provenance and relationship episodes |
| `PED-HYPOTHESES-001` | Separately identified candidate parentages and valid scenario ancestry |
| `PED-JSON-001` | Lossless admitted JSON round trips and the UTF-8 byte limit |
| `PED-REDUCED-001` | Actual reduced-format encodings, explicit mappings and field-specific loss receipts |
| `PED-ADMISSION-001` | Default clinical denial and operation-specific, synchronous host approval |

Negative declaration tests deliberately alter copies of the contract and require
the corresponding diagnostic. They cover omitted, duplicate, unknown and
misassigned bindings; invalid paths; public-export and runtime drift; removed
legacy support; and assertions of clinical or release authority that software
tests cannot establish. Contract prose can be refined while retaining nonempty
guarantees and acceptance criteria; executable meanings require explicit changes
to both the declaration and the independent handlers.

## Regressions retained from the completion review

The existing [interchange suite](https://github.com/edithatogo/rcagent/blob/master/packages/mermaid-clinical-diagrams/test/interchange.test.mjs) checks explicit
empty root, person and nested collections in both PLINK FAM and Phenopackets
Pedigree exports. Empty collections receive `FIELD_NOT_REPRESENTED` at their
JSON-pointer path. Omitted fields receive no invented entries. Default refusal
returns the same loss report as an explicitly acknowledged export.

The existing [domain acceptance suite](https://github.com/edithatogo/rcagent/blob/master/packages/mermaid-clinical-diagrams/test/expanded-domain-acceptance.test.mjs)
checks ordinary and gestational ages across reported, unknown and not-recorded
statuses in both themes. A supplied assessment date remains visible even when
the age is unknown, and the reading alternative associates that date with its
own source references. These are supplied observations; no age or date is
calculated. The tests also check complete canonical metadata and source
nonmutation.

The release capability state `not_published_to_npm` refers specifically to the
npm registry. A separately issued GitHub beta tarball needs an actual publication
receipt and downloaded-asset verification; package tests cannot establish either.
`private: true` continues to guard registry publication.

## Execution and authority

The companion [distribution contract](../distribution-contract.json) and
[package gate](distribution.md) check the actual npm tarball in an isolated
consumer. `npm run test:package -- <new-output-directory>` exercises installed
imports and declarations, canonical output, native registration and CLI paths,
plus installed interpretation preparation. Its separate unit tests reject
missing files, broken packaged links, dependency-lock drift and process failures
masquerading as a successful rejection. Source self-import and artifact
installation are distinct checks.

`npm test` and `npm run test:coverage` already discover the contract suite through
`test/*.test.mjs`; no separate workflow is introduced. The existing coverage
floors remain 90% lines, 85% branches and 95% functions. Strict public TypeScript
checks and source-bound native example rendering remain required gates.

The existing GitHub Actions Chromium job supplies browser qualification. Node
DOM assertions are not browser measurements, and a browser inventory is not an
executed result. The suite binds the declared NSGC source profile and review
state; it does not repeat the independent source review. Neither a contract test
nor hosted software qualification establishes clinical validation, permission
to use patient data, upstream Mermaid acceptance or registry publication.

See the [received Conductor completion record](https://github.com/edithatogo/rcagent/blob/a3a3da25ccfc9b2c3b10b8c3e7d925d1856e795a/conductor/tracks/investigation-representations_20261130/pedigree-contract-completion-20270102.md)
for the baseline, regression evidence, validation and receiving authority.
