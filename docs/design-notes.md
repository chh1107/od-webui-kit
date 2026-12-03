# Design notes

Why od-webui-kit exists, what it replaces, and why it is built the way it
is. For setup see [teacher-setup.md](teacher-setup.md); for changing the
kit see [maintainer-guide.md](maintainer-guide.md).

## 1. The question

The goal is a classroom where business students prototype digital design
ideas. The environment already has Open WebUI and Open Terminal, one shell
sandbox per student, which together act as a lightweight agent harness.
The question was whether the skills and design templates from
[Open Design](https://github.com/nexu-io/open-design), an AI design
engine, can be pulled out and used there instead of running Open Design
itself.

**Answer: yes, but the files alone are not enough.** The skills are
portable; much of their quality is not in the skills.

## 2. What transfers directly

- **Same file format.** Open Design's functional skills (`skills/`, 171
  folders) and rendering templates (`design-templates/`, 115 folders) are
  standard Agent Skills: a folder with `SKILL.md` (YAML frontmatter plus a
  Markdown workflow) and optional `assets/` and `references/`. Open Design
  keeps this format on purpose so other agents can read the bundles
  (`docs/skills-protocol.md` in Open Design).
- **Open WebUI can host them.** Open WebUI imports multi-skill ZIPs, keeps
  supporting files, lists every skill by name and description, and lets
  the model load one with `view_skill` when it needs it.
- **Open Terminal can host them too.** It scans `~/.agents/skills` (and
  `.claude/skills`, `.codex/skills`, `.cptr/skills`) inside the sandbox
  and offers those skills in the `$` picker as `terminal:<name>`. The
  model opens their supporting files with the terminal's own file tools.
  This fits Open Design best, because its templates copy seed files from
  `assets/` into a working folder.
- **Size limits are fine.** Open WebUI allows 10 MiB per file, 50 MiB
  and 1,000 files per skill. The largest Open Design bundle
  (`open-design-landing`, 23 MB) fits, though it isn't shipped. A
  `SKILL.md` longer than the 20,000-character read limit still works; the
  model reads it in pages.
- **Licences allow it.** Open Design is Apache-2.0. About 69 bundles carry
  their own licence file, and those files ship inside the bundle folders.

## 3. What does not transfer: the daemon layer

Open Design's daemon assembles the prompt around a skill on every run.
Copying only the skill folders drops all of this:

| Open Design feature | Where it lives in Open Design | Without the daemon |
|---|---|---|
| Design-system injection: the chosen brand's `USAGE.md`, `DESIGN.md`, `tokens.css` and component manifest, placed before the skill | daemon prompt composition (`apps/daemon/src/prompts/system.ts`) | lost. Most templates start with "Read the active DESIGN.md (injected above)" |
| Craft rules (typography, colour, anti-AI-slop, accessibility, …) picked by `od.craft.requires` | daemon reads `craft/<slug>.md` | lost |
| Deck framework: fixed 1920×1080 stage, scale-to-fit, keyboard navigation, print-to-PDF rules | TypeScript template literals in `packages/contracts/src/prompts/deck-framework.ts`, not in any template | lost; decks drift between turns |
| Output contract: 86 bundles say "emit the HTML inside `<artifact>` tags"; 25 add `data-od-id` attributes for comment mode | Open Design's own preview UI | wrong for Open WebUI |
| Clarifying questions as a `<question-form>`, the discovery workflow, the critique step, the base designer charter | daemon prompts | lost |
| Image, video and audio generation (`od media`, fal, Replicate, …) | daemon plus provider keys | not available |

## 4. How the kit replaces it

