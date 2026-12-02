"""Load and validate curation.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

KIND_DIRS = {"template": "design-templates", "skill": "skills"}


class CurationError(ValueError):
    pass


@dataclass
class Bundle:
    id: str
    kind: str
    category: str
    companions: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    description: str | None = None

    def source_dir(self, source: Path) -> Path:
        return source / KIND_DIRS[self.kind] / self.id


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


def load(path: Path, source_override: Path | None = None) -> Curation:
    with path.open("rb") as fh:
        data = tomllib.load(fh)

    src = source_override or (path.parent / data.get("source", {}).get("path", "../open-design"))
    out = data.get("output", {})
    bundles = []
    seen: set[str] = set()
    for raw in data.get("bundle", []):
        missing = [k for k in ("id", "kind", "category") if k not in raw]
        if missing:
            raise CurationError(f"bundle {raw!r} is missing {missing}")
        if raw["kind"] not in KIND_DIRS:
            raise CurationError(f"bundle {raw['id']}: unknown kind {raw['kind']!r}")
        if raw["id"] in seen:
            raise CurationError(f"bundle {raw['id']} listed twice")
        seen.add(raw["id"])
        unknown = set(raw) - {"id", "kind", "category", "companions", "brands", "exclude", "description"}
        if unknown:
            raise CurationError(f"bundle {raw['id']}: unknown keys {sorted(unknown)}")
        bundles.append(
            Bundle(
                id=raw["id"],
                kind=raw["kind"],
                category=raw["category"],
                companions=list(raw.get("companions", [])),
                brands=list(raw.get("brands", [])),
                exclude=list(raw.get("exclude", [])),
                description=raw.get("description"),
            )
        )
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
    )
