# Executed research-only scalability supplement

This supplement uses the existing public validation, layout, rendering and inert-SVG APIs. It adds no production code or resource-limit changes. The exact measured implementation is `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`; the prospective freeze is `e86c90f` with [freeze-scalability-v1.json](../../freeze-scalability-v1.json). It remains E3/E4 research evidence until integrated hosted E2 requirements are independently qualified.

Two separately labelled development observations at 18 people established the exploratory measurement envelope. Wide/deep validation-layout-rendering pipeline times were 59.295/120.540 ms; peak single-process RSS was 55,704/55,228 KiB. The frozen envelope used the larger observed pipeline time, quadratic scaling from 18 to 200 people and a factor of two, bounded by the existing 30-second experimental process ceiling: 29,763 ms. Memory was twice the larger pilot RSS rounded up to a whole MiB: 111,616 KiB. These are research budgets rather than new release acceptance thresholds or service guarantees. The development script's initial regexp syntax error was retained; no measurement ran before that preflight repair.

The measured design contained wide sibling families and deep single-parent ancestry chains at 10, 25, 50, 100 and 200 people, with three fresh processes per topology/size. Two additional 201-person sources were explicitly rejected by the existing `ARRAY_SIZE` diagnostic at `/persons`; rendering was not attempted for them. All 32 planned samples completed, passing 302 structural checks and 60 exploratory budget checks. The original 200-person limit and 1,048,576-code-unit decoded-JSON rendering limit remain unchanged.

| People | Wide median pipeline (ms) | Deep median pipeline (ms) | Wide largest RSS (KiB) | Deep largest RSS (KiB) |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 130.665 | 67.402 | 56,392 | 55,240 |
| 25 | 288.176 | 86.934 | 58,304 | 58,056 |
| 50 | 167.526 | 237.106 | 61,828 | 59,204 |
| 100 | 219.942 | 344.784 | 74,780 | 71,220 |
| 200 | 1,091.574 | 406.693 | 95,632 | 78,660 |

The shared execution host produced visible timing variability; no complexity law or population-performance claim is fitted. These pipeline measurements include validation, an explicit layout call and rendering's own layout call. Cold process time, each individual sample and output bytes are separately retained. The figure shows medians and observed ranges, not confidence intervals.

Large output extent remains a practical limitation despite passing finite-coordinate checks. The complete 200-person wide SVG was 83,108 by 49,694 coordinate units; the deep SVG was 680 by 110,593. These extents include the visible reading alternative. The experiment did not rasterise these large canvases or establish print readability, screen-reader usability, browser memory use or single-page fidelity. Passing source/geometry/resource checks does not establish that these extreme families are convenient to read.

Raw inputs, SVGs and process receipts are in [the hashed archive](../../evidence/scalability-v1-raw.zip). The [per-file manifest](../../evidence/scalability-v1-raw-manifest.json), [summary](../../evidence/scalability-v1/summary.json), [complete receipt](../../evidence/scalability-v1/receipt.json) and [table](../../evidence/scalability-v1/table.csv) support the claims. Run `plot.py` to reproduce the descriptive PNG/PDF/SVG figure from retained results.

To repeat the frozen run with the exact source checkout and a fresh output directory:

```sh
node measure.mjs run /path/to/exact-source frozen-config-v1.json /path/to/new-results
```

Every sample invokes the same script in its bounded `sample` mode. A different implementation revision or new budget requires a versioned freeze and new receipts, never replacement of the original results.
