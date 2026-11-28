#!/usr/bin/env python3
"""Build the submission copy from the working copy and verify byte-identical runtime files.

Layout produced:
  submission/SKILL.md, references/, scripts/, assets/   (copied from skill/, byte-identical)
  submission/README.md, examples/                       (submission-only docs)

Exit 0 only when hashes match and package limits hold.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill")
DST = os.path.join(ROOT, "submission")
RUNTIME = ["SKILL.md", "references", "scripts", "assets"]
MAX_FILES, MAX_EACH, MAX_TOTAL = 50, 500 * 1024, 2 * 1024 * 1024


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_files(base: str):
    for dirpath, _, files in os.walk(base):
        for f in sorted(files):
            yield os.path.join(dirpath, f)


def main() -> None:
    if os.path.abspath(DST) != os.path.join(os.path.abspath(ROOT), "submission"):
        print("refusing: unexpected destination", DST, file=sys.stderr)
        sys.exit(2)
    os.makedirs(DST, exist_ok=True)

    # remove only the managed runtime entries, then recopy
    for name in RUNTIME:
        target = os.path.join(DST, name)
        if os.path.isdir(target):
            shutil.rmtree(target)
        elif os.path.isfile(target):
            os.remove(target)

    hashes = {}
    for name in RUNTIME:
        src = os.path.join(SRC, name)
        dst = os.path.join(DST, name)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    for f in walk_files(SRC):
        rel = os.path.relpath(f, SRC)
        hashes[rel] = sha256(f)

    # submission-only docs: examples/ plus a runnable copy of the fixture generator
    examples_src = os.path.join(ROOT, "examples")
    examples_dst = os.path.join(DST, "examples")
    if os.path.isdir(examples_dst):
        shutil.rmtree(examples_dst)
    if os.path.isdir(examples_src):
        shutil.copytree(examples_src, examples_dst)
    gen_src = os.path.join(ROOT, "tests", "make_synthetic_pdf.py")
    if os.path.isfile(gen_src):
        shutil.copy2(gen_src, os.path.join(examples_dst, "make_example_pdf.py"))

    # verify byte-identical copies
    mismatched = []
    for rel, digest in hashes.items():
        target = os.path.join(DST, rel)
        if not os.path.isfile(target) or sha256(target) != digest:
            mismatched.append(rel)

    # package limits over the runtime files only
    files = list(walk_files(SRC))
    sizes = [os.path.getsize(f) for f in files]
    too_big = [os.path.relpath(f, SRC) for f in files if os.path.getsize(f) > MAX_EACH]
    non_utf8 = []
    for f in files:
        try:
            with open(f, "rb") as fh:
                fh.read().decode("utf-8")
        except UnicodeDecodeError:
            non_utf8.append(os.path.relpath(f, SRC))

    manifest = {
        "runtime_files": len(files),
        "total_bytes": sum(sizes),
        "max_file_bytes": max(sizes) if sizes else 0,
        "files": {os.path.relpath(f, SRC): {"sha256": sha256(f), "bytes": os.path.getsize(f)}
                  for f in files},
    }
    aggregate = hashlib.sha256()
    for rel in sorted(manifest["files"]):
        aggregate.update(f"{rel}:{manifest['files'][rel]['sha256']}\n".encode())
    manifest["aggregate_sha256"] = aggregate.hexdigest()
    with open(os.path.join(ROOT, "docs", "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    problems = []
    if mismatched:
        problems.append(f"hash mismatch: {mismatched}")
    if len(files) > MAX_FILES:
        problems.append(f"file count {len(files)} > {MAX_FILES}")
    if too_big:
        problems.append(f"oversized: {too_big}")
    if sum(sizes) > MAX_TOTAL:
        problems.append(f"total {sum(sizes)} > {MAX_TOTAL}")
    if non_utf8:
        problems.append(f"non-utf8: {non_utf8}")

    print(json.dumps({
        "runtime_files": len(files),
        "total_bytes": sum(sizes),
        "hash_mismatch": mismatched,
        "problems": problems,
        "submission": DST,
    }, ensure_ascii=False, indent=2))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
