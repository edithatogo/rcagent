# DM03 native trial v1

This prospective synthetic engineering trial connects Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B to the shared native request/replay contract. It records no native model run and grants no runtime-route admission.

## Scope

Sixteen invented software-review cases cover eight fact patterns with two wording/option-order renderings each. Source completeness uses native noul (DM-F01); an advisory disposition and fixed candidate taxonomy use exclusive choice (DM-F03 and DM-F05); checklist completeness uses ordinal score (DM-F07). The reference labels are explicit constructed facts, not clinical gold data.

The adapter preserves complete probabilities, native scalar noul, unrounded expected ordinal score and separate provider confidence. Its DM02 primitive mapping uses fixed none/partial/complete level IDs and weighted_position semantics. It produces no capability receipt and leaves runtime_route_eligible false. DM-F04 typed extraction, continuous clinical risk, historical DM01/DM02 artifacts and production registry remain outside this version.

The installed shared contract, adapter, dependency declaration, lockfile, protocol and fixture must match frozen-inputs.json. The shared package is pinned to an immutable source revision. Native token counters are retained; a provider output_tokens counter is not evidence of generated prose.

### Source artifact compatibility

The pinned [shared source revision](https://github.com/edithatogo/models_lang/commit/ae72bcc2c39e2ea91319af5b11e29d69547ec987)
has no Git attributes enforcing LF checkout. Git with `core.autocrlf=true`
checks out its `contract.py` using CRLF; the source wheel preserves those bytes.
The freeze therefore lists exactly two reviewed raw SHA-256 values for that
single installed module:

| Artifact | Frozen field | SHA-256 |
|---|---|---|
| Canonical Git blob / LF installation | `shared_contract_sha256` | `b5af763a4eeb596a2e8b484fde65c39c3f658619d6257d301ee51171bc31146c` |
| Exact CRLF checkout / installation | `shared_contract_crlf_sha256` | `780d6c67b935dcd6df6fba4555b2b3607819d22d0a69aedc71f84a540f5f4d3e` |

Production verification hashes the installed raw bytes and accepts only those
two values. Mixed endings, bare CR and changed content are rejected. No input
normalisation was added: protocol, fixture, adapter, dependency/lock, bundle and
order-sensitive request hashes remain exact. Protocol and fixture bytes are
unchanged by this pre-consumption software correction.

Track 17 owns this compatibility allowance. Reassess both hashes on every
shared-package revision change; remove the CRLF alternative when a reviewed
upstream packaging/checkout contract guarantees canonical LF bytes and the
cross-platform receiving tests prove it.

The 16 December reproduction used a separate `core.autocrlf=true` checkout of
the exact revision and an actual wheel build with
`python -m pip wheel --no-index --no-deps --no-build-isolation`.
All 284 canonical LF characters became CRLF; checkout, wheel member and installed
module retained the exact alternative hash above. Before the correction, all
15 native consumer tests failed with `installed_shared_contract_mismatch` when
using that installed wheel. The new LF/CRLF regression first reported one pass
and one failure. After correction, all 23 native consumer tests passed against
both the LF installation and the installed CRLF wheel. They include content and
mixed-ending rejection, unchanged protocol/fixture byte rejection and the
existing raw bundle/request-order binding. This is a Linux reproduction of the
Git/build transformation; final native Windows receiving remains a hosted gate.

## Current execution policy — 16 December 2026

The current Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B task uses
**only free public runners**, under the
[shared execution policy](https://github.com/edithatogo/models_lang/blob/main/docs/free-public-decision-runners.md).
Run export, preflight and replay checks on this public repository's standard
GitHub-hosted CPU workflow. Native observations require the separately bounded
free public operator admitted by that policy; the generic shared recorder's
loopback live mode is not this task's dispatch route. Centrally retained public
ZeroGPU observations remain separate from this consumer's results.

If suitable free GPU hardware, memory or quota is unavailable, retain a deferred
outcome with the exact candidate/checkpoint, source, protocol, fixture and
request identities, the planned case denominator and the resource/quota reason.
Preserve actual partial responses and failures; distinguish unattempted calls
from calls whose outcome is unknown. Do not label deferred or replay evidence
as fresh inference. There is no fallback to paid Jobs, larger billed runners,
paid provider aliases, private/self-hosted runners or local model execution.

This is a current orchestration restriction. Existing frozen protocols, fixtures,
request hashes, shared contract pins and historical experiments remain intact.
Source, rights, runtime and task-qualification gates still apply.

## Offline commands

The following offline steps run in the standard public CI checkout:

~~~sh
uv sync --locked --extra decision-trials
uv run --locked --extra decision-trials python -m tools.native_decision_trial plan baselabs/mammoth-1 > bundle.json
uv run --locked --extra decision-trials native-decision-trial --bundle bundle.json --mode preflight --output preflight.json
uv run --locked --extra decision-trials python -m tools.native_decision_trial score bundle.json preflight.json > preflight-score.json
~~~

Preflight makes no model calls and retains all 16 cases as unavailable. To ingest a saved response map keyed by case_id, use the shared recorder:

~~~sh
uv run --locked --extra decision-trials native-decision-trial --bundle bundle.json --mode replay --responses responses.json --output replay.json
uv run --locked --extra decision-trials python -m tools.native_decision_trial score bundle.json replay.json > replay-score.json
~~~

The consumer never opens a network connection. It requires the complete ordered ledger, exact raw bundle hash, exact frozen request plan and exact model identity. Invalid responses remain explicit errors; missing records are rejected. Replay remains non-inference and unqualified, including when software metrics are numerically perfect.

Per-question metrics retain all planned cases, report conditional Brier/accuracy, and add expected-score MAE for the ordinal question. Paired changes jointly vary wording and option order. Do not combine unlike primitives into one performance claim. Actual per-response usage is preserved; missing counts stay unknown.

## Evidence and admission

Authored probability vectors in the tests verify engineering behavior only. No synthetic score qualifies a model, changes default routing, permits an action or supports a clinical claim. Before native execution, retain the exact source, runtime, attention-layout, device/resource and use/licence admission evidence required by the track. Keep future consumed bundles and runs immutable; changes after first native consumption require a new protocol version. Current pre-consumption software corrections must regenerate this snapshot and pass CI.

The affected native/DM02 contract and matrix suite passed 193 tests against the
installed CRLF wheel. Ruff lint/format, ty, Bandit, Vulture and repository
validation passed. Local basedpyright checking was killed (exit 247; a direct
bounded Node attempt exited 137), with no diagnostics; no local strict-type
pass is claimed. After the temporary filesystem reset, this five-file
correction was reconstructed from the exact PR source and recorded edits.
The adapter SHA-256 matched the tested value before publication. Exact-head
hosted strict typing, platform tests and coverage remain required.
