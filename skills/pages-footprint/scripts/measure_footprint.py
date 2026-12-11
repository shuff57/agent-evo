#!/usr/bin/env python3
"""Measure what a git-connected static host (Cloudflare Pages, also Netlify/Vercel) clones and uploads.

    python3 measure_footprint.py [--repo .] [--ref HEAD] [--deploy-dir docs] [--top 25]

Prints, read-only:
  1. The checkout at REF: total bytes, UNIQUE bytes (what a shallow clone actually transfers; git sends each blob
     once), file count. Pages does a depth-1 clone, so history size does not matter for builds, only this.
  2. Unique bytes by (top folder, extension), largest first: where to cut.
  3. The deploy dir: file count (Pages Free caps a deployment at 20,000 files) and byte-identical copies in it
     (each copy counts against the cap; uploading one and serving the rest is the dedupe step).
Nothing here touches the network or changes the repo.
"""
from __future__ import annotations

import argparse
import collections
import os
import subprocess


def tree(repo: str, ref: str) -> list[tuple[str, str, int]]:
    out = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "-l", "-z", ref], check=True, capture_output=True).stdout
    rows = []
    for e in out.decode("utf-8", "replace").split("\0"):
        if not e:
            continue
        meta, path = e.split("\t", 1)
        f = meta.split()
        if f[3] != "-":
            rows.append((path, f[2], int(f[3])))
    return rows


def group(path: str, deploy: str) -> str:
    parts = path.split("/")
    ext = os.path.splitext(path)[1].lower() or "(none)"
    if parts[0] == deploy and len(parts) > 2:
        return f"{deploy}/{parts[1]}/… {ext}"
    return f"{parts[0]}{'/…' if len(parts) > 1 else ''} {ext}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--deploy-dir", default="docs", help="the build output folder Pages uploads")
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    rows = tree(a.repo, a.ref)
    uniq: dict[str, tuple[str, int]] = {}
    for p, sha, z in rows:
        uniq.setdefault(sha, (p, z))
    total, unique = sum(z for _, _, z in rows), sum(z for _, z in uniq.values())
    print(f"{a.ref}: {len(rows):,} files, checkout {total / 1e9:.2f} GB, unique (shallow-clone transfer) {unique / 1e9:.2f} GB")
    by, n = collections.Counter(), collections.Counter()
    for p, z in uniq.values():
        k = group(p, a.deploy_dir)
        by[k] += z
        n[k] += 1
    print(f"\nLargest groups by unique bytes (top {a.top}):")
    for k, v in by.most_common(a.top):
        print(f"  {v / 1e6:9.1f} MB {n[k]:7,d}  {k}")
    dep = [(p, sha, z) for p, sha, z in rows if p.startswith(a.deploy_dir + "/")]
    seen: dict[tuple[str, str], int] = collections.Counter()
    for p, sha, _ in dep:
        seen[(sha, os.path.splitext(p)[1].lower())] += 1
    copies = sum(c - 1 for c in seen.values() if c > 1)
    print(f"\n{a.deploy_dir}/: {len(dep):,} tracked files ({sum(z for *_, z in dep) / 1e9:.2f} GB); "
          f"{copies:,} are byte-identical copies of another (same extension). Pages Free cap: 20,000 files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
