# Evidence-integrity review receipt

For later closure and fresh combined results, see the
[qualification receipt](qualification-results.md). This record preserves the
historical local and recovery evidence at the sources identified below.

## Restoration status

**Historical local outcome:** the reproduced findings below were closed in the
pre-outage working files identified by their SHA-256 values in this receipt.
All twelve type examples passed actual Mermaid parsing and SVG/source
correspondence checks before workspace access was lost.

**Restored remote candidate: awaiting requalification.** This receipt and the
SEIPS files were recovered from the in-session patch content after the workspace
became unavailable. The attempted local receipt write was not confirmed. No
post-outage local build, test or browser result is claimed. A fresh hosted-CI run
must validate the composed remote candidate, its final exports and restored
renderer files. Historical hashes below do not certify a later composed tree.
Native-browser layout and accessibility qualification remain **pending**.

Local review closure: **2026-11-30 15:14 UTC**. Observed repository HEAD was
`3b2b9e93e0ba88602d9238d9793c8944accce774`, committed tree
`8227005511cf35a8e758fd527fbdd2f2fe57efd0`. The local review included working-file
changes, including the common metadata fix that was not yet committed. The
SHA-256 values below identify that reviewed local state, not the committed tree
alone and not the later remote restoration candidate.

Reviewer role: `method_oracles`, acting as the evidence-integrity reviewer for
the shared foundation, Bowtie, Domain Storytelling and BPMN. This reviewer also
authored specialist semantic validators and the AcciMap/STAMP/SEIPS/Swiss Cheese
wrappers. Their method implementations require the separate review assigned to
other roles; this receipt does not claim independent authorship review of them.

## Reproductions and local closure

| Finding | Reproduction and observed correction before the outage |
| --- | --- |
| **EI-B1 — parallel Bowtie assertions overlapped** | A distinct `T1 -> P1` threat-path assertion with contested status and counterevidence now produces distinct SVG paths and label rectangles. In the reproduction, the first rectangle ended at y=304.5 and the second began at y=338, a 33.5-unit gap. Both identities, labels and metadata survive. These are SVG-coordinate checks, not browser measurements. |
| **EI-B2 — invalid text produced malformed SVG** | Escaped lone-surrogate and NUL metadata are rejected. Programmatic title, description and accessibility-title values are bounded and checked for scalar text/XML validity. An escaped U+D800 YAML frontmatter title, with the body title removed, now fails before SVG generation. Safe literal markup in a frontmatter title still renders as text. See `test/metadata.test.mjs`. |
| **EI-B3 — Bowtie preprocessing lacked original-input bounds** | Oversized input is rejected before expansion. A path producing more than 256 edges fails before general graph parsing. Original UTF-8 size and expanded edge count have separate bounds. |
| **EI-B4 — accessible description was lost during parsing** | Setting the database description to `Supplied accessible description`, then parsing a valid body without `accDescr`, retains that description. The generic fallback no longer replaces it. |
| **EI-D1 — array icons changed actor symbols** | Generic Domain Storytelling input with `icon=["people"]` previously passed string coercion but drew one person. It is now rejected. Icon and viewpoint enums require scalar strings. |
| **EI-P1 — BPMN message directions contradicted event meaning** | Actual Mermaid rejects outgoing messages from start/catch events and incoming messages to end/throw events. Event endpoints require a message trigger. Positive and negative tests include supported task/pool/event pairs and the single-connection rule for supported intermediate message events. |
| **EI-Q1 — quantitative qualifications depended on supplied prose** | Without `accDescr`, XmR visibly labels a false stability declaration as exploratory and a true declaration as supplied rather than independently verified. It gives the baseline count without inventing an adequacy cutoff. ETA intrinsically labels path probabilities as conditional on the initiating event. Exact computed values remain in data attributes and the source/analysis record. |

BPMN checks were reviewed against the primary
[OMG BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/PDF),
§7.6.2 and §10.5.2–10.5.4. The subset retains pool boundaries and general
activities as message endpoints while excluding lanes and gateways. This is not
full BPMN behavioural or execution conformance.

