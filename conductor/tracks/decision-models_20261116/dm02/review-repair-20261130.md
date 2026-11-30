# DM02 review repair and receiving reconciliation

Date: 30 November 2026. Issue #207; PR #153.
Previous source head: `83faa9004724b45c31d23c24c9a3ee0fc4226c7e`.
Receiving base: `b2e47f6b9476dd60d6f3aba1feeba53e9cbd00de`.

Five unresolved P2 findings on the previous exact head: diagnostic disclosure
(4737948014), integral JSON number conversion (4737948028), trusted rubric
definition binding (4737948039), calibrated exclusive mass (4737948053),
and empty successful exclusive predictions (4737948069).

Repair candidate: preserve schema bytes, original source-anchor, privacy,
calibration and cache fixes; add safe schema-path diagnostics; use typed
integer normalization after schema validation; bind exact rubric definition
fingerprint and broker trust; enforce calibrated exclusive mass and require
explicit abstention for empty exclusive predictions.

The regression matrix adds 13 parameterized cases with invented synthetic
markers and positive controls. Adapt the original score fixture to use the
actual definition fingerprint and the cache-isolation diagnostic assertion
to the new safe diagnostic. No test or gate is disabled.

An isolated local mechanism probe (Python 3.13.5, installed pytest 9.0.2 and
jsonschema) reproduced five failures, then passed five corrected probes.
That probe is not the complete repository module or locked suite. Direct
GitHub clone is unavailable (DNS); the exact published candidate must run
the existing hosted checks, including the new matrix regressions. No full
local pass or independent final-head review is claimed.

Three-way comparison identified exactly two conflicting paths: this track's
plan and metadata. Preserve accepted Track 17/#207 registration, historical
dispatch/reconciliation and existing coordinator authority; retain DM02
source mapping, review state and blocked shared receiving checkpoint.
All other current master changes are retained, including prior renderer
and dependency/workflow integration. Both parents are preserved; no force
push or shared acceptance gate change. Model execution and activation stay
out of scope; the sole coordinator owns protected serial integration.

Review threads must remain open until corrected-head evidence and reviewer
disposition are available. Revert the bounded repair only if needed; do not
revert the accepted receiving baseline or weaken a safety check.
