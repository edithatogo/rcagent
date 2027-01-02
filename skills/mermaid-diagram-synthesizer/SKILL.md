---
name: mermaid-diagram-synthesizer
description: Create, extend, audit and repair Mermaid diagram plugins in rcagent using Conductor, explicit method contracts, real parser/render tests and source-bound evidence. Use for new diagram types, reviewing existing Mermaid implementations, checking issue/PR delivery, or resuming diagram qualification. Distinguish the rcagent external-diagram profile from a Mermaid-monorepo contribution and from ordinary diagram authoring.
---

# Mermaid diagram synthesizer

Use this repository engineering skill to create and check diagram implementations.
Keep the portable `skills/rca-investigation` package unchanged. Installing this
repository skill does not install an agent plugin, publish an npm package or
make its custom keywords available in GitHub Markdown.

## Select the task and profile

1. **Audit existing implementations:** run the inventory, inspect findings, then
   execute the applicable existing gates. Read [the audit contract](references/audit-contract.md).
2. **Create or extend a type:** first test native Mermaid/profile reuse against
   the requested semantics, then follow [the creation workflow](references/creation-workflow.md).
3. **Repair a finding:** reproduce it, retain the counterexample, change only
   the owning implementation and repeat the affected gates before acceptance.
4. **Reconcile delivery:** inspect native GitHub PR merge fields and receiving
   ancestry, then update the owning issues using the checked source/PR mapping.
5. **Clinical or anatomical scope:** read the [domain-profile contract](references/domain-profile-contract.md)
   and [planned profiles](references/domain-profiles.json), then the owning
   [Track 18 programme](../../conductor/tracks/investigation-representations_20261130/clinical-medical-programme-20261231.md).
   Start with CM01 pedigree; a planned profile is not an implemented type.

Use the **rcagent v12 external-diagram profile** for existing investigation types. Its package is
`packages/mermaid-investigation-diagrams`, with Mermaid and tooling pinned by
its lockfile. Use the original **Mermaid-monorepo profile** only in a separately
verified upstream checkout with the companion harness. Read [provenance and
profile differences](references/provenance.md) before transferring evidence.

The complete original plan is carried by the separate
`.agents/workspaces/mermaid-conductor` submodule. Follow the
[workspace integration record](../../conductor/tracks/investigation-representations_20261130/mermaid-conductor-workspace-20261231.md)
to initialise its exact pin, inspect its four tracks and run its installed
doctor. Use its own task catalogue and receipts for monorepo work; the local
audit commands below continue to target the rcagent external-diagram package.
The workspace's `conductor/acceptance/20261231/` retains the original-profile
implementation results and unresolved gates. Read the integration record for
the exact remote pin and receiving status before resuming either profile.

The optional `packages/mermaid-clinical-diagrams` package implements the versioned
**pedigree-beta** plugin against pinned **Mermaid/core 13.0.0**. Schema 0.3 expands
the original subset with explicit multiple births, adoption, reproductive roles
and outcomes, condition partitions, molecular annotations, dates and hypotheses.
This is the native
stateless `DiagramPlugin` parse/layout/checked-`SvgWriter` contract, not the v12
loader/database interface. Preserve isolated parse/prepare/render results;
there is no v13 mutable `db.clear()` contract to emulate. The existing v12.4.1
package retains its own registry, lockfile and qualification.

For current pedigree maturity, load the [CM01.7–CM01.14 programme](../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/README.md),
[candidate requirements](../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/requirements.json)
and [single-publication protocol](../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/protocol.md).
Repair native measurement, ID prefixes, preprocessing and presentation gaps;
separate source preservation from notation conformance. Keep proposed standards
profiles and source-only comparisons distinct from executed qualification.
Use no more than two implementation lanes and one shared-record integrator.
All five experiments feed one paper using synthetic data and agents; no recruited
human readers or new ethics application are work items. Agent interpretation and
owner developer QA cannot establish clinical/community or human-usability claims.
Reuse the inspected Align/research-evidence interfaces only within their actual
contracts; do not invent model hashes, edition splits or clinical authority.

