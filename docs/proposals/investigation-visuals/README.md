# Synthetic investigation-diagram proposal illustrations

This directory contains **design references**, not compiled Mermaid diagram types, clinical evidence, clinical recommendations, accepted causal models, or an operational rcagent capability. The ten SVGs are illustrative diagrams proposed under [rcagent #162](https://github.com/edithatogo/rcagent/issues/162) and its specialist child issues.

The current portable skill's twelve Mermaid templates remain separate under `skills/rca-investigation/assets/templates/mermaid/`. Do not promote these SVGs into admitted skill templates or copy their illustrative assertions into a real investigation.

## Figure register

| SVG | rcagent issue | Intended representation |
| --- | --- | --- |
| `issue-139-accimap.svg` | [#139](https://github.com/edithatogo/rcagent/issues/139) | Cross-level sociotechnical conditions and hypothesised links |
| `issue-167-seips.svg` | [#167](https://github.com/edithatogo/rcagent/issues/167) | Interacting work-system components |
| `issue-168-swiss-cheese.svg` | [#168](https://github.com/edithatogo/rcagent/issues/168) | Defence layers and possible vulnerabilities |
| `issue-169-bowtie.svg` | [#169](https://github.com/edithatogo/rcagent/issues/169) | Threat, preventive barrier, top event, mitigation and consequence |
| `issue-174-stamp.svg` | [#174](https://github.com/edithatogo/rcagent/issues/174) | Controllers, controlled process and feedback |
| `issue-175-fta.svg` | [#175](https://github.com/edithatogo/rcagent/issues/175) | Top event, Boolean gates, intermediate and basic events |
| `issue-176-eta.svg` | [#176](https://github.com/edithatogo/rcagent/issues/176) | Initiating event, conditional branch stages and outcomes |
| `issue-177-cld.svg` | [#177](https://github.com/edithatogo/rcagent/issues/177) | Signed, provisional feedback relationships |
| `issue-178-xmr.svg` | [#178](https://github.com/edithatogo/rcagent/issues/178) | Individuals and moving-range exploratory monitoring |
| `issue-179-fram.svg` | [#179](https://github.com/edithatogo/rcagent/issues/179) | Function-aspect couplings, not causal fault pathways |

## Reading the figures on a narrow screen

Use the descriptions below for a reflowing account of each diagram. They retain the relationships, uncertainties and interpretation boundaries without requiring you to read a reduced image. Open a figure only when its spatial arrangement is useful; the two-dimensional figure remains a separate visual representation. Each expandable figure also links to its original SVG for viewing at its intrinsic 1280 × 680 size with zoom or horizontal scrolling. An image fitted to a 320-pixel width is not the reading mode for its labels.

The SVG canvases are explicitly white. Their colours do not change with the surrounding page theme. The corrected footer colour, `#57687b`, has a calculated 5.72:1 contrast against white; the test uses the unrounded ratio and the 4.5:1 normal-text threshold in [WCAG 2.2, 1.4.3](https://www.w3.org/TR/2023/REC-WCAG22-20231005/#contrast-minimum). This local contrast result does not establish complete accessibility conformance. [WCAG's reflow guidance](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) permits two-dimensional scrolling for diagrams that require it; the explanatory text must remain readable without it.

### AcciMap: hypothetical links across aggregated levels

Five rows represent policy/regulation, executive/service, department/team, care delivery/technology and the patient trajectory. The corresponding example conditions are review context/target pressure, night staffing capacity, an alert-configuration decision, the EHR view/handover and a recognition-delay question. Dashed connections invite examination across these levels. They do not establish causation. These five aggregated rows are a proposal sketch, separate from the six-level profile implemented in the AcciMap workflow. A policy or executive link needs corroborating evidence before becoming a finding.

<details>
<summary>View the accimap figure</summary>

[Open the original SVG](issue-139-accimap.svg).

<table><tbody><tr><td>
<img src="issue-139-accimap.svg" width="1280" height="680" alt="Synthetic five-level AcciMap proposal with hypothetical cross-level links. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### SEIPS: work-system interactions and experience

The centre is work as done. People/team, tasks/workload, technology/EHR, the physical environment and organisation/culture surround it as work-system components. Patient and worker experience is an outcome lens alongside those components, not another interchangeable component. The lines indicate interactions to investigate. This simplified sketch does not distinguish every process/outcome relationship of a full SEIPS analysis, and no line is a verified causal mechanism.

<details>
<summary>View the seips figure</summary>

[Open the original SVG](issue-167-seips.svg).

<table><tbody><tr><td>
<img src="issue-167-seips.svg" width="1280" height="680" alt="Synthetic work-system interaction sketch with a distinct experience lens. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### Swiss Cheese: a hypothetical aligned pathway

Four defence layers are labelled design, controls, work practice and recovery. Their illustrative openings now align with the dashed hazard trajectory. The arrow reaches a hypothetical harm label only as a schematic possibility. Neither the openings nor traversal are observations, measurements or an account of an actual incident. Alignment in a drawing does not prove that a barrier failed.

<details>
<summary>View the swiss-cheese figure</summary>

[Open the original SVG](issue-168-swiss-cheese.svg).

<table><tbody><tr><td>
<img src="issue-168-swiss-cheese.svg" width="1280" height="680" alt="Four schematic defence layers with an explicitly hypothetical aligned trajectory. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### Bowtie: scenario routes and candidate controls

Two hypothetical threats, co-scheduled procedures and a transfer-segregation gap, lead towards a top event: an intravenous drug reaching an intrathecal procedure area. Separate scheduling and segregated transfer are candidate preventive controls. An independent check is shown after the top event as a candidate recovery control, before potential wrong-route harm. The shared care setting supplies hazard context. Lines are scenario routes; the control boxes are not sequential causal events. The illustration does not establish that any control existed, worked, was breached or caused an outcome.

<details>
<summary>View the bowtie figure</summary>

[Open the original SVG](issue-169-bowtie.svg).

<table><tbody><tr><td>
<img src="issue-169-bowtie.svg" width="1280" height="680" alt="Synthetic threat, top-event and consequence routes with candidate preventive and recovery controls. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### STAMP: control actions and an absent-feedback hypothesis

The clinical team provides target/weight information to an EHR titration module, which provides a dose recommendation to the controlled glycaemic process. A solid return path depicts capillary-glucose feedback from the process to the module. A separate dashed path from the module to the team denotes a hypothesised absent feedback signal, not an observed functioning channel. The dashed convention is explicitly labelled in the figure. Unsafe-control-action analysis would require separate evidence; this synthetic picture makes no finding about fault or clinician conduct.

<details>
<summary>View the stamp figure</summary>

[Open the original SVG](issue-174-stamp.svg).

<table><tbody><tr><td>
<img src="issue-174-stamp.svg" width="1280" height="680" alt="Synthetic controllers and process; a dashed return path identifies hypothesised absent feedback. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### Fault tree: simplified Boolean decomposition

The proposed top event is an incorrect order being administered. An AND gate requires both an incorrect active order and failed bedside detection within this illustrative model. Each intermediate event has an OR gate linking candidate lower-level events: dose-copy error or order-display lag; interrupted checking or a hypothesised missed check. The connections show logical decomposition, without arrowheads suggesting time or causation. Rectangles and labelled ellipses are simplified notation. The candidates are unquantified, their dependence is unknown, and no top-event probability is asserted.

<details>
<summary>View the fta figure</summary>

[Open the original SVG](issue-175-fta.svg).

<table><tbody><tr><td>
<img src="issue-175-fta.svg" width="1280" height="680" alt="Synthetic AND/OR decomposition of candidate failure events; no probability is asserted. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### Event tree: histories after a synthetic trigger

The initiating event is hypothetical respiratory decline. The first branch concerns the capnography stage. On its success path, a nurse-response branch leads to the illustrative outcomes 'no harm' or 'escalation needed'. On its failure path, a medical emergency team (MET) response branch leads to 'ICU care' or 'arrest'. These are example pathway labels, not exhaustive or inevitable clinical outcomes. Every branch is conditional on its preceding history; no probabilities or unconditional event rates are supplied, and histories must not be silently merged.

<details>
<summary>View the eta figure</summary>

[Open the original SVG](issue-176-eta.svg).

<table><tbody><tr><td>
<img src="issue-176-eta.svg" width="1280" height="680" alt="Illustrative conditional response histories after hypothetical respiratory decline. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### Causal loop: two signed hypotheses

The outer R1 loop links alert volume → alert fatigue → override frequency → adverse-event reports → alert volume. All four links are positive hypotheses, with an explicit delay on the return from reports to volume; the implied loop polarity is reinforcing. The inner B1 loop links volume → fatigue → overrides → targeted alert pruning → volume. Its review-trigger link is explicitly positive and pruning-to-volume is negative, giving a balancing polarity. R1 and B1 are proposed structures to test, not accepted causal models. A delay label supplies no measured delay duration.

<details>
<summary>View the cld figure</summary>

[Open the original SVG](issue-177-cld.svg).

<table><tbody><tr><td>
<img src="issue-177-cld.svg" width="1280" height="680" alt="Provisional reinforcing R1 and balancing B1 loops, with explicit signs and a delay. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### XmR: preserved observations and moving ranges

The individuals series is **4.2, 3.8, 4.1, 8.9, 3.5, 3.9, 4.0, 3.7, 9.2, 3.8**, expressed as illustrative rates per 1,000 bed-days. The nine successive absolute differences are **0.4, 0.3, 4.8, 5.4, 0.4, 0.1, 0.3, 5.5, 5.4**. The upper panel joins ten unchanged markers; the lower panel joins nine unchanged markers.

The means are 4.91 and approximately 2.5111. The displayed illustrative upper limits use rounded factors: 4.91 + 2.66 × 2.5111 ≈ 11.59, and 3.267 × 2.5111 ≈ 8.20. No plotted observation exceeds its displayed upper limit. The corresponding individuals lower limit is approximately −1.77 and the moving-range lower limit is zero; neither is drawn in this upper-limit schematic. See [NIST's individuals-chart definition](https://itl.nist.gov/div898/handbook/pmc/section3/pmc322.htm) for the moving-range basis. Ten points do not establish a stable baseline, and varying denominators require chart-family review. No process stability, clinical signal or valid monitoring programme is inferred.

<details>
<summary>View the xmr figure</summary>

[Open the original SVG](issue-178-xmr.svg).

<table><tbody><tr><td>
<img src="issue-178-xmr.svg" width="1280" height="680" alt="Ten synthetic observations and nine moving ranges, with repaired lines joining unchanged markers. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

### FRAM: named function-aspect endpoints

Four functions are shown: obtain history, prescribe medicine, administer medicine and reconcile medication. Every function has explicit I (input), O (output), T (time), C (control), P (precondition) and R (resource) port labels. The drawn hypothetical couplings are:

- Obtain history O → prescribe medicine I.
- Obtain history O → reconcile medication I.
- Prescribe medicine O → administer medicine C.
- Reconcile medication O → administer medicine P.

Each arrow meets its labelled source and receiving port. An unused port does not imply that a real aspect is absent or fully assessed. The port positions follow Figure 2 in [Hollnagel's 2018 FRAM handbook](https://functionalresonance.com/wp-content/uploads/2024/08/FRAM-Handbook-2018-v4.pdf). The couplings identify possible dependencies; they do not establish cause, measured performance variability or a complete FRAM analysis.

<details>
<summary>View the fram figure</summary>

[Open the original SVG](issue-179-fram.svg).

<table><tbody><tr><td>
<img src="issue-179-fram.svg" width="1280" height="680" alt="Four synthetic functions with labelled output-to-input, output-to-control and output-to-precondition couplings. The preceding description gives its relationships and limits.">
</td></tr></tbody></table>

</details>

## Validation

The repository's `tools.validate_proposal_visuals` verifies the **complete expected figure set** and checks:

- XML is well formed, with no DTD/entity declaration, script, event-handler attribute, external URI or unsupported SVG element.
- Root SVG contains an accessible image role and nonempty alternative description.
- Dimensions and basic shape coordinates are finite and within the viewBox. Polygon and polyline lists must contain complete, finite, bounded coordinate pairs.
- Tests independently match all ten/nine XmR vertices to their ordered marker centres and enforce the six corrected footers against their opaque white backgrounds.
- Local SVG marker references resolve to unique elements.
- A synthetic-data notice and a visible interpretation boundary appear.

Run from the repository root with locked development dependencies:

```sh
uv run --no-sync python -m tools.validate_proposal_visuals
uv run --no-sync python -m pytest -q tests/test_validate_proposal_visuals.py
```

**This is a source-level gate only.** It does not establish acceptable layout, complete text visibility, screen-reader reading order, contrast, mobile legibility, correct specialist notation, numerical accuracy, clinical validity or Mermaid parser support. It is not a sanitiser for arbitrary untrusted SVG inputs. Do not use this tool to approve third-party uploads.

Before merging the illustration PR, review all ten figures at 100% and 200% scale, narrow-screen presentation, and light/dark GitHub themes, then review each against its method definition, including the associated boundary case. Any unresolved notation or accessibility defect blocks visual acceptance. Preserve any uncertainty and limitations in the relevant issue.

## Integration

Only the diagram source and its acceptance checks are in scope here. Do not change the shared evidence schema, skill package/admission manifests, clinical process, Conductor track ownership, current jurisdiction packs or historical qualification evidence.

No SVG in this directory is an approved native Mermaid grammar. Cross-repository upstream discussions remain referenced from the rcagent issues, but those upstream repositories are outside this implementation branch.
