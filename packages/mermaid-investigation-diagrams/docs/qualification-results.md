# Mermaid implementation and qualification receipt

## Receiving update — 2 December 2026

The earlier open/draft statements below are preserved historical observations.
All fourteen PRs #211–224 were subsequently received through
[PR #211](https://github.com/edithatogo/rcagent/pull/211) at merge
[`b941289b0e9f291f16676f1cae2754565a513f6c`](https://github.com/edithatogo/rcagent/commit/b941289b0e9f291f16676f1cae2754565a513f6c).
The final source `5c8a47f3dd7490549318c7235982cf47eba958fb` passed 471 Node tests
and 84 actual hosted browser cases, after the separate resource repair. See
the [receiving record](../../../conductor/tracks/investigation-representations_20261130/mermaid-receiving-20261201.md)
and [current skill/audit integration](../../../conductor/tracks/investigation-representations_20261130/skill-integration-20261202.md).
These later results do not rewrite the earlier counts or establish canonical
method integration, an upstream release or operational acceptance.

## Preserved implementation qualification snapshot

This receipt records executable diagram code, its individual pull requests and
fresh verification. Earlier [acceptance](acceptance-review.md),
[evidence-integrity](evidence-review.md) and
[recovery](safety-recovery-receipt.txt) records preserve what was known at their
original revisions; the later closures below do not rewrite those observations.

## Delivered implementation

Each extension has parsing, typed semantic validation, a dedicated SVG renderer,
an editable source example and regression tests. The host registers these
definitions through Mermaid 12.4.0's public `registerExternalDiagrams` API.

| Type | Keyword | Implementation PR |
| --- | --- | --- |
| Bowtie | `bowtie-beta` | [#212](https://github.com/edithatogo/rcagent/pull/212) |
| Fault tree | `faulttree-beta` | [#213](https://github.com/edithatogo/rcagent/pull/213) |
| Event tree | `eventtree-beta` | [#214](https://github.com/edithatogo/rcagent/pull/214) |
| Causal loop | `causalloop-beta` | [#215](https://github.com/edithatogo/rcagent/pull/215) |
| Individuals / moving range | `xmrchart-beta` | [#216](https://github.com/edithatogo/rcagent/pull/216) |
| FRAM | `fram-beta` | [#217](https://github.com/edithatogo/rcagent/pull/217) |
| AcciMap | `accimap-beta` | [#218](https://github.com/edithatogo/rcagent/pull/218) |
| STAMP / CAST / STPA structure | `stamp-beta` | [#219](https://github.com/edithatogo/rcagent/pull/219) |
| Domain Storytelling | `domainstorytelling-beta` | [#220](https://github.com/edithatogo/rcagent/pull/220) |
| BPMN collaboration subset | `bpmn-beta` | [#221](https://github.com/edithatogo/rcagent/pull/221) |
| Swiss Cheese | `swisscheese-beta` | [#222](https://github.com/edithatogo/rcagent/pull/222) |
| SEIPS | `seips-beta` | [#223](https://github.com/edithatogo/rcagent/pull/223) |

The stack begins with [foundation #211](https://github.com/edithatogo/rcagent/pull/211)
and ends with [combined CLI and qualification #224](https://github.com/edithatogo/rcagent/pull/224).
Each type PR is based on its predecessor so its implementation remains a focused
diff. The final branch includes all types and subsequent qualification repairs.
All fourteen PRs were verified open and draft. No receiving-branch merge,
upstream Mermaid merge, npm publication or deployment is claimed.

The [native reuse audit](native-reuse-audit.md) maps all 28 catalogue leaves and
AcciMap #139. Seventeen existing Mermaid engines are parse-tested before and
after external registration. These checks establish native parser availability
and registration compatibility; they do not qualify every native renderer in a
browser. Canonical-record integration and the existing portable-template
admission contract remain separate.

## Current source and verification

Implementation commit:
[`3d33fa7262ce2a2d33c3a431a0af9ee91d83124d`](https://github.com/edithatogo/rcagent/commit/3d33fa7262ce2a2d33c3a431a0af9ee91d83124d).
Git tree: `14d7ec9cdaa4863f7ee707e6152ebafde5b6923d`.

Both the local and hosted full suites at these implementation bytes passed **435 tests**, with
**99.06% line, 91.62% branch and 99.79% function coverage** over recursive
`dist/**/*.js`. Enforced floors remain 90%, 85% and 95% respectively. Strict
browser-host TypeScript checking also passed. `npm run render:examples` exercised
all twelve types in both themes through actual Mermaid and recorded 24 source/SVG
hash pairs; jsdom supplies the DOM without mocked geometry.

The final implementation run,
[workflow 46460124457](https://github.com/edithatogo/rcagent/actions/runs/46460124457),
passed both jobs on 30 November 2026 UTC (1 December in Australia/Brisbane):

| Check | Exact result |
| --- | --- |
| Node parser/semantic/renderer job `141993742177` | 435 passed, zero failed; coverage floors and strict browser-host type checking passed. |
| Chromium browser job `141994244435` | 81 passed, zero failed/skipped/flaky; 38.3 seconds. |
| Measured rendering matrix | Twelve examples × two themes × three viewport/presentation settings = 72 complete geometry reports. |
| Remaining browser cases | Registration, keyboard access and long hostile literal text, each in all three settings. |
| Runtime | Node 24.22.3, Mermaid 12.4.0, Playwright 1.65.1, actual Chromium 159.0.8154.6. |

The 72 reports contain zero out-of-canvas text, text-to-text collisions,
relationship-label/node overlaps or contrast failures. All measured text was at
least 14 px; the enforced contrast threshold was 4.5:1. Wide and narrow viewports
were 1440×1000 and 320×900. The third project used a 1280×1000 viewport with
explicit 200% CSS presentation. Geometry came from live `getBBox` and
`getScreenCTM`; no geometry API was mocked. Focus, keyboard scrolling, complete
source/analysis alternatives, literal text and page overflow checks passed.

The [browser manifest](qualification-browser-manifest.json) retains the exact
source/SVG SHA-256 pairs, viewport/presentation, browser version, text counts and
measurement summaries for all 72 renders. Its result counts were checked against
the downloaded Playwright JSON report. The artifact ZIP digest was independently
verified before extraction: artifact `15399231501`, SHA-256
`43ff34d072e30d460e762fcafeb09614f405141e319fd5cbd7235d83f16a9e67`.
The corrected Event Tree's hosted screenshot was also visually inspected: its
branch labels clear the destination boxes and remain readable.

This receipt and its cross-links are a documentation-only follow-up to the
tested implementation commit above. Repository Privacy, Dependency Review and
the full [Quality workflow](https://github.com/edithatogo/rcagent/actions/runs/46460124375)
passed at that commit, including the platform/Python matrix, combined branch
coverage, mutation gate, profile and prose lint. Offline AI security was still
queued at the observation. Foundation #211 also retains the
separate incumbent OpenGrep workflow failure, which produced no job. Its owner
is the existing security lane. No required gate was disabled, and no blanket
green-CI or mergeability claim is made.

## Agent review closure

Three roles reviewed separate implementation and evidence concerns. They are
agent reviewers, not human or clinical reviewers. Authored method components
were reviewed by a different role rather than accepted solely by their author.

| Role | Bounded closure |
| --- | --- |
| `diagram_requirements` | At `02bace4ba2cb5a829a6848515ff15487eaff8ec4`, confirmed all twelve registry entries and wrappers, the Domain Storytelling reverse-actor correction, native reuse and source-level integration corrections. Independently reran 26 focused XmR tests on the final numeric repair. Reviewed the role/contrast test correction against pinned Mermaid and all twelve renderer carrier contracts. |
| `method_oracles` | Confirmed intrinsic ETA/XmR interpretation qualifications, complete marked source/analysis metadata and separate SEIPS viewpoints at `02bace4`. Reproduced finite-extreme and constant-subnormal XmR failures before repairing them. Independently reran 36 Event Tree tests and additional ordinary/unknown-history renders after the spacing repair. |
| `render_qualification` | Reviewed public input/resource bounds, literal text handling, per-instance integration and marked metadata selection. Implemented the browser harness and corrected its role/background expectations. Reproduced Event Tree clipping, repaired its layout and retained the browser assertions. |

Exact final repair blobs:

| File | Git blob |
| --- | --- |
| `src/renderers/xmrchart.ts` | `c1c29bc12e73842c053a30acfb9feb6ff212b752` |
| `test/render-xmrchart.test.mjs` | `19a0848dd188331f291158565b36a2dcba8beb5e` |
| `src/renderers/eventtree.ts` | `9ada95d9ea780d81bbe276a25207ac04f2056241` |
| `test/render-eventtree.test.mjs` | `cdc284a8947d5b397c98459e18c472d3847f91b8` |
| `test/browser/diagrams.spec.mjs` | `9e1be58acbe9d17bbbf13c8c9e6c837a41fa56e5` |

The Event Tree independent check retained all eight example nodes, seven edges,
actual path endpoints, exact raw conditional/path probabilities and complete
source/analysis metadata. Unknown-history outcomes stayed `null`. Minimum label
clearances in the two independently rendered examples were 115 SVG units after
the source and 20 before the destination. These are SVG carrier coordinates;
the hosted run separately measures actual text.

## Failed checks and corrections retained

1. Restored SEIPS tests initially expected one frame and older qualification
   wording. The corrected renderer has two separately labelled work-system
   views. Tests now require both viewpoints and the intrinsic visible statement
   that grouping, comparison and arrows do not establish causal contribution.
2. At `02bace4`, the hosted Node job passed 426 tests, strict host checking and
   coverage. Repository Quality, Privacy and Dependency Review passed. The
   [first browser run](https://github.com/edithatogo/rcagent/actions/runs/46453910321)
   passed nine registration/keyboard/hostile-label cases; 72 example/theme cases
   stopped at the test's incorrect `role="img"` expectation. Mermaid's public
   render step applies `graphics-document document`. The correction retains
   accessible-name checking and adds exact `aria-roledescription` checking.
3. Source review found that contrast sampling mistook a filled BPMN envelope
   icon for a text background. It now samples actual node carriers, label
   backing rectangles, badges and contextual surfaces. The 4.5:1 requirement is
   unchanged. All sampled fills and opacities are recorded. This conservative
   comparison is qualified for the fixed default/dark palettes, whose surface
   and background endpoints bound the translucent blends; it is not a generic
   arbitrary-colour alpha-compositing verifier.
4. Valid XmR observations near `1e308` or opposite `Number.MAX_VALUE` overflowed
   pixel arithmetic. Normalised scaling fixes those reproductions. Independent
   review then found a constant `Number.MIN_VALUE` tick incorrectly rounding to
   zero. Exact constant/end-point handling and normalised interpolation close
   that case. Statistical calculations, raw values and missing-data gaps remain
   unchanged; nearby unequal limit labels use `/`, not an equality assertion.
5. At `5ca7257326690f00898831a488a0eb6cc4d353cc`, hosted Node checks passed 430
   tests. The [second browser run](https://github.com/edithatogo/rcagent/actions/runs/46458442992)
   passed 75 cases and failed six Event Tree configurations. Each measured seven
   branch labels overlapping destination nodes. There were zero out-of-canvas
   text, text-to-text collision or contrast failures across all 72 reports. The
   cause was a 180-unit carrier placed in a 125-unit terminal segment. The final
   renderer reserves the whole carrier plus 20 units of clearance on each side,
   and places skipped-stage labels in the destination gutter. The new regression
   failed before the repair. Browser tolerances and assertions were not relaxed.

The first two browser artifacts remain attached to their workflow runs. The
second artifact is `15397023329`, SHA-256
`fb58875d5f1b4d5171f390a1342f581510b9a6b6ff0f0ff212a2b99a8e430f55`.
Workflow artifact retention is 14 days; sources, lockfile, tests and this receipt
allow the checks to be rerun. The local browser navigation restriction was not
bypassed; all browser execution used the declared hosted job.

## Interpretation and delivery limits

Browser qualification covers the twelve examples in actual Chromium, two
themes, wide/narrow viewports and explicitly labelled 200% CSS presentation. It
does not claim native browser zoom, every browser engine, assistive-technology
user testing or every valid source combination. Long literal markup is checked
separately for non-execution and measured bounds; source and analysis remain
available in the complete reading alternative.

BPMN implements its documented collaboration drawing subset, not full BPMN
execution or XML interchange. STAMP supplies typed control structures rather
than a complete CAST/STPA analysis. Rendering assertions does not independently
verify evidence, causation, barrier effectiveness or real-process stability.
The wider clinical/domain integration leaves remain open under their existing
owners; this receipt accepts no operational or clinical deployment.
