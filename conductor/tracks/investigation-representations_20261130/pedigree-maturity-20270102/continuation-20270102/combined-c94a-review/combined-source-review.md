# Independent receiving review: combined c94a source

## Disposition

**Accepted as a bounded source and test review, with the qualification gates below remaining open.** No new material implementation defect was found in the six-file package diff from `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a` to `c94a6f3e95cc1ab3d282f4762e10314b04f8f077`. The two production changes match their reviewed repair commits exactly. B's analytical/conformance APIs, canonical schema 0.3.0, all 153 C preparation paths and D's shared records are preserved.

This is an agent engineering review of synthetic-software work. It is not a clinical assessment, a new primary experiment, an independent rerun of the integrator's local qualification, protected integration approval or overall 1.0 acceptance. The reviewer executed no product, consumer, browser or performance commands and made no remote mutations.

The reviewed source is fixed at:

| Identity | Value |
| --- | --- |
| Baseline commit | `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a` |
| Reviewed commit | `c94a6f3e95cc1ab3d282f4762e10314b04f8f077` |
| Reviewed repository tree | `97ae1ff10938f05e29033f6a0226dfe9f4a1effc` |
| Reviewed clinical package tree | `223169952cbf0c1fff5f62d469528825bf2d95a6` |
| Font repair parent | `f7520b103a835b5233a2f0fb689b3d6944276365` |
| Corrected ASCII repair parent | `9bfe86e85aba85a89299e93fa9a2348aac072964` |
| D preservation reference | `a5a25bfcbaf8baeefa067979de33f6b45d623039` |
| Checkout observed during this audit | `e5b8527bb08dd96fa351c1fb0fe2a085cbb68ec8` |

The later checkout contains evidence/readiness additions; its clinical package is identical to c94a. Both observed Git status checks were clean. Exact object identities, inventories and comparisons are in `source-preservation.json`; before/after hashes for 220 read input files are in `input-identities.json` and `input-integrity-closure.json`. All 220 remained unchanged during the audit.

## Scope and preservation

The full baseline-to-target diff has 1,026 paths: 1,012 additions, 14 modifications and no deletions. Within the clinical package there are exactly five modified files and one addition. The other 97 existing package files are unchanged; the target contains 103 tracked package files. No dependency, package manifest, workflow, parser, admission, analytical engine or canonical-schema change is present in this diff.

| Changed package path | Change | SHA-256 at c94a |
| --- | --- | --- |
| `docs/native-context.md` | Documents marker role; reconciles historical typing wording | `70ea21de9e295f77fa838943b09f1e3ac05da898324d95b9982b329b2d8e92c6` |
| `src/layout.mjs` | Printable-ASCII token iteration, with streaming Unicode fallback | `890e7f5bd3e6686914450462414cddf70095cf51f949a65131e1b9f43661afd3` |
| `src/renderer.mjs` | Distinct proband marker text class | `1c23659e21487d415401b249d1c146fa4b2337044b6d07c3a65c3d277bac4ea8` |
| `test/browser/native-presentation.spec.mjs` | Adds explicit marker-role assertions | `32301fda7b327c7e9fd2063dbee8e933900876404f4f966bd1e93debcb2939e1` |
| `test/integration.test.mjs` | Adds two 12/24 px marker regressions | `636fa786ece44b0213acd255784de337185ad879bef19cc6a94e41358cfcd9fe` |
| `test/typography-resource-regression.test.mjs` | Adds four literal wrapping regressions | `8d64345a5d86266dd0360e5e7a066fdb02e89cf06af41a3eb8b895ef183ef1b8` |

The layout and new regression file exactly match 9bfe. The other four files exactly match f752. The reviewed package patch, with four context lines, has SHA-256 `515144525f25e8ccef3ff37d8392581c8bde697458f02324d97a53428af4b1ab`. Source excerpts retain their revision, full-file hash and original line numbers in `source-references.json`.

### B APIs and canonical model

Eighteen critical files were checked against 4e2 by both Git blob and SHA-256. They include the public entry point and declarations, analytical implementations and declarations, conformance implementation and declaration, profiled interchange, parser, validator, admission, canonical schema, contract, package/lock and notation contract. Every comparison passed.

The public entry point still exports 32 named symbols. It retains `projectPedigreeAnalysis`, the strict represented-parentage `projectPedigreeForKinship2` route, engine-request/result functions, profiled interchange/reconstruction and conformance reporting. The general analytical route still declares `autosomal-dag-v1` with unrelated, unobserved missing parents. The kinship2 route still requires zero or exactly two represented nuclear parents and rejects incomplete parentage rather than inventing a parent. These are distinct preserved contracts; they must not be described as one interchangeable numerical model. The conformance profile remains `nsgc-2025corr-source-assertions`.

