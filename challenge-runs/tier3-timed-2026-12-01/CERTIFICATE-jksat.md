# Certificate of verification: jksat, Tier 3 timed test, 1 December 2026

**Solver:** jksat
**Instances:** the 10 unsatisfiable instances in this folder (`n400` seeds 100, 101, 106, 107, 108; `n450` seeds 110, 112, 113, 114, 116)
**Certificates received:** `jksat-tier3-unsat-for-keith.tar`, 11,435,018,240 bytes,
SHA-256 `6033e41139e2be9dacff8d21742e9cae37c684d1cddf1d1d541b205cceb96e32`

## Result

**All 10 unsatisfiable answers are certified correct.** Each LRAT proof was checked against the original instance by two independent checkers, tenet-sat and lrat-trim. Both answered `s VERIFIED` on all 10.

The submission covers the unsatisfiable instances only. It has no models for the 10 satisfiable ones and reports no solve times.

| Instance | Proof size (binary LRAT, uncompressed) | tenet-sat | lrat-trim |
|---|---:|---|---|
| random3sat_n400_s100 | 1.07 GB | VERIFIED (4 s) | VERIFIED (6 s) |
| random3sat_n400_s101 | 0.84 GB | VERIFIED (3 s) | VERIFIED (4 s) |
| random3sat_n400_s106 | 1.27 GB | VERIFIED (3 s) | VERIFIED (7 s) |
| random3sat_n400_s107 | 1.57 GB | VERIFIED (5 s) | VERIFIED (8 s) |
| random3sat_n400_s108 | 1.28 GB | VERIFIED (3 s) | VERIFIED (8 s) |
| random3sat_n450_s110 | 5.95 GB | VERIFIED (23 s) | VERIFIED (38 s) |
| random3sat_n450_s112 | 5.68 GB | VERIFIED (19 s) | VERIFIED (36 s) |
| random3sat_n450_s113 | 5.35 GB | VERIFIED (15 s) | VERIFIED (34 s) |
| random3sat_n450_s114 | 3.40 GB | VERIFIED (9 s) | VERIFIED (19 s) |
| random3sat_n450_s116 | 3.91 GB | VERIFIED (11 s) | VERIFIED (22 s) |

The answers agree with the Frobenius run in [CERTIFICATE.md](CERTIFICATE.md): the same 10 instances are unsatisfiable. The jksat proofs are about a third the size of the Frobenius proofs for the same instances (binary LRAT here; the two runs may not use the same proof encoding, so sizes are not a like-for-like comparison).

## Controls

To confirm both checkers reject bad proofs as well as accept good ones, the `random3sat_n400_s101` proof was also checked three ways that must fail. Both checkers rejected all three:

| Control | tenet-sat | lrat-trim |
|---|---|---|
| Correct proof, wrong formula (`random3sat_n400_s100.cnf`) | NOT VERIFIED | rejected: antecedent does not produce a unit |
| Proof cut to its first half | NOT VERIFIED | rejected: end of file inside a clause |
| One bit flipped a third of the way in | NOT VERIFIED | rejected: uses a clause that was already deleted |

## How it was checked

- Checked on 2 December 2026 on an Apple M2 Pro (macOS 27.2.1), against the instance files in this folder (checksums in `SHA256SUMS.txt`). The 10 CNFs in the tar are byte-identical to them, but the proofs were checked against this folder's copies.
- tenet-sat commit `e506303` (the same commit as the Frobenius certificate), `check --threads 4`. lrat-trim 0.2.1-rc3 (commit `4231949`), default options.
- Each proof was decompressed from the bundle and checked in full by both tools; no step was skipped or sampled.

Keith Adler
