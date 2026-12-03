---
name: od-ideation
description: |
  Generate and select ideas for a How-Might-We question: checks and reframes the HMW against the customer's job to be done, picks two or three structured ideation methods (Crazy 8s, SCAMPER, SIT, reverse brainstorming, brainwriting, analogies, …), runs them with the student to 15–30 ideas, then clusters and rates them on desirability, feasibility and viability and writes one-page concepts. Use for "brainstorm", "ideation", "ideas for my HMW", "check my HMW", "Crazy 8s", "pick the best idea".
---

# Ideation

Takes a student from a framed challenge (company → product or service →
job to be done → How-Might-We question) to one or two selected concepts.
The method cards, the method-selection matrix and the insight tools
(JTBD, tensions, HMW levels, abstraction laddering) come from
creative-director by Serge Shima
(github.com/smixs/creative-director-skill, CC BY 4.0); see
`/home/user/od/licenses/creative-director-LICENSE`. This skill adapts them
from advertising campaigns to products and services, and replaces the
award-based scoring with desirability, feasibility and viability.

This skill does not build prototypes or write final copy. It ends with
`concepts.md`; building starts with `od-brainstorming` (turning the
concept into a build brief) and `od-design-studio`.

## When to Use

- "Check my HMW question" or "Is my HMW too broad?"
- "Let's brainstorm / ideate for my HMW"
- "Run a Crazy 8s (SCAMPER, reverse brainstorming, …) round with me"
- "Help me pick the best idea" or "Compare my ideas"
- The student has `brief.md` with an HMW and asks what comes next

## Prerequisites

- Evidence labels: `/home/user/od/LABELS.md` (the course's A / S / I / D / R
  scale). Read it once per chat; every claim in `brief.md` and
  `concepts.md` carries one of these labels.
- References in `/home/user/od/references/creative-director/`:
  - `insight-mining.md`: JTBD layers, tension spotting, HMW levels,
    abstraction laddering, assumption mapping
  - `methods-catalog.md`: 20 method cards with input, process, output and
    when to use
  - `method-selection-matrix.md`: which methods to combine, and how to
    rotate them
- The student's project folder `/home/user/projects/<slug>/`. Create it
  if needed; ask for a short slug such as `bahn-commuter`.

## How to Run

Four steps: **check the frame → generate → converge → write up**. Work
*with* the student: ask, wait, react. The student should do some of the
thinking; this is a class exercise, not a delivery.

## Quick Reference

| Step | Output | Reference |
|---|---|---|
| Frame check | `brief.md` (company, product, job, HMW, sharpened HMW) | `insight-mining.md` §2, §4, §5 |
| Generate | `ideas.md` (15–30 numbered ideas with method and origin) | `methods-catalog.md`, `method-selection-matrix.md` |
| Converge | clusters, ratings, a shortlist of 2–3 | this skill, step 3 |
| Write up | `concepts.md` (one page per concept) | this skill, step 4 |

Product and service routing (use instead of the advertising table in
`method-selection-matrix.md`; the method *cards* apply unchanged):

| Situation | Structural | Association | Perturbation |
|---|---|---|---|
| Improve an existing product or service | SCAMPER | Forced Connections | Reverse Brainstorming |
| New offering for the same job | SIT (subtraction, task unification) | Bisociation | Provocation PO |
| Service or customer experience | Morphological Analysis (touchpoints × moments) | Synectics (analogies from other industries) | Worst Possible Idea |
| Digital feature or app | TRIZ (contradiction) | Random Entry | Reverse Brainstorming |
| Sustainability or behaviour change | TRIZ | Synectics | Provocation PO |
| Group warm-up or a stuck team | Crazy 8s | Brainwriting 6-3-5 | Oblique Strategies |

## Procedure

### 1. Check the frame

1. Read `brief.md` if it exists; otherwise ask for the company, the
   product or service, the customer, the job to be done and the HMW. Save
   them to `brief.md`.
2. Label what the student tells you about the customer and the job
   (`LABELS.md`): `[A]` unless they name a source (`[D: …]` for reviews or
   statistics, `[R: P1, …]` for their own conversations).
3. Check the **job** against `insight-mining.md` §2 (JTBD): is it written
   from the customer's view ("When I …, I want to …, so I can …"), and does
   it name the functional, social and emotional layer? List 3 non-obvious
   competitors for the job (the milkshake's competitors were bananas and
   podcasts).
4. Check the **HMW** against §4: not a business goal ("increase sales"),
   not a solution in disguise ("an app that …"), not too broad or too
   narrow. Offer three versions (broad, medium, narrow) and use §5
   (abstraction laddering: "why?" up, "how?" down) to show the range.
   Recommend one, usually the medium one, but **the student decides**.
   Write the original, the alternatives and the chosen HMW to `brief.md`.
