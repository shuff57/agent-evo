---
name: ux-council-c-familiar
description: Phase C of the UX council - familiar patterns and forgiving input (Jakob, Postel). Grades and fixes whether the app behaves like the apps people already use (shortcuts, drag and drop, icons, names) and whether it accepts messy input (pasted text, wrong file types, half-finished entries) and offers a way forward, with a model panel the owner picks. Keeps Phase A and B locks and locks what the owner approves. Use for "run phase C", "ux council familiar phase", "make input forgiving", "handle what people paste", or as the third phase of a ux-council run.
---

# UX council, Phase C: familiar patterns and forgiving input

Part of `ux-council`. The panel, ledger, capture, rounds, approval and scorecard are in
`~/.claude/skills/ux-council/SKILL.md`; read it and follow its Steps 1 to 5. This file adds what is
specific to Phase C. Run on its own, this phase still asks the owner who sits on the panel and still
ends with the scorecard for all four phases.

**Before you start.** The ledger must have Phase A and Phase B locked sections. If one is missing, ask
the owner whether to run it first or go on without it, and note the answer. Every earlier lock stays.
New messages, drop cues and fallbacks must fit the layout Phase A locked and must not add choices
Phase B cut: a forgiving path is shown only when it is needed.

## Laws and checks

Copy this section into the critic prompt's `{PHASES}`.

**Phase C, familiar patterns and forgiving input**

- **Jakob.** People spend most of their time in other apps and expect this one to work the same way.
  Check: standard keys work (Ctrl/Cmd+Enter to send from a text box, Enter to submit a one-line field,
  Ctrl/Cmd+N for new, Esc to dismiss); files can be dropped wherever files are wanted, with a visible
  drop cue; standard icons for standard things (a gear for settings, a person for the account, a key
  for a login); things are called by the names users know from the platform they use, with the app's
  own name shown where the two differ; familiar controls (a dropdown for a count, square checkboxes).
- **Postel.** Accept what people give and make sense of it. Check: pasted text is cleaned (labels,
  quotes, line breaks, wrappers such as code fences); input of the wrong kind (a link, half of
  something, a file type the app cannot read) gets its own specific way forward, not a generic error;
  a rejected value is put back for editing rather than lost; the order of entry does not matter; any
  warning names the problem and the fix in plain words.

## Scenes

Keep every earlier scene. Add, with ids `C01`, `C02`, ..., each captured right after the action with a
one-line action note for the panel:

- each paste box after pasting: clean input, input with labels or quotes, a web link, half of a
  two-part entry, a block copied from a chat with code fences;
- each file input after dropping: a supported file, each unsupported type users are likely to try
  (for example a phone photo format, an old document format, a spreadsheet), and the drop cue
  mid-drag;
- each credential field after a wrong value (a key for a different service, a value with spaces);
- the screen after each standard shortcut.

Seed the inputs from a script or the app's QA hook so each round gets the same input.

## Fixes that usually pay

From the D.A.D council (about 6.6 to 8.7). These are examples to test against, not rules:

- Clean pasted keys of labels, quotes, line breaks and full stops; warn when a key's shape belongs to
  another service; try a saved key at once.
- Put a rejected key back in its field, masked, with Show.
- Read what was pasted: words start the task, a link says what to copy instead and offers to open it,
  half an entry asks for the other half in either order, code fences are dropped.
- Recognise code by its shape, so prices and maths in plain text stay text.
- Ctrl/Cmd+Enter sends from every multi-line box; Enter saves a one-line field; Ctrl/Cmd+N saves the
  current work, then starts new; Esc clears a hint.
- Accept drops on every screen that takes files, with a full-window "Drop to add" cue and "or drop
  files on this window" beside the file buttons; give each unreadable type its own fix.
- Name things as the platform users know does, and show the platform's name where it differs.

## Usually locked after Phase C

The cleaning rules for each input, the specific message and way forward for each wrong kind of input,
the shortcut list, the screens that accept drops and the drop cue, and the names and icons. Each with
its protected property, for example `[Postel: a rejected key is never lost]`,
`[Jakob: Ctrl/Cmd+Enter sends everywhere]`.

## Watch for

- Much of this phase is behaviour a still image cannot show. Every such scene needs its action note,
  and the panel must score `null` rather than guess when a law cannot be seen.
- Forgiving parsing can misfire. Add tests for each input rule (both what it accepts and what it must
  leave alone) before capturing.
- Do not add a visible hint for every edge case; show it only when that input happens.
