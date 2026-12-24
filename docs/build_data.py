"""Build docs/data.json from the result files, so the site cannot drift from the measurements.

Every number the site shows is extracted here from a file under results/ or challenge-runs/.
Nothing is typed in twice. CI runs this with --check to fail if docs/data.json is stale.

Usage: python3 docs/build_data.py [--check]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "data.json")
OUT_JS = os.path.join(HERE, "assets", "data.js")


def rows_of(markdown, after):
    """The rows of the first pipe-table that follows the heading//text `after`."""
    body = markdown.split(after, 1)[1]
    out = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if out:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        out.append(cells)
    return out[1:]  # drop the header row


def ms(text):
    """'0.30 ms' -> 0.3 | '> 20 s' -> (20000, True) | 'not tried' -> None."""
    text = text.strip().replace("**", "").replace(",", "")
    if not text or text in ("not tried", "—", "-"):
        return None, False
    over = text.startswith(">")
    text = text.lstrip("> ").strip()
    m = re.match(r"([\d.]+)\s*(ms|s)?", text)
    if not m:
        return None, False
    value = float(m.group(1))
    return (value * 1000 if m.group(2) == "s" else value), over


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def tier1():
    md = read("results/RESULTS.md")
    out = []
    for run, after, limit in (
        ("bench", "## First run (`bench.py 20`, limit 20 s)", 20),
        ("more", "## Second run (`more.py 10`, limit 10 s)", 10),
    ):
        for cells in rows_of(md, after):
            name, nvars, nclauses, spec, cadical, kissat = cells[:6]
            method = cells[6] if len(cells) > 6 else ""
            spec_ms, spec_over = ms(spec)
            cad_ms, cad_over = ms(cadical)
            kis_ms, kis_over = ms(kissat)
            out.append({
                "instance": name,
                "vars": int(nvars.replace(",", "")),
                "clauses": int(nclauses.replace(",", "")),
                "specialised_ms": spec_ms, "specialised_timeout": spec_over,
                "cadical_ms": cad_ms, "cadical_timeout": cad_over,
                "kissat_ms": kis_ms, "kissat_timeout": kis_over,
                "method": method,
                "family": family_of(name),
                "run": run, "limit_s": limit,
            })
    return out


def family_of(name):
    for prefix, label in (
        ("tseitin", "Tseitin XOR"), ("php", "Pigeonhole"), ("chessboard", "Mutilated chessboard"),
        ("cec_adder", "Adder equivalence"), ("cec_mult", "Multiplier equivalence"),
        ("mult_target", "Multiplier, fixed output"), ("ham_", "Hamiltonian cycle"),
        ("xor_plus", "XOR plus clauses"), ("random3sat", "Random 3-SAT"), ("sha256", "SHA-256"),
    ):
        if name.startswith(prefix):
            return label
    return "Other"


def tier3():
    """Kissat baseline, plus march_cu and probSAT where they were run."""
    march, local = {}, {}
    for cells in rows_of(read("results/TIER3-LOOKAHEAD.md"), "# Tier 3 lookahead baseline"):
        march[cells[0].replace(".cnf", "")] = float(cells[2])
    for cells in rows_of(read("results/TIER3-LOCALSEARCH.md"), "The Kissat column is CPU seconds"):
        local[cells[0].replace(".cnf", "")] = {"median_ms": float(cells[1]), "slowest_ms": float(cells[2])}

    out = []
    for line in read("results/tier3-kissat.tsv").splitlines():
        if not line.strip():
            continue
        name, answer, seconds = line.split("\t")
        name = name.replace(".cnf", "")
        m = re.match(r"random3sat_n(\d+)_s(\d+)", name)
        solved = answer in ("SAT", "UNSAT")
        out.append({
            "instance": name, "n": int(m.group(1)), "seed": int(m.group(2)),
            "answer": answer if solved else "open",
            "kissat_s": float(seconds), "kissat_solved": solved,
            "march_cu_s": march.get(name), "probsat": local.get(name),
        })
    return out


