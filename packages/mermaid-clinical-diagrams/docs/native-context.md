# Native context and presentation contract

This CM01.7 increment targets the pinned Mermaid/core **13.0.0** native API.
It preserves the schema 0.3.0 canonical source, synthetic default admission and
the separate standalone host policy. Programme coordination is in
[rcagent PR #386](https://github.com/edithatogo/rcagent/pull/386).

## Native parsing

The plugin consumes Mermaid's supplied preprocessing ranges. Frontmatter and
configuration directives outside quoted pedigree strings are masked without
changing UTF-16 offsets or line breaks. Native diagnostics and statement ranges
therefore still refer to the original source. Literal directive-shaped text
inside a quoted label is retained. Mermaid itself remains responsible for its
preprocessing and configuration-resolution behaviour.

A pedigree `title` declaration is canonical supplied content. A frontmatter
`title` is not substituted into that content; it produces the explicit
`PEDIGREE_PRESENTATION_UNSUPPORTED` diagnostic. Admitted frontmatter configuration
is available through the native render context.

The direct parser and the supplied standalone CLI/browser host retain their
existing restrictions. In particular, the standalone host rejects source
frontmatter and configuration directives before initialising Mermaid.

## Measurement and drawing

Native layout calls the supplied `measurer.width()` and `measurer.metrics()` with
the resolved font family, size and regular/bold weights. Wrapping measures whole
candidate strings, preserves literal spacing and Unicode grapheme clusters, and
uses the larger regular/bold extent. Tabs retain the existing four-space display
expansion. Invalid or negative measurements and a grapheme wider than its text
box fail explicitly.

The layout stores the actual line breaks and serialisable typography. The
renderer consumes those line breaks, font metrics, baselines and line spacing;
it does not independently rewrap the ordinary labels. Native layout results
contain no measurer functions. The direct canonical-JSON renderer retains the
existing conservative monospace measurement profile.

Font size applies to ordinary labels, headers, legends and the complete reading
alternative. The supported interval is **6–64 px**. Outside that interval the
plugin reports a diagnostic and uses 14 px. Notation glyphs retain their 18 px
radius. Condition marks retain 10 px, status/proband marks 14 px, and inner
reproductive/count marks their existing bounded size. These marks inherit the
requested family; changing label size does not change the notation geometry.

The proband `P` uses the `pedigree-proband-marker` text class. Ordinary text
uses `pedigree-label`. Hosts and qualification instruments must distinguish
these roles when checking label-size settings; the proband marker retains its
14 px size and the requested font family and ink.

## Presentation support

| Native option | Behaviour |
| --- | --- |
| `fontFamily`, `themeVariables.fontFamily` | Resolved native family is used for measurement and checked SVG font attributes. |
| `themeVariables.fontSize` | Resolved size within 6–64 px affects label wrapping, baselines and overall height. |
| `theme` | `default`, `dark` and `base` use the project's qualified light/dark palette and the supported explicit overrides below. Other themes produce a diagnostic and use the default palette with supported overrides. |
| `primaryColor` | Unfilled symbol and condition-sector surface. It does not alter supplied finding status. |
| `primaryTextColor`, `textColor` | Label, legend and marker ink; `primaryTextColor` takes precedence when both are supplied. |
| `lineColor` | Relationship and glyph outlines and the filled finding surface. |
| `background` | Whole-diagram background. |
| Other theme variables | `PEDIGREE_PRESENTATION_UNSUPPORTED` with the exact variable path. |
| Custom theme CSS, available-width reflow | Explicit unsupported diagnostics; authored family layout remains intact. |

All colours and font attributes pass through the native checked SVG constructors.
The caller remains responsible for font availability and meaningful colour
contrast in custom presentation. Native output tests establish settings and
measured geometry; actual browser/font/zoom results must identify the environment
that executed them. These tests do not establish universal accessibility.

Every non-root SVG ID begins with the literal `RenderContext.idPrefix`. The
outermost SVG retains its separate `rootId`; title and description references
resolve within that drawing. Explicit distinct render IDs are still required
when a host renders the same source twice on one page.

## Type and qualification gates

The owned integration, layout and renderer implementations carry native API and
checked-writer types. The existing declaration consumer check is retained.
An additional strict JavaScript implementation check must include transitive
source; no declaration shim, ignore or scope exclusion may hide errors.

The initial native implementation check exposed shared parser, model, admission,
annotation, detector and glyph typing gaps, including the parser's inferred
return type. The integrated candidate records its repairs and complete strict
source checks separately from that historical failure. Passing only the
declaration-consumer command does not close PM-N05; both checks remain required
on the receiving source.

CM01.9 qualification follows receipt of CM01.8's versioned notation contract.
These native regressions are development conformance evidence. They are not a
completed held-out E1/E2 programme, clinical validation or publication.