| Daemon job | Replacement |
|---|---|
| Inject the design system | Every rewritten skill gets generated **runtime notes** at the top: which `~/od/design-systems/<brand>/` files to read, to paste `tokens.css`, which brand to fall back to, and that "the active DESIGN.md" means these files. |
| Inject craft rules | Runtime notes list the exact `~/od/craft/<slug>.md` files from the skill's `od.craft.requires`. |
| Deck framework | `odkit/deckframework.py` evaluates Open Design's TypeScript constants and writes `~/od/frameworks/deck-skeleton.html` and `deck-framework.md`. Deck skills without their own seed are told to start from it (same rule as the daemon, see §6.4). |
| Output and preview | Runtime notes say: write files to `/home/user/projects/<slug>/`, ignore `<artifact>` instructions, preview in Open WebUI's file sidebar (no server; on request one `python3 -m http.server 8080`, preview in the terminal's Browser tab. |
| Discovery, designer charter, self-critique | Hand-written skill `od-design-studio` (plus `od-design-studio-de`): clarify → pick a template and brand → read craft rules → build → preview → self-check → refine. It condenses Open Design's slim charter and anti-slop rules. |
| Standing instructions on every turn | `glue/system-prompt.md` for a "Design Studio" model, and `~/AGENTS.md`, which Open WebUI adds to every chat on a terminal. |
| Catalog / picker UI | Generated `~/od/CATALOG.md`: every skill, brand, craft file, font and framework. |
| Home screen with creation tabs | Generated `~/od/STUDIO-MAP.md` (process phases) plus slash commands with forms and model starter chips (§9). |
| (not done by Open Design either) Brand fonts | Open-licence substitutes shipped in `~/od/fonts/`, mapped per brand in generated `FONTS.md` (§6.10). |

What students still don't get: comment mode and the Tweaks panel (they
say "change the pricing table" instead of clicking it), the design-system
picker UI, automatic artifact linting, and media generation.

## 5. Curation decisions

The default `curation.toml` ships 40 Open Design bundles, 19 design
systems, 18 open fonts, all craft rules, 4 third-party skills and 6
hand-written skills (studio EN/DE, ideation, persona lab, test plan,
design audit).

**Included:** what business students prototype: landing, pricing, waitlist,
FAQ, blog and docs pages; dashboards; mobile screens and flows; four
wireframe styles; marketing (email, social carousel, e-guide); business
documents (PRD, OKRs, finance report, DCF, meeting notes, onboarding plan,
invoice, data report); six deck types; research and review skills.

**Left out, and why:**

- **Media generation** (image, video, audio; fal, Venice, Replicate,
  imagegen, …): needs API keys, costs money, and depends on the `od media`
  CLI.
- **Figma and GSAP skills**: need Figma access or are motion-engineering
  references beyond the course scope.
- **Chinese-platform templates** (Xiaohongshu cards, the `zhangzara` deck
  series and similar): aimed at a different audience; they add to the
  context the model has to scan.
