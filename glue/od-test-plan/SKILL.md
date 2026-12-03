---
name: od-test-plan
description: |
  Plan and run a small test of a prototype with real people: test goals from the concept's riskiest assumptions, 3–5 realistic tasks, a moderator script with neutral think-aloud prompts, a consent note, an observation sheet and success criteria; afterwards turn the notes into findings and next steps. Use for "user test", "usability test", "test my prototype", "interview guide for my prototype", "what did my testers say".
---

# Test Plan

Helps a student test their prototype with 3–5 real people and learn from
it. The agent prepares the material and analyses the notes; the student
runs the sessions. This skill does not recruit participants, run
interviews or invent test results.

## When to Use

- "Plan a user test for my prototype"
- "Write me a test script / interview guide"
- "What should I ask my testers?"
- "Here are my notes from the tests, what did we learn?"

## Prerequisites

- A prototype in `/home/user/projects/<slug>/` (usually `index.html`),
  ideally `concepts.md` (riskiest assumptions) and `concept-brief.md`.
- Evidence labels: `/home/user/od/LABELS.md`. Sessions with people
  outside the team (including students from other teams) give **R**;
  sessions with the student's own team members give **I**.
- For interview technique (neutral questions, 5-why laddering,
  recruiting), the `od-customer-research` skill and its
  `references/interviews-and-surveys.md`.

## How to Run

Two parts, usually in different sessions: **prepare** (before testing)
and **analyse** (after testing). Between them the student tests with real
people and keeps notes.

## Quick Reference

| File | Contents |
|---|---|
| `test-plan.md` | goals, participants, tasks, script, observation sheet, success criteria |
| `notes/<participant>.md` | the student's raw notes, one file per person (student writes these) |
| `findings.html` | analysis: issues by severity, quotes, what worked, recommended changes (built with `od-research-decision-room`) |

Severity scale for findings: **critical** (task failed or would lose the
customer), **major** (slowed down, confused, needed help), **minor**
(noticed, recovered alone), **positive** (worked well, keep it).

## Procedure

### Prepare

1. **Goals.** Read `concepts.md` and `concept-brief.md`. Turn the 2–3
   riskiest assumptions into test questions, for example "Do commuters
   understand the reward points without explanation?". Ask the student
   to confirm or change them.
2. **Participants.** Who fits the target customer, and how many (3–5 is
   enough to find most major issues). Note for each planned participant
   whether the session will be **R** (outside the team) or **I** (own team
   member, as a pilot); only R sessions count as real participants. Write a short screener: 3 questions
   that check someone has the job to be done. Give recruiting tips for a
   student budget (fellow students only if they truly fit, family, online
   communities); use `od-customer-research` for more.
3. **Tasks.** 3–5 tasks phrased as realistic scenarios, not
   instructions. Use "You want to get to campus by 8:00 and save money,
   find a way", not "Click the Rewards tab". Each task names the start
   screen in the prototype, what success looks like, and a time limit.
   Check every task can actually be done in the prototype (read
   `index.html`); if not, suggest the missing screen or state.
4. **Script.** Welcome; consent (see below); "we're testing the
   prototype, not you"; ask them to think aloud. Then the tasks, with
   **neutral prompts only**: "What are you looking for?", "What do you
   expect to happen?", "What would you do now?" Never "Did you find it
   easy?" or explaining the UI. End with 3 debrief questions (what was
   confusing, what they liked, would they use it and why or why not).
5. **Consent and privacy.** A short consent note: purpose, that it's a
   student project, voluntary, can stop any time, notes only, no names in
   the hand-in. Recording only with explicit consent. Notes use
   pseudonyms (P1, P2, …).
6. **Observation sheet.** A table per task: completed (yes / with help /
   no), time, path taken, quotes, issues with severity.
7. **Success criteria.** Decide before testing what counts as "the
   concept works", for example "4 of 5 complete task 1 without help".
8. Write everything to `test-plan.md`. Offer a printable HTML version
   (`test-plan.html`) for the sessions. For test sessions on a laptop or
   phone, offer a preview server (`od-design-studio`, step 7) or let the
   student download the prototype folder and open it locally.

### Analyse

1. Ask for the notes (pasted, or files in `notes/`). Use only what is in
   the notes; mark gaps; never invent quotes or numbers.
2. Separate the notes by label: R participants and I pilots. Per task,
   count completions and list issues for R; report I separately. Merge
   issues seen across participants, and rate each with the severity scale
   and how many people hit it.
3. Keep synthetic persona results (`personas/studies/`, S) out of these
   counts. You may compare them in a separate paragraph ("S: the persona
   study predicted X; R: 4 of 5 participants did Y").
4. Compare against the success criteria and the original assumptions:
   which were confirmed, which were refuted, which are still open?
5. Recommend 3–5 changes, most severe first, each tied to labelled
   evidence ("[R: P2, P4] …"). Keep what worked.
6. Build `findings.html` with `od-research-decision-room` (evidence
   ledger, themes, decisions), or write `findings.md` if the student
   prefers text.
7. Suggest the next step: fix the prototype (`od-design-studio`), test
   again, or move on to the pitch with the evidence.

## Pitfalls

- **Keep the project's history.** Never delete, rename or overwrite a
  file you didn't create in this step, and never `rm` or `mv` in project
  folders unless the student explicitly asks. Before rebuilding an
  existing file, save the current version as `<name>-v1.<ext>` (then
  `-v2`, …) and say so. Small edits go in place with
  `replace_file_content`.
- **Testing the student's friends who aren't the customer.** Results then
  say little; flag it in the findings. Testing the own team gives I, not R.
- **Leading questions** in the script. Re-read every question: does it
  suggest an answer?
- **Tasks the prototype can't support** produce fake failures. Check
  them against the prototype first.
- **Small samples are qualitative.** With 5 people, report counts ("3 of
  5"), not percentages or statistics.
- **Invented results.** Never fill in missing notes or "typical" user
  reactions. Quotes in findings carry `[R: P1, <date>]` or `[I: <name>]`.

## Verification

`run_command`: `grep -c '^#' ~/projects/<slug>/test-plan.md` prints at
least 5 (goals, participants, tasks, script, observation sheet), and the
plan names success criteria.
