# od-webui-kit

Packages a curated subset of [Open Design](https://github.com/nexu-io/open-design)
(skills, design templates, brand design systems, craft rules and the deck
framework) for an [Open WebUI](https://openwebui.com) +
[Open Terminal](https://github.com/open-webui/open-terminal) classroom. Students
prototype digital designs in a chat, and the AI builds real HTML in their
sandboxed terminal.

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

## Quick start

```bash
git clone https://github.com/nexu-io/open-design ../open-design
python3 build.py                 # → dist/
python3 -m unittest              # optional checks (needs the checkout)
docker build -f deploy/Dockerfile -t open-terminal-design .   # optional image
```

No dependencies beyond Python ≥ 3.11 (standard library only).

Then follow **[docs/teacher-setup.md](docs/teacher-setup.md)**. Hand
students **[docs/student-guide.md](docs/student-guide.md)** (English +
German).

## What's included (default curation)

- **42 skills**: web pages (landing, pricing, waitlist, FAQ, blog, docs),
  dashboards, mobile screens and flows, four wireframe styles, marketing
  (email, social carousel, e-guide), business documents (PRD, OKRs, finance
  report, DCF, meeting notes, onboarding plan, invoice, data report), six
  deck types, research and review skills, plus the two studio skills.
- **19 design systems**: neutral starters, well-known brands (Stripe,
  Notion, Airbnb, Apple, Duolingo, …) and `kami`.
- **All craft rules**, the deck skeleton and the deck framework rules.

Left out on purpose: media generation (needs API keys), Figma and GSAP
skills, Chinese-platform templates, and stub entries that only link to an
upstream repository. Edit `curation.toml` to change any of this.

## Layout

```
curation.toml        what to ship (bundles, brands, paths, description overrides)
build.py             CLI entry point
odkit/
  frontmatter.py     YAML-subset parser for SKILL.md (verified against PyYAML on all 540 upstream files)
  curation.py        config loading and validation
  rewrite.py         SKILL.md adaptation (runtime notes, path rewrites, descriptions)
  deckframework.py   evaluates the deck framework TypeScript constants
  package.py         terminal tree, catalog, Open WebUI zip, manifest
glue/                hand-written studio skills and model system prompt
deploy/              Open Terminal image with the kit baked in
docs/                teacher setup and student guide
tests/               unit tests + end-to-end build checks
```

## Build output

```
dist/
├── terminal/                     → copy/mount into the sandbox home (/home/user)
│   ├── .agents/skills/od-*/      skills (Open Terminal lists these automatically)
│   └── od/
│       ├── CATALOG.md
│       ├── design-systems/<brand>/{USAGE.md,DESIGN.md,tokens.css,components.*}
│       ├── craft/*.md
│       ├── frameworks/deck-skeleton.html, deck-framework.md
│       └── companions/html-ppt/  shared runtime for the html-ppt decks
├── openwebui/
│   ├── od-skills.zip             Workspace → Skills → Import (optional)
│   └── system-prompt.md
└── build-manifest.json           source commit, contents, warnings
```

## License

Apache-2.0 (see `LICENSE`, `NOTICE`). Packaged content belongs to the Open
Design contributors and, for some bundles, to their upstream authors; their
licence files ship with the bundles.
