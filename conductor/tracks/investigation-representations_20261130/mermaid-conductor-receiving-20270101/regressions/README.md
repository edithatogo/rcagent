# Receiving metadata regressions — two negative cases

This archive preserves actual local receiving-script runs with deliberately stale
metadata. It covers exactly **two negative cases** against Mermaid workspace
source `59baaad3910778091ea6f05c932940df7a129e67` (source59).
It is not a receiving run for the new source or a production-diagram acceptance.

| Corrupted field | Original workflow result | Revised workflow result |
|---|---|---|
| `workspace.tree` | Exit 0; stale metadata accepted | Exit 1; `Checked-out workspace tree differs from its record` |
| `workspace.catalogue_sha256` | Exit 0; stale metadata accepted | Exit 1; `Checked-out catalogue SHA-256 differs from its record` |

[comparison.json](comparison.json) records both results and verifies that each
red/green input record is byte-identical. The input did not change to manufacture
a green result: only the workflow implementation changed. The original
[red summary](red/summary.json) correctly remains `passed: false`; the
[green summary](green/summary.json) records successful rejection of both stale
inputs. The green installation reports consequently retain their original
`status: fail` values.

## Reproducibility and preservation

[artifact-origin.json](artifact-origin.json) maps every original evidence file to
its retained path and raw-byte hash. Original JSON records, summaries and reports
retain their exact bytes. Logs are reversible UTF-8 JSON envelopes: encode
`text` as UTF-8 and check their recorded `bytes` and `sha256`.
[sha256.json](sha256.json) inventories every retained file except itself.

The [temporary regression helper](sources/check_receiving_metadata.py.json) is
retained as source text, together with full before/after workflow snapshots and
the installation Python step extracted exactly as that helper extracts it:

- [Before workflow](sources/workflow-before.yml.json), from Git commit
  `0be97cb2920a62fafadd5177636b02d819fea073`.
- [After workflow](sources/workflow-after.yml.json), captured from the current
  working-tree file at archive time and identified by its own content hash.
- [Before installation step](sources/installation-before.py.json) and
  [after installation step](sources/installation-after.py.json).

These snapshots support reproduction without rewriting the original reports or
inventing contemporaneous workflow hashes. The helper retains its original
scratch paths; use a disposable checkout with the recorded source59 workspace
and a new output directory when reproducing the negative checks. Keep the
retained red and green evidence immutable.