def tier4():
    rounds_free = {}
    for cells in rows_of(read("results/TIER4-BASELINE.md"), "## Results"):
        rounds_free[cells[0]] = (int(cells[1]), int(cells[2]))
    out = []
    for line in read("results/tier4-kissat.tsv").splitlines():
        if not line.strip():
            continue
        name, answer, seconds = line.split("\t")
        rounds, free = rounds_free[name]
        out.append({
            "instance": name, "rounds": rounds, "free_bits": free,
            "answer": "SAT" if answer.startswith("SAT") else "open",
            "hash_verified": "hash verified" in answer,
            "kissat_s": float(seconds), "kissat_solved": answer.startswith("SAT"),
        })
    return out


def timed_run():
    """The 2026-12-01 timed test: the answers that were certified, per solver."""
    md = read("challenge-runs/tier3-timed-2026-12-01/CERTIFICATE.md")
    frobenius = []
    for cells in rows_of(md, "## Result"):
        size = cells[2]
        gb = float(size.split()[0]) if size.endswith("GB") else None
        frobenius.append({
            "instance": cells[0], "answer": cells[1], "proof_gb": gb,
            "tenet_sat": cells[3].startswith("VERIFIED"), "lrat_trim": cells[4].startswith("VERIFIED"),
        })
    jk = read("challenge-runs/tier3-timed-2026-12-01/CERTIFICATE-jksat.md")
    jksat = []
    for cells in rows_of(jk, "## Result"):
        jksat.append({
            "instance": cells[0], "answer": "UNSAT",
            "proof_gb": float(cells[1].split()[0]),
            "tenet_sat": cells[2].startswith("VERIFIED"), "lrat_trim": cells[3].startswith("VERIFIED"),
        })
    return {"frobenius": frobenius, "jksat": jksat}


def nonce():
    """The k=32 SHA-256 nonce comparison, from the README table."""
    out = []
    for cells in rows_of(read("README.md"), "We wrote that loop in plain C"):
        out.append({"what": cells[0].replace("**", ""), "seconds": float(re.search(r"([\d.]+)", cells[1]).group(1))})
    return out


def counts():
    return {
        tier: len([f for f in os.listdir(os.path.join(ROOT, "instances", tier))])
        for tier in sorted(os.listdir(os.path.join(ROOT, "instances")))
        if os.path.isdir(os.path.join(ROOT, "instances", tier))
    }


def build():
    t1, t3, t4 = tier1(), tier3(), tier4()
    timed = timed_run()
    data = {
        "note": "Generated by docs/build_data.py from results/ and challenge-runs/. Do not edit by hand.",
        "instance_counts": counts(),
        "tier1": t1,
        "tier3": t3,
        "tier4": t4,
        "timed_2026_12_01": timed,
        "nonce_k32": nonce(),
        "summary": {
            "tier1_instances": len(t1),
            "tier1_shortcut_wins_over_1000x": sum(
                1 for r in t1 if r["specialised_ms"] and r["kissat_ms"]
                and r["kissat_ms"] / r["specialised_ms"] >= 1000),
            "tier3_total": len(t3),
            "tier3_kissat_solved": sum(1 for r in t3 if r["kissat_solved"]),
            "tier3_open": sum(1 for r in t3 if not r["kissat_solved"]),
            "tier4_total": len(t4),
            "tier4_kissat_solved": sum(1 for r in t4 if r["kissat_solved"]),
            "timed_frobenius_certified": len(timed["frobenius"]),
            "timed_jksat_certified": len(timed["jksat"]),
        },
    }
    return data


def main():
    data = build()
    text = json.dumps(data, indent=1, sort_keys=False) + "\n"
    # The page loads data.js with a <script> tag, so it works from file:// as well as over http.
    js = "window.CHALLENGE_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n"
    if "--check" in sys.argv:
        stale = [
            name for name, path, want in (("docs/data.json", OUT, text), ("docs/assets/data.js", OUT_JS, js))
            if (open(path, encoding="utf-8").read() if os.path.exists(path) else "") != want
        ]
        if stale:
            print(f"Stale: {', '.join(stale)}. Run: python3 docs/build_data.py", file=sys.stderr)
            return 1
        print("docs/data.json and docs/assets/data.js are up to date.")
        return 0
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write(js)
    s = data["summary"]
    print(f"Wrote {os.path.relpath(OUT, ROOT)}: "
          f"{s['tier1_instances']} Tier 1, {s['tier3_total']} Tier 3, {s['tier4_total']} Tier 4, "
          f"{s['timed_frobenius_certified']} certified in the timed run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
