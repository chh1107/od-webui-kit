# Maintainer guide

How the builder works and how to change what it ships. Background and the
reasons behind these choices are in [design-notes.md](design-notes.md).

## Commands

```bash
python3 fetch.py               # pinned third-party repos and fonts into vendor/
python3 fetch.py --check       # status only; exit 1 if something is missing or off-pin
python3 fetch.py --latest      # compare pins with upstream (commits, font versions)
python3 build.py               # build dist/ from ../open-design (curation.toml [source])
python3 build.py --source PATH --out DIR
python3 build.py --strict      # exit 1 on any warning (useful in CI)
python3 build.py --install HOME  # also merge dist/terminal into a home directory
python3 -m unittest            # tests; set OD_SOURCE if Open Design is elsewhere
```

Requirements: Python ≥ 3.11 (standard library only) and git. Building the
image additionally needs Docker.

## Build pipeline

`build.py` → `odkit.package.build()` runs these steps in order:

1. **Craft rules:** copy `craft/*.md` (minus `FUTURE_SECTIONS.md`) to
   `od/craft/`.
2. **Design systems:** for each brand in `[design_systems].include`, the
   default brand and any bundle's `brands`, copy the files listed in
   `[design_systems].files`.
3. **Fonts:** for each fetched `[[font]]`, write `od/fonts/<id>/`
   (latin + latin-ext woff2, rewritten `font.css`, `LICENSE`). Then map each
   brand's `--font-display/body/mono` (first `:root` block) through
   `[font_substitutes]` and write `od/design-systems/<brand>/FONTS.md`.
   Unmapped non-system faces → warning.
4. **Companions:** copy each bundle's `companions` folder once to
   `od/companions/<id>/`, applying `[companion_excludes]`. For entries in
   `[companion_fonts]`, replace web-font `@import`s with local imports
   and copy the fonts next to the CSS file, renamed to the family names
   the companion uses.
5. **Deck framework:** `deckframework.extract()` → `od/frameworks/`.
   On failure the build warns and continues.
6. **Upstreams:** check every `[[upstream]]` checkout. Missing → warning
   and its bundles are skipped; wrong commit → warning, used anyway. Copy
   each licence to `od/licenses/<name>-LICENSE`.
7. **Extracts:** for each `[[extract]]`, copy the lines from the `start`
   heading up to (not including) `end` into `to`, with a provenance
   comment. A heading that isn't found → warning, file not written.
8. **Skills:** for every `[[bundle]]`, rewrite `SKILL.md` (below), copy the
   bundle folder (minus `exclude`, `AGENTS.md`, `CLAUDE.md`, `.DS_Store`,
   `node_modules`, `__pycache__`; symlinks are refused because Open WebUI
   rejects them), write `od-meta.json`, add the upstream `LICENSE` for
   third-party skills, and check Open WebUI limits.
9. **Glue:** copy every `glue/<skill>/` verbatim (re-targeting `/home/user`
   if `home` differs). A `[[glue]]` entry's `requires` paths must exist in
   the build output or the skill is skipped with a warning. Also ship
   `glue/system-prompt.md` → `openwebui/` and `glue/AGENTS.md` → `od/`.
