# Barrier assurance matrix

Generated-synthetic, fully-local source review. Each assessment belongs to its supplied placement. No aggregate barrier verdict is computed.

## Source identity

| Source field | Supplied value |
| --- | --- |
| Method | bowtie |
| Profile | caa&#45;bowtie&#45;elements&#45;1 |
| Presentation | flowchart |
| Canonical case ID | case&#45;bowtie&#45;sre&#45;01 |
| Canonical record fingerprint | sha256&#58;eef8393f44a3bc263bdac87ed8a0c669bc7d0fd9813b8adbcdbee2a2109bbd1f |
| Source input fingerprint | sha256&#58;14d0423de806b9103b73123a8cc3a26ec918ce3ed0f0a6c3f7cb279afff4eac2 |
| Source view fingerprint | sha256&#58;1d3d7f04182abb26312f52776ff6c6455cb507f8af2d6588c5475685178d02db |

The source view was replayed with its existing producer before formatting. Fingerprints bind the supplied bytes; they do not authenticate source claims.

## Selected barrier inventory

3 selected barrier identities; 5 selected placements. Repeated placements and shared canonical references are not independent controls or independent evidence. Rows are sorted by ID for lookup, not chronology.

| Barrier ID | Supplied label | Factor IDs | Action IDs | Placement IDs |
| --- | --- | --- | --- | --- |
| sre&#45;escalation | Synthetic sre escalation management | &#91;&#34;fpx&#34;&#93; | &#91;&#34;act&#34;&#93; | &#91;&#34;efc&#45;a&#34;&#93; |
| sre&#45;primary | Synthetic sre primary check &#35;35&#59; literal | &#91;&#34;fac&#34;&#93; | &#91;&#93; | &#91;&#34;prev&#45;a&#34;&#44; &#34;prev&#45;b&#34;&#93; |
| sre&#45;recovery | Synthetic sre recovery function | &#91;&#93; | &#91;&#34;act&#34;&#93; | &#91;&#34;rec&#45;a&#34;&#44; &#34;rec&#45;b&#34;&#93; |

| Shared identity context | Supplied IDs |
| --- | --- |
| Repeated barrier IDs | &#91;&#34;sre&#45;primary&#34;&#44; &#34;sre&#45;recovery&#34;&#93; |
| Shared canonical IDs | &#91;&#34;act&#34;&#93; |

## Scoped placement assessments

Status is the supplied placement assessment. A factor's review status and an action's implementation or effectiveness state do not replace it. Swiss layer order is supplied presentation order; Bow-Tie functions are supplied intentions.

| Placement ID | Barrier ID | Role / declared order | Functions | Status |
| --- | --- | --- | --- | --- |
| efc&#45;a | sre&#45;escalation | escalation&#95;factor&#95;control | &#91;&#34;manage&#95;escalation&#34;&#93; | unknown |
| prev&#45;a | sre&#45;primary | preventive&#95;control | &#91;&#34;prevention&#34;&#93; | failed |
| prev&#45;b | sre&#45;primary | preventive&#95;control | &#91;&#34;elimination&#34;&#44; &#34;prevention&#34;&#93; | effective |
| rec&#45;a | sre&#45;recovery | recovery&#95;control | &#91;&#34;reduction&#34;&#93; | unknown |
| rec&#45;b | sre&#45;recovery | recovery&#95;control | &#91;&#34;mitigation&#34;&#93; | unassessed |

## Assessment evidence

Empty ID lists mean no basis or counterevidence was selected for that assessment; they do not establish absence of evidence. The author role identifies the supplied assessment author, not a barrier owner. Selected statement text and source context follow.

| Placement ID | Assessment author role ID | Basis IDs | Counterevidence IDs | Uncertainty |
| --- | --- | --- | --- | --- |
| efc&#45;a | alt | &#91;&#93; | &#91;&#93; | not supplied |
| prev&#45;a | aut | &#91;&#34;stf&#34;&#93; | &#91;&#34;stc&#34;&#93; | Synthetic accounts disagree about this placement&#46; |
| prev&#45;b | alt | &#91;&#34;stc&#34;&#93; | &#91;&#34;stf&#34;&#93; | Supplied effectiveness claim&#59; withdrawn basis remains visible&#46; |
| rec&#45;a | aut | &#91;&#93; | &#91;&#93; | not supplied |
| rec&#45;b | aut | &#91;&#93; | &#91;&#93; | not supplied |