For pedigree, run `npm ci --ignore-scripts`, `npm run test:contracts`, `npm run test:coverage` and
`npm run check:types` inside the clinical package. Its independently pinned
hosted Chromium suite runs with `npm run test:browser`; never spoof the hosted
boundary locally. Review the [bounded symbol profile](../../packages/mermaid-clinical-diagrams/docs/symbol-profile.md),
[grammar and contract](../../packages/mermaid-clinical-diagrams/docs/pedigree-v0.md)
and [current contract increment](../../conductor/tracks/investigation-representations_20261130/pedigree-contract-completion-20270102.md).
Keep the [machine contract](../../packages/mermaid-clinical-diagrams/contract.json)
and its fixed requirement-to-handler map in
[`test/contract.test.mjs`](../../packages/mermaid-clinical-diagrams/test/contract.test.mjs)
aligned. Each capability must have exactly one requirement owner, backed by
independent positive/rejection checks or an explicit declaration guard. Test
missing and misassigned bindings; do not generate the entire expected test set
from the manifest being checked. The contract suite is included in the existing
Node gate and does not substitute for hosted browser or clinical qualification.
For distribution, also execute `npm run test:package`: it must install the real
npm-packed artifact into an isolated consumer, exercise its public entries and
retain the tarball and content-hash manifest. Repository self-imports do not
prove installability. Keep source-only evidence scripts out of the shipped
package and make shipped documentation links resolve without a checkout.
Run `npm run review:prepare` to produce the synthetic interpretation instrument;
its fixed questions, blank responses, source identities and native SVGs are
preparation evidence. Preserve the distinction between browser geometry,
recorded human interpretation and actual clinical/deployment authority.
Review the companion contracts and their independent requirement bindings when
changing either assurance path. Route the upstream proposal through existing
Mermaid #1589; first-party syntax and adoption require maintainer agreement.

Retain the [schema 0.3 expansion receipt](../../conductor/tracks/investigation-representations_20261130/pedigree-expansion-20270101.md)
as historical evidence.
Retain the [original runtime receipt](../../conductor/tracks/investigation-representations_20261130/pedigree-plugin-20261231.md)
as historical evidence. Exercise the expanded independent domain cases,
canonical/reduced interchange and operation-specific host-admission contracts;
the default plugin, CLI and example host still admit only declared synthetic
input. A clinical policy is supplied by its embedding application and cannot
be inferred from a classification string or a successful drawing test.
The eleven-entry domain registry describes the broader profile/acceptance plan;
its source-only inventory remains non-executing even when a bounded subset has
separate implementation evidence. Do not add a v13 plugin to the v12 twelve-type
catalogue or transfer execution evidence between them.

## Hydrate a bounded context

Read `AGENTS.md`, `CONSTRAINTS.md`, `conductor/index.md`, product guidelines and
the delivery workflow. Load Track 18's specification, plan, metadata and current
skill-audit context; inspect the owning issue, open PRs, Git status and current
base before writing. Preserve other workers' files and historical receipts.

Inspect the package entry point, parser/integration/standalone code, the selected
type, its renderer, examples and tests. Treat live code and the lockfile as the
compatibility evidence. Do not invent commands, dependency versions, unavailable
provider results or source paths from the earlier monorepo overlay.

Use [the implementation catalogue](references/implementation-catalogue.json)
to map the twelve existing types to source files, issues and implementation PRs.
Reconcile the catalogue against registration and actual files; a catalogue row
alone does not establish implementation or test coverage.

Keep planned domain profiles outside that twelve-type catalogue. Their source
editions, correction links, supported/unsupported semantics and acceptance cases
are inventoried separately. The profile inventory checks metadata consistency;
it never executes cases, verifies external source authority or establishes
clinical/domain acceptance.

## Audit without changing source

From the repository root, run [the audit runner](scripts/audit-implementations.mjs):

```sh
node skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs
```

This inventories source and reports execution gates as `not_run`. After installing
the package's locked dependencies with
`npm --prefix packages/mermaid-investigation-diagrams ci --ignore-scripts`, run:

```sh
node skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs \
  --execute --output quality-artifacts/mermaid-audit
```

Inside the repository's hosted GitHub Actions qualification environment, after
Chromium is provisioned, include actual browser qualification with:

```sh
node skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs \
  --execute --browser --output quality-artifacts/mermaid-audit-browser
```

Use a fresh output directory for each evidence run. `--repo` selects a different
checkout. Execution mode requires a POSIX host for supervised command cleanup;
source inventory is also available on Windows. The existing browser harness is
hosted-only; do not spoof CI environment variables to bypass that boundary.
Review executable source before running its tests; the runner executes
project code with the caller's permissions and is not a security sandbox. It
does not install dependencies, call a model or contact GitHub. Do not mix live
source edits with an execution run; a source change invalidates that run's identity.

Inspect the report and hashed logs. Missing tools, source drift, failed checks,
timeouts and unavailable browser execution cannot become passes. A source-only
inventory can succeed while browser, semantic and hosted qualification remain
unexecuted. Preserve historical hosted evidence with its original commit and date.

## Create through four scoped stages

1. **Context and contract:** identify the smallest unmet representation need;
   freeze semantics, supported/unsupported syntax, evidence states, topology,
   positive/negative synthetic fixtures and acceptance criteria in the owning
   Conductor leaf. Reuse existing native types, method profiles and shared
   source identities before adding an engine.
