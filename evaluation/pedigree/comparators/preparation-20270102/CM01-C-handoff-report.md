# CM01 lane C — comparator preparation and executed-evidence handoff

Date: 2 January 2027, Australia/Brisbane.

Session closure and the later live-state observation are recorded in
[session-closeout.md](session-closeout.md) and [session-closeout.json](session-closeout.json).
The evidence snapshots and results below retain their original scope.

**The comparator preparation is complete and reviewed. The expanded four-priority-
comparator E3 run and full CM01.12 acceptance remain open.** This lane did not
execute a comparator or model experiment without its reserved implementation slot.
It reconciled actual E3/E5 evidence produced in the existing research lane, with
the original source identities and limitations preserved.

## Exact source and delivery identities

| Purpose | Local commit | Connector-published equivalent | Complete tree |
| --- | --- | --- | --- |
| Source/corpus/design freeze | `5a6acda428b28d53a6740da8b628a7ed99ae6ee8` | `e5e68119ca9d0dd27673e224a42f93b6c6b581eb` | `bb2c48576b3a1d9e5369da9b454e87a9ac8a00b2` |
| Reviewed packaging repair and strict-check evidence | `65bc780fa0016a7cf5bef051bcb08a142246f64e` | `21824dfdd1bb9815689e4517f18575cf41af7a06` | `3c8a3bd543e1df39af87d55573aa9467978e538b` |

Both derive from merged programme PR #386 at
`5f4bc0cffb901cb0b666224dc27ca46ec7719128`. Connector and local commit metadata
differ; complete tree equality was checked. The final delivery commit additionally
retains this report, the independent repair closures and the later E3/E5 audit.
Its exact head is recorded in the receiving PR.

D remains the sole integration/shared-record owner. No existing production source,
shared contract, dependency lock, workflow, Conductor record, Mermaid gitlink or
other lane's work was edited. The only clinical-package change beyond the new
preparation directory is its own nested `.npmignore`.

## Prepared comparison and corpus

The priority pins are [pedMermaid, pypedigree, pedigreejs and Pedixplorer](licences-and-provenance.md).
Their licences are GPL-3.0-or-later, MIT, GPL v3-or-later according to the pedigreejs
README grant (its package label is GPL-3.0), and GPL-3.0-only respectively.
Source availability, documented support and successful execution remain distinct.

The retained intake contains **54 explicitly fictional pypedigree PED files**,
all byte-identical to their pinned upstream Git blobs, with the unchanged MIT
notice and synthetic-provenance document. Total input size is **16,886 bytes**,
with **52 distinct file contents**. The source tree has 47 nonempty matching PNG
references; no external image was copied or used as clinical truth.

The narrow preparation reader accepts 53 files, retains one malformed negative
and identifies **55 family-ID instances in 24 exact topology groups**. The
already exposed trio's exclusion closure contains **11 instances**. All imported
fixtures remain development-only.

Six original candidates contain 12–17 represented people. **423** exact whole-
topology checks found no match against the checked external/consumed catalogue or
each other. **Zero are admitted as held-out cases**: CM01.9 and broader lineage
exclusions remain incomplete. The 12 historical E3 cases contribute 13 family-ID
instances to the consumed catalogue.

The prospective [design freeze](comparison-design-v1.json) contains:

- Common tasks: **6 cases × 5 tools = 30 slots**, with **90 planned attempts**.
- Complete-capability catalogue: **52 tasks × 5 tools = 260 cells**.
- All new execution outcomes: **`not_run`**.
- Separate identity/parent, graphical and loss endpoints; no omnibus ranking.
- Explicit distinction between graphical editing and text authoring, CanRisk and
  legacy BOADICEA formats, numerical phenotypes and scalar annotations, and whole-
  family selection versus within-family pruning.

The [original 92-file freeze](preparation-freeze-v1.json) is unchanged. The
[appended amendment](preparation-amendment-01.json) records the package-boundary
repair, final strict-check collection and historical header clarification.
Executable challenge cases, runtime/profile/renderer pins and independent oracles
still require an admission freeze.

## Executed preparation checks and review

| Check | Observed result |
| --- | --- |
| Python preparation tests | 10 passed; includes 2,080 graph pairs against an exhaustive permutation oracle |
| Separate acceptance replay | 10 passed; committed inventory/overlap reproduced exactly |
| Independent topology reimplementation | 55 instances / 24 identical groups / 11 trio exclusions / 423 comparisons |
| Fixture identity checks | 54/54; licence and provenance notices also match |
| Freeze integrity | 92/92 sizes and SHA-256 values match committed objects |
| Capability/common accounting | All 260 cells, 30 slots and 90 planned attempts reconcile |
| Ruff lint and formatting | Passed |
| ty | Passed |
| Strict basedpyright | Clean exit 0; zero errors, warnings or notes on both files |
| Local documentation links | 23 checked, none broken |
| Package boundary after repair | 43 entries; zero comparison files; all other entries unchanged |

The final checker environment is Python **3.14.11**, pytest **9.2.0**, Ruff
**0.17.4**, ty **0.0.108**, basedpyright **1.40.2** / pyright **1.1.414**.

Three fresh-context agents reviewed acceptance, evidence integrity and source
rights/privacy. Their [original reviews](reviews/acceptance-original.json),
[integrity findings](reviews/integrity-original.json) and
[rights/privacy finding](reviews/rights-privacy-original.json) are retained.
Separate [integrity](reviews/integrity-repair.json) and
[packaging](reviews/rights-privacy-repair.json) delta reviews close the findings
at the exact repair commit. These are correlated agent engineering reviews,
not human validation or E5 scoring observations.

## Actual E3 evidence retained

