---
name: pages-footprint
description: Shrink and guard what a git-connected Cloudflare Pages site clones and deploys. Measure the clone and deploy footprint, move heavy media (audio, video, PDFs, screenshots) out of git into R2 with a committed hash manifest and a pull command, upload byte-identical files once, serve both through middleware at the old URLs (with seeking and redirect fall-through), and add guard tests so nothing grows back, including an R2 storage budget. Use when Pages builds are slow or time out in clone_repo, a deploy nears the 20,000-file cap, the repo is huge from generated media, or the user asks to reduce the Cloudflare/Pages footprint, move media to R2, or dedupe a static deploy.
---

# Pages footprint: measure, move media to R2, dedupe, guard

Built from a real migration (bookSHelf, Dec 2026). The deploy dropped from 20,429 files (the build failed) to
6,977. The shallow clone dropped from 9.47 GB to 1.91 GB. The clone step dropped from 6 to 36 minutes (three
timeouts) to about 65 seconds. R2 held 6.9 GB, under its 10 GB free tier. Readers saw no URL change.

## Facts to start from

- **Pages clones only the commit it builds (depth 1).** Build time is driven by the unique bytes at that commit,
  not by history. Shrinking HEAD helps at once, and a history rewrite is not needed for builds.
- **Pages Free caps a deployment at 20,000 files.** It caps a single file at 25 MiB. A build is killed after
  ~36 minutes, and the clone counts towards that.
- **R2:** 10 GB-month of storage free, no egress fees, and Class B reads free up to 10 million a month.
  `wrangler r2 object put/get` needs `--remote`; without it, it writes to local storage and still says success.
  It refuses objects over 300 MiB.
- **Middleware** with no `_routes.json` already runs on every request, so serving from it adds no invocations.

## Procedure

Do the steps in order, one media group per branch, with a Preview check and the user's approval before each
production merge. Ask before anything destructive or outward-facing.

1. **Measure.** Run `python3 scripts/measure_footprint.py --deploy-dir <dir>` (read-only). It shows unique bytes
   by folder and type, the deploy file count, and the byte-identical copies. Tell the user what's needed to run
   the site, what's needed to build it, and what's only a record. Recommend moving, not purging. Media served
   on pages goes in R2 under its URL path; records (review screenshots, raw renders) go in R2 as archives.
   - Don't move files the author kept on purpose. Check commit messages before calling anything an "orphan".
   - Don't offer a third-party host such as YouTube for page media unless asked. School filters block it, it
     brings ads and tracking, it breaks light/dark pairs and print exports, and it means re-uploading on every
     render. R2 is free at this size.
2. **Configure.** Write `r2-media.json` (see `references/config.md`), create the bucket, and bind it to Pages
   for **Production and Preview**.
3. **Upload and record.** Run `python3 scripts/r2_media.py push` on the machine with the wrangler login.
   An archived file whose bytes R2 already holds (a working copy of a published file, a duplicate render) is not
   uploaded again: its record gets `"same_as": "<key>"`, pointing at a served key when there is one, so pulling
   it needs no login. Served files always get their own object.
4. **Prove R2 is complete before git lets go.** For served files, download every one from the live site and hash
   it against the manifest. For archives, fetch each one back with wrangler. Zero mismatches, or stop. Restore at
   least one unit with `pull` and compare it byte for byte with `git show HEAD:<path>`.
5. **Serve.** Add `serveMedia` + `serveDuplicate` + `withRange` from `references/middleware.md`, with their node
   tests. Each test must fail on the old middleware.
6. **Build step.** Use the Pages build command, e.g. `sh scripts/pages_strip.sh`. It deletes any served media
   still on disk, then runs `python3 scripts/pages_dedupe.py --deploy-dir <dir> --skip <paths Functions read via
   env.ASSETS>`, then fails clearly if more than 19,500 files remain or any file is over 25 MiB.
7. **Find every test that reads the moved files.** Remove the files in a clean checkout, run the whole suite, and
   diff the failures against a run with the files present. Fix each one from manifests, not by skipping it
   (`references/guard-tests.md`):
   - tests that measured bytes become a recorded-facts JSON tied to the sha256;
   - "is it built" checks read the manifest too, or an automated pipeline will re-render everything;
   - tests that resolve references accept manifest keys.
8. **Untrack.** Run `git rm --cached` on the files and add the `.gitignore` lines in the same commit. Add the
   guard tests: media stays out of git, every reference is in R2, files on disk match R2, the storage budget,
   and the deploy count after the strip and dedupe. Document in the repo's CLAUDE.md where the media lives and
   the push and pull commands.
9. **Publish from a FRESH worktree** with no media on disk. Leftover untracked copies make tests pass locally that
   fail everywhere else. A live 404 shipped that way once: renamed deck PDFs whose redirect the middleware
   pre-empted.
10. **Verify live.** Check the production deployment's stages: `wrangler pages deployment list`, or the API
    `/accounts/<id>/pages/projects/<p>/deployments/<id>/history/logs`. Then check against the custom domain:
    sample bytes match the manifest, Range returns 206 with `Content-Range`, a page with the media loads in a real
    browser with no response at or above 400, video plays, and old redirected URLs still 301.

## When things go wrong

- **Build failed in `clone_repo`** after ~36 min with "exceeded the time limit": a GitHub-to-Cloudflare
  transfer stall, not your code. Read the log, then **retry the deployment**
  (`POST …/deployments/<id>/retry`). Don't revert. Shrinking HEAD makes it rare.
- **Push to production rejected because the branch moved** while the suite ran: rebase and push again. If the
  only conflict is two appended `.gitignore` blocks, keep both.
- **A worktree's test run fails on missing `node_modules` or a browser build:** symlink `node_modules` from the
  main clone. Install a missing browser with the version-specific package's own CLI
  (`node node_modules/playwright-chromium/cli.js install chromium-headless-shell`). Tell the user before any
  install.
- **After merge, every machine's next `git pull` deletes the local copies.** Say so before merging. Each
  machine then runs `pull <prefix>` for what it needs. Don't pull in someone's checkout that has uncommitted
  work without showing them the diff first.
- **Other sessions' branches** that still add the moved files will fail the guard. That's intended. They
  `push`, then `git rm --cached`.
- **Moving a live authoring area** (sources a pipeline renders into, whose output gets published): most files
  there are byte-identical to the published copies, so list them as `archived` and let `push` point them at the
  served keys with `same_as`. In bookSHelf, 6,473 sandbox narration files cost 86 new uploads. Warn the user
  that in-flight work must push and pull, and make the copy-to-publish step stop with the `pull` command when
  recorded files are missing, so nothing publishes a half-pulled folder.
- **Re-rendering a file that `same_as` records point at:** `push` copies the old bytes to one of those records
  before overwriting, and points the rest at that copy. `forget` refuses a key others point at.

## Files

- `scripts/measure_footprint.py`: read-only measurement (step 1).
- `scripts/r2_media.py`: `list | check | push | pull | verify | forget | usage | gitignore`, driven by `r2-media.json`.
  `check` also fails on a `same_as` whose target is missing or holds different bytes; `usage` counts each object once.
- `scripts/pages_dedupe.py`: the build-time dedupe, with `--list` for pre-push counting.
- `references/middleware.md`: the Pages Functions code and the incident table behind each rule.
- `references/guard-tests.md`: pytest templates, plus how to find tests that read the moved bytes.
- `references/config.md`: the config fields and the build-step notes.
