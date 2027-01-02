# PM-T04 ef04 independent postexecution review

## Decision

**Accepted as completed negative evidence. Resource qualification remains failed.** The saved study on exact source `ef04a29820a27c9ef3d6d9c2db517e1679867b7c` completed every registered measured slot, but three render trials exceeded the unchanged RSS ceiling. No material evidence finding remains unresolved. This acceptance is an assessment of evidence integrity and outcome accounting; it grants no new execution authority and no release or 1.0 qualification.

Reviewer `/root/resource_freeze_review` independently audited the retained files, Git objects, raw inputs/outputs and outcomes. A separate light chronology review was performed by `/root/resource_freeze_review/chronology_audit`. The main audit passed all **7,286 checks**, the chronology review passed **26 checks**, and saved-data reproduction passed all **eight comparison checks**. No product API, renderer, browser test, benchmark, install or remote mutation was invoked by this review.

## Retained result

| Endpoint | Independently reconciled result |
| --- | ---: |
| Registered / launched / confirmed / terminated measured slots | 110 / 110 / 110 / 110 |
| Functional render passes | 90/90 |
| Expected boundary outcomes | 20/20: 10 admitted, 10 rejected |
| Render trials meeting both resource ceilings | 87/90 |
| All slots meeting qualification criteria | 107/110 |
| RSS breaches | 3 |
| Pipeline breaches, timeouts, signals and process failures | 0 |
| Missing full-pipeline or RSS measurements | 0 |
| Maximum full-pipeline time | 1,449.271229 ms |
| Maximum captured process RSS | 132,092 KiB |

| Breaching render | RSS, KiB | Excess above 111,616 KiB |
| --- | ---: | ---: |
| native-mixed-200-1 | 132,092 | 20,476 |
| native-mixed-200-2 | 116,220 | 4,604 |
| native-mixed-200-3 | 116,792 | 5,176 |

The limits remain **29,763 ms full pipeline, 111,616 KiB RSS and 30,000 ms child timeout**. A qualification pass required every measured slot to meet its prescribed criteria. The three observed RSS breaches therefore produce a negative result despite complete functional success. Both the original measured runner and original analyser correctly returned exit code 1; that exit was retained as a negative qualification outcome.

## What was independently verified

**Source and freeze.** All 103 package files match their frozen manifest and exact public-source Git blobs. The package tree remains `223169952cbf0c1fff5f62d469528825bf2d95a6`. All 21 published freeze files match their already-fetched Git objects at `d4dc4731c7f5a8b6ad792dc9607b5fe3cc7f5559`, including the actual accepted primary review, protocol, plan, runner, fixtures, analyser, manifests and retained pilot evidence. Git checks used existing local objects with lazy network fetching disabled. The original authenticated remote retrieval remains separately documented before execution.

**Runtime and dependencies.** All 968 declared Mermaid/core peer files rehash correctly. The recorded source and dependency fingerprints agree before and after measurement. The retained host records identify Linux x64, Node v24.24.0 and Mermaid/core 13.0.0, without added Node execution flags. Runtime identity fields agree across the recorded before/after observations. The initial storage reserve exceeded 128 MiB, and the complete run retained more than the 16 MiB final reserve with no storage stop.

**Inputs and lifecycles.** All 110 ordered slot records match the frozen plan and expected diagnostics. Every child has a matching start receipt, parent PID, returned child PID, exact argv, child/parent result copy and ordered lifecycle timestamps. There are 110 distinct measurement child PIDs, with no missing or substituted slot. All 222 saved input artifacts match their corresponding audited R1 fixture bytes; these are input comparisons only, with no pooling or rescoring of R1 resource observations.

**Outputs and outcomes.** All 753 raw files match the raw manifest and every corresponding archived byte. All 90 SVGs were parsed independently to verify complete canonical-source metadata, exact person and parentage inventories, and finite positive view extents. Required frozen runtime geometry checks and native measurer-call receipts are present and passed. All 20 boundary inputs were independently counted in their specified record, UTF-8 byte, UTF-16 code-unit or line units, and their expected admissions/diagnostics reconciled. No boundary SVG was produced. All thirty groups' denominators, qualification counts and five metric summaries were recomputed from saved measurements; the CSV retains all 110 slots in order. The three RSS breaches and both reported maxima were independently recovered.

**Archive closure.** The 3,851,619-byte outer ZIP contains 174 entries, including its 173-file manifest. Every manifest member matches both the archived bytes and its local source. The nested raw ZIP contains all 753 raw files plus the frozen configuration and raw manifest, giving 755 members. The preparer's source/freeze/input closure receipt was checked against the underlying files, rather than accepted as an independent disposition. The audit rehashed 1,901 read evidence files at closure without a mismatch.

