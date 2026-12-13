# Saved CTG reference fixtures

These are byte-for-byte copies of the structural and generated-synthetic
references supplied for the CTG handoff on 2 December 2026. They contain no
patient records. Tests mutate copies in memory to exercise the reader's
contract; the saved reference bytes remain unchanged.

| File | Kind | Exact-byte SHA-256 |
| --- | --- | --- |
| `prototype_receipt.json` | Generated-synthetic prototype receipt, `ctg-evidence-0.1` | `0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a` |
| `research_schema.json` | Research JSON Schema document, instance version `0.1.0-draft` | `b93b6e4f98bf9d5c4986e1708d1c51c51a274698fdae0bf3aeeb1ef693d02b07` |

The prototype's logical `receipt_sha256` is
`sha256:1eea506f3c4046d2b7826fde457c04abac755fcdcf87b4c5eb01e23b5d72b6b1`.
That canonical JSON fingerprint has a different scope from the exact-byte file
digest, which includes the saved terminal newline.

Sources supplied by the owner:

- [Prototype example](https://chatgpt.com/library?file_id=libfile_4b2bf1be00748191ba11925268e0c74c&account_id=personal)
- [Research draft schema](https://chatgpt.com/library?file_id=libfile_4b26ada5d8fc81918f64808287d79345&account_id=personal)
- [Discovery bundle](https://chatgpt.com/library?file_id=libfile_c27f1a1d8cfc819184502e45e100bbd3&account_id=personal), whose schema copy has the same bytes

The research document is a design reference, not an instance of its own schema.
These fixtures do not establish a complete research-schema mapping, source
authenticity, independent overlay review, scientific qualification, or clinical
admission. The compatibility reader does not load the referenced scan or overlay
bytes, execute the digitiser, or call a clinical model.
