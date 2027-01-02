# PM-T04 ef04 prospective independent review

## Decision

**Accepted for prospective primary-phase source and instrument preparation.** This is a real task-specific independent agent engineering review, scoped to one complete 110-slot primary on exact source `ef04a29820a27c9ef3d6d9c2db517e1679867b7c`. No material finding requires an instrument change or an additional source pilot. This review supplies no execution-start authorization and no resource result.

Reviewer: `/root/resource_freeze_review`, independent of the implementation receiving lead and packet author. The accompanying machine receipt accepts `primary` only. All 40 read-only checks passed. No product code, browser test, benchmark, install, new synthetic control or remote mutation ran. ZIP contents were verified in memory; no raw-run or dependency copies were materialized.

## Exact bindings

The source's full Git tree is `e196b7b0c34413168355eac1e2c0a4db60cec6e0`; package tree is `223169952cbf0c1fff5f62d469528825bf2d95a6`. The receiving HEAD `8e6deea025773ba3fa4a6f9af3436498d885e0d9` has the identical full tree. The package tree also equals the supplied locally qualified `c94a6f3e95cc1ab3d282f4762e10314b04f8f077`. I verified the already-fetched Git objects locally; this review did not perform a new remote retrieval.

All 103 package files, totaling 999,116 bytes, exactly match both their manifest and the candidate Git blobs. All 968 files in the two declared Mermaid/core peer packages rehash correctly, and their actual package versions remain 13.0.0. The packet's dependency symlink resolves to that verified directory. This fingerprint does not cover the whole host or all transitive dependencies.

| Bound item | SHA-256 |
| --- | --- |
| Source manifest | `747d4527da9e998189f80d139ede1d786139f9a486bbd14180fbb189c8b27a81` |
| Draft configuration | `c980a831b206640a04366c14c23730d295e27f2c1f59a6aefc3ce80dbd2926f7` |
| Runner | `54feef5409926cb48ce7c6a50a98dc78e8dc0702b1d375f21043a172e078320f` |
| Fixtures | `f8db69d6c08bc8857333680f873d044a26fa8a97ce651b284999710b7a814f74` |
| Analyser | `88d4b976e9d1140d712984b7cf76b52c9b509ab3a48258d7284159daa35bf29c` |
| Protocol addendum | `ce22522a4518fe3796d203f8716377494deff7123a6c6f05de72844cbb417b31` |
| Ordered plan | `26fc021d085fbb88e6727a0fd71ae21479474840af5bda252b9af4d1a4260471` |
| Inherited protocol | `963202b4e9c5c30c3d840a45c2f64e34c9ae92e79a7fae282b43b9bc88d48d22` |
| Dependency manifest | `bea005e60538911d8776fe43c320a54e9129b0331d29915b408bd78a6f829ce0` |
| Prospective packet ZIP | `c5d70582acb99162fbb33eecb76656b9e7f261265d4fa6ec004be307373c360d` |

All 116 packet manifest entries and all 117 prospective ZIP entries reconcile.

## Design, endpoints and failure accounting

The draft configuration and plan contain the exact same 110 ordered slot objects as audited R1, including all expectations and diagnostics: 90 renders and 20 boundary controls. The rendering factorial is complete once for each path, stratum, size and repetition. Fixtures and analyser are byte-identical to R1. The runner differs in exactly three identity assertions: study ID, source revision and source-manifest digest. The plan's other changes are its status and removal of the old ten-slot pilot list; no primary slot changes.

The envelope remains 29,763 ms full pipeline, 111,616 KiB process RSS and 30,000 ms child timeout, with 128 MiB required before primary start and a 16 MiB between-slot reserve. Render budgets apply to all 90 renders; the 20 admission controls retain expected behavior/diagnostic checks and the same process timeout. The two API paths retain their distinct endpoints. Native uses actual public prepare/renderSync calls in DOM-free Node with unchanged table-measurer delegation.

RSS remains the child high-water captured after assertions and flushed SVG output, before final receipt serialization/persistence and stdout. The separate pipeline-end RSS is cumulative high-water including imports/setup. Neither is isolated pipeline memory or a browser-font measurement. This source adds to the public import graph, so earlier timings and RSS cannot qualify it. The printable-ASCII wrapping path and marker-class change have no effectiveness result in this review.

