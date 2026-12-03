"""Open-licence web fonts: fetch from Fontsource, ship, and map brand faces to them.

Fontsource publishes Google Fonts and other OFL families as versioned npm
packages, each with the licence text, per-subset woff2 files and the
@font-face CSS that loads them. The kit keeps only the latin and latin-ext
subsets in woff2 (enough for English and German, ~40-270 KB per family) and
rewrites the CSS so a project can copy one folder and link one file.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import shutil
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .curation import Curation, Font

REGISTRY = "https://registry.npmjs.org"
SUBSETS = ("latin-ext", "latin")  # order matters: Fontsource lists latin-ext first
_FACE_RE = re.compile(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{[^}]*\})", re.S)


class FontError(RuntimeError):
    pass


# -- fetching -------------------------------------------------------------

def _meta(font: Font) -> dict:
    url = f"{REGISTRY}/{font.package}/{font.version}"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            return json.load(resp)
    except OSError as exc:
        raise FontError(f"{font.package}@{font.version}: {exc}") from exc


def _check_integrity(blob: bytes, integrity: str) -> None:
    algo, _, digest = integrity.partition("-")
    if algo not in ("sha512", "sha384", "sha256"):
        raise FontError(f"unsupported integrity algorithm {algo}")
    actual = base64.b64encode(hashlib.new(algo, blob).digest()).decode()
    if actual != digest:
        raise FontError("tarball integrity mismatch")


def latest(font: Font) -> str:
    try:
        with urllib.request.urlopen(f"{REGISTRY}/{font.package}/latest", timeout=30) as resp:
            return json.load(resp)["version"]
    except (OSError, KeyError) as exc:
        raise FontError(f"{font.package}: {exc}") from exc


def font_dir(cur: Curation, font: Font) -> Path:
    return cur.fonts_dir / font.id


def status(cur: Curation, font: Font) -> str:
    stamp = font_dir(cur, font) / ".fontsource"
    if not stamp.is_file():
        return "missing"
    got = stamp.read_text(encoding="utf-8").strip()
    want = f"{font.package}@{font.version}"
    return "ok" if got == want else f"mismatch:{got}"


def fetch(cur: Curation, font: Font) -> None:
    """Download the pinned package and unpack the parts the kit ships."""
    meta = _meta(font)
    dist = meta.get("dist") or {}
    try:
        with urllib.request.urlopen(dist["tarball"], timeout=60) as resp:
            blob = resp.read()
    except (OSError, KeyError) as exc:
        raise FontError(f"{font.package}@{font.version}: tarball download failed: {exc}") from exc
    if dist.get("integrity"):
        _check_integrity(blob, dist["integrity"])
    dst = font_dir(cur, font)
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "files").mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for member in tar.getmembers():
            name = member.name
            if not member.isfile() or not name.startswith("package/"):
                continue
            rel = name[len("package/"):]
            keep = rel in ("LICENSE", "metadata.json") or rel.endswith(".css") or (
                rel.startswith("files/") and rel.endswith(".woff2") and any(f"-{s}-" in rel for s in SUBSETS)
            )
            if not keep or "/" in rel.replace("files/", "", 1):
                continue
            data = tar.extractfile(member)
            if data is None:
                continue
            (dst / rel).write_bytes(data.read())
    if not (dst / "LICENSE").is_file():
        raise FontError(f"{font.package}: no LICENSE in package")
    (dst / ".fontsource").write_text(f"{font.package}@{font.version}\n", encoding="utf-8")


# -- building the shipped font folder ---------------------------------------

@dataclass
class ShippedFont:
    font: Font
    css: str
    files: list[str]
    licence: str


def _source_css(src: Path, font: Font) -> list[str]:
    if font.variable:
        names = ["index.css"]
        # Ship italics when the package has them (wght-italic.css).
        if (src / "wght-italic.css").is_file():
            names.append("wght-italic.css")
        return names
    out = []
    for w in font.weights:
        out += [f"{w}.css", f"{w}-italic.css"]
    return out


def build_font(cur: Curation, font: Font, out_dir: Path) -> ShippedFont:
    """Write od/fonts/<id>/{font.css,LICENSE,*.woff2}; return what was shipped."""
    src = font_dir(cur, font)
    faces: list[str] = []
    files: list[str] = []
    for name in _source_css(src, font):
        path = src / name
        if not path.is_file():
            continue
        for label, face in _FACE_RE.findall(path.read_text(encoding="utf-8")):
            m = re.fullmatch(re.escape(font.id) + r"-(.+)-(?:wght|\d{3})-(?:normal|italic)", label)
            if not m or m.group(1) not in SUBSETS:
                continue
            # Keep only woff2 sources and point them at the flat folder.
            face = re.sub(r",\s*url\([^)]*\.woff\)\s*format\('woff'\)", "", face)
            for ref in re.findall(r"url\(\./files/([\w.-]+\.woff2)\)", face):
                if not (src / "files" / ref).is_file():
                    raise FontError(f"{font.id}: {ref} referenced by {name} is missing")
                files.append(ref)
            face = face.replace("url(./files/", "url(./")
            faces.append(f"/* {label} */\n{face}")
    if not faces:
        raise FontError(f"{font.id}: no latin @font-face rules found (fetched? run fetch.py)")
    out = out_dir / font.id
    out.mkdir(parents=True, exist_ok=True)
    for ref in dict.fromkeys(files):
        shutil.copy2(src / "files" / ref, out / ref)
    shutil.copy2(src / "LICENSE", out / "LICENSE")
    header = (
        f"/* {font.family} — {font.package}@{font.version} (Fontsource), SIL Open Font License; see LICENSE.\n"
        f" * Copy this whole folder into the project and link it:\n"
        f' *   <link rel="stylesheet" href="fonts/{font.id}/font.css">\n'
        f" * then use font-family: '{font.family}'. */\n\n"
    )
    css = header + "\n\n".join(faces) + "\n"
    (out / "font.css").write_text(css, encoding="utf-8")
    licence = (src / "LICENSE").read_text(encoding="utf-8").splitlines()[0][:200]
    return ShippedFont(font=font, css=css, files=list(dict.fromkeys(files)), licence=licence)


# -- brand mapping ------------------------------------------------------------

_ROLE_RE = re.compile(r"--font-(display|body|mono)\s*:\s*([^;]+);")
_GENERIC = {
    "system-ui", "-apple-system", "blinkmacsystemfont", "sans-serif", "serif", "monospace", "ui-monospace",
    "ui-sans-serif", "ui-serif", "helvetica", "helvetica neue", "arial", "segoe ui", "roboto", "menlo", "monaco",
    "consolas", "courier", "courier new", "times new roman", "palatino", "apple color emoji", "segoe ui emoji",
    "segoe ui symbol", "noto color emoji", "oxygen", "ubuntu", "cantarell", "open sans", "sfmono-regular",
    "liberation mono", "fira code", "dejavu sans mono", "roboto mono", "sf pro icons",
}


@dataclass
class RoleMapping:
    role: str
    stack: str
    brand_face: str | None
    font_id: str | None
    why: str


def map_brand(tokens_css: str, cur: Curation) -> list[RoleMapping]:
    """For --font-display/body/mono of the first (:root) block, pick the open font to load."""
    out: list[RoleMapping] = []
    seen: set[str] = set()
    for role, stack in _ROLE_RE.findall(tokens_css):
        if role in seen:
            continue  # later blocks are locale/theme overrides
        seen.add(role)
        stack = " ".join(stack.split())
        families = [f.strip().strip("\"'") for f in stack.split(",")]
        face, sub = None, None
        for fam in families:
            if fam.lower() in _GENERIC or not fam:
                continue
            if face is None:
                face = fam
            if fam.lower() in cur.font_substitutes:
                sub = cur.font_substitutes[fam.lower()]
                face = face or fam
                break
        out.append(RoleMapping(role, stack, face, sub.font if sub else None, sub.why if sub else ""))
    return out


def render_fonts_md(brand: str, mappings: list[RoleMapping], cur: Curation, home: str, od_subdir: str) -> str:
    fonts_root = f"{home.rstrip('/')}/{od_subdir}/fonts"
    lines = [
        f"# Fonts for `{brand}`",
        "",
        "Brand typefaces are named in `tokens.css` but no font files ship with the",
        "design system, and most brand faces are proprietary. Load the open",
        "substitutes below so the page renders as intended in every browser,",
        "offline and without third-party font requests.",
        "",
        "| Role | Brand face | Load instead | Why |",
        "|---|---|---|---|",
    ]
    used: list[str] = []
    for m in mappings:
        if m.font_id:
            f = cur.fonts[m.font_id]
            same = m.brand_face and m.brand_face.lower() in (f.family.lower(), f.family.lower().replace(" variable", ""))
            lines.append(f"| {m.role} | {m.brand_face or '—'} | `{f.family}` (`{m.font_id}`){' — same face' if same else ''} | {m.why} |")
            if m.font_id not in used:
                used.append(m.font_id)
        else:
            lines.append(f"| {m.role} | {m.brand_face or 'system stack'} | keep the stack | no substitute needed |")
    lines += ["", "## How to use", ""]
    if used:
        lines += [
            "1. Copy each font folder into the project (shell paths use `~`):",
            "",
            "   ```bash",
            "   mkdir -p ~/projects/<slug>/fonts",
            *[f"   cp -r ~/{od_subdir}/fonts/{fid} ~/projects/<slug>/fonts/" for fid in used],
            "   ```",
            "",
            "2. Link them in `<head>`, before the token `<style>` block:",
            "",
            "   ```html",
            *[f'   <link rel="stylesheet" href="fonts/{fid}/font.css">' for fid in used],
            "   ```",
            "",
            "3. Put the open family **first** in the matching token, keep the brand",
            "   stack behind it, for example:",
            "",
            "   ```css",
        ]
        for m in mappings:
            if m.font_id:
                lines.append(f"   --font-{m.role}: '{cur.fonts[m.font_id].family}', {m.stack};")
        lines += [
            "   ```",
            "",
            "4. Tell the student in one line which substitutes you used.",
            "",
            "Brand-specific settings in `DESIGN.md` (letter-spacing, weights,",
            "OpenType features such as `ss01`) still apply; features a substitute",
            "lacks are ignored by the browser.",
        ]
    else:
        lines.append("No font files are needed; the stacks above are system fonts.")
    lines += ["", f"All shipped fonts: `{fonts_root}/` (each with `font.css` and its OFL `LICENSE`)."]
    return "\n".join(lines) + "\n"