The canonical contract version remains `0.3.0`; the schema identifier is `urn:rcagent:clinical-pedigree:0.3.0`, with its existing legacy versions retained. Package metadata remains private version `0.4.0`. Coverage floors remain 90/85/95 percent in the identical package command. Core identity anchors include:

| File | Unchanged SHA-256 |
| --- | --- |
| `schema/pedigree.schema.json` | `f74590a903b0f1c392d4a65b617304d1237523f33e8a5573bfb3d6fa70a73eef` |
| `contract.json` | `646803b039228606eb8d60118f5e97c290142f372da9292290e2feb1cace2b92` |
| `index.d.ts` | `11a77578e782548f16fd7a17838d57f3e5820d8649858df10e379f0006d199ff` |
| `package-lock.json` | `25139ea05444889a1e11ea89efa935e33c3b37ac6b9eacbf6be3fdba066c3d01` |
| `qualification/standards-interchange/notation-contract.json` | `12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c` |

This is byte-preservation evidence for those components. It does not retrospectively bind an earlier full-package experiment to changed renderer/layout bytes, nor claim a fresh independent R execution.

### C and D records

All 153 C manifest paths match the recorded Git blob and SHA-256, D's exact bytes, c94a's objects and the working files. The entire `evaluation/pedigree/` Git inventory also equals D and contains exactly those 153 files. This includes the original upstream synthetic fixture bytes and any retained whitespace; no corpus repair or trimming occurred.

D's complete manuscript subtree, nine files, and receiving subtree, 768 files, have identical modes and blob inventories at D and c94a. All five conflict-resolution receipt entries independently match their recorded SHA-256 and blobs. The shared track metadata, plan and maturity README also match D exactly.

Restoration closes the missing-path issue only. The C restoration record explicitly retains `privacyGateResolved: false`; D's record retains five blocking detections and the trusted-producer review gate. No detector, threshold or consumer exception was changed. D's older manuscript is deliberately preserved as a source-specific historical record. Its reconciliation receipt explicitly says newer experiments have not yet been incorporated. The later readiness addendum does not silently turn the old manuscript into a current c94a qualification report.

## Production and test assessment

### Proband marker role

The fixed size is pre-existing. Baseline 4e2 `docs/native-context.md`, lines 33–46, specifies fixed 14 px status/proband marks while ordinary text uses the native font setting. Baseline `renderer.mjs` already uses `marker: true` for `P`; its text helper bypasses body typography for marker text and falls back to `PEDIGREE_FONT_SIZE`, which remains 14. Thus the class repair aligns the DOM role with the existing size contract; it does not introduce a smaller marker to avoid a new test.

The production diff only adds `className: 'pedigree-proband-marker'` to that existing call. Text, marker flag, weight, coordinates, semantic group, person identity, family, ink and supplied metadata are unchanged. Ordinary labels retain `pedigree-label`.

The hosted instrument retains its exact body-size assertion. It additionally enumerates text through the semantic `.pedigree-person .pedigree-proband text` selector, so an incorrect class cannot hide the marker. It checks the declared person, exact `P`, distinct class, 14 px size, requested family and bold weight. Marker ink enters the existing contrast calculation. Existing clipping, overflow, reference, platform-font, scale and contrast checks remain in place. The new Node tests cover 12 and 24 px body text, marker properties, metadata preservation and absence when no proband is supplied.

Saved development logs are internally consistent and match their receipt hashes: two new tests failed before repair; the repaired integration file passed all 15; a separate mutant retaining the correct class but removing `marker: true` failed both tests at the 14 px requirement. Browser syntax checking and case listing are recorded as such, with no browser execution. This supplies a meaningful negative control without converting the old hosted failures into passes.

**Compatibility observation CR94-01:** the shared renderer also serves direct/canonical SVG rendering. The new class therefore changes serialized SVG bytes and potentially host CSS selectors for proband text, even though the canonical JSON contract and intended geometry remain unchanged. Documenting that class is appropriate for the unreleased candidate. Receiving claims should say “canonical schema 0.3.0 unchanged,” and should not say all canonical SVG bytes are unchanged or reuse old SVG digests for the new package.

### ASCII wrapping shortcut

The branch admits the entire token only if every character is U+0020 through U+007E. These characters have individual grapheme boundaries; string iteration supplies the same segment text used by the prior loop. Tokens containing combining marks, ZWJ sequences, astral characters, non-ASCII whitespace, controls or DEL use `Intl.Segmenter` as before. CR/CRLF conversion, tab normalization, tokenization and cross-token behavior precede the branch and are unchanged.

