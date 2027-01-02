# Independent review of the printable-ASCII layout change

## Decision and scope

**Accepted for receiving implementation review, with no material semantic or type-boundary finding identified in the inspected diff.** This is a static review of candidate `9bfe86e85aba85a89299e93fa9a2348aac072964` against `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a`. The two changed files are byte-identical at receiving commit `c94a6f3e95cc1ab3d282f4762e10314b04f8f077`. This acceptance does not qualify a resource gate, authorize another study, or substitute for execution of the receiving test/type/host gates.

The reviewer executed no product code, tests, browser suite, benchmark or study. Verification consisted of Git-object reads, exact byte/diff reconciliation, examination of the existing measured-line implementation and the four added test bodies, and a primary-source check of Unicode grapheme rules. There was no source, test, protocol, threshold or evidence mutation outside this independent review directory.

## Exact inputs

| Input | Identity |
| --- | --- |
| Base layout | SHA-256 `ef80c2cbb77a2f7e5f2b194fddd0cd1e7611b33245c4343a7eaa52267c4817bb`, 38,242 bytes |
| Candidate and received layout | SHA-256 `890e7f5bd3e6686914450462414cddf70095cf51f949a65131e1b9f43661afd3`, 38,469 bytes |
| Candidate and received regression tests | SHA-256 `8d64345a5d86266dd0360e5e7a066fdb02e89cf06af41a3eb8b895ef183ef1b8`, 1,918 bytes |
| Changed paths | `packages/mermaid-clinical-diagrams/src/layout.mjs`; `packages/mermaid-clinical-diagrams/test/typography-resource-regression.test.mjs` |

The saved `source-reconciliation.json` verifies that replacing exactly the new iteration fragment with the previous one reconstructs the complete base layout file. No other production statement changed in this candidate.

## Semantics and Unicode review

The change is confined to the token iteration inside `measuredLines`. A token consisting entirely of U+0020 through U+007E is iterated as a JavaScript string; every other token continues through the existing `Intl.Segmenter('und', { granularity: 'grapheme' })` iterator. The segmenter is still constructed in the same scope. This candidate adds no shared segmenter, glyph cache, scalar-width rewrite or eager Unicode array.

Within the accepted range, each code point is one grapheme, and JavaScript string iteration yields the same sequence of one-character strings that the previous grapheme iterator yielded. The range excludes carriage return, line feed, tab, other controls, DEL, combining marks, joiners, surrogates and non-ASCII symbols. Any token containing such a character uses the original segmentation path. In particular, the existing token expression keeps a combining mark after a space in that space's token; that token fails the ASCII predicate and retains its grapheme grouping.

This bounded conclusion is consistent with Unicode UAX #29 revision 47, section 3.1.1: the special grapheme joining rules involve characters outside this printable-ASCII set, and GB999 supplies the remaining boundary. The original tokenization and paragraph normalization are unchanged, so this change introduces no new cross-token segmentation policy. Reference: https://www.unicode.org/reports/tr29/tr29-47.html#Grapheme_Cluster_Boundary_Rules (retrieved during this review).

The non-ASCII branch retains the original streaming `Intl.Segments` object. It does not materialize segments with `Array.from` or an intermediate mapping. This is the relevant correction from the earlier development form and is why performance or SVG observations made on that earlier form cannot be transferred to this candidate.

## Supplied-measurer and error behavior

Both regular and bold `measurer.width` calls remain, with their original arguments, font roles and order. The token-fit condition, every accumulated-prefix measurement, individual-segment measurement, invalid-value check and oversized-grapheme rejection are unchanged. Since both branches yield the same segment sequence for their respective domains, the change does not require a supplied measurer to be pure, additive or monotone. It does not reuse a previous measurement or infer a prefix width from a token width.

The existing array of two measured widths remains in this candidate. The separate scalar-allocation experiment was not received by this diff and is outside this acceptance. Negative, nonfinite and over-box values still reach the same existing rejection points. Literal spaces, tab-to-four-space normalization, carriage-return normalization, empty paragraphs and line accumulation remain unchanged.

## Type boundary

The internal iterable is a union of `string` and `Intl.Segments`. The loop discriminates a yielded string from a segment record before selecting the segment text. There is no new public parameter, return shape, import, dependency, cast, `any` annotation, ignored diagnostic or declaration change. No type-boundary defect is evident from inspection. The existing strict implementation and consumer compilation remain required receiving checks; they were not executed by this reviewer.

## Added-test discrimination

The four test bodies exercise distinct relevant behavior:

1. Literal ASCII spacing plus tabs, CRLF, a lone CR and an empty normalized paragraph.
2. A ZWJ family emoji and a combining-accent cluster across wrapping boundaries, mixed with ASCII, plus control characters. A naive code-point implementation for all tokens would split the cluster cases. The control case verifies the specified output; by itself it does not prove which internal branch ran, which is established here by the inspected range predicate.
3. A nonmonotone supplied width function whose full `ABC` width is smaller than its `AB` prefix. This distinguishes keeping the existing prefix measurements from incorrectly accepting the whole token or assuming additive widths.
4. Negative, NaN, infinite and individually oversized widths. This guards against bypassing the existing malformed-measurement and grapheme-size checks.

The test bodies therefore address the actual behavioral risks of this small optimization. This report asserts their relevance, not a passing execution result. No additional optional test campaign was run or is needed to support this static decision.

## Evidence and release boundaries

The completed PM-T04 controlled replication on source `2cb726ef8a58882d651c032b64a408ca42aab49c` remains a failed resource qualification: 110 completed slots, 90 functional renders, 20 successful boundaries and 18 RSS breaches of the unchanged 111,616 KiB ceiling. Its 92/110 qualification score remains unchanged. The separate original run with lost raw evidence remains retained as a reported negative; this review does not recover or independently verify that lost raw data.

Earlier ASCII-development SVG equality and resource measurements belong only to their recorded source and instrument. They are not observations on `9bfe` or `c94a6f3`. Static equivalence is not a measured memory result. Any receiving resource claim requires its own exact source binding, prospectively reviewed/frozen plan, unchanged gates and actual retained receipts. The receiving integrator controls that work.

This review does not change the six failed endpoints in the original generated-layout primary study, expanded E3/E5 status, hosted-browser qualification status, or the 1.0 release-readiness decision. It supplies one bounded agent implementation review, not a completed programme panel or human clinical assessment.
