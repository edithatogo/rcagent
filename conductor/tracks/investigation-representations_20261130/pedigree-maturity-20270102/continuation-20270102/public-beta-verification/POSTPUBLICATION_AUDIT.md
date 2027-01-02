# Independent public beta verification

**Passed.** Release 507225659 is public as the 0.3.2 prerelease. The release tag and target identify qualified commit`4531d71676ba3725297b7332cdabbc31e09f7857`. Publication workflow 53272847839 completed successfully from automation commit`4b12b0b4db4240ddc09e11f78b5c1053dd6b24a3`.

Release: https://github.com/edithatogo/rcagent/releases/tag/mermaid-clinical-diagrams-v0.3.2

Workflow: https://github.com/edithatogo/rcagent/actions/runs/53272847839

## Public assets

All three files were downloaded from their public release URLs without an Authorization header or cookie jar. Every response was HTTP200, and each exact byte count and SHA-256 matched the previously recorded qualified assets.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `distribution-manifest.json` | 24106 | `f7c6678349bf16e67dfddf06d8207d61c8de6644b5a1ff44fbb7299810609102` |
| `pedigree-interpretation-review-0.3.2-20270102.zip` | 80806 | `8d87d75b0b63e4986f47da5841570e43121f1ab0271f70e96a2eadd7175cd9ff` |
| `rcagent-mermaid-clinical-diagrams-0.3.2.tgz` | 83492 | `3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee` |

The downloaded tarball contains exactly 43 manifest-listed files; each file's size and SHA-256 match. The downloaded review ZIP has 30 members and all 29 receipt-listed artifacts match. Its 8 cases, 26 questions and 16 native SVGs remain preparation evidence, with zero warnings and no reader or clinical approval claim.

## Installed consumer

The unchanged package verifier from automation commit 4b12was run against the actual downloaded archive. On the third attempt, all nine expected command outcomes passed: npm pack preserves the supplied bytes; offline locked installation with disabled lifecycle scripts; public exports and native registration; strict TypeScript; standalone CLI; expected exit 1 and EEXIST on overwrite with unchanged output; native Mermaid CLI; and installed review preparation. All 43 installed package files match the qualified source. Runtime was Node 24.24.0, Mermaid/core 13.0.0 and TypeScript 7.1.2. Review preparation produced8 cases / 26 questions / 16 SVGs / zero warnings.

The first two attempts failed at offline installation with explicit ENOTCACHED errors for TypeScript and Mermaid archives. They are retained unchanged. A separate prerequisite operation restored only the consumer dependencies using the qualified seeded lock, verifying each version, URL and integrity. The successful attempt used a new isolated consumer and new evidence directory; the gate remained offline and unchanged. These failures concern the local cache prerequisite and are not omitted from the audit.

## Evidence and scope

`POSTPUBLICATION_AUDIT.json` indexes the exact API snapshots, download receipts, content verification, all failed and successful consumer command logs, and cache restoration. `installed-public-consumer-attempt-3/distribution-manifest.json` is the successful receipt. The containing archive has a per-file manifest and was reopened to verify every entry.

This closes the independent public-asset and downloaded-consumer check for the qualified 0.3.2 beta. It does not qualify later runtime changes, assert npm publication or owner namespace authorization, or grant clinical/deployment approval. The earlier local prepublication rehearsal remains separately retained. No remote mutation was made by this audit agent.
