"""Assemble the build output: Open Terminal tree, Open WebUI zip, catalog, manifest."""

from __future__ import annotations

import fnmatch
import json
import re
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import __version__, deckframework, fonts, frontmatter, rewrite, upstream
from .curation import Curation, Extract

# Open WebUI workspace skill limits (docs: Workspace > Skills > Supporting files)
OWUI_FILE_LIMIT = 10 * 1024 * 1024
OWUI_SKILL_LIMIT = 50 * 1024 * 1024
OWUI_FILES_PER_SKILL = 1000
# Open WebUI default "Skill Read Limit"
OWUI_READ_LIMIT = 20_000

ALWAYS_EXCLUDE = ["**/.DS_Store", "**/node_modules/**", "**/__pycache__/**", "AGENTS.md", "CLAUDE.md"]


@dataclass
class BuildReport:
    source_commit: str | None
    skills: list[dict] = field(default_factory=list)
    design_systems: list[str] = field(default_factory=list)
    craft: list[str] = field(default_factory=list)
    companions: list[str] = field(default_factory=list)
    upstreams: dict[str, dict] = field(default_factory=dict)
    fonts: dict[str, dict] = field(default_factory=dict)
    brand_fonts: dict[str, dict] = field(default_factory=dict)
    prompts: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _git_commit(path: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _excluded(rel: str, patterns: list[str]) -> bool:
    for pat in patterns:
        if fnmatch.fnmatch(rel, pat) or (pat.endswith("/**") and (rel == pat[:-3] or rel.startswith(pat[:-2]))):
            return True
    return False


def copy_tree(src: Path, dst: Path, exclude: list[str]) -> list[Path]:
    """Copy src -> dst, skipping excluded paths and refusing symlinks. Returns copied files."""
    copied: list[Path] = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src).as_posix()
        if _excluded(rel, ALWAYS_EXCLUDE + exclude):
            continue
        if path.is_symlink():
            raise RuntimeError(f"refusing to copy symlink {path} (Open WebUI import rejects links)")
        target = dst / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied.append(target)
    return copied


