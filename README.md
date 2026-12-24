# The shortcut challenge: an open invitation to show a SAT solver is new

[![verify](https://github.com/keithadler/sat-shortcut-challenge/actions/workflows/verify.yml/badge.svg)](https://github.com/keithadler/sat-shortcut-challenge/actions/workflows/verify.yml)
[![instances](https://img.shields.io/badge/instances-96%20checksummed-informational)](instances/)
[![certificates](https://img.shields.io/badge/certificates%20checked-30-success)](LEADERBOARD.md)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**A small, friendly, reproducible test for any new SAT solver that reports very large speedups.**

**[→ The challenge, on one page](https://keithadler.github.io/sat-shortcut-challenge/)** ·
[Results so far](LEADERBOARD.md) · [How to submit](SUBMITTING.md) · [The rules](CHALLENGE.md)

*What this is:* a SAT-solver benchmark. Some test families (Tier 4, and the nonce section below) encode reduced-round or small-search-space SHA-256 as CNF, purely as a structured problem family with planted solutions. Nothing here breaks, weakens or says anything about real SHA-256, Bitcoin, or any deployed system; see [Limits of this work](#limits-of-this-work).

It was prompted by Luke Hutchison's [Frobenius](https://x.com/LH/status/2124247270824812710), reported as "an average of thousands of times faster than state of the art solvers across all problems". We think that is an exciting claim and we would like it to be true. This repository does not say it is false. It sets out, as concretely as we can, what a result like that needs to show, and offers a neutral place to show it. Luke, if you read this: consider it an invitation, not a rebuttal.

![Known shortcuts against CaDiCaL and Kissat](results/shortcut_chart.png)

## The challenge was taken up

On 1 December 2026 we posted 20 freshly generated random 3-SAT instances, with seeds nobody had seen, and asked for answers with certificates. Two solvers answered.

| Solver | Reported | Certified | Against `march_cu -p`, same machine |
|---|---|---|---|
| **Frobenius** | all 20 | **20 / 20** | faster on all 10 unsatisfiable, 1.28× to 1.78×, typically **1.41×** |
| **jksat** | the 10 unsatisfiable | **10 / 10** | no times submitted |

Every certificate checked out: ten models against the original clauses, ten LRAT proofs accepted by two independent checkers, and the same again for jksat. Winning all ten against the strongest known method, on instances that could not have been tuned for, would happen by chance about once in a thousand — so **the lead is real**. It is also about 1.4 times rather than thousands of times, and both solvers' times grow at about the same rate per 50 extra variables, so neither pulls away as instances get larger.

That is what good engineering of a known method looks like, and Luke deserves credit both for the result and for running the test in the open on instances he had not seen. It is a different claim from being thousands of times faster across all problems — which is the distinction this repository exists to draw, and which the rest of this page is about. Nothing here refutes the original claim; this test simply did not measure it.

Full certificates: [Frobenius](challenge-runs/tier3-timed-2026-12-01/CERTIFICATE.md), [jksat](challenge-runs/tier3-timed-2026-12-01/CERTIFICATE-jksat.md). Everything submitted so far is in [LEADERBOARD.md](LEADERBOARD.md).

**Still open:** a [fresh set posted on 5 December](challenge-runs/tier3-timed-2026-12-05/) with nothing submitted yet, Tier 2, and the six Tier 4 instances at 19 and 20 rounds that we cannot solve either.

## What we found

We took methods that have been known for years, some for decades, and ran them against [CaDiCaL](https://github.com/arminbiere/cadical) and [Kissat](https://github.com/arminbiere/kissat) on 47 problems in nine families.

| Family | Shortcut used | Result |
|---|---|---|
| Tseitin formulas (hidden XOR equations) | Gaussian elimination | **2 ms; both solvers gave up after 20 s** |
| Pigeonhole | a matching count | **3 ms; both gave up after 20 s** |
| Mutilated chessboard | perfect matching | **3 ms; both gave up after 10 s** |
| Multiplier equivalence, 10x10 | simulate every input | **184 ms; both gave up after 10 s** |
| Hamiltonian cycle, unsolvable cases | degree, cut-vertex and bipartite tests | 50 to 300 times faster |
| Adder equivalence, 64-bit | SAT sweeping | about 2 times faster |
| Hamiltonian cycle, planted, 40 nodes | depth-first search | **slower** than CaDiCaL |
| XOR system plus random clauses | Gauss, then enumerate | no gain |
| Random 3-SAT | none exists | no gain (falls back to CaDiCaL) |

Every answer agrees with the standard solvers wherever they finished. Full numbers are in [results/RESULTS.md](results/RESULTS.md).

**The point.** Where a problem has a known shortcut, using it beats the best general solvers by factors of thousands. Where it has none, there is nothing to gain. So a benchmark table in which one solver wins every row by thousands is exactly what you get when every test problem has a shortcut. Such a table cannot tell a new technique from an old one.

That is not a criticism of building a solver this way. Recognising structure and dispatching to the right method is real engineering, and several production solvers do some of it. It is a different claim from being faster on all problems.

## The SHA-256 nonce benchmark

On 27 November 2026 Frobenius was reported as 38,000 times faster than CaDiCaL, 61,400 times faster than Kissat and up to 2.17 million times faster than CryptoMiniSat "in the exponential limit" on SHA-256 nonce preimages. That benchmark is [public](https://github.com/lukehutch/SAT-benchmarks/tree/main/sha256-64r-nonce-scaling), so we tested it directly.

Each instance is full 64-round SHA-256 with the digest given and the low k bits of one message word unknown, for k = 1 to 32. At k = 32 there are about 4.3 billion candidates. Frobenius's own write-up says it solves them by computing the hash for every candidate, at about 30 million per second. We wrote that loop in plain C ([`shortcuts/nonce_enumerate.c`](shortcuts/nonce_enumerate.c)):

| k = 32, one core | Time |
|---|---|
| Plain loop using the CPU's SHA-256 instructions (Apple M3) | **47 s** |
| Frobenius, as reported (Ryzen 9 5950X) | 87 s |
| Plain loop, portable C (Apple M3) | 472 s |

So the headline ratios measure how much faster a plain enumeration loop hashes than clause-learning solvers, which are known to be poor at hash preimages. They are also extrapolated: no CDCL solver was run past k ≈ 17. All the solvers, Frobenius included, double their time with each extra bit. Our Kissat times on the same files at k = 10 and 12 matched the published table. Details are in [results/SHA256-NONCE.md](results/SHA256-NONCE.md).

**This is a textbook case of the point above.** The problem has a known shortcut, which here is simply evaluating the function on every candidate, and the solver uses it. So we added Tier 4: SHA-256 problems with too many unknown bits to enumerate, where Kissat still solves most of them.

### The mining-direction claim

On 29 November 2026 Frobenius was [reported](https://x.com/LH/status/2126893489262932371) as running the Bitcoin nonce search "in the *reverse* (preimage attack) direction" (his words), working from the output bits back to the nonce bits and transaction order, at only 2.4 times slower than the usual mining software that uses SHA-NI instructions and a GPU. The same post says one machine would still need about 43 million years per block.

That is what the nonce benchmark above would predict. Mining is already a search over candidates: each one costs one double SHA-256, and the expected number of candidates per block is set by the difficulty. A solver that evaluates every candidate with compiled hashing code will land within a small factor of the usual software, whichever direction it calls the search. Coming within 2.4x is a good result for a bitsliced evaluator. It is not evidence that anything is being inverted.

The 43-million-year figure tells the same story (and, to be clear, nobody is suggesting anyone mine this way; it is a scaling argument). With the network hashing at roughly 10^21 per second (our order-of-magnitude assumption for late 2026), a block takes about 6 × 10^23 hashes on average. Spreading that over 43 million years works out to a few hundred million candidates per second, which is plain enumeration throughput for one well-equipped machine. If a solver were working back from the output bits and pruning the search, it would need fewer candidate evaluations than brute force and would beat mining software at equal hashing speed. Running 2.4 times *slower* shows it is not pruning.

We have not seen the code or the instances for this claim, so this is an inference from the post and the published nonce benchmark. What would change it is the same as before: a solve that takes measurably fewer evaluations than 2^k at real difficulty, or a Tier 4 instance, where enumeration is not an option.

## What a new solver would need to show

In one sentence: **a large speedup, with checked certificates, on problems that nobody chose to suit the method and that have no known shortcut.**

[CHALLENGE.md](CHALLENGE.md) turns that into four tiers:

1. **Tier 1, our 47 instances.** Match or beat the shortcuts. This shows your solver finds structure. It does not show it is new.
2. **Tier 2, a neutral public set.** The SAT Competition main-track benchmarks, which nobody chose to suit a method.
3. **Tier 3, problems with no known shortcut.** Uniform random 3-SAT at the hard ratio, 25 instances with fixed seeds, generated by a script in this repository.
4. **Tier 4, too big to enumerate.** 24 reduced-round SHA-256 preimages with at least 64 unknown bits, so trying candidates one by one would take thousands of years. Kissat solves 18 of them anyway, by reasoning instead of enumerating.

A solver that is thousands of times faster "across all problems" will show it on tiers 2 to 4. Every answer must come with a certificate: a satisfying assignment (for Tier 4, one that hashes to the given digest), or a proof of unsatisfiability that a standard checker accepts.

Results are welcome as an issue or a pull request, from anyone, for any solver. We will rerun what we can and publish the outcome whichever way it goes, including if it shows we were wrong to be cautious. [SUBMITTING.md](SUBMITTING.md) has the layout and the verifier, so you can run the same check we do before you post.

## The other claims in the thread

The posts make several claims. This repository tests two of them. For fairness, here is where each stands as far as we can tell.

| Claim | Can it be checked? | Where it stands |
|---|---|---|
| Thousands of times faster "across all problems" | Yes, on neutral benchmarks | The one this challenge is about. The code is not public, so it cannot be verified in general. On the one neutral test run so far — 20 unseen random 3-SAT instances — the measured lead over the strongest known method was **1.41×**, not thousands ([above](#the-challenge-was-taken-up)). Tiers 2 and 4 remain untested. |
| The gap grows as problems get larger | Yes | We see the same with known shortcuts on structured families: the shortcut is polynomial and the general solver is not. So this is expected whether or not the method is new. Where we could measure it directly — the timed test, 400 against 450 variables — the gap did **not** grow: both solvers' times rose about 4.3× to 4.7× per 50 extra variables, and the lead went from 1.48× to 1.35×, within noise for five instances a size. |
| It solves "a large subset of the NP-complete problem space in polynomial time" | Partly | True of every shortcut used here, each for its own family. The open question is how large the subset is. |
| Speedups from 3.7x on Hamiltonian-cycle problems from six published families | Yes | The most checkable claim, and a believable size. Families chosen by other people are a fairer test than a home-made table. Our own graph method won on unsolvable cases and lost on one solvable case, so we have little to add here. We read only the opening of that post. |
| 38,000x to 2,170,000x faster on SHA-256 nonce preimages "in the exponential limit" | Yes, instances are public | Frobenius solves the benchmark by enumeration (about 30M SHA-256 evaluations per second). A plain enumeration loop does the 32-bit case in 47 s against its reported 87 s. The ratios compare hashing speed with CDCL, extrapolated past k ≈ 17. See [the section above](#the-sha-256-nonce-benchmark). |
| Nonce search "in the *reverse* (preimage attack) direction" (his words) only 2.4x slower than SHA-NI and GPU software | Not directly: no code or instances | 2.4x slower is what plain candidate enumeration gives, and the 43-million-year figure implies enumeration throughput. Pruning from the output bits would make it faster than mining software, not slower. See [the Bitcoin section](#bitcoin-mining-in-the-preimage-direction). |
| Built in under five minutes and about twenty prompts | No | Only the author can know. It is consistent with combining existing methods. |

We have left out the post's remarks comparing AI models. They are one person's experience on one task and nothing here can test them.

## Taking up the offer

The thread also says: "If anyone has a hard SAT problem they want to test this with, please send me the link and I'll hopefully be able to send you back the solution (and proof, for UNSAT)."

That is a generous offer, and it is exactly what Tiers 3 and 4 ask for. **It was taken up**: see [the timed test above](#the-challenge-was-taken-up), where Frobenius returned all 20 answers with certificates and all 20 checked out. The requests below stand for anyone else, and for the tiers nobody has answered yet.

So here is our request, made in that spirit:

- **Tier 3:** the 25 instances written by `shortcuts/tier3.py`, with checksums in `results/MANIFEST-tier3.sha256`. A satisfying assignment for each satisfiable one, and a DRAT or LRAT proof for each unsatisfiable one, with the time taken.
- **Tier 4:** the 24 instances in `instances/tier4/`, with checksums in `results/MANIFEST-tier4.sha256`. A satisfying assignment for each, with the time taken.

We will check every certificate and publish the result here. Proofs are checked with two independent checkers, [tenet-sat](https://github.com/keithadler/tenet-sat) (parallel) and [lrat-trim](https://github.com/arminbiere/lrat-trim). On our own unsatisfiable instances both verify all 26 proofs CaDiCaL wrote and reject all 8 deliberately broken ones. The two Tier 3 proofs took about 40 s each to produce; tenet-sat checks each in under a second and lrat-trim in 4 to 5 s ([results/PROOFS-TENET-SAT.md](results/PROOFS-TENET-SAT.md)). drat-trim and cake_lpr are accepted too.

**Tier 3 baseline.** Kissat 4.0.4 with a 300-second limit solved 17 of the 25: 15 satisfiable (0.07 to 49 seconds) and 2 unsatisfiable (43 and 56 seconds, both at 300 variables). It did not finish the other 8, which are probably unsatisfiable. Details are in [results/TIER3-BASELINE.md](results/TIER3-BASELINE.md). 

**Kissat is not the bar on Tier 3.** Lookahead solvers are the known stronger method on unsatisfiable random 3-SAT. [march_cu](https://github.com/marijnheule/CnC) in plain mode decides the two 300-variable ones in 5 to 6 seconds and `random3sat_n400_s4` in 168 s, where Kissat with no time limit took 3,587 s ([results/TIER3-LOOKAHEAD.md](results/TIER3-LOOKAHEAD.md)). So the test is: checked proofs for the unsatisfiable instances in a small fraction of march_cu's time on the same machine, or a lead over march_cu that grows with size.

**The satisfiable ones are not the test.** Satisfiable random 3-SAT is a known exception: plain local search has long beaten clause-learning solvers on it. A 60-line textbook probSAT ([`shortcuts/probsat.c`](shortcuts/probsat.c)) solves all 15 satisfiable Tier 3 instances in milliseconds; see [results/TIER3-LOCALSEARCH.md](results/TIER3-LOCALSEARCH.md). So a fast time on those matches a known method. The unsatisfiable ones are where a new method would show.

**Tier 4 baseline.** Each of the 24 instances fixes the full digest of a reduced-round SHA-256 and leaves 64 or all 512 message bits unknown, so enumeration would take thousands of years. Kissat solves the 64-bit ones in about a second each and the 17- and 18-round full-message ones in 0.4 to 201 seconds, but none at 19 or 20 rounds in 300 s ([results/TIER4-BASELINE.md](results/TIER4-BASELINE.md)). Every answer can be checked by hashing it: `python shortcuts/tier4_check.py INSTANCE OUTPUT`. Solving the 19- and 20-round ones would be real evidence.

## Reproduce our numbers

Everything that needs no solver installed, in one command — this is also what CI runs on every push:

```bash
make check
```

That checks all 96 instances against their published checksums, runs the verifier against its
negative controls, and confirms the site's numbers still match `results/`. It needs only Python 3.

To build the solvers themselves (kissat, cadical, march_cu, lrat-trim) into `tools/bin`:

```bash
make solvers
```

There is also a [Dockerfile](Dockerfile) with all of them, if you would rather not build anything.
To do it by hand you need Python 3, a C compiler for `python-sat`, and `kissat` on your path.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
cd shortcuts && ../.venv/bin/python bench.py 20
```

```bash
cd shortcuts && ../.venv/bin/python more.py 10
```

```bash
cd shortcuts && ../.venv/bin/python tier3.py
```

```bash
cd shortcuts && python3 tier4.py && python3 tier4_baseline.py 300 4
```

The first two write each instance to `shortcuts/cnf/` in DIMACS format as they run, and print one line per instance. The argument is the time limit in seconds. The third writes the Tier 3 instances. The fourth writes the Tier 4 instances and runs Kissat on them, checking every model by hashing it; it needs only Python 3 and `kissat`.

**You do not need to run anything to get the instances.** All 96 are in [`instances/`](instances): the 47 Tier 1 files in `instances/tier1/`, the 25 Tier 3 files in `instances/tier3/` and the 24 Tier 4 files (xz-compressed) in `instances/tier4/`, byte-identical to what the scripts write. Checksums are in `results/`, so you can confirm you are solving the same problems.

## What is in here

| Path | What it is |
|---|---|
| `shortcuts/gen.py` | generators: Tseitin, pigeonhole, random 3-SAT |
| `shortcuts/structsat.py` | reads plain CNF, recovers XOR constraints and pigeonhole shape, else calls CaDiCaL |
| `shortcuts/more.py` | circuits (adders, multipliers), chessboard, Hamiltonian cycle, mixed XOR, with their shortcuts and the harness |
| `shortcuts/bench.py`, `run_cadical.py` | the first harness |
| `shortcuts/tier3.py` | the Tier 3 instances |
| `shortcuts/probsat.c` | a minimal local search, as a reference point for the satisfiable Tier 3 instances |
| `shortcuts/sha256cnf.py`, `tier4.py` | reduced-round SHA-256 as CNF with a planted preimage; the Tier 4 instances |
| `shortcuts/tier4_check.py`, `tier4_baseline.py` | checks a Tier 4 answer by hashing it; the Kissat baseline |
| `shortcuts/nonce_enumerate.c` | the plain enumeration loop for the SHA-256 nonce benchmark |
| `shortcuts/proofs_tenet_sat.sh` | writes LRAT proofs with CaDiCaL for the unsatisfiable instances and checks them with tenet-sat and lrat-trim |
| `instances/` | all 96 instance files in DIMACS format |
| `shortcuts/chart.py` | draws the chart |
| `results/` | our numbers, the chart, and checksums |
| `verify.py` | checks a submission: every model against the clauses, every proof through a checker |
| `tools/check_instances.py` | every instance against its checksum, and that it parses as DIMACS |
| `tools/selftest_verify.py` | negative controls: certificates `verify.py` must reject |
| `tools/selftest_shortcuts.py` | the shortcuts still answer correctly, by the method we claim |
| `submissions/` | submitted results, with a worked example |
| `challenge-runs/` | dated timed tests and the certificates of verification |
| `docs/` | the [website](https://keithadler.github.io/sat-shortcut-challenge/); `build_data.py` generates its numbers from `results/` |
| `Makefile`, `Dockerfile` | one-command checks, and a machine with every solver built |

## Limits of this work

- **It says nothing about how Frobenius works.** Its code is not public. We reproduced the *shape* of its benchmark table on families we could build. We could not build the families only its author defines. Its SHA-256 nonce benchmark is the exception: those instances are public, and we tested it directly.
- **We did not reproduce everything.** On adders our shortcut gained about 2x, and on planted Hamiltonian cycles it lost. On multiplier problems with a fixed output, the standard solvers already take milliseconds on our instances.
- **Some shortcuts were given the original object** (the circuit or the graph), not only the encoded formula. The table in `results/RESULTS.md` says which.
- **All 47 Tier 1 instances were generated by us**, and those timings were taken on a heavily loaded laptop. The large ratios are robust to that; the small ones are not.
- **The SHA-256 nonce comparison crosses machines.** Our 47 s is on an Apple M3 and Frobenius's 87 s on a Ryzen 9 5950X, so the exact ratio means little. The point is only that a plain loop lands in the same range.
- **Tier 4 is not a claim about SHA-256 security, and nothing here is cryptanalysis.** Reduced to 13 to 20 rounds, the hash is far weaker than the full 64 rounds, and every instance has a planted solution. The instances are chosen so that a solver must reason rather than enumerate, not because they are cryptographically meaningful. The full-round nonce section only re-measures a published benchmark with k ≤ 32 unknown bits.
- **"Gave up" is a time limit, not a proof of hardness.** Ratios against a timeout are lower bounds.
- Nothing here is a new technique. Every method used is in the literature.

## Credits

Keith Adler, working with Claude (Anthropic). tenet-sat is by Keith Adler; lrat-trim is by Armin Biere and Florian Pollitt. CaDiCaL and Kissat are by Armin Biere and collaborators; `python-sat` is by Alexey Ignatiev and collaborators.

License: Apache-2.0.
