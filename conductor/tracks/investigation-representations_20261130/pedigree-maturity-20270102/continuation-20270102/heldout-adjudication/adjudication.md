# Independent adjudication of generated-v2 attempt 1

## Disposition

**All six failures are real failures of the prospectively frozen coordinate-equality endpoint. They are best classified as an overstrict metamorphic expectation for the existing source-order-sensitive layout, rather than demonstrated production defects in preservation of declared family semantics or the pre-existing public layout contract.** The instrument faithfully executed its written condition; this is a mismatch in the property chosen by the protocol, not an assertion-code typo.

The transformation remains admissible for testing preservation of people, their observations and explicit relationships. It is not established as a geometry-preserving transformation: reversing person declarations changes an input that the pre-existing layout uses to choose unconstrained horizontal positions. A stronger requirement for canonical, declaration-order-independent placement could be adopted prospectively, but it was not a pre-existing public guarantee established by the inspected contracts and tests.

This disposition **does not rescore the study**. Attempt 1 remains 18/24 passing primary slots, 0/6 passing family clusters, 12/12 passing boundary slots, and 252 passing plus six failing endpoints out of 258. `qualificationEligible` remains `false`. No adjusted success score is supplied. All six original families are consumed evaluation material, and no result in this report establishes clinical, browser, overall programme or 1.0 acceptance.

## Scope and independence

The reviewer is the fresh delegated agent `/root/heldout_adjudication`, not an author of this preparation or its earlier review. This is agent engineering adjudication, performed after seeing the failure descriptions. It is neither blinded scoring nor independent human or clinical review. Shared model characteristics and access to the same repository limit methodological independence; no new provider, participant or paid service was used.

The reviewed production candidate is `4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a`, tree `f7ec22f93d22cbc9b58c42571bd19ec988596509`, in `/tmp/pedigree-evaluation-candidate-4e2`. The prepared instrument is bound to `236235d128ea97d64ba6c0845bacebc0b1ca83ee`, with freeze SHA-256 `35fd06f379b7c953c84d0533d0f5b054fd943b3cd532df81539a77ba83fd92ea`. The original output is `/workspace/scratch/3dbb751abb4c/evidence/heldout-generated-v2-attempt-1`.

No production, test, protocol, original input or original receipt was edited. No primary study operation was repeated. The only new product execution was the small, separately labelled synthetic development probe described below. This report does not make an external publication or receiving decision.

## What the frozen instrument required

`cases.mjs`, the `permutation` function, reverses lines beginning with `person ` and `parent ` in their existing source positions. `primarySlots` reverses the corresponding person and parentage arrays in the independently authored ledger. Other declarations and the order of members, conditions, birth groups and observations are unchanged. Independent reconstruction from the saved input bytes confirms this exact transformation in all six families. The retained parsed documents exactly equal their originals after those two array reversals. [E1, E6]

The frozen `PROTOCOL.md`, under **Primary slots and transformations**, expressly requires unchanged person glyph geometry and ranks for this permutation. `assertions.mjs`, `checkMetamorphic`, first compares the normalized canonical ledgers, then deep-compares the full node geometry, then would compare the light-SVG person observations. Its node projection includes `x`, `y`, `radius`, `width`, `height`, `box`, `rank` and `symbol`. All six retained errors occur at the node-geometry deep comparison on source line 157. The subsequent light-person comparison was not reached within those failed endpoints; this report does not turn it into a completed primary assertion. [E1, E2]

The frozen protocol also requires every failure to remain in its original slot, separates post-failure development from heldout evidence, and makes passing every endpoint a prerequisite for a passing slot and every variant a prerequisite for a passing family. The adjudication complies with those rules. [E1]

## Observed results from saved outputs

The independent inspection counted 258 unique durable endpoint-completion receipts: 252 `pass`, six `fail`, and no missing or duplicate endpoint identity. All six failures are the `permuted` variants at `metamorphic-semantic-and-graphical-invariance`. The other nine scheduled endpoints in each failed slot passed, including source-to-ledger equality, canonical roundtrip, independent layout checks, both direct SVG checks, light/dark invariance, native-host source and graph checks, and input immutability. [E2, E6]

