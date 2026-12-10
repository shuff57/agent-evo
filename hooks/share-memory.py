#!/usr/bin/env python3
"""Keep one auto-memory folder per project, shared by T3 Code and plain Claude Code.

T3 Code runs Claude with CLAUDE_CONFIG_DIR=~/.claude_proxy, so without this every
project gets a second memory folder under ~/.claude_proxy/projects/<slug>/memory.
This SessionStart hook turns that folder into a symlink to
~/.claude/projects/<slug>/memory, moving over any memory files already in it.

Where memory points:
  ~/.t3-desktop/scratch/*          -> home-folder memory (~/.claude/projects/-home-<user>)
  a git repo, worktree or subdir   -> the main checkout's memory
  anything else under $HOME        -> its own folder in ~/.claude/projects
  outside $HOME, ~/.local, ~/.cache -> left alone (throwaway and tool-run sessions)

Registered as a SessionStart hook in ~/.claude_proxy/settings.json (the T3 config, not ~/.claude):
  {"type": "command", "command": "python3 -I \"$HOME/.claude/hooks/share-memory.py\"", "timeout": 10}

Usage:
  share-memory.py              hook mode: reads the SessionStart JSON on stdin
  share-memory.py --all [-n]   link every folder already in the proxy tree (-n = dry run)

Never overwrites a file: if a memory file with the same name and different content
already exists in the shared folder, that folder is left unlinked and reported.
"""
import json, os, re, shutil, subprocess, sys

HOME = os.path.expanduser("~")
SHARED_ROOT = os.path.join(HOME, ".claude", "projects")
PROXY_ROOT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude_proxy"), "projects")
SCRATCH = os.path.join(HOME, ".t3-desktop", "scratch")
SKIP = [os.path.join(HOME, ".local"), os.path.join(HOME, ".cache")]
DRY = "-n" in sys.argv


def slug(path):
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def under(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def canonical(cwd):
    """The folder whose memory this session should use, or None to leave it alone."""
    cwd = os.path.realpath(cwd)
    if under(cwd, SCRATCH):
        return HOME
    if not under(cwd, HOME) or any(under(cwd, s) for s in SKIP):
        return None
    try:
        common = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, timeout=3).stdout.strip()
        if common.endswith("/.git"):
            return os.path.dirname(common)
        top = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=3).stdout.strip()
        if top:
            return top
    except Exception:
        pass
    return cwd


def index_line(src_dir, name):
    """The MEMORY.md pointer for a file: reuse the source index line, else build one."""
    try:
        for line in open(os.path.join(src_dir, "MEMORY.md"), encoding="utf-8"):
            if f"]({name})" in line:
                return line.rstrip("\n")
    except OSError:
        pass
    text = open(os.path.join(src_dir, name), encoding="utf-8").read()
    m = re.search(r"^description:\s*\"?(.*?)\"?\s*$", text, re.M)
    title = name[:-3].replace("-", " ").replace("_", " ")
    return f"- [{title}]({name}) — {m.group(1) if m else ''}".rstrip(" —")


def link(src, target, log):
    """Make src (a proxy memory folder) a symlink to target, merging its files first."""
    """Returns True when it created or changed the link (False if already linked or skipped)."""
    if os.path.islink(src):
        if os.path.realpath(src) == os.path.realpath(target):
            return False
        log(f"relink {src}")
        if not DRY:
            os.unlink(src)
    elif os.path.isdir(src):
        files = sorted(f for f in os.listdir(src) if f != "MEMORY.md")
        clash = [f for f in files if os.path.exists(os.path.join(target, f))
                 and open(os.path.join(src, f), "rb").read() != open(os.path.join(target, f), "rb").read()]
        if clash:
            log(f"SKIP {src}: same name, different content in {target}: {', '.join(clash)}")
            return False
        new_lines = []
        for f in files:
            if not f.endswith(".md"):
                log(f"SKIP {src}: non-memory file {f}")
                return False
            if not os.path.exists(os.path.join(target, f)):
                new_lines.append(index_line(src, f))
        log(f"merge {len(files)} file(s) ({len(new_lines)} new) {src} -> {target}")
        if not DRY:
            os.makedirs(target, exist_ok=True)
            for f in files:
                dst = os.path.join(target, f)
                if os.path.exists(dst):
                    os.remove(os.path.join(src, f))
                else:
                    shutil.move(os.path.join(src, f), dst)
            if new_lines:
                idx = os.path.join(target, "MEMORY.md")
                head = "" if os.path.exists(idx) else "# Memory Index\n\n"
                with open(idx, "a", encoding="utf-8") as fh:
                    if head:
                        fh.write(head)
                    elif not open(idx, encoding="utf-8").read().endswith("\n"):
                        fh.write("\n")
                    fh.write("\n".join(new_lines) + "\n")
            shutil.rmtree(src)
    else:
        log(f"link {src}")
    if not DRY:
        os.makedirs(target, exist_ok=True)
        os.makedirs(os.path.dirname(src), exist_ok=True)
        try:
            os.symlink(target, src)
        except FileExistsError:
            pass
    return True


def link_cwd(cwd, log):
    """Link the session's memory folder; return the shared folder if this session's link is new."""
    canon = canonical(cwd)
    if not canon:
        return None
    target = os.path.join(SHARED_ROOT, slug(canon), "memory")
    fresh = False
    for p in sorted({os.path.realpath(cwd), canon}):
        s = slug(p)
        if len(s) <= 200:
            changed = link(os.path.join(PROXY_ROOT, s, "memory"), target, log)
            fresh = fresh or (changed and p == os.path.realpath(cwd))
    return target if fresh else None


def first_session_context(cwd, target):
    """Claude Code builds the memory prompt before SessionStart hooks run, so a session whose
    link was only just created starts without its memory. Hand it the index as context."""
    try:
        index = open(os.path.join(target, "MEMORY.md"), encoding="utf-8").read().splitlines()[:200]
    except OSError:
        return
    mem = os.path.join(PROXY_ROOT, slug(os.path.realpath(cwd)), "memory")
    text = (f"Your auto-memory directory {mem} was linked to the shared memory folder {target} "
            "after this session's memory prompt was built, so its index is given here instead. "
            "Read and write memory files in that directory as usual. Contents of MEMORY.md:\n\n"
            + "\n".join(index))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))


def main():
    if os.path.realpath(PROXY_ROOT) == os.path.realpath(SHARED_ROOT):
        return
    if "--all" in sys.argv:
        for s in sorted(os.listdir(PROXY_ROOT)):
            src = os.path.join(PROXY_ROOT, s, "memory")
            if not os.path.lexists(src):
                continue
            if s.startswith(slug(SCRATCH) + "-"):
                link(src, os.path.join(SHARED_ROOT, slug(HOME), "memory"), print)
            elif s == slug(HOME) or s.startswith(slug(os.path.join(HOME, "Documents"))):
                link(src, os.path.join(SHARED_ROOT, s, "memory"), print)
        return
    try:
        cwd = json.load(sys.stdin).get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    except Exception:
        cwd = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    target = link_cwd(cwd, lambda m: print(f"share-memory: {m}", file=sys.stderr) if m.startswith("SKIP") else None)
    if target:
        first_session_context(cwd, target)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a memory hook must never block a session
        print(f"share-memory: {e}", file=sys.stderr)
    sys.exit(0)
