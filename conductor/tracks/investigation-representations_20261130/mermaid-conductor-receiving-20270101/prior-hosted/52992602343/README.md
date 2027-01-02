# Historical hosted receiving — PR #359, run 52992602343

This archive retains the original hosted installation acceptance for Mermaid
workspace `a025d67d334c79c22b48913ea8fbdddfd414093f`. The original
[installation report](installation.json) passed, all four T01-01–04 receipts
report `pass`, and the installed doctor passed. Its scope excludes npm,
provider, browser and production-diagram qualification.

| Revision role | Exact identity |
| --- | --- |
| Final PR #359 head | `cacfd46f155623ad82433d0dd60a64789757d8a0` |
| Receiving base | `fb1fc72c2ec00486279bd853d747bda2dffded71` |
| Actual tested pull-request merge | `ac9e3fa6689ca9706fd1f90d16617dd69f5dff3e` |
| Resulting PR #359 squash merge | `65a440962d2f8f37b5994d7b7f6c755e8d646910` |
| Mermaid workspace | `a025d67d334c79c22b48913ea8fbdddfd414093f` |
| Mermaid source tree | `47aa42d99b33a59e5c69bc780a72eb08d49b1699` |
| Nested Conductor | `6e8f9a860bcdd6a2c423473c12e745200688c633` |

The catalogue SHA-256 is
`1a9a55fa0c3d90254a617e055334f761cef85c4f7b11579462cd8c43fd583a26`.
These are distinct source, reviewed-head, tested-checkout and eventual receiving
identities. The original report and logs are not relabelled as the squash merge.

## Native evidence

- [Run 52992602343](https://github.com/edithatogo/rcagent/actions/runs/52992602343),
  attempt 1, completed successfully on PR head `cacfd46f`.
- [PR #359](https://github.com/edithatogo/rcagent/pull/359) records the successful
  merge and its source/base identities.
- Original native metadata is retained in [the artifact list](native/artifact-list.json),
  [workflow run](native/workflow-run.json), [job steps](native/workflow-jobs.json)
  and [pull-request record](native/pull-request.json).
- [artifact-origin.json](artifact-origin.json) maps every original member to its
  retained path and records original hashes, byte lengths and ZIP CRCs.

## Artifact preservation

The exact [original ZIP](mermaid-conductor-workspace-52992602343-1.zip) is
artifact `18341680611`, 18,180 bytes, with SHA-256
`2cc52607e7ba2463e062a418b03238a488ae7dde5cbc5fcb16ea3d1705061a62`.
The native digest, ZIP CRCs, unique member names and safe relative member paths
were checked before preservation. All 28 original members are retained.

Original JSON reports keep their exact bytes. Original logs use the existing
reversible `.log.json` envelope: encode `text` as UTF-8 and verify `bytes` and
`sha256` to reconstruct the source. [sha256.json](sha256.json) inventories every
file in this archive except itself, including the unchanged original ZIP.

[preparation-integration-record.json](preparation-integration-record.json) is
the exact original integration record before historical receiving reconciliation,
Git blob `89d5cb3d0ea4ae147f98872d3e32f9f2627a6c20`, last changed by PR #359.
Its pre-merge status statements are historical preparation evidence.

This artifact proves the stated historical installation result. It does not
transfer acceptance to a new source or rcagent head, qualify the nine remaining
production/provider tasks, or establish clinical validation or release.
