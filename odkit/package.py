"""Assemble the build output: Open Terminal tree, Open WebUI zip, catalog, manifest."""

from __future__ import annotations

import fnmatch
import json
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import __version__, deckframework, frontmatter, rewrite
from .curation import Curation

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

    # -- deck framework -------------------------------------------------
    fw_dir = od_root / "frameworks"
    fw_dir.mkdir(parents=True, exist_ok=True)
    try:
        fw = deckframework.extract(src, cur.home)
        (fw_dir / "deck-skeleton.html").write_text(fw.skeleton_html, encoding="utf-8")
        (fw_dir / "deck-framework.md").write_text(fw.directive_md, encoding="utf-8")
    except deckframework.ExtractError as exc:
        report.warnings.append(f"deck framework extraction failed: {exc}")

    # -- skills -----------------------------------------------------------
    shipped = {b.id: f"{cur.name_prefix}{b.id}" for b in cur.bundles}
    for b in cur.bundles:
        bsrc = b.source_dir(src)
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
        )
        dst = skills_root / res.name
        copy_tree(bsrc, dst, b.exclude + ["SKILL.md"])
        (dst / "SKILL.md").write_text(res.skill_md, encoding="utf-8")
        (dst / "od-meta.json").write_text(
            json.dumps({"source": f"{b.kind}s/{b.id}", "frontmatter": res.od_meta}, indent=2, ensure_ascii=False, default=str)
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
            {"name": res.name, "source": b.id, "category": b.category, "mode": od.get("mode"), "description": res.description}
        )

    # -- glue skills (hand-written, shipped verbatim) --------------------------
    # Glue files are authored against the default home; re-target if configured.
    if glue_dir and glue_dir.is_dir():
        glue_entries = []
        for gdir in sorted(p for p in glue_dir.iterdir() if (p / "SKILL.md").is_file()):
            meta, _ = frontmatter.parse((gdir / "SKILL.md").read_text(encoding="utf-8"))
            name = meta.get("name") or gdir.name
            for f in copy_tree(gdir, skills_root / name, []):
                _retarget_home(f, cur.home)
            glue_entries.append(
                {"name": name, "source": "glue", "category": "Start here", "mode": "studio", "description": meta.get("description", "")}
            )
        report.skills[:0] = glue_entries
        prompt = glue_dir / "system-prompt.md"
        if prompt.is_file():
            (out / "openwebui").mkdir(parents=True, exist_ok=True)
            target = out / "openwebui" / "system-prompt.md"
            shutil.copy2(prompt, target)
            _retarget_home(target, cur.home)
        agents = glue_dir / "AGENTS.md"
        if agents.is_file():
            # Open WebUI injects ~/AGENTS.md of the terminal user into every chat.
            target = od_root / "AGENTS.md"
            shutil.copy2(agents, target)
            _retarget_home(target, cur.home)

    (od_root / "CATALOG.md").write_text(render_catalog(report, cur), encoding="utf-8")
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
        "warnings": report.warnings,
    }
    (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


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
        f"Use: read `{cur.home}/{cur.od_subdir}/design-systems/<brand>/USAGE.md`, `DESIGN.md` and `tokens.css`.",
        f"Default when the student has no preference: `{cur.default_design_system}`.",
        "",
        "## Craft rules (brand-agnostic)",
        "",
    ]
    lines += [f"- `{cur.home}/{cur.od_subdir}/craft/{c}.md`" for c in report.craft]
    lines += [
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
