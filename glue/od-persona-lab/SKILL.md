---
name: od-persona-lab
description: |
  Situation personas and synthetic interviews: build situation-based personas (situation, trigger, job, workaround, obstacles; every trait tagged evidence or assumption), plan studies of simulated interviews run in separate Persona-model chats (concept reactions or fixed exploratory questions, sampled across runs), coach the student's own interview questions, track run status, and analyse completed runs statistically as clearly marked synthetic evidence. Use for "personas", "situation persona", "simulate interviews", "synthetic users", "persona study", "how would customers react to my concepts".
---

# Persona Lab

Runs the Design Studio side of synthetic research. The interviews
themselves happen in **separate chats with the Persona model**, one run
per chat, so the runs are independent draws. This chat (Design Studio)
builds the personas, plans the study, checks progress and does the
analysis; the hand-over happens through files in the project folder.

Synthetic results count as evidence in this course **when they are marked
synthetic and come from a sample of separate runs**. They carry the
evidence label **S** (`/home/user/od/LABELS.md`) and are reported next to,
never merged with, A / I / D / R evidence.

## When to Use

- "Build situation personas for my challenge"
- "Simulate interviews", "How would my customers react to my concepts?"
- "Plan a persona study", "Which runs are still missing?"
- "Analyse my persona runs", "Coach my interview questions"

## Prerequisites

- The project folder `/home/user/projects/<slug>/`, ideally with
  `brief.md` (job, HMW) and, for concept studies, `concepts.md` or
  `ideas.md`. Real evidence helps: `research.md` or pasted reviews and
  notes.
- The helper `~/od/tools/persona_lab.py` (plan, status, stats).
- A **Persona** model in Open WebUI with the same terminal (the teacher
  sets it up). Students run each interview there.

## How to Run

Four steps, usually spread over several chats:
**personas → study plan → runs (Persona chats) → status and analysis.**

## Quick Reference

| Step | Where | Command | Writes |
|---|---|---|---|
| Build personas | Design Studio | `/od-personas` | `personas/personas.md` |
| Plan a study | Design Studio | `/od-persona-study` | `personas/studies/<study>/study.json`, `study.md`, `cards/`, `slots/` |
| Run one interview | **Persona model**, new chat per run | `/od-persona-run` + run code | `runs/<persona>-rNN.md` |
| Progress | Design Studio | `/od-persona-status` | (prints missing run codes) |
| Analyse | Design Studio | `/od-persona-debrief` | `coding.json`, `stats.*`, `synthesis.md` |

Helper (shell paths use `~`):

```bash
python3 ~/od/tools/persona_lab.py plan   ~/projects/<slug>/personas/studies/<study>
python3 ~/od/tools/persona_lab.py status ~/projects/<slug>/personas/studies/<study>
python3 ~/od/tools/persona_lab.py stats  ~/projects/<slug>/personas/studies/<study>
```

Default sample: **2 personas × 3 runs = 6 runs** per study. Raise it only
when the student asks (more runs give more stable numbers but take longer).

## Procedure

### 1. Build situation personas

Situation personas describe a person **in a situation**, defined by what
happens and what they are trying to get done, not by demographics.

1. Read `brief.md` (company, product, job, HMW) and any evidence
   (`research.md`, interview notes, reviews the student pastes). Ask for
   the job if it's missing.
2. Propose 3–4 situations from the job, plus one **rejecter** (someone in
   a similar situation who would not use the product, for example
   because a workaround is good enough). Let the student choose 2 for the
   first study.
3. For each persona write a section in `personas/personas.md`:
   - **Id** (lowercase, hyphens, e.g. `late-commuter`) and a plain name
     ("Late commuter").
   - **Situation:** where, when, what just happened.
   - **Trigger:** the moment the job becomes urgent.
   - **Job to be done:** functional, social, emotional
     ("When …, I want to …, so I can …").
   - **Current workaround** and what it costs them.
   - **Obstacles and constraints:** time, money, skills, rules, habits.
   - **What's at stake** if the job fails.
   - **Attitudes** relevant to the job (trust, effort tolerance, tech use).
   - **Variation:** 1–3 dimensions that differ between real people in this
     situation, each with 2–3 values (e.g. `delay: 5 min / 15 min / 25 min`).
   - **Demographics:** only if they change the situation.
   - Tag **every** trait with an evidence label from `LABELS.md`: `[A]`
     for what the team believes, `[D: <source>]` for reviews, statistics
     or reports, `[R: P1, <date>]` for the student's own conversations,
     `[I: <name>]` for team observations, `[S: <tool>]` for anything taken
     from AI output. Never invent sources; a persona without D or R traits
     is a set of assumptions, and say so.
4. Ask the student to correct anything that feels off. These are their
   personas.

### 2. Plan a study

