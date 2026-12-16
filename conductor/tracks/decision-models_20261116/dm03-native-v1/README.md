# DM03 native trial v1

This prospective synthetic engineering trial connects Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B to the shared native request/replay contract. It records no native model run and grants no runtime-route admission.

## Scope

Sixteen invented software-review cases cover eight fact patterns with two wording/option-order renderings each. Source completeness uses native noul (DM-F01); an advisory disposition and fixed candidate taxonomy use exclusive choice (DM-F03 and DM-F05); checklist completeness uses ordinal score (DM-F07). The reference labels are explicit constructed facts, not clinical gold data.

The adapter preserves complete probabilities, native scalar noul, unrounded expected ordinal score and separate provider confidence. Its DM02 primitive mapping uses fixed none/partial/complete level IDs and weighted_position semantics. It produces no capability receipt and leaves runtime_route_eligible false. DM-F04 typed extraction, continuous clinical risk, historical DM01/DM02 artifacts and production registry remain outside this version.

The installed shared contract, adapter, dependency declaration, lockfile, protocol and fixture must match frozen-inputs.json. The shared package is pinned to an immutable source revision. Native token counters are retained; a provider output_tokens counter is not evidence of generated prose.

## Offline commands

Run from this checkout:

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
