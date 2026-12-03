"""Extract the Open Design deck framework from its TypeScript source.

The canonical deck scaffold and directive live as template literals in
``packages/contracts/src/prompts/deck-framework.ts`` (plus the inline host
protocol in ``runtime/deck-protocol.ts``). Rather than copy them by hand and
drift, we evaluate the small subset of TypeScript they use: ``const`` string /
number / array literals (optionally ``as const``), template literals with
``${IDENT}`` and ``${JSON.stringify(IDENT)}`` interpolations, and backslash
escapes. Anything else raises ``ExtractError`` so a refactor upstream fails the
build loudly instead of shipping a broken skeleton.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

FRAMEWORK_TS = Path("packages/contracts/src/prompts/deck-framework.ts")
PROTOCOL_TS = Path("packages/contracts/src/runtime/deck-protocol.ts")


class ExtractError(RuntimeError):
    pass


_DECL = re.compile(r"^(?:export\s+)?const\s+([A-Z][A-Z0-9_]*)\s*(?::[^=]+)?=\s*", re.M)
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "`": "`", "\\": "\\", "$": "$", "'": "'", '"': '"', "0": "\0"}


def _read_template(src: str, start: int) -> tuple[list[tuple[str, str]], int]:
    """Parse a template literal starting at the backtick at ``start``.

    Returns a list of ("text", s) / ("expr", s) parts and the index after the
    closing backtick.
    """
    assert src[start] == "`"
    i = start + 1
    parts: list[tuple[str, str]] = []
    buf: list[str] = []
    while i < len(src):
        c = src[i]
        if c == "\\":
            nxt = src[i + 1]
            if nxt not in _ESCAPES:
                raise ExtractError(f"unsupported escape \\{nxt} at offset {i}")
            buf.append(_ESCAPES[nxt])
            i += 2
            continue
        if c == "`":
            parts.append(("text", "".join(buf)))
            return parts, i + 1
        if c == "$" and src[i + 1] == "{":
            parts.append(("text", "".join(buf)))
            buf = []
            depth, j = 1, i + 2
            while depth:
                if src[j] == "{":
                    depth += 1
                elif src[j] == "}":
                    depth -= 1
                elif src[j] == "`":
                    raise ExtractError(f"nested template literal in expression at offset {j}")
                j += 1
            parts.append(("expr", src[i + 2 : j - 1].strip()))
            i = j
            continue
        buf.append(c)
        i += 1
    raise ExtractError("unterminated template literal")


def _value_end(src: str, i: int) -> int:
    """Index of the end of a simple initializer (up to the terminating ';')."""
    depth = 0
    quote = None
    while i < len(src):
        c = src[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c in "[({":
            depth += 1
        elif c in "])}":
            depth -= 1
        elif c == ";" and depth == 0:
            return i
        i += 1
    raise ExtractError("unterminated declaration")


@dataclass
class _Env:
    values: dict[str, object]

    def eval_expr(self, expr: str) -> str:
        m = re.fullmatch(r"JSON\.stringify\(([A-Z][A-Z0-9_]*)\)", expr)
        if m:
            return json.dumps(self._get(m.group(1)), separators=(",", ":"))
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", expr):
            v = self._get(expr)
            return v if isinstance(v, str) else json.dumps(v)
        raise ExtractError(f"unsupported interpolation: ${{{expr}}}")

    def _get(self, name: str) -> object:
        if name not in self.values:
            raise ExtractError(f"unknown identifier {name}")
        return self.values[name]


def _literal(text: str) -> object:
    t = re.sub(r"\s+as\s+const\s*$", "", text.strip())
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        return json.loads(t)
    if t[:1] in "'\"" and t[-1:] == t[:1]:
        return json.loads('"' + t[1:-1].replace('"', '\\"').replace("\\'", "'") + '"')
    if t.startswith("["):
        inner = re.sub(r",\s*\]$", "]", t)
        inner = re.sub(r"'([^'\\]*)'", lambda m: json.dumps(m.group(1)), inner)
        return json.loads(inner)
    raise ExtractError(f"unsupported initializer: {t[:40]!r}")


def evaluate(sources: list[str]) -> dict[str, object]:
    """Evaluate the top-level constant declarations of the given TS sources, in order."""
    env = _Env({})
    for src in sources:
        for m in _DECL.finditer(src):
            name, i = m.group(1), m.end()
            if src[i] == "`":
                parts, _ = _read_template(src, i)
                env.values[name] = "".join(p if kind == "text" else env.eval_expr(p) for kind, p in parts)
            elif src.startswith("renderDeckFrameworkDirective", i):
                continue  # function call; we render the directive ourselves
            else:
                end = _value_end(src, i)
                try:
                    env.values[name] = _literal(src[i:end])
                except ExtractError:
                    # Only constants consumed via interpolation must be literals;
                    # unresolved ones fail later in eval_expr if referenced.
                    continue
    return env.values


@dataclass
class DeckFramework:
    skeleton_html: str
    directive_md: str


HANDOFF_NOTE = """## Final handoff — Open WebUI + Open Terminal

