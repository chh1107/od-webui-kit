"""Load and validate curation.toml."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

KIND_DIRS = {"template": "design-templates", "skill": "skills"}
KINDS = set(KIND_DIRS) | {"upstream"}


class CurationError(ValueError):
    pass


@dataclass
class Upstream:
    """A third-party skill repository pinned to one commit."""

    name: str
    repo: str
    commit: str
    path: Path
    license: str = "LICENSE"


@dataclass
class Bundle:
    id: str
    kind: str
    category: str
    companions: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    description: str | None = None
    upstream: str | None = None
    path: str | None = None
    notes: list[str] = field(default_factory=list)
    phase: list[str] = field(default_factory=list)
    output: str = ""

    def source_dir(self, source: Path, upstreams: dict[str, Upstream] | None = None) -> Path:
        if self.kind == "upstream":
            assert self.upstream and self.path and upstreams is not None
            return upstreams[self.upstream].path / self.path
        return source / KIND_DIRS[self.kind] / self.id

    def origin(self, upstreams: dict[str, Upstream] | None = None) -> str:
        if self.kind == "upstream" and upstreams is not None:
            up = upstreams[self.upstream]  # type: ignore[index]
            return f"{up.repo} {self.path} @ {up.commit[:10]}"
        return f"{KIND_DIRS.get(self.kind, self.kind)}/{self.id}"


@dataclass
class Extract:
    """Copy one heading-delimited section of an upstream file into the kit."""

    upstream: str
    file: str
    start: str
    end: str | None
    to: str


@dataclass
class Phase:
    """One step of the studio process (see [[phase]] in curation.toml)."""

    id: str
    title: str
    goal: str
    output: str
    builds_on: list[str] = field(default_factory=list)
    asks: list[str] = field(default_factory=list)


@dataclass
class EvidenceLabel:
    letter: str
    name: str
    meaning: str
    source: str = ""
    example: str = ""


@dataclass
class Font:
    """An open-licence web font from Fontsource (npm), pinned to one version."""

    id: str
    family: str
    package: str
    version: str
    weights: list[int] = field(default_factory=list)

    @property
    def variable(self) -> bool:
        return self.package.startswith("@fontsource-variable/")


@dataclass
class Substitute:
    font: str
    why: str


@dataclass
class Curation:
    source: Path
    terminal_root: str
    home: str
    skills_subdir: str
    od_subdir: str
    name_prefix: str
    default_design_system: str
    bundles: list[Bundle]
    design_systems: list[str]
    design_system_files: list[str]
    craft_include: list[str]
    companion_excludes: dict[str, list[str]]
    upstreams: dict[str, Upstream] = field(default_factory=dict)
    extracts: list[Extract] = field(default_factory=list)
    glue_categories: dict[str, str] = field(default_factory=dict)
    glue_requires: dict[str, list[str]] = field(default_factory=dict)
    fonts: dict[str, Font] = field(default_factory=dict)
    font_substitutes: dict[str, Substitute] = field(default_factory=dict)
    fonts_dir: Path = Path("vendor/fonts")
    companion_fonts: dict[str, dict] = field(default_factory=dict)
    phases: list[Phase] = field(default_factory=list)
    evidence_labels: list[EvidenceLabel] = field(default_factory=list)
    glue_phases: dict[str, list[str]] = field(default_factory=dict)

    def all_design_systems(self) -> list[str]:
        """Configured brands plus any hard dependency declared by a bundle."""
        out = list(dict.fromkeys(self.design_systems + [self.default_design_system]))
        for b in self.bundles:
            for brand in b.brands:
                if brand not in out:
                    out.append(brand)
        return out

    def companions(self) -> list[str]:
        out: list[str] = []
        for b in self.bundles:
            for c in b.companions:
                if c not in out:
                    out.append(c)
        return out


_BUNDLE_KEYS = {"id", "kind", "category", "companions", "brands", "exclude", "description", "upstream", "path", "notes", "phase", "output"}


def load(path: Path, source_override: Path | None = None) -> Curation:
    with path.open("rb") as fh:
        data = tomllib.load(fh)

    base = path.parent
    src = source_override or (base / data.get("source", {}).get("path", "../open-design"))
    out = data.get("output", {})

    upstreams: dict[str, Upstream] = {}
    for raw in data.get("upstream", []):
        missing = [k for k in ("name", "repo", "commit") if k not in raw]
        if missing:
            raise CurationError(f"upstream {raw!r} is missing {missing}")
        if raw["name"] in upstreams:
            raise CurationError(f"upstream {raw['name']} listed twice")
        upstreams[raw["name"]] = Upstream(
            name=raw["name"],
            repo=raw["repo"],
            commit=raw["commit"],
            path=(base / raw.get("path", f"vendor/{raw['name']}")).resolve(),
            license=raw.get("license", "LICENSE"),
        )

    bundles = []
    seen: set[str] = set()
    for raw in data.get("bundle", []):
        missing = [k for k in ("id", "kind", "category") if k not in raw]
        if missing:
            raise CurationError(f"bundle {raw!r} is missing {missing}")
        if raw["kind"] not in KINDS:
            raise CurationError(f"bundle {raw['id']}: unknown kind {raw['kind']!r}")
        if raw["id"] in seen:
            raise CurationError(f"bundle {raw['id']} listed twice")
        seen.add(raw["id"])
        unknown = set(raw) - _BUNDLE_KEYS
        if unknown:
            raise CurationError(f"bundle {raw['id']}: unknown keys {sorted(unknown)}")
        if raw["kind"] == "upstream":
            if raw.get("upstream") not in upstreams or not raw.get("path"):
                raise CurationError(f"bundle {raw['id']}: upstream bundles need a known `upstream` and a `path`")
        elif "upstream" in raw or "path" in raw:
            raise CurationError(f"bundle {raw['id']}: `upstream`/`path` only apply to kind = \"upstream\"")
        bundles.append(
            Bundle(
                id=raw["id"],
                kind=raw["kind"],
                category=raw["category"],
                companions=list(raw.get("companions", [])),
                brands=list(raw.get("brands", [])),
                exclude=list(raw.get("exclude", [])),
                description=raw.get("description"),
                upstream=raw.get("upstream"),
                path=raw.get("path"),
                notes=list(raw.get("notes", [])),
                phase=_as_list(raw.get("phase", [])),
                output=raw.get("output", ""),
            )
        )

    extracts = []
    for raw in data.get("extract", []):
        missing = [k for k in ("upstream", "file", "start", "to") if k not in raw]
        if missing:
            raise CurationError(f"extract {raw!r} is missing {missing}")
        if raw["upstream"] not in upstreams:
            raise CurationError(f"extract {raw['to']}: unknown upstream {raw['upstream']!r}")
        extracts.append(Extract(upstream=raw["upstream"], file=raw["file"], start=raw["start"], end=raw.get("end"), to=raw["to"]))

    phases: list[Phase] = []
    for raw in data.get("phase", []):
        missing = [k for k in ("id", "title", "goal", "output") if k not in raw]
        if missing:
            raise CurationError(f"phase {raw!r} is missing {missing}")
        if any(p.id == raw["id"] for p in phases):
            raise CurationError(f"phase {raw['id']} listed twice")
        phases.append(Phase(raw["id"], raw["title"], raw["goal"], raw["output"],
                            list(raw.get("builds_on", [])), list(raw.get("asks", []))))
    phase_ids = {p.id for p in phases}
    if phases:
        for b in bundles:
            bad = [p for p in b.phase if p not in phase_ids] or ([] if b.phase else ["(none)"])
            if bad:
                raise CurationError(f"bundle {b.id}: phase {bad[0]!r} is not a [[phase]] id")
        phase_out = {p.id: p.output for p in phases}
        for b in bundles:
            if not b.output:
                files = [f.strip() for f in phase_out.get(b.phase[0], "").split(",")]
                b.output = next((f for f in files if f.endswith((".html", ".md"))), "index.html")
            if "/" in b.output or not re.fullmatch(r"[\w.-]+\.(html|md)", b.output):
                raise CurationError(f"bundle {b.id}: output {b.output!r} must be a plain .html or .md file name")
    glue_phases = {g["name"]: _as_list(g["phase"]) for g in data.get("glue", []) if "phase" in g}
    for name, phs in glue_phases.items():
        for ph in phs:
            if ph != "*" and ph not in phase_ids:
                raise CurationError(f"glue {name}: phase {ph!r} is not a [[phase]] id")

    labels: list[EvidenceLabel] = []
    for raw in data.get("evidence_label", []):
        missing = [k for k in ("letter", "name", "meaning") if k not in raw]
        if missing:
            raise CurationError(f"evidence_label {raw!r} is missing {missing}")
        if not (len(raw["letter"]) == 1 and raw["letter"].isupper()):
            raise CurationError(f"evidence_label {raw['letter']!r}: use one capital letter")
        if any(l.letter == raw["letter"] for l in labels):
            raise CurationError(f"evidence_label {raw['letter']} listed twice")
        labels.append(EvidenceLabel(raw["letter"], raw["name"], raw["meaning"], raw.get("source", ""), raw.get("example", "")))

    fonts: dict[str, Font] = {}
    for raw in data.get("font", []):
        missing = [k for k in ("id", "family", "package", "version") if k not in raw]
        if missing:
            raise CurationError(f"font {raw!r} is missing {missing}")
        if raw["id"] in fonts:
            raise CurationError(f"font {raw['id']} listed twice")
        font = Font(raw["id"], raw["family"], raw["package"], raw["version"], [int(w) for w in raw.get("weights", [])])
        if not font.variable and not font.weights:
            raise CurationError(f"font {font.id}: static packages need `weights`")
        if not font.package.startswith(("@fontsource-variable/", "@fontsource/")):
            raise CurationError(f"font {font.id}: only Fontsource packages are supported")
        fonts[font.id] = font
    subs: dict[str, Substitute] = {}
    for name, raw in data.get("font_substitutes", {}).items():
        if raw.get("font") not in fonts:
            raise CurationError(f"font substitute {name!r}: unknown font {raw.get('font')!r}")
        subs[name.lower()] = Substitute(raw["font"], raw.get("why", ""))

    ds = data.get("design_systems", {})
    return Curation(
        source=src.resolve(),
        terminal_root=out.get("terminal_root", "terminal"),
        home=out.get("home", "/home/user"),
        skills_subdir=out.get("skills_subdir", ".agents/skills"),
        od_subdir=out.get("od_subdir", "od"),
        name_prefix=out.get("name_prefix", "od-"),
        default_design_system=data.get("defaults", {}).get("design_system", "default"),
        bundles=bundles,
        design_systems=list(ds.get("include", [])),
        design_system_files=list(ds.get("files", ["DESIGN.md", "tokens.css"])),
        craft_include=list(data.get("craft", {}).get("include", ["*"])),
        companion_excludes={k: list(v) for k, v in data.get("companion_excludes", {}).items()},
        upstreams=upstreams,
        extracts=extracts,
        glue_categories={g["name"]: g["category"] for g in data.get("glue", []) if "category" in g},
        glue_requires={g["name"]: list(g.get("requires", [])) for g in data.get("glue", [])},
        fonts=fonts,
        font_substitutes=subs,
        fonts_dir=(base / data.get("fonts", {}).get("path", "vendor/fonts")).resolve(),
        companion_fonts=_companion_fonts(data.get("companion_fonts", {}), fonts),
        phases=phases,
        glue_phases=glue_phases,
        evidence_labels=labels,
    )


def _as_list(v) -> list[str]:
    return [v] if isinstance(v, str) else list(v)


def _companion_fonts(raw: dict, fonts: dict[str, Font]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for cid, spec in raw.items():
        spec = dict(spec)
        file = spec.pop("file", None)
        if not file:
            raise CurationError(f"companion_fonts.{cid}: missing `file`")
        for fam, fid in spec.items():
            if fid not in fonts:
                raise CurationError(f"companion_fonts.{cid}: {fam!r} maps to unknown font {fid!r}")
        out[cid] = {"file": file, "families": spec}
    return out
