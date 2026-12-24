#!/usr/bin/env python3
"""Negative controls for verify.py.

A checker that accepts everything would also print "valid", so this feeds verify.py
certificates that MUST be rejected and fails if any of them slips through. It mirrors the
negative controls in results/PROOFS-TENET-SAT.md, which do the same for the proof checkers.

    python3 tools/selftest_verify.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOOD = os.path.join(ROOT, "submissions", "example-probsat")
PY = sys.executable or "python3"


def run_verify(directory):
    done = subprocess.run([PY, os.path.join(ROOT, "verify.py"), directory, "--no-proofs"],
                          capture_output=True, text=True, cwd=ROOT,
                          env=dict(os.environ, NO_COLOR="1"))
    return done.returncode, done.stdout + done.stderr


def make_case(tmp, name, mutate):
    """Copy the good submission, break it the given way, return the path."""
    target = os.path.join(tmp, name)
    shutil.copytree(GOOD, target)
    mutate(target)
    return target


def falsify_one_clause(path):
    """Set every literal of the instance's first clause to false.

    That clause is then unsatisfied by construction, so this control does not depend on
    luck the way flipping an arbitrary variable would.
    """
    model = os.path.join(path, "certificates", "random3sat_n300_s2.model")
    first = []
    with open(os.path.join(ROOT, "instances", "tier3", "random3sat_n300_s2.cnf")) as fh:
        for line in fh:
            if line[:1] in ("c", "p", "%", "") or not line.strip():
                continue
            first = [int(t) for t in line.split() if int(t) != 0]
            if first:
                break
    forced = {-lit for lit in first}                      # the clause's literals, all false
    kept = [lit for lit in read_literals(model) if abs(lit) not in {abs(l) for l in first}]
    write_literals(model, kept + sorted(forced, key=abs))


def read_literals(model):
    out = []
    for line in open(model):
        line = line[1:] if line[:1] == "v" else line
        out += [int(t) for t in line.split() if t.lstrip("-").isdigit() and int(t) != 0]
    return out


def write_literals(model, literals):
    with open(model, "w") as fh:
        for i in range(0, len(literals), 20):
            fh.write("v " + " ".join(str(l) for l in literals[i:i + 20]) + "\n")
        fh.write("v 0\n")


def wrong_instance(path):
    """A valid model, but for a different formula."""
    certs = os.path.join(path, "certificates")
    shutil.copy(os.path.join(certs, "random3sat_n500_s2.model"),
                os.path.join(certs, "random3sat_n300_s2.model"))


def drop_the_certificate(path):
    """Claim SAT but send nothing."""
    rows = open(os.path.join(path, "results.tsv")).read().splitlines()
    out = []
    for row in rows:
        parts = row.split("\t")
        if len(parts) > 3 and parts[1] == "SAT":
            parts[3] = "-"
            row = "\t".join(parts)
        out.append(row)
    open(os.path.join(path, "results.tsv"), "w").write("\n".join(out) + "\n")


def empty_certificate(path):
    open(os.path.join(path, "certificates", "random3sat_n300_s2.model"), "w").write("")


def contradictory_model(path):
    model = os.path.join(path, "certificates", "random3sat_n300_s2.model")
    open(model, "a").write("v 1 -1 0\n")


def unknown_instance(path):
    with open(os.path.join(path, "results.tsv"), "a") as fh:
        fh.write("random3sat_n999_s9\tSAT\t1.0\tcertificates/random3sat_n300_s2.model\t-\n")


def missing_file(path):
    os.remove(os.path.join(path, "certificates", "random3sat_n300_s2.model"))


CASES = [
    ("a model that falsifies one clause", falsify_one_clause),
    ("a model for the wrong instance", wrong_instance),
    ("SAT claimed with no certificate", drop_the_certificate),
    ("an empty certificate file", empty_certificate),
    ("a model that sets a variable both ways", contradictory_model),
    ("an instance that does not exist", unknown_instance),
    ("a certificate named but not present", missing_file),
]


FIXTURE = os.path.join(ROOT, "tools", "fixtures", "chessboard_8x8_unsat.lrat.xz")


def proof_controls(tmp):
    """The same three controls PROOFS-TENET-SAT.md applies to the checkers, applied to verify.py.

    Skipped when no proof checker is installed — in that case verify.py reports proof rows as
    skipped rather than passed, which is itself the safe behaviour.
    """
    import lzma
    sys.path.insert(0, ROOT)
    import verify as verifier

    checkers = verifier.available_checkers()
    if not checkers:
        print("\nProof controls: skipped, no checker installed")
        print("  (install lrat-trim, or run `make solvers`, to exercise the proof path)")
        return 0, 0
    # Say which ones ran. Whether the proofs went past one checker or several
    # is the difference between the claim this repository makes and a weaker
    # one, so it should be visible in the log rather than inferred.
    print(f"\nChecking proofs with: {', '.join(c[0] for c in checkers)}")
    if not os.path.exists(FIXTURE):
        print(f"\nProof controls: missing fixture {FIXTURE}")
        return 1, 1

    with lzma.open(FIXTURE, "rb") as fh:
        proof = fh.read()

    def build(name, rows, write):
        path = os.path.join(tmp, name)
        os.makedirs(os.path.join(path, "certificates"), exist_ok=True)
        write(os.path.join(path, "certificates"))
        open(os.path.join(path, "results.tsv"), "w").write(rows)
        return path

    whole = lambda d: open(os.path.join(d, "p.lrat"), "wb").write(proof)
    cut = lambda d: open(os.path.join(d, "p.lrat"), "wb").write(proof[: len(proof) // 2])

    def flipped(d):
        damaged = bytearray(proof)
        damaged[len(damaged) // 3] ^= 0x40
        open(os.path.join(d, "p.lrat"), "wb").write(bytes(damaged))

    row = "chessboard_8x8_unsat\tUNSAT\t0.01\tcertificates/p.lrat\t-\n"
    wrong_row = "chessboard_10x10_unsat\tUNSAT\t0.01\tcertificates/p.lrat\t-\n"

    cases = [
        ("the real proof is accepted", build("proof-good", row, whole), 0),
        ("the same proof against another formula", build("proof-wrong", wrong_row, whole), 1),
        ("the proof cut in half", build("proof-cut", row, cut), 1),
        ("the proof with one bit flipped", build("proof-flip", row, flipped), 1),
    ]

    print("\nProof controls: a real LRAT proof, and three broken versions of it")
    failures = 0
    for label, path, want in cases:
        code, output = run_verify_with_proofs(path)
        good = (code == 0) if want == 0 else (code != 0)
        # A broken proof that one checker refuses and another accepts also comes
        # back as a rejection, so the exit code alone would hide the worse fault
        # of the two checkers disagreeing. Say so instead of passing quietly.
        split = "DISAGREE" in output
        if split:
            good = False
        failures += not good
        verdict = "accepted" if code == 0 else "rejected"
        if split:
            verdict = "rejected, but THE CHECKERS DISAGREED — one of them is wrong"
        print(f"  {'ok   ' if good else 'FAIL '} {label} — {verdict}")
    return failures, len(cases)


def agreement_controls(tmp):
    """Does a proof really have to satisfy every checker, not just the first one?

    The checkers here are stubs that answer as they are told, so the question
    being asked is about verify.py's rule rather than about any real checker,
    and the controls run anywhere — no checker need be installed.
    """
    sys.path.insert(0, ROOT)
    import verify as verifier

    if not os.path.exists(FIXTURE):
        print(f"\nAgreement controls: missing fixture {FIXTURE}")
        return 1, 1

    stub_path = os.path.join(tmp, "stub_checker.py")
    with open(stub_path, "w") as fh:
        fh.write(
            "import sys\n"
            "if sys.argv[1] == 'accept':\n"
            "    print('s VERIFIED'); sys.exit(0)\n"
            "if sys.argv[1] == 'broken':\n"
            "    print('usage: checker check FORMULA PROOF'); sys.exit(2)\n"
            "print('s NOT VERIFIED'); print('c step 7 is not implied'); sys.exit(1)\n"
        )

    def stub(answer):
        # Exit 2 means the tool could not run, as it does for tenet-sat.
        return verifier.Checker(f"stub-{answer}", "lrat",
                                (sys.executable, stub_path, answer),
                                broken_codes=frozenset({2}))

    cnf = os.path.join(ROOT, "instances", "tier1", "chessboard_8x8_unsat.cnf")
    cases = [
        ("both checkers accept it",            [stub("accept"), stub("accept")], verifier.OK),
        ("the second one refuses",             [stub("accept"), stub("refuse")], verifier.BAD),
        ("the first one refuses",              [stub("refuse"), stub("accept")], verifier.BAD),
        ("both refuse",                        [stub("refuse"), stub("refuse")], verifier.BAD),
    ]

    print("\nAgreement controls: one checker accepting must not be enough")
    failures = 0
    for label, checkers, want in cases:
        with tempfile.TemporaryDirectory() as box:
            status, note, _ = verifier.check_proof(cnf, FIXTURE, checkers, box, 120)
        if status != want:
            failures += 1
            print(f"  FAIL  {label} — wanted {want}, got {status} ({note})")
        else:
            print(f"  ok    {label} — {status}")

    # A split decision means one of the checkers is wrong, which is a different
    # and more serious thing than a proof both of them refuse.
    with tempfile.TemporaryDirectory() as box:
        _, note, _ = verifier.check_proof(cnf, FIXTURE, [stub("accept"), stub("refuse")], box, 120)
    if "DISAGREE" in note:
        print("  ok    a split decision is named as a disagreement")
    else:
        failures += 1
        print(f"  FAIL  a split decision was reported as an ordinary rejection: {note}")

    # And a checker that cannot be run must not be counted as having agreed.
    ghost = verifier.Checker("ghost", "lrat", ("/nonexistent/checker",))
    with tempfile.TemporaryDirectory() as box:
        status, note, ran = verifier.check_proof(cnf, FIXTURE, [ghost, stub("accept")], box, 120)
    if ran == ["stub-accept"] and status == verifier.OK:
        print("  ok    a checker that will not start is left out, not counted as agreeing")
    else:
        failures += 1
        print(f"  FAIL  a checker that will not start was mishandled: {status} {note} {ran}")

    # A checker that starts and then fails on its own arguments has said
    # nothing about the proof. Reporting that as a refusal would read as the
    # two checkers disagreeing and send someone hunting a fault in the proof.
    with tempfile.TemporaryDirectory() as box:
        status, note, _ = verifier.check_proof(
            cnf, FIXTURE, [stub("accept"), stub("broken")], box, 120)
    if status == verifier.BAD and "could not run" in note and "DISAGREE" not in note:
        print("  ok    a checker that fails to run is reported as such, not as a disagreement")
    else:
        failures += 1
        print(f"  FAIL  a broken checker was misreported: {status} — {note}")

    return failures, len(cases) + 3


def run_verify_with_proofs(directory):
    done = subprocess.run([PY, os.path.join(ROOT, "verify.py"), directory, "--proof-timeout", "300"],
                          capture_output=True, text=True, cwd=ROOT,
                          env=dict(os.environ, NO_COLOR="1"))
    return done.returncode, done.stdout + done.stderr


def main():
    if not os.path.isdir(GOOD):
        print(f"missing the example submission at {GOOD}", file=sys.stderr)
        return 1

    print("Control: the good submission must pass")
    code, output = run_verify(GOOD)
    if code != 0:
        print("  FAIL — the valid example did not pass verify.py\n")
        print(output)
        return 1
    print("  ok — accepted\n")

    print("Negative controls: each of these must be rejected")
    failures = 0
    total = len(CASES)
    with tempfile.TemporaryDirectory() as tmp:
        for index, (label, mutate) in enumerate(CASES):
            path = make_case(tmp, f"case{index}", mutate)
            code, output = run_verify(path)
            if code == 0:
                failures += 1
                print(f"  FAIL  {label} — verify.py accepted it")
            else:
                print(f"  ok    {label} — rejected")

        proof_failures, proof_total = proof_controls(tmp)
        failures += proof_failures
        total += proof_total

        agree_failures, agree_total = agreement_controls(tmp)
        failures += agree_failures
        total += agree_total

    print()
    if failures:
        print(f"{failures} of {total} controls did not behave as they must.")
        return 1
    print(f"All {total} controls behaved correctly: valid certificates accepted, broken ones rejected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
