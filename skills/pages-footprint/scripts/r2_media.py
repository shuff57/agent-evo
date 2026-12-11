#!/usr/bin/env python3
"""Keep heavy media out of git: R2 holds the bytes, a committed manifest records them.

Config: `r2-media.json` at the repo root (see ../references/config.md):

    {
      "bucket": "my-site-media",
      "site": "https://example.com",               # public origin that serves the "served" files (for pull)
      "deploy_dir": "docs",                         # build output Pages uploads; served keys are relative to it
      "manifest": "r2-media-manifest.json",         # committed: {key: {"sha256", "bytes"}}
      "served":   ["docs/**/*.mp3", "docs/**/*.mp4", "docs/**/decks/*.pdf"],
      "archived": ["projects/**/review/**/*.png"],  # not served: key "archive/<repo path>", login needed to pull
      "budget_gb": {"warn": 8, "fail": 9.5}         # R2 free tier is 10 GB
    }

    python3 r2_media.py list                 files on disk matching the patterns
    python3 r2_media.py check                exit 1 if any file on disk differs from (or is missing in) the manifest
    python3 r2_media.py push                 upload new/changed files with wrangler (--remote), record sha256 + bytes
    python3 r2_media.py pull [PREFIX ...]    download manifest files missing/stale on disk, hash-checked
    python3 r2_media.py verify [N]           fetch N random objects back from R2 and compare to the manifest
    python3 r2_media.py forget KEY ...       drop keys on purpose (a missing file is never treated as a deletion)
    python3 r2_media.py usage                total bytes vs the budget; exit 1 at the fail line
    python3 r2_media.py gitignore            print .gitignore lines for the patterns

An ARCHIVED file whose bytes R2 already holds under another key (say a working copy of a published mp3) is not
uploaded again: its manifest record gets `"same_as": "<that key>"`, and pull/verify fetch the bytes from there.
Served keys always get their own object, because the middleware looks objects up by URL path. When a key that
others point at is about to be overwritten with new bytes, push first gives each of those its own copy.

Rules this encodes (each learned the hard way, see ../SKILL.md):
  - verify R2 holds every byte BEFORE `git rm --cached`;
  - `push` never deletes manifest keys for files absent on disk (on a fresh clone that would empty the manifest);
  - wrangler without `--remote` writes to LOCAL storage and still reports success;
  - wrangler refuses objects over 300 MiB: such files are stored as KEY.part001.. and rejoined on pull;
  - an upload never overwrites bytes another record still points at (same_as) without copying them first.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PART = 250 * 1024 * 1024
TYPES = {".mp3": "audio/mpeg", ".mp4": "video/mp4", ".webm": "video/webm", ".pdf": "application/pdf",
         ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
         ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
         ".wav": "audio/wav", ".zip": "application/zip", ".tar": "application/x-tar"}


def find_root() -> Path:
    p = Path.cwd().resolve()
    for d in [p, *p.parents]:
        if (d / "r2-media.json").is_file():
            return d
    sys.exit("r2-media.json not found in this folder or any parent (see references/config.md)")


ROOT = find_root()
CFG = json.loads((ROOT / "r2-media.json").read_text(encoding="utf-8"))
MANIFEST = ROOT / CFG.get("manifest", "r2-media-manifest.json")
DEPLOY = CFG.get("deploy_dir", "docs").strip("/")


def glob_re(pattern: str) -> "re.Pattern[str]":
    """gitignore-style glob: `**/` = zero or more folders, `*` and `?` stay inside one path segment."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:[^/]+/)*", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def match(rel: str, patterns: list[str]) -> bool:
    return any(glob_re(p).match(rel) for p in patterns)


def key_of(rel: str) -> str | None:
    if match(rel, CFG.get("served", [])):
        return rel[len(DEPLOY) + 1:] if rel.startswith(DEPLOY + "/") else rel
    if match(rel, CFG.get("archived", [])):
        return "archive/" + rel
    return None


def path_of(key: str) -> Path:
    return ROOT / key[len("archive/"):] if key.startswith("archive/") else ROOT / DEPLOY / key


def on_disk() -> dict[str, Path]:
    out = {}
    for dirpath, dirnames, files in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", ".worktrees")]
        for f in files:
            p = Path(dirpath) / f
            k = key_of(p.relative_to(ROOT).as_posix())
            if k:
                out[k] = p
    return out


def load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else {}


def save(data: dict) -> None:
    MANIFEST.write_text(json.dumps(dict(sorted(data.items())), indent=1) + "\n", encoding="utf-8")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wrangler() -> list[str]:
    local = ROOT / "node_modules" / ".bin" / "wrangler"
    return [str(local)] if local.is_file() else ["npx", "--yes", "wrangler"]


