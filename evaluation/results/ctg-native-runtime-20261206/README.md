# CTG installed native-runtime observation and acquisition candidates

Date: 6 December 2026 (Australia/Brisbane). Refs [#125](https://github.com/edithatogo/rcagent/issues/125), [#226](https://github.com/edithatogo/rcagent/issues/226), [#250](https://github.com/edithatogo/rcagent/pull/250). Track 13 engineering assurance and Track 19 shared native-document qualification; preserve Track 12 scientific ownership and Track 14 downstream authority.

## Observed execution

The existing synthetic-only geometry renderer and exact frozen PDF were exercised in three fresh Python 3.13.5 processes, with the installed Linux x86_64 PDFium/Pillow pair. See [summary.json](summary.json). All 288 render and binding replays (96 per process) reproduced the historical full receipt digest. Installed RECORD checks covered 213 hashed entries; the inventory identified 27 native-library files and 20 licence notices and read ELF NEEDED entries. No unhashed RECORD entries other than cache files and RECORD itself were observed. This is not an exhaustive operating-system dependency or transitive licence review. A hashed installed payload is not proof of the original wheel or an authenticated loaded runtime.

The exact executed [observe.py](observe.py) can be run from a compatible checkout using:

```sh
python evaluation/results/ctg-native-runtime-20261206/observe.py --output /tmp/ctg-native-observation.json
```

This is a research recipe for the exact observed runtime, not a general PDF worker. Child processes checked their CPU (30 s), address-space (512 MiB), regular-file output (1 MiB) and core-dump (zero) limits; the supervisor used a 60 s timeout and a minimal environment. The network namespace test failed with Operation not permitted. These measurements establish neither network/filesystem isolation nor containment of hostile native code. They are not an SLO, resource-exhaustion qualification, or production admission. The detailed 16,566-byte local observation, including library and notice names, hashes and dynamic dependencies, is supplied to the owner separately; SHA-256 `98fb157e8ca12827f32d9f0cdb339dbe3ae161e9556855b356b92e201e887ac1`. The compact summary binds that original observation. Timing is observational and not expected to repeat byte-for-byte.

## Exact acquisition candidates, not supported runtime locks

- [Historical profile](requirements-historical.lock): pypdfium2 5.8.0 / Pillow 12.3.0.
- [Challenger profile](requirements-challenger.lock): pypdfium2 5.15.2 / Pillow 13.0.0. Align the Pillow version to the existing repository lock rather than create a separate supported installation. Retain the Track 19 prior pypdfium2 5.13.0 / Pillow 13.0.0 / Python 3.12.16 result as its own observation. The challenger is proposed for comparison, not installed or accepted.

Source metadata inspected on 6 December: [pypdfium2 5.8.0 release](https://pypi.org/project/pypdfium2/5.8.0/), [Pillow 12.3.0 release](https://pypi.org/project/pillow/12.3.0/), [pypdfium2 5.15.2 release](https://pypi.org/project/pypdfium2/5.15.2/); the Pillow 13.0.0 CPython 3.13 manylinux x86_64 hash is already in the repository's `uv.lock` (blob `66a3c2202971cc579cb80f367437fb28c9f39abd`). Historical hashes match the exact public release filenames and tags. The Pillow historical archive hash also matches its installed direct-URL metadata; pypdfium2 has no such archive hash locally. Both historical wheel downloads failed DNS resolution; the direct download attempt also failed. Original wheels are unavailable. Publication metadata displayed by PyPI is not a locally verified attestation.

The two files record exact acquisition pins only: no dependency installation, runtime policy edit, rights or licence decision, vulnerability clearance, or supported lock claim. Before installation or candidate execution, obtain the exact wheel bytes, verify hashes and publisher attestations, inspect archive metadata, dependency closure and licence notices, map native library builds to source and security advisories, record the authorised isolated target and independently review rights and security. Do not interpret a successful install as clearance. Use Track 19's existing qualification ownership rather than create a parallel native runtime. Compare original and challenger versions against the complete frozen CTG and document fixtures, retaining version-specific receipts and failures; do not replace prior identities or assume encoded PNG equality across versions. General PDF admission, clinical interpretation and timeline admission remain held. No actual clinical records or model calls.

## Receiving and rollback

The source geometry code received the exact hosted formatting correction in parent `f963a24579705578bf7024e3525e42ffc9a65776`. The final 36 focused geometry tests passed and the 96 native receipt replay matched byte-for-byte after that correction. Prior two hosted failures remain in the [typed geometry reconciliation](../../../conductor/reconciliation/20261206-ctg-pdf-geometry-typed.md). This additional research-only commit does not change the production package lock, native renderer, policy, quality thresholds or existing test scope. Fresh exact-head hosted checks and independent panel remain required. Shared offline-security work remains with [repository-standards #180](https://github.com/edithatogo/repository-standards/issues/180). Revert this evidence commit independently if needed.