def _check_owui_limits(name: str, folder: Path, report: BuildReport) -> None:
    files = [p for p in folder.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    if len(files) > OWUI_FILES_PER_SKILL:
        report.warnings.append(f"{name}: {len(files)} files exceeds Open WebUI limit {OWUI_FILES_PER_SKILL}")
    if total > OWUI_SKILL_LIMIT:
        report.warnings.append(f"{name}: {total} bytes exceeds Open WebUI per-skill limit")
    for p in files:
        if p.stat().st_size > OWUI_FILE_LIMIT:
            report.warnings.append(f"{name}: {p.name} is larger than 10 MiB")


def build(cur: Curation, out: Path, *, glue_dir: Path | None = None, clean: bool = True) -> BuildReport:
    src = cur.source
    if not (src / "skills").is_dir() or not (src / "design-templates").is_dir():
        raise SystemExit(f"{src} does not look like an Open Design checkout")
    if clean and out.exists():
        shutil.rmtree(out)
    term = out / cur.terminal_root
    skills_root = term / cur.skills_subdir
    od_root = term / cur.od_subdir
    paths = rewrite.Paths(home=cur.home, od=cur.od_subdir, skills=cur.skills_subdir)
    report = BuildReport(source_commit=_git_commit(src))

    # -- craft ---------------------------------------------------------
    craft_dir = od_root / "craft"
    craft_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted((src / "craft").glob("*.md")):
        if f.name in ("FUTURE_SECTIONS.md",):
            continue
        if cur.craft_include != ["*"] and f.stem not in cur.craft_include and f.name != "README.md":
            continue
        shutil.copy2(f, craft_dir / f.name)
        if f.name != "README.md":
            report.craft.append(f.stem)
    available_craft = set(report.craft)

    # -- design systems -----------------------------------------------
    ds_root = od_root / "design-systems"
    for brand in cur.all_design_systems():
        bdir = src / "design-systems" / brand
        if not (bdir / "DESIGN.md").is_file():
            report.warnings.append(f"design system {brand} not found; skipped")
            continue
        (ds_root / brand).mkdir(parents=True, exist_ok=True)
        for name in cur.design_system_files:
            if (bdir / name).is_file():
                shutil.copy2(bdir / name, ds_root / brand / name)
        report.design_systems.append(brand)

    # -- fonts -----------------------------------------------------------
    fonts_root = od_root / "fonts"
    shipped_fonts: set[str] = set()
    for font in cur.fonts.values():
        if fonts.status(cur, font) == "missing":
            report.warnings.append(f"font {font.id} not fetched; run `python3 fetch.py`")
            continue
        try:
            sf = fonts.build_font(cur, font, fonts_root)
        except fonts.FontError as exc:
            report.warnings.append(f"font {font.id}: {exc}")
            continue
        shipped_fonts.add(font.id)
        report.fonts[font.id] = {"family": font.family, "package": f"{font.package}@{font.version}", "files": len(sf.files), "licence": sf.licence}
    for brand in report.design_systems:
        tokens = src / "design-systems" / brand / "tokens.css"
        if not tokens.is_file():
            continue
        maps = fonts.map_brand(tokens.read_text(encoding="utf-8"), cur)
        for m in maps:
            if m.font_id and m.font_id not in shipped_fonts:
                report.warnings.append(f"{brand}: substitute font {m.font_id} for {m.brand_face} not shipped; dropped from FONTS.md")
                m.font_id, m.why = None, ""
            elif not m.font_id and m.brand_face:
                report.warnings.append(f"{brand}: no open substitute for {m.role} face {m.brand_face!r} (add one to [font_substitutes])")
        (ds_root / brand / "FONTS.md").write_text(
            fonts.render_fonts_md(brand, maps, cur, cur.home, cur.od_subdir), encoding="utf-8"
        )
        report.brand_fonts[brand] = {m.role: m.font_id for m in maps}

    # -- companions ------------------------------------------------------
    for cid in cur.companions():
        csrc = src / "design-templates" / cid
        if not csrc.is_dir():
            csrc = src / "skills" / cid
        if not csrc.is_dir():
            report.warnings.append(f"companion {cid} not found")
            continue
        copy_tree(csrc, od_root / "companions" / cid, cur.companion_excludes.get(cid, []))
        report.companions.append(cid)
        if cid in cur.companion_fonts:
            localize_companion_fonts(od_root / "companions" / cid, cur.companion_fonts[cid], shipped_fonts, cur, report)

    # -- deck framework -------------------------------------------------
    fw_dir = od_root / "frameworks"
    fw_dir.mkdir(parents=True, exist_ok=True)
    try:
        fw = deckframework.extract(src, cur.home)
        (fw_dir / "deck-skeleton.html").write_text(fw.skeleton_html, encoding="utf-8")
        (fw_dir / "deck-framework.md").write_text(fw.directive_md, encoding="utf-8")
    except deckframework.ExtractError as exc:
        report.warnings.append(f"deck framework extraction failed: {exc}")

    # -- third-party upstreams -------------------------------------------------
    usable_upstreams: set[str] = set()
    for up in cur.upstreams.values():
        st = upstream.status(up)
        if st == "missing":
            report.warnings.append(f"upstream {up.name} not fetched ({up.path}); run `python3 fetch.py` — its bundles are skipped")
            continue
        if st != "ok":
            report.warnings.append(f"upstream {up.name} is at {st.split(':', 1)[1][:10]}, pinned {up.commit[:10]}; run `python3 fetch.py`")
        usable_upstreams.add(up.name)
        report.upstreams[up.name] = {"repo": up.repo, "commit": upstream.head(up.path), "pinned": up.commit}
        lic = up.path / up.license
        if lic.is_file():
            (od_root / "licenses").mkdir(parents=True, exist_ok=True)
            shutil.copy2(lic, od_root / "licenses" / f"{up.name}-{lic.name}")
        else:
            report.warnings.append(f"upstream {up.name}: licence file {up.license} not found")
    for ex in cur.extracts:
        if ex.upstream not in usable_upstreams:
            continue
        try:
            text = extract_section(cur.upstreams[ex.upstream].path / ex.file, ex)
        except ValueError as exc:
            report.warnings.append(f"extract {ex.to}: {exc}")
            continue
        target = term / ex.to
        target.parent.mkdir(parents=True, exist_ok=True)
        up = cur.upstreams[ex.upstream]
        target.write_text(
            f"<!-- Extracted by od-webui-kit from {up.repo} {ex.file} @ {up.commit[:10]} "
            f"(section \"{ex.start}\"). Licence: {cur.od_subdir}/licenses/{up.name}-{up.license}. -->\n\n"
            + text.rstrip()
            + "\n",
            encoding="utf-8",
        )

    # -- skills -----------------------------------------------------------
    bundles = [b for b in cur.bundles if b.kind != "upstream" or b.upstream in usable_upstreams]
    shipped = {b.id: f"{cur.name_prefix}{b.id}" for b in bundles}
    for b in bundles:
        bsrc = b.source_dir(src, cur.upstreams)
        if not (bsrc / "SKILL.md").is_file():
            report.warnings.append(f"{b.id}: no SKILL.md at {bsrc}; skipped")
            continue
        text = (bsrc / "SKILL.md").read_text(encoding="utf-8")
        res = rewrite.rewrite(
            text,
            bundle_id=b.id,
            paths=paths,
            name_prefix=cur.name_prefix,
            description_override=b.description,
            available_craft=available_craft,
            companions=b.companions,
            brands=b.brands,
            default_design_system=cur.default_design_system,
            has_assets=(bsrc / "assets").is_dir(),
            shipped=shipped,
            origin=b.origin(cur.upstreams) if b.kind == "upstream" else None,
            extra_notes=b.notes,
            output=b.output,
        )
        dst = skills_root / res.name
        dst.mkdir(parents=True, exist_ok=True)
        copy_tree(bsrc, dst, b.exclude + ["SKILL.md"])
        if b.kind == "upstream":
            up = cur.upstreams[b.upstream]  # type: ignore[index]
            if (up.path / up.license).is_file() and not (dst / "LICENSE").exists():
                shutil.copy2(up.path / up.license, dst / "LICENSE")
        (dst / "SKILL.md").write_text(res.skill_md, encoding="utf-8")
        (dst / "od-meta.json").write_text(
            json.dumps({"source": b.origin(cur.upstreams), "frontmatter": res.od_meta}, indent=2, ensure_ascii=False, default=str)
            + "\n",
            encoding="utf-8",
        )
        report.warnings += res.warnings
        if len(res.skill_md) > OWUI_READ_LIMIT:
            report.warnings.append(
                f"{res.name}: SKILL.md is {len(res.skill_md)} chars (> {OWUI_READ_LIMIT} default read limit; model will page)"
            )
        _check_owui_limits(res.name, dst, report)
        od = res.od_meta.get("od") or {}
        report.skills.append(
            {"name": res.name, "source": b.origin(cur.upstreams), "category": b.category, "phase": b.phase,
             "mode": od.get("mode"), "description": res.description}
        )

    # -- glue skills (hand-written, shipped verbatim) --------------------------
    # Glue files are authored against the default home; re-target if configured.
    if glue_dir and glue_dir.is_dir():
        glue_entries = []
        for gdir in sorted(p for p in glue_dir.iterdir() if (p / "SKILL.md").is_file()):
            meta, _ = frontmatter.parse((gdir / "SKILL.md").read_text(encoding="utf-8"))
            name = meta.get("name") or gdir.name
            needs = [term / rel for rel in cur.glue_requires.get(name, [])]
            missing = [str(p.relative_to(term)) for p in needs if not p.exists()]
            if missing:
                report.warnings.append(f"{name}: skipped, missing {', '.join(missing)} (run `python3 fetch.py`)")
                continue
            for f in copy_tree(gdir, skills_root / name, []):
                _retarget_home(f, cur.home)
            category = cur.glue_categories.get(name, "Start here")
            entry = {"name": name, "source": "glue", "category": category, "phase": cur.glue_phases.get(name, []),
                     "mode": "studio", "description": meta.get("description", "")}
            if category == "Start here":
                glue_entries.append(entry)
            else:
                report.skills.append(entry)
        report.skills[:0] = glue_entries
        prompt = glue_dir / "system-prompt.md"
        if prompt.is_file():
            (out / "openwebui").mkdir(parents=True, exist_ok=True)
            target = out / "openwebui" / "system-prompt.md"
            shutil.copy2(prompt, target)
            _retarget_home(target, cur.home)
        prompts_toml = glue_dir / "prompts.toml"
        if prompts_toml.is_file():
            prompts = load_prompts(prompts_toml, cur)
            text = json.dumps(prompts, indent=2, ensure_ascii=False) + "\n"
            if cur.home != "/home/user":
                text = text.replace("/home/user/", cur.home.rstrip("/") + "/")
            (out / "openwebui").mkdir(parents=True, exist_ok=True)
            (out / "openwebui" / "prompts.json").write_text(text, encoding="utf-8")
            report.prompts = [p["command"] for p in prompts]
        persona_prompt = glue_dir / "persona-system-prompt.md"
        if persona_prompt.is_file():
            (out / "openwebui").mkdir(parents=True, exist_ok=True)
            target = out / "openwebui" / "persona-system-prompt.md"
            shutil.copy2(persona_prompt, target)
            _retarget_home(target, cur.home)
        tools_dir = glue_dir / "tools"
        if tools_dir.is_dir():
            for f in copy_tree(tools_dir, od_root / "tools", []):
                f.chmod(0o755 if f.suffix == ".py" else 0o644)
        agents = glue_dir / "AGENTS.md"
        if agents.is_file():
            # Open WebUI injects ~/AGENTS.md of the terminal user into every chat.
            target = od_root / "AGENTS.md"
            shutil.copy2(agents, target)
            _retarget_home(target, cur.home)

    (od_root / "CATALOG.md").write_text(render_catalog(report, cur), encoding="utf-8")
    if cur.evidence_labels:
        (od_root / "LABELS.md").write_text(render_labels(cur), encoding="utf-8")
    if cur.phases:
        (od_root / "STUDIO-MAP.md").write_text(render_studio_map(report, cur), encoding="utf-8")
        for s in report.skills:
            if not s.get("phase"):
                report.warnings.append(f"{s['name']}: no phase; missing from STUDIO-MAP.md")
    (od_root / "VERSION").write_text(
        f"od-webui-kit {__version__}\nopen-design {report.source_commit or 'unknown'}\n", encoding="utf-8"
    )

    # -- Open WebUI import zip ----------------------------------------------
    owui = out / "openwebui"
    owui.mkdir(parents=True, exist_ok=True)
    write_skills_zip(skills_root, owui / "od-skills.zip")

    manifest = {
        "kit_version": __version__,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "open_design_commit": report.source_commit,
        "skills": report.skills,
        "design_systems": report.design_systems,
        "craft": report.craft,
        "companions": report.companions,
        "upstreams": report.upstreams,
        "fonts": report.fonts,
        "brand_fonts": report.brand_fonts,
        "prompts": report.prompts,
        "warnings": report.warnings,
    }
    (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


_IMPORT_RE = re.compile(r"""@import\s+url\(\s*['"]?(https?://[^'")]+)['"]?\s*\)\s*;""")


def localize_companion_fonts(cdir: Path, spec: dict, shipped: set[str], cur: Curation, report: BuildReport) -> None:
    """Replace web-font @imports in a companion CSS file with local font.css imports.

    The companion keeps working when its assets are copied into a project
    together with the referenced font folders (`fonts/<id>/`, next to the
    copied CSS file's folder).
    """
    target = cdir / spec["file"]
    if not target.is_file():
        report.warnings.append(f"companion font file {target} not found")
        return
    css = target.read_text(encoding="utf-8")
    families = {k.lower(): v for k, v in spec["families"].items()}
    used: list[tuple[str, str]] = []
    dropped: list[str] = []

    def repl(m: re.Match[str]) -> str:
        url = m.group(1)
        fams = [unquote(f.split(":")[0]).replace("+", " ") for f in re.findall(r"family=([^&]+)", url)]
        out = []
        for fam in fams:
            fid = families.get(fam.lower())
            if fid and fid in shipped:
                if (fid, fam) not in used:
                    used.append((fid, fam))
                out.append(f"@import url('fonts/{fid}/font.css'); /* {fam} — local, was {urlparse(url).netloc} */")
            else:
                dropped.append(fam)
                out.append(f"/* {fam}: CDN import removed; falls back to the next family in the stack */")
        return "\n".join(out)

    new = _IMPORT_RE.sub(repl, css)
    if new == css:
        return
    target.write_text(new, encoding="utf-8")
    fonts_dir = target.parent / "fonts"
    for fid, fam in used:
        dst = fonts_dir / fid
        shutil.copytree(cdir.parents[1] / "fonts" / fid, dst, dirs_exist_ok=True)
        # The companion's CSS asks for the family by its original name ('Inter'),
        # the shipped font.css declares Fontsource's ('Inter Variable').
        face_css = dst / "font.css"
        face_css.write_text(
            face_css.read_text(encoding="utf-8")
            .replace(f"font-family: '{cur.fonts[fid].family}';", f"font-family: '{fam}';")
            .replace(f"use font-family: '{cur.fonts[fid].family}'.", f"use font-family: '{fam}' (renamed for html-ppt)."),
            encoding="utf-8",
        )
    report.warnings += [f"{cdir.name}: no shipped font for {fam!r}; system fallback" for fam in dropped if not re.search(r"\b(SC|TC|JP|KR)\b", fam)]


def extract_section(path: Path, ex: Extract) -> str:
    """Return the lines from the heading line ``ex.start`` up to (not including) ``ex.end``."""
    if not path.is_file():
        raise ValueError(f"{path} not found")
    lines = path.read_text(encoding="utf-8").splitlines()
    try:
        i = next(n for n, line in enumerate(lines) if line.strip() == ex.start.strip())
    except StopIteration:
        raise ValueError(f"start heading {ex.start!r} not found in {path.name}") from None
    j = len(lines)
    if ex.end:
        try:
            j = next(n for n in range(i + 1, len(lines)) if lines[n].strip() == ex.end.strip())
        except StopIteration:
            raise ValueError(f"end heading {ex.end!r} not found after start in {path.name}") from None
    return "\n".join(lines[i:j])


_COMMAND_RE = re.compile(r"^[a-zA-Z0-9_-]+$")
_FIELD_RE = re.compile(r"\{\{\s*([a-zA-Z_][\w]*)\s*(?:\|[^}]*)?\}\}")


def load_prompts(path: Path, cur: Curation) -> list[dict]:
    """Read glue/prompts.toml into Open WebUI's prompt import format."""
    import tomllib

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    out, seen = [], set()
    phase_ids = {p.id for p in cur.phases} | {"*"}
    for raw in data.get("prompt", []):
        cmd, name, content = raw.get("command", ""), raw.get("name", ""), raw.get("content", "")
        if not _COMMAND_RE.match(cmd):
            raise ValueError(f"prompt {cmd!r}: command may only contain letters, digits, - and _")
        if cmd in seen:
            raise ValueError(f"prompt {cmd!r} listed twice")
        if not name or not content.strip():
            raise ValueError(f"prompt {cmd!r}: name and content are required")
        if raw.get("phase") and raw["phase"] not in phase_ids:
            raise ValueError(f"prompt {cmd!r}: unknown phase {raw['phase']!r}")
        seen.add(cmd)
        out.append({"command": cmd, "name": name, "content": content.strip()})
    return out


def _retarget_home(path: Path, home: str) -> None:
    if home == "/home/user" or path.suffix not in {".md", ".html", ".txt"}:
        return
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("/home/user/", home.rstrip("/") + "/"), encoding="utf-8")


def write_skills_zip(skills_root: Path, target: Path) -> None:
    """Multi-skill ZIP: one top-level folder per skill, each with SKILL.md at its root."""
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for skill in sorted(p for p in skills_root.iterdir() if p.is_dir()):
            for f in sorted(skill.rglob("*")):
                if f.is_file():
                    zf.write(f, f"{skill.name}/{f.relative_to(skill).as_posix()}")


# What the studio can't do. Shown in STUDIO-MAP.md so the agent (and students)
# don't over-promise. Keep in sync with what the kit really ships.
STUDIO_LIMITS = [
    "No live backend, database, login or real form submissions: prototypes are self-contained HTML/CSS/JS and interactions are simulated.",
    "No image, video or audio generation: visuals are built with CSS, SVG and labelled placeholders, or with images the student uploads.",
    "No real users: the studio prepares tests and analyses notes, but the student runs the sessions (`od-test-plan`). Persona interviews (`od-persona-lab`, run in the Persona model) are synthetic evidence: always labelled, counted across separate runs, and kept apart from real participants.",
    "No invented facts: market sizes, quotes and traction figures need a source and an evidence label; demo values are tagged `[example]`.",
    "No brand fonts: proprietary typefaces are replaced by open look-alikes (see each brand's `FONTS.md`).",
]


def render_labels(cur: Curation) -> str:
    """od/LABELS.md: the course's evidence scale and how every skill applies it."""
    letters = [l.letter for l in cur.evidence_labels]
    lines = [
        "# Evidence labels",
        "",
        "Every claim, quote and result in a student's project files carries one of",
        "these labels, so anyone can see where it comes from. They are the labels",
        "the students learned in class; use exactly these letters.",
        "",
        "| Label | Name | Meaning | Name the source |",
        "|---|---|---|---|",
    ]
    for l in cur.evidence_labels:
        src = l.source or "no source needed"
        lines.append(f"| **{l.letter}** | {l.name} | {l.meaning} | {src} |")
    lines += ["", "Examples:", ""]
    lines += [f"- {l.example}" for l in cur.evidence_labels if l.example]
    lines += [
        "",
        "## Rules",
        "",
        f"1. **Format:** `[{letters[0]}]`, or `[L: source]` for labels that name a source,",
        "   for example `[" + next((l.letter for l in cur.evidence_labels if l.source), "S") + ": …]`. Put the label right after the claim.",
        "2. **Pick the label of the actual source**, not the one you wish it had. Anything",
        "   the team believes without a source is an assumption. Findings and judgements",
        "   produced by an AI (persona runs, audits, ratings, summaries) are synthetic.",
        "   A claim you can't source is not upgraded because it sounds plausible.",
        "3. **Never merge levels.** Count and report each label separately, side by side:",
        "   `Desirability: R 3 of 5 · S 4 of 6 runs · I 2 of 3 team members`. Don't add",
        "   them up, average them or turn them into one score.",
        "4. **Say which levels support a decision.** In concepts, test findings and the",
        "   pitch, every key claim shows its labels; a decision backed only by assumptions",
        "   or synthetic evidence says so.",
        "5. **Counts, not percentages,** for small samples (\"3 of 5\"), with the sample",
        "   named.",
        "6. **Never invent a source.** No made-up quotes, participants, studies or numbers.",
        "",
        "## Not evidence labels",
        "",
        "- **Who had an idea** (in `ideas.md`, `concepts.md`) goes in an *Origin* column:",
        "  `team`, `AI` or `team + AI`. Origin says who proposed it, not how well it is",
        "  supported, so it never uses the letters above.",
        "- **`[example]`** marks invented demo values in prototypes and decks",
        "  (\"1,200 users [example]\"). They are placeholders, not claims.",
        "- **`[NEED: …]`** (copywriting) marks a claim that needs proof before it can stay.",
        "- **`[Persona: …]`, `[Setup]`, `[Moderator]`, `[Saved]`** in Persona chats show who",
        "  is speaking.",
        "",
    ]
    return "\n".join(lines)


def _short(desc: str, n: int = 200) -> str:
    d = desc.split(" Triggers:")[0].replace("|", "\\|").strip()
    return d if len(d) <= n else d[: n - 3].rsplit(" ", 1)[0] + "…"


def render_studio_map(report: BuildReport, cur: Curation) -> str:
    """The studio's process map: phases, what each produces, which skills help."""
    home = cur.home.rstrip("/")
    by_phase: dict[str, list[dict]] = {}
    for s in report.skills:
        for ph in s.get("phase") or []:
            by_phase.setdefault(ph, []).append(s)
    lines = [
        "# Design Studio map",
        "",
        "The studio supports a design project from a framed challenge to a pitch.",
        "Each phase leaves one file in the student's project folder",
        f"(`{home}/projects/<slug>/`), and the next phase builds on it. Students can",
        "enter at any phase; ask which file they already have.",
        "",
        "**Agent:** when a student asks what you can do, answer from this map",
        "(phases, example requests, outputs, limits) instead of listing skills or",
        "file names. After finishing a step, name the next phase and one request",
        "that would start it.",
        "",
        "## Overview",
        "",
        "| # | Phase | Goal | Leaves behind |",
        "|---|---|---|---|",
    ]
    for i, ph in enumerate(cur.phases, 1):
        lines.append(f"| {i} | **{ph.title}** | {ph.goal} | `{ph.output}` |")
    for i, ph in enumerate(cur.phases, 1):
        lines += ["", f"## {i}. {ph.title}", "", ph.goal, ""]
        if ph.builds_on:
            lines.append("**Builds on:** " + ", ".join(f"`{f}`" for f in ph.builds_on))
        lines.append(f"**Leaves behind:** `{ph.output}`")
        lines += ["", "**Ask for example:**", ""]
        lines += [f"- “{a}”" for a in ph.asks]
        skills = by_phase.get(ph.id, [])
        if skills:
            lines += ["", "**Skills:**", "", "| Skill | Use it for |", "|---|---|"]
            lines += [f"| `{s['name']}` | {_short(s['description'])} |" for s in skills]
    general = by_phase.get("*", [])
    if general:
        lines += ["", "## Across all phases", ""]
        lines += [f"- `{s['name']}`: {_short(s['description'], 160)}" for s in general]
    if cur.evidence_labels:
        lines += ["", "## Evidence labels", "",
                  "Claims and results in project files carry the course's evidence labels "
                  f"(details: `{home}/{cur.od_subdir}/LABELS.md`):", ""]
        lines += [f"- **{l.letter}** {l.name}: {l.meaning}" for l in cur.evidence_labels]
        lines += ["", "Levels are reported side by side, never merged. Who had an idea is a separate *Origin* (team / AI)."]
    lines += [
        "",
        "## Good habits",
        "",
        "- Keep one project folder per challenge and let each phase write its file there.",
        "- Ask for the edge states (empty, loading, error, success) in prototypes: reviewers probe them.",
        "- Ask “why?” about any design decision; the reasoning is part of the work.",
        "",
        "## What the studio cannot do",
        "",
    ]
    lines += [f"- {x}" for x in STUDIO_LIMITS]
    lines += ["", f"Full list of skills, brands, fonts and frameworks: `{home}/{cur.od_subdir}/CATALOG.md`.", ""]
    return "\n".join(lines)


def render_catalog(report: BuildReport, cur: Curation) -> str:
    lines = [
        "# Design Studio catalog",
        "",
        "Everything available in this sandbox. Skills live in `" + cur.home + "/"
        + cur.skills_subdir
        + "/<name>/`; design systems, craft rules and frameworks live in `" + cur.home + "/"
        + cur.od_subdir
        + "/`.",
        "",
        f"Packaged from Open Design `{(report.source_commit or 'unknown')[:10]}`.",
        "",
        f"For the process (which phase, what comes next) see `{cur.home}/{cur.od_subdir}/STUDIO-MAP.md`; "
        f"for evidence labels, `{cur.home}/{cur.od_subdir}/LABELS.md`.",
        "",
        "## Skills (pick one per artifact)",
        "",
    ]
    by_cat: dict[str, list[dict]] = {}
    for s in report.skills:
        by_cat.setdefault(s["category"], []).append(s)
    for cat, items in by_cat.items():
        lines += [f"### {cat}", "", "| Skill | What it makes |", "|---|---|"]
        for s in items:
            desc = s["description"].split(" Triggers:")[0].replace("|", "\\|")
            if len(desc) > 220:
                desc = desc[:217].rsplit(" ", 1)[0] + "…"
            lines.append(f"| `{s['name']}` | {desc} |")
        lines.append("")
    lines += ["## Design systems (brands)", "", "| Folder | Category | Summary |", "|---|---|---|"]
    for brand in report.design_systems:
        category, summary = _brand_summary(cur.source / "design-systems" / brand)
        lines.append(f"| `{brand}` | {category} | {summary} |")
    lines += [
        "",
        f"Use: read `{cur.home}/{cur.od_subdir}/design-systems/<brand>/USAGE.md`, `DESIGN.md`, `tokens.css` and `FONTS.md`.",
        f"Default when the student has no preference: `{cur.default_design_system}`.",
        "",
        "## Craft rules (brand-agnostic)",
        "",
    ]
    lines += [f"- `{cur.home}/{cur.od_subdir}/craft/{c}.md`" for c in report.craft]
    lines += [
        "",
        "## Fonts (open licence, shipped)",
        "",
        "Brand faces are not installed and mostly proprietary; each brand's `FONTS.md` names the open",
        f"substitute to load from `{cur.home}/{cur.od_subdir}/fonts/<id>/` (copy the folder, link `font.css`).",
        "",
        "| Folder | Family | Package |",
        "|---|---|---|",
        *[f"| `{fid}` | {info['family']} | `{info['package']}` |" for fid, info in report.fonts.items()],
        "",
        "## Frameworks",
        "",
        f"- `{cur.home}/{cur.od_subdir}/frameworks/deck-skeleton.html` — fixed 1920×1080 deck scaffold",
        f"- `{cur.home}/{cur.od_subdir}/frameworks/deck-framework.md` — rules for using it",
        "",
    ]
    return "\n".join(lines)


def _brand_summary(bdir: Path) -> tuple[str, str]:
    category, summary = "", ""
    mf = bdir / "manifest.json"
    if mf.is_file():
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
            category = data.get("category", "")
        except json.JSONDecodeError:
            pass
    design = bdir / "DESIGN.md"
    if design.is_file():
        for line in design.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not category and s.startswith("> Category:"):
                category = s.split(":", 1)[1].strip()
            if s and not s.startswith(("#", ">", "<!--", "|", "-", "*")):
                summary = s
                break
    if len(summary) > 140:
        summary = summary[:137].rsplit(" ", 1)[0] + "…"
    return category.replace("|", "/"), summary.replace("|", "/")
