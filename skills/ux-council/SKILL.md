---
name: ux-council
description: Run a Laws-of-UX council over an app's UI in four phases (A layout, B decisions, C familiar patterns and forgiving input, D time, progress and the end), with a panel of models the owner picks for the run. Each phase locks what the owner approved and hands it forward so later phases never undo it, and the run ends by grading every phase out of 10. Use when the user says "ux council", "laws of UX", "run the council phases", "grade my UI by phase", "where am I starting", "run phase B", or wants the D.A.D-style stage-by-stage UX review on any desktop or web app.
---

# UX council

A staged UX review. A panel of models grades screenshots against the Laws of UX, one phase at a
time. The builder (you) fixes what the panel finds. The owner approves each phase. What they
approve is written down as a lock that every later phase must keep. The run ends with a scorecard:
each phase graded out of 10.

| Phase | Skill | Laws |
|---|---|---|
| A, perception and layout | `ux-council-a-layout` | Aesthetic-Usability, Proximity, Von Restorff, Fitts |
| B, decisions and memory | `ux-council-b-decisions` | Cognitive Load, Hick, Miller, Serial Position, Tesler |
| C, familiar patterns and forgiving input | `ux-council-c-familiar` | Jakob, Postel |
| D, time, progress and the end | `ux-council-d-progress` | Doherty, Goal-Gradient, Zeigarnik, Peak-End |

The phases run in this order because each one builds on the last: B decides what to show inside
the layout A settled, C makes those decisions forgiving, D makes them feel finished. Each phase
skill holds its laws, the checks behind them, the scenes to capture and the fixes that usually pay.
This file holds what every phase shares: the panel, the ledger, the rounds and the scorecard.

## Step 1: ask the owner, with choices

Ask everything in one AskUserQuestion call before launching anything. Skip a question only if the
owner already answered it in this request.

1. **What this run does.** Options: "Grade all four phases only (no changes)" (recommended for a
   first run on a project: it tells the owner where they are starting), "Run every phase from the
   next unfinished one", "Run one phase" (follow up asking which), "Re-grade after changes made
   outside the council".
2. **Who sits on the panel** (multiSelect). Two or three members, at least two different providers.
   In T3 Code call `orchestrator_capabilities` first and offer what it reports; elsewhere offer what
   the harness can reach. Put the recommended pair first: the latest Claude Opus and one flagship from
   another provider. If the ledger records a panel from an earlier run, offer "Same panel as last
   time (<names>)" as the first option, since only scores from the same panel compare.
3. **Effort.** "High (Recommended)", "Medium", "Default for each model".
4. **Target score** for phases that run. "8.5 (Recommended)", "8.0", "9.0". A phase also stops on
   a plateau or after three fix rounds, whichever comes first.

Confirm the panel back in one line (`provider:model @effort` for each member) and start. A member
that is unavailable is reported, never swapped for another model. The panel and effort stay fixed
for the whole run: a different judge or effort is a different ruler.

## Step 2: the ledger

