# Independent closure review: IR-01, IR-02 and IR-03

Reviewer: `/root/standards_research`, GPT-6 Astra Pro-labelled agent session.
Documentation authorship overlaps with the earlier reconciliation; the reviewer
did not author these implementation repairs. This is an agent implementation
review and bounded synthetic verification, not a human or clinical assessment.

## Decision and exact input

**IR-01, IR-02 and IR-03 are resolved in the reviewed working bytes.** The
direct-import classification declaration observation is also resolved. No new
material finding was identified within this bounded repair review. The earlier
negative receipt remains unchanged and is not replaced by these results.

The reviewed package is
`/tmp/pedigree-receiving-recovery-3dbb/packages/mermaid-clinical-diagrams`.
HEAD before and after execution was
`39af10d46d08f4f89c2ebc81b6d75653365f9c32`; implementation changes were still in
the working tree. Exact hashes for 14 source, declaration, test and package
files before and after are in `integration-review-replay-execution.json`.
They matched. This acceptance binds those file bytes, not an assumed final
commit or the earlier lost temporary working tree.

The original three-case probe was copied with only its source-root and output
paths changed. It executed successfully in approximately 0.71 seconds. The six
focused receiving regressions then passed in a separate sequential Node process
in approximately 0.75 seconds. Full stdout/stderr and command receipts survive
in this directory. No complete test suite, coverage run, TypeScript process,
installed-consumer run, numerical engine, browser run or resource benchmark was
executed by this reviewer during closure.

## Observed changes

| Finding | Original observed behavior | Independently replayed corrected behavior |
| --- | --- | --- |
| IR-01 | Strict B projection accepted an asserted consanguineous union with no represented connecting ancestry as unrelated founders. | The same valid canonical source is rejected with `UNRESOLVED_CONSANGUINITY`. A continues to reject it. |
| IR-02 | Assumed-parent A projection accepted two parentless MZ individuals as unrelated founders. | The same valid canonical source is rejected with `MZ_FOUNDER_ASSUMPTION_CONFLICT`. B continues to reject it. |
| IR-03 | A quantitative FAM import called host admission twice: first on a categorical intermediate and then on the final document. | The same import calls admission once, on a document with zero categorical conditions/findings, and preserves numeric zero. |

### IR-01: represented ancestry belongs to the selected graph

`projectPedigreeForKinship2` now constructs bounded ancestor sets from the
already selected topological genetic graph, then checks supplied present
consanguinity assertions. It neither fabricates an ancestor nor uses excluded
hypothesis edges to satisfy the relationship. The focused regression accepts a
selected shared-ancestry scenario and rejects an alternative disjoint scenario;
both preserve the canonical source.

### IR-02: explicit MZ identity is not inferred from null slots

`projectPedigreeAnalysis` preserves the incompatible-parent comparison before
the new model-invariant guards. It rejects parentless MZ founders and incomplete
shared-MZ parental slots. Non-MZ one-parent sources remain supported by A's
declared unrelated-unobserved model. Adding compatible represented parents
restores acceptance for the MZ case. The focused regression exercises these
negative and positive boundaries and source immutability. The shared subgroup
loop applies the same guard to mixed-birth MZ subgroups.

This repair keeps the two analytical profiles distinct. A is not replaced by
B's complete-parent policy, and historical numerical observations are not
silently re-labelled as current-source qualification. The interchange
documentation now states the MZ-specific restriction and selected-consanguinity
requirement explicitly.

### IR-03: final quantitative canonical source receives admission

`decodeReducedImport` constructs the reduced canonical representation without
returning through a public admission boundary. The public categorical importer
validates and admits its result; the named quantitative importer first removes
categorical placeholders and constructs the quantitative sidecar, then validates
and admits the final canonical document once. No permissive host policy is
introduced. The helper is absent from the package-root exports, and package
exports expose only the root and package metadata.

The regression checks frozen callback inputs, one final-document callback,
zero/unknown/numeric trait values, removal of categorical condition mappings,
explicit denial, and missing-policy rejection. This closes the quantitative
import finding. It does not assert a universal one-callback rule for every
compound package operation; documented reconstruction and rendering stages
retain their own operation boundaries.

## Public declarations and conformance boundary

`importProfiledPedigree` now takes `ProfileImportOptions`, combining the existing
profile options with required `dataClassification`. The generated `.d.mts`
declaration agrees, and the consumer source contains a negative compile-time
case for missing direct-import classification. The integrator's successful type
execution is a separate receipt; this reviewer inspected the declaration and
consumer source without rerunning TypeScript.

The sixth focused regression retains N01's explicit trans/gender-diverse
vocabulary and special-outcome exemption, and checks that clinical truth and
rendered geometry remain unassessed. The immutable B14 contract remains current;
the historical A12 record is not treated as its alias. Literal result-field
widening in generated declarations remains a nonblocking precision observation
from the earlier review.

## Remaining receiving gates

This closure is not complete-package qualification or a 1.0 readiness decision.
The integrator must bind and verify the final receiving commit, complete required
local and hosted checks, independently replay the applicable numerical cohort,
finish the actual packed consumer and retain the failed prior attempts.
Resource/clinical/upstream/publication decisions remain separate. A later
material source change requires review of its own exact bytes.

The original probe receipt remains SHA-256
`09d0a21253e2361cc665443370bb6e6b97d4e78cdd5decd27ccb72e4dc764325`.
New results are `integration-review-replay-probes.json`, with execution and
source identities in `integration-review-replay-execution.json` and the two
adjacent replay logs.