## Both outer invocations remain visible

The first outer invocation at 10:49:17 UTC on 2 January 2027 failed with ENOENT because the declared `runs/` parent was absent. It failed before aggregate preallocation or measurement child launch. Its original command, logs, authorization, failure archive and **110 not-run rows** remain unchanged. It is still a failed, unqualified setup invocation with zero observations.

The parent-directory correction was separately recorded. The supplemental review at 10:56:47 UTC preceded a new explicit receiving-lead authorization at 10:57:45 UTC. The corrected wrapper preserved the original frozen configuration and reviewer receipt, bound the supplemental decision and retained failure evidence, checked the new authorization externally, and used distinct corrected command/preflight/log records. The existing output path was still uncreated when the first measured execution began.

The measured outer invocation ran from **10:59:12.095009 to 11:00:49.851077 UTC**. Its raw aggregate spans 10:59:12.429 to 11:00:49.821 UTC; those are different lifecycle capture points, not conflicting times. All child lifecycles are sequential and contained within that invocation. The original saved-data analysis began at 11:01:41.789088 UTC, after measured completion. The corrected launcher patch exactly matches the actual wrapper difference, and all eight archived prospective/setup review copies match their originals.

The original startup failure was not erased or relabelled as a measurement. The later complete run did not replace a failed resource observation. Every measured primary slot remains in the denominator exactly once.

## Saved-data reproduction

The unchanged frozen analyser was invoked once against the retained original configuration and raw directory, writing only to the reviewer's separate `postexecution-reanalysis-1` directory. It returned the expected **exit code 1**, with `studyStatus: failed` and `integrityStatus: passed`.

Every nonmetadata result field matches the original output exactly, including all counts, group summaries, boundary classifications, independently derived per-slot outcomes and integrity checks. The reproduced CSV and raw-file manifest are byte-identical. All 755 ZIP member payloads match the original archive in the same order. Only the analysis timestamp and ZIP filesystem metadata/digest differ. These regenerated analysis artifacts are labelled as reproduction evidence and do not replace the original measurement archive.

## Principal evidence identities

| Evidence | SHA-256 |
| --- | --- |
| Frozen configuration | `99a5f594394f54949ab6d2c9898ca9a748a06fb3011f770bfc11d6b08adb34b9` |
| Original analyser results | `67956943320d175065c7153c2346cd217939b06f5f2f731dde825c565e481dda` |
| Original raw ZIP | `f55b6ada56886a34b8437627fc123dcadc275dbbd76892b4abe0de30275ea957` |
| Complete negative-study ZIP | `e708c7ec943fdfe49fc390f641b218bea5b4919c9db3f7275a9af552c4c44d90` |
| Source/freeze/input closure | `08d39fb47a34701934f2413aaee9a6262a4519facd806da8d432f64b0dc2ce4a` |
| Raw aggregate receipt | `ea8d707934edf371572990ca584a0c3825d33868e3b8ddf4af3b028c4ddad19a` |
| Corrected measured command | `00270f6211862eec64ca40e2c8b203b5830e5d5688cdd1afd1791152790565ea` |
| Original failed command | `3404d5ac4ba0644e6ed6259cfe61279f0062adaa220fd8f99eff674b7eb41f78` |
| Original failure ZIP | `99e57a97583f3fb8dab72ba9314616bf53ca070212706b6cb9c1890d7115d0b3` |

The machine disposition also binds all five exact instrument digests, the original and supplemental reviews, the corrected authorization, and the independent audit/reproduction artifacts.

## Scope and qualifications

The evidence supports a completed negative result for this exact source and recorded environment. It does not establish an optimization effect, a causal comparison with an earlier study, a service guarantee or release readiness. The earlier lost-raw negative report, audited negative 2cb replication and later exploratory development observations remain separate and unpooled.

RSS is the defined child high-water capture after assertions and flushed SVG output, before final receipt serialization/persistence and stdout. The pipeline-end RSS is cumulative high-water including imports/setup. Canonical and native pipelines perform different work. Native execution uses DOM-free Node and the table measurer; no browser-font, clinical, human-reader or population claim follows.

The peer fingerprint covers the two declared packages, not the whole host. Missing cgroup quota telemetry remains unknown, and agent-tree coordination does not establish complete host isolation. Independent SVG inspection verifies the retained source/inventories/extents; other runtime geometry invariants remain supported by exact frozen-checker receipts without a new product run. These are the study's retained scope limits, not unresolved evidence defects.
