## What this changes

<!-- One or two sentences. -->

## If this is a submission

- [ ] It lives in `submissions/<solver>-<date>/` with `results.tsv` and `certificates/`
- [ ] `python3 verify.py submissions/<dir>/` passes on my machine
- [ ] Every instance in the tier is reported, timeouts included
- [ ] The baseline (Kissat, plus `march_cu -p` on Tier 3) was run on the same machine, one core each
- [ ] The hardware and the time limit are in `submission.json`

## If this changes numbers or instances

- [ ] `python3 tools/check_instances.py` passes
- [ ] `python3 docs/build_data.py` has been rerun so the site matches `results/`
- [ ] The result file under `results/` says what machine it was measured on, and when

## If this changes the argument

Say what you think is wrong and what would settle it. Disagreement about the reasoning is
as welcome as a patch.
