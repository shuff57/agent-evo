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
- Run each capture on a fresh copy of a seeded store (the app's data-folder setting or env var), with
  a scratch `HOME` and a set `PATH`. That keeps the owner's real data and keys out of every capture,
  and it makes machine-dependent states (which AI or tools are installed, what is signed in)
  the same every round. Make one store per state you need (first run, set up, not set up, with
  saved work) and record them in the builder notes.
- Under xvfb with no window manager the app window never has OS focus. Toolkits that check it
  (egui's `has_focus()` does) then ignore every keyboard shortcut a script presses, so a
  Ctrl+Enter scene silently shows nothing. Make the app's scripting hook report the window as
  focused while a script runs, and prove one shortcut scene works before trusting the rest.
- Prefer a keyboard shortcut to a scripted click on a button whose position depends on content
  above it: the shortcut doesn't move when a fix adds a line.
- Run captures one at a time. Two apps scripted in parallel under xvfb starve each other of frames,
  and scripted clicks then land before the screen is ready.
- Scenes that need a slow job or a failure (a long AI call, a rate limit, a server error) use
  `scripts/fakeai.py`, a local OpenAI-compatible server that hangs or returns an error, pointed at
  through the app's custom-server setting. Never use a real paid service, account or publish target
  for a capture.
- Seed a returning user's store with everything a real returning user would have, not only the
  record under test: names the app remembers from earlier use, recent places, preferences. A seed
  that skips them shows the panel fallback text no real user sees, and the panel grades it.
- Scripted clicks are fixed points. Anything that changes height before the click (a paste that grows
  a text box, a message that appears, a list that loads) moves the target. Aim each click at where
  the target is after the change, and check the capture shows the press happened.
- A fix can move what a scene's script relies on: a reordered list, a new link above a toggle, a
  state the store no longer reaches. Check every scene against its note after each round's
  captures, not only the scenes you meant to change, and re-point or re-seed the ones that moved.
- Before capturing, list each scripted tap's target and ask whether this round added or removed
  anything above it in the same column (a help line, a moved link). If so, measure the target in
  a fresh capture first (find its edges in the image) and update the tap. A tap that lands on a
  label leaves the scene in its "before" state, and the panel grades a defect you didn't ship.
  The contact sheet can't show it: the screen still looks plausible.
- On a busy machine (check `uptime`; a load average far above the core count), scripted taps get
  dropped even when nothing moved: a dock press that only lights the item on hover, a second tap
  lost. Re-run just the scenes that missed, one at a time, before you re-aim anything. A tap
  that misses twice in the same place has moved; one that hits on a re-run was load.
- Build seed stores only from captures that already ran with the scratch `HOME`. A store saved
  from a run that could see the owner's real setup carries its traces (here, an "AI already
  picked" flag set because the real machine had a key).
- Look at each capture before grading. A scripted click that missed gives you the wrong screen, and
  a panel grading the wrong screen gives you a wrong score.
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
- A capture found wrong after grading (a missed click, a seed that showed a state no user sees, a note
  that says something happened when it did not) voids the scores of every phase that scene could
  affect. Keep the bad image and the void scores aside, fix the capture, and have the same panel grade
  those phases again on the full scene set. Report the void and why; never quietly patch a number.

## Step 5: the scorecard (always last)

Every run ends here, including a grade-only run.

1. Capture every scene in the ledger on the final build.
2. Send each member the whole scene set with `references/critic.md` in **grade-all** mode: score every
   law of every phase and each phase out of 10, and name the weakest law in each phase with one
   located gap.
3. Check every member wrote one line per phase. A member that skipped a phase or wrote lines that do
   not parse is re-asked once for just those phases; after that it is `no score`.
4. `python3 scripts/scorecard.py "<Member>=/abs/member.jsonl" ... --start A=<n>,B=<n> --laws` prints
   the table below and a per-law table. Write the scorecard into the ledger and give the owner the
   table in the final reply:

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
next run should start. Numbers compare only when the panel, its effort, the scene set and the rubric
are all the same as last time; when any of them changed, say the numbers do not compare and treat
this scorecard as the new start.

Before reporting a gap, open its scene and check that it is there. A gap that misreads the image is
reported as a misread, never passed on as a finding. The member's score stands as given.

## Launching the panel

- **T3 Code:** one `delegate_task` per member, all in one turn, read-only review, at the chosen effort
  (`claudeAgent {effort}`, `codex {reasoningEffort}`, `opencode {variant}`). The task is the filled
  critic prompt plus the absolute paths of the images and of the output file. Follow each task's
  `next`; do not poll.
- **Claude Code without T3:** the Agent tool reaches Claude models only. For other providers use
  `t3 thread start --provider <p> --model <m> --wait` if the `t3` CLI is installed. If a chosen member
  cannot be reached, tell the owner. Do not substitute.
- A member whose task fails at startup is retried once, then reported unavailable.
- Some members refuse a brief that says "read this file and do exactly what it says" and "append
  to this file". GPT Sol in Codex refused it three times, even with the owner's words quoted, and
  the owner could not see its thread to confirm. It graded at once when the brief asked it to read
  the rubric as data and reply with the JSON (`fill_critic.py --reply`), with no file writes. Write
  its reply into its output file yourself. Probe a new member with a one-image question first.
- Each member appends JSON lines to its own output file. Read the files, not the chat replies.

## Filling in the critic prompt

`scripts/fill_critic.py` fills it in: `python3 fill_critic.py --mode grade-all --phases A,B,C,D
--context "<what the app is for and who uses it>" --locks locks.md --scenes scenes.tsv
--outfile /abs/<member>.jsonl > <member>.prompt`. It copies each
phase's laws from the phase skills and checks every image path exists. Write `locks.md` from the
ledger yourself: the locked sections, owner decisions and Choices already decided. Leave out scores,
panel member names ("an earlier reviewer wanted ..."), builder notes and history, because the panel
must not know earlier scores or who said what.

`references/critic.md` has these slots:

- `{CONTEXT}`: one or two sentences on what the app is for and who uses it, so "best-in-class for
  this kind of user" means something.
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
- `scripts/fill_critic.py`: the panel prompt for one member (see Filling in the critic prompt).
- `scripts/scorecard.py`: the scorecard table from the members' JSON lines.
- `scripts/fakeai.py`: a local AI server that hangs or fails on purpose, for in-progress and error
  scenes. `python3 fakeai.py <port> hang|429|500|503`.
- Related: the general `council` skill (three-provider review of code), `ui-hill-climb` (blind A/B
  visual polish against reference apps). This skill grades usability by law, not looks against a
  reference.
