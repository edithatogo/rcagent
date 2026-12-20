# IR07 — source-linked temporal and decision-time views

Source/provenance date: **21 December 2026, Australia/Brisbane**. The filename
retains the programme task's 20261220 suffix. Track
`investigation-representations_20261130`; issue
[#171](https://github.com/edithatogo/rcagent/issues/171); catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162).

This increment is a thin display adapter over the existing D2 chronology and
D3 recipient/cutoff contracts. It reuses their source verification and partial
order, the common native Mermaid flowchart serializer, the canonical view
envelope and the current strict browser host. It adds no temporal reasoner,
extraction system, graph engine, timezone conversion, schema registry or
decision/action workflow.

## Method sources, ownership and limits

The representation coordinator verified these primary-source pages on 21 December
2026 in Australia/Brisbane:

| Source | Bounded use |
| --- | --- |
| [ISO 24617-1:2012](https://www.iso.org/standard/37331.html) | Edition 1, January 2012, confirmed 2023; catalogue/abstract only. Temporal annotation is a distinct task. The full standard was not inspected and ISO conformance is not claimed. |
| [FHIR R5 Provenance](https://hl7.org/fhir/R5/provenance.html) | Permanent R5 v5.0.0 resource distinguishes activity occurrence from when provenance was recorded, and retains source/entity/version assertions. This adapter is not a FHIR implementation. |
| [FHIR R5 AuditEvent](https://hl7.org/fhir/R5/auditevent.html) | Permanent R5 v5.0.0 resource distinguishes event occurrence from recording. Neither that distinction nor source provenance proves that a recipient read or understood information. |

The authoritative implementation seams for this increment are the existing
[D2 contract](https://github.com/edithatogo/rcagent/blob/d67809c75f63098746b282b7cbc45c784ffc74ee/conductor/tracks/frontier-assurance_20261113/faw09-d2-contract.md)
and
[D3 contract](https://github.com/edithatogo/rcagent/blob/d67809c75f63098746b282b7cbc45c784ffc74ee/conductor/tracks/frontier-assurance_20261113/faw10-d3-contract.md).
Their source assertions and explicit uncertainty take precedence over broad
"factual sequence" language in the older timeline investigation guide. Source
bytes can be verified without proving an occurrence, a claim's truth, semantic
entailment, causation or effective action.

Inspected source identity at unchanged master
`d67809c75f63098746b282b7cbc45c784ffc74ee`:

| File | Git blob |
| --- | --- |
| `tools/faw09_d2_timeline.py` | `4e689a9145e1b25fc68b521aa052508d078f195b` |
| `tools/faw09_d2_clock.py` | `7c29b3a6e0ce2dbe1fd75ccbe869f7aaab1a435b` |
| `tools/faw10_d3_decision_view.py` | `b6bd187cbc81c3d42eb398fdd49a0bd5e7939623` |
| `tests/fixtures/faw09_independent/d2_oracle.json` | `0585c202c431b87f1e2d078d1834d5c220c9c98e` |

Tracks 12/13 retain temporal semantics and admission ownership. Track 18 owns
this display leaf. PR [#308](https://github.com/edithatogo/rcagent/pull/308),
inspected at `192d37c6a96fbeac91ecc74e247f011e22d7e47d`, owns
`temporal_dataset_admission` and `timeline_analysis` plus their tests and
receipts; none of its 72 changed paths overlap these D2/D3 or Mermaid files.
Controlled narrative linkage can feed D2 only after its own verification;
this adapter does not duplicate it or claim general language extraction.

## Public admission and external-source replay

```python
project_timeline(timeline_input, *, data_class="generated_synthetic")
project_decision_time(decision_input, packet, *, data_class="generated_synthetic")

verify_timeline_view(timeline_input, view, *, data_class="generated_synthetic")
verify_decision_time_view(
    decision_input, packet, view, *, data_class="generated_synthetic"
)
```

Only the explicit generated-synthetic declaration is admitted. D2/D3 retain
their exact permitted-view fields and source-validation limits. The adapter
performs no filesystem, network, model, clock, transmission or action operation.
A synthetic declaration is not a de-identification proof or real-record access
authority.

The retrospective function freshly calls `assemble_timeline()`. The
decision function calls public `render_decision_packet(decision_input, packet)`,
parses its returned canonical JSON, and passes only that replayed packet to
the shared internal renderer. The raw request is not passed further. No
private D3 API, full-input receipt, entitlement ledger, full-case fingerprint
or raw-source enrichment is used.

The external-input verifiers repeat the same public admission path and compare
the complete canonical view. An embedded reading or a recomputed envelope
checksum cannot independently establish source admission or actor entitlement.
Forged, stale, cross-recipient or cross-cutoff packets are rejected. Public
projection failures use fixed generic messages, without source-specific
identifiers or an exposed exception cause.

## Smallest representation contract

| View | Method | Profile | Scope kind |
| --- | --- | --- | --- |
| Retrospective | `timeline` | `d2-partial-order-1` | `retrospective` |
| Decision-time | `decision_time` | `d3-decision-time-1` | `decision_time` |

Both use the existing `investigation-view-1` envelope and native
`flowchart TB`. Reading fields are:

- `scope`: kind, case ID, recipient ID and cutoff; recipient/cutoff are null
  for the retrospective profile.
- `verified_observation`: the complete freshly admitted D2 observation or
  public replayed D3 packet, with no raw input embedded.
- `bindings`: generated node ID, `event` or `status` kind, event ID,
  admitted event binding ID and complete display label.
- `relationships`: generated edge ID, generated endpoints, admitted event
  endpoints, original edge kind/support IDs and complete meaning.
- `clock_detail_scope`: `source_assertions` for D2, `summary_only` for D3.
- `fingerprint_scope=admitted_observation` and
  `presentation_order_is_temporal_evidence=false`.

`record_fingerprint` binds the admitted observation, not an unrestricted
canonical record. `input_fingerprint` binds that same observation and the fixed
profile. The common `view_fingerprint` binds the generated source, exact
`reading_json` bytes and envelope metadata. These are replay/consistency
identifiers, not signatures, access credentials or factual verification.

Labels preserve full event text, source version, UTF-8 coordinates, source
hash, event binding and separate occurrence/recording/availability summaries.
Retrospective labels additionally retain original clock expressions, source
references, interpretations, local/UTC alternatives, precision, timezone and
amendment state. Reading retains all original admitted structures.

## Temporal semantics that remain unchanged

D2 verifies exact zero-based, half-open UTF-8 source spans. Its event linkage,
clock roles and precedence associations are supplied synthetic annotations.
Every event retains occurrence time, recording time and a separate summary
for each declared recipient's availability. No clock domain substitutes for
another, and no universal inequality among those clocks is assumed.

Preserve summary status, reasons, all/active assertion IDs, disagreement and
every UTC alternative. Missing assertions, explicit unknown, conflicting
accounts and unresolved assertions remain distinct. A known-plus-unknown
active account remains unresolved; the known account is not silently selected.

D2's inclusive second-resolution windows describe possible times of a single
reported occurrence, not activity durations. Alternatives are not averaged,
collapsed into a hull or pruned to invent extra order. Equal reported seconds
mean `same_reported_time`, not physical simultaneity. Overlap or touching
does not establish precedence. A named timezone leaves local values and
`named_timezone_unresolved`; the baseline neither classifies named-zone
DST folds/gaps nor chooses an offset using the runtime database. Explicit
offset alternatives remain separate.

Only D2's admitted direct `edges` are drawn, with `asserted` or `interval`
kind and support IDs. The full unordered `pairs` table remains in reading,
including transitive support, unknown relations and inconsistency. An A→C
transitive pair never invents a direct A→C assertion. A self-cycle remains a
direct edge even though there are no unordered pairs. Inconsistent results
retain their cycles/infeasible IDs and null display order, visibly declining
an accepted ordering. Deterministic layout never establishes chronology.

Explicit amendments retain both source assertions and supersession state.
A higher source version alone does not supersede an earlier assertion.
No path, handover, actor intention, causal relationship, elapsed clinical
interval, risk or action authority is inferred.

## Decision-time boundary and noninterference

D3 first verifies full input integrity privately, projects entitled source
versions at the declared recipient/cutoff, checks eligible events, then rebuilds
chronology using only visible events. This adapter does not alter that process.

All exported diagram source, labels, accessible metadata, reading, counts,
ordering and fingerprints derive solely from the replayed packet plus fixed
profile constants. A uniform generic failure does not reveal a hidden source
ID, event ID or exclusion reason.

The noninterference comparison is between **integrity-valid** requests with
the same admitted packet: changes confined to unentitled/future source versions,
their events, labels, clocks, relations or amendments must leave the complete
view unchanged. Invalid hidden input can still fail full integrity admission;
the contract does not promise identical success for invalid cases.

Entitlement is to an entire immutable source version. D3 exports verified
event spans with their whole-source hashes and binding IDs. Changing an
already entitled version's bytes, including unquoted bytes, can change these
bindings and the view. That is outside the noninterference equivalence.
Per-span secrecy is not established, and source hashes are not removed or
misrepresented as hashes of the displayed quote alone.

The packet exports clock summaries/support IDs but not original local
timezone/precision or clock/relation/amendment source detail. Decision views
state this summary-only boundary and never consult raw inputs to fill it.
Availability is supplied entitlement metadata, not proof of delivery, reading,
comprehension or successful handover. Event kinds and speaker roles are supplied
labels, not automatic semantic verification.

Both no-entitled-source and no-eligible-event packets retain zero events,
zero event count, empty edges/pairs and the supplied concern status. The common
flowchart's required node is a presentation-only `status` binding with null
event/binding IDs. It is not a sentinel source, clock or event.
`not_documented_at_cutoff` describes this recipient/cutoff packet; it does
not establish that no concern existed or was reported.

## Native route, bounds and acceptance fixtures

Native flowchart expresses explicitly supplied partial-order edges while
retaining unknown/conflicting timing in labels and reading. A standard
timeline, Gantt duration or sequence layout would require additional order,
duration or participant meaning not supplied by this contract. No custom
extension is required.

Existing D2 bounds remain: at most 16 events, 32 clocks, 32 relations, 16
amendments and 64 domain spans, with 32 source versions of at most 65,536 UTF-8
bytes each. The common view still enforces complete labels of at most 4,096
code points, 262,144 source bytes, bounded JSON and a 2 MiB envelope.
The common 160-node cap is not a reachable D2 event-count qualification claim.
Overflow fails without shortening source text or dropping contrary evidence.

The new test module exposes `fixture(name)`, producing actual admitted views:

| Name | Input and discriminating purpose |
| --- | --- |
| `timeline_partial_order` | Frozen independent `asserted-transitive-closure`: A→B/B→C direct edges, A/C transitive pair only. |
| `timeline_uncertainty` | Frozen independent `conflicting-event-accounts`: full conflicting occurrence alternatives. |
| `timeline_inconsistent` | Frozen independent `self-cycle`: one self-edge, no pairs, inconsistent/null display order. |
| `decision_time` | Existing D3 regression `case_input()` fixture, recipient rn-a at 10:00 UTC; later/other-recipient data omitted. |
| `decision_time_empty` | Same existing D3 input, recipient rn-b at that cutoff; status-only view and zero events. |

The frozen independent D2 oracle has 34 cases and SHA-256
`dd3947ac70d54ccb5436040b1a190e19bba4f5b657a7b4781574eac76be13b92`.
Tests compare literal expected clock interpretations/summaries, direct edges,
all pairs and consistency without generating expected values from D2.
UTF-8/CRLF span identity and unchanged raw input are checked. Separate regression
controls cover transitive-only pairs, self-cycles, named DST uncertainty,
all three clock roles, stale/scope-swapped packets, generic errors, all five
fixtures, two equivalent empty decision forms, absent versus unresolved
recording, unknown occurrence versus outcome/appraisal, bounded failures and
rehashing of forged views.

Whole-view noninterference covers valid future-source text/clock/label changes,
other-recipient metadata, added/removed events, future cycles/amendments and
input permutations. A bounded Hypothesis property varies valid future UTF-8
text and compares the entire envelope. Positive controls change visible
assertions, advance cutoff or change already entitled unquoted bytes.

## Execution and handoff receipt

Authoring is scoped to the new producer, tests and this contract. Shared
D2/D3 files, registries, schemas, portable guides, dependencies and browser
guards remain unchanged. The representation coordinator owns generated fixture
publication, actual Mermaid consumers, hosted browser work, PRs and receiving.

Initial source lint findings were corrected. The author ran Ruff, formatting
and AST syntax checks, then paused for coordinator-owned execution. The
temporary execution environment restored existing locked Hypothesis 6.170.28
and sortedcontainers 2.4.0 from the exact wheel URLs and SHA-256 values in
master's `uv.lock`; repository dependencies were not changed. The unchanged
D3 regression helper and its import closure were restored from the same
master. This focused environment is not the complete locked repository
environment.

Actual execution on 21 December 2026:

| Executed scope | Result |
| --- | --- |
| Initial focused Python suite | 89 passed in 4.96 seconds; inherited AnyIO deprecation warning |
| Included Hypothesis property | 20 passing, 0 failing, 0 invalid generated cases; maximum 20 |
| Repaired resource-boundary cases | 2 passed in 0.42 seconds, replacing two cases within the 89-case suite |
| Actual native Mermaid consumers | 6 passed in 3.193 seconds; complete literal labels, direct edges, transitive-only pair, conflicting clocks, self-cycle and scoped empty view |
| Static checks | Ruff lint/format, ty and basedpyright passed; Node/browser consumer syntax passed |

Coordinator review found that the original event-overflow case also left an
old relation pointing to a removed event. The repaired case first projects
16 valid event declarations, then adds the 17th with no other invalid
reference. The source-size arm now projects exactly 65,536 UTF-8 bytes using
unquoted multibyte filler, while character count remains below that limit;
one additional ASCII byte is then rejected with source/span hashes intact.
Production and consumer fixtures were unchanged. These focused rechecks are
not extra distinct tests.

The required committed fixtures are compared in Python against actual
`fixture(name)` output, with complete canonical-byte equality; missing files
or drift fail without a skip or fallback.

| Committed fixture | Bytes | SHA-256 |
| --- | ---: | --- |
| `timeline_partial_order.json` | 25608 | `8c75e8c99174a1f4d329df15e748a257c2689d56f69b269f902ca0749dde7aa8` |
| `timeline_uncertainty.json` | 27752 | `03719b806899bad42e5ae1e7ebcebec19a1fca402d0526d57e77e2e822eebf6a` |
| `timeline_inconsistent.json` | 11757 | `e831ab6714003049fa298576fda7b9aee825c28e3fb26b86d30720eb11be3a6d` |
| `decision_time.json` | 12581 | `c405bd011866fb7b26e53e56a4189180dfb0f528f400426f7295de0d7d96b942` |
| `decision_time_empty.json` | 5747 | `fb0bb9f15ec3bf8d1aadcacbcc0d0443f5356409512e530c7ce602204b0b8080` |

The producer SHA-256 is
`a2a49714d7119b27cc557f0c7fac6fe2ebae4ea5df0a643d954bdcc81b37b4e1`
(12,372 bytes). The repaired test SHA-256 is
`6a71275bb9b3ae2b4b173ca84635fb3cddb37e276622e31dab360d33931418c2`
(29,590 bytes).

Dedicated hosted-browser assertions cover all five required fixtures in light
and dark themes, complete visible labels, bound metadata and accessible
reading, keyboard focus, empty status meaning and absence of known hidden
synthetic markers across DOM/SVG/source/reading. The common canonical lane
retains genuine geometry, contrast, narrow/zoom and export-reimport checks.
Those browser assertions are authored and syntax-checked, **not executed**.

Three independent source roles—method/evidence, safety/evidence and
acceptance/maintainability—approved candidate
`9e099887dd4743a858976d9cb76523792a3e88af` (tree
`bee1b3b9a56330549321e4316a82edb8f0d7c265`). Each checked the immutable ten-file candidate;
no remaining source finding was identified. Reviewers inspected source and
evidence but did not execute tests. These are separate review roles, not
independent model families or human clinical validation.

This receipt-only closure releases the source implementation slot to IR08.
Genuine hosted-browser qualification and applicable full-repository gates
remain open. No issue closure, clinical or operational validity is claimed.
Integration, merging, release and accountable decisions remain with their
existing owners.