| Family | People | People with changed horizontal position | Changed compared node fields | Canvas width, original → permuted | Canvas height |
| --- | ---: | ---: | --- | ---: | ---: |
| H01 | 12 | 12 | `x`, `box.x` | 1768 → 1768 | 3712, unchanged |
| H02 | 12 | 11 | `x`, `box.x` | 1628 → 1628 | 3514, unchanged |
| H03 | 12 | 12 | `x`, `box.x` | 1980 → 1980 | 4299, unchanged |
| H04 | 13 | 13 | `x`, `box.x` | 1768 → 1868 | 5147, unchanged |
| H05 | 14 | 13 | `x`, `box.x` | 2148 → 2048 | 4558, unchanged |
| H06 | 11 | 10 | `x`, `box.x` | 1086 → 1086 | 3889, unchanged |

Every compared node preserves its identity, vertical coordinate, rank, glyph symbol, radius, width, height and the other annotation-box fields. All ten literal left-before-right birth-order constraints remain satisfied in both original and permuted layouts. This was checked directly against retained coordinates and independent oracle pairs, separately from the recorded endpoint status. Full differences, including the retained SVG person observations, are in `recorded-observations.json`. The canvas width changes in H04 and H05 are retained, not hidden as an assumed global translation. [E6]

For example, in H01, A01 moves from `x=444` to `x=724`, while A02 moves from `x=724` to `x=444`. Their vertical coordinate remains `698`. This is an actual left/right rearrangement, not floating-point rounding, a tolerance issue, source-identity loss or a uniform translation. [E6]

These observations support the bounded finding that the named coordinate-invariance property is not met. They do not prove that every possible layout is semantically correct, or establish visual readability beyond the checks actually performed.

## Pre-existing evidence and interpretation

### Public layout guarantees

`contract.json`, requirement `PED-LAYOUT-001`, promises record identities, finite geometry and explicit family relationships. Its positive verification concerns independently specified parent–child placement and identity preservation. It does not promise identical coordinates for arbitrary declaration permutations. `docs/contract-testing.md` gives the same requirement scope. [E3]

`docs/pedigree-v0.md`, the paragraph beginning **A union creates no child**, says supplied sibling order applies within explicit genetic or reported adoptive parent sets; missing order remains disclosed. It describes compatible generations, relationship routing and space for labels and reading rows. `docs/symbol-profile.md` similarly specifies supplied sibling order without inferred chronology. The retained output satisfies the explicit birth-order constraints tested here. [E3, E6]

The grammar document's phrase **independent of declaration order** occurs in the paragraph about source-record data classification, not as a global layout promise. It cannot reasonably be read as requiring unchanged glyph coordinates. [E3]

The interchange document states that array order remains significant for canonical receipt replay. This is supporting evidence that a person-array permutation is not identity of the complete canonical record, but it is specifically a replay contract: it does not by itself create a rule that declaration order is a clinically meaningful birth order or a guaranteed visual constraint. [E3]

### The existing implementation uses source order

In the frozen `src/layout.mjs`, rows initially select people from `document.persons`. The `originalOrder` map records each person's array index. For each row, component placement uses this order as a fallback or tie-breaker, and each person's ordering preference includes that index. `orderRow` imposes explicit sibling `birthOrder` constraints, then uses the preference to choose among unconstrained ready people. [E4]

This dependence predates the new instrument. Git blame binds the `originalOrder` construction to the initial native pedigree implementation commit `f23e79cf4125299d46cc20ca82b006f78dcf1f0c`; the current typed expressions and other changes are present in the frozen candidate. The supplied-sibling-order documentation predates this study at `98ae29d3aba2283d9e872581bedda91be09643d5`. No new explanatory production comment or promise has been added after the result. [E4]

Implementation alone is not sufficient to excuse a violated requirement. Here it explains why the observation is expected, while the documentary and earlier executable contracts establish what was previously required. The documentation does not explicitly promise that every unconstrained person retains declaration order under all other layout constraints; this report does not invent that stronger guarantee either.

### Earlier permutation checks did not demand exact coordinates

The pre-existing `test/generated-robustness.test.mjs` distinguishes the two transformations. Identity renaming has an explicit inverse-renamed geometry-equality assertion. Declaration reversal is followed by validation and equality of analytical projection rows, then independent finite-geometry, identity, non-overlap, source-edge endpoint and SVG metadata checks for each variant. There is no corresponding exact-coordinate comparison between the original and reordered layouts. [E5]

