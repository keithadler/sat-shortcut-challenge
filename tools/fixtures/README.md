# Fixtures

`chessboard_8x8_unsat.lrat.xz` is a genuine LRAT proof of unsatisfiability for
`instances/tier1/chessboard_8x8_unsat.cnf`, written by CaDiCaL 2.x with `--lrat`.

It is committed so that `tools/selftest_verify.py` can check the proof path without anyone
having to install a solver first: the proof must be accepted, and three deliberately broken
versions of it — checked against the wrong formula, cut short, and with one bit flipped — must
all be rejected. Those are the same three controls that `results/PROOFS-TENET-SAT.md` applies
to the checkers themselves.

It is also the smallest real proof in the repository, at 25 KB uncompressed, so it costs
nothing to carry.
