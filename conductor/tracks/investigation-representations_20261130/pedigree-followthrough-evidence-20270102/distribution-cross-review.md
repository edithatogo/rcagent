# Pedigree distribution follow-through: independent cross-review

Date: 2 January 2027 (Australia/Brisbane). Reviewer: `/root/pedigree_clinical_gap`.

## Disposition

**Accepted within the inspected distribution and integration scope. No material unresolved finding was identified.** This is a read-only review of another author's distribution lane and the root integration changes. I made no repository edits and did not rerun the distribution or integration suites.

I authored the synthetic interpretation instrument in this increment. That work is not independently approved by this receipt. My inspection of its installed invocation below establishes only what the distribution wrapper executed and retained; it is not an independent review of the instrument's clinical content or evidence contract.

## Scope and source

Reviewed the distribution contract, verifier, copied installed-consumer fixture, focused tests and distribution documentation in `/workspace/scratch/32465a5b8472/rcagent-pedigree-followthrough-20270102/packages/mermaid-clinical-diagrams`, plus the root-owned main contract companion binding, package metadata and `.github/workflows/mermaid-diagrams.yml`.

### Actual artifact and source identity

The verifier uses actual `npm pack --offline --ignore-scripts`, checks the real packed inventory and tarball integrity, then installs that tarball into a newly created temporary consumer. It does not pass source-checkout imports off as installed-package evidence. It checks the installed package's real path against symlinking and compares every installed shipped file with the recorded source bytes.

The retained first consumer receipt identifies package/installed version **0.3.2**, Node **v24.24.0**, Mermaid/core **13.0.0**, and TypeScript **7.1.2**. I independently read the tarball, recomputed its SHA-256 and compared all **43 archived file members** with their declared byte lengths and SHA-256 values. All matched. I also compared every receipt-bound source file with the current working files; none differed at review cutoff.

The installed fixture uses the public package name and installed manifest paths, checks the exact public exports, canonical JSON preservation, explicit synthetic/default-denied input, direct registration and the runtime's manifest-declared lazy registration. Both themes execute and the lazy loader executes exactly once. The installed TypeScript consumer imports the public package and compiles with the stated strict settings.

### Dependencies and failure handling

The isolated consumer receives a lock seeded from the source lock. Its lock update and installation are both explicitly offline, with lifecycle scripts, audit and funding operations disabled. Each retained dependency's version, resolved location and integrity must match the source lock; the verifier allows pruning development tools but rejects additions or drift. Missing cache data causes failure, with no online retry or skipped consumer.

Command handling distinguishes numeric exit status, process errors, signals and killed processes. The expected standalone overwrite refusal cannot be satisfied by a timeout, spawn failure or signal. Its retained execution shows ordinary exit **1**, no process error/signal/kill, an `EEXIST` diagnostic and preservation of the original SVG. Unexpected command/assertion failures are caught, produce a failed manifest and propagate a failing process status. Existing evidence destinations are refused before replacement. Receipts and logs from an existing result are not reused as a fresh execution.

The focused suite independently checks omitted public targets/licence, accidental source material, duplicates, undeclared paths, package-local documentation links, dependency drift and the distinct process-failure cases. I read its retained result: **29 passed, zero failed/cancelled/skipped/todo**. This was the author's execution, not mine.

### Integration and scope claims

The main contract binds both companion IDs, actual paths and executable package commands. Negative checks reject a nonexecuting distribution command and a missing companion contract file. The Node coverage suite discovers the focused tests. The workflow then independently runs `test:package`, `review:prepare`, strict type checks and native example rendering before the separately required hosted browser job. Its artifact step retains both distribution and interpretation output, including failure evidence, and the existing source coverage thresholds remain unchanged.

The installed consumer also executes both the package's fixed-policy standalone CLI and Mermaid's `--plugin` CLI. Documentation correctly distinguishes their configuration/policy scopes. The separate optional plugin-autoload package is not claimed as tested by the committed gate; the actual manifest-declared lazy path is named accurately.

The wrapper executed the installed review-preparation command from the temporary consumer, without a source lockfile/test directory, and retained its 8-case/26-question/16-SVG prepared receipt with no reader observations or clinical/deployment/data-use authority. This is portability evidence only.

The documentation correctly distinguishes a nested repository source archive from an installable npm tarball, installation from registry publication, and a versioned URL from verified immutable release state. Registry namespace ownership, upstream acceptance and clinical qualification remain separate. Package `private: true` is preserved.

## Inspected execution evidence

Directory: `/workspace/scratch/32465a5b8472/pedigree-distribution-repair-20270102/packed-artifact-first`.

All nine retained command records have their expected ordinary exit codes: pack, consumer lock, consumer install, public consumer, strict types, standalone CLI, expected overwrite refusal, native Mermaid CLI and installed review preparation. No command record has a process error, signal or killed flag. The overall receipt reports `passed`.

- Tarball: `rcagent-mermaid-clinical-diagrams-0.3.2.tgz`, **83,398 bytes**.
- Tarball SHA-256: `0c113c929edd452919e161ca636b2204f9eb54e199707cd735f5f77ba2c74763`.
- Distribution receipt SHA-256: `1ab6302a00473624a914522a40454ba4cac5c087aac2c861432c2c2575abd93f`.
- Source receipt matches current inspected files at this cutoff. Later edits require their own final execution identities.

## Exact reviewed files

| File | SHA-256 |
| --- | --- |
| `distribution-contract.json` | `0505d807c79d6f179fd4dd3e3b5160747eabcc59203995e51cabd3359af985bf` |
| `scripts/verify-package.mjs` | `ef9bbbc51c89b2b7a1876ba1ad21f8bd4219b07059c8e35515d4dd8e7035f6c9` |
| `test/fixtures/packed-consumer.mjs` | `7b0f606192628fb24af06245d3db7e9c99f969b6f2da1a4b40b18001a6c31104` |
| `test/packaged-consumer.test.mjs` | `c6c2b702a215af7c437efcbd5aa3524fb0894c71ab55eefc36fa148fae744b64` |
| `docs/distribution.md` | `99337cc4e1bea1993b19d7bc65b5841e83a3a40e57d683ff97d9ce35fd186393` |
| `contract.json` | `8556ef0e439a6be80c7cbf164f65d16c069c87b8a1daba960a2e27da93278996` |
| `test/contract.test.mjs` | `05fe8d2ef7fae8f76969eea4a9f36a71dfa592e711637e60124b62a3770cf9ac` |
| `package.json` | `8ccf3dde697f8cadf6821f22b0073d060332c52e6a73f87f98e4aa5432ea8bb9` |
| Root `.github/workflows/mermaid-diagrams.yml` | `a3adf5d0695017eece1627dce7b1f5664f1005181906aae732598a6def681ce5` |

Root owns the final full integration, hosted execution, receiving and any publication evidence. This review does not certify unfinished gates or infer release/clinical approval from software tests.
