# Submitting a result

Results are welcome from anyone, for any solver, whichever way they come out. We rerun what we
can and publish the outcome, including if it shows we were wrong to be cautious.

This page is the mechanics. [CHALLENGE.md](CHALLENGE.md) is the rules and what would count as new.

## The short version

```bash
git clone https://github.com/keithadler/sat-shortcut-challenge
cd sat-shortcut-challenge
```

Solve the instances, keep the certificates, lay them out as below, then:

```bash
python3 verify.py submissions/my-solver-2026-12/
```

If that prints `N of N certificates valid`, open a pull request or
[an issue](https://github.com/keithadler/sat-shortcut-challenge/issues/new?template=submission.yml).
Nothing about the check is private to us: it is the same script, on the same instances.

## The layout

```
submissions/<solver>-<yyyy-mm>/
├── submission.json      who, what solver, what hardware, what limit
├── results.tsv          one row per instance in the tier
└── certificates/
    ├── random3sat_n400_s100.lrat
    ├── random3sat_n400_s102.model
    └── …
```

### `results.tsv`

Tab-separated. `#` starts a comment. One row per instance **in the whole tier**, including the
ones you did not finish — a tier reported in part is not a result.

| column | meaning |
|---|---|
| `instance` | the instance name, with or without `.cnf` |
| `answer` | `SAT`, `UNSAT`, or `TIMEOUT` for one you did not finish |
| `seconds` | your solver's time, or the limit for a timeout |
| `certificate` | path inside the submission, or `-` for a timeout |
| `baseline_seconds` | optional but asked for: the baseline's time on the same machine |

```
# instance            answer   seconds  certificate                      baseline_seconds
random3sat_n400_s100  UNSAT    91.2     certificates/s100.lrat           132.4
random3sat_n400_s102  SAT      3.1      certificates/s102.model          4.0
random3sat_n450_s111  TIMEOUT  300      -                                287.9
```

### `submission.json`

```json
{
  "solver": "my-solver",
  "version": "a1b2c3d",
  "author": "your name, and a link if you like",
  "hardware": "AMD Ryzen 9 5950X, one core per solver",
  "time_limit_s": 300,
  "baseline": "Kissat 4.0.4 default options; march_cu 705b60c with -p",
  "tier": 3,
  "notes": "anything we would otherwise get wrong"
}
```

## Certificates

**A satisfying assignment** is DIMACS `v` lines, or just the literals. Both of these are read:

```
s SATISFIABLE
v -1 2 3 -4 5 0
```

**A proof of unsatisfiability** is DRAT or LRAT, binary or text, optionally `.xz` or `.gz`.
Name LRAT proofs `.lrat` so the right checker is chosen. They are often large — the proofs in
the December timed run were 0.8 to 17.8 GB each — so link them rather than committing them, and
we will fetch them.

**Tier 4** answers are checked by hashing: the model is decoded to a message, hashed, and
compared with the digest the instance fixes. `verify.py` does this automatically, and you can
do it yourself with `python3 shortcuts/tier4_check.py INSTANCE YOUR_OUTPUT`.

## Running the verifier

```bash
python3 verify.py submissions/my-solver-2026-12/
```

```bash
python3 verify.py submissions/my-solver-2026-12/ --no-proofs
```

Models and checksums need only Python 3. Proofs need a checker on your `PATH` — any of
`lrat-trim`, `drat-trim`, `cake_lpr`, or `tenet-sat` via `TENET_SAT_DLL` and `dotnet`.
`make solvers` builds them for you. Without one, proof rows are reported as skipped rather than
passed, so you will see at a glance that they were not checked.

There is a worked example in [`submissions/example-probsat/`](submissions/example-probsat):
the repository's own probSAT on the 15 satisfiable Tier 3 instances, with real models. It is
there to show the layout, and CI checks it on every push.

## What we do with it

1. Run `verify.py` over every certificate. Proofs go through **two** independent checkers,
   [tenet-sat](https://github.com/keithadler/tenet-sat) and
   [lrat-trim](https://github.com/arminbiere/lrat-trim), written by different people in
   different languages.
2. Rerun the solver ourselves where it is public and the hardware allows.
3. Write a certificate of verification under `challenge-runs/`, saying exactly what was checked,
   on what machine, with which tool versions — see
   [one we wrote earlier](challenge-runs/tier3-timed-2026-12-01/CERTIFICATE.md).
4. Add a line to [LEADERBOARD.md](LEADERBOARD.md) and publish it, whichever way it came out.

We will say plainly what the result does and does not show. If your solver wins, we will say so;
if a claim here turns out to be wrong, we will say that too.

## A timed run

The strongest version of the test, and the fairest to you: we generate instances at the moment
of posting with random seeds, so nobody can say afterwards that the instances were chosen.
[Ask for a set](https://github.com/keithadler/sat-shortcut-challenge/issues/new?template=timed-set.yml)
and we will post one.

## If you would rather not use GitHub

Open an issue with a link, or say so there and we will find another way. The point is the
result, not the process.
