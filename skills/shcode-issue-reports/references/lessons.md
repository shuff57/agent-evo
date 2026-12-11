# Lessons: what the owner had to ask for

Read this before every run. Newest at the top. Each entry: the date, what the owner had to ask, why it was
missed, and the rule. When a rule is general it is also in SKILL.md; this file keeps the reasons.

## 2026-12-10 (night): `left_over 0` is only as good as the table list (no owner ask; found by the run)

- **`throwaway.mjs cleanup` printed `left_over 0` while 3 notes rows were still in production**: its delete list is hard-coded and its left-over count
  checks only four tables, so a feature with a NEW table is never cleaned or counted. Found only because the run queried the new table by hand.
  **Rule:** when a deploy adds a table keyed by a student email, add it to `byEmail` (and the `left_over` sum) in `throwaway.mjs` BEFORE the live walk, and after
  cleanup run `SELECT COUNT(*) FROM <table> WHERE <col> LIKE 'shcode-ct-%'` yourself. (`student_notes` is added now.)
- A migration that is additive and the only one pending (`npm run d1:status`) is applied with `npm run d1:migrate` BEFORE `npm run deploy`; confirm `No migrations to apply`.

## 2026-12-10 (evening): five reports, an engine fix and a notes app (no owner ask; found by the run)

- **The moshion repo has NO `node_modules`**; its specs need `playwright`. Symlink `~/Documents/GitHub/spashial/node_modules` into the moshion worktree.
  Engine specs also need a **1000x700 viewport**: at 600x500 the canvas is below the fold, the runner never draws, and every pixel check reads
  "transparent" (looks like an engine bug, is the test). Run a spec against the OLD engine (`git stash push moshion.js`) to prove it can fail.
- **`throwaway.mjs` defaults to the deleted `shCode-deploy`**: run it as `SHCODE_REPO=<a worktree> node throwaway.mjs make|cleanup ...`.
- **A spaSHial "bounce" report was a method used as a property**: `box.applyForce.y = 100` silently does nothing (`applyForce(x, y, z)` is a method, assigning
  `.y` onto it succeeds). The student then raised `bounciness` to 1 so the box would move at all, and a bounce of 1 or more never loses energy, so it tumbled.
  **Rule:** before treating a "physics is broken" report as an engine bug, check the student's calls against `docs/spashial.d.ts`, then reproduce in the REAL runner
  (`tests/launch.mjs` + `sandbox.html`, hold keys with `page.keyboard`), not only in Node/Jolt (a flat drop at bounciness 1 never spins; the runner did).
- **`fill(r, g, b, a)` already takes alpha, on the 0-255 scale** (a 0-1 value looks fully clear). "Add opacity to fill" is a docs pointer, not a feature.
- **A "social menu / achievement" report can be a missing hook, not a broken award**: `visit_messages` only fired for the `/messages` path, never for the
  envelope dropdown. Check the live site as a throwaway student for BOTH routes to the same place before choosing the fix.
- **A recovery routine that runs twice duplicates work** (dev's StrictMode double effect, a "Try again" press): the notes app recovered one typed note twice
  until only the latest load was allowed to act and "already on the server with these words" counted as saved. **Rule:** make any "put back what was unsent" step
  idempotent and test it by reloading while offline, then reconnecting.
- A `run-code` button lookup by `{ name: /^Run/ }` fails (the label is an icon plus text); use the editor's Ctrl+Enter, and close the What's New popup first.

## 2026-12-10: a worktree setup trap that hid until the full test run (no owner ask; found by the run)

- **`cp -r <main>/pa-pseudocode pa-pseudocode` NESTS the copy** (`pa-pseudocode/pa-pseudocode/...`) because `pa-pseudocode/` already exists in a
  fresh worktree (its README is tracked), so every answer file sits one directory too deep. Targeted tests never read them; the first full `npm test`
  stopped at `test-pa-ai-graders` with ENOENT `pa-pseudocode/3-9-3-ch3-group-pa-demo.md`. **Rule:** copy the CONTENTS (`cp -rn <main>/pa-pseudocode/. pa-pseudocode/`),
  and check one file after (`ls pa-pseudocode/3-9-3-ch3-group-pa-demo.md`) before trusting a worktree for a full run. (`public/reshape/kernel` and `public/models`
  are not tracked, so a plain `cp -r` is right for them.)
- **A full `npm test` is ~25 minutes** and the log's own `exit N` line is the only signal (`timeout 590 bash -c 'until grep -q "^exit [0-9]" <log>; do sleep 5; done'`, repeated).
  After a red command, resume with `npm test -- --from <part of the command>` (list runner, `scripts/tests.list`, once that PR is merged); before it, split the old `package.json` chain on ` && `.
- Several PRs that each add one test to the single-line `package.json` chain conflict pairwise however far apart the tests are; the list file (`scripts/tests.list`) is the fix.
  Check a batch with `git merge-tree --write-tree --name-only <A> <B>` for every pair BEFORE asking the owner to merge, and build a throwaway integration branch to run the shared tests.

## 2026-12-06: six reports in one run (no owner ask; found by the run)

- **A builder agent's one-line hook broke a source-regex test that only the deploy ran.** The achievements agent put
  `trackRunPress(...)` before `runCodeRef.current()` in LessonWorkspace's Ctrl+Enter branch; `test-ai-check` matches that
  branch's text and failed 26 s into `npm run deploy`. **Rule:** a builder that edits a big shared component (LessonWorkspace,
  TextureEditor, AuthButton, layout) must run the scripts that grep its source (`grep -l LessonWorkspace scripts/test-*.mjs`)
  before it reports; and put an added hook AFTER the existing call, not before it.
