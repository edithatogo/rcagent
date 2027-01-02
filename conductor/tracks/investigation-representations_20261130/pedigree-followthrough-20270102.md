# Pedigree distribution and review follow-through — 2 January 2027

## Scope and baseline

This CM01.6 increment addresses the concrete gaps found after
[PR #380](https://github.com/edithatogo/rcagent/pull/380) received pedigree 0.3.1
at `a3a3da25ccfc9b2c3b10b8c3e7d925d1856e795a`. Package **0.3.2** retains
canonical schema **0.3.0**, the 0.1/0.2 input contracts, native Mermaid/core
**13.0.0**, all 16 public API values and default-denied clinical admission.

The [bounded context](./pedigree-followthrough-context-20270102.md) records
ownership, current upstream guidance and exclusions. This receipt records local
implementation and executed checks. The introducing PR's exact Actions and merge
record, reconciled in catalogue #162, provide hosted and receiving authority;
those states are not inferred from this document.

## Gaps repaired

The 0.3.1 tarball explicitly shipped `render-examples.mjs`, but that evidence
script requires a source lockfile that npm excludes from packages. The actual
installed command failed with `ENOENT`. It now remains a documented source-only
qualification command, preserving its lockfile-bound evidence. The installed
single-file CLI remains supported. Six documentation links that pointed to
omitted tests or repository-only Conductor paths now resolve from the artifact.
The [original failure](./pedigree-followthrough-evidence-20270102/packed-0.3.1-failure.json)
and [link inventory](./pedigree-followthrough-evidence-20270102/packed-0.3.1-links.json)
are retained.

The new distribution verifier packs the real artifact, creates an isolated
consumer, seeds and checks its dependency lock, installs offline with lifecycle
scripts disabled, then exercises installed public imports, strict declarations,
canonical round trips, explicit and manifest-declared lazy registration, both
themes, standalone and native Mermaid CLI paths, and review-pack preparation.
It checks explicit overwrite refusal; a timeout, signal or spawn error cannot
count as that expected refusal. Shipped bytes, documentation links, tarball
integrity and unchanged source are independently compared.

Manifest autoload was already working: a separate audit of the actual optional
`@mermaid-js/plugin-autoload@13.0.0` produced zero warnings. A provisional detector
concern was disproved, so no detector change was made. The committed gate uses
the existing native manifest-declared lazy registration and does not silently
install or claim execution of that separate optional package.

## Contracts and clinical review preparation

The production contract retains **15 requirements and 21 capability states**.
Its companion-profile bindings are independently checked. Two companion
contracts add **five distribution requirements** and **four interpretation-review
requirements**; the fixed test registries do not derive their expected outcomes
from the declarations they check.

The original synthetic interpretation exercise provides **eight cases, 26 fixed
questions and 16 native SVGs** in default/dark themes. Its key was authored from
the supplied assertions, not production rendering, and independently reviewed.
The form leaves reviewer identity, role, date, per-case theme/host/browser/mode,
answers and comments unrecorded. The key is a separate file. The protocol
explains that production SVGs include full source/reading alternatives and that
this is not an unaided visual-symbol experiment or a clinical-validation score.
It also supplies a deployment-evidence template with actual decisions unrecorded.

The cases cover uncertainty/roles, multiple births, adoption/support, assisted
reproduction, pregnancy outcomes, condition observations, dates/history and
alternative parentage. They are distinct from the unchanged source-preservation
stress fixtures. Independent review caught a missing viewing-context field in
the initial form; blank per-case context and assertions now preserve the
observations requested by the protocol. A later cross-review caught the missing
companion-contract version assertion: missing/changed-version regressions failed
before the guard was added, then the full 477-test suite passed. The
[red log](./pedigree-followthrough-evidence-20270102/interpretation-contract-version-red.log)
retains the two failing drift cases and their parent; this was a contract-check
gap, not a production rendering failure.

## Executed local evidence

The [machine receipt](./pedigree-followthrough-evidence-20270102/local-qualification.json)
binds the checked source files and retained logs.

| Gate | Observed result |
| --- | --- |
| Full Node/coverage suite | 477 passed; zero failed, skipped, cancelled or todo |
| Production contract checks | 64 passed |
| Distribution companion checks | 29 passed |
| Interpretation companion checks | 23 passed |
| Strict public TypeScript | Passed |
| Production coverage | 99.75% lines; 98.56% branches; 98.74% functions |
| Existing floors | Unchanged: 90% lines; 85% branches; 95% functions |
| Native source examples | 24 SVGs from 12 examples; zero warnings |
| Actual installed artifact | 0.3.2; 43 files; nine verified command outcomes |
| Installed review preparation | Eight cases, 26 questions, 16 SVGs; zero warnings |
| Local browser execution | Not run: existing hosted-only boundary retained |

The actual packed artifact is **83,492 bytes**. SHA-256:
`3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee`.
The [distribution manifest](./pedigree-followthrough-evidence-20270102/distribution-manifest.json)
retains SHA-512 integrity, per-file identities, installed versions and commands.
The [interpretation receipt](./pedigree-followthrough-evidence-20270102/interpretation-receipt.json)
binds the source, actual runtime and every generated artifact.

The existing workflow now executes both new commands and retains their artifacts.
The hosted browser inventory adds 48 checks for the eight review cases across
two themes and the existing three viewport/scale projects, for **183 expected
cases**. Actual execution and receiving remain separately observed gates.

## Independent review

[Distribution cross-review](./pedigree-followthrough-evidence-20270102/distribution-cross-review.md),
[clinical preparation cross-review](./pedigree-followthrough-evidence-20270102/clinical-cross-review.md)
and [final independent source/evidence review](./pedigree-followthrough-evidence-20270102/final-independent-review.md)
record distinct engineering review roles, exact source identities, findings and
closure. The schema-version guard repair is included in the final review.
Earlier artifact hashes in the historical review sections are superseded by the
final release-boundary note. Agent review does not establish human clinical
observations, approval or maintainer acceptance.

## Upstream and external states

The [bounded proposal](../../../packages/mermaid-clinical-diagrams/docs/upstream-proposal.md)
uses existing [Mermaid #1589](https://github.com/mermaid-js/mermaid/issues/1589).
Its source example rendered successfully in both themes. The current optional
external plugin is valid; first-party adoption still needs agreement on syntax
and scope, parser/editor integration, context measurement/themes, generated
registration and upstream qualification. SVG-only output is permitted.

A live label check found umbrella #8839 has `vetting: needs human`. Under
upstream AGENTS/D965, its further update is paused for maintainer clearance.
The independent pedigree proposal/community entry must not be described as
clearance of that issue. Other Mermaid workstreams retain their owners.

The installable tarball is a qualified distribution candidate at this
pre-publication checkpoint. It has not been published to npm. The production
release capability now names that registry boundary explicitly, keeping it
separate from an actual GitHub beta release receipt.
`private: true` remains. A release needs its own actual publication and downloaded
asset verification. Clinical reviewer observations, patient-data authority,
institutional deployment and maintainer acceptance are not manufactured by
software tests or agent panels.

Public release authority already exists in [decision 20260829-004](../../decisions/20260829-004-track11-first-public-release.md): the owner authorises public releases and registry/marketplace submissions in principle after applicable current, concrete validation and publisher gates. This follow-through reuses that authority for a bounded synthetic-only GitHub beta artifact; no new account, paid service or clinical authority is implied.
