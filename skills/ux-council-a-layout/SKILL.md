---
name: ux-council-a-layout
description: Phase A of the UX council - perception and layout (Aesthetic-Usability, Proximity, Von Restorff, Fitts). Grades and fixes how screens are laid out - where the main action sits, what is grouped, what stands out, how easy targets are to hit - with a model panel the owner picks, then locks what the owner approves for later phases. Use for "run phase A", "ux council layout phase", "grade the layout by the laws of UX", or as the first phase of a ux-council run.
---

# UX council, Phase A: perception and layout

Part of `ux-council`. The panel, ledger, capture, rounds, approval and scorecard are in
`~/.claude/skills/ux-council/SKILL.md`; read it and follow its Steps 1 to 5. This file adds what is
specific to Phase A. Run on its own, this phase still asks the owner who sits on the panel and still
ends with the scorecard for all four phases.

**Before you start.** Phase A is first, so nothing has to be locked before it. If the ledger already
has a Phase A section, this is a re-run: grade against it and keep its locks unless the owner says
otherwise.

## Laws and checks

Copy this section into the critic prompt's `{PHASES}`.

**Phase A, perception and layout**

- **Aesthetic-Usability.** A tidy, consistent look makes people more patient with small problems.
  Check: one alignment edge per column, shared across columns; even spacing rhythm; no clipping,
  overlap or unequal sibling widths; inputs look like inputs (a fill and border that read as
  editable, with control borders at 3:1 contrast or better); a disabled look used only for disabled
  controls; the same header layout on every screen.
- **Proximity.** Things that belong together sit together, and groups are clearly apart. Check: each
  label touches its field; fields that are filled in together sit side by side; the main button sits
  right under what it acts on; options that modify a field fold next to it; the space between groups
  is plainly bigger than the space inside a group.
- **Von Restorff.** The one thing that looks different is the one that gets noticed. Check: exactly one
  filled (primary) button per screen state; everything else is secondary or a link; one accent colour
  for the main action and a separate one for warnings and errors; no floating extras competing with
  the primary.
- **Fitts.** A target is quicker to hit when it is big and close. Check: the main action is large and
  sits where the eye and pointer already are after the last step; click targets at least about 32 px
  tall on desktop (44 on touch); frequent actions are not far corners; destructive actions are not
  beside the primary; scroll cues and "more" toggles are themselves clickable.

## Scenes

Capture at the app's normal window size, plus one narrow width:

- every main screen empty (first run) and filled (seeded data);
- the main task step by step, one scene per step;
- any first-run notice or onboarding;
- a screen that scrolls, at the top and scrolled.

Give each scene an id `A01`, `A02`, ... and add it to the ledger.

## Fixes that usually pay

From the D.A.D council (6.0 to 8.6). These are examples to test against, not rules:

- Reorder a form so it reads description, then the fields that go together side by side, then the
  main button with its one helper beside it, then a closed "More options" that shows how many options
  are set.
- Move a status or info card to a side column so the form comes first.
- One primary button per state; demote the rest to secondary buttons or links.
- Make "New" a separate command at the end of a progress row, not an extra step.
- Give every column the same right edge; show scrollbars on hover with a clickable "More below" cue.
- Use the card fill for text fields and keep the disabled fill for disabled controls only.
- Put a floating "Report" or help pill into the navigation instead.
- Hide counts that are zero and action buttons that have nothing to act on yet.

## Usually locked after Phase A

The order of the main form, the one-primary-per-state rule with its list of primaries, column edges
and scroll cues, input styling, where navigation extras live, and the header layout. Each with its
protected property, for example `[primary action under the eye]`, `[Von Restorff: one filled button]`,
`[inputs look like inputs]`.

## Watch for

- The panel may score a screen's looks rather than its layout. Keep gaps to the four laws; send
  colour taste and polish to Still open, or to `ui-hill-climb`.
- A layout change is a direction change when it moves navigation or the main flow. Ask the owner
  before making it.
