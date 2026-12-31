# Historical hosted receiving — run 52980008297

This archive retains the original hosted **installation** acceptance for Mermaid
workspace source `59baaad3910778091ea6f05c932940df7a129e67` (source59).
The original [installation report](installation.json) passed, the T01-01–04
receipts report `pass`, and the [doctor report](installed-doctor.json) reports
`installed` with no diagnostics. The installation scope expressly excludes npm,
provider, browser and production-diagram qualification.

| Revision role | Exact identity |
|---|---|
| Tested rcagent pull-request merge revision | `12cc6efe97930f8ad5735e50534f4f8f6ff0e1ec` |
| Mermaid workspace source | `59baaad3910778091ea6f05c932940df7a129e67` |
| Nested Conductor source | `6e8f9a860bcdd6a2c423473c12e745200688c633` |
| Final PR #353 head | `2b370487a62a43f663c27d023b00c729ddfff00a` |
| Eventual PR #353 merge | `54eec898f4be83e4c3ebd012445411f42481b932` |

The actual tested revision comes from the original report and revision log.
The final PR head and merge identities were supplied with the archive task from
prior hosted verification; the retained Track 18 plan also records the merge.
They are retained as separate identities, without relabelling the tested commit.
See [the hosted run](https://github.com/edithatogo/rcagent/actions/runs/52980008297)
and [PR #353](https://github.com/edithatogo/rcagent/pull/353).

## Artifact preservation

[artifact-origin.json](artifact-origin.json) records artifact `18335877004`,
job `164036578073`, the 27 original member names and hashes, and each retained
path. The supplied ZIP is 17,878 bytes with SHA-256
`3abc50340f444b533f60dee01aa6452010ced34e91b939cf18a1f23ac8955176`.
Its identity and all member CRCs were verified before archiving.

Original JSON reports retain their exact bytes. Each original `.log` is stored
as a reversible `.log.json` envelope: encode its `text` as UTF-8 and verify
`bytes` and `sha256` to reconstruct the source log. [sha256.json](sha256.json)
inventories every retained file in this subtree except itself. The original ZIP
remains in the task's external evidence directory; the repository retains all
of its report and log content through these mapped files.

This is historical source59 evidence. It does not establish receiving or
qualification for the current source changes.
