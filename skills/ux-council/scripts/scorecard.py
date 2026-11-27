#!/usr/bin/env python3
"""Turn the panel's JSON lines into the scorecard.

    python3 scorecard.py "Claude Opus=/abs/opus.jsonl" "DeepSeek=/abs/deepseek.jsonl" [--start A=6.0,B=6.3] [--laws]

Prints a Markdown table: one row per phase with each member's phase score, the mean, and the
weakest law with the gap ranked highest for it. --laws adds a per-law table. A member line that
cannot be read, or a phase a member did not score, shows as "no score"; nothing is filled in.
"""
import argparse
import json
import sys

NAMES = {
    "A": ("A, perception and layout", ["Aesthetic-Usability", "Proximity", "Von Restorff", "Fitts"]),
    "B": ("B, decisions and memory", ["Cognitive Load", "Hick", "Miller", "Serial Position", "Tesler"]),
    "C": ("C, familiar patterns and forgiving input", ["Jakob", "Postel"]),
    "D": ("D, time, progress and the end", ["Doherty", "Goal-Gradient", "Zeigarnik", "Peak-End"]),
}


def read(path):
    out, bad = {}, 0
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
            out[str(row["phase"]).upper()[:1]] = row
        except (ValueError, KeyError, TypeError):
            bad += 1
    return out, bad


def law_score(row, law):
    for k, v in (row.get("laws") or {}).items():
        if k.lower().replace("'s", "").replace(" law", "").strip() == law.lower() or k.lower().startswith(law.lower()):
            s = v.get("score") if isinstance(v, dict) else v
            return s if isinstance(s, (int, float)) else None
    return None


def fmt(x):
    return "no score" if x is None else f"{x:.1f}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("members", nargs="+", help="Name=/abs/path.jsonl")
    p.add_argument("--start", default="", help="A=6.0,B=6.3 ... start means to show")
    p.add_argument("--laws", action="store_true")
    a = p.parse_args()

    members = []
    for m in a.members:
        name, path = m.split("=", 1)
        rows, bad = read(path)
        if bad:
            print(f"warning: {name}: {bad} line(s) could not be read", file=sys.stderr)
        members.append((name, rows))
    start = dict(kv.split("=") for kv in a.start.split(",") if "=" in kv)

    head = "| Phase | Laws | Start | " + " | ".join(n for n, _ in members) + " | Mean | Weakest law: top gap |"
    print(head)
    print("|" + "---|" * (head.count("|") - 1))
    for ph, (title, laws) in NAMES.items():
        scores = []
        for _, rows in members:
            s = rows.get(ph, {}).get("phase_score")
            scores.append(s if isinstance(s, (int, float)) else None)
        got = [s for s in scores if s is not None]
        mean = sum(got) / len(got) if got else None
        # weakest law: lowest mean across members that scored it
        law_means = {}
        for law in laws:
            vals = [law_score(rows[ph], law) for _, rows in members if ph in rows]
            vals = [v for v in vals if v is not None]
            if vals:
                law_means[law] = sum(vals) / len(vals)
        weakest = min(law_means, key=law_means.get) if law_means else None
        gap = ""
        if weakest:
            cands = []
            for _, rows in members:
                for g in rows.get(ph, {}).get("gaps") or []:
                    if str(g.get("law", "")).lower().startswith(weakest.lower()[:6]):
                        cands.append((g.get("rank", 99), g))
            if cands:
                g = sorted(cands, key=lambda c: c[0])[0][1]
                gap = f' ({g.get("scene", "?")}) {g.get("defect", "")}'
        weak = f"{weakest} {law_means[weakest]:.1f}:{gap}" if weakest else "no score"
        print(f"| {title} | {', '.join(laws)} | {start.get(ph, '-')} | "
              + " | ".join(fmt(s) for s in scores) + f" | {fmt(mean)} | {weak.replace('|', '/')} |")

    if a.laws:
        print()
        print("| Phase | Law | " + " | ".join(n for n, _ in members) + " |")
        print("|---|---|" + "---|" * len(members))
        for ph, (_, laws) in NAMES.items():
            for law in laws:
                vals = [law_score(rows[ph], law) if ph in rows else None for _, rows in members]
                print(f"| {ph} | {law} | " + " | ".join(fmt(v) for v in vals) + " |")


if __name__ == "__main__":
    main()