The original executed study, inspected at
`21d19dd9bed30e2a89f09c41786cf41c7e2513dd`, comprises **12 cases, 36 case/tool slots
and 108 primary attempts**.

| Tool | Common cases | Boundary cases |
| --- | --- | --- |
| rcagent 0.3.2 standalone | 6/6 pass | 6/6 pass |
| pypedigree 1.0.1 | 6/6 pass | 6/6 pass after retained scorer repair |
| ped_draw | 6/6 pass | 2/6 pass; 3 fail; 1 execution error |

The ped_draw failures concern missing children of one represented parent,
three changed displayed parent links in a multiple-parent-pair example, and
hyphens removed from six identifiers. The first-cousin case exceeded its frozen
30-second ceiling in all three attempts. The original pypedigree 10/12 outcome
was a scorer error: layout aliases were counted as new source people. The
corrected 12/12 result and the original failed attempt both remain.

This study has asymmetric graphical endpoints. It cannot establish an equivalent
full rendered-edge/status comparison or a general tool ranking.

A later [integrated applicability receipt](late-e3-reconciliation.json) at
research execution `f4e9da8038148e9af2de50a20302ac778c4392cb` reran **rcagent only**
on production `5b1849dd56059c9b2ac2d155174824d413445c43` (package 0.4.0, schema 0.3.0):
**12/12 slots passed, 36/36 cold attempts completed**. It reuses the consumed corpus;
it is neither a new independent cohort nor a new comparator result. The expanded
pedMermaid/pypedigree/pedigreejs/Pedixplorer execution remains unrun by this lane.

## Actual later E5 evidence

The existing research lane subsequently produced actual results at
**`a572f2e51c6583ac6f23a4980ad5d43857d1dbfc`**, with primary outputs frozen in
`2a28bb91794793f5cc0214f08f0e924023047d7a`. The evaluated production source is
**`5b1849dd56059c9b2ac2d155174824d413445c43`**.

Three fresh sessions reported the same exposed GPT-6 Astra Pro model family.
Eight authored families and 26 distinct closed-choice questions were allocated
across three representation conditions:

| Condition | Correct / planned exposures | Critical misreads | Abstentions / missing / invalid |
| --- | --- | --- | --- |
| Image only | 26/26 | 0/17 | 0 / 0 / 0 |
| Image plus reading alternative | 26/26 | 0/17 | 0 / 0 / 0 |
| Canonical text | 26/26 | 0/17 | 0 / 0 / 0 |
| Total | **78/78** | **0/51** | **0 / 0 / 0** |

There were zero reader retries. All three original submissions were frozen before
one unchanged deterministic scorer ran. A subsequent independent unblinded recount
and post-primary adjudication preserved every response, reference and denominator.
These are **78 repeated question exposures, not 78 independent families**.

The [late reconciliation](late-e5-reconciliation/reconciliation.json) and
[independent audit](late-e5-reconciliation/independent-audit.json) retain exact
metadata copies and source hashes. The audit verified **100/100** updated programme
manifest entries, **45/45** E5 entries, **17/17** primary-freeze entries, **3/3**
original submissions and **13/13** derived outputs. All 17 primary files and eight
method objects remain unchanged from their respective freezes.

Material limitations remain:

- Image opening for 16 image-case exposures is supported by reader/session
  attestations. Independently exportable raw image-tool calls and complete
  filesystem/blinding-adherence verification are unavailable.
- Backend revision, sampling and reasoning configuration are unexposed.
- The images include substantial labels and a legend. This does not isolate
  glyph recognition or visual edge tracing.
- All conditions reached the instrument ceiling. Zero observed differences do
  not establish equivalence, superiority or a population error rate.
- The adjudication record is temporally separate, but does not identify a distinct
  adjudicator model/session. One identified unblinded post-primary reviewer is
  evidenced; three additional independent scoring panels are not.
- The inspected admission record does not bind accepted CM01.9/10 receipts, C's
  slot allocation, or a full E3/E5/CM01.9 template-lineage audit.

C did not run a duplicate reader or scorer. Its coordinator inspected the
post-primary unblinded review after response freezing and is therefore unsuitable
as a future blinded reader of these cases. The original zero-submission snapshot
remains an accurate historical observation, with this later result appended.

## Failures preserved and remaining gates

The [failure account](verification/session-failures.json) retains the incorrect
59-instance/25-group initial inventory, strict-check collection timeouts, 12
upstream trailing-tab whitespace findings, and the package-boundary defect.
Upstream tabs were preserved because they encode empty fields. The strict
collection window increased to 120 seconds without changing source or type rules.
The package repair excluded only this research directory; earlier failures remain.

The E5 source also preserves a pre-exposure crop-geometry defect, a development
scorer failure and the first raster run's missing stderr-file receipt. The later
successful run does not reconstruct the missing original file.

Remaining receiving work is concrete:

1. D allocates a released implementation slot and supplies accepted CM01.9/10
   identities and the authoritative CM01.8 contract. Both CM01.11 and CM01.12
   explicitly depend on CM01.9/10 in the programme.
2. Reconcile the complete consumed/generator/template-lineage catalogue, including
   the existing E3/E5 corpus, before prospective held-out admission.
3. Freeze executable case/profile/runtime/oracle bindings; execute and account for
   the expanded priority-comparator comparison.
4. Reconcile existing E5 scoring/adjudicator identity and trace limitations with
   PM-R01/02. Preserve the bounded observations even if full acceptance is withheld.
5. D receives the source-bound E3/E5 receipts through the compatible evidence
   adapter and combines E1–E5 in **one** manuscript/supplement.

No new recruited participants, real-family data, ethics application or paid
provider was used. Source publication, protected merge, package release,
manuscript submission and clinical deployment remain distinct states.
