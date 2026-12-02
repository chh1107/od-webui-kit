import unittest

from odkit import frontmatter as fm


class SplitTests(unittest.TestCase):
    def test_no_frontmatter(self):
        self.assertEqual(fm.split("# Title\n"), (None, "# Title\n"))

    def test_split(self):
        raw, body = fm.split("---\nname: x\n---\n# Body\n")
        self.assertEqual(raw, "name: x")
        self.assertEqual(body, "# Body\n")

    def test_unterminated(self):
        with self.assertRaises(fm.FrontmatterError):
            fm.split("---\nname: x\n")


class LoadsTests(unittest.TestCase):
    def test_scalars(self):
        self.assertEqual(
            fm.loads("a: 1\nb: 1.5\nc: true\nd: null\ne: plain text\nf: 'it''s'\ng: \"q \\\"x\\\"\""),
            {"a": 1, "b": 1.5, "c": True, "d": None, "e": "plain text", "f": "it's", "g": 'q "x"'},
        )

    def test_nested_maps_and_lists(self):
        text = (
            "od:\n"
            "  mode: deck\n"
            "  design_system:\n"
            "    requires: true\n"
            "    sections: [color, typography]\n"
            "  craft:\n"
            "    requires:\n"
            "      - typography\n"
            "      - color\n"
            "triggers:\n"
            "- a\n"
            "- \"b c\"\n"
        )
        self.assertEqual(
            fm.loads(text),
            {
                "od": {
                    "mode": "deck",
                    "design_system": {"requires": True, "sections": ["color", "typography"]},
                    "craft": {"requires": ["typography", "color"]},
                },
                "triggers": ["a", "b c"],
            },
        )

    def test_list_of_maps(self):
        text = "inputs:\n  - name: brief\n    type: string\n  - name: n\n    default: 3\n"
        self.assertEqual(fm.loads(text), {"inputs": [{"name": "brief", "type": "string"}, {"name": "n", "default": 3}]})

    def test_block_scalars(self):
        text = "lit: |\n  line one\n  line two\nfold: >\n  a\n  b\nstrip: |-\n  s\n"
        self.assertEqual(fm.loads(text), {"lit": "line one\nline two\n", "fold": "a b\n", "strip": "s"})
        # Like PyYAML: a block that ends the stream without a newline is not clipped to one.
        self.assertEqual(fm.loads("last: |\n  end"), {"last": "end"})
        self.assertEqual(fm.loads("last: |\n  end\n"), {"last": "end\n"})

    def test_comments(self):
        self.assertEqual(fm.loads("# c\na: x # trailing\nb: 'x # not a comment'"), {"a": "x", "b": "x # not a comment"})

    def test_rejects_anchors(self):
        with self.assertRaises(fm.FrontmatterError):
            fm.loads("a: &anchor x")

    def test_parse_requires_mapping(self):
        with self.assertRaises(fm.FrontmatterError):
            fm.parse("---\n- a\n---\n")


if __name__ == "__main__":
    unittest.main()
