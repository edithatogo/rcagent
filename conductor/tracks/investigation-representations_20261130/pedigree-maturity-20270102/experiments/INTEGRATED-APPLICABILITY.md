# Integrated candidate applicability

Exact implementation input: `5b1849dd56059c9b2ac2d155174824d413445c43` (package 0.4.0; canonical schema 0.3.0). The source was executed from a detached clean snapshot. `freeze-integrated-applicability-v1.json` was committed before execution; its only E4 input change was source-revision metadata. Cases, oracles, budgets and comparator pins remain unchanged.

## Observed follow-up results

The candidate passed all 12 rcagent E3 case slots (six common, six boundary), and all 36 prescheduled cold-process invocations completed. Original pinned comparator observations remain preserved and were not rerun. This establishes applicability of the original limited checks to this candidate; it does not create a fresh comparative cohort or a new cross-build speed ranking. Every timing, resource observation, SVG and extracted record is retained.

The candidate passed 86 E4 projection and identity checks: 54 original projection checks, two aggregate-identity rejections and 30 synthetic genomic identity/sidecar checks. Actual projected rows were again passed to unchanged pinned kinship2 through R: five supported cases passed all 48 checks at absolute tolerance 1e-12. The sixth, unknown-sex monozygotic case remained explicitly unsupported. Actual numerical output again supplied the prespecified pairwise inverse non-identifiability witness.

These repeat observations use already inspected synthetic cases. They are separate from the original comparison, fresh blinded interpretation, hosted qualification and owner clinical assessment. Prior failures and original denominators are unchanged.

## Evidence

- `evidence/integrated-applicability-v1.json`: applicability receipt and individual E3 records.
- `evidence/integrated-e3-case-table-v1.csv`: case outcomes and retained pipeline timings.
- `evidence/integrated-e4-v1/`: readable projection, identity, numerical, inverse and command receipts.
- `evidence/integrated-applicability-v1-raw.zip`: original outputs and all 15 actual command receipts, including all 36 E3 attempts.
- `evidence/integrated-applicability-v1-file-manifest.json`: every raw archived file identity.

The findings establish neither clinical validity, complete geometric conformance, human usability, public availability nor hosted release qualification.