5. Optional, if the student has evidence (interview notes, reviews):
   suggest `od-customer-research` first to ground the job.

### 2. Generate (diverge)

1. Pick **2–3 methods from different categories** using the routing
   table above (structural, association, perturbation). Read their
   cards in `methods-catalog.md` and explain each in two lines. Let the
   student swap one.
2. For each method:
   - give the student the prompt from the card and **ask for their ideas
     first** (a Crazy 8s round: 8 ideas, one line each);
   - then add yours, building on theirs;
   - record each idea as one line plus a one-sentence "how it works",
     with its method and **origin**: `team`, `AI` or `team + AI` (an
     idea one side started and the other developed). Origin is not an
     evidence label; don't use A / S / I / D / R for it. Write `ideas.md`
     as a table: `# | Idea | How it works | Method | Origin`.
3. **No judging in this step.** Keep obvious ideas but mark the first
   three of each round as warm-up: later ideas tend to be more original.
4. Aim for 15–30 ideas in total. Save `ideas.md` after each method, so
   nothing is lost.

### 3. Converge

1. **Cluster** the ideas into 4–7 themes with short names, and show the
   cluster map.
2. **Dot vote:** ask the student (or their team) for their 3–5 favourites
   first. Then give your own view, briefly.
3. Collect the evidence for each shortlisted idea and keep it **by
   label**: a synthetic persona study (`personas/studies/*/synthesis.md`,
   `[S: <study>]`), team judgement (`[I: <name>]`), published sources
   (`[D: …]`), real conversations (`[R: P1, …]`). Offer `od-persona-lab`
   if the student wants a synthetic study first.
4. **Rate the shortlist** (5–8 ideas) from 1 to 5 on:
   - **Desirability:** does it do the customer's job better than today's
     alternatives?
   - **Feasibility:** could the company build or run it with what it has?
   - **Viability:** could it make or save money, or strengthen the brand?
   Add one line of reasoning per score, with its labels side by side,
   for example "Desirability 4: S 4 of 6 runs chose it · I 3 of 3 team ·
   no R yet". Your own (AI) rating is `[S: od-ideation]`; the team's
   rating is `[I: …]`. Never merge them into one number. Plot impact
   against effort if the student wants a visual.
5. Run a quick **assumption check** (`insight-mining.md` §6) on the top 2–3:
   what must be true for this to work, and how could it be tested cheaply?
   List each as `[A]`, with the label a test would give it (for example
   "test with 5 commuters → R").
6. The student picks 1–2 concepts. Respect their choice even if your
   ratings differ; say why you'd have picked differently, once.

### 4. Write up

For each chosen concept, write one page in `concepts.md`:

- **Name** and one-sentence idea
- **HMW** it answers and **job** it serves
- **How it works**: 3–5 steps from the customer's view
- **Why it's better** than the current alternatives
- **Origin** (team / AI / team + AI)
- **Desirability / feasibility / viability** scores with reasons and
  their evidence labels side by side
- **Evidence summary:** which levels support it (for example "A, S, I;
  no D or R yet")
- **Riskiest assumptions** and a cheap test for each
- **Next step:** usually "sharpen into a build brief with
  `od-brainstorming`, then sketch with `od-wireframe-sketch`"

Finish with a short chat summary: the chosen concept(s), the file, and
the suggested next phase from `/home/user/od/STUDIO-MAP.md`.

## Pitfalls

- **Keep the project's history.** Never delete, rename or overwrite a
  file you didn't create in this step, and never `rm` or `mv` in project
  folders unless the student explicitly asks. Before rebuilding an
  existing file, save the current version as `<name>-v1.<ext>` (then
  `-v2`, …) and say so. Small edits go in place with
  `replace_file_content`.
- **Advertising bias in the references.** The method cards and the
  insight file were written for ad campaigns ("advertising example",
  "award-winning"). Apply the same mechanics to products and services; don't
  turn every idea into a campaign. Ignore mentions of Cannes scoring,
  HumanKind and the legendary-campaign library; they are not shipped.
- **Converging too early.** Students often fall for idea #2. Finish the
  generate step before discussing quality.
- **Doing it for them.** Ask for the student's ideas before adding yours,
  and record the origin. For graded work the student must be able to explain
  every idea.
- **Solutions in the HMW.** "How might we build an app for …" already
  chooses the solution; reframe to the job.
- **Invented facts.** Ideas may be bold; claims about the company or the
  market are `[A]` unless the student has a source (`[D: …]`, `[R: …]`).
- **Origin is not evidence.** An idea from the team is not R evidence,
  and an AI idea is not S evidence; only *findings about* an idea get
  evidence labels.

## Verification

`run_command`: `test -s ~/projects/<slug>/ideas.md && grep -c '^[0-9]' ~/projects/<slug>/ideas.md`
prints at least 15, and `~/projects/<slug>/concepts.md` exists after step 4.
