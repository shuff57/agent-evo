# <App> Laws-of-UX council: what each phase settled (read before changing the UI)

Repo: `<path>`. Phases run in order A, B, C, D. Each phase's commit is listed in its section.

**Rule for every later phase:** each locked item below was scored and kept on purpose. Do not undo,
move back or re-expand any of them unless the owner says so. If a fix has to touch one, keep the
property it protects; that property is in square brackets after each item. At the end of every
phase, re-capture every earlier phase's scenes and check them for regressions.

## Panel

| Run | Members (provider:model @effort) |
|---|---|
| <date> | <member>, <member> |

## Scorecard

| Run | Phase | Laws | Start | <member> | <member> | Mean | Commit |
|---|---|---|---|---|---|---|---|
| <date> | A, perception and layout | Aesthetic-Usability, Proximity, Von Restorff, Fitts | | | | | |
| <date> | B, decisions and memory | Cognitive Load, Hick, Miller, Serial Position, Tesler | | | | | |
| <date> | C, familiar patterns and forgiving input | Jakob, Postel | | | | | |
| <date> | D, time, progress and the end | Doherty, Goal-Gradient, Zeigarnik, Peak-End | | | | | |

## Phase A: locked (`<commit>`)

- **<Screen or control>.** <What it is now, concretely.> [<property it protects>]

## Phase B: locked (`<commit>`)

## Phase C: locked (`<commit>`)

## Phase D: locked (`<commit>`)

## Choices already decided (don't reopen as new findings)

- **<Suggestion>.** <Who wanted it.> <Why not.>

## Still open (carry forward)

- **<Item> (size S/M/L).** <What and where.>

## Scenes

| Id | Phase | Screen and state | How to reach it |
|---|---|---|---|
| A01 | A | <screen, state> | <clicks, seeded data, script> |

## Builder notes

- **Build and test:** <commands>
- **Capture:** <tool, window size, seeded data, script hook>
- **Approved captures:** <folder per phase>
