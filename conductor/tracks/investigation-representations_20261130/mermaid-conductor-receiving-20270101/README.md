# Mermaid Conductor receiving evidence — 1 January 2027

The [fresh local receipt](local/receipt.json) verifies the published workspace
`a025d67d334c79c22b48913ea8fbdddfd414093f`, tree
`47aa42d99b33a59e5c69bc780a72eb08d49b1699`, and catalogue SHA-256
`1a9a55fa0c3d90254a617e055334f761cef85c4f7b11579462cd8c43fd583a26`.
It checks the staged mode-160000 Gitlink, declared origins, source and nested
Conductor identities, clean checkouts, actual installed doctor and fresh
T01-01–04 receipts. All four task receipts remain current after execution.

The [separate hosted source qualification](../mermaid-conductor-hosted-20270101/52989122917/README.md)
records 30 infrastructure tasks, 95 harness tests with actual Chromium, the
actual preflight smoke, 70 Python and nine Node provenance cases, build/types,
full lint and upstream units. Local installation receiving has a narrower
scope and does not replace that qualification or the current rcagent head's
required hosted checks.

## Preserved history and discriminating regressions

- [Final PR #353 hosted artifact](prior-hosted/52980008297/README.md): all 27
  original files remain bound to source59, its tested rcagent merge revision,
  final PR head and eventual protected merge.
- [Receiving metadata regressions](regressions/README.md): two deliberately
  stale metadata records were accepted by the original workflow and rejected
  by the repaired workflow. Red and green inputs are byte-identical. The
  actual inline Python program was executed; its source snapshots, commands,
  reports and original log bytes are retained.
- [First local helper attempt](attempts/log-label-collision/receipt.json): the
  helper stopped when nested Gitlink and source-tree checks reused one log
  filename. No doctor/task completion was recorded. The subsequent execution
  used unique labels and freshly ran the complete receiving chain.

Earlier evidence under `mermaid-conductor-receiving-20261231` and
`mermaid-conductor-hosted-20261231` remains unchanged. Subtree inventories
retain their original scope, while this directory's `sha256.json` covers all
current files beneath it except that top-level inventory itself.

## Record semantics

The evidence-only helper writes its results to a new staging directory and
reports `evidence_promoted: false` and `metadata_updated: false`. Those fields
describe the helper's own operations. Repository integration separately
copies the evidence without changing its bytes and updates the current
machine record. The local receipt's `rcagent_base_commit` identifies the base
actually inspected; publication and current-head hosted receiving have their
own GitHub identities.

Protected receiving requires the current branch's repository checks and
**Pinned workspace installation and T01-04** workflow. That workflow now
compares the actual Git tree and catalogue SHA-256 with the integration
record and includes both identities in its installation report. Earlier
source or PR-head results cannot establish that current result.
