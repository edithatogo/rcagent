# CM01 lane A — continuation and receiving audit

**Repository:** `edithatogo/rcagent` · **Track:** 18 / `investigation-representations_20261130` · **Tasks:** CM01.7 and dependent CM01.9.  
**Evidence snapshot:** 2 January 2027, Australia/Brisbane. The initial source comparison was recorded at 17:48:10 Brisbane / 07:48:10 UTC. The final PR-head check was at 18:08:29 Brisbane / 08:08:29 UTC; the final package identity comparison was at 18:09:48 Brisbane / 08:09:48 UTC.  
**Disposition:** native implementation and typing have progressed; final receiving, the declaration corrections and full E2 qualification remain open.

## 1. Outcome

The integrator has published the corrected **0.4.0 candidate** on [PR #388](https://github.com/edithatogo/rcagent/pull/388), now at **`2cb726ef8a58882d651c032b64a408ca42aab49c`**. This receives the earlier combined head `6801a37646df01a7be0ed1c3c1bf9652d2d407cc`. That earlier complete Git tree equals local integration commit `9c212b546e4b615f462122a3b1907069e2c39d0d`:

`ad0764936c073984ecda28b96790ff436eff7769`.

The final published package subtree equals the independently reviewed local repair `625464976f2c40cc0e51f2bc79a1b6b613ec85ca`: **`83681ce41313f39387193ec108e93cb41f6f8f50`**. The full repository trees differ because the local integrator also holds additional research evidence. Only the installed-consumer fixture and one documentation line changed between the two published heads; production code and acceptance floors are unchanged. Fresh hosted runs for `2cb726e…` were queued/pending at the final check.

Lane A independently replayed the frozen typing candidate `16e423c892082f43964e65509f39220265e360d6`. Strict implementation typing, public declarations, 23 native/layout tests and 64 contract tests passed. A subsequent complete suite with two file workers passed **523/523**, retaining the original 90/85/95 coverage floors and every existing subprocess timeout. Coverage was **99.82% lines, 97.60% branches and 99.17% functions**. The 89 extracted package files remained byte-identical throughout.

The integrated remote candidate has identical production modules, public declarations, package script and lockfile to that executed typing candidate. Subsequently committed evidence was independently checked: the larger combined suite passed **625/625**, including all 102 amended generated/grammar/native groups, and **all fourteen frozen production faults were killed**. A separate hosted run also passed all **625 tests** and both typing checks, then failed the installed package's obsolete exact-export assertion. The integrator repaired that fixture at **`625464976f2c40cc0e51f2bc79a1b6b613ec85ca`**, and its actual local packed-consumer replay passed all nine expected command outcomes. The failed hosted run and skipped dependent pedigree browser job remain retained. These outcomes are separately bound below; the new browser matrix remains unqualified.

Independent review produced two concrete, unapplied corrective patches: one for the frozen validation-result declarations and one for native browser-host observations. Their red/green probes, applicability checks and remaining limitations are in the companion evidence pack. Shared files and Conductor statuses remain under the receiving integrator's ownership.

The preserved native repair uses the caller's text measurer and font metrics for layout, carries the literal identifier prefix into SVG identities and references, handles native frontmatter/directives while retaining source positions and canonical content, and honours the supported font/palette options with explicit diagnostics for unsupported presentation. The whitespace-preservation correction is included. Seven public-API regression groups fail on the old baseline and pass on the repaired implementation. The earlier native report and its complete evidence archive are included unchanged in this pack.

## 2. Exact commits and publication state

| Object | Exact commit or tree | Observed state |
| --- | --- | --- |
| Programme receiving, PR #386 | `5f4bc0cffb901cb0b666224dc27ca46ec7719128` | Merged to `master`; preserves the prior #383 work |
| Lane A first native repair | `77f21b156fc6b7232b6489885e5bce6cf5c92895` | Preserved historical commit |
| Lane A final native checkpoint | `cbb7205ab7f0e1684ea8086a855a4a0b36425ee0` | Preserved ancestor of the combined PR |
| Equivalent local native checkpoint | `a4a68346ca670efcba000024bd4fa3470b3ae620` | Local worktree preserved; tree `d3ac2438a5be9cae1813ad09e3405ca8f5609ac6` |
| Staged notation/profile branch | `907aad57d39f90c64b8b07ddaf24dc689e210eb2` | Earlier staged candidate; does not contain the native fixes by itself |
| Independently replayed typing candidate | `16e423c892082f43964e65509f39220265e360d6` | Immutable local source; tree `909f6e2859c24d656bbb60f4e5b0fe84af6fe3ba` |
| Integrated production freeze | `5b1849dd56059c9b2ac2d155174824d413445c43` | D's production basis for targeted mutation preparation |
| Initial generated protocol/tests | `d2314ef5e4fe5a422146af4e77ccf58b472c74af` | Original 102-test attempt retained |
| New native browser tests | `e6d6a35023f754fa470c2019f0a893616440c36a` | 42 additional test definitions; browser findings remain |
| Amended generated oracles | `9c212b546e4b615f462122a3b1907069e2c39d0d` | Adds supplied-edge binding and restricted inverse-renaming geometry comparison |
| Combined-suite execution checkout | `e2a02d840ecc3907ac6f3e562a0ceb34902e48d1` | Same package as the amended oracle source; 625-test serial execution |
| Committed generated/mutation results | `e9ee5bfde21e09071956eda31e94df7838fa2c6b` | Complete suite and fourteen-target mutation evidence retained |
| Earlier integrated PR head | `6801a37646df01a7be0ed1c3c1bf9652d2d407cc` | Full tree equals `9c212b5…`; successful runtime/types and failed package check retained |
| Actual hosted PR merge checkout | `cf6b73585ac2d664b62c3625910252ac73bf933e` | Same complete tree as `6801a37…`; package-stage failure retained |
| Installed-consumer repair | `625464976f2c40cc0e51f2bc79a1b6b613ec85ca` | Source-bound local nine-command replay passed; tree `bdf91cb05bfc579823ab8248730e061dac836f4e` |
| Current published PR head | `2cb726ef8a58882d651c032b64a408ca42aab49c` | Draft/open; complete package equals `6254649…`; full tree `d091379d8f91c58ca6d7781c26916c733f547a5e` |
| Historical scalability source | `f8d92e36e86561f60a92813a9a1f56be09c1ee6f` | Earlier 0.3.2 production, before native layout/renderer repair |
| Historical scalability freeze/results | `e86c90f680ebca2c5609c43b84de98ecc8138d66` / `195423dddd6be111f25a9d3b70711147630759e6` | Valid historical exploratory evidence; not current native resource qualification |

The source comparison is retained in `integrated-source-comparison.json`. The isolated package archive is `typed-package-16e423c.tar.gz` (SHA-256 `7e7bff7f61185b2cd1138ca4921ed0ded9be332563d1d84ca56115e8ac4b08f8`). Local commits are not represented as independently published GitHub objects.

## 3. Executed results and failures

These suites overlap and must not be added together as independent observations.

| Source and execution | Result | Scope and retained qualification |
| --- | --- | --- |
| Original native checkpoint, local full suite | 484 passed; coverage 99.78/98.50/98.78 | Previously completed lane-A evidence, unchanged |
| Baseline production plus final native regressions | 0 passed / 7 failed | Discriminating red baseline; retained |
| Original native hosted run `53262827953` | 484 Node tests; 183 Chromium tests passed | Historical source `cbb7205…`; zero browser retries, skips or flaky results |
| Exact `16e423c…`, strict all-production typing | Exit 0, no diagnostics | All 14 `src/*.mjs` modules, strict options unchanged |
| Exact `16e423c…`, public consumer | Exit 0 | Existing public declaration suite; new immutability gap separately exposed |
| Exact `16e423c…`, native/layout replay | 23 passed, no failures/skips | Includes the native integration regressions |
| Exact `16e423c…`, contracts | 64 passed, no failures/skips | Existing contract gate retained |
| Integrator's original complete run on `16e423c…` | 522/523 passed; exit 1 | CLI rejection child returned `null` status under the existing 20-second timeout; retained as failed |
| Integrator's isolated CLI probe | Expected exit 1; explicit admission rejection; about 529 ms | Supports correct isolated rejection, does not erase the failed full run |
| Lane A supplemental complete run, two file workers | **523/523 passed; exit 0** | **99.82/97.60/99.17** coverage; no test, coverage floor or subprocess timeout changed |
| Integrator's combined amended suite, one file worker | **625/625 passed; exit 0** | **99.82/97.61/99.17** coverage; all 17 test files and 102 E2 groups independently accounted for |
| Combined-head hosted run `53267250418`, job `164959444084` | **625/625 runtime tests and both type checks passed; job failed later** | Same **99.82/97.61/99.17** coverage; actual installed-consumer export assertion failed |
| Dependent hosted pedigree browser job `164964441948` | **Skipped** | No new browser execution or pass; failure of its required package job remains a gate |
| Installed-consumer correction, source bound to `6254649…` | **Nine expected command outcomes; passed** | Actual offline pack/install, eighteen exact exports, both new APIs, types, CLIs and synthetic review preparation; 53 source identities match |
| Frozen targeted production mutations | **14/14 killed**, 14 passing baselines and syntax checks | Original targets **12/12**, added oracle controls **2/2**; zero survivors, timeouts, invalids or exclusions |
| E2 original generated attempt 1 | Infrastructure failure | Disk filled while writing subprocess output; no retained pass claimed |
| E2 original generated attempt 2, `d2314ef…` | 102 passed, no failures/skips | 48 generated groups, 48 grammar groups and six native groups; explicitly not final receiving qualification |
| Lane A retained-TAP audit | All 102 planned slots and the log digest match | Read-only verification of the prior execution, not another E2 run |
| TAP accounting adapter controls | Seven passed | Synthetic log fixtures only; missing, duplicate, skipped and truncated outcomes are distinguished |
| Frozen-result declaration probe, original | Exit 2; three unused negative expectations | Proves TypeScript permits three assignments which runtime freezing forbids |
| Same probe with proposed declaration | Exit 0 | Demonstrates the proposed type correction; shared source still unchanged |
| Native-host observation probe | Passed | Node/jsdom reproduction of the root-ARIA blind spot and native/frontmatter helper mismatch; not browser execution |

The controlled full-suite replay took **113.396 seconds** wall time. Its log SHA-256 is `783f26e5f2b9a634398942b65c02af533c2748c5f1b085d5e5848658315dca19`. The original failed full-run log remains bound to SHA-256 `ac695f9fc516803a5776a26b164714ba1e6d241bf6eeb08a271fcec8de55e9a7`.

The later combined suite took **157.336 seconds**. Its log SHA-256 is `e4cb09111cf5cb11f13ac6aac160e36d24c70aff97cc768c6e691782b65f39c0`. It comprises 535 top-level and 90 nested tests, all passed. The audit initially rejected its own incorrect assumption of 625 top-level slots; that audit failure is retained in `integrated-suite-audit-attempt-1.json`. The corrected accounting checks the actual TAP plan, nested totals, all 102 prescribed E2 names and all seventeen committed test-file hashes. This was an audit correction, not a production or study failure.

The supplemental method change was explicit: limit file concurrency to two on the shared host. It did not increase the 20-second child timeout, reduce coverage floors, omit a test, add a retry inside a test, or alter production. It establishes a passing execution under that concurrency setting, not the precise cause of the earlier abnormal child completion.

### Actual packed-artifact failure

The hosted run checked out PR merge `cf6b73585ac2d664b62c3625910252ac73bf933e`, whose complete tree is identical to the earlier integrated head `6801a37646df01a7be0ed1c3c1bf9652d2d407cc`. Artifact **18452994407** was downloaded and verified against its published SHA-256, `1bc24d47a2e9fdb0b9313f3ba7d631e90021f29c66594c16ba8b68067fc62ecc`. All **48 installed tarball files** match that exact source revision.

Packing, offline lock resolution and offline installation all passed. The public-consumer fixture then compared its obsolete sixteen-export list with the actual eighteen exports and failed on the two intended additions: `assessPedigreeConformance` and `projectPedigreeAnalysis`. This is an exact export-contract test mismatch, not an offline cache failure. The wrapper's generic cache advice does not explain this run.

The complete hosted archive, failed command receipt, package manifest and successful runtime log are retained. The hosted runtime log SHA-256 is `f202712b94ca45fa900a1ac2d2475020808a2143a530d0d6f725b6957ec8cea2`. The failure is not removed or reclassified by a later local result.

The integrator's concrete repair is now committed at `625464976f2c40cc0e51f2bc79a1b6b613ec85ca`. It retains exact equality with an eighteen-export list and exercises both new APIs through the installed package: source-preserving conformance, partial notation with geometry not assessed, explicit analytical loss acknowledgement, literal parent/child/role identities, unknown sex, complete retained source and reported losses. Existing direct/lazy registration and rendering checks remain.

The original local attempt also failed on the obsolete export list. The corrected local attempt completed at **08:02:34.805 UTC / 18:02:34.805 Brisbane**, with eight successful exit-0 commands and the expected exit-1 overwrite refusal. No process error, signal or killed process was recorded. All **53 source-manifest entries** match `6254649…`; all **48 installed tarball files** match the artifact inventory. Four installed runtime renders had zero warnings. Installed interpretation preparation produced eight synthetic cases, 26 questions and 16 renders, with no reader observations.

The passing manifest SHA-256 is `93b03f2d026edd5b7b8f05cca69e0eb8f2e7f57a0b1018747d9d2da1d621f0cc`; the actual tarball is 108,828 bytes with SHA-256 `b246d68464d5ba1fa63fc604e34f7607f45b7db1451a339a2b729cf3a1314f93`. Both local attempts and exact fixture/documentation files are retained in `installed-consumer-6254649.zip`, SHA-256 `79fb33164bf994a8832e4d3d0b15181cb1f5efe67e29f7f5018b2771278efba8`. The receipt binds source content, and the commit identity was checked separately; it is not presented as proof that execution began after that commit existed. This closes the inspected local installed-artifact failure. Hosted replay of the receiving head remains separate.

## 4. Public declaration correction

The validator freezes the outer validation result, its diagnostics array and every diagnostic object. The current declaration only makes the array readonly. It therefore permits assigning `result.valid`, replacing `result.diagnostics` and changing an entry's `message`.

The proposed return contract is:

```ts
export interface PedigreeValidation {
  readonly valid: boolean;
  readonly diagnostics: readonly Readonly<PedigreeDiagnostic>[];
}
```

`diagnostic-readonly-proposal-v2.patch` changes that return interface and adds three negative consumer assignments. All three expectations fail against the immutable original declarations with TS2578, and pass against the proposed declaration. The negative expectation directives are confined to the consumer tests; no production error is suppressed.

The v2 patch SHA-256 is `5b534d137a1cc6d1ccfd7f409b09e2c4ab7c34aad2de07d85fb429458c617399`. It passes `git apply --check` against the exact `16e423c` extraction. The narrower v1 patch and its evidence are retained rather than overwritten.

Review found no new production `Any`, `@ts-ignore`, `@ts-nocheck`, weakened strictness, source exclusion or declaration shim in the typed candidate. Its runtime-validated schema-to-type bridges are trusted narrowing boundaries; the existence of such assertions is not evidence of invalid-input acceptance. Consolidating repeated bridges is a maintainability matter, and must preserve diagnostics and admission-call counts.

## 5. Browser-host correction and declared scope

The new `e6d6a35…` browser file preserves the previous 183 test definitions and adds 42: six theme/family/size profiles across two topologies, a co-mounted pair and a print-media case, each in the three existing Chromium projects. **225 is the planned static count, not an executed pass.**

The profiles are specifically default/serif, dark/monospace and base/sans-serif, each at 12 and 24 px. This is not every combination of the three themes and families. The tests use seed 27183; presentation cases use wide and consanguineous families, and the co-mount/print cases use multiple unions.

Four issues were found:

1. The ARIA scans omit the root SVG, where the renderer puts its accessible references. The Node probe confirms that corrupting both root references yields zero errors from the old descendant-only scan and two from the corrected scan.
2. The result named `fonts` records only size. Requested font family and actual platform/fallback fonts are different observations.
3. The native helper successfully renders through Mermaid, then reparses original source through the restricted direct parser. Admitted native frontmatter can consequently fail in the helper after rendering succeeds.
4. Print-media checks measure DOM text and intrinsic SVG bounds. The host has a scrolling, height-limited viewport; those checks do not establish visible print-host output or pagination. CSS zoom also needs an observed scale, rather than an assumed setting.

`browser-receiving-proposal.patch` includes the root in reference scans, requires nonempty root references, checks SVG-local resolution, retains duplicate-ID rejection, records computed family and CSS zoom, uses the native preparation model, and states the precise intrinsic-SVG/DOM print scope. It retains the 4.5 contrast threshold, geometry tolerances, standalone admission policy and checked SVG output.

Its SHA-256 is `d3be78462920ad3ae3af574087673cc0989d7ecb3d5d05c6dcc9d39cf64108cb`. Both proposed files pass `node --check`, and the patch passes applicability checking against its exact `e6d6a35…` base. A separate agent found no concrete new runtime bug in the proposal. **It has not been applied to shared source or executed in a browser by lane A.**

Actual Chromium platform fonts, per-glyph fallback, engine/runtime/font identities and hosted replay remain necessary. Computed CSS generic family is insufficient to establish the actual font used. No claim is made for Firefox, WebKit, native browser zoom, screen-reader usability, physical printing or clinical accessibility certification.

## 6. Generated and metamorphic evidence

The original generator has **six topology families × eight seeds = 48 correlated variants**. Seeds alter labels and declaration order, not topology. The original 102-test attempt's accounting is internally consistent and its retained log hash is correct:

`9a1d38545c02e203e9b7c489ade8d94db6abb88b751a3baef10dbadea597f8ef`.

The baseline expected document is still obtained from the production parser. A shared parser omission or field substitution can therefore survive downstream metadata and round-trip checks. A fully independent expected person/field/typed-edge ledger is still required for complete DSL source-fidelity claims. Useful minimum independent topology counts are:

| Topology | People | Unions | Parentages |
| --- | ---: | ---: | ---: |
| Deep | 16 | 0 | 15 |
| Wide | 16 | 0 | 15 |
| Paired | 16 | 1 | 20 |
| Consanguineous | 16 | 4 | 17 |
| Multiple unions | 16 | 3 | 17 |
| Alternative parentage | 16 | 0 | 16 |

All six explicitly assign six square, five circle and five diamond symbols, proband P14 and consultand P15. Counts alone cannot detect swaps, so the final oracle should bind each identity to its actual expected attributes and relationships.

The `9c212b5…` amendment correctly improves two earlier weaknesses. It binds each layout parentage's parent, child and kind to the corresponding canonical assertion, and compares inverse-renamed analytical/geometry output using same-length, order-preserving IDs. The original weaker attempt and an explicit counterexample remain preserved. This does not establish an independently authored DSL oracle or all visible SVG relationship/shape assertions.

Other limitations remain: the grammar-recovery check compares two parses made after the malformed inputs; renamed/reordered candidates lack independent before/after immutability snapshots; and the ordinary `test/*.test.mjs` glob executes the complete generated corpus. These families are exposed material. Later source-tuned reruns cannot be relabelled fresh unseen holdout runs.

### Feature and split crosswalk

| Required feature or transformation | Current six-family generated increment | Remaining PM-T01 evidence |
| --- | --- | --- |
| Deep/wide structure, paired descent | Present | Independent assertion ledger and declared split |
| Shared ancestors, consanguinity, multiple unions | Present | Independent source-to-visible-edge checks |
| Uncertain parentage | One optional hypothesis pattern | Broader uncertainty/conflict eligibility and source preservation |
| Disconnected components | Absent; all base graphs connected | Independent component-addition metamorphism |
| Multiple births | Absent | Explicit zygosity/subgroup cases and source-linked expectations |
| Adoption, foster/social relationships | Absent; parentages are genetic | Distinct typed cases and unsupported/loss accounting |
| Donation and gestation | Absent | Explicit roles and no inferred genetic edges |
| Selective findings | Absent | Independent present/absent/unknown/not-recorded and partition ordering |
| Birth order | Not supplied | Within-family order preservation; no invented general layoutHints field |
| Unicode and spacing | Seeded literals present | Long-label, grapheme, code-point/code-unit and byte boundaries |
| Count/byte stress | Exactly 16 people per generated family | Below/at/above admitted boundaries with target-gate attribution |
| Family-disjoint development/held-out/stress split | Not established by person count or seed changes | Template-level membership, exposure history and deduplication |
| Minimized failures | No production failure/minimization result established here | Original seed/case, reduction trace and stopping rule when failures occur |

Previously inspected native examples and all family-derived variants remain excluded from future unseen holdout scoring. The original development exclusions have not been relaxed.

## 7. Production mutation execution

The inspected frozen catalogue contains **14 targets**: the twelve original predicates plus two explicit oracle controls. Production basis is `5b1849dd56059c9b2ac2d155174824d413445c43`; oracle basis is `9c212b546e4b615f462122a3b1907069e2c39d0d`. The overlay consists only of the two generated-test files. All 92 package inventory entries, source/replacement hashes, literal occurrence counts and selected-test hashes matched their named revisions in independent static review.

The mutation freeze hash is `e06754f8c6c1b483205a7343fc058d55660c19cdd8964aad32afb5445a39f7f2`; runner hash is `40ab9e9789287df2789cdcb25d8664736e81204aef3e0fcfa04e01dccb75072f`.

The runner requires a passing selected-test baseline, one exact production replacement, valid syntax, normal exit 1 and a relevant selected-test failure before classifying a kill. It retains distinct timeout, invalid/setup, selection, abnormal-exit and survivor states. The ten synthetic TAP classifier controls are runner tests, not production mutants.

The initial read-only preparation audit found no completed result set. That historical observation was superseded when execution evidence was committed at **`e9ee5bfde21e09071956eda31e94df7838fa2c6b`**. Independent verification checked all **92 package inventory entries, 173 artifact-manifest entries, 42 phase receipts, 84 stdout/stderr streams and fourteen retained mutated-source files**, with no mismatches.

| Mutation outcome | Verified count |
| --- | ---: |
| Frozen and observed targets | 14 / 14 |
| Passing unchanged-production baselines | 14 |
| Successful mutant syntax checks | 14 |
| Original protocol target kills | 12 / 12 |
| Added oracle-control kills | 2 / 2 |
| Assertion-error kills | 13 |
| Permitted pedigree domain-error kills | 1 |
| Survivors, timeouts, invalid/unbuildable or unmatched mutations | 0 in each category |
| Setup failures, selected-test skips/cancellations/TODOs | 0 in each category |
| Equivalence exclusions | 0 |

The **raw and adjusted selected-fault results are both 14/14**. Thirteen unique named tests were used. M06 is the permitted domain-error kill: inappropriate non-genetic inclusion reaches an autosomal parental-slot rejection. M13 detects a coherent wrong child (`P01` versus supplied `P02`); M14 detects identity-dependent returned ranks. These are relevant assertion/domain failures, not syntax or import failures.

The freeze preceded execution: 07:41:37.862997 UTC freeze, 07:45:20.541260 environment record and 07:46:23.418290 completion. The longest phase was 6.126437 seconds, below the unchanged 60-second limit. Summary SHA-256 is `20e9c25800021fc5f9f46138f317b046c97058789f29ff66484ca809e66f6680`; the complete committed mutation archive is `mutation-execution-e9ee5bf.tar.gz` (SHA-256 `cfaf555cae0d87baf6b732e321a1b00541001cfb7d5b1fd48d5f9712127e4bbe`).

This establishes sensitivity to fourteen prespecified functional faults, not general mutation coverage. Dedicated statement-coverage instrumentation was not collected; report that as unmeasured rather than a package-wide zero-noncoverage claim. Initial setup failures also need an attempt-level receipt on future runs so disk/dependency/materialisation failures cannot leave planned slots unaccounted. No such setup failure occurred in this completed attempt. A later survivor or uncertain equivalence must remain visible in its original denominator.

## 8. Resource reuse

The historical scalability supplement is internally consistent and worth preserving. Its pilot preceded its freeze, and its measured run followed the freeze. It measured the old 0.3.2 implementation at `f8d92e36…`, through direct canonical validation/layout/rendering APIs.

It contains 30 admitted measurements—wide and deep families at 10, 25, 50, 100 and 200 people, three fresh processes each—and two expected 201-person rejections. All 32 slots, 302 structural checks and 60 exploratory budget checks passed. The archive contains 127 manifest-matching files. The original preflight syntax failure is distinct from a production measurement failure and remains retained.

| Observation | Retained result |
| --- | --- |
| Pilot | One 18-person wide family and one 18-person deep family |
| Frozen exploratory pipeline budget | 29,763 ms |
| Frozen exploratory peak-RSS budget | 111,616 KiB / 109 MiB |
| Per-process timeout | 30,000 ms |
| Measured admitted pipeline range | 37.766805–1,251.848048 ms |
| Measured peak process RSS range | 54,536–95,632 KiB |
| Largest admitted source JSON | 119,867 bytes |
| Recorded runtime | Node v24.24.0, Linux, x64 |

`pipelineMs` includes validation, writing the source JSON, an explicit layout and rendering's own layout. It excludes module import and subsequent structural/output-file checks. `process.resourceUsage().maxRSS` measures peak Node-process RSS on Linux, not heap-only or browser/process-tree memory; the budget is evaluated after completion. There is no warm-up phase. Repetitions are repeated measurements of the same deterministic family, not independent families.

The measured layout and renderer hashes differ from the repaired native source. The supplement has no native text parsing/measurement, browser/font or print path, no source-byte boundary qualification, and no broad annotation/reproductive/social complexity strata. Node/Linux/x64 alone is not a complete CPU/OS/quota/load fingerprint. Thus it is historical exploratory E3/E4 evidence and a useful development input, **not a pass of current PM-T04**. A separately frozen current-source/host run is still needed.

The complete retained raw scalability archive is included as `inputs/resource-raw-scalability-v1.zip`, SHA-256 `c02ef9375f308b9ba0ca0666a6f6cc966048c32d80c531b389e78a6ac7f52c92`.

## 9. Remaining gates and handoff

The notation dependency is now identifiable. The integrated package contains `qualification/notation-profile-v1.json`, profile `rcagent-pedigree-notation-profile` version 1.0.0, with twelve requirements and SHA-256 `65787260d98d24108e673baf18751ebf0e5d10b6d0a6b44c21fb7422d5729b6d`. Its retained lane receipt identifies output `f8d92e36e86561f60a92813a9a1f56be09c1ee6f` and is committed in the integrator's evidence. It is therefore no longer an unknown or missing source input.

A separate lane-B candidate at `f3efe1797727ec829e2d1c70281544ef85fd24af` contains `qualification/standards-interchange/notation-contract.json`, identifier `nsgc-2025corr-source-assertions`, revision 1, SHA-256 `12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c`. These are different contracts and implementations, not interchangeable filenames. Both identities are retained; selecting and receiving the final contract is the integrator's shared-contract responsibility. Lane A has not overwritten either source or silently substituted their qualification results.

| Gate | Required next evidence |
| --- | --- |
| CM01.7 final receiving | Receive the passing combined runtime/type evidence and verified installed-consumer correction, integrate the declaration correction, and observe current-head hosted success |
| CM01.8 dependency | The selected profile is present in the integrated candidate; D must record its final receiving identity and dispose of the alternative lane-B candidate without losing its source work |
| PM-T01 | Independent source oracle; documented family split/exposure; missing feature/stress strata; complete attempt and minimization accounting |
| PM-T02 | Receive the verified fourteen-target results with their bounded scope and explicitly unmeasured statement coverage; preserve all future outcomes and denominators |
| PM-T03 | Receive browser corrections; actual engine/platform-font/fallback/scale receipts; current-head browser results; preserve precise print/accessibility limits |
| PM-T04 | Pilot/freeze/measurement on the qualified current native source and declared complexity/host strata |
| Protected integration | Reconcile the latest source and required checks; sole integrator performs receiving/merge |
| Release/publication | Remain separate from code/test acceptance; PR #390 concerns the frozen 0.3.2 release, and one eventual E1–E5 manuscript remains the programme scope |

The initial snapshot recorded combined-head Mermaid run **`53267250418`** as queued. The later live check found its clinical job **failed at the installed package assertion**, with runtime/coverage/types successful, and its dependent pedigree browser job **skipped**. The separate Mermaid parser/renderer job passed; the other Mermaid browser job was still queued. Quality run **`53267250399`** still had pending jobs. Privacy and dependency checks passed; guarded cognitive workflows skipped. A skip, neutral result or pending result is not an acceptance pass. Both `live-github-snapshot.json` and `live-github-snapshot-2.json` are retained, with the actual artifact audit in `hosted-node-audit.json`.

The final publication refresh found the repair on PR head **`2cb726ef8a58882d651c032b64a408ca42aab49c`**, with fresh Mermaid run **`53270004160`** queued and Quality run **`53270004211`** pending. Its entire package subtree matches the source of the passing local installed-consumer evidence. The PR remains draft/open and unmerged. `live-github-snapshot-3.json` and `published-package-reconciliation-2cb726e.json` retain this final state; no successful run is transferred from an older head.

The exact corrective handoffs were sent to the integrator in [PR #388](https://github.com/edithatogo/rcagent/pull/388), including [E2/resource findings](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8301838367), [type correction](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8301916167), [browser proposal](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8301976306), [passing full replay plus v2 declaration correction](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8302036646), [current hosted failure diagnosis plus verified mutation completion](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8302312750) and [verified installed-consumer repair](https://github.com/edithatogo/rcagent/pull/388#issuecomment-8302415612).

All work uses synthetic data and software/agent review. No humans were recruited, no new ethics application or paid provider was introduced, and no clinical validation, deployment, journal submission or separate paper was claimed. Review agents are not independent human raters; correlated model/developer exposure remains a limitation.

## 10. Preservation and rerun instructions

Historical native evidence and its prior Library files remain unchanged. The disposable baseline worktree was removed only after verifying its two overlaid tests matched the preserved native commit and its evidence archive existed. Its exact baseline commit, test hashes and disk-write failure are recorded in `baseline-worktree-cleanup.json`; no historical source or evidence was deleted.

The evidence ZIP contains the immutable typed and integrated packages, read-only accounting adapter, all new command receipts, type and native observation probes, both versions of the declaration proposal, the browser proposal/base files, source comparisons, copied prior failure/success receipts, the actual failed hosted package artifact, both local installed-consumer attempts and repair, the complete mutation execution archive and historical raw resource archive. The earlier native report and complete evidence ZIP are included unchanged under `historical/`. `file-manifest.json` binds included file bytes. Dependency symlinks and installed `node_modules` are intentionally excluded.

To rerun the accounting adapter, supply the exact repository commit and retained attempt directory:

```sh
python audit_retained_e2.py --self-test
python audit_retained_e2.py --repo /path/to/rcagent \
  --revision d2314ef5e4fe5a422146af4e77ccf58b472c74af \
  --attempt /path/to/experiments/e2/attempt-2
```

It reads the pinned protocol, checks the retained log SHA-256 and accounts for every planned top-level test slot. It never executes production or generated families, and it cannot grant CM01.9 acceptance. The exact native/type/full-suite replay commands are in their individual JSON receipts. Use the pinned lockfile/runtime and preserve failed attempts when repeating qualification.