## Source-to-render correspondence before the outage

Each definition was explicitly registered with **Mermaid 12.4.0**, parsed and
rendered through `mermaid.render` in strict mode, and the SVG parsed as XML in
JSDOM. Sorted node/edge ID sets matched the parsed model exactly, as did every
edge's endpoint IDs and the complete serialized source model. No `script`,
`foreignObject`, `image` or anchor elements appeared.

| Example | Graph nodes | Graph edges |
| --- | ---: | ---: |
| Bowtie | 8 | 6 |
| Fault tree | 4 | 3 |
| Event tree | 8 | 7 |
| Causal loop | 3 | 3 |
| XmR chart | 0 | 0 |
| FRAM | 2 | 2 |
| AcciMap | 5 | 3 |
| STAMP | 4 | 5 |
| Domain Storytelling | 8 | 6 |
| SEIPS | 8 | 7 |
| Swiss Cheese | 4 | 5 |
| BPMN | 16 | 11 |

XmR uses observation marks instead of graph nodes. Each individual mark's index
and exact value matched the supplied non-missing series. Focused renderer tests
also checked aligned moving ranges and missing gaps without bridging them.

Domain Storytelling retains shared actors and separate sentence occurrences of
work objects, with canonical IDs in the source record. Tests exercise nested
group membership, exact-instance annotations, ambiguous numeric annotation
rejection and forward/reverse continuations anchored to the work object. SEIPS
comparison occurrences remain separate. Rendering does not turn shared
fault-tree inputs or ETA history occurrences into independently quantified events.

## Verification scope and limits

Before the outage, `npm run build` and this focused command passed:

```sh
node --test test/metadata.test.mjs test/domainstorytelling.test.mjs \
  test/bpmn.test.mjs test/render-eventtree.test.mjs test/render-xmrchart.test.mjs
```

The useful evidence is the behaviour exercised: adversarial input through the
real preprocessing boundary, positive controls, typed endpoint rejection,
identity preservation and intrinsic quantitative qualifications. Test counts
alone do not demonstrate these properties. Minimal reproductions were also run
independently of those test helpers. The SEIPS suite's original discriminating
cases, including cross-view rejection, typed relation checks and actual Mermaid
rendering, are preserved in the restored `test/seips.test.mjs`; they await a fresh
run on the remote candidate.

No geometry APIs were replaced with fabricated browser measurements. SVG
coordinates and calculated text rectangles do not establish font rendering,
absence of all overlaps, keyboard access, screen-reader behaviour or zoom
usability. **Native-browser verification remains pending.** The twelve-definition
check used explicit registrations and does not certify the index/export list
that was still being integrated when the outage occurred.

No result establishes clinical findings, causal evidence, barrier effectiveness,
independent event probabilities, real-process stability, a complete STPA/CAST
analysis or an upstream Mermaid release. Status/evidence remain supplied
assertions. External registration is required.

## Pre-outage reviewed-file SHA-256 values

Paths are relative to `packages/mermaid-investigation-diagrams`. These identify
the historical reviewed source, not a later restored tree or post-outage test run.

