#!/usr/bin/env node
// First-pass triage of the OPEN student issue reports: which can Claude simply fix, which need the owner.
//
//   node triage.mjs            print the verdicts (reads production D1, a few seconds)
//   node triage.mjs --json     the same as JSON
//   node triage.mjs --hook     for the SessionStart hook: prints from a cache at once and refreshes it in the
//                              background, only inside a shCode checkout or worktree, never fails or blocks.
//
// Verdicts (a FIRST PASS from the report's own words; read `issues.mjs show <id>` and reproduce before acting):
//   FIX-NOW     a bug or quirk with enough to go on: reproduce it, fix the cause, verify, PR.
//   REVIEW      the owner decides: an enhancement (an improvement or new feature), a bug report that is really a wish,
//               or anything that touches grades, due dates, what a student sees as their score, or accounts.
//   NEEDS-INFO  too little to act on (a few words, no page, no code): ask the student one specific question.
//
// Kinds in the app: bug, quirk, enhancement. The rules are in classify() so they can be argued with in one place.

import { execFileSync, spawn } from 'node:child_process';
import { mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const HOOK = args.includes('--hook');
const JSON_OUT = args.includes('--json');
const REPO = process.env.SHCODE_REPO || join(homedir(), 'Documents/GitHub/shCode');
const CACHE_DIR = join(homedir(), '.cache/claude-shcode-issues');
const CACHE = join(CACHE_DIR, 'triage-cache.json');
const FRESH_MS = 20 * 60 * 1000;

// ---------------------------------------------------------------- the rules
const WISH = /\b(add|make|can you|could you|could we|please add|should (be|have)|it would be (cool|nice|good)|wish|want (a|an|to)|idea|suggest|new (feature|tool|mode|button)|more (leader|board|option|shape|color|colour))\b/i;
const MONEY = /\b(grade|grades|gradebook|score|scores|points|due date|late|missing|submit(ted)?|attempt|tries|cheat|caSH|coins?)\b/i;
const BROKEN = /\b(error|broken|bug|crash|freez|froze|stuck|doesn'?t work|does not work|not working|won'?t|can'?t|cannot|fail|wrong|nothing happens|blank|disappear|lost|doesn'?t (show|load|save|run)|never)\b/i;

export function classify(r) {
  const text = `${r.title || ''} ${r.message || ''}`.trim();
  const words = text.split(/\s+/).filter(Boolean).length;
  const hasContext = !!(r.lesson || r.hasCode || r.shot);
  if (r.kind === 'enhancement') return ['REVIEW', 'an improvement: the owner decides what to build'];
  if (words < 4 && !hasContext) return ['NEEDS-INFO', 'too short to act on and no code or lesson attached'];
  if (MONEY.test(text)) return ['REVIEW', 'touches grades, scores, due dates or attempts: the owner should see it first'];
  if (WISH.test(text) && !BROKEN.test(text)) return ['REVIEW', `filed as a ${r.kind} but it reads like a wish`];
  if (words < 6 && !hasContext) return ['NEEDS-INFO', 'short, and no code or lesson attached to reproduce from'];
  const why = [r.lesson && `lesson ${r.lesson}`, r.hasCode && 'their code attached', r.shot && 'screenshot', BROKEN.test(text) && 'says what broke']
    .filter(Boolean).join(', ');
  return ['FIX-NOW', `a ${r.kind} with something to reproduce from${why ? ` (${why})` : ''}`];
}

// ---------------------------------------------------------------- reading the reports
// A hook may start with a bare PATH: put the directory of the Node that is running us (where npm lives) first.
function npmEnv() {
  let dir = dirname(process.execPath);
  try { dir = dirname(realpathSync(process.execPath)); } catch { /* keep the plain one */ }
  return { ...process.env, PATH: `${dir}:${dirname(process.execPath)}:${process.env.PATH || '/usr/bin:/bin'}` };
}

function d1(sql) {
  const out = execFileSync('npm', ['run', '-s', 'd1', '--', 'execute', 'shcode-commits', '--remote', '--json', '--command', sql],
    { cwd: REPO, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 64 * 1024 * 1024, timeout: 60000, env: npmEnv() });
  return JSON.parse(out.slice(out.indexOf('['))).flatMap((r) => r.results ?? []);
}

function load() {
  const rows = d1(`SELECT id, kind, status, title, message, screenshot_id IS NOT NULL AS shot,
      json_extract(context_json,'$.lessonId') AS lesson, json_extract(context_json,'$.path') AS path,
      json_extract(context_json,'$.currentFileContent') IS NOT NULL AS hasCode,
      (SELECT COUNT(*) FROM issue_report_votes v WHERE v.report_id = r.id) AS votes
    FROM issue_reports r WHERE withdrawn_at IS NULL AND status IN ('open','in-progress') ORDER BY id`);
  return rows.map((r) => {
    const [verdict, reason] = r.status === 'open' ? classify(r) : ['IN-PROGRESS', 'already being worked on'];
    return { id: r.id, kind: r.kind, status: r.status, title: (r.title || r.message || '').replace(/\s+/g, ' ').slice(0, 80), verdict, reason, votes: r.votes };
  });
}

function summary(items, ageMin) {
  const open = items.filter((i) => i.status === 'open');
  const by = (v) => open.filter((i) => i.verdict === v);
  const lines = [];
  lines.push(`shCode student reports: ${open.length} open${items.length - open.length ? `, ${items.length - open.length} in progress` : ''}` +
    (ageMin != null ? ` (checked ${ageMin} min ago)` : '') + '.');
  for (const [v, label] of [['FIX-NOW', 'Claude can fix right away'], ['REVIEW', 'needs the owner to review'], ['NEEDS-INFO', 'needs a question to the student']]) {
    const list = by(v);
    if (!list.length) continue;
    lines.push(`${label}: ${list.map((i) => `#${i.id}`).join(', ')}`);
    for (const i of list) lines.push(`  #${i.id} [${i.kind}] ${i.title}  -- ${i.reason}${i.votes ? `  (${i.votes} vote${i.votes > 1 ? 's' : ''})` : ''}`);
  }
  if (open.length) lines.push('Verdicts are a first pass from the report text. Use the shcode-issue-reports skill: read each with `issues.mjs show <id>`, reproduce, then fix or ask the owner.');
  return lines.join('\n');
}

// ---------------------------------------------------------------- modes
function inShCode() {
  const cwd = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  return /\/shCode(-[^/]*)?(\/|$)/.test(cwd);
}

function refreshCache() {
  mkdirSync(CACHE_DIR, { recursive: true });
  const items = load();
  writeFileSync(CACHE, JSON.stringify({ at: Date.now(), items }));
  return items;
}

// Run only when executed, not when imported (classify() is imported by tests). The hook runs this through the skill's symlink, so
// compare REAL paths: argv[1] is the link, import.meta.url is the file it points at.
const executed = (() => { try { return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)); } catch { return false; } })();
if (executed) {
  try {
    if (args.includes('--refresh')) { refreshCache(); process.exit(0); }
    if (HOOK) {
      if (!inShCode()) process.exit(0);
      let cached = null;
      try { cached = JSON.parse(readFileSync(CACHE, 'utf8')); } catch { /* no cache yet */ }
      const stale = !cached || Date.now() - cached.at > FRESH_MS;
      if (stale && cached) {
        // Show what we have now; bring the cache up to date for the next session without making this one wait.
        spawn(process.execPath, [process.argv[1], '--refresh'], { detached: true, stdio: 'ignore', env: process.env }).unref();
      }
      if (!cached) cached = { at: Date.now(), items: refreshCache() }; // the very first time: ask once, wait for it
      const text = summary(cached.items, Math.round((Date.now() - cached.at) / 60000));
      if (cached.items.some((i) => i.status === 'open')) console.log(text);
      process.exit(0);
    }
    const items = load();
    console.log(JSON_OUT ? JSON.stringify(items, null, 2) : summary(items));
  } catch (e) {
    if (!HOOK) { console.error('triage failed: ' + String(e.message || e).split('\n')[0]); process.exit(1); }
    process.exit(0); // a hook never breaks a session
  }
}
