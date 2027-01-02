# Clinical pedigree diagrams 0.3.2 beta

Optional `pedigree-beta` SVG plugin for the qualified Mermaid/core **13.0.0**
runtime and Node **24.24.0**. Canonical schema **0.3.0** is unchanged. Install
from the attached npm tarball; this package is not published to npm.

Source: [`4531d71676ba3725297b7332cdabbc31e09f7857`](https://github.com/edithatogo/rcagent/commit/4531d71676ba3725297b7332cdabbc31e09f7857),
received through [PR #381](https://github.com/edithatogo/rcagent/pull/381).
The qualified source and receiving tree are identical. Receiving
[Mermaid](https://github.com/edithatogo/rcagent/actions/runs/53241308096) and
[Quality](https://github.com/edithatogo/rcagent/actions/runs/53241308002) workflows passed.

## Qualification and scope

- 477 Node tests; 116 focused checks covering 24 contract requirements.
- 183 hosted Chromium cases passed in 183 attempts, with no retries or skips.
- 24 native example SVGs, with no renderer warnings.
- Installed artifact: 43 files and nine consumer command outcomes, including
  strict public types, both registration paths and both CLIs.
- Synthetic interpretation preparation: eight cases, 26 questions and 16 SVGs.
  The review ZIP contains a separate answer key and blank response records;
  its preparation is not a completed interpretation study.

These results qualify the declared software beta. Clinical interpretation,
clinical data use, deployment and first-party Mermaid acceptance remain separate.
The package has the Apache-2.0 licence. No immutable-release claim is made.

## Known limitations

The frozen 0.3.2 beta predates the CM01.7 repairs for native text measurement,
context ID prefixes, admitted frontmatter and custom theme/font options. The
recorded default-path qualification does not qualify those customisation paths.
The repaired native candidate requires its own version and qualification; the
exact 0.3.2 release assets remain frozen.

## Exact release assets

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| rcagent-mermaid-clinical-diagrams-0.3.2.tgz | 83,492 | `3266c065eca8b41cb471019677a536b3796fa5c9e72659ca2246b417241d5aee` |
| distribution-manifest.json | 24,106 | `f7c6678349bf16e67dfddf06d8207d61c8de6644b5a1ff44fbb7299810609102` |
| pedigree-interpretation-review-0.3.2-20270102.zip | 80,806 | `8d87d75b0b63e4986f47da5841570e43121f1ab0271f70e96a2eadd7175cd9ff` |

After comparing the downloaded tarball with the recorded digest, install it
into a separate host project:

```sh
npm install --ignore-scripts ./rcagent-mermaid-clinical-diagrams-0.3.2.tgz mermaid@13.0.0 @mermaid-js/core@13.0.0
```

Explicit plugin registration is required. See the installed package's
`docs/distribution.md` for the public API and CLI examples. The repository's
automatic source archive is not the npm package artifact.

The supplied standalone host admits synthetic data by default. SVGs retain
the supplied canonical source and reading alternative, including content that
is not visible as a glyph. Review metadata as well as visible content before
sharing an export. The included examples are original synthetic families.
