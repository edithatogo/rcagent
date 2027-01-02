# Pedigree follow-through: final independent source/evidence review

**2 January 2027, Australia/Brisbane. Read-only review; no code edits, GitHub changes or upstream issue access.** Reviewed the final 0.3.2 package, shared production contract links/tests, existing workflow additions, new browser spec, Conductor context/receipt, skill refinement and retained evidence after the interpretation-contract version repair.

## Verdict

**No new blocking source/evidence finding. Ready to proceed through the existing hosted and receiving gates.** This verdict covers the reviewed engineering increment. It does not claim hosted browser completion, a receiving commit, clinical validation, publication or upstream acceptance.

The previously reported viewing-context defect is repaired. The final generated response form has **eight per-case context objects**, each with initially null `theme`, `host`, `browser` and `readingMode`, and a separate reviewer object with null identifier/role/date. All 26 choices and comments remain blank. The preparation script, protocol, exact test assertions and actual packed-consumer output agree.

The final interpretation test also explicitly requires `schemaVersion === 1` and rejects both a missing version and version 2. The retained RED log has the two expected missing-exception failures (plus their aggregate parent failure). The final full rerun passes **477/477** with no failed, skipped, cancelled or todo tests. The earlier 475-test log is retained under an explicitly historical filename rather than presented as the current result.

## Shared-source review

- **Production and companion contracts:** canonical version 0.3.0, implementation/package/lock/SVG metadata 0.3.2. The 15 production requirements and 21 capability states remain intact. Companion profiles explicitly identify distribution and interpretation contracts, test paths, executable commands and limits. Negative cases reject missing companion bindings/files, substituted commands and promotion of preparation to clinical proof.
- **Distribution:** the real tarball is installed in an isolated consumer using an independently checked seeded dependency lock, offline npm operations and disabled lifecycle scripts. Its public exports, declarations, both themes, explicit/lazy manifest registration, single-file CLI, native Mermaid CLI, overwrite refusal and installed review preparation are exercised. The source-only render-examples command and its lockfile requirements are documented; its omission from the tarball is intentional. Existing default detector/autoload support is preserved without an unnecessary adapter change.
- **Interpretation:** the eight cases and 26 independently fixed readings are unchanged from the earlier semantic review. No diagnosis, age, shared unknown identity, genetic role or preferred parentage hypothesis has been invented. The form and receipt retain no-reader-observation/no-clinical-approval states. Production SVG metadata and reading alternatives are disclosed, so the protocol does not claim an unaided symbol-comprehension experiment.
- **Workflow/browser:** existing workflow runs the packed-artifact gate and review preparation, and retains their outputs. The new browser spec adds 16 cases per project, over the existing three projects: **48 added / 183 expected total**. It checks native SVG identity, metadata, glyph inventory, clipping, page fit and glyph nonoverlap. Those are software/geometry observations; it never marks human interpretation as passed. The hosted-only browser boundary and zero retries remain unchanged. No browser execution was claimed in local receipts.
- **Conductor and skill:** context and receipt distinguish the accepted 0.3.1 baseline from locally qualified 0.3.2, preserve the other owners, require exact remote ancestry for receiving, and keep clinical/deployment/publication/adoption states separate. The skill now requires actual packed installation and the source-bound instrument instead of treating a repository self-import as installability.
- **Upstream:** the proposal accurately uses existing #1589 and identifies first-party parser/language, context/theme, generated registry and upstream qualification work. Existing #8839 is documented as paused under D965, without a claim that the independent proposal clears that restriction. This review did not access #8839 or other gated upstream work.

## Independently inspected evidence

The retained source and artifacts were re-read directly. This was integrity/evidence inspection, not a duplicate full-suite execution.

