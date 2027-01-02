# Pedigree contract evidence-integrity review

Review date: 2027-01-02 (Australia/Brisbane)
Reviewer: independent pedigree behavior/acceptance agent
Checkout: /workspace/scratch/32465a5b8472/rcagent-pedigree-contract-20270102

## Decision

**No material acceptance or evidence-integrity gap requiring repair was found in the reviewed implementation.** This review covers canonical contract 0.3.0 and package implementation 0.3.1. It is a software acceptance review; it does not establish clinical validation, source-standard conformance anew, hosted-browser execution, release authority or publication.

## Findings

- **Fixed bindings:** The suite registers tests from its independent 15-handler registry, rather than the editable manifest. Bidirectional requirement checks reject missing, duplicate, unknown and orphan bindings. All 21 capability keys have exactly one independently specified owner and expected state. The 45 declaration-drift subtests exercise explicit diagnostic outcomes, including removed requirements, altered authority claims, runtime/version drift and missing executable targets.
- **Independent behavior oracles:** Assertions use original synthetic fixtures, literal expected identities, relationship slots, glyph markers, geometry relationships, enum mappings and diagnostic codes/paths. Canonical round-trip and SVG metadata equality preserve the supplied document. Parsing is separately checked against literal expected records before native integration compares the same model through its different public paths. Test names and contract prose do not generate passing expectations.
- **Public package and runtime:** Behavioral calls import the package by its public name. The suite binds the exact export names/types and export map, the package and both lock roots, canonical schema identity/versions, native plugin manifest and installed Mermaid/core 13.0.0. Native acceptance uses the real runtime and tests independent preparations, invalid-input rejection and subsequent successful rendering. Renderer metadata now matches package implementation version 0.3.1 while source schema version remains 0.3.0; final reviewed assertions also bind its clinical-qualification and conformance statements.
- **Async completion:** Native preparation/render/registration calls and rejection assertions are awaited. The declaration handler awaits each nested test. The Node test runner receives the actual async handler functions, so their promises govern test completion. No fire-and-forget assertion or silent conditional skip was found.
- **Repaired behaviors:** Empty-container loss traversal retains the container's JSON-pointer path. Age formatting now retains an accepted assessment date for reported, unknown and not-recorded age statuses. Gestational-age reading rows retain their separately supplied assessment-date sources. The focused regressions cover both reduced formats, omitted versus empty fields, nested episodes, default loss refusal, ordinary/gestational age and both themes.
- **Accurate boundaries:** The contract and documentation distinguish executable behavior from declaration guards and keep Node testing, hosted browser qualification, existing source review, clinical authority and publication separate. Normal test and coverage scripts discover the contract suite. Existing coverage floors, strict type checks, example rendering and hosted-browser gates remain declared.

## Execution evidence

The earlier regression run was performed by this reviewer before the repairs: **114 tests, 100 passed, 14 failed**, with its exact output retained in `pedigree-contract-red-20270102.log`.

For this final review, the saved `pedigree-contract-focused-green-20270102.log` was inspected and records **114 passed, 0 failed, 0 skipped, 0 cancelled**. The root agent separately reported the dedicated contract suite passing **60/60**, comprising 15 registered requirement handlers and 45 declaration-drift subtests; those counts also agree with the reviewed test structure. This final review did not rerun that suite, a full coverage sweep or browser tests.

No source or test files were changed during this review. Scoped diff whitespace checks passed. No unresolved material finding remains within this review scope.

## Reviewed artifact hashes

Paths below are relative to `packages/mermaid-clinical-diagrams/`. SHA-256 hashes bind the exact declarations, test runner, targeted implementation, package boundaries and fixtures reviewed.

| File | SHA-256 |
| --- | --- |
| `test/contract.test.mjs` | `5498fb68696c981c9cd3ccbbc1e92d5476af1045ea2616f3ff24428b6d5ebe4f` |
| `contract.json` | `57a3fa71ec3cad3e1c42450c1084c2a33cdf8280687559e30ccf5b7c0d8fe18a` |
| `docs/contract-testing.md` | `028d5212b612b9b2eb26f412678d09b143ff15c72c81a8f1a349dbc3e7bac9fa` |
| `package.json` | `786f34f98eb7ab17f4dd7dd75c795bfb999c417efaf7db354d78764a5dc6b317` |
| `package-lock.json` | `690341dadd61777b875edf74354f76f40f0d7ca39d783a2eb0f67e70bcc1d202` |
| `schema/pedigree.schema.json` | `f74590a903b0f1c392d4a65b617304d1237523f33e8a5573bfb3d6fa70a73eef` |
| `src/index.mjs` | `b2aa51f10ab6de0cca7d5aa214cfd01519381e9dd2e803d962a3130526711db3` |
| `src/integration.mjs` | `1b7dddd94a0860f728f33fcd62ccd95aea64db923d2b32cdb3e5c1d0cda63f69` |
| `src/admission.mjs` | `a16677e5baa0fd056b6f8c498a7d41c6f2133bb2b81fb587a76009b184da6281` |
| `src/standalone.mjs` | `b373f8d2205733b8664ccded9db0443c6360c3bf5be9e70251810077e28484a6` |
| `src/interchange.mjs` | `81122f212f5ade766f363b3e299d6162875a8ff12292a558ac112ca2952e9580` |
| `src/annotations.mjs` | `0fe890a6df86fb9396fb6f90c0919f778a1c27c398afd5a39fce1e2f5403e9d9` |
| `src/renderer.mjs` | `663f87f82eb7a7589064350027d1ee5065df56d141aca8258ff73b3f817a9084` |
| `test/interchange.test.mjs` | `5807594461ad9ff80596f94b142353ba0a74d9525c5d5d5d96c07c6c86b20ad7` |
| `test/expanded-domain-acceptance.test.mjs` | `ff197a9f5e7e9350f1e356ccd09231992a4b9c6a465e383abfcb9de73e31c7f0` |
| `test/expanded-domain-cases.mjs` | `45f1a7c8599c50720ba7c270323ed765ffbc79948a46fd8733ba967041743f62` |

### Regression evidence hashes

These files are in `/workspace/scratch/32465a5b8472/`.

| File | SHA-256 |
| --- | --- |
| `pedigree-contract-red-20270102.log` | `d23d6636d05b8ca636e32edc32b4abfb8184c2b36fdb3c2425ff5c109e16fcc1` |
| `pedigree-contract-focused-green-20270102.log` | `ad45f841022b8494015060bf3948116317f871b42d20e0b5c9411c0bee2441ce` |