## Selected statement and source context

These are the direct method statements, assessment basis/counterevidence, bound factor statements and action recommendations selected in this view. No evidence ranking is applied. Missing withdrawal or lateness fields remain not supplied. The recorded_at value is a statement recording time, not an assessment date.

| Statement ID | Supplied kind | Complete text | Statement context | Source context |
| --- | --- | --- | --- | --- |
| rcm | recommendation | Trial a synthetic discrepancy alert and recovery routine&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;rcm<br>title&#58; Synthetic sre rcm<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| sta | hypothesis | Synthetic deployment applies an incompatible field mapping&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;sta<br>title&#58; Synthetic sre sta<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stb | hypothesis | Synthetic retry repeats a write operation&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stb<br>title&#58; Synthetic sre stb<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stc | reported&#95;account | Synthetic observer recalls the compatibility check being completed&#46; | author&#95;role&#95;id&#58; alt<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; withdrawn<br>withdrawn&#58; true<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stc<br>title&#58; Synthetic sre stc<br>screening&#95;state&#58; excluded<br>late&#58; true |
| ste | hypothesis | Synthetic outdated fixture mapping may weaken the staged check&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;ste<br>title&#58; Synthetic sre ste<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stf | hypothesis | Synthetic staged compatibility check may be unavailable&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; accepted<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stf<br>title&#58; Synthetic sre stf<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| sth | hypothesis | Synthetic workload writes shared records&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;sth<br>title&#58; Synthetic sre sth<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stp | strength | Synthetic fixture refresh was proposed as a protective function&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; rejected<br>withdrawn&#58; true<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stp<br>title&#58; Synthetic sre stp<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stq | hypothesis | Synthetic users may receive incorrect results&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stq<br>title&#58; Synthetic sre stq<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| str | hypothesis | Synthetic alert delay may weaken recovery&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;str<br>title&#58; Synthetic sre str<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stt | hypothesis | Synthetic writes reach an inconsistent data state&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stt<br>title&#58; Synthetic sre stt<br>screening&#95;state&#58; included<br>late&#58; not supplied |
| stz | hypothesis | Synthetic interrupted writes may delay processing&#46; | author&#95;role&#95;id&#58; aut<br>recorded&#95;at&#58; 2026&#45;12&#45;20T00&#58;00&#58;00Z<br>review&#95;state&#58; reviewed<br>withdrawn&#58; not supplied<br>uncertainty&#58; unverified synthetic declaration | source&#95;id&#58; src&#45;stz<br>title&#58; Synthetic sre stz<br>screening&#95;state&#58; included<br>late&#58; not supplied |

## Bound canonical actions

Implementation and effectiveness remain separate source states. Implementation evidence does not establish barrier presence, use or performance. Action owners are action owners only. Complete recommendations, residual-risk values and evidence records remain unchanged in the appendix.

| Action ID | Implementation state | Effectiveness state | Action owner role ID | Implementation evidence IDs |
| --- | --- | --- | --- | --- |
| act | implemented | pending&#95;evidence | own | &#91;&#34;evi&#34;&#93; |

## Information not represented by these profiles

Structured barrier presence, use/bypass, degradation, assessment date and barrier owner: not supplied by these profiles. Descriptions of absent, unused or degraded barriers remain literal source statements; they are not converted to a new status. A statement's provenance.recorded_at remains a recording time, not an assessment date. No inspection, use, protection, probability or effectiveness is inferred.

## Complete source context

The following JSON preserves the complete canonical record and method specification already present in the source view, including review, exclusion, withdrawal, provenance, relationship rationale, action fields and barrier binding fingerprints. It is source context, not a new canonical schema or a selection of preferred evidence. Table line breaks and whitespace are presented for reading; this appendix retains exact string values.

