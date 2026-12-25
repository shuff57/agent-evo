---
name: shcode-issue-reports
description: "Work the student issue reports filed in shCode (the Report button, /teacher/issues) end to end, ONE report at a time: pull the queue, triage, reproduce, discuss the proposed change with the owner and wait for agreement, fix and verify in a worktree, add the What's New entry and changelog line, open a pull request, merge it when the owner says ship, deploy, verify on the live site, close the report with a plain note, then remove the merged worktrees and branches. Use when asked to \"address student issues\", \"work the issue reports\", \"what's left in the reports\", \"check the queue\", \"close out reports\", \"clean up worktrees\", or names a report number (#88). A SessionStart hook prints the triage when a session opens inside shCode. Also grows itself: every time the owner has to ask for a check the run should have done, it records the lesson here."
---

# shCode student issue reports

Students file reports from any page with the Report button. Each one is a row in the production D1 table
`issue_reports` (status `open | in-progress | fixed | deferred`, plus a `resolution_note` the reporting student
sees next to the status). This skill is the whole loop: queue -> triage -> pick ONE report -> reproduce -> discuss
with the owner -> mark in progress -> fix in a worktree -> What's New + changelog -> verify locally -> **open a PR ->
merge (when the owner says ship) -> deploy -> verify production** -> mark closed with a note -> report ->
**clean up** -> reflect.

## Working with the owner (owner's rule, 2026-12-15)

- **One report at a time.** Pulling the queue and triaging is read-only and may cover the whole queue. Then take
  ONE report all the way through (reproduce -> discuss -> agreement -> fix -> verify -> PR -> ship/deploy ->
  live check -> close -> report) before starting the next. While waiting for the owner's agreement, ship approval
  or an answer, STOP; do not begin another report unless the owner explicitly parks the current one or asks for a
  batch. Do not batch fixes, worktrees, PRs or questions across several reports unless the owner asks for a batch.
- **Discuss the change with the owner before editing code.** For every report (enhancement or bug), tell the owner
  what you reproduced, the cause, your recommended change and what the student will experience. Ask any unresolved
  decisions in the same message with 2-4 concrete options, recommended first (AskUserQuestion). Then WAIT for the
  owner's go-ahead before editing code or dispatching a builder; shipping (merge/deploy) is still a separate
  "ship" from the owner. If implementation reveals a material new decision, stop and discuss it.
- **Settle these product/design questions explicitly before coding** (when they apply):
  - **Storage and persistence:** where does the data live? Account or browser only? Across devices? Private or
    shared with classmates/teachers? What survives sign-out or deletion? (A previous run built browser-only doc
    bookmarks when the owner wanted account-synced ones.)
  - **Placement and scope:** where will users find it? Which pages, editors, roles and modes should support it?
  - **Replacement and removal:** does an existing or legacy feature stay, disappear or redirect? What happens to
    old links and existing saved data? (A previous run left "reSHape (legacy)" in place when the owner wanted it
    removed and its links redirected.)
- Put these decisions to the owner in one message per report (what it is, options if any, your recommendation), not
  a pile of questions for the whole queue. The owner likes being asked with choices for anything that is a
  decision rather than a defect.

The repo is `~/Documents/GitHub/shCode` (GitHub `LeftHandDev57/seSHion`, default branch `cs-3d`). Its main checkout may sit on
another session's branch; never work in it. Make a worktree per report from `origin/cs-3d` (one report at a time; only
batch related ones if the owner asks):
`git worktree add -b fix/issue-<id> ~/Documents/GitHub/shCode-<id> origin/cs-3d` (`fix/issues-<ids>` only for an owner-asked batch), symlink
`node_modules` to the main checkout's, copy the git-ignored `public/reshape/kernel`, `public/models` and the three
`functions/_shared/*.generated.ts` (lesson-starters, pa-pseudocode, solutions) from the main checkout, and the CONTENTS of
`pa-pseudocode/` (`cp -rn <main>/pa-pseudocode/. pa-pseudocode/`: the folder already exists in a worktree, so a plain `cp -r`
nests it one level too deep). Only the branch names `fix/ ship/ feat/ integ/ issue/ report/` are ever removed by the cleanup
script, so keep to them. Read the repo's `CLAUDE.md` before changing code: it is long and it is right.

## 0. Before anything: read the lessons