Historical E2 summaries use broad wording such as source-order or declaration-order invariance. The actual pre-existing assertions bound that claim to the properties they execute; they do not establish the new instrument's stronger coordinate invariant. Their original receipts remain unchanged.

The parent Conductor protocol limits permutations to situations where order is not semantic and expressly preserves supplied birth order and authored layout constraints. It also states that pixel identity is not semantic equivalence. Requirement `PM-T01` repeats the obligation to respect semantic birth order and authored layout constraints. This supports semantic and relational comparison, not a blanket deduction that all drawing coordinates must be equal. [E7]

## Separate development probe

`development-reproducer.mjs` uses the frozen public package entry with two original synthetic founders, no parentages, no unions and no birth groups. It parses two sources differing only in person-declaration order, performs two corresponding layouts, and repeats the original layout once as a determinism control. It performs no rendering or browser operation.

The original positions are A01 `(164, 880)` and A02 `(444, 880)`. Reversing the declarations yields A01 `(444, 880)` and A02 `(164, 880)`. Exact-coordinate equality is explicitly retained as `fail` in `development-reproducer-receipt.json`. The canonical fields aside from person-array order, non-horizontal node fields, input immutability and identical-input determinism controls all pass. Command exit zero means the mechanism probe completed as specified; it does not mean the failed equality property passed. [E8]

This is a small mechanism demonstration, not a formal reduction of H01–H06. The original failed cases remain unreduced. No smallest failed semantic assertion was identified, so none is manufactured to meet the protocol's semantic-reduction wording. No claim of a restored holdout or of general permutation invariance follows.

## Consequences for further work

1. Retain the frozen attempt, all six failed endpoints and all denominators. Keep its qualification gate failed.
2. Record this adjudication as a distinct post hoc interpretation. Do not remove the coordinate assertion from the frozen instrument, overwrite its summary, or report a recalculated passing primary result.
3. No production correction is established as necessary by these observations alone. If canonical placement independent of declaration order is a desired new behaviour, first specify that behaviour and its interaction with authored order, supplied birth order, label measurement and symmetric families. Any implementation change then needs separate source-bound development and qualification.
4. For a separately approved future instrument, distinguish semantic invariance from coordinate equality. Reflow can coexist with unchanged assertions, valid source-linked edges, ranks, supplied birth order and non-overlapping geometry. Such a revised instrument is a prospective amendment with a new evidence identity; it cannot rescue this frozen attempt. No amended protocol or new holdout was created here.

## Evidence index

All locations are local copies inspected during this adjudication. `evidence-references.json` records their exact absolute paths, line selectors and content hashes.

| Reference | Source and relevant selector |
| --- | --- |
| E1 | Prepared instrument `PROTOCOL.md`; `cases.mjs` (`permutation`, `primarySlots`); `assertions.mjs` (`geometry`, `checkMetamorphic`) |
| E2 | Original `summary.json`, `attempt-accounting.json`, `source-binding.json`, `binding-closure.json`, and durable endpoint completions |
| E3 | Frozen package `contract.json` (`PED-LAYOUT-001`); `docs/contract-testing.md`; `docs/pedigree-v0.md`; `docs/symbol-profile.md`; `docs/interchange-and-admission.md` |
| E4 | Frozen package `src/layout.mjs` (`orderRow`, `originalOrder`, row ordering); retained Git line-origin receipt |
| E5 | Frozen package `test/generated-robustness.test.mjs` (identity rename and declaration-reversal assertions) |
| E6 | Retained original/permuted inputs, parsed documents, independent oracles, layouts, SVG observations and slot receipts; independent read-only extraction in `recorded-observations.json` |
| E7 | Existing Conductor `pedigree-maturity-20270102/protocol.md` and `requirements.json` (`PM-T01`) |
| E8 | Separate development sources, layouts, script, command receipt and `development-reproducer-receipt.json` |

`inputs-before.json` hashes all 978 original result files, the 52 files bound by the preparation freeze, the frozen file itself, 25 production source/contract files, and five additional pre-existing contract/test documents. `input-integrity-closure.json` records the subsequent comparison. These hashes establish retained-byte consistency for the named scope, not a filesystem-wide dependency attestation.
