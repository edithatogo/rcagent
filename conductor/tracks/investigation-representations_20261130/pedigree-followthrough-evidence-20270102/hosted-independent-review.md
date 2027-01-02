# Independent hosted pedigree qualification review

**2 January 2027, Australia/Brisbane. Result: the two pedigree qualification jobs are supported by their raw hosted evidence, with no unexpected outcome found.** This review independently inspected downloaded artifacts and GitHub run/job/commit metadata. It made no repository changes or GitHub mutations and did not access the gated Mermaid #8839 issue.

## Run and tested identity

- PR: [edithatogo/rcagent #381](https://github.com/edithatogo/rcagent/pull/381).
- Workflow run: [53237886102](https://github.com/edithatogo/rcagent/actions/runs/53237886102), pull-request event, attempt **1**.
- Submitted head: `b2a87ed0bdef04946e628f3ee861655715377aa8`.
- Hosted checkout: `c4c6306bba32487fc89fe34364c04b588c01d51d`.
- Both commits have the exact tree **`99760ae6de77f47fea747ed161bd212740c721d5`**, independently verified through the GitHub commit API. The hosted checkout has the submitted head and baseline `a3a3da25ccfc9b2c3b10b8c3e7d925d1856e795a` as parents.
- Node job **164866061623**, “Clinical pedigree native v13 contracts and rendering”: completed successfully, all steps successful.
- Browser job **164866165279**, “Hosted pedigree Mermaid 13 browser qualification”: completed successfully, all steps successful.

The latest full-run metadata read during this review was still `in_progress`. This report verifies the completed clinical jobs; it does not assert that unrelated jobs, receiving/merge or publication have finished.

## Download identity

Actual ZIP byte counts and SHA-256 values were independently computed and matched both the expected values and the workflow run's official artifact metadata. Both artifacts were unexpired and attached to this run and submitted head.

| Artifact | GitHub artifact ID | Bytes | SHA-256 |
| --- | --- | --- | --- |
| `clinical-pedigree-browser-evidence-53237886102.zip` | 18441795211 | 1,468,684 | `15ff9e95139ea276cc558ea289ec96682c8c2c88d6a14c229c77cdc9ba2e7654` |
| `clinical-pedigree-node-evidence-53237886102.zip` | 18441173134 | 418,594 | `aac57674ace3274f5b4dc8d62fec990898dc6f66068a93d1156dbe7695051668` |

The preserved ZIPs and their extracted directories are siblings of this report.

## Node and browser outcomes

The actual hosted `_temp/clinical-contract-tests.log` records **477 tests and 477 passes**, with **zero failed, skipped, cancelled or todo** tests. Its production coverage is **99.75% lines / 98.56% branches / 98.74% functions**, matching the final locally reviewed candidate. The job record separately confirms the strict TypeScript step succeeded; the installed-artifact TypeScript command also has a retained successful command log.

The raw `artifacts/browser-results.json` was walked through every suite, specification, test and result. All **183 distinct tests** have expectedStatus `passed`, status `expected`, exactly **one result**, result status `passed`, retry index **0**, and no result errors or skip/fixme annotations. There are **183 total attempts**. Configuration has retries 0 and repeatEach 1. Top-level errors are empty; skipped, unexpected and flaky counts are all zero.

| Project | Cases | Passed attempts | Skipped / unexpected / flaky |
| --- | --- | --- | --- |
| chromium-wide | 61 | 61 | 0 / 0 / 0 |
| chromium-narrow | 61 | 61 | 0 / 0 / 0 |
| chromium-css-zoom-200 | 61 | 61 | 0 / 0 / 0 |
| **Total** | **183** | **183** | **0 / 0 / 0** |

The file inventory is **90** cases from `pedigree.spec.mjs`, **45** from `pedigree-expanded.spec.mjs`, and **48** from `interpretation-review.spec.mjs`. The last set is independently checked as the exact eight cases × two themes × three projects, with no duplicate or missing tuple.

All 48 interpretation geometry attachments were decoded and inspected: no clipping, page fit true, positive glyph dimensions, correct person IDs, no pairwise glyph overlap, accessible role/title, implementation 0.3.2, synthetic data classification and clinicalQualification `not-established`. These remain browser geometry observations, not human interpretation results. The third project uses CSS zoom as declared; it is not described as native browser zoom.

## Native examples and actual installed artifact

The hosted native-example manifest records **12 examples / 24 SVGs / zero warnings**. All 30 listed source files match the final reviewed source, every source-list digest recomputes, and each SVG's actual byte count/hash matches its manifest. Its full render inventory and hashes also equal the final local native manifest. XML metadata identifies synthetic source, implementation 0.3.2 and no established clinical qualification. The manifest records the hosted checkout/run/attempt listed above.

The hosted tarball is the same qualified final artifact:

- File: `rcagent-mermaid-clinical-diagrams-0.3.2.tgz`.
- Size: **83,492 bytes**.
- SHA-256: **`3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee`**.
- All **43 archive files** match the distribution manifest and current reviewed source exactly; no additional archive file is present.
- All **48 distribution source identities** match; the source digest recomputes.
- The installed artifact reports version 0.3.2, private=true, 16 public API values, and exact Mermaid/core 13.0.0 and TypeScript 7.1.2.

All **nine actual command logs** match their manifest outcomes: npm pack, consumer-lock preparation, offline consumer installation, public consumer, strict public types, standalone CLI, overwrite refusal, native Mermaid CLI and installed interpretation preparation. Eight commands exit 0. Overwrite refusal exits 1 and explicitly reports EEXIST. No command has a process error, signal or killed/timeout state that could masquerade as an expected refusal. The gate records an isolated consumer and offline installation with lifecycle scripts disabled.

The existing registration paths work without changing the detector or claiming that the optional plugin-autoload package was silently added. This gate exercises explicit registration, manifest-declared lazy registration and the native Mermaid CLI as documented.

## Interpretation preparation and authority states

Both independently generated review packs were inspected: `artifacts/interpretation-review/` and the installed package's `artifacts/distribution/interpretation-preparation/`. Each has:

- Eight cases, 26 questions and **16 SVGs**, with zero warnings.
- **22 source identities** and **29 generated artifact identities**, all matching actual bytes/hashes; no undeclared file besides the receipt itself.
- Hosted execution identity matching this checkout, run and attempt.
- Canonical source hashes matching the SVG metadata; all source remains synthetic and implementation 0.3.2.
- The fixed expected-reading key exactly matching the reviewed package key.
- Eight per-case contexts with null theme/host/browser/readingMode; null reviewer identifier/role/date; 26 null choices and empty comments.
- `readerObservations: none_collected`, `clinicalQualification: not_established`, `deploymentApproval: not_granted`, and `patientDataAuthority: not_granted`.

The installed review receipt's actual hash matches the distribution manifest's nested review reference. No clinical reader observation, score, approval or patient-data authority was generated by preparation.

## Final evidence identity and disposition

| Source scope | Digest |
| --- | --- |
| Native examples | `8d8b4cf85a9ff545943aa1ccb7bfd4eda2dc40ee0daec66b97345ff61099dd03` |
| Actual distribution | `5e47dab78cdbacf308049890a42cf9746ebb656eb0ab6176eb7b9a1364d9d500` |
| Each interpretation pack | `74d244298ea3061631ce7edd3201de828f80e43e11d351d45c3a7f1ee9416031` |

All match the final independently reviewed local candidate. The hosted evidence supports the pedigree Node, artifact, native-render and browser qualification claims. No additional repair is requested from this review. The receiving commit must still be reconciled with this tested tree, and any release asset needs actual publication/download verification. Those external transitions are not inferred from successful artifacts; existing release authority is not reopened by this review.