1. Agree the **mode**:
   - `concept-reaction`: the personas react to 1–3 concepts from
     `concepts.md` (default questions: first reaction, likelihood 1–5,
     reasons against, choice between concepts, why). Good for the
     *Select* phase.
   - `explore-sample`: the same 3–6 exploratory questions in every run,
     about the situation and today's workaround, for the *Frame* phase.
     Write good questions: about concrete past behaviour, open, one thing
     at a time, no solution in the question.
   - `explore-practice`: the student asks their own questions live in
     the Persona chat to practise interviewing. Practice runs are not
     counted.
2. Agree the personas (default 2) and runs per persona (default 3).
3. Create `/home/user/projects/<slug>/personas/studies/<study>/` (study
   names like `s1-concepts`) with:
   - `study.md`: purpose, mode, personas, questions, **hypotheses**, sample
     plan. The Persona model never reads this file.
   - `study.json`: the machine-readable plan (format in the docstring of
     `~/od/tools/persona_lab.py`; `variation` comes from the personas'
     variation lists; for concept-reaction omit `questions` to use the
     defaults).
   - `cards/<persona>.md` per persona: copy the persona section **without**
     the evidence labels, hypotheses or other personas. A card is
     what the person knows about themselves, nothing about the study's
     intentions.
4. Run `python3 ~/od/tools/persona_lab.py plan <study folder>`
   (`run_command` with `wait`). It writes one slot per run with rotated
   concept order and the run's situation variation, and prints the run
   codes.
5. Give the student the run codes as a list, and explain once: "For each
   code, open a **new chat with the Persona model**, type `/od-persona-run`
   and paste the code. One run per chat. Come back here when they're done
   (`/od-persona-status`)."

### 3. Status

`python3 ~/od/tools/persona_lab.py status <study folder>` lists done and
missing runs per persona, and problems (unreadable runs, missing
`synthetic` mark, invalid answers). Show the missing run codes so the
student can copy them.

### 4. Analyse (debrief)

1. Run `status`; if runs are missing, ask whether to analyse anyway.
2. **Code the text answers:** read all counted runs (only `runs/`, never
   practice runs), build a small codebook of 3–8 themes per text
   question, and write `coding.json`:
   `{"<run code>": {"<question id>": ["theme", …] or {"<concept>": ["theme", …]}}}`.
   Use the same theme names across runs.
3. Run `python3 ~/od/tools/persona_lab.py stats <study folder>`. It writes
   `stats.json`, `stats.md` and `stats.html` (counts, distributions,
   means, warnings). **Take every number from its output; never count
   yourself.**
4. Write `synthesis.md`:
   - a header box: **SYNTHETIC (S): simulated interviews with AI personas,
     not real participants**;
   - the **sample line** from `stats.md` (runs per persona, models,
     practice runs excluded);
   - results per question and concept, with counts and the label
     ("4 of 6 synthetic runs chose B [S: <study>]"), not percentages;
   - themes with frequencies and 1–2 short quotes each, every quote
     labelled `[S: <run code>]`;
   - **differences between personas**, and where runs of the same persona
     disagreed;
   - all **warnings** from `stats.md` and what they mean;
   - **implications**, phrased as what this supports or questions, and
     what to check with real people next.
5. For `explore-practice` runs, coach the student's questions instead:
   for each question say whether it was open, about past behaviour,
   neutral and single; suggest a better version for the weakest three.
6. Suggest the next step: use the result in `/od-select` (as a labelled
   input to desirability), sharpen the concept, or test with real people
   (`od-test-plan`).

## Pitfalls

- **Keep the project's history.** Never delete, rename or overwrite a
  file you didn't create in this step, and never `rm` or `mv` in project
  folders unless the student explicitly asks. Before rebuilding an
  existing file, save the current version as `<name>-v1.<ext>` (then
  `-v2`, …) and say so. Small edits go in place with
  `replace_file_content`.
- **Contamination.** One run per Persona chat; the Persona model must not
  read other runs or the study's hypotheses. If two runs are
  near-identical (`stats` warns), ask whether they came from the same chat;
  if so, drop one and re-run its slot in a new chat.
- **Small numbers.** 6 runs show tendencies, not proof. Always give counts
  and the sample line; don't compute percentages or significance.
- **One model.** All runs from one base model share its biases. If a
  result matters, suggest a second Persona model on another base model
  (teacher guide) and a second round of slots.
- **Mixing levels.** S results are reported next to A, I, D and R evidence
  in every document (`synthesis.md`, `concepts.md`, `findings.html`, the
  pitch), never added to their counts.
- **Leading cards.** A card that says "loves convenient apps" produces
  enthusiasm. Keep cards about the situation and constraints.

## Verification

`run_command`: `python3 ~/od/tools/persona_lab.py status ~/projects/<slug>/personas/studies/<study>`
lists every persona with "N of N runs done", and `synthesis.md` starts
with the SYNTHETIC (S) box and the sample line.
