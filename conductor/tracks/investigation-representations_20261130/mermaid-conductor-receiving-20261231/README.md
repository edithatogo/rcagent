# Mermaid Conductor submodule receiving check

The actual rcagent submodule at `.agents/workspaces/mermaid-conductor` passed
the installed doctor and the full T01-01–T01-04 installation prerequisite chain
after verifying the caller-staged published commit and its recursive checkout.

The [receipt](receipt.json) identifies the source commit, Git tree, catalogue
hash, mode-160000 Gitlink, stored origin and nested official Conductor pin.
The workspace remained clean after verification. The existing rcagent root
plugin pins were preserved.

| Task | Result | Evidence |
| --- | --- | --- |
| T01-01: native track discovery | Pass | [Receipt](T01-01.json) |
| T01-02: Gemini bridge preflight | Pass | [Receipt](T01-02.json) |
| T01-03: bootstrap syntax and pin | Pass | [Receipt](T01-03.json) |
| T01-04: genuine pinned installation | Pass | [Receipt](T01-04.json) |

Each `.log.json` envelope preserves the exact process output and its SHA-256.
These executions establish receiving installation. The workspace's other
local harness results and the hosted browser/build workflow retain their own
scope and source identities; this check does not claim a new diagram, provider
execution or production acceptance.

See the [integration record](../mermaid-conductor-workspace-20261231.md) for
the complete 42-task mapping and the pinned workspace's
`conductor/acceptance/20261231/README.md` for the implementation checkpoint.



Current workspace commit: `59baaad3910778091ea6f05c932940df7a129e67`.

[Previous local checkpoint](previous/0bc01776347881aeb676cdcae65990bca40575bd/receipt.json) remains bound to `0bc01776347881aeb676cdcae65990bca40575bd`. The [prior hosted receiving](hosted/52968529432/installation.json) remains bound to `356c24b51a60ecf613c4005831618efa8d7b3bda`; neither accepts the new pin.
