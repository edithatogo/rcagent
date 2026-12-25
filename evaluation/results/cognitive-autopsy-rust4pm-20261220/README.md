# CAW17 ordinary native alignment qualification — 2026-12-20

This evidence belongs to PR #316, stacked on unchanged CAW16 PR #306
(b149f0273379852c51336615592400a3e4a2b2bf), for Track 12 issue #116.

## Observed result

Six frozen synthetic controls were retained. The native binding was called four
times: fitting cost 0 (4 visited states), extra event cost 1 (7 states), missing
required event cost 1 (5 states), and max_states=1 produced the expected resource
failure. Unresolved order and a separate missing-runtime interpreter produced
zero native calls. Thus three of six planned slots yielded aligned outputs;
the other three remain explicitly reported. All six predefined expectations
held. These are engineering controls on one synthetic net, not empirical
clinical performance or uncertainty bounds.

The focused suite has 38 tests, 94.85714285714286% branch-inclusive coverage.
Both files pass basedpyright1.40.2 at the existing strict/no-Any baseline with
zero errors/warnings/information diagnostics. Ruff formatting/check, ty with
the actual Python environment, project-configured production Bandit and
Vulture 80 pass. Full repository and hosted receiving gates are not inferred
from these focused results.

## Evidence map

- native-controls.json: every complete source-bound attempt and timing.
- artifact-profile.json: exact temporary wheel/native binary, primary source
  identities, licence files and qualified compatibility limits.
- declared-cargo-lock-inventory.json: all 492 declared lock entries. It is not
  a realized binary SBOM or full transitive licence audit.
- validation.json: exact commands, first red, initial static/typing failures,
  corrections, final exits, versions, hashes and coverage.
- native-controls-command.txt and missing-runtime-command.txt: exact executed
  reproductions from the repository checkout. Their temporary installation
  path is environment-specific; use the identical artifact hash when adapting it.
- upstream-reference-LICENSE-MIT.txt: the complete licence for the model-topology
  adaptation. No upstream binary, dataset or nonpublic source is redistributed.
- panel/: unchanged acceptance, evidence-integrity and safety/privacy agent
  reviews, all complete with no unresolved finding at the listed source/test
  bytes. Acceptance independently reran the 38 focused tests; no reviewer reran
  the native controls. The evidence-integrity reviewer independently recomputed
  the source/fixture identities and all six result/projection/receipt bindings.

## Runtime

The wheel was downloaded from the official PyPI file URL in artifact-profile,
length/SHA256 checked before installation, and installed with --no-deps
--no-index --no-compile into a private temporary site directory. No project
dependency or lockfile changed. No Rust compiler, PM4Py, Polars or test extras
were installed. Native import and the tested calls worked with Python 3.12.16,
Linux x86-64/glibc2.41.

The native binary is checked before each call. This is not a secure import
sandbox or independent wheel build attestation. See the contract for the
remaining source-to-wheel, transitive-licence, arbitrary-reference-model,
uncertainty-conformance, clinical and receiving-CI gates.
