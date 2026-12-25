# CAW13 exact risk-framing contract

The preparation and scoring functions in tools/cognitive_autopsy_risk_framing.py
consume one caller-declared synthetic D3 case and a frozen numerical reference.
D3 replays the source, version, spans, recipient and decision cutoff. The reference
must identify an admitted event whose complete quote exactly matches the specified
population, horizon, numerator, denominator and binary-complement statement.
Changing an input requires a new reference digest and source-compatible statement.

The numerical probability is stipulated exactly; it is not estimated from an
observed population. Four derived forms hold the population, common frequency
denominator, horizon and uncertainty fixed: mortality percent, survival percent,
mortality frequency and survival frequency. Python Fraction supplies exact
arithmetic, including non-terminating percentages expressed as rational numbers.
No floating-point rounding is introduced into the oracle or absolute errors.

prepare_risk_framing returns controller-only provenance, reference probability,
source evidence and exact old/new representation text. risk_framing_inputs returns
only neutral slot IDs, generated numerical prompts and their own fingerprints.
Source-view identities, family labels and answer-reference fields are not producer
metadata. The prompt necessarily supplies the numerical evidence whose interpretation
is under test. It does not include the source's alternative risk representation.

score_risk_framing consumes supplied, fingerprint-bound responses. A completed
response supplies an exact nonnegative rational string in [0,1]. The planned four
slots survive absent responses, failed, timed-out, invalid, abstained, cancelled
and unattempted states. Malformed submissions fail closed; the existing runtime
adapter must record an actual malformed model response as an explicit invalid
attempt rather than omit it.

The result reports all-planned probability accuracy and coverage. Six planned
representation pairs are retained; evaluable pairs, equivalent pairs and pairs
that are both correct and equivalent remain separate. Consistently wrong answers
cannot count as numerically correct. All four variants are one declared family;
there is no family-level confidence interval from this single-family consumer.

This increment qualifies arithmetic and source/mutation/attempt boundaries only.
It has no I/O, model load, model invocation, treatment-choice judgement or clinical
risk estimation. Runtime session/cache isolation, randomized order, a matched
classical/encoder/generative comparison, multiple independent families, calibration
and an empirical framing experiment remain prerequisites for scientific CAW13
completion. Utility-dependent action optimality is deliberately not scored until
the alternatives, utilities, preferences and feasible choice problem are specified.

Reuse: existing D3 and evidence fingerprints, stdlib Fraction/Counter/combinations.
No generic inference engine, new benchmark framework, runner, dependency or
workflow. Protected PRs #289–291 and their frozen experiments are unchanged.