The ledger is one file in the project, `docs/ux-council.md` unless the project already has one. It is
how a phase passes its approved work forward. Read it before any phase; every phase writes to it.
Start a new one from `references/ledger-template.md`. If the project has an older stage record
(for example D.A.D's "Stages A–D"), adopt it: its Stage A is Phase A and so on. Keep its text and
add the missing sections.

The ledger holds:

- **The rule at the top:** each locked item was scored and kept on purpose. Do not undo, move back or
  re-expand any of them unless the owner says so. A fix that has to touch one keeps the property it
  protects.
- **Panel:** members and effort, per run.
- **Scorecard:** one row per phase per run: start, end, per member, date, commit.
- **Phase X: locked**, one section per approved phase. Each item names the thing concretely (the
  screen, the control, its words, the function or file when you know it) and ends with the property
  it protects in square brackets, for example `[primary action under the eye]`. The bracket is what
  lets a later phase change the thing and still keep the point.
- **Choices already decided (don't reopen as new findings):** suggestions the owner or the builder
  turned down, with who wanted them and why not. The panel sees this list.
- **Still open:** found but not done, carried forward with a size (S, M, L).
- **Scenes:** every captured scene: id, screen, state, how it is reached (clicks, seeded data,
  script). A scene added by a phase stays in the list for good.
- **Builder notes:** how to build, test and capture on this project, so the next run does not
  rediscover it.

## Step 3: capture

Every grade is made from screenshots of one build.

- Find the project's own way to run and drive the app first (a project `run` skill, a QA hook, a test
  harness). Web apps: `playwright-cli`. Desktop apps: a fixed window size under xvfb or the
  platform's screenshot tool, driven by the app's own scripting hook when it has one. Write the method
  in the ledger's builder notes.
- Fixed window size and seeded data for every capture, so two rounds differ only by the code.
- Run the tests before capturing and make one build per round.
- Save each round under `ux-council/<run-date>/<phase>-r<N>/<scene-id>.png` in a scratch folder, not
  in the repo, unless the owner wants them kept.
- For states a still cannot show (a paste, a drop, a key press, a long job, an error), capture the
  screen right after the action and give the panel a one-line factual note of what was done ("pasted
  a web link into the Import box"). Notes say what happened, never whether it was good.

## Step 4: run a phase

Use the phase skill for the laws and scenes. Every phase follows the same loop.

1. **Read the ledger.** Every earlier phase must have a locked section. If one is missing, ask the
   owner whether to run it first or go on without it, and note the answer in the ledger.
2. **Round 0, the start score.** Capture this phase's scenes plus every scene already in the ledger.
   Send the panel the phase's scenes with `references/critic.md`, filled in (below). Each member
   scores each law and the phase out of 10 and names located gaps.
3. **Triage the gaps.** Fix a gap only when it falls under this phase's laws, at least one member
   named it, and the fix keeps every lock and decided choice. A gap that would break a lock is not a
   fix: record it under Choices already decided, or ask the owner if a member presses it two rounds
   running. A gap outside this phase goes to Still open. Fix the top few (two to five); fight scope
   creep.
4. **Rounds 1 to 3.** Tests, one build, capture everything, grade. Stop at the first of:
   - the target is met (the panel mean is at or above it and no member is more than 1 below);
   - a plateau (the mean rose by less than 0.3 since the last round);
   - three fix rounds;
   - the owner stops it.
5. **Regression check.** Compare every earlier phase's scenes with the captures that phase approved,
   using `scripts/compare.py`. Any change to a locked item is reverted, or brought to the owner with
   the comparison, before the phase can finish.
6. **Owner approval.** Show the before and after of each change (`compare.py`, one image per scene;
   pass `--boxes` with labels for the changes you mean to show), the start and end scores, and the
   proposed lock list. Ask with choices: "Approve and lock", "Approve, lock and commit", "One more
   round on <weakest law>", "Undo some changes" (follow up asking which). Commit only when the owner
   picks the commit option.
7. **Pass it forward.** Write the phase's locked section, add to Choices already decided and Still
   open, add the scenes, record the approved capture folder, update the scorecard row.

**Honesty rules:**

- The builder never grades. Only the panel's numbers are reported, as given; a member that returns
  none is `no score`.
- The panel stays the same every round and every phase of a run.
- The panel is not told which round it is, which build is newer, or earlier scores. It sees images
  named by scene id.
- Changes of direction (layout model, navigation, palette, product decisions) go to the owner.
- Stop on a plateau rather than polishing a number.

## Step 5: the scorecard (always last)

Every run ends here, including a grade-only run.

1. Capture every scene in the ledger on the final build.
2. Send each member the whole scene set with `references/critic.md` in **grade-all** mode: score every
   law of every phase and each phase out of 10, and name the weakest law in each phase with one
   located gap.
3. Write the scorecard into the ledger and give the owner this table in the final reply:

```markdown
| Phase | Laws | Start | <Member 1> | <Member 2> | Mean | Weakest law: gap |
|---|---|---|---|---|---|---|
| A, layout | Aesthetic-Usability, Proximity, Von Restorff, Fitts | <start> | <n> | <n> | <mean> | <law>: <one located gap> |
| B, decisions | Cognitive Load, Hick, Miller, Serial Position, Tesler | ... | ... | ... | ... | ... |
| C, familiar | Jakob, Postel | ... | ... | ... | ... | ... |
| D, progress | Doherty, Goal-Gradient, Zeigarnik, Peak-End | ... | ... | ... | ... | ... |
```

"Start" is the phase's round-0 mean from this run, or the last scorecard's mean for a phase that did
not run, or a dash on a first grade-only run. Say plainly which phase is lowest: that is where the
next run should start. If the panel differs from the last scorecard's panel, say that the numbers do
not compare.

## Launching the panel

- **T3 Code:** one `delegate_task` per member, all in one turn, read-only review, at the chosen effort
  (`claudeAgent {effort}`, `codex {reasoningEffort}`, `opencode {variant}`). The task is the filled
  critic prompt plus the absolute paths of the images and of the output file. Follow each task's
  `next`; do not poll.
- **Claude Code without T3:** the Agent tool reaches Claude models only. For other providers use
  `t3 thread start --provider <p> --model <m> --wait` if the `t3` CLI is installed. If a chosen member
  cannot be reached, tell the owner. Do not substitute.
- A member whose task fails at startup is retried once, then reported unavailable.
- Each member appends JSON lines to its own output file. Read the files, not the chat replies.

## Filling in the critic prompt

`references/critic.md` has these slots:

- `{MODE}`: `phase` (one phase, the loop's rounds) or `grade-all` (the scorecard).
- `{PHASES}`: for each phase being graded, its name and its laws with the checks from that phase's
  skill, copied as written.
- `{LOCKS}`: the locked sections and Choices already decided, copied from the ledger. Members must not
  propose undoing them.
- `{SCENES}`: one line per image: scene id, absolute path, the screen and state in a few words, and
  the action note if there is one.
- `{OUTFILE}`: the member's output file.

## Files

- `references/critic.md`: the panel prompt.
- `references/ledger-template.md`: a new ledger.
- `scripts/compare.py`: the before and after image in the owner's style. `python3 compare.py before.png
  after.png out.png [--boxes boxes.json] [--title "..."]`. Red numbered boxes and wash on before, blue on
  after, legend underneath.
- Related: the general `council` skill (three-provider review of code), `ui-hill-climb` (blind A/B
  visual polish against reference apps). This skill grades usability by law, not looks against a
  reference.
