# Mermaid skill integration context

## Purpose, source and authority

On 2 December 2026 (Australia/Brisbane client date), the owner asked to integrate
the Mermaid plugin/extension-creation skill from the earlier chat, update it to
check existing implementations, reconcile GitHub issue/commit/PR references and
consider additional safety/incident-investigation diagrams.

Base: `e7457040a0ad3bc63e7ee6fd16c07ceb856ad024` on `master`.
Branch: `feat/mermaid-skill-audit-20261202`. Recheck master and open PR ownership
before publication/integration. At preflight, open #230–233 and #237 owned
separate evidence adapters; no open Mermaid-skill lane was observed.

## Fit and reuse

The original `mermaid-conductor-T01-04.bundle` contains the skill at source
`106c7227e9cec62bf9dd0b83e92bcfe063bc0a13`. Its monorepo harness assumes paths,
providers and gates that do not belong to rcagent. Adapt the skill's staged
creation and evidence discipline to the existing external-diagram package.
Reuse its locked Node/browser checks instead of introducing another parser,
renderer, dependency manager, provider or canonical schema. See the skill's
[provenance](../../../skills/mermaid-diagram-synthesizer/references/provenance.md).

The audit checks actual file/registry/catalogue consistency and can execute
existing commands. It must not turn a source inventory or historical test result
into fresh execution, native upstream support or operational qualification.

## Owned files and exclusions

Own the new `skills/mermaid-diagram-synthesizer/`, its package test and audit
commands, the existing hosted browser job's audit invocation and receipt upload,
narrow navigation/current-status documentation, and this Track 18
increment's records. Root owns integration, GitHub issue updates and receiving.
The implementation worker owns only the audit script/catalogue/test/package
commands. Separate reviewers assess acceptance, evidence integrity and safety.

Keep the portable investigation skill, canonical schemas, admitted templates,
existing diagram behavior, dependency locks, underlying gate commands, thresholds, protections
and other adapter lanes unchanged. Use existing synthetic/public inputs. No
model/provider calls, private cases, new diagram engines, upstream messages,
release, marketplace installation or deployment are in this increment.

The hosted browser job now invokes the same existing gates through the audit
runner and uploads its source-bound receipt. This narrow wiring change exercises
the new audit's actual browser path and reviewed process/output handling; it
does not weaken the browser suite, change thresholds or permit local navigation.

## Reading and checks

Load repository instructions, this track's spec/plan/metadata, the original
skill, package README, public entry point, tests and receiving records. Inspect
only affected type details as needed; target a 12,000-word active context.

Validate skill frontmatter/resources with both the skill-creator validator and
`tools.validate_skill`, run `tools.validate_repository`, check local links and
the scoped diff. Run the added negative audit tests, then the audit's actual
coverage/type/example checks and browser gate where available. Use the locked
repository validation and required hosted checks. Record failures/limitations;
test discovery and blocked browser launch are not passes.

## Acceptance and rollback

Require complete twelve-type source inventory, discriminating negative tests,
source-bound executed reports, explicit not-run states, three-role source review,
actual issue readback and ordinary protected receiving evidence. Keep canonical
IR03–12 open. Additional diagram assessment is a proposal with sources and owner
mapping, not a new implementation claim.

Revert the isolated skill/tooling increment and its navigation links to remove
the change. Preserve all previous sources, tests, receipts and issue history.
