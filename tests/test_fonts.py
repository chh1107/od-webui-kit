import tempfile
import textwrap
import unittest
from pathlib import Path

from odkit import curation, fonts

CONFIG = """
[[font]]
id = "inter"
family = "Inter Variable"
package = "@fontsource-variable/inter"
version = "5.3.0"

[[font]]
id = "jetbrains-mono"
family = "JetBrains Mono Variable"
package = "@fontsource-variable/jetbrains-mono"
version = "5.3.0"

[font_substitutes]
"sohne-var" = { font = "inter", why = "close grotesk" }
"Inter" = { font = "inter", why = "same face" }
"SF Mono" = { font = "jetbrains-mono", why = "open mono" }
"""

TOKENS = """
:root {
  --font-display: "sohne-var", "Söhne", -apple-system, sans-serif;
  --font-body: "Inter", system-ui, sans-serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, monospace;
}
:root[lang="ja"] { --font-display: "Hiragino Sans", sans-serif; }
"""


def load(text=CONFIG):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.toml"
        p.write_text(textwrap.dedent(text), encoding="utf-8")
        return curation.load(p)


class MappingTests(unittest.TestCase):
    def test_map_brand_first_block_only(self):
        maps = fonts.map_brand(TOKENS, load())
        self.assertEqual([(m.role, m.brand_face, m.font_id) for m in maps],
                         [("display", "sohne-var", "inter"), ("body", "Inter", "inter"), ("mono", "SF Mono", "jetbrains-mono")])

    def test_unmapped_face(self):
        maps = fonts.map_brand(':root{--font-display: "Mystery Sans", sans-serif;}', load())
        self.assertEqual((maps[0].brand_face, maps[0].font_id), ("Mystery Sans", None))

    def test_fonts_md_uses_shell_tilde_and_local_links(self):
        cur = load()
        md = fonts.render_fonts_md("acme", fonts.map_brand(TOKENS, cur), cur, "/home/user", "od")
        self.assertIn("cp -r ~/od/fonts/inter ~/projects/<slug>/fonts/", md)
        self.assertIn('<link rel="stylesheet" href="fonts/inter/font.css">', md)
        self.assertIn("--font-display: 'Inter Variable', \"sohne-var\"", md)
        self.assertNotIn("googleapis", md)

    def test_config_validation(self):
        with self.assertRaises(curation.CurationError):
            load(CONFIG + '"X" = { font = "nope" }\n')
        with self.assertRaises(curation.CurationError):
            load('[[font]]\nid = "a"\nfamily = "A"\npackage = "@fontsource/a"\nversion = "1"\n')  # static w/o weights


class BuildFontTests(unittest.TestCase):
    def test_build_font_keeps_latin_woff2_only(self):
        cur = load()
        font = cur.fonts["inter"]
        with tempfile.TemporaryDirectory() as d:
            cur.fonts_dir = Path(d) / "vendor"
            src = fonts.font_dir(cur, font)
            (src / "files").mkdir(parents=True)
            (src / "LICENSE").write_text("Copyright X\nSIL Open Font License\n", encoding="utf-8")
            css = ""
            for sub in ("cyrillic", "latin-ext", "latin"):
                name = f"inter-{sub}-wght-normal.woff2"
                (src / "files" / name).write_bytes(b"wOF2")
                css += f"/* inter-{sub}-wght-normal */\n@font-face {{\n  font-family: 'Inter Variable';\n  src: url(./files/{name}) format('woff2-variations');\n}}\n\n"
            (src / "index.css").write_text(css, encoding="utf-8")
            shipped = fonts.build_font(cur, font, Path(d) / "out")
            self.assertEqual(shipped.files, ["inter-latin-ext-wght-normal.woff2", "inter-latin-wght-normal.woff2"])
            out = (Path(d) / "out" / "inter" / "font.css").read_text(encoding="utf-8")
            self.assertIn("url(./inter-latin-wght-normal.woff2)", out)
            self.assertNotIn("cyrillic", out.split("*/", 1)[1])
            self.assertTrue((Path(d) / "out" / "inter" / "LICENSE").is_file())

    def test_integrity(self):
        import base64
        import hashlib
        blob = b"abc"
        good = "sha512-" + base64.b64encode(hashlib.sha512(blob).digest()).decode()
        fonts._check_integrity(blob, good)
        with self.assertRaises(fonts.FontError):
            fonts._check_integrity(b"abd", good)


if __name__ == "__main__":
    unittest.main()
