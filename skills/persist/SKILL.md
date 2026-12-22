---
name: persist
description: Turn vague, rambling wishes into a persistent /goal prompt that works unattended until done. Use for "persist", "persistent" or "persistant" prompt/mode, "ramble to prompt", "work without me", "don't stop until it's done"; not for a casual "keep going" or for saving data.
---

# Persist

Turn the user's goal into one `/goal` prompt that an agent can work on without them, then start it if
they ask. You write and launch the run. The run does the work.

`/goal` is a Stop hook: after each turn a small model reads the conversation and sends the agent back
until the condition is met. It cannot run commands or open files, so **done has to be something the
agent shows in the conversation**. A run can still end or pause early: the judge can rule the goal
impossible, several turns with no tool call end the loop, unrecoverable errors clear it and usage
limits pause it. Tell the user this.

## 0. Read the ramble

The user talks loosely, with typos and half sentences. That is the input, not a problem to send back.
Pull out:

- **What** to improve or build, and **who** it is for.
- **How good**: words like "best", "intuitive" or "don't settle" make it a quality goal (step 3).
- **Permissions** they mentioned ("open PRs and merge often").
- **Tools or skills** they named, fixing the spelling ("ux concil" is `ux-council`).

Keep their strongest wording in the goal line. Do not add features or scope they did not ask for.
Start your reply with the goal restated in one sentence, so a wrong reading is caught early.

## 1. Preflight (read only)

Check what applies, so the prompt states facts and not guesses:

- **`/goal` itself:** it needs a trusted workspace and is off when `disableAllHooks` is set.
- **Repo:** the real mainline branch (do not assume `main`); whether it is a fork (a PR can target
  the upstream project by accident); whether it is public; whether CI and branch protection exist.
- **Live systems:** any deployed site, database or account the work could touch.
- **Neighbours:** other active threads, worktrees, containers and ports the run could collide with.
- **Named files:** every file the prompt tells the agent to read exists on the base branch.
  Untracked and ignored files are missing from a new worktree.
- **Skills the run will use:** read each one. Where it stops to ask or wait for approval, answer it
  in the prompt, or the run stalls.

## 2. Ask once, only if needed

Ask only for a missing goal or a permission the request implies but does not state. One question
round, with a recommended option. Decide everything else yourself and put it in the prompt.

Permissions are off unless the user grants them **for this run**: push and open PRs, merge, deploy,
spend money, write to a live system. A grant from an earlier run does not carry over.

## 3. Pick the kind of "done"

- **Checkable** (tests, a build, a list of items): state the commands and the expected result. Leave
  out BAR, PLATEAU and PLATEAU EXIT.
- **Quality** ("best", "intuitive", "polished"): include BAR and PLATEAU, and turn the wish into
  tests someone else can run. For anything people use: a fresh subagent gets only a plain-language
  task and the running product, with no code or hints, and finishes with no wrong turn.

## 4. Fill the template

```
/goal {GOAL}.

{BAR}
Done means all of this, with the evidence shown here after your last change:
1. {CHECK}
2. {MORE CHECKS}

Workspace: {folder, base branch, own branch or worktree, own ports}. First read {FILES}.
{PERMISSIONS}
{ANSWERS to the gates of any skill it uses}
{PLATEAU}
Don't ask questions or stop to report; pick the sensible default and log it. Keep a checklist in PROGRESS.md (don't commit it) and re-read it if your context gets summarized. Never weaken, skip or delete a test, check or target to pass. If something needs a login, a secret, a destructive step or a permission you were not given, record it and carry on with the rest.

The goal also counts as met if only blocked items remain, each shown here with what was tried and the error{PLATEAU EXIT}; then report what is done, what is left and why.
```

**PERMISSIONS**, default: `You may commit on your own branch. Don't push, open PRs, merge, deploy,
spend money or write to any live system.` Replace only the parts the user granted. With merging
granted, add: small PRs, one problem each; name the repo and base branch explicitly; before each
merge run the relevant tests and get a fresh agent's review; no PR from the run is left open.

**BAR** (quality only): use the user's if they named one. Otherwise: `Before changing anything, pick
the best real example you can find for each part of this goal, one you can actually open and compare
with, without signing in or signing up. Record each pick and why. You may swap in a stronger one
later, never an easier one.` Add a done check: a fresh critic compares ours with the pick, labels
stripped, and picks ours.

**PLATEAU** (quality only): `A round with no progress is not the end: change approach and run
another. A round is a set of changes followed by every check.` **PLATEAU EXIT**: `, or two rounds in
a row, each with a new approach, pass no additional check and remove no problem a tester or critic
reported`.

Rules for filling it in:

- Unrelated work elsewhere needs its own worktree and ports, not a list of off-limits files. Add one
  only if the user says the work overlaps.
- Leave architecture and method to the agent. Name a skill or tool only if the user did.
- `/goal` must be the first characters, and the whole prompt under 4,000 characters (`wc -m`).
- There is no spending limit unless you add `Or stop after N turns.`

## 5. Show it, then launch on request

Show the prompt, then say in a few lines what it allows the agent to do without asking and that it
has no cap unless one is in it. Save a copy to a file outside the repo and give its full path.

Launch only when the user says to. If their request already said to run or launch it, that counts.

- **T3 Code:** `t3_thread_launch` with a `title`, the prompt as `message` and the project. For repo
  work set `workspaceStrategy` (the default is the project checkout): `worktree` from the base branch,
  or `existing_worktree` if you made one. The new thread inherits your `runtimeMode`; an
  approval-required mode stalls an unattended run, so say so instead of launching.
- **Elsewhere:** from the workspace, in the background with output to a log:
  `claude -p "$(cat /full/path/goal.txt)" --permission-mode auto --output-format stream-json
  --verbose`. Stop it by killing the process. Or the user pastes the block into a session.

Then **confirm it is enforced**. The agent writing "Goal set" is not proof. Find the new session's
transcript under `~/.claude/projects/` and grep it for `"attachment":{"type":"goal_status"` (the bare
word also appears in sessions with no goal). If there is none, say the run is not being enforced.
Tell the user that `/goal` shows status and `/goal clear` stops it.
