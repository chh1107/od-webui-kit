import contextlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("persona_lab", ROOT / "glue" / "tools" / "persona_lab.py")
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)

STUDY = {
    "project": "bahn", "study": "s1", "mode": "concept-reaction",
    "personas": ["commuter", "rejecter"], "runs_per_persona": 3,
    "concepts": [{"id": "A", "name": "Guarantee"}, {"id": "B", "name": "Countdown"}],
    "variation": {"commuter": {"delay": ["5", "15", "25"]}},
}


def make_study(d: Path, study=STUDY) -> Path:
    s = d / "s1"
    (s / "cards").mkdir(parents=True)
    for p in study["personas"]:
        (s / "cards" / f"{p}.md").write_text(f"# {p}\n", encoding="utf-8")
    (s / "study.json").write_text(json.dumps(study), encoding="utf-8")
    return s


def write_run(s: Path, rid: str, answers: dict, transcript: str, synthetic=True, mode="concept-reaction"):
    slot = pl.read_slot(s / "slots" / f"{rid}.md")
    block = {"run": slot["run_code"], "synthetic": synthetic, "mode": mode, "model_label": "persona-a", "answers": answers}
    (s / "runs" / f"{rid}.md").write_text(
        f"# Run\n\n## Transcript\n\n{transcript}\n\n## Answers\n\n```json\n{json.dumps(block)}\n```\n", encoding="utf-8")


def answers(lik_a, lik_b, choice):
    return {"reaction": {"A": "ok", "B": "ok"}, "likelihood": {"A": lik_a, "B": lik_b},
            "against": {"A": "cost", "B": "noise"}, "choice": choice, "why": "because"}


class PlanTests(unittest.TestCase):
    def test_plan_writes_slots_with_rotation_and_variation(self):
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            codes = pl.plan(s)
            self.assertEqual(len(codes), 6)
            self.assertEqual(codes[0], "bahn/s1/commuter/r01")
            orders = [[c["id"] for c in pl.read_slot(s / "slots" / f"commuter-r0{n}.md")["concepts_in_order"]] for n in (1, 2, 3)]
            self.assertEqual(orders, [["A", "B"], ["B", "A"], ["A", "B"]])
            delays = sorted(pl.read_slot(s / "slots" / f"commuter-r0{n}.md")["situation_variation"]["delay"] for n in (1, 2, 3))
            self.assertEqual(delays, ["15", "25", "5"])  # each value exactly once
            self.assertEqual(pl.read_slot(s / "slots" / "rejecter-r01.md")["situation_variation"], {})
            with self.assertRaises(pl.StudyError):
                pl.plan(s)  # refuses to overwrite

    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            bad = dict(STUDY, personas=["Bad Name"])
            with self.assertRaises(pl.StudyError):
                pl.load_study(make_study(Path(d), bad))
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            (s / "cards" / "rejecter.md").unlink()
            with self.assertRaises(pl.StudyError):
                pl.load_study(s)


class StatsTests(unittest.TestCase):
    def test_counts_warnings_and_exclusions(self):
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            pl.plan(s)
            write_run(s, "commuter-r01", answers(4, 2, "A"), "first run text about trains")
            write_run(s, "commuter-r02", answers(5, 3, "A"), "a completely different story about a bus and coffee")
            write_run(s, "commuter-r03", answers(2, 4, "B"), "third: missed the meeting, called the boss, took a taxi")
            write_run(s, "rejecter-r01", answers(1, 2, "none"), "I just drive.")
            write_run(s, "rejecter-r02", answers(1, 2, "none"), "Not synthetic-marked", synthetic=False)
            st = pl.compute_stats(s)
            choice = st["results"]["choice"]["groups"]
            self.assertEqual(choice["commuter"]["_"]["counts"], {"A": 2, "B": 1, "none": 0})
            self.assertEqual(choice["all"]["_"]["n"], 4)
            lik = st["results"]["likelihood"]["groups"]["commuter"]["A"]
            self.assertEqual((lik["n"], lik["mean"], lik["min"], lik["max"]), (3, 3.67, 2, 5))
            text = " ".join(st["warnings"])
            self.assertIn("not marked", text)
            self.assertIn("rejecter: 1 of 3 planned runs completed", text)
            self.assertIn("one Persona model", text)
            self.assertTrue(st["synthetic"])
            self.assertEqual(st["evidence_label"], "S")
            self.assertTrue(st["sample"].startswith("[S: s1]"))
            md = pl.render_stats_md(st)
            self.assertIn("SYNTHETIC", md)
            self.assertIn("A: 2 of 3", md)
            self.assertIn("SYNTHETIC", pl.render_stats_html(st))

    def test_invalid_answers_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            pl.plan(s)
            write_run(s, "commuter-r01", answers(9, 2, "maybe"), "x")
            write_run(s, "commuter-r02", answers(3, 3, "A"), "same transcript " * 20)
            write_run(s, "commuter-r03", answers(3, 3, "A"), "same transcript " * 20)
            st = pl.compute_stats(s)
            text = " ".join(st["warnings"])
            self.assertIn("is not an integer 1–5", text)
            self.assertIn("is not one of", text)
            self.assertIn("near-identical", text)

    def test_practice_runs_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            study = dict(STUDY, mode="explore-practice", concepts=[], questions=[])
            s = make_study(Path(d), study)
            pl.plan(s)
            write_run(s, "commuter-r01", {}, "practice", mode="explore-practice")
            st = pl.compute_stats(s)
            self.assertEqual(st["runs"], [])
            self.assertIn("practice runs excluded: 1", st["sample"])

    def test_cli_status(self):
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pl.main(["plan", str(s)]), 0)
            out = pl.status(s)
            self.assertIn("commuter: 0 of 3 runs done", out)
            self.assertIn("missing: bahn/s1/rejecter/r03", out)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pl.main(["stats", str(s)]), 0)
            self.assertTrue((s / "stats.html").is_file())


class PromptConsistencyTests(unittest.TestCase):
    def test_persona_prompt_matches_slot_paths(self):
        prompt = (ROOT / "glue" / "persona-system-prompt.md").read_text(encoding="utf-8")
        self.assertIn("/personas/studies/<study>/slots/<persona>-<run>.md", prompt)
        self.assertIn('"synthetic": true', prompt)
        with tempfile.TemporaryDirectory() as d:
            s = make_study(Path(d))
            pl.plan(s)
            slot = (s / "slots" / "commuter-r01.md")
            self.assertTrue(slot.is_file())
            self.assertRegex(pl.read_slot(slot)["run_file"], r"/runs/commuter-r01\.md$")


if __name__ == "__main__":
    unittest.main()
