import tempfile
import textwrap
import unittest
from pathlib import Path

from odkit import curation, package


def load(text):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.toml"
        p.write_text(textwrap.dedent(text), encoding="utf-8")
        return curation.load(p)


class CurationTests(unittest.TestCase):
    def test_upstream_bundle(self):
        c = load(
            """
            [[upstream]]
            name = "ms"
            repo = "https://example.org/ms"
            commit = "abc123"
            [[bundle]]
            id = "copywriting"
            kind = "upstream"
            upstream = "ms"
            path = "skills/copywriting"
            category = "Copy"
            notes = ["n1"]
            """
        )
        b = c.bundles[0]
        self.assertEqual(b.source_dir(c.source, c.upstreams), c.upstreams["ms"].path / "skills/copywriting")
        self.assertTrue(str(c.upstreams["ms"].path).endswith("vendor/ms"))
        self.assertEqual(b.origin(c.upstreams), "https://example.org/ms skills/copywriting @ abc123")
        self.assertEqual(b.notes, ["n1"])

    def test_upstream_bundle_needs_known_upstream(self):
        with self.assertRaises(curation.CurationError):
            load('[[bundle]]\nid = "x"\nkind = "upstream"\nupstream = "nope"\npath = "p"\ncategory = "c"\n')

    def test_path_only_for_upstream(self):
        with self.assertRaises(curation.CurationError):
            load('[[bundle]]\nid = "x"\nkind = "skill"\npath = "p"\ncategory = "c"\n')

    def test_unknown_key(self):
        with self.assertRaises(curation.CurationError):
            load('[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\ncolour = "red"\n')

    def test_extract_needs_known_upstream(self):
        with self.assertRaises(curation.CurationError):
            load('[[extract]]\nupstream = "nope"\nfile = "f"\nstart = "# A"\nto = "x.md"\n')


class PhaseTests(unittest.TestCase):
    BASE = """
    [[phase]]
    id = "ideate"
    title = "Ideate"
    goal = "g"
    output = "ideas.md"
    [[phase]]
    id = "test"
    title = "Test"
    goal = "g"
    output = "t.md"
    """

    def test_bundle_phase_list(self):
        c = load(self.BASE + '[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\nphase = ["ideate", "test"]\n')
        self.assertEqual(c.bundles[0].phase, ["ideate", "test"])
        self.assertEqual([p.id for p in c.phases], ["ideate", "test"])

    def test_output_default_and_override(self):
        c = load(self.BASE + '[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\nphase = "ideate"\n'
                 '[[bundle]]\nid = "y"\nkind = "skill"\ncategory = "c"\nphase = "ideate"\noutput = "y.html"\n')
        self.assertEqual([b.output for b in c.bundles], ["ideas.md", "y.html"])
        with self.assertRaises(curation.CurationError):
            load(self.BASE + '[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\nphase = "ideate"\noutput = "../x.html"\n')

    def test_unknown_phase(self):
        with self.assertRaises(curation.CurationError):
            load(self.BASE + '[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\nphase = "pitch"\n')

    def test_missing_phase(self):
        with self.assertRaises(curation.CurationError):
            load(self.BASE + '[[bundle]]\nid = "x"\nkind = "skill"\ncategory = "c"\n')


class EvidenceLabelTests(unittest.TestCase):
    def test_labels(self):
        c = load('[[evidence_label]]\nletter = "A"\nname = "Assumption"\nmeaning = "m"\n'
                 '[[evidence_label]]\nletter = "R"\nname = "Real"\nmeaning = "m"\nsource = "pseudonym"\n')
        self.assertEqual([l.letter for l in c.evidence_labels], ["A", "R"])
        self.assertEqual(c.evidence_labels[1].source, "pseudonym")

    def test_bad_letter(self):
        for bad in ('"a"', '"AB"', '""'):
            with self.subTest(letter=bad), self.assertRaises(curation.CurationError):
                load(f'[[evidence_label]]\nletter = {bad}\nname = "x"\nmeaning = "m"\n')

    def test_duplicate_letter(self):
        with self.assertRaises(curation.CurationError):
            load('[[evidence_label]]\nletter = "A"\nname = "x"\nmeaning = "m"\n' * 2)


class ExtractSectionTests(unittest.TestCase):
    def test_section_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.md"
            f.write_text("# Intro\nx\n## Keep\na\nb\n## Next\nc\n", encoding="utf-8")
            ex = curation.Extract(upstream="u", file="s.md", start="## Keep", end="## Next", to="o.md")
            self.assertEqual(package.extract_section(f, ex), "## Keep\na\nb")
            ex.end = None
            self.assertEqual(package.extract_section(f, ex), "## Keep\na\nb\n## Next\nc")
            ex.start = "## Missing"
            with self.assertRaises(ValueError):
                package.extract_section(f, ex)


if __name__ == "__main__":
    unittest.main()
