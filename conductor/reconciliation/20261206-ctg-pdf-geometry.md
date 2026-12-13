# CTG PDF geometry research continuation — 6 December 2026

Track 12 scientific ownership; Track 13 engineering assurance; Track 14
prospective downstream use. Track 19 native document work and the research
receipt mapping remain separate. Refs [#125](https://github.com/edithatogo/rcagent/issues/125),
[#230](https://github.com/edithatogo/rcagent/pull/230),
[#245](https://github.com/edithatogo/rcagent/pull/245),
[#246](https://github.com/edithatogo/rcagent/pull/246), and
[#247](https://github.com/edithatogo/rcagent/pull/247).

The previous renderer and lineage drafts failed strict typing on the same
eight diagnostics in the inherited module-origin test doubles. The exact
typed correction was received into #246 at `46fb63c80e9501bf873f94e1b8d185469035ca69`, and then
into #247 at `ee116d2b30137c7c1b0f834f28781e17ebbab0bf`. All 71 focused tests passed locally, with
99% renderer, 95% lineage and 98% combined branch-enabled coverage (rounded).
Fresh hosted checks are required; this is not a declaration of integration
readiness. The offline security runner remains unqualified.

The next independent experiment is documented in
[the geometry probe](../../evaluation/results/ctg-pdf-geometry-20261206/README.md).
The observed runtime executed 96 synthetic renders over one authored
four-page PDF. All dimensions and 480 solid-colour landmark visibility/
coordinate checks matched the candidate transform within its one-pixel
edge tolerance. The test suite has 17 passing cases. The compact summary
binds the detailed owner-delivered evidence. Fractional raster dimension
and crop rounding are necessary in the mapping; PDF canvas units are not
physical CTG paper calibration.

This is deliberately a separate evidence-only draft stacked on #247.
The current source allowlist still admits only the two frozen PDF identities
and the existing single-page rendering settings. Do not treat the experiment
as admission of rotated, cropped or multipage sources. Qualify native
dependencies and executable identities, source rights, resource limits,
renderer isolation, actual transform/readback checks, and negative evidence
before promoting a broader typed profile. Do not infer scale anchors,
clinical time, fetal identity, channel meaning, interpretation or model
qualification from page geometry.

Local GitHub DNS, pinned lint/type tools and native pre-push scanner remain
unavailable; the experiment is published through the GitHub connector
only after verifying exact local Git blob identities. No core, lock,
workflow, quality floor, gate, or previous receipt was modified.
Independent review and full hosted checks remain pending. Revert this
dependent commit to remove the experiment without altering the parents.
