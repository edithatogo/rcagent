# Existing implementation audit contract

## Run modes

The runner at `scripts/audit-implementations.mjs` is an engineering aid for a
trusted rcagent checkout. Default mode inventories files and registration only.
`--execute --output <directory>` runs the existing package's coverage, strict
browser typing and example-rendering commands. Add `--browser` for actual
Playwright execution. It does not install packages or browsers, fetch GitHub,
call models or change implementation files. Tests/builds create ordinary ignored
outputs; reports and command logs go to the selected directory.

Execution mode requires a POSIX host for command supervision and observed
descendant cleanup. This is not escape-proof process isolation for hostile code.
Windows supports source inventory; `--execute` rejects before launching project
code there. Actual browser execution is restricted by the existing harness to
hosted GitHub Actions; Chromium installation alone does not permit a local run.
Do not spoof CI environment variables. Hosted execution uses the Ubuntu workflow.

Use locked dependencies and a fresh output directory. Inspect current scripts
before execution. Do not run tests from an untrusted checkout under the assumption
that the runner provides sandbox isolation.

## Interpret evidence precisely

The separate `profile_inventory` follows the
[planned-domain contract](domain-profile-contract.md). It validates versioned
metadata and source/correction references, with `execution: not_run` and
`domain_acceptance: not_established`. It does not add registered types, execute
acceptance cases or validate an external standard. Missing or malformed current
profile metadata makes the source audit incomplete. Historical source with no
profile capability is explicitly `not_applicable`; it receives no new qualification
claim. The imported helper is bound to the audited source alongside the runner.

- **Inventory:** require every expected registered type, definition, renderer,
  documentation, example and focused test. Validate the declared keyword and
  catalogue/registry agreement. Hash the actual source, tests, scripts, lockfiles,
  workflow and skill. An absent, malformed or drifting catalogue fails.
- **Execution:** validate generated output trees, remove disposable compiled
  output and require a fresh build with emitted JavaScript and declarations for
  the snapshotted TypeScript sources before the test gates. Record the fixed argv command, actual exit/result, timing and
  log identity. Source-only gates remain `not_run`; a missing binary, timeout,
  incomplete output or failed requested command does not become a pass.
- **Source identity:** record the actual running auditor's path and hash, requiring
  agreement with the target checkout before execution. Record HEAD and scoped dirty state alongside content
  hashes. Check source again after execution. Hashes identify content but do not
  prove correctness, provenance of an external claim or independent review.
- **Browser:** use actual retained browser results. A discovered matrix or an
  earlier run against different bytes is not current execution. The current
  suite has two themes and three presentation projects, including 200% CSS
  presentation; it does not test native browser zoom or all native diagram types.
  Each project must report all 173 passing cases with no retries, failures or skips.
  The 519 cases include the original 84 diagram cases. SVGs and screenshots are
  file attachments in the hosted artifact. The JSON report retains their paths
  and the geometry receipts. Its limit remains 32 MiB. Source files and other
  audit evidence retain the 8 MiB limit.
- **Historical evidence:** link original qualification, resource repair and final
  receiving records with their exact sources. Do not relabel their counts or
  timestamps as the new audit's results.
- **Delivery:** verify GitHub independently. This offline runner does not confirm
  that a PR is merged, a branch is protected, an issue is closed or a package was
  released. Cached PR links in the catalogue are navigation, not live state.

The gate logs remain the source for exact test counts, skips and coverage. The
runner's command success does not establish comprehensive semantic correctness,
method acceptance or clinical validity. Retain every failed run separately and
reproduce findings before changing code.

## Type-specific review questions

| Type | Required review beyond file presence |
| --- | --- |
| Bowtie | Hazard/top event, barrier side and route identities; serial/parallel controls and explicit gaps; supplied effectiveness remains an assertion. |
| Fault tree | AND/OR decomposition, DAG/reachability and shared event identity; no probability or independence claim. |
| Event tree | History-specific branches, conditional probabilities, complete/partial paths, null/underflow handling and independent arithmetic. |
| Causal loop | Complete signed cycle, parity, unknown polarity and delay notation; no dynamic simulation or causal estimate. |
| XmR | Frozen baseline, independent limits, null-induced range gaps, denominator/units and extreme numeric scaling. |
| FRAM | All six aspects, output-to-exact-port couplings, background source/sink rules and functional cycles. |
| AcciMap | Declared levels and typed assertions; canonical six-level profile remains with the existing domain owner. |
| STAMP | Control versus feedback, absent feedback, constraints and explicit unsafe-action context; bounded CAST/STPA views. |
| Domain Storytelling | Shared actors, sentence-specific objects, concurrency, reverse chains, groups and exact annotations. |
| BPMN subset | Pools/lanes, event/gateway symbols and sequence/message flow boundaries; unsupported advanced features reject explicitly. |
| Swiss Cheese | Supplied ordered layers/gaps, uncertainty and trajectory constraints; no invented holes or inferred effectiveness. |
| SEIPS | Work-system categories, separate as-done/as-imagined occurrences, typed comparisons and no inferred missing components. |

Inspect the existing shared negative tests for malformed inputs, stale state,
hostile labels, preserved CLI outputs on failure, source frontmatter/init
configuration, generated SVG resources and native-parser registration coexistence.
The standalone wrapper's policy and raw external registration have different
boundaries. SVG metadata and text alternatives retain supplied source content.

## Issue reconciliation

Fetch the current issue body immediately before updating; preserve historical
proposal and negative evidence. Put one uniquely marked dated reconciliation
section near the top, linking the exact type PR/head, receiving merge and current
audit/skill PR. For native reuse, cite the native-compatibility test and profile
scope instead of inventing a specialist implementation PR. Keep the issue open
when canonical conversion, method qualification or deployment criteria remain.

Re-read edited bodies and actual PR metadata. Do not infer native GitHub parent
edges from Markdown cross-links. Keep upstream Mermaid issues and releases
separate; updating rcagent's tracking does not authorise messages upstream.

