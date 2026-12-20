# CAW16 trace projection engineering evidence

Base d67809c. Tests-first d64b984; initial implementation945e239; an order-basis regression preceded the correction.

Exact final tested production blob: `3680dd243040a970b95568105151eaf379a24016`.
Exact final tested test blob: `d24b632fdfe396cd9496654d5b7ba56489e346e5`.

Observed: **28 tests passed in 1.68 seconds**, combined line-and-branch coverage **98.34710743801652%**. Ruff check/format, ty, Bandit and Vulture returned0 on these bytes. Exact command/output and prior red evidence are retained in validation.json. Strict basedpyright, three-role reviews and current-head hosted receiving are separate pending gates; no full-suite pass is claimed.

The source-bound synthetic consumer preserves the canonical D3 packet and complete event ledger. Strict complete ordering and one asserted activity per event are required for ordinary activity projection. Empty, tied, ambiguous, inconsistent, nonoccurrence and unknown-activity cases remain explicit unsupported results. Unknown absolute clocks never receive invented point times.

upstream-capability.json and the contract retain the primary Rust4PM interface inspection and unsupported uncertainty boundary. No process runtime, package installation, model, reference process or empirical clinical conformance is qualified. Protected PRs289–291 and their studies are unchanged.