def r2(*args: str) -> None:
    for _ in range(3):
        r = subprocess.run(wrangler() + ["r2", "object", *args, "--remote"], capture_output=True, text=True,
                           cwd=tempfile.gettempdir(), timeout=1800)
        if r.returncode == 0:
            return
    raise RuntimeError((r.stderr or r.stdout)[-400:])


def put(key: str, p: Path) -> int:
    size = p.stat().st_size
    ctype = TYPES.get(p.suffix.lower(), "application/octet-stream")
    if size <= PART:
        r2("put", f"{CFG['bucket']}/{key}", "--file", str(p), "--content-type", ctype)
        return 1
    n = 0
    with open(p, "rb") as f, tempfile.TemporaryDirectory() as tmp:
        while chunk := f.read(PART):
            n += 1
            part = Path(tmp) / "part"
            part.write_bytes(chunk)
            r2("put", f"{CFG['bucket']}/{key}.part{n:03d}", "--file", str(part), "--content-type", ctype)
    return n


def is_served(key: str) -> bool:
    return not key.startswith("archive/")


def get(key: str, data: dict) -> bytes:
    rec = data[key]
    if rec.get("same_as"):
        key, rec = rec["same_as"], data[rec["same_as"]]
    parts = rec.get("parts", 1)
    if is_served(key) and parts == 1 and CFG.get("site"):
        req = urllib.request.Request(CFG["site"].rstrip("/") + "/" + urllib.parse.quote(key),
                                     headers={"User-Agent": "Mozilla/5.0 r2-media-pull"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    names = [key] if parts == 1 else [f"{key}.part{i:03d}" for i in range(1, parts + 1)]
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            f = Path(tmp) / "o"
            r2("get", f"{CFG['bucket']}/{name}", "--file", str(f))
            out.append(f.read_bytes())
    return b"".join(out)


def cmd_check() -> int:
    data, bad = load(), []
    for k, p in sorted(on_disk().items()):
        if data.get(k, {}).get("sha256") != sha(p):
            bad.append(k)
    print(f"{len(bad)} file(s) on disk not in the manifest as they are")
    for k in bad[:20]:
        print("  ", k)
    broken = broken_aliases(data)
    for k in broken[:20]:
        print("  same_as broken:", k, "->", data[k]["same_as"])
    return 1 if bad or broken else 0


def broken_aliases(data: dict) -> list[str]:
    """same_as records whose target is missing, is itself an alias, or now holds different bytes."""
    out = []
    for k, rec in data.items():
        t = rec.get("same_as")
        if t and (t not in data or data[t].get("same_as") or data[t]["sha256"] != rec["sha256"]):
            out.append(k)
    return sorted(out)


def cmd_push(workers: int = 6) -> int:
    data, lock, failed = load(), threading.Lock(), []
    todo = []
    for k, p in sorted(on_disk().items()):
        h = sha(p)
        if data.get(k, {}).get("sha256") != h:
            todo.append((k, p, h))

    def record(k: str, rec: dict) -> None:
        with lock:
            data[k] = rec
            save(data)

    # 1. Bytes about to be overwritten that other records point at: give each of those its own copy first.
    changing = {k for k, _, _ in todo}
    moved: dict[str, str] = {}   # old target -> the record that now holds its own copy of those bytes
    for a, rec in sorted(data.items()):
        if rec.get("same_as") in changing and a not in changing:
            if rec["same_as"] in moved:
                record(a, {**rec, "same_as": moved[rec["same_as"]]})
                continue
            try:
                body = get(a, data)
                if hashlib.sha256(body).hexdigest() != rec["sha256"]:
                    raise RuntimeError("bytes in R2 differ from the manifest")
                with tempfile.TemporaryDirectory() as tmp:
                    f = Path(tmp) / Path(a).name
                    f.write_bytes(body)
                    parts = put(a, f)
            except Exception as e:  # noqa: BLE001
                print(f"STOP: {a} points at {rec['same_as']}, which push would overwrite, and copying it failed: {e}")
                return 1
            new = {"sha256": rec["sha256"], "bytes": rec["bytes"]}
            if parts > 1:
                new["parts"] = parts
            record(a, new)
            moved[rec["same_as"]] = a

    # 2. Archived files whose bytes R2 already holds point there; everything else uploads (one per sha).
    have = {}
    for k, rec in data.items():
        if not rec.get("same_as") and k not in changing:
            if rec["sha256"] not in have or is_served(k):   # prefer a served key: pull needs no login
                have[rec["sha256"]] = k
    uploads, aliases = [], []
    for k, p, h in sorted(todo, key=lambda t: not is_served(t[0])):   # served first: archived copies point at them
        if not is_served(k) and (h in have or any(h == u[2] for u in uploads)):
            aliases.append((k, p, h))
        else:
            uploads.append((k, p, h))
    print(f"{len(uploads)} to upload, {len(aliases)} already in R2 under another key")

    def one(item):
        k, p, h = item
        try:
            parts = put(k, p)
        except RuntimeError as e:
            failed.append(f"{k}: {e}")
            up_failed.append(k)
            return
        rec = {"sha256": h, "bytes": p.stat().st_size}
        if parts > 1:
            rec["parts"] = parts
        record(k, rec)

    up_failed: list[str] = []
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, uploads))
    for k, rec in data.items():
        if not rec.get("same_as") and (rec["sha256"] not in have or is_served(k)):
            have[rec["sha256"]] = k
    for k, p, h in aliases:
        if h in have and have[h] != k:
            record(k, {"sha256": h, "bytes": p.stat().st_size, "same_as": have[h]})
        else:
            failed.append(f"{k}: the upload it would point at failed")
    print(f"uploaded {len(uploads) - len(up_failed)}, pointed {len(aliases) - (len(failed) - len(up_failed))} "
          f"at existing objects, failed {len(failed)}")
    for f in failed[:20]:
        print("FAILED", f)
    return 1 if failed else 0