Read `references/lessons.md` first, every run. Each entry is something the owner once had to ask for. Follow
every rule in it as if it were in this file. They are the reason this skill exists in its current shape.
Where an older lesson entry describes an older workflow (for example pushing after a deploy, or batching several
reports into one integration branch), the current procedure in this file takes precedence.

## 1. Pull the queue

```bash
S=~/.claude/skills/shcode-issue-reports/scripts
node $S/issues.mjs counts                 # open / in-progress / fixed / deferred
node $S/issues.mjs list                   # open + in-progress (default); also: list deferred | all
node $S/issues.mjs show 88,89             # message, page, lesson, browser, screen, note, reporter + role, the code they had open
```

It reads production D1 through the repo's `npm run d1` wrapper (wrangler is already logged in; no password is
involved, never ask for one). `scripts/pull-issues.mjs` in the repo does the same over the API but needs a teacher
password in the environment; do not use it unless the owner sets that up.

Also re-check deferred reports whose reason may have changed (a feature now exists, a lesson was rewritten).

**First-pass triage, and the hook.** `node $S/triage.mjs` sorts the OPEN reports into `FIX-NOW` (a bug or quirk with something to
reproduce from), `REVIEW` (an enhancement, a "bug" that reads like a wish, or anything touching grades, scores, due dates or
attempts: the owner decides) and `NEEDS-INFO` (too little to act on), each with its reason. A SessionStart hook in
`~/.claude/settings.json` runs `triage.mjs --hook` whenever a session opens inside a shCode checkout or worktree: it prints the
list from a cache at once and refreshes the cache in the background, and never fails or slows a session. The verdicts are
a FIRST PASS from the report's words; the rules are `classify()` in `triage.mjs` (change them there). Always `show` and
reproduce before acting. **`FIX-NOW` means investigate first; it never authorizes editing or shipping.**

## 2. Triage each report

Take ONE report at a time (section "Working with the owner"): start with the first `FIX-NOW` one from the triage, and
bring any `REVIEW` one to the owner on its own before acting. Read the message AND the context (`show`): the page,
lesson id, the student's own code at the time, their screen size and browser. Reproduce it before deciding: the
lesson on the dev server, or the live site with a throwaway account (section 6a). Then put it in one bucket:

| Bucket | What to do | Ends as |
| --- | --- | --- |
| Real bug | propose the fix to the owner (see "Working with the owner"), then fix it | fixed |
| Grader refused a correct answer | first run the student's own code through the lab's check to see WHICH card failed and why (it may be right, with an unhelpful message: then fix the message); loosen the check (grading here is lax by design: accept any phrasing of a correct idea) and pin it in `scripts/test-grader-tolerance.mjs`; then sweep every lesson.json for the same pattern shape and offer the owner the siblings | fixed |
| Lesson text wrong or unclear | fix the words; never ask a student for something not taught on an earlier screen | fixed |
| Feature request (enhancement) | it is the OWNER's decision: ask with AskUserQuestion, 2-4 concrete options, recommended first, and settle the product questions above before coding | fixed / deferred |
| Already done by something that shipped | say where it is, in student words | fixed |
| Works as intended | explain kindly why, and what to do instead | deferred |
| Cannot tell what they meant | ask one specific question in the note | deferred |
| Noise ("never mind", a test) | short kind note | deferred |

Before saying a feature "already exists" (to the owner or the student), open the page fresh at 1366x768 and
screenshot it before any click: if it only appears after a click, or is hard to see, that is part of the report.

The owner likes being asked with choices for anything that is a decision rather than a defect. Ask one report's
questions at a time (not several reports bundled together), and discuss the proposed change with the owner
before editing code.

## 3. Mark it in progress, with a note

Once the owner has agreed to the proposed change, mark it, so the student and the teacher page show it is being handled:

```bash
node $S/issues.mjs set --ids 89 --status in-progress --note "We're working on this. Thanks for the idea!"
```

At this stage the note is only "we're working on this"; the real resolution note is written when the report is closed
(section 7), AFTER the fix is live and verified.

## 4. Fix

- **Only after the owner has agreed to the proposed change** (see "Working with the owner"). Then:
- Small fixes: do them directly. Bigger ones: a written spec (`codehs-review/*-SPEC.md`) and a builder agent,
  split by file ownership so two agents never edit one file. Nothing new is deployed until the owner says so when
  it adds a migration, a Worker, a binding, or a new feature; ordinary fixes to reported bugs ship in the normal loop.
