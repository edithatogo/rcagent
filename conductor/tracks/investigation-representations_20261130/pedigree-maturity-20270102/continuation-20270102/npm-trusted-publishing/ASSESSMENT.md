# npm trusted-publishing assessment

The public lookup for `@rcagent/mermaid-clinical-diagrams` returned E404. That does not establish ownership, namespace availability or authority to publish. The package remains `private: true`; no namespace, package, trusted publisher or registry release was created. The exact 0.3.2 beta is available from its independently qualified GitHub release.

The current official [npm trusted-publisher documentation](https://docs.npmjs.com/trusted-publishers/) supports GitHub-hosted Actions, requires npm >=11.5.1 and Node >=22.14.0, and binds an authorised package publisher to the GitHub owner, repository and workflow filename, optionally a protected environment. The observed Node24.24.0/npm11.21.3 toolchain meets those runtime minima. Runtime compatibility is not registry authority.

The [npm provenance documentation](https://docs.npmjs.com/generating-provenance-statements/) states that trusted publishing automatically generates provenance and requires a matching public repository. Provenance identifies a build and publisher; it does not establish code correctness.

## Concrete remaining inputs

An authorised npm owner must establish control of the existing `@rcagent` scope and the intended package, then configure its trusted publisher for `edithatogo/rcagent` and the reviewed release workflow. The package's repository metadata and release descriptor must match. A qualified registry artifact must have its own source-bound receipt and public registry installation check. A new namespace or bootstrap publication needs explicit owner authority; neither is inferred from a GitHub login.

Once that authority exists, extend the existing qualified release job with its bounded registry step and `id-token: write`, retaining GitHub artifact verification and requiring the trusted-publisher configuration. Do not introduce another parallel release harness. Until then, keep registry publication disabled and the signed-in GitHub release route independent.

No credentials were requested, exposed or persisted, and no paid service or account was created. This assessment preserves the public lookup response and failure rather than treating 404 as a successful ownership test.
