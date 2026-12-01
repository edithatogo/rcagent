# BPMN parser provenance

The parser, lexer, syntax types and shared parse runner originate in
`filipsajdak/mermaid`, exact commit
`32b3737dc59262dd166ab258c7dc8a2c28e6df4a`, proposed in
<https://github.com/mermaid-js/mermaid/pull/8166>. The upstream implementation is
MIT-licensed; its copyright and permission notice are retained in `LICENSE`.
The independently written adapter, layout and SVG renderer use this repository's
licence. Nothing here implies upstream authorship or approval of that renderer.

`source-manifest.json` identifies each original repository path and Git blob.
The four `upstream/*.ts.txt` files preserve their exact original bytes. The BPMN
test recomputes Git's blob SHA-1 with its `blob <byte length>\0` prefix and checks
each against the manifest. These snapshots are text references, not compiled
sources.

The compiled extraction consists of:

- `../parser/bpmn.parser.ts`
- `../parser/bpmn.tokens.ts`
- `../types.ts`
- `../run-chevrotain.ts`

The extraction changes only import locations, a provenance header and strict
TypeScript safety checks. Optional properties are assigned only when present;
array accesses use guarded variables or safe defaults; missing required CST
structure raises an explicit error; lexer/parser error entries are tested for
presence before access. The lexer tokens, grammar rules, trigger table,
indentation semantics and generated-ID algorithm remain upstream's. No `any`,
compiler suppression or disabled checking was added.

The wrapper in `../index.ts` applies documented representation and resource
limits. Source bytes and XML-valid Unicode are checked before lexing; the
upstream lexer counts element/connector tokens before its visitor runs, and
the resulting model receives the semantic and text checks.
The independent renderer and connector routing in `../renderer.ts` and
`../routing.ts` do not import or copy the upstream renderer, layout pipeline or
private Mermaid APIs. `chevrotain` is an explicit runtime dependency pinned to
13.2.0, rather than an undeclared transitive dependency.

This compatibility extraction should be reviewed and removed once a released
Mermaid BPMN implementation covers the documented supported subset. It is not a
competing upstream feature proposal. Preserve this directory in source and
package distributions so the MIT notice accompanies the extracted parser.
