# PM-T04 bounded resource diagnosis and receiving handoff

## Disposition

The reviewed candidate is **9bfe86e85aba85a89299e93fa9a2348aac072964**, based on **4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a** through **f273a99fc6cea2748d33c120981411fd86d1dab9**. It avoids native grapheme iteration for tokens containing only printable ASCII and retains the existing streaming Unicode fallback. The complete base-to-candidate patch is `printable-ascii-streaming-candidate.patch`, SHA-256 `6bee33f35ecd946e8c6bd88288a721d8d926cf82e57447960f061d022b410b15`.

The candidate is **accepted for bounded source correctness pending receiving checks**, not resource-qualified. The independent reviewer was `/root/release_upstream`. Their original RDI-01 finding about an unnecessary non-ASCII array was resolved in 9bfe. The final review is `independent-review/9bfe-panel-review.json`, SHA-256 `ef1990ea102a2c5c6002d210aca870497a662b9169683cfe6344f487703bcb1f`.

The final streaming correction has not been executed by this implementation agent. Root owns tests on the exact combined receiving source, applicable hosted checks and any new prospectively frozen 110-slot resource confirmation. The development observations below remain attached to their actual source revisions. No new cache or Node execution flag was introduced.

## Source and ownership

The implementation worktree is `/tmp/pedigree-resource-diagnosis-3dbb`; the unmodified development baseline is `/tmp/pedigree-evaluation-candidate-4e2`. Both use the existing installed dependency tree. This lane changed only `src/layout.mjs` and added `test/typography-resource-regression.test.mjs`. It did not alter the root-owned renderer, native presentation browser tests or integration tests. No dependencies, schema, limits, metadata, validation, public interface or remote objects were changed.

| Role | Exact revision | Disposition |
| --- | --- | --- |
| Immutable development baseline | `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a` | Four phase observations and a separate text census |
| Reuse one Segmenter | `2370fed355dd2492a90643068eec600a1f9b237a` | Retained negative intervention; not proposed for receiving |
| Printable ASCII path | `f273a99fc6cea2748d33c120981411fd86d1dab9` | Four development observations; one RSS breach; subsequently corrected after review |
| Scalar width temporary replacement | `ca8b3825ba5337eccb1564f39e341f0a7aed8e3f` | Retained follow-up with a continuing RSS breach; excluded from proposed candidate |
| Streaming Unicode correction | `9bfe86e85aba85a89299e93fa9a2348aac072964` | Reviewed receiving candidate; this lane performed no product invocation on it |

`source-revisions.json` records Git commit, tree, package-tree and parent identities. Separate binding files record actual source-file hashes, inputs, instruments and unchanged budgets. Local `refs/evidence/pedigree-resource-*` references retain the experimental commits. Root should receive f273 and 9bfe together, or the equivalent base-to-candidate patch; the two excluded experiments must remain in evidence only.

## Original primary remains a negative result

The completed primary at `2cb726ef8a58882d651c032b64a408ca42aab49c` belongs to `/root/release_upstream`. Its retained directory is `../pmt04-recovery/replication-r1/`. It contains all 110 process receipts: 90 functional render passes and 20 functional boundary passes, with **18 RSS breaches**, no missing process, no signal, no timeout and no time-budget breach. Its maximum RSS was **171,928 KiB**. These results are not re-scored by this diagnosis.

The unchanged comparisons are a **111,616 KiB** whole-process maximum RSS ceiling, **29,763 ms** pipeline ceiling and **30,000 ms** child-process timeout. The primary results file has SHA-256 `21b488894f7bd68b8f5c162dea8a26cd84760b5dd5a55da48cdb7c054e60f169`. Its independent audit is valid negative evidence, not an acceptance of the resource gate. Earlier lost-raw negative evidence also remains a separate programme record; this development pack does not replace it.

The prior primary and 4e2 have the same core rendering modules and lockfile, but their public import closure differs. Full-process numerical results therefore cannot be transferred solely because the core layout file was unchanged. The applicability comparison and original primary archive remain with the primary owner.

