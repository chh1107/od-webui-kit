"""Tests that run against a real Open Design checkout.

Set OD_SOURCE to the checkout (default: ../open-design next to this repo).
Skipped when it is not available, so the unit tests stay runnable anywhere.
"""

import json
import os
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

from odkit import curation, deckframework, frontmatter, package, upstream

ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path(os.environ.get("OD_SOURCE", ROOT.parent / "open-design")).expanduser().resolve()
HAVE_SOURCE = (SOURCE / "skills").is_dir() and (SOURCE / "design-templates").is_dir()


@unittest.skipUnless(HAVE_SOURCE, f"Open Design checkout not found at {SOURCE}")
class DeckFrameworkTests(unittest.TestCase):
    def test_extract(self):
        fw = deckframework.extract(SOURCE)
        self.assertTrue(fw.skeleton_html.startswith("<!doctype html>"))
        self.assertIn("</html>", fw.skeleton_html)
        self.assertNotIn("${", fw.skeleton_html)
        self.assertIn("function fit()", fw.skeleton_html)
        self.assertIn("'od:slide-state'", fw.skeleton_html)
        self.assertIn(fw.skeleton_html.rstrip(), fw.directive_md)
        self.assertIn("Final handoff — Open WebUI + Open Terminal", fw.directive_md)

    def test_evaluate_rejects_unknown_interpolation(self):
        with self.assertRaises(deckframework.ExtractError):
            deckframework.evaluate(["const A = `x ${foo()} y`;"])