| Evidence | Independent check |
| --- | --- |
| Final local qualification | All **83** listed source files match current byte lengths and SHA-256 hashes; source-list digest recomputed successfully |
| Full coverage log | **477 tests / 477 passes**, zero failure/skip/cancel/todo; **99.75% lines / 98.56% branches / 98.74% functions** |
| Contract counts | **64 production + 29 distribution + 23 interpretation = 116** checks |
| Source/public TypeScript | Passed in retained source log; installed strict-consumer command independently has exit 0 |
| Tarball | **83,398 bytes**, 43 installed package files; actual tarball SHA-256 matches receipt |
| Distribution provenance | All **48** listed source identities match; all nine command logs match manifest outcomes; overwrite refusal is exit 1 with no timeout/signal/spawn failure |
| Prepared review | All **29** generated artifacts and **22** source identities match their receipt; copied retained receipt equals the actual packed-consumer receipt |
| Response state | Eight exact null viewing contexts, three null reviewer fields, 26 blank choices/comments, no clinical or deployment approval |
| Native examples | All **30** source identities and **24** SVG outputs match recorded bytes/hashes; zero recorded warnings |
| Manifest identities | Local, distribution, interpretation and native-render source-list digests recomputed successfully |

The inspected evidence is under `conductor/tracks/investigation-representations_20261130/pedigree-followthrough-evidence-20270102/`. Actual artifacts remain at the paths recorded by its commands; the tarball and review pack were inspected there, not inferred from manifest labels.

## Identity and remaining execution boundaries

- Final local source digest: `1939a0338507575ca09177d9414e4cf9635d0d3047e5c72a6ca2e1132ff4711a`.
- Repaired interpretation test SHA-256: `7944dfea41d803a87f0aa94e2439d0b3976345af423ec1aa1e6cfa76c024e04f`.
- Tarball SHA-256: `0c113c929edd452919e161ca636b2204f9eb54e199707cd735f5f77ba2c74763`.
- The test-only version repair does not change shipped bytes or invalidate the actual packed-consumer artifact evidence.

Hosted execution must still supply its actual run identity and results, and receiving must match the qualified source/tree. Any published asset needs its actual publication/download verification; the root has separately confirmed existing owner release authority, so this is not a request for fresh permission. Clinical observations, patient-data authority and maintainer acceptance remain external facts. The reviewed files accurately represent those limits; this review found no unsupported completion claim requiring another source change.


## Final delta: precise npm state and refreshed artifact identities

**This final delta supersedes the source/artifact identities and byte count in the preceding review; those remain a record of the earlier inspected candidate. The review is now frozen on the identities below.**

The final narrow change replaces `capabilities.release = not_released` with **`not_published_to_npm`** and makes the independent acceptance handler expect exactly that state. The package must still have `private: true`; the negative test now accurately names removal of the npm publication guard. The documentation explicitly explains that a GitHub beta tarball requires actual publication and downloaded-asset verification, which software tests cannot supply. This removes the ambiguity between a distributable GitHub asset and an npm registry publication. It changes no production behavior, public type, dependency, clinical-admission rule or clinical-qualification claim.

The final full gate again passed **477/477**, with unchanged coverage and 116 combined contract checks. I independently re-read every one of the 83 current source entries, all 43 packed-file identities, distribution/review/native source identities, the actual tarball, all nine command logs, all generated review artifacts and 24 native SVGs. Every content hash and byte count matched, and all four source-list digests recomputed. The eight blank per-case observation contexts remain exact. No new blocker arose.

| Final identity | Value |
| --- | --- |
| Local source digest | `3bdff7f745aa4864aff976dd4be3cb22762fffa44ab92c98d3f4e9f01dc05695` |
| Tarball bytes | **83,492** |
| Tarball SHA-256 | `3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee` |
| Distribution source digest | `5e47dab78cdbacf308049890a42cf9746ebb656eb0ab6176eb7b9a1364d9d500` |
| Native source digest | `8d8b4cf85a9ff545943aa1ccb7bfd4eda2dc40ee0daec66b97345ff61099dd03` |
| Review source digest | `74d244298ea3061631ce7edd3201de828f80e43e11d351d45c3a7f1ee9416031` |

The actual final distribution output is `/workspace/scratch/32465a5b8472/pedigree-distribution-final-20270102`. Current receipts point to this candidate; superseded receipts are retained with a pre-release-boundary prefix. The unchanged distinction between local checks, actual hosted/receiving results, publication/download verification and clinical or upstream acceptance continues to apply. Existing owner release authority is not reopened by this review.
