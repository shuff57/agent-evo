#!/usr/bin/env python3
"""Fill references/critic.md for one panel member.

    python3 fill_critic.py --mode grade-all|phase --phases A,B,C,D --locks locks.md \
        --scenes scenes.tsv --outfile /abs/member.jsonl > member.prompt

--phases   which phases to grade; their "Laws and checks" sections are copied from the phase skills.
--locks    a text file with the ledger's locked sections and "Choices already decided", as the panel
           should read them (copy them out of the ledger; leave out builder notes and history).
           Use an empty file on a project with no ledger yet.
--scenes   tab-separated: scene id, absolute image path, screen and state, action note (may be empty).
--outfile  the member's own output file (absolute path); the member appends JSON lines to it.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SKILLS = os.path.dirname(os.path.dirname(HERE))
PHASE_DIRS = {
    "A": "ux-council-a-layout",
    "B": "ux-council-b-decisions",
    "C": "ux-council-c-familiar",
    "D": "ux-council-d-progress",
}


def laws(phase):
    text = open(os.path.join(SKILLS, PHASE_DIRS[phase], "SKILL.md")).read()
    m = re.search(r"^## Laws and checks\n(.*?)(?=^## )", text, re.S | re.M)
    if not m:
        sys.exit(f"no 'Laws and checks' section in {PHASE_DIRS[phase]}")
    body = "\n".join(l for l in m.group(1).splitlines() if not l.startswith("Copy this section"))
    return body.strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["phase", "grade-all"], required=True)
    p.add_argument("--phases", required=True)
    p.add_argument("--locks", required=True)
    p.add_argument("--scenes", required=True)
    p.add_argument("--outfile", required=True)
    p.add_argument("--reply", action="store_true",
                   help="ask for the JSON lines as the reply instead of a file append (for members that "
                        "refuse to follow a prompt file's instructions or to write files)")
    p.add_argument("--context", required=True,
                   help="one or two sentences: what the app is for and who uses it")
    a = p.parse_args()

    phases = [x.strip().upper() for x in a.phases.split(",") if x.strip()]
    if a.mode == "phase" and len(phases) != 1:
        sys.exit("phase mode grades exactly one phase")
    scenes = []
    for line in open(a.scenes):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue
        sid, path, what = parts[:3]
        note = parts[3] if len(parts) > 3 and parts[3] else ""
        if not os.path.isabs(path) or not os.path.exists(path):
            sys.exit(f"scene {sid}: image missing or not an absolute path: {path}")
        scenes.append(f"- {sid}\t{path}\t{what}" + (f"\tAction: {note}" if note else ""))
    locks = open(a.locks).read().strip() or "(Nothing is locked yet.)"
    # The panel must not see earlier scores: drop any line that reads like one (a "6.7 -> 7.3" run,
    # "R2 7.45", "Scores:", "8.6 / 8.6"), and say so.
    score = re.compile(r"(\b\d{1,2}\.\d{1,2}\s*(→|->|/|, then)\s*\d)|\bR\d\s+\d\.\d|^\s*Scores?:|\bround \d\b.*\d\.\d", re.I)
    kept, dropped = [], []
    # A "Still open" list is known defects, not locks: told they are locked, the panel stops
    # raising them. Skip its plain bullets until the next lock ("- **") or heading.
    in_open = False
    for line in locks.splitlines():
        if "still open" in line.lower():
            in_open = True
            dropped.append(line)
            continue
        if in_open:
            if line.startswith("- **") or line.startswith("#"):
                in_open = False
            elif line.strip() == "" or line.lstrip().startswith("- "):
                if line.strip():
                    dropped.append(line)
                continue
            else:
                in_open = False
        (dropped if score.search(line) else kept).append(line)
    for line in dropped:
        print(f"fill_critic: dropped a score line from the locks: {line.strip()[:100]}", file=sys.stderr)
    locks = "\n".join(kept)

    prompt = open(os.path.join(HERE, "..", "references", "critic.md")).read()
    prompt = (prompt.replace("{CONTEXT}", a.context.strip())
              .replace("{MODE}", a.mode)
              .replace("{PHASES}", "\n\n".join(laws(x) for x in phases))
              .replace("{LOCKS}", locks)
              .replace("{SCENES}", "\n".join(scenes))
              .replace("{OUTFILE}", a.outfile))
    if a.reply:
        i = prompt.index("## Output")
        n = "one line of JSON" if a.mode == "phase" or len(phases) == 1 else f"{len(phases)} lines of JSON, one per phase in order {', '.join(phases)},"
        prompt = prompt[:i] + (
            "## Output\n\nReply with " + n + " and nothing else. Each line:\n\n"
            '{"phase":"A","phase_score":0.0,"laws":{"<law>":{"score":0,"why":"<one sentence>"}},'
            '"gaps":[{"rank":1,"law":"<law>","scene":"<id>","where":"<place on screen>","defect":"<one sentence>",'
            '"fix":"<one sentence>","touches_lock":false}]}\n')
    if a.mode == "grade-all":
        prompt = re.sub(r"in\s+order\s+A,\s+B,\s+C,\s+D", "in order " + ", ".join(phases), prompt)
    sys.stdout.write(prompt)


if __name__ == "__main__":
    main()