2. **Grammar and state:** implement or reuse production parsing and method
   validation. Preserve fresh v12 database state or isolated v13 return values,
   according to the selected runtime. Keep syntax separate from method semantics.
   Test malformed inputs, references, bounds, unknown attributes, interleaved
   definitions, v12 `clear()` where applicable and accessible metadata.
3. **Layout and integration:** use the selected runtime's public registration:
   v12 `externalDiagram`/`registerInvestigationDiagrams`, or v13 native
   `DiagramPlugin`/`registerClinicalDiagrams`. Use checked SVG primitives and the
   supplied standalone wrapper. Check actual Mermaid parse/render, repeated
   renders, exact attachment points, unsupported constructs and reading alternatives.
4. **Qualification:** exercise independent semantic/numerical oracles and the
   existing strict Node/browser gates. Record source/configuration/output hashes,
   theme/viewport and actual results. Obtain the repository's three-role agent
   review and required hosted checks before claiming receiving acceptance.

Delegate bounded grammar/layout/review tasks with explicit owned files and a
frozen contract. Use the available authorised agent workflow; no provider, model
or paid service is required. Do not activate the original overlay's provider or
Gemini bridge as a side effect of using this skill.

## Preserve evidence and authority

For pedigree, use the project-owned NSGC 2008/2022/**2025 correction** source
profile and declare the supported subset. Separate person identity, union,
genetic parentage, displayed symbol, supplied gender/assigned-sex observations
and clinical findings. Do not infer one from another. Directed ancestry cycles
are invalid; consanguineous reconnections are not automatically cycles in that
directed graph. Accept only the relationships and notation defined for the
declared schema version. New 0.3 constructs must remain rejected under 0.1/0.2;
unimplemented constructs still fail explicitly. Require independent glyph,
relationship and legend expectations. In particular, check adoption placement,
monozygotic subgroup membership without crossings through excluded branches,
explicit gestational-carrier status, and outcome-specific slash semantics.

Keep reduced-format sex and parental mappings explicit. PLINK and Phenopackets
numeric sex enums differ. Require field-specific loss reports and explicit loss
acknowledgement, and preserve canonical source beside reduced exports. Check
actual encoded byte limits. Every clinical output path, including SVG metadata,
reading alternatives and interchange, must retain the host-admission boundary.

For anatomy, name the model/version, orientation, laterality and asset provenance.
Coronary arterial segmentation, myocardial polar regions and cortical somatotopy
are separate profiles. Preserve absent/unassessed/normal distinctions, and do not
infer measured geometry, diagnosis or patient-specific vascular territories.
Check source corrections and artwork rights separately from the software licence;
use original geometry when figures cannot be adapted. Temporal profiles likewise
keep uncertain occurrence windows distinct from activity durations.

Keep observations, accounts, hypotheses, findings, recommendations, decisions,
implementation and effectiveness separate. Preserve contrary evidence, missing
values, uncertain order and source/recording/availability times. A supplied edge
or status is not independent verification of causality or effectiveness.

Keep canonical validation with its existing Python/domain owner. The general
AcciMap drawing does not replace Track 15's profile; the STAMP and BPMN subsets
do not implement complete analyses or process execution. Keep synthetic inputs
and the applicable privacy boundary, including SVG metadata and text alternatives.

Use `renderStandaloneInvestigationDiagram` or `renderStandalonePedigree` for the
corresponding supplied hosts. Raw registration does not itself apply the
standalone source/CSS/resource policy.
Check source frontmatter/directives and generated SVG, not merely escaped labels.

## Reconcile and report

Report source inventory, commands actually executed, failed/unavailable gates,
browser observations, historical evidence and GitHub receiving status separately.
Name the exact source revision and source digest; never infer a clean source
identity from HEAD while the working tree is modified.

Update each owning issue with the implementation PR, source commit, receiving
merge and audit/qualification receipt. Put a dated current-status section above
stale proposal text while preserving that history. Keep unmet canonical, method,
release and operational criteria open. Do not close every issue because twelve
renderers exist, or call the extensions native upstream features.

Follow the user's current publication/integration authority and the repository
workflow. A creation-only request does not independently authorise pushing,
messaging upstream, merging or releasing. Stop only the affected operation when
access or a reserved decision is missing; retain a concrete resumable handoff.

## Bundled resources

- `references/provenance.md` records the recovered source and the two integration profiles.
- `references/creation-workflow.md` defines the staged creation and repair workflow.
- `references/audit-contract.md` defines audit execution, evidence and failure semantics.
- `references/implementation-catalogue.json` maps the existing implementations to files and delivery records.
- `references/domain-profiles.json` inventories planned medical profiles separately from implemented types.
- `references/domain-profile-contract.md` defines versioned sources, corrections and non-executed domain acceptance cases.
- `scripts/domain-profile-inventory.mjs` validates that planning metadata without qualifying a diagram.
- `scripts/audit-implementations.mjs` performs the source inventory and optional execution gates.

