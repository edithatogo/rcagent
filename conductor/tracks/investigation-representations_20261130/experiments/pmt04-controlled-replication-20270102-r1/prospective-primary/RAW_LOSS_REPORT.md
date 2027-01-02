# PM-T04: retained negative observations and raw-evidence loss

## Status

The current-source primary was reported complete before the executor failure,
with an overall **failed** frozen research envelope. On recovery, `/tmp` had
been cleared. The raw primary evidence and local freeze worktree were lost.
The observations below are transcribed from retained tool output and the
delivered agent report. They are **not independently reverified raw data**.

The integrator recorded the observations remotely before recovery at rcagent
checkpoint `a56d3b701cbbd29fe3c0964981f3cb928296af31`, branch
`evidence/pedigree-recovery-20270102`. That checkpoint preserves a report, not
the missing primary files. `recovery-inventory.json` records the actual
post-recovery filesystem and repository-object checks.

## Reported observations

| Endpoint | Reported result |
| --- | ---: |
| Development pilot | 10/10 passed |
| Planned/attempted/terminated primary slots | 110/110/110 |
| Rendering trials | 90 |
| Completed renders passing structural checks | 89 |
| Exact boundary controls | 20/20 passed, 10 admitted and 10 rejected |
| Observed pipeline breaches | 0 |
| Observed RSS breaches | 18 |
| Timeouts | 0 |
| Missing rendering measurements | 1 process terminated by SIGKILL |
| Budget-gate failures | 19, including the missing measurement |

The frozen ceilings were 29,763ms pipeline time, 111,616KiB peak child RSS and
30,000ms process timeout. Peak reported time was 5,744.146672ms
(`native-wide-200-3`); peak reported RSS was 173,084KiB
(`native-mixed-200-3`). The RSS breaches were 14 completed native 200-person
trials, two native mixed 50-person trials and two canonical mixed 200-person
trials. A killed process is not an observed RSS breach.

`native-multiple-unions-200-1` was reported killed at
2027-01-02T08:45:02.007Z, after starting at 08:44:59.565Z. Its cause is
unconfirmed. The integrator reported other process terminations during the
same period. This temporal overlap is not proof of OOM, CPU pressure or any
other causal explanation. The old environment's cgroup filesystem was absent;
CPU bandwidth and memory quotas were unobservable, not assumed unlimited.

The source was commit `2cb726ef8a58882d651c032b64a408ca42aab49c`, with canonical
schema 0.3.0 and package 0.4.0. The native path was actual Mermaid 13 public
prepare/renderSync in DOM-free Node with unchanged tableMeasurer delegation.
The canonical path was validation, explicit layout, and canonical render.
Paths have different endpoints. These are synthetic machine experiments, not
browser-font, clinical, patient or human usability observations.

`original-primary-reported-observations.json` retains the ten pilot metrics,
all eighteen individually reported RSS breaches, the killed-trial identity,
aggregate counts, known hashes and the distinction between reported and
recoverable evidence. Do not synthesize replacement raw observations from
those summaries or relabel newly generated inputs/SVGs as original artifacts.

## Delivered identities and concrete losses

| Identity | Previously delivered value |
| --- | --- |
| Source revision | `2cb726ef8a58882d651c032b64a408ca42aab49c` |
| Package tree | `83681ce41313f39387193ec108e93cb41f6f8f50` |
| Source manifest SHA-256 | `29dad0e937f3c0b85ddf6059be369d404e97a93b8c885046abcecf4486eb60f1` |
| Frozen configuration SHA-256 | `fce046300c1833ae13e10346c6edb84877d923f2f98650055d29cc142038b474` |
| Correct local freeze commit, now lost | `98bb6d78a591f59589f0cd09236fe9dfa379b534` |
| Freeze time | 2027-01-02T08:42:23.541678Z |
| Primary execution | 2027-01-02T08:43:11.390Z to 08:46:08.874Z |

Lost items include the complete 110-slot inputs, stdout/stderr and raw receipts;
89 completed primary SVGs; ten current-source pilot raw records/SVGs; full
grouped analysis and CSV; original freeze-config bytes; host and dependency
receipts; and the uncommitted final archive/report. No final results commit or
compressed primary archive had been created. The previous links into `/tmp`
must be treated as dead links.

The valid local freeze commit was not found in the surviving repositories.
An earlier invalid disposable commit (`e57f1bca7c61e28939ebaa090867eca6a3f40951`)
had inherited deletions from an empty no-checkout index and was corrected
before measurement. It was never a deliverable; no remote or production branch
was changed. That local commit object is also lost.

## What was recovered

Historical E3 runner, protocol and pilot evidence survived under the previous
workspace. They are a different study. Exact beta release assets and the
release/upstream audit survived in this workspace, as did the runtime lane's
ENOSPC receipt. Their survival does not recover the PM-T04 primary.

The exact current-source package was re-extracted from surviving commit `2cb`
into `recovered-source/`. Its 92-file manifest independently regenerates to
the previously delivered SHA-256. `source-recovery-receipt.json` records this
fresh extraction. This recovers reproducible **source bytes**, not prior
execution observations.

## Receiving decision

Preserve the original study as `reported-negative-primary / raw-evidence-lost`.
It cannot be presented as a fully auditable current-source qualification.
Any new run must have its own reviewed protocol, study identifier, freeze,
source/environment identities, durable raw evidence and analysis. It cannot
replace, erase, pool with, or turn the original failed primary into a pass.

No controlled replication has been run or frozen at the time this loss report
is written. The integrator must authorize the heavy execution window after
independent review. Existing production and research ceilings remain intact.
