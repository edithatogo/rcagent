# Install and verify the pedigree package

`@rcagent/mermaid-clinical-diagrams` is an optional ESM plugin for the exactly
tested Mermaid/core **13.0.0** runtime. The package requires Node **24.24.0 or
newer**. Its `private: true` setting guards npm registry publication; installation
from an npm-packed tarball works independently of registry publication. The
package's name does not assert control of an npm publisher account.

## Install a verified artifact

Obtain the `.tgz` package and its `distribution-manifest.json` from the same
qualified source. Compare the tarball's SHA-256 and SHA-512 integrity with that
receipt before installation. A receipt with `status: failed` is failed evidence.

In a separate host project, substitute the actual path of the verified artifact:

```sh
npm install --ignore-scripts /absolute/path/rcagent-mermaid-clinical-diagrams-0.4.0.tgz mermaid@13.0.0 @mermaid-js/core@13.0.0
```

Keep the host project's generated lockfile and use `npm ci --ignore-scripts`
for its subsequent reproducible installations. A qualified HTTPS tarball URL
can replace the local tarball path. The repository's automatic source archive
is not this package artifact: this npm package is nested inside the repository.

The example names the current source candidate. Install it only with its own
completed qualification receipt. Historical 0.3.2 assets have different fixed
identities and must not be replaced or relabelled as 0.4.0.

Register the installed package through its public export:

```js
import { createMermaid } from 'mermaid';
import {
  registerClinicalDiagrams, renderStandalonePedigree,
} from '@rcagent/mermaid-clinical-diagrams';

const host = createMermaid();
await registerClinicalDiagrams(host);
const { svg } = await renderStandalonePedigree(
  host, 'synthetic-family', suppliedSyntheticSource, 'default',
);
```

The supplied standalone renderer rejects clinical input by default. A host's
explicit clinical admission policy does not establish clinical qualification or
authorise the host's actual use. The SVG contains the complete supplied source.
See [interchange and admission](interchange-and-admission.md).

The installed standalone CLI accepts a synthetic `.mmd` file and refuses to
overwrite an output file:

```sh
node node_modules/@rcagent/mermaid-clinical-diagrams/scripts/render.mjs synthetic-family.mmd family.svg
```

The pinned Mermaid CLI also accepts the package through `--plugin`:

```sh
npx --no-install mermaid render synthetic-family.mmd --format svg --plugin @rcagent/mermaid-clinical-diagrams
```

This command prints SVG to standard output and uses the host CLI's normal
configuration policy. Use the supplied standalone CLI/API when the package's
fixed source, resource and overwrite policy is required. Plugin registration
does not apply that standalone policy by itself.

## Build and verify from a source checkout

From `packages/mermaid-clinical-diagrams` in the repository:

```sh
npm ci --ignore-scripts
npm run test:package -- /tmp/new-pedigree-distribution
```

The first command installs the existing locked development/runtime dependencies
and populates npm's cache. The verifier packs the actual artifact, creates a
separate temporary consumer, seeds its dependency lock from the source lock,
then runs offline installation with lifecycle scripts disabled. It rejects
dependency version or integrity drift. An incomplete cache is an explicit
failure; the verifier does not switch to an online install or skip the consumer.

The consumer imports the package by its public name, compiles the existing
strict TypeScript consumer against the installed declarations, round-trips
canonical JSON and renders both themes through the public registration helper
and native manifest-declared lazy registration. It also runs the standalone CLI,
checks overwrite refusal, and renders with the pinned Mermaid CLI's `--plugin`.
It runs the installed interpretation preparation command, verifies all sixteen
synthetic SVGs and their artifact hashes, and retains its explicitly unqualified
preparation receipt.
The native runtime consumes the package's manifest and entry; this gate does not
install or simulate the separate optional `@mermaid-js/plugin-autoload` package.

The [distribution contract](../distribution-contract.json) also requires the
licence, schema, model contract and public files; resolves links among shipped
Markdown documents; rejects source-only material; and binds the installed
bytes to the source files packed for that run. The result directory contains:

- The actual versioned `.tgz` package.
- `distribution-manifest.json`, with status, exact installed/runtime versions,
  tarball integrity, per-file hashes, source identity and executed commands.
- Command logs, the two synthetic CLI SVG outputs and the installed
  interpretation preparation bundle.

The destination must be new. Failed attempts retain a failed receipt and logs;
the temporary consumer is removed. No publication, registry login or account
creation is performed. The default destination is `artifacts/distribution`.

### Source qualification commands

`npm test`, `test:contracts`, `test:coverage`, `check:types`, browser checks and
`render:examples` run in the source checkout. Their test sources and development
scripts are deliberately omitted from the installed artifact. In particular,
`render:examples` binds its receipt to the source `package-lock.json`, so it
remains a source-only command. The installed single-file renderer above is the
consumer CLI. See [contract testing](contract-testing.md) for source acceptance.

The separately shipped interpretation preparation command is portable from an
installed package and requires no source lockfile or test directory:

```sh
node node_modules/@rcagent/mermaid-clinical-diagrams/scripts/prepare-interpretation-review.mjs /tmp/new-interpretation-exercise
```

It prepares the [synthetic interpretation exercise](clinical-interpretation-exercise.md).
Its receipt says `prepared`, with no collected reader observations or clinical
qualification. Do not describe it as an executed interpretation study.

## Publication and clinical boundaries

A passing package receipt proves the tested artifact can be installed and used
through the documented software interfaces. It does not prove that an artifact
has been published, accepted upstream or clinically qualified.

For a GitHub release, use the exact qualified tarball and source revision,
include its integrity/checksum and evidence, and verify the published asset by
downloading and installing it. Call a release immutable only when the actual
repository setting and release state establish that its tag and assets are
locked. A versioned filename or URL alone is insufficient. Registry publication
has its own publisher/namespace and release authority requirements.
