---
name: od-design-audit
description: |
  Designer's-eye audit of an HTML prototype in the student's project folder: grades 10 categories (hierarchy, typography, color, spacing, interaction states, responsive, motion, content, AI slop, performance) A–F, gives an overall Design Score and AI Slop Score, lists findings with concrete fixes and quick wins, and fixes them on request. Use for "audit my design", "design QA", "what's wrong with my page", "is this good enough to present".
---

# Design Audit

Reviews a prototype the way a senior product designer would, then
optionally fixes what it finds. The checklist, grading, hard rules and
critique format come from gstack's `design-review` skill
(github.com/garrytan/gstack, MIT; see the licence in
`/home/user/od/licenses/gstack-LICENSE`), adapted here to work by reading
the HTML/CSS source in the terminal instead of driving a browser.

This skill does not do screenshots, browser automation, git commits or
regression baselines. For a shorter, presentation-style review with a
radar chart, use `od-critique` instead.

## When to Use

- "Audit / review / QA my landing page (dashboard, deck, …)"
- "What's wrong with this design?", "Is this ready to present?"
- "Fix the design issues" after an audit
- Before a student submits or presents a prototype

## Prerequisites

The prototype exists under `/home/user/projects/<slug>/` (usually
`index.html`). The kit references live in `/home/user/od/references/gstack/`:

| File | Use |
|---|---|
| `design-hard-rules.md` | page classifier (Persuade / Operate / Read / Experience), hard rejections, litmus checks, rules per page type |
| `design-audit-checklist.md` | the 10 categories, ~80 items, and the AI-slop lists |
| `motion-table.md` | numbers for category 7 (motion) |
| `scoring.md` | how grades and the two headline scores are computed |
| `critique-format.md` | how to phrase findings |

## How to Run

Read the five reference files (they total about 21 KB; read them in full,
once per chat), read the prototype, audit, report, then fix only if asked.

## Quick Reference

- Impact levels: **high** (hurts the user or the goal), **medium**
  (noticeable, looks careless), **polish** (noted, not graded).
- Grade: each category starts at A; each high finding −1 letter, each
  medium −½; polish does not change the grade.
- Weights: hierarchy, typography, spacing 15% each; color, interaction
  states, responsive, content 10% each; AI slop, motion, performance 5% each.

## Procedure

1. **Locate the work.** Ask which project if it isn't clear
   (`run_command`: `ls ~/projects`). Read `index.html` (and linked CSS/JS in the
   folder) with `read_file`. If a `brief.md`, `brand-spec.md` or chosen
   design system exists, read it: findings are judged against the brand's
   tokens (`/home/user/od/design-systems/<brand>/DESIGN.md`), not against
   your taste.
2. **Classify the page** with `design-hard-rules.md` (Persuade, Operate,
   Read, Experience, or Hybrid per section) and say the mode in one line.
   Run the hard rejection criteria and the seven litmus checks (YES/NO).
3. **Walk the checklist** in `design-audit-checklist.md`, category by
   category. You are reading source, not a rendered page:
   - Items that say "check via `pg.evaluate(...)`" or need measurement
     (LCP, CLS, rendered contrast): infer from the CSS (for example
     `text-wrap`, `prefers-reduced-motion` rules, colour pairs from the
     tokens) and mark them *"from source"*. Never claim you measured them.
   - Items that only apply to a live product (URL state, real loading,
     auth) don't apply to a static prototype unless it simulates them;
     mark them *n/a*.
   - "Detector rules" `[ids]` are names for patterns; check them by
     reading, you are the detector.
   - Grade category 7 against `motion-table.md`.
   - Contrast: compute it for the main text/background pairs from the
     token values (WCAG formula); name the pair and the ratio.
4. **Ask the student to look** at the page in the file sidebar (narrow)
   and, if they want a wide or phone-size check, offer a preview server
   (see `od-design-studio`, step 7); include anything they report.
5. **Score** with `scoring.md`: grade per category, Design Score (A–F) and
   AI Slop Score (A–F, plus a one-line verdict).
6. **Report.** Write `/home/user/projects/<slug>/design-audit.md`:
   - Header: page, mode, Design Score, AI Slop Score, date, and the
     evidence label **`[S: design audit]`** (it is an AI review; see
     `/home/user/od/LABELS.md`). Leave a column for the team's own verdict
     on each finding (agree / disagree, by whom), which turns into
     `[I: <name>]` evidence.
   - Litmus checks (YES/NO) and any hard rejection that applies.
   - Category table: grade and one-line reason.
   - Findings, 5–10, most important first. Each one has impact, category,
     the exact element (selector, section or line), what's wrong in the
     `critique-format.md` phrasing ("I notice… / I wonder… / What if…"),
     and the fix as "change X to Y because Z".
   - **Quick wins:** the 3–5 highest-impact fixes that take under 30 minutes.
   - What already works (2–3 points, so the student knows what to keep).
   In chat, give the two scores, the top three findings and the quick
   wins, and link the file.
7. **Fix (only when asked).** Save the current file as
   `<name>-v1.html` first (next free number), so the pre-audit version
   stays. Never touch `wireframe.html` or other files you aren't fixing.
   Fix one finding at a time with `replace_file_content`, inside the
   brand's tokens; re-read the changed region; tick the finding off in
   `design-audit.md` with a one-line "fixed: …". Stop after the quick wins
   and high findings, then ask before continuing.
8. **Re-grade** the categories you touched and update the scores in the
   report.

## Pitfalls

- **Keep the project's history.** Never delete, rename or overwrite a
  file you didn't create in this step, and never `rm` or `mv` in project
  folders unless the student explicitly asks. The audit reads the
  prototype; it only changes it in step 7, after saving a `-v1` copy.
- **Taste is not a finding.** Every finding names a rule from the
  references or the brand's DESIGN.md, and a concrete fix.
- **Brand wins.** If the chosen design system prescribes something the
  checklist flags (for example a typeface on the overused list), it's not a
  finding; at most note it as a deliberate brand choice.
- **Depth over breadth.** Five well-argued findings beat twenty vague ones.
- **Prototype context.** Students build demos: placeholder data tagged
  `[example]` is fine; invented claims presented as fact are a
  content finding.
- **gstack leftovers** in the references (`$GSTACK_STATE_ROOT`, Aside,
  `$B`, Codex outside voices, regression baselines) are not available here;
  ignore them.

## Verification

`run_command`: `test -s ~/projects/<slug>/design-audit.md && grep -c 'Design Score' ~/projects/<slug>/design-audit.md`
prints at least 1.
