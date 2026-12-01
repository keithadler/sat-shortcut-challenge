# Tier 3 lookahead baseline: march_cu, plain mode

Run on 1 December 2026 on an Apple M3 laptop, one core, one instance at a time, no time limit. The solver is march_cu from [marijnheule/CnC](https://github.com/marijnheule/CnC) at commit `705b60c`, built with its own Makefile and run unmodified as `march_cu INSTANCE -p` (plain mode: solve, do not emit cubes).

| instance | march_cu answer | wall seconds | solver-reported seconds | Kissat 4.0.4, same laptop |
|---|---|---:|---:|---|
| random3sat_n300_s1.cnf | UNSAT | 5.71 | 5.27 | 43.15 CPU s (`TIER3-BASELINE.md`, under load) |
| random3sat_n300_s5.cnf | UNSAT | 4.98 | 4.14 | 56.21 CPU s (`TIER3-BASELINE.md`, under load) |
| random3sat_n350_s1.cnf | UNSAT | 33.26 | 31.71 | not solved in 300 s |
| random3sat_n400_s4.cnf | UNSAT | 167.55 | 119.18 | 3,586.89 wall s, no limit, run 30 November 2026 |

The other six unsatisfiable instances were not run.

## What it shows

- An existing lookahead solver is about 21 times faster than Kissat on `random3sat_n400_s4` by wall time, on the same machine.
- Its time still grows about fivefold for every 50 variables, so the problem stays exponential for it.
- A claimed speedup on this tier should therefore be measured against march_cu as well as Kissat.

## Limits

- march_cu writes no proof, so its answers here are not certified by it. `random3sat_n400_s4` is confirmed unsatisfiable by the Kissat run above and by an LRAT proof submitted for the challenge that tenet-sat and lrat-trim both accept. The two 300-variable instances have checked CaDiCaL proofs (`PROOFS-TENET-SAT.md`). `random3sat_n350_s1` has no proof checked by us.
- The gap between wall and solver-reported time on `random3sat_n400_s4` is unexplained.
- One run per instance, on a laptop that was not otherwise idle.
