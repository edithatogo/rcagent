# Visible JSON escapes in saved validation logs

Track 13 engineering review, 26 December 2026 UTC. The source tree is
`09839e2e2c29d1962a936ff148850ad0e4f1f393`. Quality job 160833126803
reported 2,386 nonbreaking spaces and three byte order marks inside JSON
strings in the following 14 files. The new spelling uses JSON escapes
`\u00a0` and `\ufeff`. No decoded value changed.

Historical receipts, including the Docling index and summary, identify the
original bytes. For historical verification use `git show 09839e2e2c29d1962a936ff148850ad0e4f1f393:<path>`
or replace exactly those two lower-case escape sequences with their literal
UTF-8 characters in the new bytes. Neither escape sequence was present in the
originals. Verify the recovered bytes against the original SHA-256 below.
The current working files have the second SHA-256.

| File | Original SHA-256 | Escaped SHA-256 |
| --- | --- | --- |
| `evaluation/results/cognitive-autopsy-bioscope-audit-20261220/validation.json` | `c545dfe6f8df1a60c9672585a508a548c4b2f378f2c32038150308bc1c149171` | `3c39546324240bdec047aa8b48a9d11c49cecd08b2808152371864953f199166` |
| `evaluation/results/cognitive-autopsy-compartments-20261220/basedpyright-typing-red.json` | `92aa93dec0e555f1cb559de33e60d5c1ed81bc00604f23cee858e51d08b43a0f` | `6b86a2915abc3af6ff6c609395e3496116b12e260a737bf64c56463e8b494134` |
| `evaluation/results/cognitive-autopsy-compartments-20261220/validation-typing-final.json` | `49afcfe64b89c561290408f956b92ba66009202aec16205e316eb5adf2698e9a` | `67363a025b167bf77586cf61116729ab044a432bee328fbd25f45fbc0609e536` |
| `evaluation/results/cognitive-autopsy-dataset-audit-20261220/validation-output-v3.json` | `83c304c656b5e27d3ca609632c0786efb65def099eb8d712f3285da9f1969f3c` | `2de3c26331573c36066da2af64b71463ef1b5abb3d8e15c2c9b2f22ca775d9c4` |
| `evaluation/results/cognitive-autopsy-medec-fixed-audit-20261220/typing-history/strict-before.json` | `0e8c09498e5648729102365089ae54a4129fe9d18ee57422777e045c15cacc2c` | `46659cc9ce5282f0e91c004e70f0926d80c99514cf52eef68a59148b8331011b` |
| `evaluation/results/cognitive-autopsy-medec-fixed-audit-20261220/typing-history/strict-initial-environment.json` | `7b5b921e43b84014a462812529505d4780079cd6c2672d417abd321bd090f76d` | `e1dd95d56dd1984aa778973cec066b7fbd9e64fd635bbaafbc0f8499877a5efa` |
| `evaluation/results/cognitive-autopsy-medec-fixed-audit-20261220/typing-history/strict-stubs-search-path.json` | `f50a4904090921e8e352c01eacb4bb066bdc2dbe5100f42467788c10716a4050` | `e0395b6e8851a00c9e4f4731aee7c690f1eb511b14043c3e1f11eb82c11d87ff` |
| `evaluation/results/cognitive-autopsy-risk-framing-20261220/validation-strict-20261220.json` | `56466ed66caf5ea3545e258c7cbfed9699f3955f9c254faa0f351c3e95e2ca35` | `c71cd9b631dc70d1e8b5a3a5cca52114581743626f137002ff0f2be3c4196dc0` |
| `evaluation/results/cognitive-autopsy-rust4pm-20261220/validation.json` | `9aed15629aece6c78dc652da3e77953fc723d785c5d3876ab9e82544dd7e0eb6` | `d81d5feb4b8d5ed415505d24968c21fd108a4e6f372d566cc9b2d04f06e26bae` |
| `evaluation/results/cognitive-autopsy-scoring-20261220/strict-validation.json` | `a3c091f3f9f67692c8ac5f346ffd5e3102703b2d850c08893f59d3312a63305c` | `5a2ead4361c4b997d788dd5399eb79586481e1a1836fc357f7a79b4ab68741e5` |
| `evaluation/results/cognitive-autopsy-support-20261220/basedpyright-typing-red.json` | `06d380296ba95fb361e5316b17cc8e29e1e2b4efd344b2a248f49eb9174b147f` | `76de2b637ae5d755571a4ebe035ed4b9886486847b60aae28dbf0ca8a9d6d02c` |
| `evaluation/results/cognitive-autopsy-support-20261220/validation-typing-final.json` | `aadd46ea4ecbc4dad5204e30d14330c8bf00c6789ef582c82d7a4280075233ad` | `7ed5b9036bc1c803386195b726cc9458d358afa639868f680a155512811decd1` |
| `evaluation/results/cognitive-autopsy-trace-projection-20261220/strict-validation.json` | `b3bac8775cd3c5e8819a965899ba4fa0d4295bd6aa8d16e7ad09d2d1bb809ab5` | `749eac64f93857ec621a88ba0f7d6fa75a830181ba682d100d9330a30a0b5204` |
| `evaluation/results/document-modalities-docling-20261220/hosted-observation-20261220T130343Z/job-log-fetch-unavailable.json` | `a35975d884ec50b05aebaaf77a722c4b660ead98e105a7535623d6f2ef3da8fd` | `deb24c71a3d559731c196ab6c2bdeefcc0aeccfddfbaec77f51677c3c77717e7` |

The integration agent reran `python -m tools.check_gremlins evaluation/results`
on the 14 files and the nine scanner tests. The former went from 2,389 findings
to zero. All nine tests passed. The evidence reviewer checked the historical
bindings and required preservation of the original revision. The test reviewer
compared the recovered Git blobs, finding locations and JSON pairs against
the originals. Both reviewers agreed with the reversible encoding subject to
retaining this mapping. Neither abstained. These agent reviews share tooling
and may share errors. Exact model revisions were unavailable. Local checks cover
this subset only. No research result, clinical claim or hosted CI outcome
is inferred from this review.
