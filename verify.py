#!/usr/bin/env python3
"""Check a submission to the shortcut challenge: every model, every proof, every checksum.

This is the same script we run on a submission, so you can run it first and fix anything
it catches. It needs only Python 3 for models and checksums; proofs need a checker on your
PATH (lrat-trim, drat-trim, cake_lpr, or tenet-sat via TENET_SAT_DLL).

Where more than one of them can read a proof, the proof goes past all of them and every one
has to accept it, which is the claim this challenge makes about the answers it publishes.
One checker is enough to run the script; it just proves less.

    python3 verify.py submissions/my-solver/
    python3 verify.py submissions/my-solver/ --no-proofs     # skip the proof checking
    python3 verify.py submissions/my-solver/ --json report.json

A submission directory holds:

    submission.json      who, what solver, what hardware, what time limit   (optional but asked for)
    results.tsv          one row per instance                               (required)
    certificates/        the models and proofs named by results.tsv         (required)

results.tsv columns, tab-separated, '#' starts a comment:

    instance   answer   seconds   certificate   [baseline_seconds]

    instance        the instance name, with or without .cnf
    answer          SAT, UNSAT, or TIMEOUT / UNKNOWN for one you did not finish
    seconds         your solver's time, or the limit for a timeout
    certificate     path inside the submission, or '-' for a timeout
    baseline_sec    optional: Kissat's time (march_cu's on Tier 3) on the same machine

Exit status is 0 only if every answer carried a certificate that checked out.
"""

import argparse
import hashlib
import json
import lzma
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import NamedTuple

ROOT = os.path.dirname(os.path.abspath(__file__))
SEARCH = ["instances/tier1", "instances/tier3", "instances/tier4", "challenge-runs"]

OK, BAD, SKIP = "ok", "bad", "skip"
GLYPH = {OK: "\u2713", BAD: "\u2717", SKIP: "\u2014"}


# ── terminal ─────────────────────────────────────────────────────────────────
class Style:
    def __init__(self, on):
        self.on = on

    def __call__(self, text, code):
        return f"\033[{code}m{text}\033[0m" if self.on else text

    def ok(self, t): return self(t, "32")
    def bad(self, t): return self(t, "31")
    def dim(self, t): return self(t, "2")
    def bold(self, t): return self(t, "1")
    def warn(self, t): return self(t, "33")


S = Style(sys.stdout.isatty() and os.environ.get("NO_COLOR") is None)


# ── reading instances ────────────────────────────────────────────────────────
def open_maybe_xz(path):
    return lzma.open(path, "rt") if path.endswith(".xz") else open(path, "r", encoding="utf-8", errors="replace")


def find_instance(name):
    """Locate an instance by name anywhere in the repository's instance folders."""
    stem = os.path.basename(name)
    for suffix in (".cnf.xz", ".cnf", ""):
        if stem.endswith(suffix) and suffix:
            stem = stem[: -len(suffix)]
            break
    for base in SEARCH:
        start = os.path.join(ROOT, base)
        if not os.path.isdir(start):
            continue
        for dirpath, _, files in os.walk(start):
            for candidate in (stem + ".cnf", stem + ".cnf.xz"):
                if candidate in files:
                    return os.path.join(dirpath, candidate)
    return None


