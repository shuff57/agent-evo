---
name: ux-council-b-decisions
description: Phase B of the UX council - decisions and memory (Cognitive Load, Hick, Miller, Serial Position, Tesler). Grades and fixes how many choices a screen asks for, what the user must remember, what order things come in and how much setup the app carries for them, with a model panel the owner picks. Keeps Phase A's locked layout and locks what the owner approves for later phases. Use for "run phase B", "ux council decisions phase", "too many choices", "cut the cognitive load", or as the second phase of a ux-council run.
---

# UX council, Phase B: decisions and memory

Part of `ux-council`. The panel, ledger, capture, rounds, approval and scorecard are in
`~/.claude/skills/ux-council/SKILL.md`; read it and follow its Steps 1 to 5. This file adds what is
specific to Phase B. Run on its own, this phase still asks the owner who sits on the panel and still
ends with the scorecard for all four phases.

**Before you start.** The ledger must have a Phase A locked section. If it does not, ask the owner
whether to run Phase A first or go on without it, and note the answer in the ledger. Every Phase A
lock stays. Cutting choices often tempts you to move things; a moved item must keep the property in
its brackets.

## Laws and checks

Copy this section into the critic prompt's `{PHASES}`.

**Phase B, decisions and memory**

- **Cognitive Load.** Every extra thing to read or understand costs effort. Check: one job per screen;
  no internal names, IDs, codes or model names in the main UI; expert settings sit behind one
  advanced switch; any text the user must read is short and plain.
- **Hick.** More choices make a slower decision. Check: the common choices come first (about five to
  eight) and the rest sit under "More ..."; a sensible default lets the user skip a choice ("Let the
  app choose"); a field that depends on another appears only once that one is set.
- **Miller.** People hold only a few things in mind. Check: long lists are chunked into labelled groups;
  the user never has to remember something from an earlier screen, because it is shown again where it
  is needed; a settings page has about six sections or fewer.
- **Serial Position.** The first and last items are remembered best. Check: the main jobs come first in
  the navigation and settings and help come last; in a row of actions the main one comes first; the
  most common choice is first in a list.
- **Tesler.** Some complexity cannot be removed, only moved, and the app should carry it rather than
  the user. Check: the app picks a working default on first open; setup that blocks the main task is
  fixed in place where the user meets it, not by sending them to Settings; a blocked action says why
  in one line and offers the fix.

## Scenes

Keep every Phase A scene. Add, with ids `B01`, `B02`, ...:

- each choice point in the main task, with its list open;
- the navigation, and each settings section;
- the app on first open with nothing set up, and with setup missing for the main task;
- a blocked action, showing its reason.

## Fixes that usually pay

From the D.A.D council (6.3 to about 8.5). These are examples to test against, not rules:

- One plain-word list for a choice (such as which AI writes), used everywhere it appears, with no model
  IDs; the technical options sit under "Other ... (for IT)".
- The app picks a working option on first open, in a fixed order of preference.
- When the chosen option isn't ready, the card says why ("needs a key", "needs you to sign in") and
  fixes it in place, with the other options folded under "Use a different ... instead".
- The common answer types first and the rest under "More answer types"; codes and comparison tables
  shown only in advanced mode.
- Approve in one press once the user has seen the preview; three change buttons plus the main redo on
  one row, the rest under "More changes".
- Publish first; preview as a link; the manual fallback closed.
- Settings ordered by what people come for, with the most common section open.

## Usually locked after Phase B

Navigation order, the plain-word choice list and where it is used, the first-open default and its
order, fix-in-place setup, common-first lists with their "More" folds, the advanced switch, and the
settings order. Each with its protected property, for example `[serial position: main jobs first]`,
`[Tesler: the app carries the setup]`.

## Watch for

- A panel member may ask to remove a quiet link or option the owner wants kept. Put the owner's
  answer under Choices already decided so it is not raised every round.
- A default that guesses wrong costs more than a choice. Check that each default is right for most
  users before locking it.
- "Ready" should mean the option actually works, not only that a key is present. If you cannot check
  that, put it under Still open.
