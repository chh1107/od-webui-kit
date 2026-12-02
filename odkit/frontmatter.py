"""Minimal YAML-subset parser for SKILL.md frontmatter (stdlib only).

Supports exactly what Open Design bundles use: nested block mappings, block
sequences (of scalars or mappings), flow sequences (``[a, b]``), single- and
double-quoted scalars, literal/folded block scalars with chomping indicators,
comments and plain scalars (str/int/float/bool/null). Anchors, tags, flow
mappings and multi-document streams are rejected with ``FrontmatterError``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


class FrontmatterError(ValueError):
    pass


@dataclass
class _Line:
    no: int
    indent: int
    text: str  # content with indentation stripped, comments NOT stripped


def split(document: str) -> tuple[str | None, str]:
    """Split a SKILL.md into (frontmatter_text, body). No frontmatter -> (None, document)."""
    text = document.lstrip("\ufeff")
    if not text.startswith("---"):
        return None, document
    lines = text.split("\n")
    if lines[0].strip() != "---":
        return None, document
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1 :])
    raise FrontmatterError("unterminated frontmatter")


def parse(document: str) -> tuple[dict[str, Any], str]:
    fm, body = split(document)
    if fm is None:
        return {}, body
    data = loads(fm)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise FrontmatterError("frontmatter is not a mapping")
    return data, body


def loads(text: str) -> Any:
    raw = text.replace("\t", "    ").split("\n")
    parser = _Parser(raw)
    return parser.parse()


_INT = re.compile(r"^[-+]?\d+$")
_FLOAT = re.compile(r"^[-+]?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?$")
_KEY = re.compile(r"""^(?P<key>"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s#'"][^:#]*?|[^\s#'"])\s*:(?:\s+|$)(?P<rest>.*)$""")


def _strip_comment(s: str) -> str:
    """Remove a trailing ``# comment`` from a plain (unquoted) fragment."""
    out = []
    quote = None
    i = 0
    while i < len(s):
        c = s[i]
        if quote:
            out.append(c)
            if quote == '"' and c == "\\" and i + 1 < len(s):
                out.append(s[i + 1])
                i += 2
                continue
            if c == quote:
                if quote == "'" and i + 1 < len(s) and s[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                quote = None
        else:
            if c in "\"'" and (not out or "".join(out).strip() == "" or out[-1] in " [,"):
                quote = c
            elif c == "#" and (i == 0 or s[i - 1] in " \t"):
                break
            out.append(c)
        i += 1
    return "".join(out).rstrip()


def _scalar(token: str, lineno: int) -> Any:
    t = token.strip()
    if t == "":
        return None
    if t[0] in "&*!" or t.startswith("{"):
        raise FrontmatterError(f"line {lineno}: unsupported YAML construct: {t[:20]!r}")
    if t[0] == '"':
        if not t.endswith('"') or len(t) < 2:
            raise FrontmatterError(f"line {lineno}: unterminated double-quoted string")
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            # YAML allows escapes JSON doesn't (e.g. \'); fall back conservatively.
            inner = t[1:-1].replace("\\'", "'")
            try:
                return json.loads('"' + inner + '"')
            except json.JSONDecodeError as exc:
                raise FrontmatterError(f"line {lineno}: bad double-quoted string") from exc
    if t[0] == "'":
        if not t.endswith("'") or len(t) < 2:
            raise FrontmatterError(f"line {lineno}: unterminated single-quoted string")
        return t[1:-1].replace("''", "'")
    if t[0] == "[":
        return _flow_seq(t, lineno)
    low = t.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "~"):
        return None
    if _INT.match(t):
        return int(t)
    if _FLOAT.match(t):
        return float(t)
    return t


def _flow_seq(t: str, lineno: int) -> list[Any]:
    if not t.endswith("]"):
        raise FrontmatterError(f"line {lineno}: unterminated flow sequence")
    inner = t[1:-1].strip()
    if not inner:
        return []
    items, buf, quote, depth = [], [], None, 0
    i = 0
    while i < len(inner):
        c = inner[i]
        if quote:
            buf.append(c)
            if quote == '"' and c == "\\" and i + 1 < len(inner):
                buf.append(inner[i + 1])
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "\"'":
            quote = c
            buf.append(c)
        elif c == "[":
            depth += 1
            buf.append(c)
        elif c == "]":
            depth -= 1
            buf.append(c)
        elif c == "," and depth == 0:
            items.append("".join(buf))
            buf = []
        else:
            buf.append(c)
        i += 1
    if "".join(buf).strip():
        items.append("".join(buf))
    return [_scalar(x, lineno) for x in items]


class _Parser:
    def __init__(self, raw: list[str]):
        self.raw = raw
        self.lines: list[_Line] = []
        for no, line in enumerate(raw, start=1):
            stripped = line.lstrip(" ")
            self.lines.append(_Line(no, len(line) - len(stripped), stripped.rstrip()))
        self.i = 0

    # -- helpers -------------------------------------------------------
    def _skip_blank(self) -> None:
        while self.i < len(self.lines):
            t = self.lines[self.i].text
            if t == "" or t.startswith("#"):
                self.i += 1
            else:
                return

    def _peek(self) -> _Line | None:
        self._skip_blank()
        return self.lines[self.i] if self.i < len(self.lines) else None

    def parse(self) -> Any:
        first = self._peek()
        if first is None:
            return None
        value = self._node(first.indent)
        rest = self._peek()
        if rest is not None:
            raise FrontmatterError(f"line {rest.no}: unexpected content")
        return value

    def _node(self, indent: int) -> Any:
        line = self._peek()
        if line is None:
            return None
        if line.text.startswith("- ") or line.text == "-":
            return self._seq(line.indent)
        if _KEY.match(line.text):
            return self._map(line.indent)
        # bare scalar document / continuation
        self.i += 1
        return _scalar(_strip_comment(line.text), line.no)

    def _map(self, indent: int) -> dict[str, Any]:
        out: dict[str, Any] = {}
        while True:
            line = self._peek()
            if line is None or line.indent < indent:
                return out
            if line.indent > indent:
                raise FrontmatterError(f"line {line.no}: bad indentation")
            if line.text.startswith("- ") or line.text == "-":
                return out
            m = _KEY.match(line.text)
            if not m:
                raise FrontmatterError(f"line {line.no}: expected 'key: value'")
            key = m.group("key").strip()
            if key[0] in "\"'":
                key = _scalar(key, line.no)
            self.i += 1
            out[str(key)] = self._value(m.group("rest"), indent, line.no)

    def _value(self, rest: str, parent_indent: int, lineno: int) -> Any:
        rest_nc = _strip_comment(rest)
        if rest_nc[:1] in ("|", ">"):
            return self._block_scalar(rest_nc, parent_indent, lineno)
        if rest_nc != "":
            value = rest_nc
            # Plain multi-line scalar continuation (rare, but cheap to support).
            if value[0] not in "\"'[":
                parts = [value]
                while True:
                    nxt = self._peek()
                    if nxt is None or nxt.indent <= parent_indent or _KEY.match(nxt.text) or nxt.text.startswith("- "):
                        break
                    parts.append(_strip_comment(nxt.text))
                    self.i += 1
                value = " ".join(parts)
            elif value[0] in "\"'" and not (len(value) > 1 and value.endswith(value[0])):
                # Multi-line quoted scalar: fold following lines until the closing quote.
                parts = [value]
                while self.i < len(self.lines):
                    nxt = self.lines[self.i]
                    self.i += 1
                    parts.append(nxt.text.strip())
                    if nxt.text.rstrip().endswith(value[0]):
                        break
                value = " ".join(p for p in parts if p)
            return _scalar(value, lineno)
        nxt = self._peek()
        if nxt is None:
            return None
        if nxt.indent > parent_indent:
            return self._node(nxt.indent)
        if nxt.indent == parent_indent and (nxt.text.startswith("- ") or nxt.text == "-"):
            # YAML allows sequences at the same indent as their parent key.
            return self._seq(nxt.indent)
        return None

    def _seq(self, indent: int) -> list[Any]:
        out: list[Any] = []
        while True:
            line = self._peek()
            if line is None or line.indent != indent or not (line.text.startswith("- ") or line.text == "-"):
                if line is not None and line.indent > indent:
                    raise FrontmatterError(f"line {line.no}: bad indentation in sequence")
                return out
            item = line.text[2:] if line.text.startswith("- ") else ""
            item_indent = indent + 2 + (len(item) - len(item.lstrip(" ")))
            item = item.lstrip(" ")
            if item == "" or item.startswith("#"):
                self.i += 1
                nxt = self._peek()
                out.append(self._node(nxt.indent) if nxt and nxt.indent > indent else None)
                continue
            if _KEY.match(item) and not item.startswith(("\"", "'")) or (_KEY.match(item) and item[0] in "\"'" and re.match(r"""^("[^"]*"|'[^']*')\s*:""", item)):
                # Mapping inside a sequence item: rewrite the line as a mapping line.
                self.lines[self.i] = _Line(line.no, item_indent, item)
                out.append(self._map(item_indent))
                continue
            self.i += 1
            rest = _strip_comment(item)
            if rest[:1] in ("|", ">"):
                out.append(self._block_scalar(rest, indent, line.no))
            else:
                out.append(self._value(item, indent, line.no))

    def _block_scalar(self, header: str, parent_indent: int, lineno: int) -> str:
        style = header[0]
        mods = header[1:].strip()
        chomp = "clip"
        explicit_indent = None
        for c in mods:
            if c == "-":
                chomp = "strip"
            elif c == "+":
                chomp = "keep"
            elif c.isdigit():
                explicit_indent = int(c)
            else:
                raise FrontmatterError(f"line {lineno}: bad block scalar header {header!r}")
        collected: list[str] = []
        block_indent = parent_indent + explicit_indent if explicit_indent else None
        while self.i < len(self.lines):
            raw = self.raw[self.i].replace("\t", "    ")
            stripped = raw.lstrip(" ")
            ind = len(raw) - len(stripped)
            if stripped.strip() == "":
                collected.append("")
                self.i += 1
                continue
            if block_indent is None:
                if ind <= parent_indent:
                    break
                block_indent = ind
            if ind < block_indent:
                break
            collected.append(raw[block_indent:].rstrip())
            self.i += 1
        # trailing blank lines belong to chomping, not content
        trailing = 0
        while collected and collected[-1] == "":
            collected.pop()
            trailing += 1
        if style == "|":
            text = "\n".join(collected)
        else:
            text = _fold(collected)
        if not collected:
            return ""
        # A block that ends the stream has no line break after its last line.
        at_eof = self.i >= len(self.lines) and trailing == 0
        if chomp == "strip" or at_eof:
            return text
        if chomp == "keep":
            return text + "\n" * (trailing + 1)
        return text + "\n"


def _fold(lines: list[str]) -> str:
    out = ""
    prev_more_indented = False
    for idx, line in enumerate(lines):
        more = line.startswith(" ")
        if idx == 0:
            out = line
        elif line == "":
            out += "\n"
        elif out.endswith("\n") or more or prev_more_indented:
            out += ("" if out.endswith("\n") else "\n") + line
        else:
            out += " " + line
        prev_more_indented = more
    return out
