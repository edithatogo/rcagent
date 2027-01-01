# Pedigree 0.3 evidence inventory

This directory preserves original review findings, their final dispositions,
source hashes, local execution results and the non-executing profile inventory.
The [owning receipt](../pedigree-expansion-20270101.md) records current hosted
qualification and receiving separately.

## Published and local artifacts

The standards and runtime review Markdown files are retained verbatim. Paths to
probe scripts, `snapshot/`, `final-snapshot/` and temporary execution directories
inside those reports describe **local reviewer artifacts**, not files promised
to exist in this Git directory. Published JSON manifests preserve their inspected
source identities, and published result files preserve the observed outcomes.
The original reviewer scripts and snapshots remain in the retained delivery
evidence bundle; they are historical executions, not the maintained package test
entry points.

The maintained replay is `packages/mermaid-clinical-diagrams/test/`, including
independent expanded-domain, admission, interchange and strict-type cases. Run
the package's documented `test:coverage`, `check:types` and `render:examples`
commands. Browser execution remains restricted to the existing hosted workflow.
The review probes are counted separately from the 345 package tests.

The first candidate is `b64c72a4d5da214ef3c58774b4703e5a68865b7e`. Runtime review
repairs are in `db7a99d4be632e5c6ffa219be28a30b2735a498d`. The final source-review
contract-label change is explicitly bound by the refreshed standards addendum.
Use each manifest's file hashes, not a later branch name, to identify an inspected
source. The native-render manifest and local qualification inventory include the
final contract and actual output identities.

## Evidence roles

- `local-qualification.json` binds the full maintained source/test/configuration
  inventory, coverage log and strict-type/native-render results.
- `local-native-render-manifest.json` records 12 examples and 24 actual native
  SVG renders, with source/runtime/output hashes and an explicit local context.
- `pedigree-domain-review-*` preserves standards findings and refreshed approval.
- `runtime/` preserves initial code-review findings, final approval and probes.
- `profile-inventory.json` verifies only planning metadata shape and references;
  its `execution: not_run` is intentional and is not clinical execution evidence.
- `completion-audit.md` maps the original CM01.5 scope to maintained contracts.

None of these records establishes clinical validation, real-record accuracy,
public-release authority or upstream Mermaid acceptance.

## Final hosted and receiving records

- `hosted-qualification.json` binds the actual 345 Node / 135 browser / 24 SVG
  results to the tested source, original artifact IDs and verified ZIP digests.
- `hosted/` retains the original native manifest and contract log, plus the
  browser case summary derived from the original report with its raw hash.
- `receiving.json` records PR #371, actual receiving identities, required checks
  and exact issue-body readbacks.
- `final-checks.json` preserves the observed final check-run outcomes.

The complete original hosted ZIP files are retained in the delivery evidence
bundle. Replayed or aggregate results are not substituted for their original
run identities.
