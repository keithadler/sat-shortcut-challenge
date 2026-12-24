# Results submitted so far

Every row here has been checked: models against the original clauses, proofs through two
independent checkers. Times are as reported by whoever ran them, on their own machine, and are
**not** certified by the proofs — the proofs certify the answers.

Nothing is ranked. A solver that reports an honest timeout is more useful here than one that
reports a win we cannot check.

## Tier 3 timed, 1 December 2026

Twenty instances at 400 and 450 variables, generated the day they were posted with seeds nobody
had seen. The baseline is `march_cu -p`, the strongest known method on unsatisfiable random
3-SAT — not Kissat.
Full set and checksums: [`challenge-runs/tier3-timed-2026-12-01/`](challenge-runs/tier3-timed-2026-12-01/).

| Solver | Reported | Certified | Against `march_cu -p` | Certificate |
|---|---|---|---|---|
| **Frobenius** (Luke Hutchison) | all 20 | **20 / 20** | faster on all 10 unsatisfiable, 1.28×–1.78×, typically **1.41×** | [CERTIFICATE.md](challenge-runs/tier3-timed-2026-12-01/CERTIFICATE.md) |
| **jksat** | 10 unsatisfiable | **10 / 10** | no times submitted | [CERTIFICATE-jksat.md](challenge-runs/tier3-timed-2026-12-01/CERTIFICATE-jksat.md) |

**What it shows.** A real lead over the strongest known method, on problems with no shortcut and
no chance of tuning: winning all ten by chance would happen about once in a thousand. It is a
lead of about 1.4×, and both solvers' times grow at the same rate per 50 extra variables
(march_cu about 4.3×, Frobenius about 4.6–4.7×), so neither pulls away as instances get larger.
Good engineering of a known method is exactly what that looks like, and it is a different claim
from being thousands of times faster across all problems.

**What it does not show.** Anything about Tier 2 or Tier 4, which nobody has submitted for. And
the two solvers' answers agree with each other, which is a useful independent check that our
instances are what we say they are.

## Tier 3 timed, 5 December 2026

Twenty fresh instances, seeds drawn at random at the moment of posting.
[`challenge-runs/tier3-timed-2026-12-05/`](challenge-runs/tier3-timed-2026-12-05/).

**No results yet.** Open to anyone.

## Tiers 1, 2 and 4

No submissions yet.

- **Tier 1** — our own numbers are in [results/RESULTS.md](results/RESULTS.md). A result here is
  a warm-up, not evidence.
- **Tier 2** — the SAT Competition main track. Nobody has reported a PAR-2 score.
- **Tier 4** — reduced-round SHA-256. Our Kissat baseline solves 18 of 24 and gets nowhere on the
  six at 19 and 20 rounds ([results/TIER4-BASELINE.md](results/TIER4-BASELINE.md)). Those six are
  the open problem; we cannot solve them either.

## Our own baselines, for comparison

These are not submissions. They are what the standard tools do on the same instances, so a
submitted number has something to sit beside.

| Tier | Baseline | Result |
|---|---|---|
| 1 | known shortcuts vs CaDiCaL and Kissat | up to 18,000× where a shortcut exists; no gain where none does ([RESULTS.md](results/RESULTS.md)) |
| 3 | Kissat 4.0.4, 300 s | 17 of 25 solved ([TIER3-BASELINE.md](results/TIER3-BASELINE.md)) |
| 3 | `march_cu -p`, no limit | `n400_s4` in 168 s where Kissat needed 3,587 s ([TIER3-LOOKAHEAD.md](results/TIER3-LOOKAHEAD.md)) |
| 3 (SAT only) | probSAT, 60 lines | all 15 satisfiable in milliseconds ([TIER3-LOCALSEARCH.md](results/TIER3-LOCALSEARCH.md)) |
| 4 | Kissat 4.0.4, 300 s | 18 of 24; none at 19 or 20 rounds ([TIER4-BASELINE.md](results/TIER4-BASELINE.md)) |

---

To add a row, see [SUBMITTING.md](SUBMITTING.md). Any solver, any outcome.
