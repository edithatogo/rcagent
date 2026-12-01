# Receiving advisory review

## Reviewed boundary

This is a source-context review of the unchanged Qodana rule findings from the
complete receiving candidate after the Mermaid resource repair and concrete
test-signature compatibility repair. The scanner completed 285/285 tracked
Python/JavaScript/TypeScript targets with zero analysis errors/skips. Completion
is separate from the **174 advisory matches**: 136 Python and 38 JavaScript /
TypeScript. No finding was suppressed or removed from the scanner result.

The integration reviewer read the grouped report and each non-test source
boundary. The engine, rule bundle, inventory selection, strict receipt checks and
advisory policy remain unchanged. This review is not a claim that the scanner
proves absence of vulnerabilities, nor a residual-risk waiver for a confirmed
vulnerability. The separately reproduced source-supplied Mermaid CSS defect is
fixed and tested in [the resource repair](../../../packages/mermaid-investigation-diagrams/docs/external-resource-repair-20261201.md).

## Python findings

| Matches | Current source and disposition |
|---|---|
| 128 assertion matches | `tests/`, the synthetic `tests/prospective_fixture_types.py` helpers and `quality/preview-tests/` use assertions as tests. They are not production input-validation guards. No test is removed and optimized Python is not substituted for the normal test run. |
| 1 subprocess match | `quality/preview-tests/test_validation_scope.py` invokes fixed Git argument vectors in a temporary synthetic checkout, without a command shell. This does not expose an arbitrary command endpoint. |
| 2 XML matches in tests | `tests/test_validate_proposal_visuals.py` parses controlled synthetic SVG fixtures. These are fixture assertions, not a general XML ingestion path. |
| 1 historical JUnit XML match | `quality/testmon_shadow.py` bounds the local report to 16 MiB and rejects the checked declaration bytes before parsing. The documented historical reader is not used for native shadow qualification. Its local test-report scope does not establish a general untrusted-XML parser guarantee. |
| 1 research URL match | `research/evidence/sax-patient-complaints/download_originals.py` is a local source-acquisition script; its current caller iterates the literal publisher HTTPS `SOURCES` list and bounds bytes/time. There is no externally supplied URL option in this command. The helper alone is not a general URL allowlist. |
| 1 SQL match | `tools/retrieval_system.py` admits interpolated filter identifiers from an explicit six-key set; query/filter values, compartment and limit remain bound SQL parameters. |
| 1 production SVG XML match | `tools/validate_proposal_visuals.py` rejects DOCTYPE, ENTITY and XML stylesheet declarations before parsing the checked-in synthetic proposal SVGs. Its fixture scope and validation are preserved. |
| 1 distribution URL match | `tools/verify_distribution_sources.py` is called with the fixed HTTPS source list, retains a timeout and checks the resulting scheme. This does not qualify arbitrary caller-supplied URLs. |

The last three findings are also the portable Python supplement's three advisory
matches; their source is unchanged from receiving master. Existing focused
controls and their outcome are recorded in the compatibility receipt. Findings
remain available for future reviews if a caller or input boundary changes.

## JavaScript / TypeScript findings

| Matches | Current source and disposition |
|---|---|
| 32 filesystem-path matches | Twenty-one occur in synthetic package tests. The remaining eleven are in browser asset building/serving and example rendering: roots derive from fixed `import.meta.url` paths, fixture names match the declared filename pattern, and the loopback fixture server serves only the enumerated asset set. A request pathname is not passed through as an unrestricted filesystem path. |
| 2 timing-comparison matches | Both identify `pass === model.nodes.length` in the fault-tree layout's bounded cycle check. These are public graph/iteration counts, not credentials or other secret comparisons. |
| 1 HTML-construction match | `src/standalone.ts` parses the generated SVG into a detached SVG document and validates the expected element/attribute/CSS vocabulary before the supplied host saves or mounts it. Source configuration is rejected before Mermaid processing. This is the repaired standalone boundary, not arbitrary third-party registration. |
| 3 DOM insertion matches | These occur in `test/examples.test.mjs` and `test/metadata.test.mjs`, which inspect synthetic fixtures in jsdom. Their test setup does not enable script execution or resource fetching. Actual supplied-host insertion uses the validated wrapper output. |

Independent acceptance/safety review of the resource-repair source is separate
from its author. Hosted browser checks must still execute on the final published
candidate; jsdom and test discovery are not browser or network-isolation proof.

## Additional checks and limits

The optional Offline AI workflow is configured with `enforce_ai: false` on a
labelled self-hosted runner. Its queued state is **unexecuted evidence**, not a
pass. The repository's enforced branch checks and the wider Quality, privacy,
diagram/browser and source-analysis gates remain applicable; none are disabled.
This source-context disposition does not turn queued optional work into a scan.

The exact receiving commit/tree, final hosted runs and observed merge outcome
belong in PR #211. Reviewer class is agent; shared context and unavailable exact
model build identifiers limit independence. No clinical, deployment or public
release qualification follows from this review.
