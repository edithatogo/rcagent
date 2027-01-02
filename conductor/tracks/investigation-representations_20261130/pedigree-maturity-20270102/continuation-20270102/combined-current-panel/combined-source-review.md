# Independent combined A+B source and evidence review

## Decision and identity

**Accepted for the bounded compatibility and retained-evidence scope below. No material defect was found.** This is an agent engineering review, not overall 1.0, clinical, human-usability or hosted-browser acceptance.

Requested revision: `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a`; tree: `f7ec22f93d22cbc9b58c42571bd19ec988596509`. Before the controls the working checkout had advanced to `1bc0e9d38813d47195f65d1f1b0f7f3d7134e209`. All 25 bound production/schema/type/package/lock/contract files matched the requested revision before and after the controls, and matched qualification source `c1293567f892f92efb4ebe8780d09771c0a41a7f` and E4 source `09289b6bd477a5e9066a30b66e357e6968feb2cf`. Package status was clean at both observations.

Reviewer `/root/runtime_review` authored the PM-T03 browser evidence patch and PM-T01 generated-v2 preparation. Those artifacts are explicitly excluded from independent acceptance here. The reviewer did not author these production fixes, A+B integration, E4 execution or 664-test coverage run. This is unblinded engineering review, not a reader observation.

## Source and API findings

Ten established native modules remain byte-identical to baseline A `7495672192d0c0c5fea158e988b7a18858b330bf`: admission, annotations, detector, glyphs, integration, layout, parser, pedigree, renderer and standalone. Public entry points, declared types and retained consumer checks agree. The internal reduced-import constructor is not a package-root export.

The two analytical models remain distinct. `projectPedigreeAnalysis` uses `autosomal-dag-v1` and explicitly assumes unrelated unobserved parents. `projectPedigreeForKinship2` uses `explicit-diploid-autosomal-v1` and abstains on incomplete represented nuclear parentage. The manual one-parent control accepts under the first and rejects under the second. Both reject founder assumptions conflicting with supplied unresolved consanguinity or parentless MZ sharing; represented common-parent MZ records remain admitted. Selected hypotheses retain source uncertainty and scenario identity; social and unselected assertions remain excluded rather than becoming genetic facts.

The conformance API deliberately selects the B14 source-assertion profile and result shape. The earlier A profile IDs are not aliases of the new profile. Normative documentation confines that change to the unreleased candidate API and retains historical identities, without migrating canonical schema 0.3.0 or the qualified 0.3.2 beta. Diagnostics preserve literal gender, assigned-sex observations, glyph choice and uncertainty even when those assertions conflict. Editing copied diagnostic observations did not mutate the source.

Quantitative import asks clinical admission exactly once with the final canonical document after removing categorical placeholders. Zero, null-for-declared-missing and finite values remain in the quantitative sidecar. Denial returns no admitted result. Documentation correctly scopes the callback to the canonical document: raw input and quantitative/genomic supplements remain subject to separate host policy. SVG metadata preserves the complete source and is not de-identification. Policies/callbacks are not embedded in conversion receipts.

Named reduced profiles use explicit external sex/identity mappings, retain field-specific losses and reconstruct complete source only with the canonical sidecar. Uncertain/social links do not become ordinary genetic slots. Unsupported profiles and specified unsupported genetic contributions abstain. Engine-result acceptance labels itself request/shape/convention consistency and requires separate numerical qualification.

## Actual development controls

Eight manually authored control groups ran in one process, exit 0, eight passes and zero failures. They check public exports; identity/uncertainty and direct SVG source metadata; distinct missing-parent assumptions; selected-scenario preservation; relatedness/MZ constraints; final-only quantitative admission; named interchange/sidecar consistency; and engine-envelope ID ordering. The literal trio matrix was supplied manually; no external engine ran. These consumed development motifs add no independent families or heldout observations. No generated-v2 input, browser, hosted environment, R engine or heavy suite was invoked.

## Retained receipt audit

The coverage TAP records **664 tests passed**, zero failures/cancellations/skips/todos, and aggregate **99.84% line, 96.95% branch, 98.86% function coverage**, exceeding unchanged 90/85/95 thresholds. The 512 MiB log matches its committed copy. The earlier 192 MiB run retains 562 passes and one generated-test heap failure. This review did not rerun either suite or convert the heap failure into a performance pass. Counts are not pooled with historical 477 Node tests or 116 focused contract checks.

E4's **32 bound source files** match both execution and reviewed revisions; all **89 retained artifacts** rehash. The audit recomputed saved CSV-to-rational comparisons for **221 cells across seven existing synthetic development families**, maximum absolute error **0**, tolerance `1e-12`; it checked request echoes, canonical source, additive relationships and **35 inbreeding values**. The recorded **1,189 transmission configurations** reconcile arithmetically. Their enumeration, R engine and installed engine-library bytes were not independently rerun/rehashed. These correlated matrix cells are not independent family or human observations.

The installed-consumer packet retains **nine expected outcomes**, including one intentional overwrite refusal with expected exit 1. Every command log agrees with its manifest. All **59 packed-source hashes** match the reviewed Git revision; tarball SHA-256 is `fecc2110634ade8a4db0c3bf5403a156aae040c07159edac2d091d514499bd09`. This is a retained candidate packet audit, not another installation or a public 0.4.0 release claim.

The first receipt-audit attempt failed because this reviewer looked under `recovered-integration` instead of the actual `current-qualification` log directory. Its original script/error/execution receipt remain in `audit-attempt-1/`. Attempt 2 changed only that lookup path and exited 0. No production or evaluation artifact changed.

## Limits and retained artifacts

Hosted browser, new synthetic holdout, resource/scalability, broader mutation, comparative readers, human clinical assessment, manuscript and overall 1.0 gates remain separate. No complete installed-dependency filesystem attestation or authentication of clinical records is claimed. Exact-head protected workflows remain a receiving requirement.

The source manifest, development-control script/results/execution, receipt-audit script/results/execution and initial failed audit are beside this report. `combined-panel-review.json` gives the bounded machine disposition; `review-manifest.json` binds this packet.
