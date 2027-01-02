# PM-T04 controlled replication: completed negative resource study

**Resource qualification failed.** All 110 planned slots completed with expected functional outcomes, but 18 of 90 rendered trials exceeded the unchanged peak-RSS budget. Evidence integrity passed, and the independent agent panel accepted the completed negative study. No threshold was relaxed and no failed slot was repeated or excluded.

## Source, prospective freeze and execution

The study `PM-T04-controlled-replication-20270102-r1` evaluated exact source `2cb726ef8a58882d651c032b64a408ca42aab49c` (package 0.4.0, canonical schema 0.3.0). Its 92-file source manifest is `29dad0e937f3c0b85ddf6059be369d404e97a93b8c885046abcecf4486eb60f1`. Both source and the 968-file installed Mermaid/core 13.0.0 fingerprint matched before and after execution. The dependency fingerprint covers those two installed packages; it is not an inventory of every transitive package or the entire host.

The reviewed primary configuration was frozen at `2027-01-02T09:39:09.431918+00:00` with SHA-256 `00f834e39dd354a729c9882e3854512d9b152b97befce8dd57b6b8428c4c75a6`. All 21 prospective files were published at [remote freeze commit cdad1f6](https://github.com/edithatogo/rcagent/tree/cdad1f6be5a7052132d4ce1616513724c961ca51/conductor/tracks/investigation-representations_20261130/experiments/pmt04-controlled-replication-20270102-r1/prospective-primary) and independently retrieved before measurement. The receiving integrator then provided a recorded exclusive pedigree heavy-compute window. Execution ran from `2027-01-02T09:47:07.144682+00:00` to `2027-01-02T09:48:54.149339+00:00`. Coordination does not establish complete host isolation.

The frozen protocol retains its draft title and original pre-approval status text as historical bytes. The later accepted phase-specific panel, frozen configuration, remote retrieval and execution-window receipts establish actual authorization. The protocol was not silently edited after freezing.

## Design and measurement

The factorial render plan comprised five synthetic strata (wide sibships, deep chains, multiple unions, first-cousin consanguinity, and mixed reproductive/social/annotation complexity), three person counts (10, 50, 200), two API paths and three fresh-process repetitions: 90 trials. The predetermined order used the frozen seed-20270102 shuffle. Repetitions are repeated machine measurements of the same fixture, not independent families or human observations. A separately reviewed ten-slot development pilot completed before the primary; it was not used to choose new budgets or omit strata.

Canonical timing covers public validation, explicit layout and public render, including render's internal layout. Native timing covers actual `createMermaid()` public `prepare()` and `renderSync()` after host setup and registration, using unchanged delegation to Mermaid/core `tableMeasurer`. The native configuration is monospace, 14px, default theme and strict security. This is DOM-free Node execution, not a browser or actual installed-font measurement; the two path timings have different endpoints.

Both paths retained research ceilings of **29,763ms full pipeline, 111,616KiB peak child RSS, and 30,000ms process timeout**. These are the prospectively inherited research budgets, not service guarantees. Imports, fixture creation, host setup and input writes precede timing; semantic/geometry checks and output persistence follow it. Full-process RSS is Linux `process.resourceUsage().maxRSS`, captured after assertions and flushed SVG output but before final receipt serialization/persistence and stdout. It includes imports, setup and postchecks. The auxiliary `pipelinePeakRssKiB` is cumulative process high-water at pipeline completion, including setup; it is not a pipeline-only peak or a subtraction-based estimate.

Automated checks covered exact person/parentage identities, finite extents/coordinates, genetic generation ordering, nonoverlapping person boxes, source edge identity/endpoints, child attachment, rendered people and canonical metadata, unchanged input, the inherited inert-SVG gate, and native measurer calls. These establish the checked invariants, not visual or clinical validity.

## Outcomes

| Endpoint | Observed result |
| --- | ---: |
| Planned / launch-intent / confirmed-start / terminated | 110 / 110 / 110 / 110 |
| Functional render outcomes | 90 / 90 passed |
| Admission boundaries | 20 / 20 passed: 10 admitted, 10 rejected |
| Render slots meeting all resource ceilings | 72 / 90 |
| All slots meeting their qualification gates | 92 / 110 |
| Observed RSS breaches | 18 |
| Observed full-pipeline time breaches | 0 |
| Timeouts / signals / missing metrics / functional failures | 0 / 0 / 0 / 0 |
| Maximum full pipeline | 2635.214293ms (`native-wide-200-1`) |
| Maximum full-process RSS | 171,928KiB (`native-mixed-200-1`) |

All 15 native 200-person trials exceeded the RSS limit, as did one native mixed 50-person trial and two canonical mixed 200-person trials. The repeated native breaches are therefore not confined to one family topology. All 16 native breaches were already above the budget at the cumulative pipeline-end reading. The two canonical breaches crossed the budget after that endpoint. These retained observations locate when the high-water was first observed; they do not attribute a cause. Phase-level diagnosis and any repair require separately labelled development work.

### All planned rendering groups

Each row contains three complete observations. Medians and ranges are descriptive, with no inferential test or confidence interval. Time is full-pipeline milliseconds; RSS is full-process KiB.

| Path | Stratum | Persons | Time median [min, max] ms | RSS median [min, max] KiB | Qualified / 3 |
| --- | --- | ---: | ---: | ---: | ---: |
| canonical | wide | 10 | 53.638 [29.767, 60.263] | 56,264 [56,136, 56,520] | 3 |
| canonical | wide | 50 | 183.835 [80.850, 555.304] | 69,872 [69,308, 70,484] | 3 |
| canonical | wide | 200 | 561.837 [481.003, 583.518] | 102,240 [101,756, 102,752] | 3 |
| canonical | deep | 10 | 28.135 [23.650, 59.097] | 55,748 [55,368, 56,220] | 3 |
| canonical | deep | 50 | 124.483 [79.588, 191.869] | 63,972 [63,172, 65,044] | 3 |
| canonical | deep | 200 | 192.775 [161.502, 258.446] | 96,272 [89,592, 97,436] | 3 |
| canonical | multiple-unions | 10 | 56.326 [32.876, 96.068] | 56,260 [56,136, 56,392] | 3 |
| canonical | multiple-unions | 50 | 153.710 [152.846, 261.221] | 64,956 [64,544, 66,232] | 3 |
| canonical | multiple-unions | 200 | 464.926 [412.273, 1296.749] | 96,920 [95,808, 99,660] | 3 |
| canonical | consanguineous | 10 | 45.501 [45.027, 65.909] | 56,264 [56,008, 56,392] | 3 |
| canonical | consanguineous | 50 | 137.829 [68.211, 391.929] | 63,716 [63,400, 65,320] | 3 |
| canonical | consanguineous | 200 | 518.532 [399.182, 1476.480] | 101,564 [100,780, 102,484] | 3 |
| canonical | mixed | 10 | 70.905 [41.133, 86.101] | 56,844 [56,392, 57,192] | 3 |
| canonical | mixed | 50 | 172.893 [119.366, 264.488] | 71,744 [71,708, 72,168] | 3 |
| canonical | mixed | 200 | 512.106 [456.594, 1111.019] | 115,032 [101,828, 115,352] | 1 |
| native | wide | 10 | 213.159 [128.843, 225.924] | 82,632 [82,288, 82,720] | 3 |
| native | wide | 50 | 539.277 [337.518, 569.185] | 107,616 [107,528, 107,684] | 3 |
| native | wide | 200 | 2261.274 [1616.502, 2635.214] | 150,468 [149,488, 152,644] | 0 |
| native | deep | 10 | 89.173 [80.621, 698.804] | 79,620 [79,508, 80,996] | 3 |
| native | deep | 50 | 415.663 [294.809, 550.103] | 99,876 [99,312, 100,604] | 3 |
| native | deep | 200 | 824.420 [809.482, 846.807] | 142,184 [141,960, 143,468] | 0 |
| native | multiple-unions | 10 | 160.975 [151.194, 219.325] | 80,436 [80,360, 81,652] | 3 |
| native | multiple-unions | 50 | 318.589 [253.071, 421.233] | 104,272 [104,112, 104,380] | 3 |
| native | multiple-unions | 200 | 1210.000 [1051.881, 1233.002] | 151,140 [151,132, 153,672] | 0 |
| native | consanguineous | 10 | 105.054 [94.014, 181.606] | 81,568 [81,368, 81,788] | 3 |
| native | consanguineous | 50 | 408.219 [354.717, 521.700] | 106,640 [106,444, 106,904] | 3 |
| native | consanguineous | 200 | 1695.154 [1267.719, 1699.429] | 148,300 [146,612, 149,132] | 0 |
| native | mixed | 10 | 298.609 [164.097, 322.463] | 84,356 [84,244, 84,828] | 3 |
| native | mixed | 50 | 533.983 [510.799, 809.673] | 110,968 [106,324, 118,200] | 2 |
| native | mixed | 200 | 1545.187 [1455.428, 1791.057] | 158,124 [154,640, 171,928] | 0 |

### Admission and encoded-size boundaries

Every exact boundary was admitted and its first over-boundary input rejected with the frozen expected diagnostic. The runner checked the actual record/code-unit/byte/line count. No boundary slot attempted rendering.

| Entry point | Exact boundary / first rejected input | Unit | Result |
| --- | --- | --- | --- |
| Canonical validation and native prepare, separately | 200 / 201 persons | Records | 4 / 4 passed |
| Canonical validation and native prepare, separately | 400 / 401 parentages | Records | 4 / 4 passed |
| Native prepare | 50,000 / 50,001 | UTF-16 code units | 2 / 2 passed |
| Direct parser | 100,000 / 100,001 | UTF-16 code units | 2 / 2 passed |
| Standalone admission | 262,144 / 262,145 | UTF-8 bytes | 2 / 2 passed |
| Canonical JSON deserialize | 1,048,576 / 1,048,577 | UTF-8 bytes | 2 / 2 passed |
| Direct parser longest line | 8,192 / 8,193 | UTF-16 code units | 2 / 2 passed |
| Direct parser source lines | 1,200 / 1,201 | Newline-split lines | 2 / 2 passed |

Comment/whitespace padding isolates the admission ceilings; non-ASCII padding distinguishes UTF-8 bytes from UTF-16 units. These inputs do not represent megabytes of clinical content. Inherited lower-level guards remained active.

## Environment and evidence limits

The recorded host was Debian GNU/Linux 13.7, Linux 6.18.64, x64, AMD EPYC 9V74, nine visible logical CPUs with affinity 0–8, and 10,451,402,752 bytes of reported total memory. Node was 24.24.0, V8 13.6.233.17-node.66, ICU 78.3; the Python orchestrator was 3.12.16. CPU/memory cgroup quota files were unavailable and remain unknown. The complete before/after environment and process limits are retained. These observations do not establish host-to-host reproducibility, browser performance, concurrency capacity or service-level guarantees.

The original primary's raw files and complete local freeze were lost when the executor cleared `/tmp`. Its retained report describes 110 attempts, 89 complete measured renders, 20 passing boundaries, 18 observed RSS breaches and one SIGKILL with missing measurement. Those figures remain reported observations only. The new controlled replication has its own prospective freeze, source extraction, instrument, complete raw data and analysis; it is not reconstruction or replacement of the lost raw cohort. The results are not pooled. Initial storage/executor failures, rejected review packets, the analyser-only contradictory-success control and corrected reviewer implementation attempts remain retained.

The exact rendering/layout/parser/integration modules matched candidate `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a`, but the candidate's public-root import graph changed from 16 files / 224,541 bytes to 18 files / 262,329 bytes. Full-process memory and timing therefore cannot be transferred as current-source qualification. The separately prepared current-source cohort is a draft only and requires repinning to the final candidate, independent scope review, a prospective remote freeze and a new authorized execution window. No candidate-cohort measurements were performed by this report.

## Audit and reproducibility

The independent post-execution panel rehashed 92 source files, 968 peer files, all 21 remote frozen Git objects, all 753 raw files and every raw ZIP entry; reconciled all 110 process lifecycles, 90 SVG source/person/relation/extent records, 20 boundary counts/diagnostics and 30 group summaries; and accepted the result as a completed negative study. The panel made no new product invocations. Its acceptance confirms evidence integrity, not qualification success.

The definitive analysis is `primary-analysis/RESULTS.json` (SHA-256 `21b488894f7bd68b8f5c162dea8a26cd84760b5dd5a55da48cdb7c054e60f169`); row-level measurements are in `primary-analysis/measurements.csv`. The 753-file raw archive is `primary-analysis/raw-evidence.zip` (3,871,382 bytes; SHA-256 `0329f92d5ced2005c5a8e51966d7e249e987551adfdc3e888e878dc017b1f0b1`), with `raw-file-manifest.json`. Both the execution runner and analyser returned exit 1 because the resource study failed; this is expected negative-result behavior, not an omitted execution error.

Retained reproduction materials include the frozen configuration, protocol, ordered slots, fixture generator, runner, independently deriving analyser, source/dependency manifests, actual phase-specific reviews, remote retrieval receipt, execution-window receipt, command logs and raw evidence. `report_primary.py` only derives this report from those saved files; it does not call the product or change the frozen analysis. A fresh product run would be a new experiment requiring new source/environment bindings and authorization.

**Readiness implication:** PM-T04 is complete as a negative scientific experiment. The unchanged resource qualification gate remains failed. Neither the standalone beta's earlier qualification nor this study establishes a 1.0 resource-readiness pass for the current receiving candidate.
