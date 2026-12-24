#!/usr/bin/env python3
"""Check every instance in the repository: the checksum in its manifest, and the DIMACS itself.

Anyone solving these needs to know they have the same bytes we do. This verifies that, and
also that each file is well-formed: the header counts match the clauses actually present and
no literal names a variable outside the declared range.

Tier 4 is stored xz-compressed; its manifest records the checksum of the *uncompressed* file,
so those are decompressed in memory before hashing.

    python3 tools/check_instances.py
    python3 tools/check_instances.py --quiet     # only the summary and any failures
"""
import hashlib
import lzma
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTANCES = os.path.join(ROOT, "instances")

# (manifest, how a manifest path maps to a file on disk)
MANIFESTS = [
    ("results/MANIFEST-tier1.sha256", lambda name: os.path.join(INSTANCES, "tier1", name)),
    ("results/MANIFEST-tier3.sha256", lambda name: os.path.join(INSTANCES, name)),
    ("results/MANIFEST-tier4.sha256", lambda name: os.path.join(INSTANCES, name + ".xz")),
]


def content_of(path):
    """Raw bytes of the DIMACS file, decompressing .xz so the hash matches the manifest."""
    if path.endswith(".xz"):
        with lzma.open(path, "rb") as fh:
            return fh.read()
    with open(path, "rb") as fh:
        return fh.read()


def check_dimacs(raw):
    """Header counts against reality. Returns a complaint, or None if the file is sound."""
    declared_vars = declared_clauses = None
    clauses = 0
    open_clause = False
    biggest = 0
    for line in raw.decode("utf-8", "replace").splitlines():
        if not line or line[0] in "c%":
            continue
        if line[0] == "p":
            parts = line.split()
            if len(parts) < 4 or parts[1] != "cnf":
                return f"bad header: {line.strip()!r}"
            declared_vars, declared_clauses = int(parts[2]), int(parts[3])
            continue
        if declared_vars is None:
            return "clauses appear before the p-line"
        for token in line.split():
            try:
                value = int(token)
            except ValueError:
                return f"not an integer: {token!r}"
            if value == 0:
                if open_clause:
                    clauses += 1
                    open_clause = False
            else:
                open_clause = True
                biggest = max(biggest, abs(value))
    if open_clause:
        return "the last clause has no terminating 0"
    if declared_vars is None:
        return "no p-line"
    if clauses != declared_clauses:
        return f"header says {declared_clauses} clauses, found {clauses}"
    if biggest > declared_vars:
        return f"header says {declared_vars} variables, but literal {biggest} appears"
    return None


def main():
    quiet = "--quiet" in sys.argv
    checked = bad = 0
    problems = []

    for manifest, locate in MANIFESTS:
        manifest_path = os.path.join(ROOT, manifest)
        if not os.path.exists(manifest_path):
            problems.append(f"{manifest}: missing")
            bad += 1
            continue
        tier = os.path.basename(manifest).replace("MANIFEST-", "").replace(".sha256", "")
        rows = [line.split(None, 1) for line in open(manifest_path) if line.strip()]
        tier_bad = 0

        for want, name in rows:
            name = name.strip()
            path = locate(name)
            checked += 1
            if not os.path.exists(path):
                problems.append(f"{name}: not in the repository")
                tier_bad += 1
                continue
            raw = content_of(path)
            got = hashlib.sha256(raw).hexdigest()
            if got != want:
                problems.append(f"{name}: checksum {got[:12]}… does not match {want[:12]}…")
                tier_bad += 1
                continue
            complaint = check_dimacs(raw)
            if complaint:
                problems.append(f"{name}: {complaint}")
                tier_bad += 1

        bad += tier_bad
        if not quiet:
            mark = "\u2713" if tier_bad == 0 else "\u2717"
            print(f"  {mark} {tier:<6} {len(rows) - tier_bad}/{len(rows)} files match their checksum and parse as DIMACS")

    # anything on disk that no manifest covers
    listed = {os.path.basename(locate(name.strip()))
              for manifest, locate in MANIFESTS
              if os.path.exists(os.path.join(ROOT, manifest))
              for _, name in (line.split(None, 1) for line in open(os.path.join(ROOT, manifest)) if line.strip())}
    for tier in sorted(os.listdir(INSTANCES)):
        folder = os.path.join(INSTANCES, tier)
        if not os.path.isdir(folder):
            continue
        for found in sorted(os.listdir(folder)):
            if found not in listed:
                problems.append(f"instances/{tier}/{found}: present but not in any manifest")
                bad += 1

    print()
    if problems:
        for problem in problems:
            print(f"  \u2717 {problem}")
        print(f"\n{bad} problem(s) across {checked} instances.")
        return 1
    print(f"All {checked} instances match their checksums and parse as well-formed DIMACS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
