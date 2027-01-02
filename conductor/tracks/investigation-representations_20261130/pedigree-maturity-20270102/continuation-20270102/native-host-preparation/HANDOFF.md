# PM-T03 reconciliation against received native fixes

Input `7495672192d0c0c5fea158e988b7a18858b330bf`; output `50797dd556dde21d4e0ff389a85082dbf3df7b00`; tree `f7cdabc5461aaf2955503a12354542c9e9087ccf`.
Only `test/browser/native-presentation.spec.mjs` changes. The native host helper,
three preceding browser files and Playwright configuration are byte-identical
to the input. D's native prepare, root ARIA, CSS family/zoom and print-scope
corrections are preserved. All 14 pre-existing assertion lines remain.

The delta adds the previously reviewed actual browser/Playwright/Node/OS/DPR and
viewport receipts, genuine GitHub identifiers when available, Chromium platform
font records from CDP, and screen-to-intrinsic SVG scale measurements. Requested
CSS families remain separate from measured platform families. No font-file
identity, browser zoom, physical print or human usability claim is introduced.

The initial three-way application encountered four overlapping hunks where D
already held a subset of the old proposal. The conflict diff is retained. Each
resolved target is the reviewed superset; the final native-test Git blob is
`3f9ae3af7b50f3e4b41f8d97be472a294c00d76f`, matching the earlier complete proposal.
The helper required no edit. The amendment was recorded before local validation.

Five actual command receipts pass: two syntax checks, seven synthetic CDP checker
groups, Playwright discovery and Git whitespace/error checking. Discovery lists
225 cases in four files: 183 preceding cases and 42 native cases. These are planned
cases, not executed browser results. No browser, server or hosted workflow was
launched; no hosted environment variable was supplied or spoofed.

Root remains receiving integrator. Apply/cherry-pick the one-file delta if the
receiving native-test blob differs; retain the evidence and independently review
the final combination before the applicable hosted workflow. PM-T03 remains open
until actual final-source browser results and host/font/scale attachments pass.

PM-T01 heldout preparation remains untouched by this browser task.