## Prospective development scope and observed results

`development-plan-v1.json` declared four slots before execution: native wide 200 people, native mixed 200, canonical mixed 200 and native wide 10. Each was run once per source in a fresh serial process under a receiving-coordinator compute window. The original fixture generator was reused. No source case, assertion, budget or output metadata was removed. The phase probe records memory around imports, native parse/layout/render, source-identity checks, inert-SVG verification and output writing; it delegates the same public pipeline and supplied measurer.

These are instrumented development observations. They are neither an independently sampled study nor a primary qualification run. Each table cell is one process observation; differences cannot establish a statistical effect or eliminate run-to-run variability.

| Development slot | Baseline 4e2 RSS KiB | Segmenter-only 2370 | ASCII f273 | ASCII plus scalar ca8 |
| --- | ---: | ---: | ---: | ---: |
| Native wide 200 | 144,572 | 149,632 | 110,104 | 111,008 |
| Native mixed 200 | 169,936 | 164,180 | **111,928** | **126,660** |
| Canonical mixed 200 | 106,476 | 106,152 | 102,224 | 104,000 |
| Native wide 10 | 81,128 | 81,200 | 72,656 | 70,708 |

The f273 native mixed observation exceeded the unchanged ceiling by **312 KiB**; the ca8 native mixed observation exceeded it by **15,044 KiB**. The segmenter-only intervention did not resolve either 200-person native breach. No failing observation has been omitted or called passing. The scalar follow-up did not establish an additional memory benefit and was excluded.

All 16 regular phase-probe processes terminated normally, passed functional assertions and stayed below the pipeline and process-time ceilings. For all 12 changed-source/baseline pairs, complete SVG bytes, input bytes and measurement-call counts were identical. The independent reviewer separately rehashed and reconciled all four f273 pairs and 47 evidence files. Their audit is `independent-review/f273-independent-review.json`, SHA-256 `b4e17227f4032bfeb05928186f789cf622e754d56499ca4c47230a2bf3b2b685`.

The unchanged whole-SVG SHA-256 values are:

| Slot | SHA-256 |
| --- | --- |
| Native wide 200 | `0f3c90e6b2e4196fa9b8ff965f568e6e71594108c07839a5b10433774db73006` |
| Native mixed 200 | `d55b6d9a1f616ff88644f1585b0584251dad5199571c1dc4cf8201918f064521` |
| Canonical mixed 200 | `98629f74e6ba1bf1b977f206552d09847f9a326359154fa7880ed9ddbc067ec9` |
| Native wide 10 | `64a8c6fb7627976ac410b0832039c7ba60162ec8e9ad1f47e7cfc87932a5f834` |

`development-results-index.json` provides the machine-readable observation index. Every attempt directory preserves stdout, stderr, process receipt, input JSON, input source, SVG and phase observation. Command manifests are retained in the corresponding attempt directory or `third-window-process-receipts.json`.

## Diagnosis and limits of causal attribution

In the 4e2 native wide-200 observation, process high-water RSS rose from **70,716 KiB** at layout start to **137,544 KiB** at layout end, while used JavaScript heap rose from approximately **20,344 to 28,901 KiB**. The native mixed-200 observation also had its largest early rise during layout. Later identity and inert-output checks contribute additional memory and remain part of the measurement. This localises a useful development target; it does not allocate all RSS growth to a particular library or prove a leak.

The production loop invoked ICU grapheme segmentation for every token, including tokens consisting entirely of U+0020–U+007E. Every character in that narrow domain forms one grapheme, so direct string iteration can avoid that work without changing the existing sequence of prefix and individual-grapheme measurements. Non-ASCII, combining marks, emoji, controls and DEL retain the original Segmenter path. CR/CRLF and tab normalization remain unchanged. No whole-word shortcut, monotonic-width assumption, measurement cache or altered rejection was introduced.

