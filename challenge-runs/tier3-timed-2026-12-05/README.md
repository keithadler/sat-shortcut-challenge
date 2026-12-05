# Tier 3 timed test — 2026-12-05

20 fresh uniform-random 3-SAT instances at ratio 4.26, generated with the
challenge's own `shortcuts/gen.py` (`gen.random3`). Ten at `n400` and ten at
`n450`. The seeds were drawn at random (Python `secrets`, 100000–999999) at the
moment of posting, so no solver can have seen or been tuned to them.

| n   | seeds |
|-----|-------|
| 400 | 130528, 206383, 342784, 410331, 423730, 464028, 509067, 565165, 586166, 606150 |
| 450 | 618420, 654862, 715722, 756345, 786488, 818048, 883406, 890346, 895117, 986141 |

- Per-file SHA-256: [`SHA256SUMS.txt`](SHA256SUMS.txt)
- All 20 in one download: [`tier3-timed-2026-12-05.zip`](tier3-timed-2026-12-05.zip)
  (`sha256 = a78d5f37905bd8d52f9f23a90e91c42d5f5793e50dac01039b8a64055295fd5e`)

## Protocol

Run your solver and `march_cu -p` on the same machine, one core each.

Return per instance:

- the answer (SAT or UNSAT),
- wall-clock seconds for each solver,
- a satisfying assignment for every SAT answer,
- an LRAT proof for every UNSAT answer.

Models will be checked against the instances, and proofs with tenet-sat and
lrat-trim. Tier 3's bar is march_cu, the lookahead baseline, not Kissat (see
[`CHALLENGE.md`](../../CHALLENGE.md)).

## Earlier set, for comparison

The 2026-12-01 set ([`../tier3-timed-2026-12-01`](../tier3-timed-2026-12-01))
is still useful as a warm-up and for a direct comparison with Frobenius, jksat
and march_cu on the same instances. Its answers have been public since
2026-12-01, so only this fresh set counts as a timed result.

## Results

None yet.
