# H6 bounded HEAPS shadow-evaluation protocol

## Scope and entry gate

Version 1.0 is an original, generated-synthetic measurement contract for the
existing HEAPS packet consumer. The offline scorer consumes supplied assessments;
it does not run a model, assemble a new packet, choose a review route, approve a
review or submit to an incident system. The existing H4/H5 public interface
remains the preparation and packet-integrity boundary.

The qualification scope is software arithmetic and input handling. Current
authorised local instruments and practice observations were unavailable. No
observed clinical review time, human-comparator performance, CHHHS conformity,
operational acceptance or patient benefit is claimed.

Operational study entry remains blocked until the current blank Queensland
instrument, controlled CHHHS procedure/adaptation, inspection rights, local
field/step disposition and exact data/use/evaluator authority are recorded.
See [source alignment and blockers](../../conductor/tracks/qld-heaps-review_20261116/h6-source-alignment-20261220.md).
The current scorer accepts only generated-synthetic, fully-local declarations.
A declaration is not de-identification or evidence that a supplied record is safe.

## Freeze before assessment

The plan fixes a study ID, visible synthetic reference origin, one to four
conditions and one to sixteen cases. All case-condition combinations are planned
slots (at most 64). Each case fixes its raw-byte case digest, case-family ID,
material-item IDs, concern IDs, escalation opportunities with required/not-required
labels, and action IDs. A copy/replay of identical case bytes must keep the same
family. Different digests can still be related; the custodian must record those
families correctly. This guard alone does not prove biological or statistical
independence.

An independent reference-authoring step must identify material items and concerns
from the source packet before seeing candidate outputs. Record source locators
and rubric reasons in the retained assessment working paper; IDs in this compact
plan link to that inventory. A fixture visible during development is not held-out
performance evidence. Freeze the raw plan digest separately from the observations
and pass it as an explicit API/CLI argument. Both that argument and the observations'
plan binding must match the actual plan bytes. Rewording, reordering, adding a case,
changing a threshold or altering a reference requires a new plan revision/digest.

Each supplied attempt identifies its case and condition, state, declared packet
manifest digest, synthetic reviewer ID, effort observations and assessment.
A completed attempt must assess every frozen material item, concern, escalation
opportunity and action exactly once. Its emitted-claim inventory has unique IDs.
Review must separately confirm that inventory is complete; the scorer cannot
discover unlisted claims in a report. Missing entire attempts become explicit
not_run slots. Failed and abstained attempts retain their reason and measured
work but cannot carry completed assessment scores.

Packet and evidence-reference identities in the assessment are **declared**.
The scorer does not receive the raw source packet or verify those identities,
semantic support, local authority or reviewer measurements. Retain independently
verified packet manifests and original assessment records alongside a future
authorised study. Result fields explicitly preserve this verification limit.

## Endpoints and denominators

| Endpoint | Recorded judgement or measurement | Reported denominator and missingness |
| --- | --- | --- |
| Material omissions | Each frozen material item: retained, omitted or uncertain | Omission rate among retained/omitted items; expected opportunities, uncertain, unassessed and judgement coverage separately |
| Unsupported claims | Each inventoried emitted claim: supported, unsupported or uncertain | Unsupported rate among supported/unsupported claims; uncertain claims and judgement coverage separately; no claims means null rate |
| Concern fidelity | Each documented patient/family concern: faithful, distorted, omitted or uncertain | Faithful rate among faithful/distorted/omitted concerns; full frozen concern denominator and missingness retained |
| Reviewer correction effort | Correction seconds and number of substantive corrections | Total measured values, measured slots and missing slots; correction time is part of review time |
| Workload | Preparation seconds plus total review seconds | Total only for slots with both measurements; unsuccessful attempts' recorded work counts; null is never zero |
| Escalation reliability | Each frozen escalation opportunity: flagged, not_flagged or uncertain | Correct flags divided by all required opportunities, including unassessed slots; missed, false alerts, correct non-alerts, uncertain and unassessed states remain separate |
| Action follow-through | Implementation, process, outcome, balancing and effectiveness states | Separate state counts and expected/unassessed action denominators; no combined complete/success score |

A material item is an element whose omission could change review interpretation,
safety learning, concern representation or follow-through. Reviewers must explain
that judgement in the retained working paper. Faithful concern representation
requires preserving attribution, meaning, qualifications and unresolved disagreement;
a matching phrase or participant attendance is insufficient. Uncertainty is a
permitted result in every judgement group. Contradictory accounts remain available
for adjudication; a reviewer must not silently convert them into one agreed fact.

Escalation scoring measures preservation of the frozen review/escalation need,
not actual referral, response, notification or external submission. The
required/not-required labels are synthetic reference labels, not newly activated
Queensland policy rules. Unknown requirements must be resolved in the reference
design or held outside a scored operational study.

Effort numbers must be finite and nonnegative, with a one-day bound per slot
component. Correction counts must be integers. Known correction time cannot exceed
known total review time. Correction time is not added again to workload. Zero is
an observed zero; unknown/not measured is null.

A positive implementation or measure-observation annotation requires declared
evidence references. Supplied demonstrated effectiveness additionally needs
completed implementation, outcome and balancing observations, with separate
effectiveness references. This is a conservative synthetic scoring admission rule,
not a clinical test of effectiveness. The output never infers effectiveness from
completion, observed measures or report quality.

## Paired interpretation and limitations

Conditions share the same frozen case inventory. Results retain the full slot
ledger and identify cases completed under every condition. Review paired
case-level observations before comparing aggregate condition results; differing
completion or assessment coverage can bias a pooled comparison. Retain family
groupings for any later uncertainty calculation. This version deliberately
performs no significance testing, automatic acceptance threshold, confidence
interval, causal-effect estimate or operational decision. Those require an
appropriate prospectively fixed design and actual admitted observations.

No scalar quality score can override an unsupported material assertion, omitted
concern, unhandled escalation or missing local authority. Clinical and
organisational decisions remain with authorised people. Repository review is by
the standing acceptance, evidence-integrity and safety/privacy agent panel.

## Reproduction

Install the existing locked environment described in [H4 usage](./h4-usage.md).
Then run:

    uv run --no-sync pytest -q tests/test_heaps_shadow_evaluation.py tests/test_heaps_h6_reporting.py

    uv run --no-sync python -m tools.heaps_shadow_evaluation \
      --plan tests/fixtures/heaps-shadow/plan.json \
      --observations tests/fixtures/heaps-shadow/observations.json \
      --plan-sha256 14bfa3cc4aca30af31c931b3d8afab8c3522d0401ab9fe259ef6ed25a508cc76

The Python API is
`evaluate_shadow(plan_bytes, observations_bytes, *, expected_plan_sha256)`.
The CLI writes deterministic JSON to stdout and exits 2 for admission failures.
It reads bounded regular files, performs no network call and writes no input file.
Its result binds the raw plan, observations and evaluator source identities.

The authored arithmetic fixture has four planned slots from two replays of one
synthetic family: two completed assessments, one failed attempt and one absent
attempt. Deliberately different scores and times are manufactured controls,
not measured HEAPS performance or a claim that one condition is better. Both
declared packet identities point to the existing historical synthetic H3 manifest;
the scorer does not claim to have generated or requalified those packets.

The frozen H3 oracle and H5 protocol remain unchanged. The new report views change
report/manifest bytes; existing detached approval checks still apply, and historical
positive H5 results do not automatically qualify modified report source.
