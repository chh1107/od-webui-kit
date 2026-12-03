"""Turn an Open Design SKILL.md into one that works in Open WebUI + Open Terminal.

Strategy: leave the upstream workflow body intact (it is the valuable part)
and prepend a generated "Runtime notes" block that re-creates what the Open
Design daemon used to do around it: load the design system and craft rules,
define where output goes, and override OD-only conventions such as
``<artifact>`` blocks or ``data-od-id`` comment-mode tags. A handful of
in-body path rewrites keep relative references working after relocation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from . import frontmatter

DESCRIPTION_LIMIT = 1024


@dataclass
class Paths:
    """Where things live inside a student's sandbox.

    Two spellings, because Open Terminal treats them differently:

    * File tools (``read_file``, ``write_file``, …) do not expand ``~``, so
      they get absolute paths under ``home`` (default ``/home/user``). In
      multi-user mode the file tools rewrite ``/home/user/...`` to the
      requesting student's home.
    * Shell commands (``run_command``) run as the student via ``sudo -u``
      and get no such rewrite; there ``/home/user`` is another (locked)
      account. Shell commands therefore use ``~/...``, which bash expands to
      the real home in every mode. See ``sh()``.
    """

    home: str = "/home/user"
    od: str = "od"
    skills: str = ".agents/skills"

    def _abs(self, rel: str) -> str:
        return f"{self.home.rstrip('/')}/{rel}"

    def skill_dir(self, name: str) -> str:
        return self._abs(f"{self.skills}/{name}")

    def design_systems(self) -> str:
        return self._abs(f"{self.od}/design-systems")

    def craft(self, slug: str) -> str:
        return self._abs(f"{self.od}/craft/{slug}.md")

    def companion(self, cid: str) -> str:
        return self._abs(f"{self.od}/companions/{cid}")

    def frameworks(self) -> str:
        return self._abs(f"{self.od}/frameworks")

    def fonts(self) -> str:
        return self._abs(f"{self.od}/fonts")

    def catalog(self) -> str:
        return self._abs(f"{self.od}/CATALOG.md")

    def projects(self) -> str:
        return self._abs("projects")

    def sh(self, path: str) -> str:
        """The shell spelling of a path produced by this class (``~/…``)."""
        root = self.home.rstrip("/")
        if path == root:
            return "~"
        if path.startswith(root + "/"):
            return "~" + path[len(root):]
        return path


@dataclass
class RewriteResult:
    name: str
    description: str
    skill_md: str
    od_meta: dict[str, Any]
    warnings: list[str] = field(default_factory=list)


def _clean_description(meta: dict[str, Any], override: str | None) -> str:
    raw = override or meta.get("en_description") or meta.get("description") or ""
    text = " ".join(str(raw).split())
    # Drop "Trigger keywords: ..." tails; triggers are re-added compactly below.
    text = re.sub(r"\s*Trigger(?: keywords)?:.*$", "", text).strip()
    text = text.replace("the active DESIGN.md", "the chosen design system")
    if text and text[-1] not in ".!?":
        text += "."
    return text


def _triggers(meta: dict[str, Any]) -> list[str]:
    out = []
    for t in meta.get("triggers") or []:
        s = str(t).strip()
        # Keep ASCII/Latin triggers; CJK triggers don't help an EN/DE classroom.
        if s and not re.search(r"[\u3000-\u9fff\uac00-\ud7af]", s) and s not in out:
            out.append(s)
    return out[:8]


def build_description(meta: dict[str, Any], override: str | None) -> str:
    base = _clean_description(meta, override)
    trig = _triggers(meta)
    if trig and not override:
        tail = " Triggers: " + ", ".join(trig) + "."
        if len(base) + len(tail) <= DESCRIPTION_LIMIT:
            base += tail
    if len(base) > DESCRIPTION_LIMIT:
        cut = base[: DESCRIPTION_LIMIT - 1]
        cut = cut[: cut.rfind(" ")] if " " in cut else cut
        base = cut.rstrip(",;: ") + "…"
    return base


def _yaml_block(s: str) -> str:
    """A YAML literal block. Unlike quoted scalars it needs no escaping, so
    Open Terminal's minimal frontmatter parser (quotes stripped, escapes kept)
    and full YAML parsers read the same text. Plain `|` on purpose: Open
    Terminal only recognises bare `|` and `>` headers."""
    return "|\n" + "\n".join("  " + line for line in s.splitlines())


_ARTIFACT_RE = re.compile(r"<artifact\b", re.I)
_DATA_OD_ID_RE = re.compile(r"data-od-id", re.I)


def runtime_notes(
    *,
    bundle_id: str,
    name: str,
    meta: dict[str, Any],
    body: str,
    paths: Paths,
    available_craft: set[str],
    companions: list[str],
    brands: list[str],
    default_design_system: str,
    has_assets: bool,
    output: str = "index.html",
) -> tuple[str, list[str]]:
    od = meta.get("od") or {}
    mode = str(od.get("mode") or "prototype")
    ds = od.get("design_system") or {}
    ds_requires = ds.get("requires", None)
    # Open Design defaults `requires` to true when absent; functional
    # (utility / design-system mode) skills only get brand context when they opt in.
    if ds_requires is None:
        uses_ds = mode not in {"utility", "design-system"}
    else:
        uses_ds = bool(ds_requires)
    craft = [str(c) for c in ((od.get("craft") or {}).get("requires") or [])]
    warnings: list[str] = []

    lines = [
        "## Runtime notes (Open WebUI + Open Terminal)",
        "",
        "> This skill was packaged from Open Design for a chat + terminal setup. "
        "These notes override the workflow below wherever they conflict. "
        "For the overall studio workflow see the `od-design-studio` skill.",
        "",
        f"- **Skill files:** `{paths.skill_dir(name)}/`. Paths in the workflow such as "
        "`assets/…`, `references/…` or `example.html` are relative to that folder. "
        "Read them with the file tools (`read_file`) or `run_command` (`cat`, `ls`; pass `wait` so output comes back).",
        f"- **Paths:** file tools take the absolute form (`{paths.home.rstrip('/')}/…`); in `run_command` write `~/…` "
        "instead, because shell commands run as the student and the absolute form may point at another account.",
    ]
    if has_assets:
        lines.append(
            "- **Seed files:** copy seeds into the project folder before editing, without overwriting "
            f"(`cp -n {paths.sh(paths.skill_dir(name))}/assets/template.html {paths.sh(paths.projects())}/<slug>/{output}`); "
            "never edit the skill folder itself."
        )

    if brands:
        for brand in brands:
            lines.append(
                f"- **Design system (fixed):** this skill always uses `{brand}`. Read "
                f"`{paths.design_systems()}/{brand}/DESIGN.md`, `tokens.css` and `FONTS.md` before building, "
                "and load the open fonts `FONTS.md` lists."
            )
    elif uses_ds:
        lines.append(
            "- **Design system:** if the student named a brand/design system, read "
            f"`{paths.design_systems()}/<brand>/USAGE.md`, `DESIGN.md` and `tokens.css` "
            f"before building (list brands with `ls {paths.sh(paths.design_systems())}`, or see `{paths.catalog()}`). "
            "Paste `tokens.css` into the first `<style>` block and use only its tokens. "
            "If no brand was chosen, ask once, offering 3–4 fitting options; if the student does not care, "
            f"use `{default_design_system}`. Wherever the workflow says \"the active DESIGN.md\" or "
            "\"injected above\", it means these files."
        )
        lines.append(
            f"- **Fonts:** brand typefaces are not installed and most are proprietary. Follow the brand's "
            f"`FONTS.md` (same folder): copy the listed open fonts from `{paths.fonts()}/` into the project and "
            "link their `font.css`, so the page never silently falls back to Arial. No Google Fonts or other "
            "font CDNs."
        )
    else:
        lines.append(
            "- **Design system:** this skill brings its own visual language; do not load a brand design "
            "system unless the student explicitly asks for one."
        )

    if craft:
        present = [c for c in craft if c in available_craft]
        missing = [c for c in craft if c not in available_craft]
        if present:
            files = ", ".join(f"`{paths.craft(c)}`" for c in present)
            lines.append(f"- **Craft rules:** read {files} before building. Brand tokens win on conflict.")
        if missing:
            warnings.append(f"{bundle_id}: craft references not shipped: {', '.join(missing)}")
    # Mirrors the daemon: a deck skill whose body references a seed
    # (`assets/template.html`) or a companion runtime keeps its own framework;
    # every other deck gets the generic skeleton.
    has_deck_seed = bool(re.search(r"assets/template\.html", body)) or bool(companions)
    if mode == "deck" and not has_deck_seed:
        lines.append(
            f"- **Deck framework:** start from `{paths.frameworks()}/deck-skeleton.html` and follow "
            f"`{paths.frameworks()}/deck-framework.md` (fixed 1920×1080 stage, keyboard navigation, print rules)."
        )
    elif mode == "deck":
        lines.append(
            "- **Deck runtime:** keep the seed's own navigation script and print rules; do not mix in "
            f"`{paths.frameworks()}/deck-skeleton.html`. Its density and chart rules in "
            f"`{paths.frameworks()}/deck-framework.md` still apply."
        )
    for cid in companions:
        lines.append(
            f"- **Companion files:** references to `design-templates/{cid}/…` or `../{cid}/…` "
            f"mean `{paths.companion(cid)}/…`."
        )

    lines.append(
        f"- **Output:** work in `{paths.projects()}/<short-slug>/` (create it). This skill's file is "
        f"**`{output}`**: wherever the workflow below says `index.html` or \"the project file\", use "
        f"`{output}`. Self-contained unless the workflow says otherwise. Write files with `write_file` / "
        "`replace_file_content`, not by pasting code into chat."
    )
    lines.append(_KEEP_HISTORY)
    if output != "index.html":
        lines.append(
            f"- **Earlier phases:** read the files already in the project folder (`brief.md`, `concepts.md`, "
            "`concept-brief.md`, `wireframe.html`, …) and build on them; leave them unchanged."
        )
    else:
        lines.append(
            "- **Build on the wireframe:** if `wireframe.html` exists in the project folder, read it first and keep "
            "its structure (sections, order, flow, content), refining it into the visual design; leave "
            "`wireframe.html` unchanged."
        )
    if _ARTIFACT_RE.search(body):
        lines.append(
            "- **Ignore `<artifact>` instructions:** where the workflow says to emit the HTML inside an "
            "`<artifact …>` block, write the file instead and reply with a short summary (what was built, "
            "file path, how to preview). Never paste the full HTML into chat."
        )
    if _DATA_OD_ID_RE.search(body):
        lines.append(
            "- **`data-od-id` attributes** are optional here (Open Design used them for comment mode). "
            "Keeping short `data-od-id` names on main sections is still useful: the student can refer to "
            "\"the `pricing-table` section\" when asking for changes."
        )
    lines.append(
        "- **Preview:** one static server serves all projects. If `curl -sI http://localhost:8080/` fails, "
        f"start `python3 -m http.server 8080 --directory {paths.sh(paths.projects())}` with `run_command` (no wait, it keeps running). "
        "The student opens port 8080 from the **Ports** list in the terminal's **Browser** tab, clicks the "
        "project folder and reloads after each change. If ports are unavailable, use `display_file`."
    )
    lines.append(
        "- **Not available here:** Open Design's `od` CLI, `$OD_*` variables, `.od-skills/` paths, "
        "`<question-form>` UI, media generation and the Tweaks/Comment panels. Ask clarifying questions "
        "as a short numbered list in chat instead of a form."
    )
    lines.append("")
    return "\n".join(lines), warnings


_KEEP_HISTORY = (
    "- **Keep the project's history:** never delete, rename or overwrite files you didn't create in this "
    "step, and never `rm` or `mv` in project folders unless the student explicitly asks. Before rebuilding "
    "an existing file, save the current version as `<name>-v1.html` (then `-v2`, …), and say so. Small edits "
    "go in place with `replace_file_content`."
)


def upstream_runtime_notes(*, name: str, origin: str, paths: Paths, extra: list[str]) -> str:
    """Runtime notes for third-party (non-Open Design) skills.

    They carry no `od:` metadata, so only the parts that hold for every
    upstream skill are generated; skill-specific adaptations come from the
    bundle's `notes` in curation.toml.
    """
    lines = [
        "## Runtime notes (Open WebUI + Open Terminal)",
        "",
        f"> Packaged by od-webui-kit from {origin}. These notes override the workflow below "
        "wherever they conflict. For the overall studio workflow see the `od-design-studio` skill.",
        "",
        f"- **Skill files:** `{paths.skill_dir(name)}/`. Links such as `references/…` are relative to that "
        "folder; read them with `read_file` (or `read_skill_file`).",
        f"- **Paths:** file tools take the absolute form (`{paths.home.rstrip('/')}/…`); in `run_command` write `~/…` instead.",
        f"- **Where work goes:** the student's project folder `{paths.projects()}/<slug>/`. Write documents "
        "there with `write_file` instead of pasting long text only into chat, and name the file in your reply.",
        _KEEP_HISTORY,
    ]
    lines += [f"- {n.strip()}" for n in extra]
    lines += [
        "- **Other skills it mentions** that are not in this kit (listed in "
        f"`{paths.catalog()}`): do that part yourself in this chat instead of invoking them.",
        "",
    ]
    return "\n".join(lines)


def rewrite_body(
    body: str, *, bundle_id: str, name: str, companions: list[str], paths: Paths, shipped: dict[str, str] | None = None
) -> str:
    shipped = shipped or {}
    out = body
    # OD-internal appendix for skill authors (saas-landing) is noise for students.
    out = re.sub(r"\n-{3,}\n+## For skill authors reading this as a reference\n.*\Z", "\n", out, flags=re.S)
    out = re.sub(r"\.od-skills/" + re.escape(bundle_id) + r"/", paths.skill_dir(name) + "/", out)
    for cid in companions:
        out = re.sub(r"(?<![\w/])design-templates/" + re.escape(cid) + r"/", paths.companion(cid) + "/", out)
        out = re.sub(r"\]\(\.\./" + re.escape(cid) + r"/", f"]({paths.companion(cid)}/", out)
        out = re.sub(r"(?<![\w/.])\.\./" + re.escape(cid) + r"/", paths.companion(cid) + "/", out)

    # Sibling-bundle links: point at the shipped skill, or mark them unavailable.
    def sibling(m: re.Match[str]) -> str:
        label, sib, rest = m.group(1), m.group(2), m.group(3) or ""
        if sib in shipped:
            return f"[{label}]({paths.skill_dir(shipped[sib])}/{rest})"
        return f"{label} (not included in this kit)"

    out = re.sub(r"\[([^\]]+)\]\(\.\./([\w-]+)/([^)]*)\)", sibling, out)
    # Links to Open Design repo docs are dead after extraction; keep the text, drop the target.
    out = re.sub(r"\[([^\]]+)\]\((?:\.\./)+docs/[^)]+\)", r"\1 (Open Design docs)", out)
    out = re.sub(r"\[`?design-systems/([\w-]+)/DESIGN\.md`?\]\((?:\.\./)+design-systems/[\w-]+/DESIGN\.md\)",
                 lambda m: f"`{paths.design_systems()}/{m.group(1)}/DESIGN.md`", out)
    out = re.sub(r"(?<![\w/~])design-systems/([\w-]+)/", lambda m: f"{paths.design_systems()}/{m.group(1)}/", out)
    return out


def rewrite(
    text: str,
    *,
    bundle_id: str,
    paths: Paths,
    name_prefix: str = "od-",
    description_override: str | None = None,
    available_craft: set[str] | frozenset[str] = frozenset(),
    companions: list[str] | None = None,
    brands: list[str] | None = None,
    default_design_system: str = "default",
    has_assets: bool = False,
    shipped: dict[str, str] | None = None,
    origin: str | None = None,
    extra_notes: list[str] | None = None,
    output: str = "index.html",
) -> RewriteResult:
    """Adapt one SKILL.md. ``origin`` set means a third-party upstream skill."""
    meta, body = frontmatter.parse(text)
    companions = companions or []
    brands = brands or []
    name = f"{name_prefix}{bundle_id}"
    description = build_description(meta, description_override)
    warnings: list[str] = []
    if not description:
        warnings.append(f"{bundle_id}: empty description")
    if origin:
        notes = upstream_runtime_notes(name=name, origin=origin, paths=paths, extra=extra_notes or [])
        new_body = body.strip("\n")
        provenance = f"<!-- Generated by od-webui-kit from {origin}. Original frontmatter: od-meta.json. -->"
    else:
        notes, w = runtime_notes(
            bundle_id=bundle_id,
            name=name,
            meta=meta,
            body=body,
            paths=paths,
            available_craft=set(available_craft),
            companions=companions,
            brands=brands,
            default_design_system=default_design_system,
            has_assets=has_assets,
            output=output,
        )
        warnings += w
        if extra_notes:
            notes = notes.rstrip("\n") + "\n" + "\n".join(f"- {n.strip()}" for n in extra_notes) + "\n"
        new_body = rewrite_body(
            body.strip("\n"), bundle_id=bundle_id, name=name, companions=companions, paths=paths, shipped=shipped
        )
        title = meta.get("en_name") or meta.get("name") or bundle_id
        provenance = (
            f"<!-- Generated by od-webui-kit from Open Design `{bundle_id}` ({title}). "
            "Original frontmatter: od-meta.json. Edit curation/build, not this file. -->"
        )

    header = [
        "---",
        f"name: {name}",
        f"description: {_yaml_block(description)}",
        "---",
        "",
        provenance,
        "",
        notes,
    ]
    skill_md = "\n".join(header) + "\n" + new_body + "\n"
    return RewriteResult(name=name, description=description, skill_md=skill_md, od_meta=meta, warnings=warnings)
