# Synthetic pedigree interpretation exercise

## Purpose and status

This instrument prepares a reproducible review of how a reader interprets eight
original synthetic pedigree diagrams. It supplies 26 fixed questions, a separately
authored expected-reading key and a blank response form. Preparation is an
engineering result. It does not record a human observation, validate clinical use,
verify professional credentials or authorise deployment or patient data.

The companion contract is
[`pedigree-interpretation-review-v1`](../qualification/interpretation-contract.json).
The [case manifest](../qualification/interpretation-cases.json) contains the
original source and questions; the
[expected readings](../qualification/expected-readings.json) were authored from
the supplied assertions independently of production parse, layout and SVG output.
The key is not calculated by the renderer or a scoring system.

These eight review cases are distinct from the existing domain stress fixtures.
The latter deliberately exercise arbitrary combinations, source preservation and
conflicting observations. Their regression purpose remains unchanged. The review
cases omit unnecessary gestational ages, life assertions and conflicting
reproductive-history combinations. They are synthetic interpretation examples,
not histories of patients or a claim of complete clinical representativeness.

## Prepare the exact review pack

From the source checkout or an installed package directory:

```sh
node scripts/prepare-interpretation-review.mjs /new/path/to/review-pack
```

The source checkout also provides `npm run review:prepare -- /new/path/to/review-pack`.
With no destination, the script creates `artifacts/interpretation-review` relative
to the current working directory. The destination must not already exist. No
lockfile, repository-only test fixture or network service is needed at execution;
the exact declared Mermaid and core peers must be installed.

The preparation uses the same public native Mermaid 13 rendering path as the
example harness. It emits both default and dark themes and refuses runtime
warnings, incompatible peers and source changes during preparation. Interrupted
work has no completion receipt and must not be presented as a prepared pack.

| Output | Use |
| --- | --- |
| `participant-guide.md` | Questions, answer choices and links to both SVG themes |
| `questions.json` | The same fixed questions in structured form, without the key |
| `response-template.json` | Blank reviewer fields, choices and comments; no observations collected |
| Sixteen SVGs | Unmodified production diagrams, their complete reading alternatives and canonical source metadata |
| Eight `.mmd` sources | Original synthetic inputs, retained by the coordinator during the exercise |
| `reviewer-key.json` | Separate expected choices and the reason for each supplied meaning |
| `protocol.md` | This procedure and the unrecorded deployment-evidence template |
| `receipt.json` | Exact shipped-source, package, contract, actual runtime, input and artifact identities |

The receipt hashes all relevant shipped production modules, schema, qualification
files, package/main contract, public declarations, symbol-profile documentation
and preparation script. It binds every generated artifact other than the receipt
itself. It does not require the repository lockfile. Hashes establish content
identity, not reviewer identity, credentials, authorship of responses or approval.
Git ancestry and hosted browser execution retain their own evidence.

## Case coverage

| Case | Supplied meaning examined |
| --- | --- |
| Uncertainty and roles | Separate proband and consultand, uncertain genetic relation, partnership without inferred parentage, distinct unidentified slots |
| Multiple births | A mixed group, a monozygotic subgroup excluding an intervening member, explicit unknown zygosity |
| Adoption and support | Separate genetic, adoptive, foster and social relationships |
| Assisted reproduction | Explicit donor and non-genetic gestational carrier, separate social parenthood |
| Pregnancy outcomes | Ongoing pregnancy, spontaneous loss, termination, ectopic outcome and stillbirth |
| Condition observations | Independent carrier and clinical findings, condition-specific presymptomatic marking, missingness and literal molecular annotation |
| Dates and history | Unknown supplied age, preserved assessment-date provenance, ended relationship and year precision |
| Alternative parentage | Distinct candidate scenarios alongside one reported genetic relation |

The notation uses the existing project-owned
`nsgc-pedigree-2008-2022-2025corr` profile and its documented scope. See
[the source matrix and rights](symbol-profile.md). Foster/social links and other
project extensions retain their explicit labels. No publisher figure has been
copied or adapted, and this exercise does not repeat or extend source-profile
qualification.