Write the deck into the project folder (`/home/user/projects/<slug>/`) with the file
tools. If nothing answers on `http://localhost:8080/`, start
`python3 -m http.server 8080 --directory ~/projects` (shell paths use `~`) and point the student to
port 8080 in the terminal Browser tab (then the project folder). Reply with a
short summary (file path, slide count, how to navigate: arrow keys, R to
restart, browser print = PDF). Do not paste the HTML into chat and do not emit
an `<artifact>` block.
"""


def _adapt_directive(body: str, skeleton: str) -> str:
    # Leave the embedded skeleton byte-identical to deck-skeleton.html; only
    # adapt the surrounding prose.
    head, sep, tail = body.partition(skeleton)
    if not sep:
        raise ExtractError("skeleton not found inside the directive body")
    return _adapt_prose(head) + sep + _adapt_prose(tail)


def _adapt_prose(body: str) -> str:
    # The "simple-deck skill's layout vocabulary" hint points at an OD-internal
    # plugin path; in the kit, simple-deck ships as a regular skill.
    body = re.sub(
        r"If `plugins/_official/examples/simple-deck/assets/template\.html` and its `references/layouts\.md` are readable from the project workspace",
        "If `/home/user/.agents/skills/od-simple-deck/references/layouts.md` exists",
        body,
    )
    body = body.replace("the OD viewer's nested transform wrapper", "an embedding iframe's transform")
    body = body.replace("The OD iframe sits inside", "Previews may sit inside")
    body = body.replace("\"Share → PDF\"", "browser print-to-PDF").replace("Share → PDF", "browser print-to-PDF")
    return body


def extract(source_root: Path, home: str = "/home/user") -> DeckFramework:
    fw = source_root / FRAMEWORK_TS
    proto = source_root / PROTOCOL_TS
    if not fw.is_file() or not proto.is_file():
        raise ExtractError(f"deck framework sources not found under {source_root}")
    values = evaluate([proto.read_text(encoding="utf-8"), fw.read_text(encoding="utf-8")])
    try:
        skeleton = values["DECK_SKELETON_HTML"]
        body = values["DECK_FRAMEWORK_BODY"]
    except KeyError as exc:
        raise ExtractError(f"missing constant {exc} in {fw}") from exc
    assert isinstance(skeleton, str) and isinstance(body, str)
    if "${" in skeleton or "${" in body:
        raise ExtractError("unresolved interpolation left in output")
    if not skeleton.lstrip().lower().startswith("<!doctype html>") or "</html>" not in skeleton:
        raise ExtractError("extracted skeleton is not a complete HTML document")
    directive = (
        "<!-- Extracted by od-webui-kit from Open Design "
        "packages/contracts/src/prompts/deck-framework.ts. Do not edit by hand. -->\n\n"
        + _adapt_directive(body, skeleton).rstrip()
        + "\n\nThe canonical skeleton is also available as a file: "
        "`/home/user/od/frameworks/deck-skeleton.html` — copy it instead of retyping it.\n\n"
        + HANDOFF_NOTE
    )
    if home != "/home/user":
        directive = directive.replace("/home/user/", home.rstrip("/") + "/")
    return DeckFramework(skeleton_html=skeleton.rstrip() + "\n", directive_md=directive)
