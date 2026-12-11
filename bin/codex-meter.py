#!/usr/bin/env python3
"""Status line segment: Codex plan rate-limit usage, read from the newest ~/.codex/sessions rollout's token_count events."""
import glob, json, os, sys, time
def label(m):
    if m is None: return "?"
    if m % 10080 == 0: return "wk"
    if m % 1440 == 0: return f"{m//1440}d"
    if m % 60 == 0: return f"{m//60}h"
    return f"{m}m"
files = sorted(glob.glob(os.path.expanduser("~/.codex/sessions/*/*/*/rollout-*.jsonl")), key=os.path.getmtime, reverse=True)
rl = None
for f in files[:15]:
    try:
        sz = os.path.getsize(f)
        with open(f, "rb") as fh:
            fh.seek(max(0, sz - 400_000)); data = fh.read().decode("utf-8", "ignore")
        for line in reversed(data.splitlines()):
            if '"rate_limits"' in line:
                try: r = json.loads(line)["payload"]["rate_limits"]
                except Exception: continue
                if r and (r.get("primary") or r.get("secondary")): rl = r; break
    except Exception: continue
    if rl: break
if not rl: print("Codex ?"); sys.exit(0)
parts = []
for k in ("secondary", "primary"):
    w = rl.get(k)
    if not w: continue
    pct = 0 if w.get("resets_at", 1 << 62) < time.time() else w["used_percent"]
    parts.append(f"{label(w.get('window_minutes'))} {pct:.0f}%")
print(f"Codex {rl.get('plan_type') or ''} · " + " · ".join(parts))
