# Tier 3 timed test — 2026-12-01

20 fresh uniform-random 3-SAT instances at ratio 4.26, generated with the
challenge's own `shortcuts/tier3.py` (via `gen.random3`): `n400` seeds 100–109
and `n450` seeds 110–119. Posted for a timed run (Frobenius vs `march_cu -p`,
same machine, one core each).

- Per-file SHA-256: [`SHA256SUMS.txt`](SHA256SUMS.txt)
- All 20 in one download: [`tier3-timed-seeds100-119.zip`](tier3-timed-seeds100-119.zip)
  (`sha256 = 88725543bd7cfed6aa237aebec310d7631da170a090752e023d45b79deab72c9`)

Return per instance: the answer, seconds for each solver, and an LRAT proof for
every UNSAT. Proofs will be checked with tenet-sat and lrat-trim.

## Results

- Frobenius: all 20 answers certified, with times against march_cu. See [`CERTIFICATE.md`](CERTIFICATE.md).
- jksat: proofs for the 10 unsatisfiable instances, all certified. No times or models were sent. See [`CERTIFICATE-jksat.md`](CERTIFICATE-jksat.md).