Static inspection confirms durable launch intent before each fresh child, confirmed child start before fixture/import work, parent termination accounting, no discretionary retry, and retained full denominator. A timeout, signal, missing metric, incomplete launch or stopped remainder cannot pass. The unchanged analyser derives results from process evidence, required checks, full-pipeline completion and hashed artifacts; it separates evidence integrity from qualification and exits nonzero for a negative or incomplete result. Storage exhaustion preserves completed observations and leaves registered remainder unrun.

## Existing pilot is sufficient for instrument qualification

The earlier ten-slot pilot and its independent acceptance remain available. The instrument mechanics, fixtures, analyser, lifecycle rules and endpoints are unchanged; the prior independent review also recorded 16 successful synthetic instrument controls. The currently called public exports remain present, and admission, parser, validator, standalone and integration seams are byte-identical to R1. Static review found no demonstrated entry-point incompatibility requiring a new compatibility pilot.

Reusing that pilot is therefore justified for the established instrument only. It supplies no observation of ef04, no claim about 200-person performance and no budget selection. An additional pilot is not a condition of this acceptance; the next authorized product execution is the full registered 110-slot primary. Any later instrument/source/plan change must be reviewed separately before execution.

The retained pilot ZIP verifies all 71 raw files, configuration and manifest: SHA-256 `6d4dc733059027acc58a1fbe043c9bef4978cc1d9692667aa8cdc8e5a5be91e6`. Its saved result digest is `dab8b0120e278e76066dbc2b07debcbc4bacaedc58c1b5c5dd4fe119d7b9098f`. I verified saved bytes without rerunning or rescoring the pilot.

## Mandatory remaining gates

1. Create a distinct timestamped primary configuration binding this actual machine review and its exact digest, all five instrument digests, source/dependency manifests, the full ordered plan and the retained pilot evidence. The currently reviewed draft remains unfrozen and unauthorized, with null review, freeze and authorization fields.
2. Publicly publish the complete prospective freeze and independently retrieve and compare its exact bytes before execution. Retain the actual remote commit, source identity, configuration digest and retrieval time. The prior R1 freeze cannot authorize this study.
3. Obtain and retain the receiving lead's separate, explicit exclusive compute-window start authorization. The inherited runner checks a nonempty integrator message but does **not** read `executionWindowReceiptPath`; the receiving lead must enforce this external gate. Preparation/publication permission is not start permission. Invoke the reviewed `run` orchestrator; `sample` is its internal child entry, not an independently authorized execution route.
4. Recheck available storage at start without lowering either reserve; repeat source/dependency checks through the frozen runner. Earlier preparation free-space figures cannot establish current capacity. Execute one fresh full 110-slot attempt sequentially, retain every outcome, archive and verify raw evidence, then obtain independent result review. No favorable subset, replacement trial or outcome pooling is permitted.

The ordinary `run` preflight checks authorization, accepted scoped review, exact instruments/plan, prospective freeze, matching remote receipt and source/dependencies before its first child launch. Null draft authorization/review rejects; null freeze cannot pass its strict timestamp comparison. These were established by static control-flow inspection; no attempted run was needed.

## Prior negative evidence and scope

Audited R1 remains the completed negative study on `2cb726ef8a58882d651c032b64a408ca42aab49c`, with 110 terminated slots, 90 functional render passes, 20 boundary passes and 18 observed RSS breaches. Its configuration remains `00f834e39dd354a729c9882e3854512d9b152b97befce8dd57b6b8428c4c75a6`, frozen at remote commit `cdad1f6be5a7052132d4ce1616513724c961ca51`. I verified its retained archive in memory: 753 raw files, configuration and manifest; ZIP SHA-256 `0329f92d5ced2005c5a8e51966d7e249e987551adfdc3e888e878dc017b1f0b1`. Saved result SHA-256 remains `21b488894f7bd68b8f5c162dea8a26cd84760b5dd5a55da48cdb7c054e60f169`. No outcome was recalculated or replaced.

That retained R1 archive must be distinguished from the earlier reported negative cohort whose raw data was lost. The unchanged analyser's legacy `oldPrimary` wording refers to that earlier lost-raw cohort, not to the retained R1 archive. The new human report must keep those two studies, this proposed source-specific primary and exploratory repair probes separate.

Acceptance is bounded to the prospective synthetic resource study and recorded environment. It provides no clinical, human-reader, browser-font, population, service-guarantee or causal performance claim, and no final release qualification.