```text
c450e015141af598cc5616830c710d6c5c89fc91cf687f9f83dd6964967e4a82  src/parser.ts
899a72e26e244de53562dc95b4e6ac371ac047c3ae7954902e921ec829a919c1  src/validate.ts
3e2d282fa0da4ec6167af04b8a74d4887e87bbdd9f3f3b797a6a8a3908390339  src/integration.ts
486e75f1b9b82817fba05c84f4662ed99bfc2d2fa89e703150a7acd48017c3a2  src/svg.ts
33c252a8bac0ab2770ed4bd2aaa7d21919df1aae5407378af1f437d621d2de1a  src/bowtie.ts
70a8afce9ba3597aaaa5c6bc2d79cf48a8f83eab97f497cbbaf9af9b1790f15d  src/renderers/bowtie.ts
5e3a2d1e86fdfcaaa292e8592896077e0931615e517243394ddb8a1f554b269e  src/domainstorytelling.ts
1af7b61e6c2041e7d9211c557d0dc71740a0d084e64cf60c9c6190ccceb5e5d8  src/renderers/domainstorytelling.ts
33cac3809036ffcbb725eef6106eccd3a2a8c0675c2d9d09a18a598a3bac7e5a  src/bpmn/index.ts
5660b847a929d090ba7dd7cf74d94ebc4baf905d06b2d114dfd161be46bb1837  src/bpmn/parser/bpmn.parser.ts
f795f4693483bbcc1d609bc3736c7ac0aa4f330ba00e6ef8241abe174b2f1403  src/bpmn/parser/bpmn.tokens.ts
567f9b18d60dba79cefaa9ee59f07219735afefc6e13d2c7e6b2b025e582dfdc  src/bpmn/run-chevrotain.ts
fde37da54d7bbe7d5aed5eed751c87aa9b59bcf696ffe3209b36c9be8d948689  src/bpmn/types.ts
820af4747983c887a5601c5577d3d331ea54c05b2aacda34b83dd9e9692b40c1  src/bpmn/renderer.ts
c9082d61e81998e36637713c524365180b51f1424d62ecec484249ccecd830a1  src/bpmn/routing.ts
27d0a880e5c350b1889a8ad0a800ebac68c7262ba811bdb389a75a5e869a06a2  src/renderers/eventtree.ts
20270efad713d959d5d70a5b97efec8799459ed0508c49abd08845ebd42cce8a  src/renderers/xmrchart.ts
40c3cf2956afa8e1e65bc3e93251cd9eb5286c2272ebc2f00e355d95ae31504d  test/metadata.test.mjs
80209cb0d1c36f05a3b484e33e04fe0e74c58c6eb7ed5bcf1936a151eb6173fb  test/domainstorytelling.test.mjs
a67c3545ad67e29d974514168a28981950803eaf02ef4fadfb5038e9dd0e7573  test/bpmn.test.mjs
3208926611034ae9d5b70a52f32a9d3473e8764e0dda90fbae7709d0297d3cd6  test/render-eventtree.test.mjs
dd07688050e9021a5d6a24ae4d7025a6387a115e6f217db706dc32bf1919dc9c  test/render-xmrchart.test.mjs
```

Historical example source hashes for the correspondence checks:

```text
84833253d9e67325e8c889ba1deb95d7b1a529ff2cf20aa24b73feee140ed466  examples/bowtie.mmd
572774876086976169a5e19863061c7fa1826f4d5b168acbda9fd203462aeda6  examples/faulttree.mmd
723b246fffefb0028dd5906c84de4c8f57eb7ec048f858e978f8bee2ae2be0b2  examples/eventtree.mmd
bf3b7945f569b67e6067338d9b170739a2d968f9b7fca8206cda149084d5bd71  examples/causalloop.mmd
b7e9eb78139ad7adfe9e0a47e7a89fa6e335c1f8ca6b0abaa65ce9b25da627a7  examples/xmrchart.mmd
b50aad030eb48b34165c9554e76adcc95a03168c1aa2b4e75e121cd416394f26  examples/fram.mmd
52fa06348fe4c0ecff9789aa7998d0c2bb280f7da1218510758d5001e58b39b5  examples/accimap.mmd
74668a7119def6ba98f5e3cd3b9b134bbd96880353939500bb1b4466630a3abc  examples/stamp.mmd
b82d59038c16b29ec56eb39e5f536942e40d1d7e5713c356cea996ed33c3bbe3  examples/domainstorytelling.mmd
1d02cc4329e8fc6672eb736aa1873d865e84e3e6b464c2a962a43f82f7e502bf  examples/seips.mmd
ac12cddeb8e00770510023a762df201b1c1c386f4385119abb28edce5726f138  examples/swisscheese.mmd
5c1f9c6db53bf6f64290bf5b905de754b4e39af4714bb229f6ac1c7d6a6db59e  examples/bpmn.mmd
```
