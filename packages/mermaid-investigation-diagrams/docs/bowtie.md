# Bowtie

`bowtie-beta` is implemented by this external package. Register it before calling
Mermaid. Its declarations and ordered paths retain the provisional syntax in
[Mermaid proposal #8841](https://github.com/mermaid-js/mermaid/issues/8841).
That proposal remains independently owned; this package is not upstream approval.

```js
import mermaid from 'mermaid';
import { registerInvestigationDiagrams } from '@rcagent/mermaid-investigation-diagrams';
await registerInvestigationDiagrams(mermaid);
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
const { svg } = await mermaid.render('barriers', source);
```

```text
bowtie-beta
title "Synthetic service notification"
hazard H "Notifications may be delayed"
topEvent TOP "Notification unavailable at review point"
threat T "Routing mismatch"
preventiveBarrier P "Route validation" status=unknown
mitigativeBarrier M "Alternative channel" status=unassessed
consequence C "Delayed simulated review"
threatPath T --> P --> TOP
consequencePath TOP --> M --> C
```

Exactly one hazard and one top event are required. Threat paths contain only
preventive barriers; consequence paths contain only mitigative barriers. A path
may have no barriers. Unknown references, duplicate IDs, cycles, orphan paths,
wrong-side controls and unsupported attributes fail. Shared identities denote the
same supplied control; they do not assert independence or multiply effectiveness.
Serial barriers have distinct ordered columns. Parallel relationships retain
separate lanes, IDs, labels and metadata.

Common `node`/`edge` declarations also work. Explicit edges require
`kind=threat_path`, `kind=consequence_path` or `kind=context`; a context edge can
only connect the hazard to the top event. `status`, `evidence`, `counterevidence`,
`uncertainty`, `source`, `recordedAt`, `availableAt`, `canonicalId` and `review` are
supplied annotations. They are displayed without verifying their factual claims.
Arrows show possible progression, not proof that a barrier causes an outcome.

## Rendering and readable presentation

Run `npm run render:examples` for actual Mermaid SVGs and a source/SVG hash manifest.
The SVG retains intrinsic dimensions and wraps long labels. Embed it in a
scrollable, keyboard-focusable region (for example `overflow:auto; max-width:100%`
and `tabindex="0"` on the host). Do not shrink a wide graph to fit a phone. The
SVG includes complete declaration text and accessible descriptions. Browser/font
geometry, keyboard and zoom checks are separately recorded when executed.

This is a structure/layout implementation with a synthetic fixture, not a risk
calculator, clinical finding, control-effectiveness assessment or release.
