# Native proband-marker typography repair

The original A hosted job `164993514013` and the later current-source job
`165000026875` each recorded 189 passing and 36 failing cases. All 36 failures
occurred at the exact body-label font-size assertion. Neither failed run is
rescored or replaced by the local repair checks.

Read-only inspection of all 36 A trace ZIPs confirmed the cause in actual hosted
DOM snapshots: the proband `P` was inside its explicit proband group, carried
the body-label class, and retained the contractually fixed 14 px marker size.
Ordinary person text used the requested 12 or 24 px size. The implementation
now assigns `pedigree-proband-marker` to that marker. Its text, size, family,
ink, geometry, source metadata and canonical meaning are preserved.

The exact body-label assertions remain. Hosted checks additionally require the
declared proband identity, a single correctly classified `P`, 14 px typography,
the configured family and bold weight. Marker ink remains included in the
unchanged contrast floor. The 225-case inventory, geometry tolerance, scale
tolerance and hosted-only execution boundary are unchanged.

The two new Node regressions first failed at 12/14 and 24/14 mixed body-font
sets. After the class repair, all 15 integration tests passed. A separate
isolated negative control kept the correct marker class but removed fixed
marker sizing; both tests failed at the required 14 px assertion. Thus merely
excluding the marker from body labels cannot satisfy the new checks.

`repair-evidence.zip` contains the original browser JSON, all 36 trace-role
observations, executable inspection script, complete red/green/control logs,
source hashes and independent review. The full original hosted ZIP is retained
in Library; its exact archive identity and Library identifier are inside the
evidence. `receipt.json` binds the compressed evidence bytes.

Independent review accepted this bounded repair. The repaired source still
requires actual hosted qualification. The earlier 0.3.2 public beta is unchanged;
this correction belongs to the unreleased candidate.