```json
{
  "barrier_bindings": [
    {
      "action_ids": [],
      "barrier_id": "sre-primary",
      "binding_fingerprint": "sha256:4e56f44b1e4eccd05c59eaa1258d0c1727fb7e71618cad32a5bb56feaf1386b6",
      "factor_ids": [
        "fac"
      ],
      "label": "Synthetic sre primary check #35; literal"
    },
    {
      "action_ids": [
        "act"
      ],
      "barrier_id": "sre-recovery",
      "binding_fingerprint": "sha256:1e94f507244877cc88f10463f9b03bfdeb9b70cac404927a3bf9ef96ba670c2d",
      "factor_ids": [],
      "label": "Synthetic sre recovery function"
    },
    {
      "action_ids": [
        "act"
      ],
      "barrier_id": "sre-escalation",
      "binding_fingerprint": "sha256:3a3ca2057cf6cd8dae5d8f19f263534cd575ba209c861f9c1c0a70621294ad34",
      "factor_ids": [
        "fpx"
      ],
      "label": "Synthetic sre escalation management"
    }
  ],
  "canonical_record": {
    "actions": [
      {
        "action_id": "act",
        "effectiveness_state": "pending_evidence",
        "implementation_evidence_ids": [
          "evi"
        ],
        "owner_role_id": "own",
        "recommendation_id": "rcm",
        "residual_risk": "unassessed",
        "status": "implemented"
      }
    ],
    "artefacts": [],
    "authority": "generated synthetic Bow-Tie fixture",
    "case_id": "case-bowtie-sre-01",
    "events": [],
    "evidence": [
      {
        "content": "Synthetic observer recalls the compatibility check being completed.",
        "custody_state": "withdrawn",
        "evidence_id": "evc",
        "fingerprint": "sha256:e42fb0cf4a61e8c8e168232ccc457bea734a932d2a694286da6c2204088bd94e",
        "source_id": "src-stc"
      },
      {
        "content": "Synthetic sre control routine was installed.",
        "custody_state": "verified",
        "evidence_id": "evi",
        "fingerprint": "sha256:df7feeef1e4d04f28dc5ffef2b28706f4aff2a01fde4a82c840df7817c7e7f80",
        "source_id": "src-imp"
      }
    ],
    "factors": [
      {
        "factor_id": "fac",
        "kind": "barrier",
        "statement_id": "stf",
        "status": "accepted"
      },
      {
        "factor_id": "fpx",
        "kind": "protective",
        "statement_id": "stp",
        "status": "withdrawn"
      }
    ],
    "jurisdiction": "synthetic-au",
    "outcomes": [],
    "privacy_mode": "fully_local",
    "referrals": [],
    "relationships": [
      {
        "from_id": "evc",
        "rationale": "Synthetic contrary source retained; no preferred account.",
        "relation": "contradicts",
        "to_id": "fac"
      }
    ],
    "reviews": [],
    "roles": [
      {
        "role_id": "aut",
        "role_type": "synthetic sre author"
      },
      {
        "role_id": "own",
        "role_type": "synthetic sre action owner"
      },
      {
        "role_id": "alt",
        "role_type": "synthetic sre alternative author"
      }
    ],
    "schema_version": "1.1",
    "sources": [
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:4a95d80b23ed74697868a72fc195c3f075c7e1c65ca3d65ffb1588bdcdd242d1",
        "screening_state": "included",
        "source_id": "src-sth",
        "source_type": "record",
        "title": "Synthetic sre sth"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:2ab7eae311ccea94e660c225c5812e0a71e5c34ae4517292466773ac3af5483a",
        "screening_state": "included",
        "source_id": "src-stt",
        "source_type": "record",
        "title": "Synthetic sre stt"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:ae471f5b230a6858b09a727e6d2353b137733967b162acc17da8bff692757f2b",
        "screening_state": "included",
        "source_id": "src-sta",
        "source_type": "record",
        "title": "Synthetic sre sta"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:25e1bfac624d06680ef93e407d4f247932a43697e6f67cc4aa1c4ddefc4c20c0",
        "screening_state": "included",
        "source_id": "src-stb",
        "source_type": "record",
        "title": "Synthetic sre stb"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:b7cc545d8b13ba882d4314d5ce6e83e5b4824720f756342ede306db0b501b74f",
        "screening_state": "included",
        "source_id": "src-stq",
        "source_type": "record",
        "title": "Synthetic sre stq"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:2984d3fddeae265b11538b08d3c6fbbfa1dbd07162ff83945beed27c3f172cd7",
        "screening_state": "included",
        "source_id": "src-stz",
        "source_type": "record",
        "title": "Synthetic sre stz"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:24c142e5f3516e32a1afe87b9e620c2eca6a34c96a0e383b466ea5f025c16a66",
        "screening_state": "included",
        "source_id": "src-ste",
        "source_type": "record",
        "title": "Synthetic sre ste"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:d3bfd1b5a522e2bb028743bd4bba2ca9f9a7d4872f1bdaabaa159b4ad0b1828b",
        "screening_state": "included",
        "source_id": "src-str",
        "source_type": "record",
        "title": "Synthetic sre str"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:827de2031cf266b6294e89eb8f56b51e23288d2a4ee7f562b0fba8c94a4f6d72",
        "screening_state": "included",
        "source_id": "src-stf",
        "source_type": "record",
        "title": "Synthetic sre stf"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:e42fb0cf4a61e8c8e168232ccc457bea734a932d2a694286da6c2204088bd94e",
        "late": true,
        "screening_state": "excluded",
        "source_id": "src-stc",
        "source_type": "account",
        "title": "Synthetic sre stc"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:8a50c8be7bdd418b21514ba6e37647f125feb09b92eacbb62958538791061ad0",
        "screening_state": "included",
        "source_id": "src-stp",
        "source_type": "record",
        "title": "Synthetic sre stp"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:30d473fe8739c23c36902baa2589595991d358f80073f6c3c25e9402fe741ebb",
        "screening_state": "included",
        "source_id": "src-rcm",
        "source_type": "policy",
        "title": "Synthetic sre rcm"
      },
      {
        "acquired_at": "2026-12-20T00:00:00Z",
        "authority": "synthetic",
        "fingerprint": "sha256:df7feeef1e4d04f28dc5ffef2b28706f4aff2a01fde4a82c840df7817c7e7f80",
        "screening_state": "included",
        "source_id": "src-imp",
        "source_type": "record",
        "title": "Synthetic sre installation"
      }
    ],
    "state": "investigation",
    "statements": [
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-sth"
        },
        "statement_id": "sth",
        "text": "Synthetic workload writes shared records.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-stt"
        },
        "statement_id": "stt",
        "text": "Synthetic writes reach an inconsistent data state.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-sta"
        },
        "statement_id": "sta",
        "text": "Synthetic deployment applies an incompatible field mapping.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-stb"
        },
        "statement_id": "stb",
        "text": "Synthetic retry repeats a write operation.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-stq"
        },
        "statement_id": "stq",
        "text": "Synthetic users may receive incorrect results.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-stz"
        },
        "statement_id": "stz",
        "text": "Synthetic interrupted writes may delay processing.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-ste"
        },
        "statement_id": "ste",
        "text": "Synthetic outdated fixture mapping may weaken the staged check.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-str"
        },
        "statement_id": "str",
        "text": "Synthetic alert delay may weaken recovery.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "hypothesis",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "accepted",
          "source_id": "src-stf"
        },
        "statement_id": "stf",
        "text": "Synthetic staged compatibility check may be unavailable.",
        "uncertainty": "unverified synthetic declaration"
      },
      {
        "kind": "reported_account",
        "provenance": {
          "author_role_id": "alt",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "withdrawn",
          "source_id": "src-stc"
        },
        "statement_id": "stc",
        "text": "Synthetic observer recalls the compatibility check being completed.",
        "uncertainty": "unverified synthetic declaration",
        "withdrawn": true
      },
      {
        "kind": "strength",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "rejected",
          "source_id": "src-stp"
        },
        "statement_id": "stp",
        "text": "Synthetic fixture refresh was proposed as a protective function.",
        "uncertainty": "unverified synthetic declaration",
        "withdrawn": true
      },
      {
        "kind": "recommendation",
        "provenance": {
          "author_role_id": "aut",
          "recorded_at": "2026-12-20T00:00:00Z",
          "review_state": "reviewed",
          "source_id": "src-rcm"
        },
        "statement_id": "rcm",
        "text": "Trial a synthetic discrepancy alert and recovery routine.",
        "uncertainty": "unverified synthetic declaration"
      }
    ],
    "system_of_record": {
      "external_case_id": "synthetic-bowtie-sre-01",
      "external_version": "1",
      "kind": "generated-synthetic",
      "reconciled_at": "2026-12-20T00:00:00Z"
    },
    "version": 1
  },
  "method_spec": {
    "barriers": [
      {
        "action_ids": [],
        "barrier_id": "sre-primary",
        "factor_ids": [
          "fac"
        ],
        "label": "Synthetic sre primary check #35; literal"
      },
      {
        "action_ids": [
          "act"
        ],
        "barrier_id": "sre-recovery",
        "factor_ids": [],
        "label": "Synthetic sre recovery function"
      },
      {
        "action_ids": [
          "act"
        ],
        "barrier_id": "sre-escalation",
        "factor_ids": [
          "fpx"
        ],
        "label": "Synthetic sre escalation management"
      }
    ],
    "controls": [
      {
        "author_role_id": "aut",
        "barrier_id": "sre-recovery",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "functions": [
          "reduction"
        ],
        "id": "rec-a",
        "kind": "recovery_control",
        "status": "unknown"
      },
      {
        "author_role_id": "alt",
        "barrier_id": "sre-primary",
        "basis_statement_ids": [
          "stc"
        ],
        "counterevidence_statement_ids": [
          "stf"
        ],
        "functions": [
          "elimination",
          "prevention"
        ],
        "id": "prev-b",
        "kind": "preventive_control",
        "status": "effective",
        "uncertainty": "Supplied effectiveness claim; withdrawn basis remains visible."
      },
      {
        "author_role_id": "alt",
        "barrier_id": "sre-escalation",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "functions": [
          "manage_escalation"
        ],
        "id": "efc-a",
        "kind": "escalation_factor_control",
        "status": "unknown"
      },
      {
        "author_role_id": "aut",
        "barrier_id": "sre-primary",
        "basis_statement_ids": [
          "stf"
        ],
        "counterevidence_statement_ids": [
          "stc"
        ],
        "functions": [
          "prevention"
        ],
        "id": "prev-a",
        "kind": "preventive_control",
        "status": "failed",
        "uncertainty": "Synthetic accounts disagree about this placement."
      },
      {
        "author_role_id": "aut",
        "barrier_id": "sre-recovery",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "functions": [
          "mitigation"
        ],
        "id": "rec-b",
        "kind": "recovery_control",
        "status": "unassessed"
      }
    ],
    "elements": [
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "hazard",
        "kind": "hazard",
        "statement_id": "sth"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "top",
        "kind": "top_event",
        "statement_id": "stt"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "threat-a",
        "kind": "threat",
        "statement_id": "sta"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "threat-b",
        "kind": "threat",
        "statement_id": "stb"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "consequence-a",
        "kind": "consequence",
        "statement_id": "stq"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "consequence-b",
        "kind": "consequence",
        "statement_id": "stz"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "ef-primary",
        "kind": "escalation_factor",
        "statement_id": "ste"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "id": "ef-recovery",
        "kind": "escalation_factor",
        "statement_id": "str"
      }
    ],
    "links": [
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "hazard",
        "id": "context",
        "kind": "context",
        "status": "hypothesis",
        "to_id": "top"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [
          "sta"
        ],
        "counterevidence_statement_ids": [
          "stc"
        ],
        "from_id": "threat-a",
        "id": "threat-primary",
        "kind": "threat_path",
        "status": "contested",
        "to_id": "prev-a",
        "uncertainty": "Synthetic scenario association remains contested."
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "prev-a",
        "id": "primary-top",
        "kind": "threat_path",
        "status": "hypothesis",
        "to_id": "top"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "threat-b",
        "id": "threat-alternative",
        "kind": "threat_path",
        "status": "hypothesis",
        "to_id": "prev-b"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "prev-b",
        "id": "alternative-top",
        "kind": "threat_path",
        "status": "hypothesis",
        "to_id": "top"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "top",
        "id": "top-reduction",
        "kind": "consequence_path",
        "status": "hypothesis",
        "to_id": "rec-a"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "rec-a",
        "id": "reduction-consequence",
        "kind": "consequence_path",
        "status": "hypothesis",
        "to_id": "consequence-a"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "top",
        "id": "top-mitigation",
        "kind": "consequence_path",
        "status": "hypothesis",
        "to_id": "rec-b"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "rec-b",
        "id": "mitigation-consequence",
        "kind": "consequence_path",
        "status": "hypothesis",
        "to_id": "consequence-a"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "top",
        "id": "top-other-consequence",
        "kind": "consequence_path",
        "status": "hypothesis",
        "to_id": "consequence-b"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "ef-primary",
        "id": "degrade-primary",
        "kind": "degrades",
        "status": "hypothesis",
        "to_id": "prev-a"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "ef-recovery",
        "id": "degrade-recovery",
        "kind": "degrades",
        "status": "unknown",
        "to_id": "rec-a"
      },
      {
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "from_id": "efc-a",
        "id": "manage-primary",
        "kind": "manages_escalation",
        "status": "hypothesis",
        "to_id": "ef-primary"
      }
    ],
    "schema_version": "bowtie-1"
  }
}
```