- **`open-design-landing`** (23 MB): too large for the value it adds.
- **Catalogue stubs.** 85 of Open Design's `skills/` entries contain only
  a paragraph and a link to an upstream repository ("This catalogue entry
  advertises the skill…"). They have no workflow. Four of them were worth
  replacing with the real upstream skill (§8).

**Brands:** neutral starters (`default`, `minimal`, `clean`, `modern`,
`corporate`, `professional`, `editorial`), well-known brands students
recognise (Airbnb, Apple, Stripe, Linear, Notion, Spotify, IBM, Shopify,
Duolingo, Vercel, Nike), and `kami`, which `kami-deck` requires. Only
`DESIGN.md`, `tokens.css`, `USAGE.md`, `components.html` and
`components.manifest.json` are copied; the 17 translated `DESIGN-xx.md`
files, `source/` and `preview/` are dropped (about 1 MB → 50–100 KB per
brand).

**Companions:** the two html-ppt decks read the shared `html-ppt`
folder (CSS, JS runtime, themes). It ships once under `~/od/companions/`
without its 8 MB of docs and test renders.

**Description overrides:** Open WebUI decides when to load a skill from
its description. Several Open Design deck descriptions describe Open
Design's own demo subject ("OpenDesign's operating review…") instead of
the template's purpose, and two descriptions were a single vague line.
Those 8 descriptions, and all 3 third-party descriptions (which point at
sibling skills that aren't shipped), are overridden in `curation.toml`.

## 6. Build design decisions

### 6.1 Generate, don't vendor

The repository holds the build tooling and the curation list, not copies
of Open Design. `dist/` is rebuilt from a checkout whenever needed, so the
repo stays small, updates are `git pull` + rebuild, and every build records
the exact source commit in `build-manifest.json` and `~/od/VERSION`.

### 6.2 Keep the upstream body, prepend runtime notes

The workflow text in each `SKILL.md` is the valuable part, so it is left
as written. A generated "Runtime notes" block is put above it and declared
to override the body where they conflict. Only a few mechanical rewrites
touch the body (paths and dead links, see the maintainer guide). This
keeps the diff to upstream small and makes updates safe.

The original frontmatter is reduced to `name` and `description` (what
Open WebUI uses) and saved in full as `od-meta.json` next to each skill.

### 6.3 Two path spellings: `/home/user/…` for file tools, `~/…` for the shell

Open Terminal's file tools (`read_file`, `write_file`, …) resolve relative
paths against the home directory but do **not** expand `~`, so file paths
in the skills are absolute, under `/home/user` (the Open Terminal image's
user). In multi-user mode the file tools rewrite `/home/user/...` to the
requesting student's home, so one text works for every student.

Shell commands get no such rewrite. `run_command` runs them as the
student's own account (`sudo -u <student> bash -c …`), and in multi-user
mode `/home/user` is a different, locked account. So every shell command
the kit writes (preview server, `cp` of seeds, `ls`, checks) uses `~/…`,
which bash expands to the real home in every mode. `Paths.sh()` in
`odkit/rewrite.py` produces that spelling, the runtime notes and
`AGENTS.md` state the rule, and a build test fails if a shell command in
the output uses the absolute form. This was found in a live multi-user
test: a capable model worked around it; a weaker one would have reported
a missing kit.

A different home can be set with `home` in `curation.toml`; the build
re-targets the hand-written files too.

### 6.4 Deck framework: extract, don't copy by hand

The canonical deck skeleton exists only as TypeScript template literals
with `${…}` interpolation. Copying it by hand would drift, so
`deckframework.py` evaluates the small TypeScript subset these files use
(string, number and array constants, `as const`, template literals with
`${IDENT}` and `${JSON.stringify(IDENT)}`, backslash escapes). Anything
else raises an error, so an upstream refactor fails the build instead of
shipping a broken skeleton. The embedded skeleton stays byte-identical;
only the surrounding prose is adapted (Open Design viewer wording,
"Share → PDF" → browser print-to-PDF, a new filesystem handoff section).

Which decks get it mirrors the daemon: a deck skill whose body references
`assets/template.html`, or which uses a companion runtime, keeps its own
framework; every other deck gets the generic skeleton.

### 6.5 Frontmatter: own parser, block-scalar descriptions

The kit uses only the Python standard library, and Python has no YAML
parser. `odkit/frontmatter.py` implements exactly the YAML subset Open
Design uses (nested maps, lists of maps, flow lists, block scalars with
chomping, quoted scalars, comments) and rejects anchors, tags and flow
mappings.

Generated descriptions are written as `description: |` literal blocks.
Open Terminal lists machine skills with its own minimal parser: it trims
quotes but keeps escapes, and it only recognises bare `|` and `>` block
headers. A quoted description with `\"` would show backslashes, and `|-`
wouldn't parse at all. A plain `|` block reads identically in both parsers.

### 6.6 Preview in the file sidebar, server only on request

The first version started a static server on port 8080 for every project
and sent students to the terminal's Browser tab. A live test showed the
file sidebar renders the same pages. The source confirms it (Open WebUI
v0.11.3, `FileNav/FilePreview.svelte`): for terminals an admin
configured, an `.html` file is loaded into a sandboxed iframe by URL
through Open WebUI's terminal proxy, `/api/v1/terminals/<id>/files/serve/<path>`
(Open Terminal's `serve_file`), "so the iframe can resolve relative
CSS/JS/image references via cookie auth". Fonts, the html-ppt deck
runtime, images and links between pages therefore work without a server.

So the skills no longer start one. They write the file, show it with
`display_file` and point to the sidebar. A server remains an opt-in in
`od-design-studio` (full-width or phone-size view, test sessions on
another device), with the per-user port rule for shared multi-user
containers. User-added terminals get the file content injected
(`srcdoc`) instead, where relative assets don't resolve; the teacher
guide notes that case. A build test checks that no other skill or prompt
mentions `http.server`.

### 6.7 Two delivery paths

- **Terminal skills** (`dist/terminal/`): skills live next to the files
  they need. This is the primary path.
- **Workspace skills** (`dist/openwebui/od-skills.zip`): for teachers who
  want sharing, version history and UI editing. They still read design
  systems and seeds from the terminal, so the terminal tree is needed
  either way.

### 6.8 Linking, not copying, in the image

`deploy/Dockerfile` bakes the kit into `/opt/od-webui-kit` (read-only) and
links `~/od`, `~/.agents/skills/od-*` and `~/AGENTS.md` into each home:

- the entrypoint links into `/home/user` on every start (single-user, and
  volumes that predate the image);
- `/etc/skel` gets the same links, because multi-user mode creates student
  accounts with `useradd -m`, which copies `/etc/skel`. The Open Terminal
  setup script does not run in multi-user mode, so it couldn't do this.

Links mean an image update refreshes everyone and students can't break
the shared templates. `install-kit.sh` only replaces links or copies it
made itself, and never overwrites an existing `AGENTS.md`.

### 6.9 Model guidance in three places

The same workflow reaches the model through `od-design-studio` (loaded on
demand), the optional system prompt (consistent behaviour on the Design
Studio model), and `~/AGENTS.md` (any model on the kit terminal). Each is
short and points at the others rather than repeating everything.

### 6.10 Fonts: ship open substitutes, never a CDN

Found in the live test: a Stripe-style page asked for Söhne, which isn't
installed and can't be (Klim, commercial). Every brand has this problem.
`tokens.css` names typefaces but no design system ships font files, most
brand faces are proprietary (Söhne, Airbnb Cereal, SF Pro, Circular,
Futura ND, Helvetica Now, Neue Haas, Feather), and even the open ones
(Inter, IBM Plex, Geist) aren't installed in the sandbox's preview
browser. Without help, pages fall back to Arial and lose the brand feel the
design systems are meant to teach.

The kit therefore:

- pins open-licence (SIL OFL) web fonts as Fontsource npm packages
  (`[[font]]` in `curation.toml`); `fetch.py` downloads them and checks the
  registry's sha512 integrity;
- ships only the latin and latin-ext subsets as woff2 (enough for English
  and German; 2.7 MB for 18 families) under `~/od/fonts/<id>/`, each with a
  rewritten `font.css` and its OFL `LICENSE`;
- maps brand faces to substitutes in `[font_substitutes]`, each with a
  reason (for example Söhne → Inter Tight, Cereal → Figtree, Futura ND →
  Oswald, Feather → Nunito, Charter/Georgia → Gelasio), and generates
  `FONTS.md` per brand: role, brand face, substitute, why, copy commands,
  `<link>` tags and the token line to use;
- tells the model in the runtime notes, the studio skill's build and
  self-check steps, the system prompt and `AGENTS.md`;
- rewrites the html-ppt companion's `fonts.css`, which `@import`s eight
  Google Fonts, to import local copies. The CJK Noto faces are left out;
  system fonts render CJK text.

Why local files instead of linking Google Fonts: prototypes must work
offline and in terminals with restricted egress; submitted projects stay
self-contained; and embedding Google Fonts on a published page sends
visitors' IP addresses to Google, which a German court (LG München I,
3 O 17493/20, January 2022) held to be a GDPR violation without consent.
Fontsource keeps versions pinnable and includes licence files; the OFL
allows bundling and redistribution.

Known limits: substitutes are look-alikes, not the brand face; OpenType
features a brand relies on (Stripe's `ss01`) may not exist in the
substitute and are ignored; some Open Design template seeds still hard-code
Google Fonts links in their own `example.html` previews or seed templates
(the waitlist seed gets a runtime note to replace them).

## 7. Verification

- **Frontmatter parser:** output compared with PyYAML on all 540
  `SKILL.md` files in the Open Design repository (skills, templates,
  plugins): 540 identical.
- **Deck skeleton:** byte-identical to the value of `DECK_SKELETON_HTML`
  when Open Design's TypeScript runs under Bun; its inline script parses.
- **Open Terminal listing:** every generated skill's name and description
  read the same in the kit parser and in Open Terminal's
  `parse_skill_frontmatter`.
- **Test suite** (`python3 -m unittest`, 74 tests): parser cases; rewrite
  rules; curation validation; a full build against the real checkout that
  checks Open WebUI name/description and size limits, that every
  referenced `/home/user/od/...` and `.agents/...` path exists, that no
  `](../` links or `.od-skills/` paths remain, ZIP layout, companion
  excludes, upstream licences and notes, and that extracts contain exactly
  their section.
- **Fonts:** headless Chromium (Playwright) loaded a Stripe page built
  exactly per its `FONTS.md` and an html-ppt deck copied per Recipe A:
  headings, body and code rendered in Inter Tight, Inter and Source Code
  Pro from local files, with no external requests.
- **Shell paths:** in a live multi-user Open Terminal the file tools mapped
  `/home/user` to the student's home and shell commands did not, which is
  what §6.3 now handles; a build test rejects `/home/user` inside shell
  commands.
- **`install-kit.sh`:** tested for repeat runs, existing user skills,
  `--copy` mode, stale links and `/etc/skel`-style copying.
- **Not verified here:** building the Docker image and a live Open WebUI
  chat. The 5-minute smoke test in the teacher guide covers both.

Known build warnings: `kami-deck` asks for two craft files Open Design
doesn't ship (`typographic-rhythm`, `pixel-discipline`), and
`od-marketing-psychology` is just over the default read limit.

## 8. Third-party skills

Open Design lists `copywriting`, `marketing-psychology`, `brainstorming`,
`design-review` and `creative-director` only as stubs. The real skills
live in four repositories:

| Skill | Upstream | Portability | Kit treatment |
|---|---|---|---|
| copywriting | coreyhaines31/marketingskills `skills/copywriting/` (SKILL.md + 3 references) | no dependencies | shipped as `od-copywriting`; notes redirect product context to the project folder and handle sibling skills that aren't shipped |
| marketing-psychology | same repo, `skills/marketing-psychology/` | no dependencies | shipped as `od-marketing-psychology`, plus a teaching/ethics note |
| brainstorming | obra/superpowers `skills/brainstorming/` | hands off to `superpowers:writing-plans`, launches a reviewer sub-agent, commits the design doc to git, optional Node.js "visual companion" | shipped as `od-brainstorming`: doc goes to `projects/<slug>/brief.md` without git, hands over to `od-design-studio`, the model reviews the brief itself, visual companion replaced by quick wireframes |
| customer-research | coreyhaines31/marketingskills `skills/customer-research/` | no dependencies | shipped as `od-customer-research`; notes point it at `brief.md` and `research.md` and forbid invented quotes |
| creative-director | smixs/creative-director-skill (CC BY 4.0) | ad-campaign scoring, 2.8 MB campaign library, Obsidian-style links | not shipped as a skill; three reference files extracted for `od-ideation` (§9) |
| design-review | garrytan/gstack `design-review/` (78 KB) | needs gstack's binaries, Bun scripts, a headless browser or the Aside app, git and Claude Code tool names throughout | not portable; its checklist, scoring, hard rules, critique format and motion table are extracted verbatim into `~/od/references/gstack/`, and the hand-written `od-design-audit` applies them by reading the HTML/CSS source |

Each upstream is pinned to one commit (`[[upstream]]`) and fetched by
`fetch.py` into `vendor/`, which is not committed. This keeps the same
"generate, don't vendor" rule as for Open Design (§6.1), makes builds
reproducible, and makes updates a deliberate pin change. Without fetched
upstreams the build still runs and skips the dependent skills with a
warning.

Licences: each upstream skill folder ships the upstream `LICENSE`; all
three licence texts are also copied to `~/od/licenses/`; `NOTICE` lists the
sources, including gstack's note that parts of its material derive from
impeccable (Apache-2.0).

## 9. The studio as a process, not a template list

**Observation from the live test:** asked "what can you do besides
prototypes?", the agent improvised an "innovation desk" answer from the
skill catalog. The content was mostly right, including its honest limits
and an edge-states tip, but it was grouped by output type, had a few
wrong numbers, and knew nothing about the course's process. A different
chat could have answered differently.

**Course workflow it has to fit:** students pick a company, focus on one
product or service from a jobs-to-be-done perspective, and write a
How-Might-We question as their design brief; the next step is ideation.
That is a standard design-thinking sequence, but the kit had no skill for
generating many ideas (`od-brainstorming` narrows one idea into a build
brief) and none for testing with real users.

**Decisions:**

- **One phase map, generated.** `[[phase]]` entries in `curation.toml`
  define eight phases: frame → ideate → select → sharpen → sketch →
  prototype → test → pitch. Each has a goal, the file it leaves behind,
  the files it builds on and example requests. Every bundle and glue
  skill names its phase(s); the build refuses unknown phases and writes
  `~/od/STUDIO-MAP.md` with phases, skills, example requests and the
  studio's limits. The agent is told to answer "what can you do?" from
  that file, so the answer is consistent and only names shipped skills.
- **Files as the thread.** `brief.md` → `ideas.md` → `concepts.md` →
  `concept-brief.md` → `wireframe.html` → `index.html` →
  `test-plan.md`/`findings.html` → `deck.html`. The studio detects a
  student's phase from these files and suggests the next step. They are
  also the natural hand-ins.
- **Ideation skill written for products and services.** creative-director
  (smixs, CC BY 4.0) has a strong methods catalog (20 methods), a method
  selection matrix and insight tools (JTBD layers, tensions, HMW at three
  levels, abstraction laddering, assumption mapping), but its scoring is
  calibrated on Cannes advertising awards and it depends on a 2.8 MB
  campaign library. The kit extracts the three reference files unchanged
  (with credit) and adds a hand-written `od-ideation` that replaces the ad
  routing table with one for products and services and the award scoring
  with desirability, feasibility and viability. It asks the student for
  ideas first and tags authorship, because this is graded class work.
- **Customer research and testing.** `od-customer-research`
  (marketingskills, MIT) covers JTBD extraction, interviews, surveys and
  personas; the hand-written `od-test-plan` covers prototype tests with
  real people (tasks, neutral script, consent, observation sheet, severity
  scale) and the analysis of the student's notes, without inventing
  results.
- **Visible entry points in Open WebUI.** `glue/prompts.toml` becomes
  `dist/openwebui/prompts.json`: ten slash commands, one or more per
  phase, each with a form (Open WebUI's `{{name | type:…}}` prompt
  variables) and naming the skill to load, so they work on any model. The
  teacher guide adds starter chips on the model. The student guide has a
  phase table and a worked example (in English and German).
- **Synthetic interviews as a sample, not an oracle.** The course
  teaches situation personas and AI-simulated interviews, and counts
  synthetic results as evidence when they are labelled and drawn as a
  sample from separate simulations. `od-persona-lab` therefore:
  - uses a **separate Persona model** (its own system prompt, temperature
    about 1.0, Memory off, same terminal), one run per chat, so runs don't
    see each other;
  - hands over through **files**: the Design Studio writes `study.json`,
    persona **cards** (what the persona knows, no hypotheses) and one
    **slot** per run; the Persona model reads only its slot and card and
    writes `runs/<persona>-rNN.md` with a transcript and a coded answer
    block;
  - plans runs with `~/od/tools/persona_lab.py`: concept order is rotated
    across runs (no first-position bias) and situational variation is
    cycled so each value appears about equally often;
  - counts with code, not the model: `stats` computes distributions,
    means and per-persona splits, and warns about missing runs, unmarked
    runs, invalid answers, near-identical transcripts (same chat?) and a
    single-model sample;
  - labels everything synthetic and keeps it out of real-participant
    findings (`od-test-plan`) and pitch counts. Default sample 2 personas
    × 3 runs; robustness via a second base model is documented, not built
    into the plan;
  - drops a "test pilot" mode (personas clicking through prototypes) at
    the teacher's request.
  - Situation personas tag each trait as evidence or assumption, and
    include a rejecter, to counter the agreeable, averaged answers
    language models tend to give.
- **The course's evidence scale as the studio's one label system.** The
  class uses A (assumption), S (synthetic, from an AI tool), I (internal
  review by a team member) and R (real, voluntary conversation outside
  the course; students from other teams count, since each team has its
  own company case), plus D (documented or published source), added for
  desk research. The kit had mixed conventions, including `[S]` for
  *student* ideas, which clashed with the class's S = synthetic. Now:
  - the scale lives in `[[evidence_label]]` in `curation.toml`; the build
    writes `od/LABELS.md` (definitions, required source per label,
    examples, rules) and a summary into `STUDIO-MAP.md`; skills refer to
    `LABELS.md` instead of repeating letters;
  - levels are reported side by side and never merged or averaged;
  - AI audits, ratings and persona runs are S; the team's verdict on them
    is I; tests with the own team are I, outside people R;
  - who proposed an idea is an *Origin* column (team / AI / team + AI),
    not an evidence label, so idea authorship can't be mistaken for
    evidence;
  - `[example]` (demo values), `[NEED: …]` (copywriting) and the Persona
    chat speaker tags stay outside the scale;
  - a build test rejects bracket labels with undefined letters and the
    retired `[AI]` / `[synthetic, …]` tags.
- **One file per phase, never overwritten.** In a live test the agent
  built a prototype after a wireframe, and it looked as if the wireframe
  had been removed (it was a stale file browser, but the risk was real):
  every generated skill said "the main file is `index.html`", including
  the wireframe skills, and the prototype seeds were copied over
  `index.html` with plain `cp`. Now each bundle has an `output` file
  (default: its phase's output, `wireframe.html` for sketches,
  `index.html` for prototypes, `deck.html` for decks, own names for
  documents), the runtime notes tell the skill to use it wherever the
  upstream workflow says `index.html`, seeds use `cp -n`, prototypes build
  on an existing `wireframe.html`, and every skill (generated and
  hand-written), the system prompt and `AGENTS.md` carry a "keep the
  project's history" rule: no deleting, renaming or overwriting earlier
  files, `<name>-v1.html` before a rebuild, no `rm`/`mv` unless asked. A
  build test checks all of it.
- **No course state in the build.** A "current phase" setting was
  considered and left out: the studio infers the phase from the student's
  files, and the teacher steers the class, not the kit.
