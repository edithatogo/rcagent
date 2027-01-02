# Pedigree beta release and maintenance

This directory owns the bounded CM01.14 distribution increment. It preserves the
three exact 0.3.2 assets from the saved GitHub draft. It does not change shipped
package bytes, schema 0.3.0 or prior qualification evidence. The received
implementation is `4531d71676ba3725297b7332cdabbc31e09f7857`; automation has its own
revision and verifier hash in each new receipt.

## Release contract and execution

The reviewed [descriptor](release.json) binds the repository, existing draft,
target, prerelease tag, two successful source-bound receiving workflows and the
three exact assets. The [recovery receipt](evidence/asset-recovery.json) verifies
the original bytes, all 43 packed file identities and the review ZIP's internal
artifact manifest. Original evidence is retained unchanged.

The source-only workflow runs after successful Mermaid qualification of a push
to protected `master`, or a manual dispatch on `master`. Fork and PR events are
excluded. It uses the job's `GITHUB_TOKEN` with contents-write/actions-read
permissions; no personal token or paid provider is needed. It performs:

1. Independent rejection guards for source, qualification, namespace, release
   target and asset drift.
2. Exact qualified-source checkout and locked dependency installation with
   lifecycle scripts disabled.
3. Tarball reproduction and comparison against the recorded original digest.
4. The existing isolated consumer verifier using the actual retained tarball.
5. Readback of the exact successful receiving workflow records, saved draft and
   any existing tag. A missing tag is permitted only after an observed 404 for
   a still-draft release; a mismatched existing tag blocks every upload and
   publication. Recheck the tag before each remote mutation and after publication.
6. Upload of missing assets only. Existing mismatched assets fail; no overwrite
   or `--clobber` path exists.
7. Beta publication, tag-to-source verification, anonymous public download of
   every asset, byte/hash verification and the existing consumer checks against
   the actual downloaded tarball.
8. A publication receipt and release-note link to the executed workflow.

A published release with the completed verification marker and matching asset
digests is an idempotent no-op. A partial upload resumes only its missing files.
A publication whose download check failed remains failed evidence and is
rechecked on the next execution; publication is not relabelled a success.
Failed and successful receipts are retained for 90 days in Actions and copied
into permanent programme evidence during protected receiving.

Independent safety review found an earlier gap: a pre-existing draft tag was
checked only after publication. The retained `tag-preflight-red.log` reproduces
that refusal failure. `tag-preflight-green.log` records the repair, including
the permitted missing-draft-tag case, rejected missing-published-tag case and
no mutation calls after a mismatched-tag rejection. Prior rehearsals are
retained with their original verifier hashes.

For an offline rehearsal, use an unmodified Git checkout of the exact descriptor
source and a new evidence directory:

```sh
npm --prefix /path/to/qualified-source/packages/mermaid-clinical-diagrams ci --ignore-scripts
node .github/scripts/clinical-pedigree-release.mjs verify /path/to/qualified-source /tmp/new-release-rehearsal
```

The verifier accepts an optional local input archive and source directory. It
uses npm's documented local-tarball `pack` path, asserts byte identity, then
reuses all existing installed-file, lock, public-import, strict-type, native
registration, CLI and review-preparation checks. It records the executed
verifier separately from the historical package source. No duplicate consumer
implementation or runtime dependency is added.

For a later beta, retain its exact independently qualified assets, create a
reviewable draft and update the descriptor, notes and source qualification pins
through normal PR protections. Every shipped-byte change needs a new package
version. Altering automation alone does not permit rewriting a published asset.

## npm trusted publishing decision

Registry activation is **blocked by unverified namespace/package authority**.
An unauthenticated `npm view @rcagent/mermaid-clinical-diagrams name version --json`
returned E404 on 2 January 2027. That is neither proof that the scope is available
nor proof that the owner controls it. `private: true` and the descriptor's
`registryPublishing: false` remain enforced. The GitHub beta does not depend on
registry publication.

The official [trusted-publishing guide](https://docs.npmjs.com/trusted-publishers/)
requires npm 11.5.1 or newer, Node 22.14.0 or newer, a configured GitHub-hosted
workflow and `id-token: write`. The exact repository and workflow filename must
match the package's trusted-publisher configuration. Public repositories and
packages receive automatic provenance when published through OIDC. The
[npm trust command](https://docs.npmjs.com/cli/commands/npm-trust/) additionally
documents an existing package, write permission and two-factor-authenticated
setup as prerequisites. These external prerequisites have not been observed.

Once the owner establishes the actual namespace and existing package, configure
that package's trusted publisher for `edithatogo/rcagent` and a reviewed, dedicated
npm publication workflow. Bind the workflow to the exact qualified package,
remove `private` only in that authorised next-version change, grant `id-token:
write` only there and verify registry download/installation and provenance.
Do not introduce an inactive publishing job or a long-lived token while those
prerequisites remain unresolved. Source: npm documentation retrieved 2 January
2027; configuration and account authority are separate evidence.

## Export disclosure policy

| Output | Visible and hidden information | Admission and disclosure |
| --- | --- | --- |
| Native or standalone SVG | Symbols, labels, reading alternative and embedded canonical source metadata | The sharing decision must inspect all four. A hidden field is not removed by making a label invisible. |
| Canonical JSON | Complete supplied supported record, including provenance and findings | Preserve classification and operation-specific host policy. It is lossless source exchange, not de-identification. |
| Reduced FAM / Phenopackets component | Explicit mapped relationships and values plus field-specific loss report | Require each loss acknowledgement and the selected format's mappings; no inferred parentage or clinical status. |
| Interpretation ZIP | Synthetic sources, rendered outputs, questions, blank responses and separate expected key | It is a public preparation instrument, unsuitable as a blinded held-out evaluation set after answers have been seen. |

These rules reuse the package's existing admission, interchange and metadata
contracts. They do not authorise patient records or represent a change in
clinical policy. The eight original synthetic cases exercise each exported
representation in the retained package/review checks.

## Compatibility, maintenance and supersession

The supported beta runtime is the exactly tested Mermaid/core 13.0.0 pair. Node
24.24.0 is the qualified execution version; the package's broader engine range
does not prove every later Node version. Schema 0.3.0 is the canonical release
profile, with existing 0.1/0.2 acceptance boundaries retained. The old Mermaid
12 investigation package and upstream native acceptance have separate gates.

The repository owner receives defects through [rcagent #162](https://github.com/edithatogo/rcagent/issues/162).
For every beta release and dependency update, recheck the pinned Mermaid API,
dependency notices, NSGC source editions/corrections, application-profile
requirements and installed consumer. Record added and removed support explicitly.
Deprecations require a versioned migration note and preserved source/old-receipt
identities. There is no automatic compatibility expansion from a green package
install or from an upstream major release.

If a published artifact has a material defect, retain its evidence, add an
accurate release notice and qualify a corrective version. Do not move its tag
or replace its bytes. Any emergency removal is a separate owner/platform action.
The 1.0 decision remains contingent on the full programme's executed evidence;
this release mechanism does not promote beta engineering evidence into clinical
validation or upstream acceptance.
