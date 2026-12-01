# Domain Storytelling

This package implements `domainstorytelling-beta` through Mermaid's public external-diagram API. The parser preserves the proposed upstream numbered-sentence syntax, instead of translating examples to flowcharts:

```text
domainstorytelling-beta
A_Customer : 01 -- "places" -> W_Order id S_Place
A_Clerk : 01 -- "checks" -> W_Order <- "updates" -- A_Customer id S_Check
annotate workobject W_Order@S_Check "Reviewed instance"
```

Repeated step numbers denote concurrent activities. `id S_...` disambiguates sentences. Actors retain shared identity, while each work object has a distinct instance within each sentence, with its original ID retained as `canonicalId`. Forward and reverse continuations stay anchored to the latest work object; a new work-object continuation advances that anchor. The initial activity must target a work object.

## Implemented notation

Actor and work-object declarations accept quoted labels and built-in icon names. Actor icons are person, people and system; object icons are document, folder, call, email, conversation and info. Each has executable SVG drawing code. External icon-pack loading is not supported and is rejected explicitly.

Named groups support block nesting and `in G_...` membership. The renderer shows context cards, parent relations and exact membership labels. It does not silently enclose a shared actor in one context when it participates in several stories. Annotations can target actors, groups, an unambiguous numbered step, a stable sentence ID or an exact `W_Object@S_Sentence` instance. Numeric annotations of a repeated step are rejected; use stable sentence IDs.

`option mode=as_done` and `option mode=as_imagined` declare the viewpoint. When omitted, the displayed viewpoint is `unspecified`; no observational status is invented. Use separate diagrams for different viewpoints. The common title, accessibility and strict metadata grammar is also available. Generic typed node/edge form is supported for programmatic authors; activities require one subject and one object/recipient connection.

See [the executable example](../examples/domainstorytelling.mmd), [semantic/parser and real-Mermaid tests](../test/domainstorytelling.test.mjs) and [layout tests](../test/render-domainstorytelling.test.mjs). Parsing, validation and SVG rendering execute locally; no diagram service or static image is required.

Design reference: [Mermaid proposal #7942](https://github.com/mermaid-js/mermaid/issues/7942). This is an independently implemented local extension, not an upstream merge or a claim of full compatibility with a pending upstream implementation. Layout configuration from that proposal is not consumed; unsupported statements fail explicitly.