10. **Catalog and metadata:** `od/CATALOG.md`, `od/STUDIO-MAP.md` (from
   `[[phase]]` and each skill's `phase`), `od/VERSION`,
   `openwebui/od-skills.zip`, `openwebui/prompts.json` (from
   `glue/prompts.toml`), `build-manifest.json`.

## What the rewriter does

`odkit/rewrite.py`, one `SKILL.md` at a time.

**Frontmatter.** Output keeps only `name` (`name_prefix` + bundle id, for
example `od-dashboard`) and `description` as a `|` block. The description
is the bundle's `description` override if set, else upstream
`en_description` / `description`, with "Trigger keywords: …" tails removed,
"the active DESIGN.md" reworded, up to 8 Latin-script triggers appended
(CJK triggers are dropped), and the whole thing capped at 1,024 characters.

**Runtime notes for Open Design bundles**, generated from `od:` metadata:

| Note | When |
|---|---|
| Skill files location | always |
| Path spellings (file tools vs shell) | always |
| Seed files: copy before editing | bundle has `assets/` |
| Design system (fixed brand) | bundle has `brands` |
| Design system (choose, else default) | `od.design_system.requires` true, or absent and mode isn't `utility`/`design-system` |
| Fonts (follow `FONTS.md`) | same condition; fixed-brand skills get it in the brand line |
| Design system: brings its own look | otherwise |
| Craft rules | `od.craft.requires` (missing slugs → warning) |
| Deck framework / deck runtime | `od.mode = deck`; generic skeleton unless the body mentions `assets/template.html` or the bundle has companions |
| Companion path mapping | bundle has `companions` |
| Output file (`output`, used instead of `index.html`) | always |
| Keep the project's history | always (also in upstream skills) |
| Earlier phases / build on the wireframe | always (which one depends on whether the output is `index.html`) |
| Ignore `<artifact>` | body contains `<artifact` |
| `data-od-id` optional | body contains `data-od-id` |
| Preview | always |
| Not available here | always |
| extra bullets | bundle `notes` |

**Runtime notes for third-party bundles** (`kind = "upstream"`) are
shorter: provenance, skill files, where work goes, the bundle's `notes`,
and "do the work of skills that aren't shipped yourself". Their bodies are
not rewritten at all.

**Body rewrites (Open Design bundles only):**

- `.od-skills/<id>/` → the skill's absolute folder.
- Companion references (`design-templates/<cid>/`, `../<cid>/`) → `od/companions/<cid>/`.
- Links to sibling bundles `](../<id>/…)` → the shipped skill, or plain
  text "(not included in this kit)".
- Links into Open Design `docs/` → plain text "(Open Design docs)".
- `design-systems/<brand>/` → `od/design-systems/<brand>/`.
- The "For skill authors reading this as a reference" appendix
  (saas-landing) is removed.

## Common changes

### Add or remove an Open Design bundle

Add a `[[bundle]]` with `id` (folder name), `kind` (`template` for
`design-templates/`, `skill` for `skills/`) and `category` (catalog group).
Optional: `description`, `companions`, `brands`, `exclude`, `notes`,
`output` (the file the skill writes; default from its phase, must be
unique enough not to collide with other phases' files). Then
build and test. The build test fails if a referenced kit path is missing.

Check first:

- `grep -n 'This catalogue entry advertises' SKILL.md`: stubs have no
  workflow; use the real upstream instead (next section).
- Is the description about the template's purpose? If it describes a demo
  topic, add a `description` override.
- `grep -nE '\.\./|design-templates/|OD_|od (media|research)' SKILL.md`:
  references to other bundles need `companions` or appear as "not
  included"; `od` CLI / media dependencies usually mean the bundle doesn't
  fit.

### Add a third-party skill

```toml
[[upstream]]
name = "myrepo"
repo = "https://github.com/owner/repo"
commit = "<full sha>"
# path = "vendor/myrepo"   # default
# license = "LICENSE"      # default

[[bundle]]
id = "my-skill"            # becomes od-my-skill
kind = "upstream"
upstream = "myrepo"
path = "skills/my-skill"   # folder containing SKILL.md
category = "…"
description = "…"           # recommended
exclude = ["evals/**"]
notes = ["**Adaptation:** …"]
```

Run `python3 fetch.py`, build, read the generated `SKILL.md` top to bottom
and write `notes` for anything that assumes another harness: git commits,
sub-agents, other skills from the same repo, special CLIs or paths such as
`.agents/product-marketing.md`.

### Extract a section instead of shipping a skill

When an upstream skill isn't portable but contains good plain-Markdown
material, add an `[[extract]]` (`upstream`, `file`, `start` and optional
`end` heading lines, matched exactly after trimming; `to` relative to the
terminal root). Write a hand-written skill in `glue/` that uses it, and
declare the dependency:

```toml
[[glue]]
name = "od-my-audit"
category = "Research & review"
requires = ["od/references/myrepo/checklist.md"]
```

### Update a pin

`python3 fetch.py --latest`, put the new commit into the `[[upstream]]`
entry, `python3 fetch.py`, build, test, and read the diff of the generated
skills. If an extract heading changed upstream, the build warns and the
dependent glue skill is skipped until `start`/`end` are updated.

### Update Open Design

`git -C ../open-design pull`, build, test. Then read the warnings and
compare the generated tree with the previous one (keep the old `dist/`
aside and run `diff -r old-dist/terminal dist/terminal`).

### Phases and the studio map

- `[[phase]]` entries (`id`, `title`, `goal`, `output`, `builds_on`,
  `asks`) define the process; their order is the order in
  `STUDIO-MAP.md`.
- Every `[[bundle]]` needs `phase` (one id or a list); `[[glue]]` entries
  may set `phase` too (`"*"` = across all phases). Unknown or missing
  phases fail the config load.
- To rename or reorder phases, edit `[[phase]]` and update
  `glue/od-design-studio*/SKILL.md` (step 0 names the sequence),
  `glue/prompts.toml` (`phase` fields), and the phase tables in the
  student and teacher guides.
- The "cannot do" list is `STUDIO_LIMITS` in `odkit/package.py`.

### Evidence labels

`[[evidence_label]]` in `curation.toml` (`letter`, `name`, `meaning`,
`source`, `example`) → `od/LABELS.md` (`render_labels` in
`odkit/package.py`) and a summary in `STUDIO-MAP.md`. Skills, prompts and
the Persona model refer to `LABELS.md` and use `[L]` / `[L: source]`
with these letters only; `test_evidence_labels` fails on undefined
letters. The persona tool's label is `EVIDENCE_LABEL` in
`glue/tools/persona_lab.py` (S); change it there too if the scale changes.

### Persona lab

- `glue/od-persona-lab/` (Design Studio side), `glue/persona-system-prompt.md`
  (Persona model, shipped as `dist/openwebui/persona-system-prompt.md`) and
  `glue/tools/persona_lab.py` (shipped to `od/tools/`) belong together:
  the slot path (`personas/studies/<study>/slots/<persona>-rNN.md`), the
  run file layout and the answer block (`run`, `synthetic`, `mode`,
  `model_label`, `answers`) are shared contracts. `tests/test_persona_lab.py`
  covers planning, rotation, variation, stats, warnings and the prompt's
  paths.
- The study format is documented in the docstring of `persona_lab.py`.
- `glue/tools/` is copied to `od/tools/` verbatim (Python files are made
  executable); the tool uses only the standard library.

### Slash commands

`glue/prompts.toml` → `dist/openwebui/prompts.json`. Each `[[prompt]]` has
`command` (letters, digits, `-`, `_`; kit commands start with `od-`),
`name`, `phase` and `content`. Form fields use Open WebUI's syntax
`{{name | type:property=value:required}}`; `select` needs
`options=[…]` as a JSON list and a `default` that is one of the options.
Name the skill the prompt needs in backticks: the build test checks that
every named `od-*` skill exists.

### Fonts

- **Add a brand** whose tokens name a new non-system face: the build warns
  `no open substitute for …`. Add an entry to `[font_substitutes]`
  (case-insensitive family name → `font` id + `why`), adding a `[[font]]` if
  the substitute isn't shipped yet.
- **Add a font:** `[[font]]` with `id` (the Fontsource package name),
  `family` (exactly as in the package's CSS, variable fonts end in
  "Variable"), `package` (`@fontsource-variable/…` preferred, else
  `@fontsource/…` with `weights`), `version`. Only OFL families; check the
  package's `LICENSE`. Then `python3 fetch.py`.
- **Update fonts:** `python3 fetch.py --latest`, bump `version`, fetch, build.
- **Companion with CDN fonts:** add `[companion_fonts."<id>"]` with `file`
  and family → font id lines.
- **Subsets** are latin + latin-ext (`SUBSETS` in `odkit/fonts.py`).
  Classes in other scripts would need more subsets, and CJK fonts are large.

### Change brands, home directory or prefix

`[design_systems].include`, `[output].home`, `[output].name_prefix` in
`curation.toml`. Changing the prefix renames every skill, so update
references in `glue/` (they use `od-…` names).

### Edit the hand-written skills

`glue/od-design-studio/`, `glue/od-design-studio-de/`,
`glue/od-design-audit/`, `glue/system-prompt.md`, `glue/AGENTS.md`. They
are authored for `/home/user`; the build re-targets paths for another
`home`. Paths for file tools are absolute; paths inside shell commands use
`~/…` (see design notes §6.3; `test_shell_commands_use_tilde` enforces it). Follow Open WebUI's skill authoring standard (sections When to
Use, Prerequisites, How to Run, Quick Reference, Procedure, Pitfalls,
Verification; name tools in backticks; description ≤ 1,024 characters
ending in a period).

## Tests

| File | Covers | Needs |
|---|---|---|
| `tests/test_frontmatter.py` | YAML subset parser | nothing |
| `tests/test_rewrite.py` | descriptions, runtime notes, body rewrites, upstream profile, custom home | nothing |
| `tests/test_curation.py` | config validation (bundles, upstreams, extracts, phases), section extraction | nothing |
| `tests/test_fonts.py` | brand → substitute mapping, `FONTS.md`, subset filtering, integrity check, font config validation | nothing |
| `tests/test_build.py` | deck framework extraction and a full build: studio map (all phases, only built skills, no unphased skill), prompts.json (commands, named skills exist, field types), Open WebUI limits, Open Terminal parser parity, referenced paths exist, no `/home/user` in shell commands, no dangling links, ZIP layout, companions, upstream skills, extracts, fonts shipped and mapped, no font CDN in kit files, manifest | Open Design checkout (`OD_SOURCE`); upstream tests skip without `fetch.py` |

Build-level tests skip automatically when no Open Design checkout is found.

## Repository layout

```
curation.toml      what to ship
build.py           build CLI
fetch.py           upstream fetch CLI
odkit/             build library (frontmatter, curation, rewrite, deckframework, upstream, package)
glue/              hand-written skills, system prompt, AGENTS.md
deploy/            Dockerfile, install-kit.sh, entrypoint wrapper
docs/              design notes, maintainer guide, teacher setup, student guide
tests/             unittest suite
dist/, vendor/     generated, not committed
```
