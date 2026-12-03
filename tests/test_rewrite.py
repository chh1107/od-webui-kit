import unittest

from odkit import frontmatter, rewrite

PATHS = rewrite.Paths()

DASHBOARD = """---
name: dashboard
description: |
  Admin dashboard in one HTML file.
  Trigger keywords: "dashboard".
triggers:
  - "dashboard"
  - "后台"
od:
  mode: prototype
  design_system:
    requires: true
  craft:
    requires: [typography, not-a-craft]
---

# Dashboard

1. Read the active DESIGN.md (injected above).
2. Tag regions with `data-od-id`.

<artifact identifier="x" type="text/html">...</artifact>
"""


def run(text, **kw):
    kw.setdefault("available_craft", {"typography", "color"})
    return rewrite.rewrite(text, bundle_id=kw.pop("bundle_id", "dashboard"), paths=PATHS, **kw)


class DescriptionTests(unittest.TestCase):
    def test_strips_trigger_tail_and_appends_latin_triggers(self):
        res = run(DASHBOARD)
        self.assertEqual(res.description, "Admin dashboard in one HTML file. Triggers: dashboard.")

    def test_override_wins(self):
        res = run(DASHBOARD, description_override="Custom text")
        self.assertEqual(res.description, "Custom text.")

    def test_limit(self):
        long = "word " * 400
        self.assertLessEqual(len(rewrite.build_description({"description": long}, None)), rewrite.DESCRIPTION_LIMIT)


class RewriteTests(unittest.TestCase):
    def test_frontmatter_is_minimal_and_parseable(self):
        res = run(DASHBOARD)
        meta, body = frontmatter.parse(res.skill_md)
        self.assertEqual(set(meta), {"name", "description"})
        self.assertEqual(meta["name"], "od-dashboard")
        self.assertIn("# Dashboard", body)

    def test_runtime_notes(self):
        md = run(DASHBOARD).skill_md
        self.assertIn("## Runtime notes", md)
        self.assertIn("/home/user/od/design-systems/<brand>/USAGE.md", md)
        self.assertIn("/home/user/od/craft/typography.md", md)
        self.assertIn("Ignore `<artifact>` instructions", md)
        self.assertIn("`data-od-id` attributes", md)
        self.assertIn("/home/user/projects/<short-slug>/", md)
        # File-tool paths stay absolute; `~/` only appears inside shell commands.
        self.assertNotRegex(md.split("# Dashboard")[0], r"(?:read|work in|read_file\W+)`~/")

    def test_missing_craft_warns(self):
        res = run(DASHBOARD)
        self.assertTrue(any("not-a-craft" in w for w in res.warnings))
        self.assertNotIn("not-a-craft.md", res.skill_md)

    def test_design_system_opt_out(self):
        text = DASHBOARD.replace("requires: true", "requires: false")
        self.assertIn("brings its own visual language", run(text).skill_md)

    def test_fixed_brand(self):
        md = run(DASHBOARD, brands=["kami"]).skill_md
        self.assertIn("always uses `kami`", md)

    def test_deck_without_seed_gets_framework(self):
        text = DASHBOARD.replace("mode: prototype", "mode: deck")
        self.assertIn("deck-skeleton.html` and follow", run(text).skill_md)

    def test_deck_with_seed_keeps_own_runtime(self):
        text = DASHBOARD.replace("mode: prototype", "mode: deck") + "\nCopy `assets/template.html`.\n"
        self.assertIn("keep the seed's own navigation", run(text, has_assets=True).skill_md)

    def test_companion_and_sibling_paths(self):
        body = (
            "---\nname: p\ndescription: d\n---\n"
            "See [`master`](../html-ppt/SKILL.md) and `design-templates/html-ppt/assets/base.css`.\n"
            "Sister of [`kami-landing`](../kami-landing/) and [`simple`](../simple-deck/SKILL.md).\n"
            "Protocol: [docs](../../docs/skills-protocol.md).\n"
        )
        md = rewrite.rewrite(
            body, bundle_id="p", paths=PATHS, companions=["html-ppt"], shipped={"simple-deck": "od-simple-deck"}
        ).skill_md
        self.assertIn("](/home/user/od/companions/html-ppt/SKILL.md)", md)
        self.assertIn("`/home/user/od/companions/html-ppt/assets/base.css`", md)
        self.assertIn("`kami-landing` (not included in this kit)", md)
        self.assertIn("](/home/user/.agents/skills/od-simple-deck/SKILL.md)", md)
        self.assertIn("docs (Open Design docs)", md)
        self.assertNotIn("](../", md)

    def test_output_name_and_history_rule(self):
        md = run(DASHBOARD, output="wireframe.html", has_assets=True).skill_md
        self.assertIn("This skill's file is **`wireframe.html`**", md)
        self.assertIn("cp -n ", md)
        self.assertIn("/<slug>/wireframe.html`", md)
        self.assertIn("Keep the project's history", md)
        self.assertIn("Earlier phases", md)
        proto = run(DASHBOARD).skill_md
        self.assertIn("Build on the wireframe", proto)

    def test_upstream_profile(self):
        text = "---\nname: copywriting\ndescription: \"Write copy.\"\n---\n\n# Copywriting\n\nSee [refs](references/x.md).\n"
        res = rewrite.rewrite(
            text, bundle_id="copywriting", paths=PATHS, origin="https://example.org/repo skills/copywriting @ abc",
            extra_notes=["**Extra:** do the thing."],
        )
        md = res.skill_md
        self.assertIn("Packaged by od-webui-kit from https://example.org/repo", md)
        self.assertIn("- **Extra:** do the thing.", md)
        self.assertIn("](references/x.md)", md)  # upstream body untouched
        self.assertNotIn("Ignore `<artifact>`", md)
        self.assertNotIn("Design system:", md)
        self.assertEqual(frontmatter.parse(md)[0]["name"], "od-copywriting")

    def test_extra_notes_on_open_design_skill(self):
        self.assertIn("- **Extra:** x", run(DASHBOARD, extra_notes=["**Extra:** x"]).skill_md)

    def test_shell_spelling(self):
        self.assertEqual(PATHS.sh("/home/user/projects"), "~/projects")
        self.assertEqual(PATHS.sh("/home/user"), "~")
        self.assertEqual(PATHS.sh("/elsewhere/x"), "/elsewhere/x")
        md = run(DASHBOARD).skill_md
        self.assertIn("cp -n ~/.agents/skills/od-dashboard/assets/template.html ~/projects/<slug>/index.html", run(DASHBOARD, has_assets=True).skill_md)
        self.assertIn("no server needed", md)
        self.assertIn("`ls ~/od/design-systems`", md)
        self.assertIn("in `run_command` write `~/…`", md)

    def test_custom_home(self):
        md = rewrite.rewrite(DASHBOARD, bundle_id="dashboard", paths=rewrite.Paths(home="/srv/u")).skill_md
        self.assertIn("/srv/u/od/design-systems", md)
        self.assertNotIn("/home/user", md)


if __name__ == "__main__":
    unittest.main()
