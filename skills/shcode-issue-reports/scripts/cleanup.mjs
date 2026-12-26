#!/usr/bin/env node
// Remove the worktrees and branches that are DONE: merged into the default branch (or whose pull request was
// merged, which a squash merge leaves looking unmerged to git). Dry run unless --apply.
//
//   node cleanup.mjs                 report what would go and what stays, and why
//   node cleanup.mjs --apply         do it
//   node cleanup.mjs --repo <dir>    another checkout (default: shCode and its sibling moshion)
//
// What it will NEVER touch: the main checkout, a worktree with uncommitted changes, a branch with commits that are in
// no merged PR and not on the default branch, the default branch itself, or a branch it cannot prove is finished.
// "Kept" lines say why, so a pending piece of work is visible rather than silently skipped.

import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
const APPLY = args.includes('--apply');
const repoArg = args.indexOf('--repo') >= 0 ? args[args.indexOf('--repo') + 1] : null;
const GH = join(homedir(), 'Documents/GitHub');
const REPOS = repoArg ? [resolve(repoArg)] : [join(GH, 'shCode'), join(GH, 'moshion')].filter(existsSync);

const run = (cwd, cmd, a, o = {}) => execFileSync(cmd, a, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 60000, ...o }).trim();
const git = (cwd, ...a) => run(cwd, 'git', a);
const tryGit = (cwd, ...a) => { try { return git(cwd, ...a); } catch { return null; } };

function defaultBranch(cwd) {
  const head = tryGit(cwd, 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD');
  if (head) return head.replace(/^origin\//, '');
  for (const b of ['cs-3d', 'main']) if (tryGit(cwd, 'rev-parse', '--verify', `refs/remotes/origin/${b}`)) return b;
  return 'main';
}

/** Is this branch's work finished? { done, why } */
function finished(cwd, branch, base) {
  // A branch sitting exactly on the base has no work of its own, and that looks the same whether it was just created (work about to
  // start: a worktree made for a report that is still in progress) or was fast-forward merged. Keep it: removing is the unsafe guess.
  if (tryGit(cwd, 'rev-parse', branch) === tryGit(cwd, 'rev-parse', `origin/${base}`)) return { done: false, why: `on origin/${base} with no commits of its own (just created, or fast-forwarded)` };
  if (tryGit(cwd, 'merge-base', '--is-ancestor', branch, `origin/${base}`) !== null) return { done: true, why: `in origin/${base}` };
  try {
    const prs = JSON.parse(run(cwd, 'gh', ['pr', 'list', '--head', branch, '--state', 'merged', '--json', 'number,mergedAt', '--limit', '5']));
    if (prs.length) {
      // A merged PR only counts when nothing was committed to the branch after it merged.
      const mergedAt = Math.max(...prs.map((p) => Date.parse(p.mergedAt)));
      const last = Date.parse(git(cwd, 'log', '-1', '--format=%cI', branch));
      if (last <= mergedAt + 60000) return { done: true, why: `PR #${prs[0].number} was merged` };
      return { done: false, why: `PR #${prs[0].number} merged, but the branch has commits after it` };
    }
  } catch { /* no gh, or offline: not provable */ }
  const ahead = tryGit(cwd, 'rev-list', '--count', `origin/${base}..${branch}`);
  return { done: false, why: `${ahead ?? '?'} commit(s) not in origin/${base} and no merged PR` };
}

function worktrees(cwd) {
  const out = git(cwd, 'worktree', 'list', '--porcelain');
  return out.split('\n\n').map((b) => Object.fromEntries(b.split('\n').map((l) => { const i = l.indexOf(' '); return i < 0 ? [l, true] : [l.slice(0, i), l.slice(i + 1)]; })))
    .filter((w) => w.worktree);
}

let removed = 0, kept = 0;
for (const repo of REPOS) {
  console.log(`\n== ${repo}`);
  try { git(repo, 'fetch', '--prune', '--quiet', 'origin'); } catch (e) { console.log('  (could not fetch: judging from what is already here)'); }
  const base = defaultBranch(repo);
  const wts = worktrees(repo);
  const main = wts[0].worktree;
  const inWorktree = new Set();

  for (const w of wts.slice(1)) {
    const branch = (w.branch || '').replace('refs/heads/', '');
    if (branch) inWorktree.add(branch);
    const name = `${w.worktree}${branch ? `  [${branch}]` : '  [detached]'}`;
    if (!branch) { console.log(`  keep    ${name}: detached HEAD`); kept++; continue; }
    if (branch === base) { console.log(`  keep    ${name}: the default branch`); kept++; continue; }
    const dirty = tryGit(w.worktree, 'status', '--porcelain');
    if (dirty === null) { console.log(`  keep    ${name}: cannot read its state`); kept++; continue; }
    if (dirty) { console.log(`  keep    ${name}: uncommitted changes (${dirty.split('\n').length} file(s))`); kept++; continue; }
    const f = finished(repo, branch, base);
    if (!f.done) { console.log(`  keep    ${name}: ${f.why}`); kept++; continue; }
    console.log(`  ${APPLY ? 'remove ' : 'would remove'} ${name}: ${f.why}`);
    if (APPLY) {
      // Clean per `git status`; what is left is ignored files (node_modules symlink, generated files, copied wasm).
      git(main, 'worktree', 'remove', '--force', w.worktree);
      git(main, 'branch', '-D', branch);
      if (tryGit(main, 'ls-remote', '--exit-code', '--heads', 'origin', branch) !== null) tryGit(main, 'push', 'origin', '--delete', branch);
    }
    removed++;
  }

  // Local branches with no worktree: the same proof, and only ones this workflow makes.
  const branches = git(repo, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').split('\n').filter(Boolean);
  for (const b of branches) {
    if (b === base || inWorktree.has(b) || !/^(fix|ship|feat|integ|issue|report)[/-]/.test(b)) continue;
    if (tryGit(repo, 'symbolic-ref', '--short', 'HEAD') === b) continue;
    const f = finished(repo, b, base);
    if (!f.done) { console.log(`  keep    branch ${b}: ${f.why}`); kept++; continue; }
    console.log(`  ${APPLY ? 'delete ' : 'would delete'} branch ${b}: ${f.why}`);
    if (APPLY) {
      git(repo, 'branch', '-D', b);
      if (tryGit(repo, 'ls-remote', '--exit-code', '--heads', 'origin', b) !== null) tryGit(repo, 'push', 'origin', '--delete', b);
    }
    removed++;
  }
  if (APPLY) tryGit(repo, 'worktree', 'prune');
}
console.log(`\n${APPLY ? 'removed' : 'would remove'} ${removed}, keeping ${kept}.${APPLY || !removed ? '' : '  Run again with --apply to do it.'}`);
