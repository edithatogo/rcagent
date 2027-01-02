# Current-source PM-T04: completed negative resource study

**The current-source resource qualification failed.** All 110 registered slots completed with expected functional outcomes, but three native mixed-complexity 200-person rendering trials exceeded the unchanged 111,616KiB RSS budget. The unchanged analyser passed evidence-integrity checks. Independent post-execution result review is pending; the earlier prospective and setup reviews are not result acceptance.

## Exact source, freeze and authorization

Study `PM-T04-current-source-applicability-20270102-r1` evaluated exact public source `ef04a29820a27c9ef3d6d9c2db517e1679867b7c`, package tree `223169952cbf0c1fff5f62d469528825bf2d95a6` (package 0.4.0, canonical schema 0.3.0). Its 103-file source manifest is `747d4527da9e998189f80d139ede1d786139f9a486bbd14180fbb189c8b27a81`. The materialized source and 968-file installed Mermaid/core 13.0.0 fingerprint matched before and after the measured run. The peer fingerprint covers those packages, not the entire host or all transitive dependencies.

The configuration was frozen at `2027-01-02T10:38:18.251007+00:00` with SHA-256 `99a5f594394f54949ab6d2c9898ca9a748a06fb3011f770bfc11d6b08adb34b9`. The [public freeze at d4dc473](https://github.com/edithatogo/rcagent/tree/d4dc4731c7f5a8b6ad792dc9607b5fe3cc7f5559/conductor/tracks/investigation-representations_20261130/experiments/pmt04-current-source-ef04-20270102/prospective-primary) contains 21 independently retrieved and byte-verified files. The prospective independent agent review accepted the exact source, unchanged instrument and ordered primary plan. Its accepted reuse of the prior ten-slot pilot concerned instrumentation only; it did not transfer old performance observations to this source.

### Retained premeasurement setup failure

The first outer invocation ran at 10:49:17.108–10:49:17.239 UTC on 2 January 2027. It failed with ENOENT because the outer launcher had not prepared the declared `runs/` parent. The frozen runner uses nonrecursive creation of `primary-1` and stopped at line 266, before aggregate preallocation at line 267 or the first possible child spawn at line 298. There were zero measurement children and zero observations; all 110 registered slots were not run for that failed invocation. Its command, stdout, stderr, preflight, accounting and archive are retained unchanged. No synthetic runner receipt was substituted.

Only the already-declared empty parent directory was created. An independent supplemental review passed 26 read-only checks, accepted the zero-measurement classification and setup-only correction, and required a separate start authorization. Root supplied that authorization at 10:57:45.680856 UTC. The original frozen configuration, source, five instruments, slot order, thresholds and Node flags remained unchanged. The corrected outer launcher used distinct command/preflight/stdout/stderr records and the fresh `runs/primary-1` directory. No selected slot was repeated and no further launch retry occurred.

The first measured execution ran from `2027-01-02T10:59:12.095009+00:00` to `2027-01-02T11:00:49.851077+00:00`. The root agent tree deferred other heavy local work; the scope was coordinated agent activity, not full control of unrelated host processes. The two outer invocation histories must not be collapsed into a fabricated first-attempt success or counted as 220 measured observations.

## Preserved design and measurement

The complete plan was retained from the audited 2cb replication: five synthetic family-complexity strata (wide, deep, multiple unions, first-cousin consanguinity, and mixed reproductive/social/annotation semantics), person counts of 10, 50 and 200, two API paths, and three fresh-process repetitions: 90 renders. Twenty additional slots tested exact/first-over admission limits. All slot identities, order, fixtures, expected diagnostics, endpoint definitions, failure accounting and descriptive analysis were frozen before any current-source measurement. Repetitions are repeated machine measurements of the same fixture, not independent families or human participants.

The canonical endpoint covers public validation, explicit layout and public render, including the latter's internal layout. The native endpoint covers actual `createMermaid()` public `prepare()` and `renderSync()` after host setup and registration, delegating unchanged to Mermaid/core `tableMeasurer`. Native configuration remained default theme, strict security, monospace and 14px. This is DOM-free Node, with no actual browser/system-font measurement. The two timing endpoints differ and are not interchangeable.

The fixed research ceilings remained **29,763ms full pipeline, 111,616KiB process RSS and 30,000ms per-child timeout**. RSS uses Linux `process.resourceUsage().maxRSS`, captured after semantic/geometry checks, source checks and flushed SVG output, before final receipt serialization/persistence and stdout. It includes imports, host setup and postchecks. Auxiliary pipeline-end RSS is cumulative process high-water including imports/setup, not pipeline-only memory or a subtraction-derived estimate. These are inherited prospective research budgets, not service guarantees.

Checks covered exact person/parentage identities, finite geometry and extents, genetic-generation ordering, nonoverlapping person boxes, relationship endpoints and child attachment, rendered people, complete canonical source metadata, unchanged input, the inherited inert-SVG gate and native measurer calls. They establish those automated invariants, not clinical or visual validity.

## Outcomes

| Endpoint | Observed result |
| --- | ---: |
| Registered / launch-intent / confirmed-start / terminated | 110 / 110 / 110 / 110 |
| Functional rendering outcomes | 90 / 90 passed |
| Admission controls | 20 / 20 passed: 10 admitted, 10 rejected |
| Rendering slots meeting all resource gates | 87 / 90 |
| All slots meeting qualification gates | 107 / 110 |
| Observed RSS breaches | 3 |
| Observed full-pipeline time breaches | 0 |
| Timeouts / signals / missing measurements / process failures | 0 / 0 / 0 / 0 |
| Maximum full pipeline | 1449.271229ms (`native-consanguineous-200-1`) |
| Maximum full-process RSS | 132,092KiB (`native-mixed-200-1`) |

All three RSS breaches occurred in the three preplanned native mixed-complexity 200-person repetitions. No timing ceiling was breached. Both runner and analyser returned exit 1 for the negative qualification outcome; their nonzero exits were retained rather than relabelled as successful commands.

| Breaching trial | Full-pipeline ms | Process RSS KiB | Excess above 111,616KiB |
| --- | ---: | ---: | ---: |
| native-mixed-200-1 | 885.436 | 132,092 | 20,476KiB |
| native-mixed-200-2 | 1089.007 | 116,220 | 4,604KiB |
| native-mixed-200-3 | 1000.576 | 116,792 | 5,176KiB |

### All thirty rendering groups

Every row contains three complete observations. Median and range are descriptive; no inferential test, confidence interval, causal repair effect or result pooling was specified.

| Path | Stratum | Persons | Full-pipeline median [min, max] ms | RSS median [min, max] KiB | Qualified / 3 |
| --- | --- | ---: | ---: | ---: | ---: |
| canonical | wide | 10 | 50.819 [39.821, 51.515] | 56,336 [56,132, 57,160] | 3 |
| canonical | wide | 50 | 112.961 [109.625, 183.837] | 70,392 [70,128, 71,488] | 3 |
| canonical | wide | 200 | 573.166 [338.466, 817.176] | 102,420 [102,272, 102,928] | 3 |
| canonical | deep | 10 | 45.045 [26.771, 55.352] | 56,264 [56,008, 56,528] | 3 |
| canonical | deep | 50 | 104.963 [55.994, 141.626] | 65,528 [64,268, 65,832] | 3 |
| canonical | deep | 200 | 311.391 [256.719, 380.179] | 95,336 [94,208, 96,936] | 3 |
| canonical | multiple-unions | 10 | 88.124 [53.346, 94.459] | 56,388 [56,264, 56,904] | 3 |
| canonical | multiple-unions | 50 | 129.839 [103.244, 141.481] | 64,624 [63,996, 65,260] | 3 |
| canonical | multiple-unions | 200 | 522.708 [247.046, 682.468] | 98,088 [97,272, 98,588] | 3 |
| canonical | consanguineous | 10 | 26.876 [23.822, 328.093] | 56,472 [56,392, 56,520] | 3 |
| canonical | consanguineous | 50 | 155.006 [100.711, 159.732] | 64,500 [64,132, 64,556] | 3 |
| canonical | consanguineous | 200 | 430.032 [329.064, 615.912] | 101,340 [101,136, 102,420] | 3 |
| canonical | mixed | 10 | 39.510 [35.974, 160.897] | 56,912 [56,908, 57,156] | 3 |
| canonical | mixed | 50 | 157.996 [84.552, 209.565] | 72,084 [71,308, 72,512] | 3 |
| canonical | mixed | 200 | 534.934 [466.093, 602.317] | 103,504 [102,688, 103,796] | 3 |
| native | wide | 10 | 171.868 [157.819, 226.905] | 74,712 [73,728, 75,052] | 3 |
| native | wide | 50 | 237.349 [229.773, 544.825] | 79,740 [79,248, 80,180] | 3 |
| native | wide | 200 | 1080.069 [980.605, 1222.964] | 110,236 [110,072, 110,848] | 3 |
| native | deep | 10 | 170.421 [165.467, 231.171] | 72,984 [72,900, 73,612] | 3 |
| native | deep | 50 | 225.216 [206.877, 277.342] | 76,536 [76,280, 77,752] | 3 |
| native | deep | 200 | 603.231 [595.108, 629.998] | 106,324 [106,232, 107,252] | 3 |
| native | multiple-unions | 10 | 165.973 [149.021, 231.823] | 73,732 [73,616, 74,204] | 3 |
| native | multiple-unions | 50 | 402.401 [259.100, 511.140] | 77,152 [76,956, 77,184] | 3 |
| native | multiple-unions | 200 | 516.554 [456.386, 1006.167] | 107,528 [106,820, 107,796] | 3 |
| native | consanguineous | 10 | 100.010 [73.636, 449.805] | 73,856 [73,728, 73,932] | 3 |
| native | consanguineous | 50 | 283.514 [222.380, 335.601] | 77,692 [77,256, 77,808] | 3 |
| native | consanguineous | 200 | 1124.040 [831.641, 1449.271] | 107,320 [107,140, 108,752] | 3 |
| native | mixed | 10 | 193.588 [132.736, 453.100] | 75,484 [75,200, 75,876] | 3 |
| native | mixed | 50 | 312.387 [249.870, 385.841] | 86,792 [83,324, 86,976] | 3 |
| native | mixed | 200 | 1000.576 [885.436, 1089.007] | 116,792 [116,220, 132,092] | 0 |

### Boundary outcomes

All exact boundaries were admitted and all first-over-boundary inputs rejected with the frozen expected diagnostics. Actual record/code-unit/encoded-byte/line counts were checked. Boundary slots did not attempt rendering.

| Entry | Exact boundary / first rejected input | Unit | Passed |
| --- | --- | --- | ---: |
| Canonical validation and native prepare, separately | 200 / 201 persons | Records | 4 / 4 |
| Canonical validation and native prepare, separately | 400 / 401 parentages | Records | 4 / 4 |
| Native prepare | 50,000 / 50,001 | UTF-16 code units | 2 / 2 |
| Direct parser | 100,000 / 100,001 | UTF-16 code units | 2 / 2 |
| Standalone source admission | 262,144 / 262,145 | UTF-8 bytes | 2 / 2 |
| Canonical JSON deserialize | 1,048,576 / 1,048,577 | UTF-8 bytes | 2 / 2 |
| Direct parser longest line | 8,192 / 8,193 | UTF-16 code units | 2 / 2 |
| Direct parser source lines | 1,200 / 1,201 | Newline-split lines | 2 / 2 |

Padding isolates admission ceilings rather than modelling megabytes of clinical content. Lower-level guards remained active, and rejected inputs were not rendered.

## Environment, retained studies and limits

Recorded execution used Node `v24.24.0`, V8 `13.6.233.17-node.66` and ICU `78.3` on `Linux 6.18.64` / `x64`, CPU `AMD EPYC 9V74 80-Core Processor`, 9 visible logical CPUs and 10,451,402,752 bytes of reported total memory. The full before/after OS, affinity, process-limit, load, memory and runtime records are retained. Missing cgroup quota telemetry remains unknown. No Node flags were introduced. The Python orchestrator and analyser used the retained 3.12.16 environment.

The earlier original primary survives only as a reported negative cohort after raw data loss: its reported 18 RSS breaches and one missing SIGKILL observation are not independently reverified raw measurements. The subsequent independently audited 2cb replication retains full raw data and 18 observed RSS breaches. The present ef04 cohort is separately frozen and source-bound, with three breaches. Those studies and exploratory repair probes remain distinct; no pooling, substitution, or causal effect estimate is made from their different source/host executions.

Finite synthetic cases and repeated Node processes do not establish human interpretation, clinical validity, hosted browser fonts, production concurrency capacity or a service-level resource guarantee. The measured source includes the reviewed wrapping and marker repairs, but its unchanged resource gate still fails. A later source would require its own prospective qualification decision; these measurements cannot silently transfer to it.

## Evidence and independent-review handoff

The definitive unchanged analysis is `primary-analysis/RESULTS.json`, SHA-256 `67956943320d175065c7153c2346cd217939b06f5f2f731dde825c565e481dda`. Row-level measurements are `primary-analysis/measurements.csv`. The analyser archived and reverified all 753 raw files in `primary-analysis/raw-evidence.zip` (3,872,468 bytes; SHA-256 `f55b6ada56886a34b8437627fc123dcadc275dbbd76892b4abe0de30275ea957`). Those files contain all inputs, SVGs, launch/start/termination receipts, stdout/stderr and the complete aggregate receipt.

The handoff retains the exact source, source/dependency manifests, protocol and addendum, ordered slots, fixture generator, runner, unchanged analyser, prospective review, public freeze/retrieval, original and corrected start authorizations, both outer launchers and command histories, original setup-failure ZIP, supplemental setup review, and resulting raw/analysis files. No frozen artifact or earlier failure was overwritten. The independent saved-result reviewer should reconcile source/freeze/slot/input closure, all outcomes, archive entries and the separate invocation histories before accepting this as completed negative evidence.

**Readiness implication:** this completes the current-source primary measurement and unchanged analysis, with negative resource qualification. Evidence integrity is internally verified; independent post-execution acceptance remains pending. No 1.0, clinical or browser-font qualification is asserted.
