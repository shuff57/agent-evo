#!/usr/bin/env python3
"""Upload one copy of each byte-identical file in a static deploy; the middleware serves the rest from it.

Run as a build step, in the Pages build command, AFTER anything else that removes files:

    python3 pages_dedupe.py [--deploy-dir docs] [--list] [--skip GLOB ...]

Groups files by content AND extension (so the kept copy has the same Content-Type), keeps the alphabetically first
path, deletes the others, and writes <deploy-dir>/_shared/dedupe-map.json {"/dropped/url": "/kept/url"}. The
middleware (references/middleware.md, serveDuplicate) answers a dropped URL with the kept file AT THE REQUESTED URL:
a rewrite, not a redirect, so relative links inside the copied folders keep working.

Never dropped, because something may read them WITHOUT going through the middleware (Functions calling
env.ASSETS.fetch, pretty URLs, per-path _headers rules): *.html, files at the deploy root, _shared/, and anything
matching --skip (add whatever your Functions read with env.ASSETS.fetch). Only extensions in EXTS are considered.
--list prints what would be dropped and changes nothing (use it in a pre-push file-count check).
With git available, only tracked files are considered (what the build checkout has).
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
from pathlib import Path

EXTS = {".js", ".mjs", ".css", ".json", ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".webm", ".png", ".jpg",
        ".jpeg", ".gif", ".svg", ".webp", ".txt", ".csv", ".map"}


def files(root: Path, deploy: str) -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", deploy], check=True, capture_output=True, cwd=root).stdout
        got = [p for p in out.decode("utf-8").split("\0") if p and (root / p).is_file()]
        if got:
            return got
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(p.relative_to(root).as_posix() for p in (root / deploy).rglob("*") if p.is_file())


def eligible(rel: str, deploy: str, skip: list[str]) -> bool:
    if not rel.startswith(deploy + "/") or rel.count("/") < 2 or rel.startswith(f"{deploy}/_shared/"):
        return False
    if any(fnmatch.fnmatchcase(rel, g) for g in skip):
        return False
    return os.path.splitext(rel)[1].lower() in EXTS


def plan(root: Path, deploy: str, skip: list[str]) -> dict[str, str]:
    groups: dict[tuple[str, str], list[str]] = {}
    for rel in files(root, deploy):
        p = root / rel
        if eligible(rel, deploy, skip) and p.is_file() and not p.is_symlink():
            key = (hashlib.sha256(p.read_bytes()).hexdigest(), os.path.splitext(rel)[1].lower())
            groups.setdefault(key, []).append(rel)
    drop = {}
    for paths in groups.values():
        keep, *rest = sorted(paths)
        for r in rest:
            drop[r] = keep
    return dict(sorted(drop.items()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deploy-dir", default="docs")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--skip", nargs="*", default=[], help="globs (repo-relative) never to drop")
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    root, deploy = Path(a.root).resolve(), a.deploy_dir.strip("/")
    drop = plan(root, deploy, a.skip)
    if a.list:
        for rel in drop:
            print(rel)
        return 0
    cut = len(deploy)
    out = root / deploy / "_shared" / "dedupe-map.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({d[cut:]: k[cut:] for d, k in drop.items()}, separators=(",", ":"), sort_keys=True)
                   + "\n", encoding="utf-8")
    for rel in drop:
        (root / rel).unlink()
    print(f"pages_dedupe: removed {len(drop)} byte-identical copies; map -> {out.relative_to(root).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
