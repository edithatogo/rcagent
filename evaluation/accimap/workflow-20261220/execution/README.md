# Retained local execution evidence

These are the captured outputs and receipts from the local commands described in
[the verification receipt](../verification-receipt.json). They contain public or
generated-synthetic engineering data only. They are evidence, not a runner or
new workflow.

The implemented files and frozen inputs are bound to remote commit
`6230644b4514238f33212d514f14242a65b390be` and tree
`eafcdf8a7278f871a4b0f7d57ab129e46434c705`, identical to the tested local tree.
The source-review receipts provide the individual file identities. Subsequent
handoff commits change documentation and retained evidence only.

## Interpretation

- `python-regression.txt` and its JSON command receipt record the completed
  422-test run, including the disk-related pytest cache warning.
- `node-final-0.txt` records all four new DOM cases passing after the fixture
  whitespace repair. The other final Node outputs record browser-host typing
  and discovery only.
- `full-validation.txt` and its JSON record stop at whole-project basedpyright.
  Exit 247 has no accompanying diagnostic. This is not a complete repository pass.
- `node-regression.partial.txt` has no final summary. It includes file-level
  failure markers for integration and metadata tests before execution was lost.
  Their causes are undetermined; no full Node or coverage pass is asserted.
- `static.json` retains the initial combined lint command's failure in generator
  import ordering. That import order was fixed; generator Ruff/format/ty/basedpyright
  subsequently passed. Whole-project Ruff/format/ty also passed as shown in the
  full-validation output. Empty Bandit/Vulture outputs accompany recorded zero
  exit codes. No failed historical command is rewritten as a pass.
- `regeneration.json` records identical before/after hashes for all four generated
  files after the generator's typed shape guards were added.
- `skill-conformance.json` is the actual live official/profile/drift receipt.
- `packaging.json` records review-only local artifacts, exact unchanged portable
  content, two-build determinism and client inventories. It does not record
  actual client execution, a new release or distribution of the Python/JS runtimes.

Original command JSON retains its local `quality-artifacts` log paths. The copied
outputs here use `.txt`; the partial Node output is explicitly named partial.
No archive or existing release asset is published by this evidence directory.

The final receiving-document check used the recovered standard-library Python
3.12.16 environment: repository governance validation and Git whitespace passed,
and all 24 relative links in the changed continuation Markdown resolved. The
previous locked virtual environment was unavailable after reconnection, so this
documentation check does not replace the locked runtime or full Quality gate.