def cmd_pull(prefixes: list[str], workers: int = 8) -> int:
    data = load()
    keys = [k for k in sorted(data) if not prefixes or any(k.startswith(x.strip("/")) for x in prefixes)]
    todo = [k for k in keys if not path_of(k).is_file() or sha(path_of(k)) != data[k]["sha256"]]
    print(f"{len(keys)} selected, {len(todo)} to download")
    failed = []

    def one(k):
        try:
            body = get(k, data)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{k}: {e}")
            return
        if hashlib.sha256(body).hexdigest() != data[k]["sha256"]:
            failed.append(f"{k}: bytes differ from the manifest")
            return
        dest = path_of(k)
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        tmp.write_bytes(body)
        tmp.replace(dest)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    print(f"pulled {len(todo) - len(failed)}, failed {len(failed)}")
    for f in failed[:20]:
        print("FAILED", f)
    return 1 if failed else 0


def cmd_verify(n: int) -> int:
    data = load()
    sample = random.sample(sorted(data), min(n, len(data)))
    bad = 0
    for k in sample:
        try:
            ok = hashlib.sha256(get(k, data)).hexdigest() == data[k]["sha256"]
        except Exception as e:  # noqa: BLE001
            ok = False
            print("NOT FETCHED", k, e)
        bad += not ok
        if not ok:
            print("DIFFERS", k)
    print(f"verify: {len(sample) - bad} of {len(sample)} match the manifest")
    return 1 if bad else 0


def cmd_usage() -> int:
    data = load()
    own = [v for v in data.values() if not v.get("same_as")]
    gb = sum(v.get("bytes", 0) for v in own) / 1e9
    b = CFG.get("budget_gb", {"warn": 8, "fail": 9.5})
    line = (f"R2 storage: {gb:.2f} GB in {len(own):,} objects, plus {len(data) - len(own):,} records sharing "
            f"their bytes (warn {b['warn']}, fail {b['fail']}; free tier 10 GB)")
    if gb >= b["fail"]:
        print("FAIL -- " + line, file=sys.stderr)
        return 1
    print(("WARN -- " if gb >= b["warn"] else "") + line)
    return 0


def cmd_gitignore() -> int:
    print("# media kept in R2 (r2-media.json); `python3 r2_media.py pull` restores it")
    for p in CFG.get("served", []) + CFG.get("archived", []):
        print(p)
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "list":
        for k, p in sorted(on_disk().items()):
            print(p.relative_to(ROOT).as_posix())
        return 0
    if cmd == "check":
        return cmd_check()
    if cmd == "push":
        return cmd_push()
    if cmd == "pull":
        return cmd_pull(rest)
    if cmd == "verify":
        return cmd_verify(int(rest[0]) if rest else 20)
    if cmd == "forget":
        data = load()
        users = sorted(a for a, r in data.items() if r.get("same_as") in rest and a not in rest)
        if users:
            print(f"Not forgetting: {len(users)} record(s) point at these keys, e.g. {users[:3]}. "
                  "Forget those too, or re-push them from disk first.")
            return 1
        for k in rest:
            data.pop(k, None)
        save(data)
        return 0
    if cmd == "usage":
        return cmd_usage()
    if cmd == "gitignore":
        return cmd_gitignore()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