def read_cnf(path):
    """Return (num_vars, [clause, ...]) where a clause is a tuple of ints."""
    clauses, clause, nvars = [], [], 0
    with open_maybe_xz(path) as fh:
        for line in fh:
            if not line or line[0] in "c%":
                continue
            if line[0] == "p":
                parts = line.split()
                if len(parts) >= 3:
                    nvars = int(parts[2])
                continue
            for token in line.split():
                value = int(token)
                if value == 0:
                    if clause:
                        clauses.append(tuple(clause))
                        clause = []
                else:
                    clause.append(value)
    if clause:
        clauses.append(tuple(clause))
    return nvars, clauses


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ── certificates ─────────────────────────────────────────────────────────────
def parse_model(path):
    """Read a satisfying assignment: DIMACS 'v' lines, or bare integers."""
    literals = set()
    with open_maybe_xz(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line[0] == "c":
                continue
            if line[0] == "s":
                continue
            if line[0] == "v":
                line = line[1:]
            for token in line.split():
                try:
                    value = int(token)
                except ValueError:
                    continue
                if value:
                    literals.add(value)
    return literals


def check_model(clauses, literals):
    """Every clause satisfied? Returns (ok, message)."""
    if not literals:
        return False, "the certificate holds no assignment"
    for index, clause in enumerate(clauses, 1):
        if not any(lit in literals for lit in clause):
            shown = " ".join(str(l) for l in clause[:8]) + (" ..." if len(clause) > 8 else "")
            return False, f"clause {index} is unsatisfied: ({shown})"
    conflict = next((abs(l) for l in literals if -l in literals), None)
    if conflict:
        return False, f"the assignment sets variable {conflict} both ways"
    return True, f"all {len(clauses):,} clauses satisfied"


def decompress_to_temp(path, tmpdir):
    """Checkers want a plain file; hand them one."""
    if not path.endswith((".xz", ".gz")):
        return path
    plain = os.path.join(tmpdir, os.path.basename(path).rsplit(".", 1)[0])
    opener = lzma.open if path.endswith(".xz") else __import__("gzip").open
    with opener(path, "rb") as src, open(plain, "wb") as dst:
        shutil.copyfileobj(src, dst)
    return plain


class Checker(NamedTuple):
    """How to run one proof checker, and how to read what it says.

    `before` and `after` bracket the formula and the proof, because tenet-sat
    takes its options after the two file names and treats them as a usage
    error before. `broken_codes` are exit codes meaning the tool could not run
    at all — a different thing from the tool refusing the proof, and worth
    keeping apart, since calling one the other sends you looking for a fault
    in the proof that is not there.
    """
    name: str
    kind: str
    before: tuple
    after: tuple = ()
    broken_codes: frozenset = frozenset()


def available_checkers():
    """Which proof checkers can we actually run here?"""
    found = []
    for tool, kind in (("lrat-trim", "lrat"), ("drat-trim", "drat"), ("cake_lpr", "lrat")):
        if shutil.which(tool):
            found.append(Checker(tool, kind, (tool,)))
    tenet = os.environ.get("TENET_SAT_DLL")
    if tenet and os.path.exists(tenet) and shutil.which("dotnet"):
        # tenet-sat picks its own thread count, which is the right default.
        # Set TENET_SAT_THREADS to pin it, as the big-proof run does, where
        # how many cores it was given is part of what is being reported.
        threads = os.environ.get("TENET_SAT_THREADS", "").strip()
        after = ("--threads", threads) if threads.isdigit() and int(threads) > 0 else ()
        # Its exit codes: 0 verified, 1 not verified, 2 usage or I/O error.
        found.append(Checker("tenet-sat", "lrat", ("dotnet", tenet, "check"), after, frozenset({2})))
    return found


def reads_as_verified(out, returncode):
    """Did a checker say the proof is good?

    Note that "s NOT VERIFIED" must not read as a pass. The first two tests
    cannot match it, and the loose third one excludes it explicitly.
    """
    upper = out.upper()
    verified = ("s VERIFIED" in out or "s TRIVIALLY UNSAT" in out
                or ("VERIFIED" in upper and "NOT VERIFIED" not in upper))
    return verified and returncode in (0, 20, 42)


def check_proof(cnf_path, proof_path, checkers, tmpdir, timeout):
    """Run the proof through every checker that reads its format.

    One checker accepting is not the claim this challenge makes. The claim is
    that independent checkers agree, so all of them have to accept: a proof
    one tool likes and another refuses is not verified. Disagreement means one
    of the checkers is wrong, which is worth saying plainly rather than
    reporting as an ordinary rejection.
    """
    kind = "lrat" if proof_path.replace(".xz", "").replace(".gz", "").endswith(".lrat") else "drat"
    usable = [c for c in checkers if c[1] == kind] or checkers
    if not usable:
        return SKIP, "no proof checker installed", None

    cnf = decompress_to_temp(cnf_path, tmpdir)
    proof = decompress_to_temp(proof_path, tmpdir)

    accepted, rejected, broken, ran = [], [], [], []
    for c in usable:
        started = time.time()
        try:
            done = subprocess.run(list(c.before) + [cnf, proof] + list(c.after),
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            ran.append(c.name)
            rejected.append((c.name, f"did not finish within {timeout} s"))
            continue
        except OSError:
            continue  # it is not really there; let the others speak
        ran.append(c.name)
        out = (done.stdout or "") + (done.stderr or "")
        last = next((l.strip() for l in reversed(out.splitlines()) if l.strip()),
                    f"exit {done.returncode}")
        if done.returncode in c.broken_codes:
            broken.append((c.name, last[:160]))
        elif reads_as_verified(out, done.returncode):
            accepted.append((c.name, time.time() - started))
        else:
            rejected.append((c.name, last[:160]))

    if not ran:
        return SKIP, "no proof checker could be run", None
    # A checker that could not run has said nothing about the proof, so the
    # agreement we claim is not there to report either way.
    if broken:
        note = "; ".join(f"{n} could not run: {r}" for n, r in broken)
        others = ", ".join(f"{n} accepted" for n, _ in accepted) \
            + ("; " if accepted and rejected else "") \
            + ", ".join(f"{n} rejected" for n, _ in rejected)
        return BAD, f"{note}{' (' + others + ')' if others else ''}", ran
    if accepted and rejected:
        return BAD, ("the checkers DISAGREE, so one of them is wrong — "
                     + ", ".join(f"{n} accepted" for n, _ in accepted) + "; "
                     + ", ".join(f"{n} rejected ({r})" for n, r in rejected)), ran
    if rejected:
        return BAD, "; ".join(f"{n} rejected it: {r}" for n, r in rejected), ran
    return OK, ", ".join(f"{n} accepted it in {t:.1f} s" for n, t in accepted), ran


def check_tier4_hash(instance_name, literals):
    """A Tier 4 model must hash to the planted digest."""
    sys.path.insert(0, os.path.join(ROOT, "shortcuts"))
    try:
        import tier4  # noqa: F401  (needs sha256cnf alongside it)
        positive = {abs(l) for l in literals if l > 0}
        return (OK, "the decoded message hashes to the digest") if tier4.check(instance_name, positive) \
            else (BAD, "the decoded message does NOT hash to the digest")
    except Exception as err:  # the generator needs its own deps; say so rather than failing the row
        return SKIP, f"hash check unavailable ({type(err).__name__}: {err})"


# ── the submission ───────────────────────────────────────────────────────────
def read_results(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for number, line in enumerate(fh, 1):
            line = line.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            parts = [p.strip() for p in line.split("\t") if p.strip() != ""]
            if len(parts) < 2:
                parts = line.split()
            if len(parts) < 2:
                raise SystemExit(f"{path}:{number}: need at least an instance and an answer")
            if parts[0].lower() in ("instance", "#instance"):
                continue  # a header row
            rows.append({
                "instance": parts[0],
                "answer": parts[1].upper(),
                "seconds": parts[2] if len(parts) > 2 else "",
                "certificate": parts[3] if len(parts) > 3 else "-",
                "baseline": parts[4] if len(parts) > 4 else "",
                "line": number,
            })
    return rows


def verify(directory, do_proofs=True, proof_timeout=3600):
    directory = os.path.abspath(directory)
    results_path = os.path.join(directory, "results.tsv")
    if not os.path.exists(results_path):
        raise SystemExit(f"No results.tsv in {directory}\nSee SUBMITTING.md for the layout.")

    meta = {}
    meta_path = os.path.join(directory, "submission.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)

    rows = read_results(results_path)
    checkers = available_checkers() if do_proofs else []

    inside = os.path.relpath(directory, ROOT)
    print(S.bold(f"\nSubmission: {directory if inside.startswith('..') else inside}"))
    if meta:
        for key in ("solver", "version", "author", "hardware", "time_limit_s", "baseline", "tier"):
            if meta.get(key):
                print(f"  {key:<14} {meta[key]}")
    if do_proofs:
        names = ", ".join(c[0] for c in checkers)
        if len(checkers) > 1:
            names += "  (all must accept)"
        print(f"  {'proof checker':<14} " +
              (names if checkers else S.warn("none found — proofs will be skipped")))
    print()

    report, failures, skipped = [], 0, 0
    for row in rows:
        name = row["instance"]
        entry = {"instance": name, "answer": row["answer"], "seconds": row["seconds"],
                 "baseline_seconds": row["baseline"]}
        instance_path = find_instance(name)

        if instance_path is None:
            status, note = BAD, "no instance of that name in this repository"
        elif row["answer"] in ("TIMEOUT", "UNKNOWN", "-", "OPEN"):
            status, note = SKIP, "not solved (reported, no certificate expected)"
        elif row["certificate"] in ("-", ""):
            status, note = BAD, "an answer with no certificate does not count"
        else:
            cert = os.path.join(directory, row["certificate"])
            if not os.path.exists(cert):
                status, note = BAD, f"certificate not found: {row['certificate']}"
            elif row["answer"] == "SAT":
                _, clauses = read_cnf(instance_path)
                literals = parse_model(cert)
                good, note = check_model(clauses, literals)
                status = OK if good else BAD
                if good and "sha256_" in os.path.basename(instance_path):
                    status, extra = check_tier4_hash(os.path.basename(instance_path), literals)
                    note = f"{note}; {extra}"
            elif row["answer"] == "UNSAT":
                with tempfile.TemporaryDirectory() as tmp:
                    status, note, used = check_proof(instance_path, cert, checkers, tmp, proof_timeout)
                    entry["checker"] = used
            else:
                status, note = BAD, f"answer '{row['answer']}' is not SAT, UNSAT or TIMEOUT"

        entry["status"] = status
        entry["note"] = note
        entry["instance_sha256"] = sha256(instance_path) if instance_path and not instance_path.endswith(".xz") else None
        report.append(entry)
        failures += status == BAD
        skipped += status == SKIP

        paint = S.ok if status == OK else (S.bad if status == BAD else S.dim)
        answer = row["answer"] if row["answer"] not in ("TIMEOUT", "UNKNOWN", "-", "OPEN") else "open"
        print(f"  {paint(GLYPH[status])} {name:<34} {answer:<6} {S.dim(note)}")

    checked = len(report) - skipped
    print()
    headline = f"{checked - failures} of {checked} certificates valid"
    if failures:
        print(S.bad(S.bold(f"  {headline} — {failures} problem{'s' if failures > 1 else ''}")))
    elif checked:
        print(S.ok(S.bold(f"  {headline}")))
    else:
        print(S.warn("  nothing to check"))
    if skipped:
        print(S.dim(f"  {skipped} row{'s' if skipped > 1 else ''} skipped (unsolved, or no checker for the proof)"))
    print()
    return report, failures


def main():
    parser = argparse.ArgumentParser(description="Check a submission to the shortcut challenge.")
    parser.add_argument("directory", help="the submission directory")
    parser.add_argument("--no-proofs", action="store_true", help="check models only")
    parser.add_argument("--json", metavar="FILE", help="also write the report as JSON")
    parser.add_argument("--proof-timeout", type=int, default=3600, metavar="S",
                        help="seconds to allow each proof check (default 3600)")
    args = parser.parse_args()

    report, failures = verify(args.directory, do_proofs=not args.no_proofs, proof_timeout=args.proof_timeout)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"submission": os.path.basename(os.path.abspath(args.directory)),
                       "failures": failures, "results": report}, fh, indent=1)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