The native wide-200 case made **720,940 width calls**; native mixed-200 made **634,956**. A separate census at 4e2 found **127,613 unique measured strings** totalling **6,519,410 UTF-16 code units**, and confirmed that the context used the supplied measurer object. That census deliberately retained strings in a Set. Its **189,572 KiB** RSS is therefore not comparable to the normal development observations or to a qualification run. It illustrates why an unbounded prefix cache is unsuitable; it does not show that the host already retains such a cache.

Read-only inspection of the pinned Node table measurer found caches for font-face/family resolution and the last metrics object, not an arbitrary-text cache. The family-stack cache clears at 256 entries. The installed source hashes are retained in `dependency-inspection-binding.json`.

## Regression evidence

Four semantic controls were added before the ASCII intervention and passed on the original implementation. They preserve literal spaces and CRLF/tab normalization; Unicode grapheme clusters and controls; a deliberately nonmonotone width callback; and negative, NaN, infinite and oversized width rejection. Their baseline pass is a compatibility control, not a fabricated failing functional test. The actual initial red result was the retained resource-budget failure.

The new controls and ten existing layout tests passed **14/14** at f273. They also passed **14/14** at ca8, and `npm run check:implementation` passed at ca8 with the existing strict settings. Those type-check results apply to ca8; this report does not silently transfer them to 9bfe. Root will run the required checks and full Node suite on the combined receiving revision, then the applicable hosted workflows.

## Why no glyph cache was added

The pinned [Measurer interface](https://github.com/mermaid-js/mermaid/blob/mermaid@13.0.0/packages/core/src/text/measurer.ts) documents width units, metrics and identity, but does not explicitly state a same-key stability or callback side-effect law. [R-ARCH-6](https://github.com/mermaid-js/mermaid/blob/mermaid@13.0.0/v13/docs/REQUIREMENTS.md) requires repeat-render byte identity, and R-PLUG-2 describes pure plugins. These support deterministic rendering as an architectural objective; they do not unambiguously define every accepted custom width callback's behavior within one synchronous call.

The built-in fixed-table width function is deterministic for fixed arguments and tables. Core also memoizes repeated short strings within a label. However, [the native measurer selection and canvas implementation](https://github.com/mermaid-js/mermaid/blob/mermaid@13.0.0/packages/mermaid-base/src/measurer.ts) passes custom measurers through and deliberately changes caching when fonts are unavailable or change. [The design specification, section 5.1](https://github.com/mermaid-js/mermaid/blob/mermaid@13.0.0/v13/docs/DESIGN.md), describes that behavior. Neither a measurer id nor a monotone-width marker alone establishes stability. This investigation did not establish a sufficiently explicit generic contract to change repeated measurement or late-invalid-value behavior, so no cache was implemented.

`measurer-contract-sources.json` retains exact pinned source URLs and Git blob identifiers, the initial failed root-level DESIGN.md lookup, the successful documented path, the observations and the decision. A possible future narrow contract would explicitly guarantee stability for one immutable font/style environment or offer a robust opt-in capability. Its tests would need to cover bounded key cardinality, regular/bold separation, zero and invalid values, nonmonotone prefix widths, unchanged Unicode/control behavior, state reset between layouts and the unchanged path for ineligible custom callbacks. It would cache only bounded glyph keys, never full prefixes. This is a future option, not part of the receiving patch.

## Future execution-profile option

An explicitly bounded Node heap execution profile could be studied later as a separate deployment experiment. No value or flag has been selected, changed or executed here. Any such study must freeze the exact runtime and flags, full case set, functional endpoints, unchanged process timeout and original RSS/pipeline ceilings before execution, retaining OOMs and all failures. A JavaScript heap limit does not itself cap whole-process RSS. Results for a special execution profile cannot erase, re-score or silently replace the original default-runtime failures.

## Receiving action and stop point

The non-ASCII streaming review finding is resolved and its successful review retained. This lane has stopped product execution. Root should integrate the two accepted commits, bind the complete combined source, execute its required layout/Unicode/type/full-Node and hosted gates, and independently freeze any new current-source 110-slot confirmation. The beta's release or 1.0 readiness must not infer a resource pass from these development observations. The negative primary, both excluded interventions and the census remain part of the scientific record.
