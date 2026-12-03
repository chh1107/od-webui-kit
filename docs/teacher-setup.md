# Teacher setup

This guide sets up od-webui-kit for a class in an existing Open WebUI +
Open Terminal installation. Pick **one** of the three delivery options
in step 2; each one is complete on its own.

## 0. What you need

- Open WebUI with **native function calling** and **Builtin Tools**
  enabled for the model you give students, plus the **Skills** builtin
  category. Without those, skills are injected as plain text and the model
  can't load the `od-*` skills on demand.
- Open Terminal connected to Open WebUI, either one container per student
  (the Terminals orchestrator) or one container in multi-user mode (see
  the caveats in step 2).
- A strong tool-calling model (frontier class). Small local models
  usually fail at the multi-step build → preview → fix loop.
- On the build machine: Python 3.11+ and a checkout of
  [Open Design](https://github.com/nexu-io/open-design).

## 1. Build the kit

```bash
git clone https://github.com/nexu-io/open-design ~/git/open-design   # once
cd ~/git/od-webui-kit
python3 fetch.py               # third-party skills at their pinned commits (needs git + network)
python3 build.py --source ~/git/open-design
python3 -m unittest            # optional: checks the build against Open WebUI limits
```

`fetch.py` checks out three MIT-licensed repositories into `vendor/`:
marketingskills (copywriting, marketing psychology), superpowers
(brainstorming) and gstack (the design-audit checklist). It also downloads
18 open-licence web fonts from the npm registry (Fontsource, about 8 MB
before trimming, 3.6 MB shipped). Without it the build still works, but
skips `od-brainstorming`, `od-copywriting`, `od-marketing-psychology` and
`od-design-audit`, ships no fonts, and says so in its warnings.

Output:

| Path | Use |
|---|---|
| `dist/terminal/` | goes into each student sandbox (`.agents/skills/` + `od/`) |
| `dist/openwebui/od-skills.zip` | import into Workspace → Skills (option C) |
| `dist/openwebui/system-prompt.md` | optional model system prompt |
| `dist/openwebui/persona-system-prompt.md` | system prompt for the Persona model (step 3c) |
| `dist/openwebui/prompts.json` | slash commands with input forms, one per studio phase (step 3b) |
| `dist/build-manifest.json` | what was packaged, from which Open Design commit, warnings |

To change the selection (skills, brands), edit `curation.toml` and
rebuild. To update to a newer Open Design version, run `git pull` in the
checkout and rebuild.

> If your sandboxes do not use `/home/user` as the home directory, set
> `home` in `curation.toml` before building. Open Terminal's file tools do
> not expand `~`, so the skills contain absolute paths for them, and `~/…`
> for shell commands. In multi-user mode students' real homes are named
> after their user IDs (for example `/home/u7c4e659c`); the agent may
> mention that path, and it is the same folder.

## 2. Put the kit into the student sandboxes

### Option A (recommended): custom Open Terminal image

The kit is baked into the image and linked into every home directory at
start-up. Students can't break the shared templates, and rebuilding the
image updates everyone.

```bash
cd ~/git/od-webui-kit
python3 fetch.py
python3 build.py --source ~/git/open-design
docker build -f deploy/Dockerfile -t registry.example.edu/open-terminal-design:2026w .
docker push registry.example.edu/open-terminal-design:2026w
```

Then use that image wherever you used `ghcr.io/open-webui/open-terminal`:

- **Terminals orchestrator:** set the terminal's *Image* in Open WebUI
  (Settings → Integrations → your Terminals connection → terminal →
  Image), or set `TERMINALS_IMAGE` for the default.
- **Single container:** `docker run … registry.example.edu/open-terminal-design:2026w`.
- **Multi-user container** (`OPEN_TERMINAL_MULTI_USER=true`): the image
  puts the links into `/etc/skel`, so every newly created student account
  gets them. Accounts that existed before the image change: run
  `docker exec <container> sudo -u <student> od-install-kit /home/<student>`.

To use a different base tag (for example `:slim`), add
`--build-arg BASE_IMAGE=ghcr.io/open-webui/open-terminal:slim`.

### Option B: copy into existing sandboxes

Without a custom image, copy `dist/terminal/` into each home directory.
For a single container:

```bash
docker cp dist/terminal/. open-terminal:/home/user/
docker exec open-terminal sudo chown -R user:user /home/user/od /home/user/.agents
```

For a persistent volume mounted on the host, `python3 build.py --install
/path/to/home` does the same. These copies are private, so students can
edit or delete them, and updates have to be copied again.

### Option C: Open WebUI workspace skills (no terminal skills)

Import `dist/openwebui/od-skills.zip` via **Workspace → Skills → Import**,
then set each skill's access to your class group (or public). This makes
the skills appear in the `$` picker even before a terminal is connected.

The skills still read design systems, craft rules and seeds from
`/home/user/od/` and `/home/user/.agents/skills/` inside the terminal, so
you must also do option A or B. Pick option C on top of A/B only if you
want workspace-level skills: sharing, version history, editing in the UI.
If you use both, students see each skill twice (workspace and machine);
deactivate one set.

Recommended Open Terminal setting: `OPEN_TERMINAL_EXECUTE_TIMEOUT=10`, so
short commands return their output straight away (Terminals: set it in the
terminal's environment variables).

The kit also places `~/AGENTS.md` (pointing at `~/od/AGENTS.md`) in each
home, unless one already exists. Open WebUI adds that file to every chat on
the terminal, so any model picks up the studio rules, not only the Design
Studio model.

## 3. Create a "Design Studio" model (recommended)

Workspace → Models → **New model**:

- **Base model:** your strongest tool-calling model.
- **System prompt:** paste the text from `dist/openwebui/system-prompt.md`
  (everything below the line).
- **Capabilities / Builtin Tools:** enable them, including the **Skills**
  category.
- **Function calling:** Default or Native (not Legacy).
- **Skills:** attach `od-design-studio` and `od-design-studio-de` (when
  they come from the terminal, attaching isn't needed; they are listed
  automatically and the system prompt loads them).
- **Terminal:** keep the **Terminal** capability on and set **Default
  machine** to the kit terminal, so every chat with the model starts on
  it and students never pick a machine. Restrict the connection's
  **Access** to the class group in Settings → Integrations.
- **Access:** share with your class group.
- **Prompts (starter chips):** in the model's **Prompts** row choose
  *Customize* and add, for example: "What can you do for me?", "Check my
  HMW question", "Let's brainstorm ideas for my HMW", "Help me pick the
  best idea", "Build a clickable prototype of my concept", "Audit my
  design". They show up on every new chat. Use the globe selector to add
  German versions ("Was kannst du für mich tun?", "Prüf meine HMW-Frage",
  …).
- **Model Defaults (optional):** setting these chips once in Settings →
  Models → *Model Defaults* shows them for all models.

Optional admin settings (Settings → General):

- Raise **Skill Read Limit** to 40000 so long skills (ib-pitch-book,
  research-decision-room, marketing-psychology) load in one read.

## 3b. Import the slash commands

Workspace → Prompts → **Import JSON** → `dist/openwebui/prompts.json`
(needs the *Import Prompts* permission; admins always have it). This adds
fifteen commands, each opening a small form:

| Command | Phase | Form fields |
|---|---|---|
| `/od-studio-tour` | any | language |
| `/od-hmw-check` | Frame | company, product, customer, job, HMW, project folder |
| `/od-ideate` | Ideate | project, method, team size, number of ideas |
| `/od-select` | Select | project |
| `/od-personas` | Frame | project, evidence |
| `/od-persona-study` | Select (or Frame) | project, mode, personas, runs per persona |
| `/od-persona-run` | Select (in the **Persona** model) | run code |
| `/od-persona-status` | Select | project, study |
| `/od-persona-debrief` | Select | project, study |
| `/od-sharpen` | Sharpen | project, concept |
| `/od-prototype` | Sketch, Prototype | project, fidelity, format, style |
| `/od-audit` | Test | project, file |
| `/od-test-plan` | Test | project, participants, who |
| `/od-findings` | Test | project, notes |
| `/od-pitch` | Pitch | project, deck type, length, audience |

Imported prompts are private to you. Set each one's **Access** to your
class group (⋯ → Access), or make them public. Re-importing skips commands
that already exist; to update, delete the old ones first or edit them in
place. The commands name the skill they need, so they also work on a model
without the system prompt.

## 3c. Create the Persona model (for synthetic interviews)

Students simulate interviews with situation personas in a **separate
model**, one interview run per chat, so the runs are independent draws
that can be counted. Workspace → Models → **New model**:

- **Name:** Persona. **Base model:** the same family as Design Studio (a
  strong instruction-following model).
- **System prompt:** the text from `dist/openwebui/persona-system-prompt.md`
  (below the line).
- **Advanced Params:** temperature about **1.0**, so runs vary like
  different people would.
- **Memory:** **off**. Otherwise one run's answers could leak into the
  next.
- **Terminal:** on, with the **same Default machine** as Design Studio.
  The hand-over between the two models is through the student's project
  files.
- **Skills:** none attached. Builtin Tools on (it needs the file tools).
- **Prompts (starter chips):** "Run code: " (students paste their code).
- **Access:** the class group. Pin it in the sidebar (Settings → Models →
  ⋯ → Set as Pinned Model) so students can open new Persona chats quickly.

**Robustness across models (optional).** All runs from one base model
share its biases. For an important decision, clone the Persona model onto
a different base model ("Persona B"), plan a second study with the same
personas and questions, run its slots in Persona B, and compare the two
`synthesis.md` files. The analysis lists the model of every run and warns
when all runs come from one model.

## 4. Smoke test (5 minutes)

As a student account, in a new chat with the Design Studio model:

1. `Check that the design kit is installed.` The model should run the
   verification from `od-design-studio` and report 45+ `od-*` skills.
2. `Make a landing page for a campus bike-sharing startup, Stripe style.`
   Expected: at most a few clarifying questions, then
   `/home/user/projects/<slug>/index.html` is written; no server is
   started.
3. Click `<slug>/index.html` in the file sidebar. The page should render
   with Stripe's colours and open substitute fonts; the reply should
   mention "Söhne → Inter Tight".
4. `Make the hero darker and add a FAQ.` Only those parts should change.
5. `Turn this into a 6-slide pitch deck.` A deck should appear with arrow
   key navigation; print-to-PDF should give one page per slide.
6. New chat: `/od-studio-tour`. The answer should list the eight phases
   with an example each and the limits, not a list of skill names.
7. `/od-hmw-check` with a test company and HMW: `brief.md` is written, with
   broad / medium / narrow HMW versions. Then `/od-ideate` should ask for
   *your* ideas before adding its own.
8. Persona check: `/od-personas` for the test project, then
   `/od-persona-study` (concept reaction, 2 personas, 1 run each). Copy a
   run code, open a new chat with the **Persona** model, `/od-persona-run`
   + code: it should show a `[Setup]` line, interview in role and save
   `runs/<persona>-r01.md`. Back in Design Studio, `/od-persona-status`
   shows 1 of 1 done for that persona.

If step 1 fails, check that `/home/user/od/CATALOG.md` exists inside the
terminal (`ls -la ~/od ~/.agents/skills | head`).

## Running a course with the studio

The studio follows eight phases (`~/od/STUDIO-MAP.md`, generated from
`[[phase]]` in `curation.toml`): **frame → ideate → select → sharpen →
sketch → prototype → test → pitch**. Each phase leaves one file in the
student's project folder, which makes progress visible and gives natural
hand-ins.

| Phase | Typical session | Good hand-in | What to look for |
|---|---|---|---|
| Frame | company, product, job to be done, HMW | `brief.md` | job written from the customer's view; HMW neither a business goal nor a solution |
| Ideate | one session, methods in pairs or teams | `ideas.md` | volume (15–30), variety of methods, the team's own ideas (Origin column: team / AI / team + AI) |
| Select | short, can follow ideation | `concepts.md` | reasoned scores with evidence labels side by side, riskiest assumptions named `[A]` |
| Sharpen | value proposition, scope | `concept-brief.md` | one clear promise; scope a prototype can show |
| Sketch | wireframes | `wireframe.html` | flow before polish |
| Prototype | build and iterate | `index.html` | states beyond the happy path; brand used consistently |
| Test | audit, test plan, test sessions (outside the chat), analysis | `design-audit.md`, `test-plan.md`, `findings.html` | neutral tasks; R sessions with people outside the team, I pilots kept separate; audit findings marked S with the team's I verdict |
| Pitch | story from challenge to evidence | `deck.html` | key claims show their evidence labels |

**Entering mid-way.** Students who framed their challenge in class (as
in the default flow) start with `/od-hmw-check`; it writes `brief.md`
from the form, so later phases have the context. The studio detects the
phase from the files in the project folder and suggests the next step.

**Evidence labels.** The studio uses the course's scale everywhere,
configured in `[[evidence_label]]` in `curation.toml` and written to
`~/od/LABELS.md`, which every skill reads:

| Label | Meaning |
|---|---|
| **A** | An assumption that your team believes. |
| **S** | Synthetic evidence from an AI tool (persona runs, AI audits and ratings). |
| **I** | Internal review by a member of your own team. |
| **D** | A published or documented source (reviews, statistics, reports, articles, company data). |
| **R** | A real, voluntary conversation outside the team; students from other teams count as R, since every team works on its own company case. |

S, I, D and R name their source (`[R: P3, 5 Dec]`). Levels are reported
side by side and never merged into one score. Who proposed an idea is a
separate *Origin* (team / AI / team + AI) and never uses these letters.
Demo numbers in prototypes are tagged `[example]`. To change the scale,
edit the `[[evidence_label]]` list and rebuild; the tests reject skills
that use undefined letters.

**Synthetic interviews (persona studies).** Students build situation
personas in Design Studio (`/od-personas`), plan a study
(`/od-persona-study`, default 2 personas × 3 runs), then run each slot in
a new Persona chat (`/od-persona-run` + run code) and analyse in Design
Studio (`/od-persona-debrief`). The numbers come from
`~/od/tools/persona_lab.py`, not from the model. Synthetic results count
as evidence in the course when:

- they are labelled **S** (the analysis starts with a SYNTHETIC (S) box,
  quotes carry `[S: <run code>]`);
- they come from **separate runs** (one Persona chat per run; the tool
  warns about near-identical runs);
- they are reported with the **sample line** (runs per persona, model)
  and as counts, not percentages;
- they are reported **next to** A, I, D and R evidence, never merged with
  real participants' counts.

Good hand-ins: `personas/personas.md` (every trait with its evidence label),
the study's `study.md`, `synthesis.md` and `stats.html`. Practice runs
(`explore-practice`) are for interview training and are not counted.

**AI use rules that work well with the files:**

- ideas and decisions are tagged by author (`od-ideation` does this);
- students annotate the AI's audit or ratings with their own judgement
  (agree, disagree, why);
- test sessions are run by the students, and `findings.html` must trace
  back to their notes;
- each hand-in includes the chat export or a short reflection on what the
  AI did.

**One file per phase.** Every skill writes its own file
(`wireframe.html`, `index.html`, `deck.html`, `spec.html`, …, set per
bundle with `output` in `curation.toml`) and keeps earlier phases' files;
before rebuilding a file the studio saves `<name>-v1.html`. So the
project folder shows the whole path from brief to pitch. The terminal's
file browser can lag behind while the agent is still working; reload it
before assuming a file is gone.

**Downloading hand-ins.** Students download their project folder from
the terminal's file browser; fonts and assets are inside, so it opens
anywhere.

## Previewing: options and caveats

- **File sidebar (default):** clicking an `.html` file renders it in a
  sandboxed iframe. For terminals an admin configured (as in this setup),
  Open WebUI loads the file by URL through its terminal proxy
  (`/api/v1/terminals/<id>/files/serve/<path>`), so relative fonts, CSS,
  scripts, images and links between pages work. The skills use this and
  `display_file`; they don't start a server.
- **Preview server (on request):** for a full-width or phone-size view a
  student can ask for one; the studio starts `python3 -m http.server
  8080` and the student opens it via the terminal's **Browser** tab →
  **Ports**. In a shared multi-user container the studio picks a per-user
  port if 8080 is taken.
- **User-added terminals** (Tether, own connections) get the file content
  injected into the iframe instead of a URL, so relative assets (fonts,
  the html-ppt deck CSS/JS) don't load there; use the preview server or a
  download.
- **Download:** students can download `index.html` (or a zipped project
  folder) from the terminal's file browser and open it locally. All
  templates produce self-contained files, except the html-ppt decks
  (the model copies their CSS/JS into the project folder).

## Fonts

Brand typefaces (Söhne for Stripe, Cereal for Airbnb, SF Pro for Apple, …)
are proprietary and can't be shipped. The kit ships open look-alikes, and
each brand's `FONTS.md` tells the model which to load. Pages therefore
look close to the brand, not identical, and the model says which
substitutes it used. All fonts are loaded from the project folder, never
from Google Fonts or another CDN: previews work offline, submissions are
self-contained, and published pages don't send visitors' IP addresses to
a font provider (a GDPR issue in Germany since LG München I, 2022).

## What students will *not* get compared to Open Design

- No live comment mode, Tweaks panel or design-system picker in the UI.
  Students say "change the pricing table", not click on it.
- No image, video or audio generation. Those bundles were left out on
  purpose (API keys, cost).
- No automatic lint pass. The model runs a self-check from the studio
  skill instead.

## Updating and maintenance

- **New Open Design version:** `git -C ~/git/open-design pull`, rebuild,
  rerun `python3 -m unittest`, rebuild the image.
- **New third-party versions:** `python3 fetch.py --latest` shows whether
  the pinned commits and font versions are behind. To move a pin, put the new commit in the
  `[[upstream]]` entry of `curation.toml`, then run `python3 fetch.py`,
  `python3 build.py` and `python3 -m unittest`. If gstack renamed a heading
  that an `[[extract]]` uses, the build warns and skips `od-design-audit`
  until the heading in `curation.toml` is updated.
- **Change the selection:** edit `curation.toml` (`[[bundle]]` entries,
  `[design_systems].include`), rebuild.
- **Warnings** in the build output (also in `build-manifest.json`) point
  to things worth a look, such as craft files a template asks for that
  Open Design doesn't ship. They don't break the kit.

## Licences

Open Design is Apache-2.0; see `NOTICE`. Some bundles carry their own
licence file, for example `html-ppt` (MIT), `frontend-design` and
`web-design-guidelines`; those files ship inside the bundle folders. The
third-party skills (marketingskills, superpowers, gstack) are MIT; their
licence texts ship in each skill folder and in `~/od/licenses/`. The fonts
are under the SIL Open Font License, which allows bundling them with
student projects; each font folder contains its `LICENSE`. Brand
design systems describe real companies' public visual languages and are
meant for education and prototyping, not for passing off student work
as official material from those brands.
