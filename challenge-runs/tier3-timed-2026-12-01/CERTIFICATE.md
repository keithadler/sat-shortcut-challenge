# Certificate of verification — Tier 3 timed test, 1 December 2026

**Solver:** Frobenius, by Luke Hutchison
**Instances:** the 20 in this folder (`n400` seeds 100–109, `n450` seeds 110–119), generated with `shortcuts/tier3.py` and kept unpublished until the test began
**Certificates received:** `tier3_timed_2026_12_01_frobenius_vs_march_cu.zip`, 14,445,272,131 bytes,
SHA-256 `42e78da45119a111f4670c9a55984c131d21c03e5bad1c082c85b650834bce2a`

## Result

**All 20 answers are certified correct: 10 satisfiable, 10 unsatisfiable.**

- **Satisfiable (10):** each model satisfies every clause of the original instance (1,704 clauses at n=400, 1,917 at n=450).
- **Unsatisfiable (10):** each LRAT proof was checked against the original instance by two independent checkers, tenet-sat and lrat-trim. Both answered `s VERIFIED` on all 10.

| Instance | Answer | Proof size (uncompressed) | tenet-sat | lrat-trim |
|---|---|---:|---|---|
| random3sat_n400_s100 | UNSAT | 2.80 GB | VERIFIED (10 s) | VERIFIED (10 s) |
| random3sat_n400_s101 | UNSAT | 1.88 GB | VERIFIED (5 s) | VERIFIED (7 s) |
| random3sat_n400_s102 | SAT | model | — | — |
| random3sat_n400_s103 | SAT | model | — | — |
| random3sat_n400_s104 | SAT | model | — | — |
| random3sat_n400_s105 | SAT | model | — | — |
| random3sat_n400_s106 | UNSAT | 3.63 GB | VERIFIED (14 s) | VERIFIED (13 s) |
| random3sat_n400_s107 | UNSAT | 3.76 GB | VERIFIED (18 s) | VERIFIED (15 s) |
| random3sat_n400_s108 | UNSAT | 3.38 GB | VERIFIED (12 s) | VERIFIED (13 s) |
| random3sat_n400_s109 | SAT | model | — | — |
| random3sat_n450_s110 | UNSAT | 17.78 GB | VERIFIED (74 s) | VERIFIED (244 s) |
| random3sat_n450_s111 | SAT | model | — | — |
| random3sat_n450_s112 | UNSAT | 15.11 GB | VERIFIED (51 s) | VERIFIED (160 s) |
| random3sat_n450_s113 | UNSAT | 14.65 GB | VERIFIED (50 s) | VERIFIED (161 s) |
| random3sat_n450_s114 | UNSAT | 9.59 GB | VERIFIED (37 s) | VERIFIED (40 s) |
| random3sat_n450_s115 | SAT | model | — | — |
| random3sat_n450_s116 | UNSAT | 10.86 GB | VERIFIED (40 s) | VERIFIED (99 s) |
| random3sat_n450_s117 | SAT | model | — | — |
| random3sat_n450_s118 | SAT | model | — | — |
| random3sat_n450_s119 | SAT | model | — | — |

## Timing (reported by the solver's author, same machine)

The times below were measured by Luke Hutchison on an AMD Ryzen 9 5950X, one core per run, against `march_cu -p` (unmodified, [marijnheule/CnC](https://github.com/marijnheule/CnC) commit `705b60c`). They are not certified by the proofs; the proofs certify the answers.

- On the 10 unsatisfiable instances, Frobenius was faster than march_cu on **all 10**, by 1.28× to 1.78×; typical lead **1.41×** (95% range 1.35–1.50×). Winning all 10 by chance would happen about 1 time in 1,000.
- In a second single-core run that shared its core with compression jobs, the typical lead was 1.19×.
- Both solvers' times grow about 4.3× (march_cu) and 4.6–4.7× (Frobenius) per 50 extra variables; Frobenius's proof size grows 4.4×. The lead went from about 1.48× at n=400 to 1.35× at n=450, a gap within noise for five instances per size. Neither shows a better growth rate.

![Per-instance times](chart-1-per-instance.png)
![Scaling](chart-2-same-curve.png)

## How it was checked

- Checked on 1 December 2026 on an Apple M3 (macOS 27.2.1), against the instance files in this folder (checksums in `SHA256SUMS.txt`).
- tenet-sat commit `e506303`, `check --threads 4`. lrat-trim 0.2.1-rc3 (commit `4231949`), default options.
- Each proof was decompressed from the bundle and checked in full by both tools; no step was skipped or sampled.

Keith Adler
