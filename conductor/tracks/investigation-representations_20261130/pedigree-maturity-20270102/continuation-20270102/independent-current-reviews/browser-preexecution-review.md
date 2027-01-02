# PM-T03 bounded pre-execution review

## Decision

**Accepted for execution through the existing GitHub Actions workflow.** This is acceptance of the one-file observed-host/font/scale instrumentation patch, not acceptance of a browser result or completion of PM-T03. The existing hosted-only boundary must remain intact. No local browser execution, spoofed CI flags, substitute browser revision, or reduced case inventory is approved by this review.

Reviewed input: `7495672192d0c0c5fea158e988b7a18858b330bf`.

Reviewed patch: `50797dd556dde21d4e0ff389a85082dbf3df7b00`.

The only changed source path is `packages/mermaid-clinical-diagrams/test/browser/native-presentation.spec.mjs`, SHA-256 `5caec82850ec2a090be6a07f45084c37da065e5ef2eed552563edb8fdcbd89e5`. All **14 pre-existing assertion lines** are retained. The host helper, Playwright configuration and three preceding browser files agree byte-for-byte with the input. All **19** files in the supplied evidence manifest independently rehash successfully. The current receiving test file matches the reviewed Git blob.

## Instrument and scope review

The patch records actual browser engine/version, Playwright/Node/OS identities, viewport, DPR, visual-viewport observations and genuine GitHub identifiers when supplied. Requested CSS families are separate from Chromium CDP platform-font observations. Direct text-bearing elements are inventoried through both DOM and CDP; disagreement or missing font evidence causes failure. CDP sessions detach on success, inventory mismatch and measurement error.

CSS zoom is explicitly distinguished from native browser zoom. Screen dimensions are compared with intrinsic SVG dimensions using the frozen absolute ratio tolerance of `0.01`. These checks add evidence without weakening existing contrast, clipping, overflow, source-metadata, root ARIA or local-reference requirements. Screen and print observations are retained before semantic assertions. Print claims remain limited to DOM/source/intrinsic SVG invariance in Chromium print media; physical printing, PDF pagination and scrolling-host print visibility remain unqualified.

The fixed inventory remains **225 planned cases: 183 preceding cases plus 42 native cases**, across the existing three Chromium projects. These are planned/discovered cases, not executed observations. Font family or PostScript names do not establish font-file identity or full Unicode coverage; the receipt correctly marks font-file identity as unmeasured. The checks do not establish human usability, screen-reader performance or WCAG certification.

## Independent executed checks

The supplied checker was reviewed, then executed against the receiving test file. It exercises only extracted font-collection/assertion functions with explicitly synthetic CDP records. **Seven groups passed**, exit 0, 1.36 seconds; it launches no browser and calls no product rendering API. The controls cover preservation of font records, positive evidence, rejection of empty/zero-glyph evidence, inventory mismatch, propagation of measurement failure, and session detachment.

The existing server explicitly refuses execution unless genuine hosted CI is present. `.github/workflows/mermaid-diagrams.yml` installs its pinned Playwright Chromium and uploads browser results and attachments. The reviewed patch does not change that workflow, dependencies, retries, timeouts, production implementation or acceptance floors.

## Receiving requirements

The integrator must bind the final receiving source revision to the reviewed native-test bytes, execute the existing hosted workflow, retain all failed and successful attempts, and inspect actual uploaded environment/font/scale/print measurements before closing PM-T03. A local download failure or discovery receipt is not a browser pass. No new issue requiring a source change was found in this bounded pre-execution review.

Evidence: `browser-preexecution-audit.json` and `browser-preexecution-probe.json` beside this report; original packet `/workspace/scratch/3dbb751abb4c/evidence/runtime-review/rebased-7495672`. Two initial Git reads incorrectly targeted that evidence directory and failed with exit 128; corrected reads used the receiving Git repository. An initial file search used obsolete guessed paths; bounded discovery resolved the actual paths. These read errors did not execute or alter the product.

Reviewer: `/root/standards_research`, agent engineering review only. The final programme panel and acceptance decision remain separate.