## Conduct an interpretation review

1. Preserve the prepared pack and receipt unchanged. Distribute the participant
   guide, questions, blank response form and production SVGs. Retain the key and
   `.mmd` source files separately until the first responses are recorded.
2. Explain that all records are original synthetic material. Ask readers to
   describe only the supplied meaning; no diagnosis, age, inheritance or risk
   calculation is requested. A comment can record uncertainty, disagreement or a
   confusing layout. Do not substitute a forced answer for a reader's observation.
3. Record the actual reviewer identifier or agreed pseudonym, declared role,
   actual review date, and the per-case theme, host/browser and reading mode in
   `caseContexts`. The intended modes
   are the diagram, the complete accessibility reading, or both. The form has no
   prefilled identity, role, date or answers. A declared role is not credential
   verification.
4. Preserve original responses before consulting the key. If a coordinator
   records a discrepancy or revised interpretation, retain both the first
   response and the later account with their provenance. This pack has no
   automatic score, pass threshold or clinical-approval transition.
5. Compare observations with the fixed expected readings and investigate any
   semantic disagreement or usability concern against the exact source, legend,
   renderer and host. A software defect should receive a regression and a new
   source-bound pack after repair. Do not relabel historical observations as
   observations of a changed build.

This is a controlled reading exercise, not a secrecy or anti-cheating mechanism.
The production SVG intentionally includes complete canonical source metadata and
a reading alternative. Record the mode actually used; these artifacts cannot by
themselves establish an unaided visual-symbol comprehension result.

An agent may check instrument consistency, software behavior and artifact
identity. Such checks are agent/engineering observations. They must never be
entered as human clinical responses. A correct response, or agreement with the
key, is a bounded interpretation observation and does not establish clinical
workflow validity, organisational acceptance or deployment authority. Study
sampling, acceptance criteria and applicable clinical governance need an
independently scoped decision by the responsible authority; this exercise does
not invent a validated sample size or threshold.

## Deployment evidence template — all fields unrecorded

The following is a concrete handoff template, not a completed approval. Store any
future completed version separately from the unchanged preparation receipt.
Populate a field only from an actual identified decision or observation. This
package neither collects patient data for this template nor verifies authority.

| Required record | Initial value | Evidence to attach if later established |
| --- | --- | --- |
| Intended organisation, host, users and clinical workflow | **Unrecorded** | Named scope and responsible operational owner |
| Exact package, source receipt, host build and environment | **Unrecorded** | Build identities, deployment configuration and retained artifacts |
| Clinical interpretation and workflow observations | **Not performed by preparation** | Actual protocol, participants/provenance, unedited responses, discrepancies and dispositions |
| Acceptance criteria and clinical decision | **Unrecorded** | Criteria agreed for the intended use and the identified decision-maker's recorded disposition |
| Data classification, purpose and institutional data-use authority | **Unrecorded** | Actual policy/authority reference for the proposed use, including any necessary consent basis |
| Operation-specific host admission policy | **Unrecorded for deployment** | Policy configuration and tests for parse, render, import and export using authorised test material |
| Complete SVG/source disclosure and accessibility handling | **Unrecorded for deployment** | Controls covering visible text, reading alternatives, embedded canonical metadata, logs and exports |
| Storage, access, retention and disposal | **Unrecorded** | Approved host controls and their verification for the intended environment |
| Supported-browser/accessibility acceptance | **Unrecorded for deployment** | Exact host/browser observations; package browser tests alone are not host acceptance |
| Operational owner, support, monitoring and rollback | **Unrecorded** | Named responsibilities and tested procedures |
| Release/deployment approval and scope/expiry | **Not granted by this pack** | An actual recorded authorisation tied to this build and use |
| Residual limitations and unresolved findings | **Unrecorded** | Explicit disposition; no automatic waiver from a passing software test |

The existing package remains default-denied for clinical input. Its synchronous,
operation-specific host callback is an admission interface, not proof of patient
consent or institutional approval. Preparation does not invoke clinical admission,
change the main clinical-qualification state, issue a release or contact an EHR.
