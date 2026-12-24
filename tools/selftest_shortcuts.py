#!/usr/bin/env python3
"""Check that the shortcuts still give the right answers.

The claim this repository rests on is that known shortcuts are both *fast* and *correct*.
Speed is measured elsewhere; this checks correctness, which is the part that could silently
rot. Two groups:

  structsat  reads plain CNF and must decide the XOR and pigeonhole families by the method
             we say decides them, with every model satisfying every clause;
  more       the circuit and board shortcuts, checked against the answer we publish.

    python3 tools/selftest_shortcuts.py          (needs python-sat for the CaDiCaL fallback)
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "shortcuts"))

# From the CNF alone: instance -> (expected answer, the method we expect to decide it).
FROM_CNF = [
    ("tier1/tseitin_n20_unsat",  "UNSAT", "xor-gauss"),
    ("tier1/tseitin_n30_unsat",  "UNSAT", "xor-gauss"),
    ("tier1/tseitin_n40_unsat",  "UNSAT", "xor-gauss"),
    ("tier1/tseitin_n100_unsat", "UNSAT", "xor-gauss"),
    ("tier1/tseitin_n200_unsat", "UNSAT", "xor-gauss"),
    ("tier1/tseitin_n40_sat",    "SAT",   "xor-gauss"),
    ("tier1/tseitin_n100_sat",   "SAT",   "xor-gauss"),
    ("tier1/tseitin_n200_sat",   "SAT",   "xor-gauss"),
    ("tier1/php_8_7",            "UNSAT", "matching"),
    ("tier1/php_9_8",            "UNSAT", "matching"),
    ("tier1/php_10_9",           "UNSAT", "matching"),
    ("tier1/php_11_10",          "UNSAT", "matching"),
    ("tier1/php_13_12",          "UNSAT", "matching"),
]


def check_from_cnf():
    import structsat
    failures = 0
    print("  Shortcuts that read only the CNF (shortcuts/structsat.py)")
    for name, expected, want_method in FROM_CNF:
        path = os.path.join(ROOT, "instances", name + ".cnf")
        if not os.path.exists(path):
            print(f"    \u2717 {os.path.basename(name):<24} missing from the repository")
            failures += 1
            continue

        clauses = structsat.read(path)
        started = time.process_time()
        satisfiable, model, method = structsat.solve(clauses)
        elapsed = (time.process_time() - started) * 1000
        got = "SAT" if satisfiable else "UNSAT"

        problems = []
        if got != expected:
            problems.append(f"answered {got}, expected {expected}")
        if method != want_method:
            problems.append(f"decided by {method}, expected {want_method}")
        if satisfiable and model is not None:
            assigned = set(model)
            bad = next((c for c in clauses if not any(l in assigned for l in c)), None)
            if bad is not None:
                problems.append(f"its model leaves clause {bad[:6]} unsatisfied")

        mark = "\u2717" if problems else "\u2713"
        print(f"    {mark} {os.path.basename(name):<24} {got:<6} by {method:<10} {elapsed:7.1f} ms")
        for problem in problems:
            print(f"        {problem}")
        failures += bool(problems)
    return failures, len(FROM_CNF)


def check_structured():
    """The shortcuts in more.py, given the original circuit or board as that file's table says."""
    import more
    cases = [
        ("chessboard_6x6_unsat",   "UNSAT", lambda: more.matching_solver(more.chessboard(6, False))),
        ("chessboard_8x8_unsat",   "UNSAT", lambda: more.matching_solver(more.chessboard(8, False))),
        ("chessboard_10x10_unsat", "UNSAT", lambda: more.matching_solver(more.chessboard(10, False))),
        ("chessboard_14x14_unsat", "UNSAT", lambda: more.matching_solver(more.chessboard(14, False))),
        ("chessboard_14x14_sat",   "SAT",   lambda: more.matching_solver(more.chessboard(14, True))),
        ("cec_adder_8b",           "UNSAT", lambda: more.sweep(more.cec("adder", 8)[0])),
        ("cec_adder_16b",          "UNSAT", lambda: more.sweep(more.cec("adder", 16)[0])),
        ("cec_adder_32b",          "UNSAT", lambda: more.sweep(more.cec("adder", 32)[0])),
        ("cec_mult_5x5",           "UNSAT", lambda: more.simulate(more.cec("mult", 5)[0])),
        ("cec_mult_6x6",           "UNSAT", lambda: more.simulate(more.cec("mult", 6)[0])),
        ("cec_mult_8x8",           "UNSAT", lambda: more.simulate(more.cec("mult", 8)[0])),
    ]
    failures = 0
    print("\n  Shortcuts given the circuit or the board (shortcuts/more.py)")
    for name, expected, call in cases:
        started = time.process_time()
        answer = call()
        elapsed = (time.process_time() - started) * 1000
        got = "gave up" if answer is None else ("SAT" if answer else "UNSAT")
        bad = got != expected
        failures += bad
        mark = "\u2717" if bad else "\u2713"
        note = ("expected " + expected) if bad else ""
        print(f"    {mark} {name:<24} {got:<8}{note:<20}{elapsed:7.1f} ms")
    return failures, len(cases)


def main():
    try:
        import structsat  # noqa: F401
        import more       # noqa: F401
    except ImportError as err:
        print(f"cannot import the shortcut modules ({err}).\nInstall python-sat:  pip install python-sat", file=sys.stderr)
        return 1

    failed_a, total_a = check_from_cnf()
    failed_b, total_b = check_structured()
    failures, total = failed_a + failed_b, total_a + total_b

    print()
    if failures:
        print(f"{failures} of {total} shortcut checks failed.")
        return 1
    print(f"All {total} shortcut answers are correct, each by the method we claim decides it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