- Repo rules that bite: inline styles with CSS variables (never `white` on `--brand`; use `--on-brand`); lesson
  voice is plain, for 14-year-old beginners; carried lesson starters change -> run `generate-lesson-starters`
  BEFORE `check-solution-leak`; docs examples must run (`test-moshion`); commit messages end with the
  Co-Authored-By line the session gives.

### 4a. What's New and changelog (part of the same PR)

Every **user-visible** change (new feature, changed behaviour, student-visible fix) includes release communications in
the same PR. Add a **changelog** entry always, and a **What's New** entry by default; if you skip What's New (for
example a minor grader correction, or something that already existed), say why in the report to the owner. A previous
run shipped #194-#200 with neither, and the owner had to ask "did we make a whats new and enter changelogs".

- **What's New:** prepend an entry to `WHATS_NEW` in `lib/whats-new.ts` (newest first). Use a stable unique `id`
  (never reused/renamed), the real ship date, the right `audience` (`student` | `teacher` | `all`), a plain title and
  summary for a 14-year-old beginner, optional steps (at most 3), and an optional internal `action` link. Read the
  comments at the top of that file and the "What's New" section in `CLAUDE.md`.
- **Media — a video clip whenever the change can be shown (owner's rule, 2026-12-15: "when possible whats new should be videos highlighting the change"):**
  default to recording a short **clip** that shows the change in use, not a still. Add a recipe for the id under
  `scripts/whats-new/record.mjs` that actually demonstrates it (press the new button, draw the line, publish the
  game and let the picture appear), then record against a FRESH dev server (`PORT=3019 DEV_REAL_DB=1 DEV_ROLE=teacher
  npm run dev`, then `node scripts/whats-new/record.mjs <id>`). Commit `public/whats-new/<id>.jpg` and
  `public/whats-new/<id>.mp4` (silent H.264, 1280x720, 5-15 s, under 1.5 MB) plus meaningful `alt` text. Use
  `posterOnly` ONLY when there is genuinely nothing to watch (for example an answer that needs a live model) or
  recording is impossible; never choose poster-only just because it is quicker, and say why in the report to the
  owner if you do. Look at the clip/contact sheet (or ask the owner to) before shipping. Make sure the media files
  are tracked in git (`git status`) — a recipe with untracked media is a deploy that 404s.
- **Changelog:** add a plain-language bullet to `app/changelog/page.tsx`, newest entries first, reusing today's date
  group or adding one. Explain what students will see, not file or code names.
- Run both checks before the full suite: `node --import ./scripts/register-ts.mjs scripts/test-whats-new.mjs` and
  `node --import ./scripts/register-ts.mjs scripts/test-issue-check.mjs` (a new What's New entry can break the
  issue check's shortlist test; use distinctive wording).
- The scratchpad proof screenshots/videos from section 5 are NOT the same thing as committed What's New media; keep both.

## 5. Verify locally (all of it, every time)

1. `npm test` in the background with a long timeout (it takes over 10 minutes; a 10-minute limit kills it).
   Restore `.gauntlet/occt-checks.json` afterwards (the run rewrites it). A known flake: `test-grader-tolerance-3x`'s
   3-8-23 runtime check under load; rerun it alone and say so.
2. A real browser on the dev server for anything a student sees: `PORT=3019 DEV_ROLE=student npm run dev`, a
   `dev_student=<name>` cookie per identity (`DEV_REAL_DB=1 DEV_ROLE=teacher` for a class with a teacher). Use
   `playwright-cli` with throwaway session names, at 1366x768 (a school laptop), and READ the screenshots.
   Never run `npm test` while that dev server runs. Never touch the `mom` browser session.
3. Anything multiplayer or real-time: also check between two machines (`ssh pc2` desktop, `ssh minisforum` NAS;
   the NAS needs `source ~/.nvm/nvm.sh` for node), and clean up the test files on them.
4. Leave proof: screenshots and a short video of every visible fix (side-by-side before/after for engine
   changes; use the feature in the clip, e.g. press keys in a game), in the scratchpad, and show them to
   the owner before asking to ship.
5. A fix that changes what an ENGINE property means (not just a bug): grep every internal read of it, spec the commonest real use and a value changed every frame, and count
   the published games it touches (read-only D1; say what could not be counted). A performance limit comes from the REPORTER's own scene first (lessons.md, 2026-12-11).

## 6. Open the PR, merge, deploy

**Open the PR** from the worktree once section 5's tests and walks have passed (PRs get NO CI: `tests.yml` deliberately never
runs on `pull_request`, because it runs on a machine we own; the local run IS the verification, so put its result in the body).
Use the `pull_request_create` tool if it is loaded (ToolSearch), else `gh`; then link it with `link_pull_request`.

```bash
git push -u origin fix/issue-<id>
gh pr create --base cs-3d --head fix/issue-<id> --title "<what changed> (#<id>)" --body-file <file>
```

The body: the report number(s) and what the student saw; the cause and the fix in a few lines; how it was verified (the
`npm test` line, the browser walk, screenshots) and what was NOT; for an engine change the moshion commit it depends on; the
What's New id and changelog bullet added (or why none); and the
line `🤖 Generated with [Claude Code](https://claude.com/claude-code)`. Reports live in D1, not GitHub issues, so write `Report #<id>`,
not `Fixes #<id>`. One PR per report (or a tightly related batch only when the owner asked for one), so each can ship or wait
on its own. Two PRs that touch the same file: check `git merge-tree --write-tree --name-only <a> <b>` before asking to ship both.

**Merge only when the owner says ship** (a deploy is outward-facing, and approval for one PR does not cover the next). Then:

```bash
gh pr merge <n> --squash            # no --delete-branch: a worktree still holds the branch; section 9 removes both
git fetch origin && git status -sb  # cs-3d now has the squash commit
```

An engine change goes in two steps: the moshion repo first (pushing its `main` publishes the public moshion site, so that is the
owner's call too), then shCode's `sync:moshion`. Deploy refuses while the vendored copy differs from upstream `main`
(`npm run sync:moshion -- --check`; an upstream commit that touches no vendored file is not a difference).

**Deploy from a clean worktree at the merged `cs-3d`** (`git worktree add -b ship/<id> ../shCode-ship origin/cs-3d`, set it up as
above): plain `npm run deploy` (never bare wrangler, and NOT `TRIES_STAMP_ALLOW_OLD=1`: the stamp is marked shipped, and deploy runs
`npm test` itself, where that variable makes the stamp checker's own test fail). After the merge, CI runs the suite on `cs-3d`; when
it is green for that exact commit the deploy trusts it and runs only the local-only check (`gh run list --branch cs-3d --limit 3`).
Right before deploying, `git fetch` and check that `origin/cs-3d` has not moved (another session may be merging); and check
production first (`npx wrangler pages deployment list --project-name shcode`). If `npm test` stops on `check-sketch-movers` (it reads
the sibling `../reshape-cad` repo), run the rest of the `test` chain yourself so nothing after it is skipped. A new migration:
`npm run d1:migrate` BEFORE the deploy. The live Worker (`workers/live/`) changes only when `lib/live-protocol.ts`,
`lib/live-doc-protocol.ts` or `workers/live/src/*` change: `cd workers/live && npx wrangler deploy`, BEFORE the site.
Read the log's `Deployment complete!` and `exit 0`. The merge already put the code on `cs-3d`, so there is no push to do afterwards.

### 6a. Verify production before closing

A successful deploy log or Pages deployment row is NOT enough: a previous run deployed #194-#200, but the new
`/whats-new/` media 404'd and `https://shcode.pages.dev/changelog/` still served the previous day's version. Check
the production alias itself, after the deploy finishes:

1. Walk the actual fix ON THE LIVE SITE (`https://shcode.pages.dev`) as the student would meet it, with throwaway accounts
   (a lab is locked for a fresh student by the green-to-advance gate: to walk a grader use the `--teacher` account,
   the grader is the same code, and say so in the report):
   ```bash
   W=<scratchpad>/walk
   node $S/throwaway.mjs make $W --students 2 --teacher   # s1.json, s2.json, t.json + class ct-walk-class
   ...drive the browser with those storage states...
   node $S/throwaway.mjs cleanup $W                       # must print left_over 0
   ```
   Passwords are random and never leave that process; the state files hold only a session cookie. Delete them.
   Walk the awkward cases too, not just the happy path: close the tab without Leave, click before the page has
   loaded, two people at the same spot, long output, a wrapped line. (If you added a table keyed by student email,
   add it to `throwaway.mjs` first — `cleanup` checks only its own list.)
2. Open `/?whats-new` signed in with the intended role; confirm the entry appears with its poster/clip and action.
3. `curl`/GET every new poster and clip on the production alias (`https://shcode.pages.dev/whats-new/<id>.jpg` and
   `.mp4`); require HTTP 200, the right content type and real bytes (not an HTML 404 page).
4. Open `https://shcode.pages.dev/changelog/` and assert the exact new bullet is rendered.
5. If anything is missing or stale: keep the report in progress. Compare the merged commit, tracked assets, the local
   build's `out/` files and what the site serves; then redeploy from a fresh clean worktree with `npm run deploy` and
   repeat every check above.

## 7. Close each report with a note

Only after section 6a passes for that report:

```bash
node $S/issues.mjs set --ids 89 --status fixed --note "Done! Publish a game from the moSHion sandbox with Publish game, and find classmates' games in Library > Games."
node $S/issues.mjs set --ids 64 --status deferred --note "Which lab was it? This page is a reading with no Submit button. Report again from the lab and we'll look."
```

Status words: the owner says "closed"; the app's word is `fixed` (the script accepts `closed`). `deferred` = not
changing now, with the reason. `open` = untouched. Read back the status and full note from the script's output (or
`issues.mjs show <id>`) to confirm the student-facing reply is complete.

Reports the OWNER filed (reporter role `admin`/`teacher`; `show` prints the reporter role — check it first) need no note:
set the status only and tell the owner in the report to them. If the role is missing from the output, look it up in the
`students` table before treating the report as a student's.

The note is read by the STUDENT who filed it (and their teacher). Write it to a 14-year-old: what changed and where
to find it, or why not and what to do instead. No file names, no code internals, no blame ("you did it wrong").
Under 2000 characters; two sentences is usually right. Only mark `fixed` after the live check in section 6a passed.

## 8. Report to the owner

A short table: report, what it was, what changed, PR and deployed commit, status set, how it was verified (tests / dev
browser / live site / other machines), the What's New id and media check results, the changelog bullet check, the
student reply read back, with the proof screenshots. Say plainly what was NOT verified (for example visual clips if
this agent has no image input).

## 9. Clean up the worktrees and branches

When a report is closed and its PR merged, remove what it left behind, including the deploy worktree and any scratch ones:

```bash
node $S/cleanup.mjs             # a dry run: what would go, and what stays and why
node $S/cleanup.mjs --apply     # remove the worktree, the local branch and the remote branch
```

It looks at `shCode` and its sibling `moshion`. A worktree or branch goes only if it is finished: an ancestor of `origin/cs-3d`
(or the moshion default branch), or its PR was merged with nothing committed to the branch since. It never touches the main
checkout, a worktree with uncommitted changes, a branch with commits in no merged PR, or a branch name outside the owned
prefixes. "Keep" lines say why, so pending work (a held engine change, an unshipped sibling report) stays visible. A branch that holds
two reports' commits, only one of which shipped (cherry-picked into a separate ship branch), is kept until both have: that is
correct, not a bug. Also stop what you started (dev servers by PID, `playwright-cli -s=<name> close`) and delete scratch files in
`~/.cache/claude-shcode-issues/`.

## 10. Reflect (this is how the skill grows)

The owner should never have to ask "did you check X?" or "what else needs checking?". When they do, the run
missed something. Every time the owner:

- asks you to check, test, verify, screenshot or look at something you had not already,
- finds a defect you reported as done,
- corrects a status or a note you set,
- or has to repeat an instruction from an earlier run,

then, before ending the turn:

1. Add an entry to `references/lessons.md`: the date, what the owner had to ask, why the loop missed it, and the
   rule that would have caught it (a concrete step, not "be careful").
2. If the rule belongs in the loop itself, also add it to the matching section above (keep this file the
   procedure; lessons.md is the history and the reasons).
3. Tell the owner in one line what you added to the skill.

At the end of every run, even a clean one, spend one minute asking: what did I check only because I happened to
think of it? If it should be standard, add it to section 5.

The skill's files live in `~/Documents/GitHub/agent-evo/skills/shcode-issue-reports/` (symlinked into
`~/.claude/skills/`). Edit them there. Do not commit agent-evo; the owner reviews and commits it.
