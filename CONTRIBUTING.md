# Contributing

Submitting a solver result? That is [SUBMITTING.md](SUBMITTING.md). This page is about the
repository itself.

## What is most welcome

**Corrections to the reasoning.** This repository makes arguments, not just measurements — that
a table of thousand-fold wins is evidence about the problems rather than the solver, that the
SHA-256 nonce ratios measure hashing speed against CDCL, that running 2.4× slower than mining
software implies no pruning. If one of those is wrong, saying so is worth more than a patch.
Open an issue and say what would settle it.

**A better baseline.** If a known method beats one of ours on any family, that strengthens the
point rather than weakening it, and we will take it. The whole claim is that known methods are
strong; finding a stronger one is the same claim.

**Instances we cannot solve.** Tier 4 at 19 and 20 rounds is open because we do not know how to
do better. More problems of that shape — a clear structure, a planted answer, out of reach of
enumeration — would improve the test.

**Making it easier to take part.** Anything that lowers the cost of submitting a checked result.

## Running the checks

```bash
make check
```

That is what CI runs: every instance against its checksum, the verifier against its negative
controls, and the site's numbers against `results/`. It needs nothing but Python 3.

```bash
make shortcuts-test
```

The shortcut methods against the answers we publish. Needs `python-sat`.

```bash
make solvers
```

Builds kissat, cadical, lrat-trim and march_cu into `tools/bin`. There is also a
[Dockerfile](Dockerfile) with all of them if you would rather not.

## House rules for measurements

- **Say what machine, and when.** Every file under `results/` names the hardware and the date.
  A number without them is not reproducible, and several of ours were taken on a loaded laptop
  — which is said plainly rather than quietly.
- **Report what did not work.** Our own shortcut lost to CaDiCaL on planted Hamiltonian cycles
  and gained only about 2× on adders. Both are in the table.
- **A timeout is a lower bound, not a result.** Write it as `> 20 s`, never as a ratio.
- **Rerun `python3 docs/build_data.py`** after changing anything under `results/`, so the site
  cannot show a number that `results/` does not. CI fails if you forget.

## Changing the instances

Don't, unless you are adding new ones. The published checksums are what lets a submitter prove
they solved the same problems we did. New instances need an entry in the right
`results/MANIFEST-*.sha256`; `make instances` will tell you if something is missing.

## Tone

The thread that prompted this was a person making a strong claim about their own work in public.
Everything here is written to be something you would not mind being on the other end of. Please
keep submissions and reviews the same way — including when you think someone is wrong.