The corrected version streams the Unicode iterator. It does not retain the provisional `Array.from` allocation criticized in the f273 review. Complete-token checks, every candidate-prefix measurement, regular/bold width calls, invalid-width rejection and single-grapheme oversize rejection remain in the original order. There is no width cache, binary search or monotonicity assumption. The four new tests cover literal spacing/normalization, Unicode clusters and controls, a nonmonotone measurer, and malformed/oversized widths. Direct wrapping without native typography is unchanged.

The saved 9bfe patch matches its recorded SHA-256 and the actual baseline-to-9bfe diff. Its reviewed source hashes equal c94a. The provisional development observation of 111,928 KiB against a 111,616 KiB ceiling remains a 312 KiB breach on f273, not a performance qualification of 9bfe or c94a. This source review finds the shortcut's semantics acceptable but makes no quantitative resource-improvement claim.

## Recorded results and receiving claims

The records remain correctly bounded when presented with their source identities:

| Evidence | What the reviewed records support | Boundary retained |
| --- | --- | --- |
| Old 4e2 hosted Node artifact | Earlier independent audit of 664 tests, source/package/render bindings and nine expected consumer outcomes | Does not qualify c94a or make the combined hosted workflow green |
| Old 4e2 hosted browser | Raw JSON independently recounts 225 cases: 189 passed and 36 failed, no skipped/flaky cases; all 36 errors locate the body-font assertion at line 131 | Remains failed; no rescore after class repair |
| Earlier A hosted trace observations | 36 actual trace observations of fixed-size proband text carrying the body class | Those traces belong to `7495672192d0c0c5fea158e988b7a18858b330bf`, run `53274603790`, not the later 4e2 run |
| Generated holdout at 4e2 | 252 passing and six failing endpoints; 18/24 primary slots; 12/12 boundaries; zero of six all-pass families | Original six failures and ineligibility retained after the separate overstrict-coordinate adjudication |
| Controlled resource R1 | Completed negative study at `2cb726ef8a58882d651c032b64a408ca42aab49c`: 110 functional successes, 92 qualified slots, 18 RSS breaches; max 171,928 KiB against 111,616 | Does not measure repaired c94a; no budget relaxation |
| Newly supplied local c94a qualification | Integrator's source-bound summary reports 670/670 tests, 99.84/96.96/98.86 coverage, both strict type checks and nine expected packed-consumer outcomes | Reviewer inspected source identity and summary boundaries; did not rerun commands or independently re-audit the full 50-file qualification archive |

The supplied API closure also resolves the earlier Node audit's execution-ancestry question consistently with the saved artifact: receipt SHA `4fcf3e00315f531007cdf9d125b2b66c74a4fb3d` has recorded parents `4fd1e38c1613031d96b2d9f71171c1e33ab0bed5` and 4e2, with tree `f7ec22f93d22cbc9b58c42571bd19ec988596509`. That tree independently matches local 4e2. The prior artifact records the same execution SHA. This review checked the supplied native-API record against Git and the prior audit; it did not repeat a live API request. The closure's saved in-progress run status is a historical snapshot, not a current workflow-success assertion. A GitHub test-merge object does not establish protected integration. Both original identifiers and the original audit remain unchanged.

The later e5b8527 readiness record correctly retains `1.0_hold`, distinguishes the historical public beta, identifies the local c94a package tree, and leaves repaired-source hosted/resource results pending. The source-only review does not change those decisions.

## Remaining receiving gates

1. Actual hosted checks, including the 225-case browser suite, on the repaired candidate or a proven identical package/workflow source. Preserve the earlier 189/36 results.
2. A prospective, independently reviewed current-source resource confirmation using the unchanged budgets. Preserve R1 and exploratory negatives.
3. A prospective decision about the layout invariant for future qualification; no rescoring or reuse of consumed generated-holdout families as fresh evidence.
4. C's current privacy finding resolution through the recorded trusted-producer process, without changing corpus bytes or bypassing admission.
5. D-owned reconciliation of the newest experiments into the manuscript, supplement and claim map, with source/date boundaries and prior failures retained.
6. The remaining declared programme gates, including the distinct legal/guardian preservation limit, admitted comparator/interpretation work, final programme review and protected integration. None is closed by this scoped code review.

The machine disposition is `review-disposition.json`. `artifacts.json` binds this report, the review script, exact patch, file inventories, source excerpts, recorded-evidence checks and input integrity closure. All writes by this reviewer are confined to the requested new review directory.