- **The student-lens agent after deploy found a defect nobody had reported or tested:** Ctrl+Enter ran the program AND inserted
  a blank line (CodeMirror's default `Mod-Enter`). Pre-existing (CodeMirrorPane was untouched by the deploy), found only because
  the tester used the shortcut an achievement promotes. **Rule:** a new feature that rewards a behaviour (an achievement for a
  shortcut) makes that behaviour worth walking; keep running the student-lens agent on every batch.
- **The What's New popup opens ~6 s after a page loads and swallows the first click** (a Run click, an editor click), in dev and
  live. Close it first in a walk; the live walk reports "click intercepted" until you do. Not changed (owner's design).
- **`playwright-cli run-code` has no `require`**: read a state file in bash and inline its cookie JSON
  (`addCookies($COOK)`); to read a value, grep `### Result` from the output.
- **A mixed batch ships in parts.** Engine features need the upstream moshion `main` pushed FIRST (deploy refuses a vendored copy
  that differs from it), a migration is applied with `npm run d1:migrate` BEFORE `npm run deploy` (it runs from the deploy tree),
  and the owner's "ship" answer covered the moshion push. Merge the per-feature branches into one `deploy/...` worktree and
  fix any cross-branch test failure THERE.

## 2026-12-05: two traps found by the run (no owner ask)

- **`issues.mjs` died with `spawnSync npm ENOENT`** because its default repo was `shCode-deploy`, deleted 2026-12-04, and a
  missing cwd reports as ENOENT on the command. The default is now the main checkout (reading D1 needs no worktree).
  **Rule:** an ENOENT from a script that spawns `npm` means check its `cwd` exists before suspecting PATH.
- **A cleanup `git checkout -- .` in the fix worktree threw away my own uncommitted edits** (only the new, untracked files
  survived). **Rule:** commit (or stash) before any cleanup; to stop a dev server and close a browser, touch neither the tree
  nor git. Look at `git status` first.
- A new editor feature that tracks the pointer must not reuse a state another tool already owns (`hoverCell` is the Select
  tool's and only updates under Select): the readout stayed on the size line until it had its own state.

## 2026-12-04 (later): the owner asked for "a student tester" after everything was already green

- **Asked:** "go verify with a student tester". A beginner-lens agent, working from the live site with throwaway accounts and
  no source access, found five real problems that every test and my own walks had passed: honest answers refused by a
  grader card, a score label drawn white-on-white in four labs, a README the editor never shows, a Ctrl+Z that died after
  one press, and a delete warning missing a fact.
- **Missed because:** my walks used the answers I had written the fix for, in the shapes I had thought of, and checked
  counts and DOM state, never what the student SEES (a white label on a white stage passes every DOM check).
- **Rule:** before reporting a run done, hand the live site to a student-lens agent with the tasks written as goals ("copy the
  curve, not the box"), never as steps, plus throwaway accounts (a locked lab needs the teacher account). Brief it with
  no conclusions of mine. Then reproduce each finding yourself before acting: two were not (a slow site, a delete
  warning missing the count), one was the tester's own click.
- **A new grader pattern needs its honest variants written down first** (operand order, `== false`, nested ifs, a named
  helper, the first-frame verbs `collides` and `overlapping() === 1`; `overlaps()` is every frame) and rejects that
  must stay refused (every frame, `!=`). Run the new accepts against the OLD pattern and see them fail.

## 2026-12-04: a What's New entry failed an unrelated test; walk traps (no owner ask; found by the run)

- **A new What's New entry broke `test-issue-check` and stopped the deploy at 294 s.** The issue check shortlists live
  What's New entries by word overlap, and the test's "nothing close" probe ("Colours in the editor") shared "colour" and
  "editor" with the new texture entry, so the shortlist was no longer empty. `npm test` stops at the first FAIL and the
  deploy builds nothing. **Rule:** after adding or rewording a What's New entry run `test-whats-new` AND
  `test-issue-check` alone before the full deploy; a test probe must use words no feature would (cafeteria, lunch).
- **A page that adds a line (a toolbar row, a "Copied 2 shapes" message) shifts the canvas under a walk's saved
  coordinates**, so later clicks land beside their target and the failures look like app bugs. **Rule:** recompute the
  element's bounding box before every click or drag, never once at the top.
- **"Copied N shapes" style status text goes stale** when the action fails (the old message stays). A count that has
  appeared before proves nothing; assert on something that disappears (a button that only shows with a selection) or
  make the expected number unique within the walk.
- **A fresh throwaway STUDENT cannot open a lab** (the green-to-advance gate says "Lesson locked"). The grader is the
  same code for a teacher, so walk labs as the `--teacher` throwaway and say so in the report. Pattern labs answer on
  Check ("N of M passed"); build labs answer on Run ("N/M done"); read whichever header the page shows, and look for a
  card's hint text anywhere on the page, not in a fixed slice after the header.
- **A dev share walk with one student shared to the teacher, so "the other person no longer sees it" was checked on
  an account that had never been shared with**: make the recipient the account you then query.

## 2026-12-03: waiting for the deploy (no owner ask; found by the run)

- **`t3_background_wait` returned three times while `npm run deploy` was still running** (the full test suite
  alone takes about 25 minutes). Each early return looked like a finished deploy. **Rule:** the only signal is the
  deploy log's own `exit N` line (the background command appends it); wait with a foreground
  `timeout 590 bash -c 'until grep -q "^exit [0-9]" <log>; do sleep 5; done'` and repeat until it appears, then read
  `Deployment complete!` before `git push`.
- A student's `/sounds/` 404s: the page is `/sound/`. Use the Learn menu's own links in a walk, never a guessed URL.
- **A walk assertion that matches text can match the text you just typed.** `getByText('Thanks!')` found the reply
  textarea's own value before the reply posted, so the walk passed on a screenshot of an unsent reply. **Rule:** prove a
  posted thing by reading it back from the API (or a locator that excludes inputs), and look at the screenshot.
- **A dev server compiles each route on first call**, which put a 6 s stall inside a What's New clip and pushed it past
  the 15 s cap, cutting off the payoff. **Rule:** warm the routes in the recipe's `before` (fetch them), then check the
  clip's last frames on a contact sheet.
- `test-whats-new` accepts only `/library?tab=<games|pictures|sounds|fonts>` or `?collection=shared` as an action link;
  a `&collection=` extra fails it. And `cmd1 && git commit` after a test that prints FAILED still commits (the test's
  exit was swallowed by a pipe to `tail`): read the output before trusting the chain.

## 2026-12-02: "you dont need to reply anything I put"

- **Asked:** the owner said their own reports need no reply. #146 came from the owner's admin account and got a
  student-style note like the rest.
- **Missed because:** every report was treated as a student's; nobody looked at who filed it.
- **Rule:** check the reporter's role before writing a note; an `admin`/`teacher` report gets a status, no note
  (SKILL.md section 7).

## 2026-12-02: two traps (no owner ask; found by the run)

- **`TRIES_STAMP_ALLOW_OLD=1 npm run deploy` now fails before building.** `npm run deploy` runs `npm test`
  itself (`deploy-tests`), and the variable leaks into `test-stamp-tries-applied`, whose "a stamp two days old:
  refuses" case then passes the old stamp. The stamp is marked shipped, so plain `npm run deploy` is right.
  **Rule:** deploy with plain `npm run deploy` (SKILL.md section 6).
- **A push went out after a FAILED deploy.** The deploy ran in the background; the next command pushed `cs-3d`
  without reading the log's `exit` line first (it was 1: a flaky star-order check in `test-game-stars-family`,
  41/41 alone). The pushed commit was harmless, but cs-3d then held code the live site did not. **Rule:** read the
  deploy log's last line and see `Deployment complete!` and `exit 0` before `git push`; never chain the push
  after the deploy.
- **A black moSHion preview in a walk is usually the TEST SKETCH, not automation.** The builder's first walk
  showed a black preview and blamed playwright; the real cause was a sketch with `new Canvas` and no `setup()`
  (moSHion only starts from `setup()`). With a proper `setup()` it draws headed and headless-chrome alike, and the
  live walk then SAW the art drawn and caught a real gap (the owner's Run in the first second missed an editor's
  art). **Rule:** walk sketches always have `setup()`/`draw()`; prove "it draws" with a screenshot plus a pixel
  colour or `hasTexture` in the preview, and never accept "the preview never ticks here" without a plain
  `background('skyblue')` sketch as the control.

## 2026-11-16: "show me with videos where possible"

- **Asked:** the owner wanted videos of each fix before choosing how to ship.
- **Missed because:** the run had only stills. Recording the /play clip found a real bug the stills
  and pass/fail checks had passed: after Full screen (pressed before Play) no key reached the game,
  because the new frame got element focus but its window never did.
- **Rule:** record a short clip of every visible fix before asking the owner to ship, and in it USE
  the feature (press keys in a game, not just open it). Scripts: before/after side by side for engine
  changes (old and new dev servers, runner iframe on a same-origin page), a walkthrough for page changes
  with a drawn cursor dot. Record full screen with `chromium.launch({ channel: 'chromium' })`: the
  default headless shell shrinks a full-screen page in the video. No libx264 here: encode with
  `-c:v libopenh264 -b:v 3000k`. Watch a contact sheet (`fps=1/2,tile=3x3`) of each clip.

## 2026-11-16: "there is no game fullscreen in sandbox"

- **Asked:** a triage question told the owner #119 was answered by the sandbox's game-only full screen.
  The owner said it did not exist. It did, but only after Run, as a faint corner square, so for a
  student (and the owner) it was effectively missing.
- **Missed because:** the claim came from reading the code and a commit message, not from looking at
  the page the way a student first meets it (before pressing anything).
- **Rule:** before telling the owner "that already exists", open the page fresh at 1366x768, screenshot
  it before any click, and say where the thing is on that screenshot. If it needs a click first or is
  hard to see, say so, and treat "hard to find" as part of the report.

- **Trap (no ask):** the main checkout (`~/Documents/GitHub/shCode`) can be on another session's
  unmerged branch, so worktrees or child agents made "from the parent commit" start from the wrong base.
  Make per-report worktrees from `origin/cs-3d` (`git worktree add -b fix/issue-N <dir> origin/cs-3d`,
  symlink `node_modules`, copy the git-ignored generated files and `public/reshape/kernel` from
  shCode-deploy, or the dev server will not start). `origin/cs-3d` and upstream moshion `main` both
  moved during this run: rebase every branch before the integration test, not after.
- **Trap (no ask):** engine changes go to upstream moshion first; the vendored copy must equal one
  upstream commit plus the textures line. With several engine reports, make one upstream branch per
  report plus an integration branch, and check the vendored file byte-for-byte against it.

## 2026-11-13 (evening): two more traps

- **/tmp is wiped on a reboot.** The machine rebooted mid-run and took the review page, the demo clips and
  every walk script with it. **Rule:** keep scratch work (walk scripts, clips, review pages, logs) in
  `~/.cache/claude-shcode-issues/`, never `/tmp`.
- **Another session's dev server can own your port.** `npm run dev` on a busy port fails quietly in its log,
  and the walk then tests someone else's checkout (it found old CSS that way). **Rule:** pick a free port,
  then confirm `readlink /proc/<pid>/cwd` of the listener is this repo before walking.
- **A student's note must follow later changes.** #115's note described a design the owner then replaced
  twice. **Rule:** when a fix is reworked after closing, rewrite that report's note to match what is live.

## 2026-11-13: two traps that cost a cycle (no owner ask; found by the run)

- **Deploying over a parallel push.** Another session pushed a lessons commit to `origin/cs-3d` while this
  run was testing. The run deployed from its own tree, so live briefly lacked that commit (or never had
  it), and the later `git push` was rejected.
  **Rule:** `git fetch && git status -sb` right before `npm run deploy`. If `origin/cs-3d` moved, rebase,
  run `npm test` again, and only then deploy and push. Deploy and push go together.
- **throwaway.mjs marked every cookie HttpOnly.** `shcode_owner` and `shcode_wk` are readable on purpose,
  so every throwaway page loaded as `guest` and the live site answered 409 owner-mismatch to uploads
  and saves. That looked like an app bug. Fixed in the script (it now keeps each cookie's own flag).
  **Rule:** a 409 owner-mismatch in a live walk means checking the state file's cookie flags before
  suspecting the app.
- **The two-row full-screen toolbar.** The walk found that the floating full-screen toggles covered
  toolbar buttons (Exit full screen unclickable) only on the LIVE account, whose toolbar is laid out
  differently from the dev one. The live walk is not a formality: run every click there, not only
  the screenshots.
- **`npm test` stops at the first failure.** `check-sketch-movers` reads the sibling `../reshape-cad`
  repo and fails on a clean cs-3d since reshape-cad 9093f994. When it fails, run the remaining commands
  of the `test` script yourself (split it on ` && `) so the rest is not silently skipped.

## 2026-11-08: proof recordings found four bugs the tests and the walk had passed

- **Asked:** the owner asked for screenshots and videos of the fixes. Recording them turned up four more defects
  (JS timer output lost, a same-spot insert splitting a word, name tags covering code, output not scrolling).
- **Missed because:** the walk clicked the happy path once. A recording runs it slowly and is watched afterwards,
  so it catches what a pass/fail check does not.
- **Rule:** the live walk also covers closing a tab without pressing Leave, clicking before the page has loaded,
  two people typing at the same spot, long output, and a wrapped line. Watch every proof clip before reporting.

## 2026-11-08: "what else needs to be checked?"

- **Asked:** after a deploy that passed every test, the owner asked what was still unchecked.
- **Missed because:** the run treated green scripted tests as done. Nobody had clicked the new features in a real
  browser on the live site. The browser walk then found a real bug (a collaborator's cursor drawn 1-2 characters
  off) and a layout that was unusable at 1366x768.
- **Rule:** after every deploy, walk the change on the LIVE site with throwaway accounts at 1366x768 (SKILL.md
  section 5.3) before telling the owner it is done.

## 2026-11-08: "test on my other accessible machines"

- **Asked:** the owner asked for the real-time features to be tested from their other computers.
- **Missed because:** every check ran from one laptop, so two-computer behaviour was never seen.
- **Rule:** anything multiplayer or real-time is checked between two machines (`ssh pc2`, `ssh minisforum`).
  The `~/.ssh/config` aliases carry the keys; `ssh huffpalmer-nas` with no alias is refused. The NAS has node
  through nvm only.

## 2026-11-08: "can you get screenshots or videos showing and confirming the fixes"

- **Asked:** the owner wanted proof, not a description.
- **Missed because:** the report said "verified in the browser" with no evidence attached.
- **Rule:** leave screenshots for every visible fix and a short side-by-side video for anything two people do
  together, and show the key ones in the report (SKILL.md sections 5.5 and 8).

## 2026-11-08: a regression blamed on the wrong change

- **Asked:** the owner was told a timer bug was new; it had existed all along.
- **Missed because:** the browser tester's guess ("the Stop fix broke it") was repeated without reading the code.
- **Rule:** before calling something a regression, find the line that causes it and check whether that line
  changed (`git log -L`, `git show <old>:<file>`). Say "pre-existing" when it is.

## Traps that cost a cycle (not owner asks, but keep them)

- `pkill -f server.js` matches its own shell and kills the command (exit 144). Stop the dev server by its port's
  pid, node processes only.
- `npm test` takes over 10 minutes: background it with a long timeout, or it is killed half-way.
- This laptop sometimes cannot reach shcode.pages.dev over IPv6 for a few seconds ("could not resolve"). It is the
  laptop, not the site: retry, or check with `curl -4` or from the NAS.
- jsfxr sound presets are random: regenerating sounds overwrites the committed ones unless `--force` is meant.
- A carried lesson starter that contains the previous lesson's solution trips `check-solution-leak` at deploy
  even when `npm test` passed: run `generate-lesson-starters` first.
- A docs example that is only comments fails `test-moshion` (the loop never starts): examples must run.
