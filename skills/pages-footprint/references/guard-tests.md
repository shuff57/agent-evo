# Guard tests: keep the footprint small after the move

The pre-push suite is the gate. Once media leaves git, a fresh clone (every CI or pre-push run) has none of it on
disk, so every guard must work from **committed manifests**, never from files on disk. These are pytest templates;
adapt paths. Each one caught (or would have caught) a real failure.

```python
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "r2-media.json").read_text())
MANIFEST = json.loads((ROOT / CFG["manifest"]).read_text())

# 1. Nothing moved to R2 is committed again (and .gitignore still ignores it).
def test_r2_media_stay_out_of_git():
    import sys; sys.path.insert(0, str(Path.home() / ".claude/skills/pages-footprint/scripts"))  # or vendor r2_media.py
    from r2_media import key_of
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0")
    bad = [p for p in tracked if p and key_of(p)]
    assert not bad, f"{len(bad)} R2-managed file(s) tracked again: {bad[:3]}. `git rm --cached` them after `r2_media.py push`."

# 2. Every file a page references is in R2 (the direction that matters once the bytes aren't in git).
def test_every_media_a_page_references_is_in_r2():
    deploy = ROOT / CFG["deploy_dir"]
    src = re.compile(r'\b(?:src|href)="([^"?#]+\.(?:mp3|mp4|pdf|pptx))')
    missing = []
    for page in deploy.rglob("*.html"):
        for ref in src.findall(page.read_text(errors="replace")):
            if ref.startswith(("http:", "https:", "//")):
                continue
            target = (deploy / ref.lstrip("/")) if ref.startswith("/") else (page.parent / ref)
            try:
                key = target.resolve().relative_to(deploy.resolve()).as_posix()
            except ValueError:
                continue
            if key in MANIFEST or target.is_file():
                continue
            missing.append(f"{page.relative_to(deploy)} -> {key}")
    assert not missing, f"{len(missing)} referenced file(s) neither in git nor R2: {missing[:3]}"

# 3. Files on THIS disk match what R2 serves (catches a re-render that was never uploaded, locally).
def test_every_media_file_on_disk_is_the_one_in_r2():
    import hashlib, sys; sys.path.insert(0, str(Path.home() / ".claude/skills/pages-footprint/scripts"))
    from r2_media import on_disk
    stale = [k for k, p in on_disk().items() if MANIFEST.get(k, {}).get("sha256") != hashlib.sha256(p.read_bytes()).hexdigest()]
    assert not stale, f"{len(stale)} file(s) differ from R2: {stale[:3]}. Run r2_media.py push."

# 4. Storage stays inside the free tier, and the check can fail.
def test_r2_storage_inside_budget():
    gb = sum(v.get("bytes", 0) for v in MANIFEST.values() if not v.get("same_as")) / 1e9   # shared bytes count once
    assert gb < CFG.get("budget_gb", {}).get("fail", 9.5)

# 4b. Every same_as points at a real object holding the same bytes (a hand edit or a bad merge breaks pull).
def test_every_same_as_points_at_the_same_bytes():
    bad = [k for k, v in MANIFEST.items() if v.get("same_as") and (
        v["same_as"] not in MANIFEST or MANIFEST[v["same_as"]].get("same_as")
        or MANIFEST[v["same_as"]]["sha256"] != v["sha256"])]
    assert not bad, f"{len(bad)} same_as record(s) broken: {bad[:3]}. Run r2_media.py check."

# 5. Deploy file count under the cap, counted AFTER the build's strip + dedupe (reuse their --list modes).
def test_deploy_file_count():
    tracked = [p for p in subprocess.run(["git", "ls-files", "-z", CFG["deploy_dir"]], cwd=ROOT, capture_output=True,
               check=True).stdout.decode().split("\0") if p]
    dropped = set(subprocess.run(["python3", "scripts/pages_dedupe.py", "--list"], cwd=ROOT, capture_output=True,
                  text=True, check=True).stdout.split())
    assert len([p for p in tracked if p not in dropped]) + 1 < 19_500   # +1: the dedupe map; Pages Free cap is 20,000
```

## Tests that used to read the bytes

Any test that measured a media file (frame counts, durations, loudness, "first frame equals last frame") goes
blind on a fresh clone. Do not skip it ("a skip that hides drift is worse than a failure"). Instead:

1. Record the measured facts in a committed JSON **with the sha256 they were measured on**.
2. In the test: if the file is on disk, measure live and compare with the record; otherwise use the record, and
   require its sha256 to equal the R2 manifest's (so the facts describe the bytes being served).
3. Have the upload step re-measure what it uploads. Compare floats with a tolerance: two ffmpeg builds read the
   same bytes 0.02-0.18 dB apart; exact equality fails on the other machine.
4. Keep any existing allowlist of known-missing renders: a file that never existed is not "not pulled".

## Tests that judge "is it built" by files on disk

A status or "has audio" check that globs for media on disk reads every item as unbuilt on a fresh clone, and an
automated pipeline may then pay to regenerate everything. Make it read "on disk OR recorded in the manifest".

## Finding them

Remove the media from a clean checkout, run the whole suite, and diff the failure set against a run with the
media present. Only the differences matter; everything else is environment. Do it again for any JS/browser tests
(they load pages whose media is now absent locally). Then publish from a FRESH worktree: leftover untracked copies
on disk make a test pass on your machine and fail in everyone else's.
