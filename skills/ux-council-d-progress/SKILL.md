---
name: ux-council-d-progress
description: Phase D of the UX council - time, progress and the end (Doherty, Goal-Gradient, Zeigarnik, Peak-End). Grades and fixes how the app responds while work runs, how progress is shown as things done, how unfinished work is kept and found again, and how the finish and the errors at the end feel, with a model panel the owner picks. Keeps Phase A to C locks and locks what the owner approves. Use for "run phase D", "ux council progress phase", "show progress", "the ending feels flat", "long jobs look frozen", or as the last phase of a ux-council run.
---

# UX council, Phase D: time, progress and the end

Part of `ux-council`. The panel, ledger, capture, rounds, approval and scorecard are in
`~/.claude/skills/ux-council/SKILL.md`; read it and follow its Steps 1 to 5. This file adds what is
specific to Phase D. It is the last phase, so the scorecard for all four phases follows it.

**Before you start.** The ledger must have Phase A, B and C locked sections. If one is missing, ask the
owner whether to run it first or go on without it, and note the answer. Every earlier lock stays.
Progress cards, status chips and finish screens must fit the layout Phase A locked and keep the one
primary per state; a finish screen's single primary is part of that rule.

## Laws and checks

Copy this section into the critic prompt's `{PHASES}`.

**Phase D, time, progress and the end**

- **Doherty.** People stay productive when the app answers within about 0.4 seconds. Check: every press
  shows a response at once; a long job shows its stages, a time range, the time so far once it runs
  long, and a Stop; nothing looks frozen; a job keeps running when the user goes elsewhere, and its
  state shows from there (for example on the navigation item).
- **Goal-Gradient.** People speed up as they near the goal. Check: progress is counted as done ("3 of
  8", "page 2 of 5"); finished steps get a check mark; the steps left are visible; each item in a
  batch shows its own state in plain words.
- **Zeigarnik.** Unfinished work stays on people's minds. Check: work is saved the moment it exists
  and survives leaving the screen and restarting; unfinished work is easy to find and resume and is
  marked as needing a look; a batch can be closed out on purpose.
- **Peak-End.** People judge an experience by its best moment and its end. Check: the finish says
  plainly that it is done and where the result went, by name; one primary next step and nothing
  competing; an error at the end is a plain sentence with a way forward, never raw technical text; a
  job the user stopped reads as calm, not as a failure.

## Scenes

Keep every earlier scene. Add, with ids `D01`, `D02`, ..., with action notes:

- the main job just started, mid-way and after it has run a while (use a scripted delay or a slow
  fake backend so the state can be captured each round);
- the navigation while a job runs and when it has finished or needs a look;
- a batch part done;
- the finish screen;
- an error at the end (a failed save, a rate limit, a server error), using a fake;
- a job the user stopped;
- the app reopened with unfinished work.

## Fixes that usually pay

From the D.A.D council (about 7.3 to 8.7). These are examples to test against, not rules:

- Save new work at once; a retry replaces a failed item but never one that passed.
- One progress card for every long job: stages, a time range, the time so far after a minute, and
  Stop. Stop drops the result and keeps the user's input.
- Show a running job's state on its navigation item ("Writing...", "Ready ✔", "Needs a look"), and
  never replay presses made during a job.
- Count progress as done: a check mark beside finished step numbers, "N of M converted", "✔ N
  published, then N ready, N to review, N to fix", with a chip per item.
- A finish screen that shows only the finish: "✔ It's in <place>", the place by name, its ID on a
  small line, one primary next step and a link to see the result.
- A stop that really stops before the final save, and a calm message for it.
- Plain sentences for every error the user sees; raw text only in a details fold.
- A way to close out a batch, and reopening only while a batch still has work left.

## Usually locked after Phase D

Save-at-once and the retry rule, the progress card, the navigation status words, the done counts and
chips, the finish screen and its single primary, the stop behaviour, and the error wording rule. Each
with its protected property, for example `[Zeigarnik: nothing written is lost]`,
`[Peak-End: one clear finish]`.

## Watch for

- Time and motion are hard to judge from stills. Capture the same job at fixed points, with notes
  saying how long it had run.
- Use fakes for slow jobs and errors so tests and captures never hit real paid services or publish
  anything real. Ask the owner before any step that would.
- Make sure tests write to a scratch store, never the user's real data.
