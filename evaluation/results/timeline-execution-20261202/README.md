# Actual synthetic timeline execution

[author-execution.json](./author-execution.json) preserves the complete actual
parser/control execution and scorer output, with source/runtime identities and
author validation. Its pending-hosted/receiving fields describe its original
local creation; current delivery state belongs in the
[Conductor checkpoint](../../../conductor/reconciliation/20261202-execution-followup.md).

The fixed methods are the existing invented-clause narrative parser and an
explicit abstention control. The new bridge supplies source-only views to the
parser, binds its output to opaque exact evidence spans, retains ambiguity and
records a complete attempt ledger. It loads no labels into the producer.

The frozen fixture has 14 scored cases with 44 known and 40 unknown slots per arm.
Actual rules execution answered 39 known slots correctly, with two abstentions
and one real parser resource-limit failure among its 14 attempts. All five missed
known slots remain eligible. These are visible-development software observations;
the 13 authored family IDs do not establish independent empirical families.

Run from the repository root with the locked validation environment:

```python
import json
from pathlib import Path
from tools.timeline_execution import execute_timeline_baselines

fixture = json.loads(Path("tests/fixtures/timeline-execution.json").read_text())
result = execute_timeline_baselines(
    fixture["manifest"],
    expected_fingerprint="sha256:4e218f1f98e604f95eb732b5e3739fa50646c455a3b6e9f84f29db5818d56b3f",
)
print(json.dumps(result, indent=2))
```

Keep the expected fingerprint separately from new predictions. Rehashing changed
labels does not establish a previous freeze. The API supports only its declared
rules/control harness, single recognised source line and uniquely bound fields;
unsupported order, multiple events, ambiguous clocks and conflicting witnesses
abstain. This is not event discovery, decision-time entitlement, learned-model
comparison, resource qualification or clinical validation.