@unittest.skipUnless(HAVE_SOURCE, f"Open Design checkout not found at {SOURCE}")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "dist"
        cls.cur = curation.load(ROOT / "curation.toml", SOURCE)
        cls.report = package.build(cls.cur, cls.out, glue_dir=ROOT / "glue")
        cls.term = cls.out / cls.cur.terminal_root
        cls.skills = cls.term / cls.cur.skills_subdir
        cls.od = cls.term / cls.cur.od_subdir

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def skill_dirs(self):
        return sorted(p for p in self.skills.iterdir() if p.is_dir())

    def fetched(self, name):
        return upstream.status(self.cur.upstreams[name]) != "missing"

    def test_every_bundle_and_glue_skill_built(self):
        names = {p.name for p in self.skill_dirs()}
        expected = {
            f"{self.cur.name_prefix}{b.id}"
            for b in self.cur.bundles
            if b.kind != "upstream" or self.fetched(b.upstream)
        }
        for g in (ROOT / "glue").iterdir():
            if (g / "SKILL.md").is_file():
                needs = self.cur.glue_requires.get(g.name, [])
                if all((self.term / r).exists() for r in needs):
                    expected.add(g.name)
        self.assertEqual(names, expected)

    def test_prompts_json(self):
        prompts = json.loads((self.out / "openwebui" / "prompts.json").read_text(encoding="utf-8"))
        built = {p.name for p in self.skill_dirs()}
        cmds = [p["command"] for p in prompts]
        self.assertEqual(len(cmds), len(set(cmds)))
        for p in prompts:
            with self.subTest(prompt=p["command"]):
                self.assertEqual(set(p), {"command", "name", "content"})
                self.assertRegex(p["command"], r"^[a-zA-Z0-9_-]+$")
                for skill in re.findall(r"`(od-[\w-]+)`", p["content"]):
                    self.assertIn(skill, built, f"prompt names missing skill {skill}")
                # Open WebUI's form syntax: {{name | type:...}}; select needs a JSON options list.
                for name, typ in re.findall(r"{{\s*([^|}\s]+)\s*\|\s*([a-z-]+)", p["content"]):
                    self.assertIn(typ, {"text", "textarea", "select", "number", "checkbox", "date", "url"}, name)

    def test_phase_files_are_kept(self):
        """Every skill writes its own file and carries the keep-history rule, so a
        later phase (prototype) can't overwrite an earlier one (wireframe)."""
        by_name = {f"{self.cur.name_prefix}{b.id}": b for b in self.cur.bundles}
        for d in self.skill_dirs():
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            notes = text.split("## Runtime notes", 1)[-1].split("\n# ", 1)[0]
            with self.subTest(skill=d.name):
                self.assertRegex(text, r"Keep the project.s history|Projektverlauf erhalten")
                b = by_name.get(d.name)
                if b is None or b.kind == "upstream":
                    continue
                self.assertIn(f"This skill's file is **`{b.output}`**", notes)
                for cmd in re.findall(r"`(cp [^`]*template[^`]*)`", notes):
                    self.assertTrue(cmd.startswith("cp -n "), cmd)
                    self.assertTrue(cmd.endswith("/" + b.output), cmd)
        outputs = {b.id: b.output for b in self.cur.bundles}
        for b in self.cur.bundles:
            if "sketch" in b.phase:
                self.assertEqual(b.output, "wireframe.html", b.id)
        self.assertNotIn("index.html", {outputs[i] for i in outputs if i.startswith("wireframe-")})

    def test_no_preview_server_by_default(self):
        """Open WebUI's file sidebar renders HTML (with relative assets), so only the
        studio skill mentions a preview server, and only as an opt-in fallback."""
        files = list(self.skills.rglob("SKILL.md")) + list(self.od.glob("*.md")) + list((self.od / "frameworks").glob("*.md"))
        files += [self.out / "openwebui" / "system-prompt.md", self.out / "openwebui" / "persona-system-prompt.md"]
        for f in files:
            text = f.read_text(encoding="utf-8")
            with self.subTest(file=str(f.relative_to(self.out))):
                if f.parent.name == "od-design-studio":
                    self.assertIn("**Only if the student asks**", text)
                else:
                    self.assertNotIn("http.server", text)
        prompts = (self.out / "openwebui" / "prompts.json").read_text(encoding="utf-8")
        self.assertNotIn("http.server", prompts)
        self.assertNotIn("8080", prompts)

    def test_evidence_labels(self):
        """LABELS.md lists the configured scale; no skill or prompt uses an undefined
        bracket label, and the retired authorship tags are gone."""
        labels = (self.od / "LABELS.md").read_text(encoding="utf-8")
        letters = [l.letter for l in self.cur.evidence_labels]
        for l in self.cur.evidence_labels:
            self.assertIn(f"| **{l.letter}** | {l.name} |", labels)
        allowed = set(letters)
        texts = {p.relative_to(ROOT): p.read_text(encoding="utf-8") for p in (ROOT / "glue").rglob("*.md")}
        texts[Path("prompts.json")] = (self.out / "openwebui" / "prompts.json").read_text(encoding="utf-8")
        for name, text in texts.items():
            with self.subTest(file=str(name)):
                for letter in re.findall(r"`\[([A-Z])(?:[:\]])", text):
                    self.assertIn(letter, allowed, f"undefined evidence label [{letter}]")
                self.assertNotIn("`[AI]`", text)
                self.assertNotRegex(text, r"`\[S\]` student")
                self.assertNotIn("[synthetic,", text)
        self.assertIn("LABELS.md", (self.od / "STUDIO-MAP.md").read_text(encoding="utf-8"))

    def test_studio_map(self):
        text = (self.od / "STUDIO-MAP.md").read_text(encoding="utf-8")
        built = {p.name for p in self.skill_dirs()}
        for i, ph in enumerate(self.cur.phases, 1):
            with self.subTest(phase=ph.id):
                self.assertIn(f"## {i}. {ph.title}", text)
                self.assertIn(f"`{ph.output}`", text)
        for name in re.findall(r"\| `(od-[\w-]+)` \|", text):
            self.assertIn(name, built, f"STUDIO-MAP lists {name}, which isn't built")
        self.assertIn("What the studio cannot do", text)
        manifest = json.loads((self.out / "build-manifest.json").read_text(encoding="utf-8"))
        unphased = [s["name"] for s in manifest["skills"] if not s.get("phase")]
        self.assertEqual(unphased, [])

    def test_upstream_skills(self):
        ups = [b for b in self.cur.bundles if b.kind == "upstream" and self.fetched(b.upstream)]
        if not ups:
            self.skipTest("no upstream fetched (run fetch.py)")
        for b in ups:
            d = self.skills / f"{self.cur.name_prefix}{b.id}"
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=b.id):
                self.assertTrue((d / "LICENSE").is_file())
                self.assertIn(self.cur.upstreams[b.upstream].repo, text)
                for note in b.notes:
                    self.assertIn(note.strip()[:40], text)
                for pat in b.exclude:
                    top = pat.split("/")[0]
                    self.assertFalse((d / top).exists(), pat)
                meta = json.loads((d / "od-meta.json").read_text(encoding="utf-8"))
                self.assertIn(self.cur.upstreams[b.upstream].commit[:10], meta["source"])

    def test_extracts_are_clean_sections(self):
        if not self.fetched("gstack"):
            self.skipTest("gstack not fetched")
        for ex in self.cur.extracts:
            f = self.term / ex.to
            with self.subTest(extract=ex.to):
                self.assertTrue(f.is_file())
                body = f.read_text(encoding="utf-8")
                self.assertIn(ex.start, body)
                if ex.end:
                    self.assertNotIn(ex.end, body)
                self.assertNotIn("AUTO-GENERATED", body)
        self.assertTrue((self.od / "licenses" / "gstack-LICENSE").is_file())

    def test_skill_frontmatter_valid_for_open_webui(self):
        for d in self.skill_dirs():
            meta, body = frontmatter.parse((d / "SKILL.md").read_text(encoding="utf-8"))
            with self.subTest(skill=d.name):
                self.assertEqual(meta.get("name"), d.name)
                self.assertRegex(meta["name"], r"^[a-z0-9-]{1,64}$")
                self.assertTrue(meta.get("description"))
                self.assertLessEqual(len(meta["description"]), 1024)
                self.assertTrue(body.strip())

    def test_open_terminal_parser_reads_same_metadata(self):
        """Open Terminal lists machine skills with its own minimal parser
        (open_terminal/utils/skills.py): key: value lines, `|`/`>` blocks that
        are stripped per line, quotes trimmed but escapes kept. Emulate it."""

        def ot_parse(text):
            end = text.find("\n---", 4)
            lines, out, i = text[4:end].splitlines(), {}, 0
            while i < len(lines):
                line = lines[i]
                if not line.strip() or ":" not in line:
                    i += 1
                    continue
                key, value = (s.strip() for s in line.split(":", 1))
                if value in {">", "|"}:
                    block, i = [], i + 1
                    while i < len(lines) and lines[i].startswith((" ", "\t")):
                        block.append(lines[i].strip())
                        i += 1
                    out[key] = "\n".join(block) if value == "|" else " ".join(block)
                    continue
                out[key] = value.strip("\"'")
                i += 1
            return out

        for d in self.skill_dirs():
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            meta, _ = frontmatter.parse(text)
            with self.subTest(skill=d.name):
                ot = ot_parse(text)
                self.assertEqual(ot.get("name"), meta["name"])
                self.assertEqual(ot.get("description", "").strip(), meta["description"].strip())

    def test_referenced_kit_paths_exist(self):
        home = self.cur.home.rstrip("/")
        pattern = re.compile(re.escape(home) + r"/((?:od|\.agents)/[A-Za-z0-9_./-]+)")
        for d in self.skill_dirs():
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            for m in pattern.finditer(text):
                rel = m.group(1).rstrip(".,)`")
                if "<" in rel or "*" in rel or rel.endswith("-"):
                    continue
                with self.subTest(skill=d.name, path=rel):
                    self.assertTrue((self.term / rel).exists(), rel)

    def test_shell_commands_use_tilde(self):
        """Shell commands run as the student (sudo -u); only file tools map
        /home/user to the real home in multi-user mode."""
        home = re.escape(self.cur.home.rstrip("/"))
        shell = re.compile(r"`(?:cp|ls|cat|curl|test|grep|python3|mkdir|cd|rm|mv|find|unzip|zip)\b[^`]*" + home + r"/[^`]*`")
        files = [p for p in self.term.rglob("*.md")]
        for f in files:
            with self.subTest(file=str(f.relative_to(self.term))):
                self.assertIsNone(shell.search(f.read_text(encoding="utf-8")))

    def test_fonts_shipped_and_mapped(self):
        from odkit import fonts as fontmod
        if not any(fontmod.status(self.cur, f) == "ok" for f in self.cur.fonts.values()):
            self.skipTest("fonts not fetched (run fetch.py)")
        fonts_dir = self.od / "fonts"
        for fid in self.cur.fonts:
            d = fonts_dir / fid
            with self.subTest(font=fid):
                css = (d / "font.css").read_text(encoding="utf-8")
                self.assertIn("Open Font License", (d / "LICENSE").read_text(encoding="utf-8"))
                for ref in re.findall(r"url\(\./([^)]+)\)", css):
                    self.assertEqual((d / ref).read_bytes()[:4], b"wOF2", ref)
        for brand in self.cur.all_design_systems():
            md = self.od / "design-systems" / brand / "FONTS.md"
            with self.subTest(brand=brand):
                text = md.read_text(encoding="utf-8")
                for fid in re.findall(r"cp -r ~/od/fonts/([\w-]+) ", text):
                    self.assertTrue((fonts_dir / fid / "font.css").is_file(), fid)
        manifest = json.loads((self.out / "build-manifest.json").read_text(encoding="utf-8"))
        for brand, roles in manifest["brand_fonts"].items():
            with self.subTest(brand=brand):
                self.assertTrue(roles.get("display") or roles.get("body"), "no open font for display/body")

    def test_no_font_cdn_in_kit_files(self):
        """Kit-written files and rewritten companion CSS never point at a font CDN."""
        cdn = re.compile(r"fonts\.googleapis|fonts\.gstatic|fonts\.bunny|use\.typekit")
        for f in list((self.od / "design-systems").rglob("FONTS.md")) + list((self.od / "fonts").rglob("*.css")):
            self.assertIsNone(cdn.search(f.read_text(encoding="utf-8")), f)
        for cid, spec in self.cur.companion_fonts.items():
            f = self.od / "companions" / cid / spec["file"]
            if f.is_file():
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"@import\s+url\(['\"]?https?://")

    def test_no_dangling_relative_links(self):
        for d in self.skill_dirs():
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=d.name):
                self.assertNotRegex(text, r"\]\(\.\./")
                body = text.split("\n- **Not available here:**")[0] + text.split("Ask clarifying questions")[-1]
                self.assertNotIn(".od-skills/", body)

    def test_design_systems_and_craft(self):
        for brand in self.cur.all_design_systems():
            self.assertTrue((self.od / "design-systems" / brand / "DESIGN.md").is_file(), brand)
            self.assertFalse(list((self.od / "design-systems" / brand).glob("DESIGN-*.md")), brand)
        self.assertTrue((self.od / "craft" / "anti-ai-slop.md").is_file())
        self.assertTrue((self.od / "frameworks" / "deck-skeleton.html").is_file())
        self.assertTrue((self.od / "CATALOG.md").is_file())

    def test_companion_excludes(self):
        html_ppt = self.od / "companions" / "html-ppt"
        self.assertTrue((html_ppt / "assets" / "runtime.js").is_file())
        self.assertFalse((html_ppt / "docs").exists())
        self.assertFalse((html_ppt / "scripts").exists())

    def test_zip_matches_tree(self):
        with zipfile.ZipFile(self.out / "openwebui" / "od-skills.zip") as zf:
            names = zf.namelist()
        tops = {n.split("/", 1)[0] for n in names}
        self.assertEqual(tops, {p.name for p in self.skill_dirs()})
        for t in tops:
            self.assertIn(f"{t}/SKILL.md", names)

    def test_open_webui_size_limits(self):
        for d in self.skill_dirs():
            files = [p for p in d.rglob("*") if p.is_file()]
            self.assertLessEqual(len(files), package.OWUI_FILES_PER_SKILL, d.name)
            self.assertLessEqual(sum(p.stat().st_size for p in files), package.OWUI_SKILL_LIMIT, d.name)

    def test_manifest(self):
        data = json.loads((self.out / "build-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["skills"]), len(self.skill_dirs()))
        self.assertTrue(data["open_design_commit"])


if __name__ == "__main__":
    unittest.main()