## Inherited source limitations

- Generated synthetic input only&#59; its declaration is not proof of de&#45;identification&#46;
- Source&#45;declared relationships and states are not independently demonstrated causation or effectiveness&#46;
- Read&#45;only local representation&#59; no clinical&#44; legal&#44; employment or organisational decision&#46;
- CAA web guidance was retrieved on 21 December 2026 &#40;Australia&#47;Brisbane&#41;&#59; its publication&#44; edition and effective dates are unknown&#46;
- The project profile is bounded source&#45;linked composition&#44; not a dated CAA edition&#44; copied template or clinical qualification&#46;
- Hazard&#44; loss&#45;of&#45;control top event&#44; threat&#44; consequence and escalation factor remain distinct supplied roles&#46;
- Control functions are supplied intentions&#58; elimination&#47;prevention differ from recovery likelihood reduction&#47;severity mitigation&#46;
- A failed&#44; unknown or unassessed control keeps its control role&#59; no control state is converted into a threat&#46;
- Every drawn edge is supplied explicitly&#59; path membership does not establish chronology&#44; operation order&#44; AND&#47;OR logic or protection&#46;
- This bounded profile admits no serial control&#45;to&#45;control links and does not infer that controls actually operate in parallel&#46;
- An escalation factor targets a specific preventive&#47;recovery placement&#59; sharing a barrier does not propagate degradation&#46;
- An escalation&#45;factor control targets its factor&#59; a second escalation level is outside this profile&#46;
- Canonical barrier definitions and binding fingerprints are shared unchanged with Swiss Cheese&#59; repeated placements are not independent controls&#46;
- Canonical factor review&#44; action implementation&#44; effectiveness and literal residual&#45;risk context remain separate from supplied assessments&#46;
- Empty selected controls or basis are gaps in this overlay&#44; not proof of absent real controls or absent evidence&#46;
- Counts describe selected identities and placements&#44; never adequacy&#44; probability&#44; risk reduction or independent evidence&#46;
- Native Mermaid flowchart supports all explicit roles&#59; the existing six&#45;type bowtie&#45;beta extension cannot encode escalation semantics&#46;
- Select for an unanswered threat&#47;control&#47;consequence or escalation question&#59; use Swiss Cheese for its distinct defence&#45;layer question&#46;
- Stop or retain uncertainty when role assignments or associations cannot be supported&#59; no missing control or causal claim is invented&#46;
- Generated&#45;synthetic fully&#45;local source review only&#59; operational&#44; clinical&#44; legal&#44; cultural and audience&#45;release decisions require their own accountable review&#46;
