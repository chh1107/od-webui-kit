# od-webui-kit

Packages a curated subset of [Open Design](https://github.com/nexu-io/open-design)
(skills, design templates, brand design systems, craft rules and the deck
framework) for an [Open WebUI](https://openwebui.com) +
[Open Terminal](https://github.com/open-webui/open-terminal) classroom. Students
work through a design project in a chat (framing, ideation, concept
selection, sketching, prototyping, testing, pitch) while the AI builds real
HTML in their sandboxed terminal.

Open Design's skills are portable `SKILL.md` folders, but much of their
quality comes from the Open Design daemon. The daemon injects the chosen
`DESIGN.md`, craft rules and deck framework around each skill, and it
renders `<artifact>` output in its own viewer. This kit rebuilds that layer
for Open WebUI:

- **Runtime notes** are generated at the top of every skill. They say which
  design-system files and craft rules to read, where to write files, how to
  preview them, and which Open Design-only instructions to ignore.
- **`od-design-studio`** (plus a German version) is a hand-written skill
  for the overall designer workflow: clarify, build, preview, self-check,
  refine.
- **The deck framework** is extracted directly from Open Design's
  TypeScript, so it doesn't drift.
- **A catalog** (`~/od/CATALOG.md`) lists all skills and brands for the
  model and for students.
- **Evidence labels** (`~/od/LABELS.md`), configurable in `curation.toml`:
  the course's scale (A assumption, S synthetic, I internal review,
  D documented source, R real conversation), used by every skill to tag
  claims, quotes and results, reported side by side, never merged.
- **A studio map** (`~/od/STUDIO-MAP.md`) describes the eight phases
  (frame → ideate → select → sharpen → sketch → prototype → test → pitch),
  what each leaves behind, which skills help, and what the studio can't
  do. The agent answers "what can you do?" from it, and **slash commands**
  with input forms (`dist/openwebui/prompts.json`) start each phase.

## Quick start

```bash
git clone https://github.com/nexu-io/open-design ../open-design
python3 fetch.py                 # third-party skills and open fonts, pinned → vendor/
python3 build.py                 # → dist/
python3 -m unittest              # optional checks (needs the checkouts)
docker build -f deploy/Dockerfile -t open-terminal-design .   # optional image
```

No dependencies beyond Python ≥ 3.11 (standard library only).

Then follow **[docs/teacher-setup.md](docs/teacher-setup.md)**. Hand
students **[docs/student-guide.md](docs/student-guide.md)** (English +
German).

## Documentation

| Document | For |
|---|---|
| [docs/design-notes.md](docs/design-notes.md) | why the kit exists, what Open Design's daemon did and how the kit replaces it, curation and build decisions, verification |
| [docs/maintainer-guide.md](docs/maintainer-guide.md) | how the builder works, adding bundles and third-party skills, updating pins, tests |
| [docs/teacher-setup.md](docs/teacher-setup.md) | building, deploying to Open Terminal, configuring Open WebUI, smoke test |
| [docs/student-guide.md](docs/student-guide.md) | handout for students (English + German) |

## What's included (default curation)

- **50 skills**: web pages (landing, pricing, waitlist, FAQ, blog, docs),
  dashboards, mobile screens and flows, four wireframe styles, marketing
  (email, social carousel, e-guide), business documents (PRD, OKRs, finance
  report, DCF, meeting notes, onboarding plan, invoice, data report), six
  deck types, research and review skills, plus the two studio skills.
- **Third-party skills** (pinned): `od-brainstorming` (obra/superpowers, MIT),
  `od-copywriting`, `od-marketing-psychology` and `od-customer-research`
  (coreyhaines31/marketingskills, MIT).
- **Hand-written process skills:** `od-ideation` (HMW check, structured
  ideation methods, concept selection; uses the methods catalog and
  insight tools from smixs/creative-director-skill, CC BY 4.0),
  `od-test-plan` (user tests with real people), `od-persona-lab`
  (situation personas and synthetic interview studies run in a separate
  **Persona** model, with a statistics helper), and `od-design-audit`
  (checklist, scoring and hard rules from gstack's `design-review`, MIT).
- **19 design systems**: neutral starters, well-known brands (Stripe,
  Notion, Airbnb, Apple, Duolingo, …) and `kami`.
- **All craft rules**, the deck skeleton and the deck framework rules.
- **18 open-licence web fonts** (Inter, Inter Tight, Figtree, Geist, IBM
  Plex, Source Serif/Code, Nunito, Oswald, …) as local woff2, with a
  `FONTS.md` per brand naming the open substitute for each proprietary
  brand face (Söhne → Inter Tight, Cereal → Figtree, …). No font CDNs.

Left out on purpose: media generation (needs API keys), Figma and GSAP
skills, Chinese-platform templates, and the remaining Open Design stubs
that only link to an upstream repository. Edit `curation.toml` to change
any of this.

## Layout

```
curation.toml        what to ship (bundles, upstream pins, extracts, brands, paths)
fetch.py             fetch pinned third-party repos and fonts into vendor/ (not committed)
build.py             CLI entry point
odkit/
  frontmatter.py     YAML-subset parser for SKILL.md (verified against PyYAML on all 540 upstream files)
  curation.py        config loading and validation
  upstream.py        git fetch/check of pinned upstream repos
  fonts.py           Fontsource fetch, font.css generation, brand → open font mapping
  rewrite.py         SKILL.md adaptation (runtime notes, path rewrites, descriptions)
  deckframework.py   evaluates the deck framework TypeScript constants
  package.py         terminal tree, catalog, Open WebUI zip, manifest
glue/                hand-written skills, system prompt, AGENTS.md, slash commands (prompts.toml)
deploy/              Open Terminal image with the kit baked in
docs/                design notes, maintainer guide, teacher setup, student guide
tests/               unit tests + end-to-end build checks
```

## Build output

```
dist/
├── terminal/                     → copy/mount into the sandbox home (/home/user)
│   ├── .agents/skills/od-*/      skills (Open Terminal lists these automatically)
│   └── od/
│       ├── CATALOG.md
│       ├── STUDIO-MAP.md         phases, outputs, skills, limits
│       ├── LABELS.md             evidence labels (A / S / I / D / R) and rules
│       ├── design-systems/<brand>/{USAGE.md,DESIGN.md,tokens.css,FONTS.md,components.*}
│       ├── fonts/<id>/           open web fonts: font.css + woff2 + OFL LICENSE
│       ├── craft/*.md
│       ├── frameworks/deck-skeleton.html, deck-framework.md
│       ├── references/gstack/    audit checklist, scoring, hard rules (for od-design-audit)
│       ├── licenses/             third-party licence texts
│       ├── tools/persona_lab.py  plans, tracks and counts synthetic interview runs
│       └── companions/html-ppt/  shared runtime for the html-ppt decks
├── openwebui/
│   ├── od-skills.zip             Workspace → Skills → Import (optional)
│   ├── prompts.json              Workspace → Prompts → Import JSON (slash commands)
│   ├── persona-system-prompt.md  system prompt for the Persona model
│   └── system-prompt.md
└── build-manifest.json           source commit, contents, warnings
```

## License

Apache-2.0 (see `LICENSE`, `NOTICE`). Packaged content belongs to the Open
Design contributors and, for some bundles, to their upstream authors
(marketingskills, superpowers and gstack are MIT; creative-director is
CC BY 4.0; fonts are SIL OFL); their
licence files ship with the bundles, in `od/licenses/` and in each
`od/fonts/<id>/`.
