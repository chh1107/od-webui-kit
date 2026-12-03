#!/usr/bin/env python3
"""Persona lab helper: plan synthetic interview runs, track them, count the results.

    python3 persona_lab.py plan   STUDY_DIR [--force]   write slots/ from study.json
    python3 persona_lab.py status STUDY_DIR             planned vs completed runs, missing run codes
    python3 persona_lab.py stats  STUDY_DIR             read runs/, write stats.json, stats.md, stats.html

A study folder (``projects/<slug>/personas/studies/<study>/``) holds:

    study.json          plan written by the Design Studio (see STUDY FORMAT below)
    study.md            human-readable plan incl. hypotheses (never shown to the Persona model)
    cards/<persona>.md  what the Persona model may know about one persona
    slots/<p>-rNN.md    one planned run each (written by `plan`)
    runs/<p>-rNN.md     one completed run each (written by the Persona model, SYNTHETIC)
    coding.json         optional theme coding of text answers (written by the Design Studio)

Each slot fixes the concept order (rotated across runs so the first concept
shown isn't favoured) and the situational variation for that run (values
cycled in a per-persona shuffled order, so every value appears about equally
often). Runs are counted only when they come from separate slots, i.e.
separate Persona chats; practice runs are never counted.

STUDY FORMAT (study.json):

    {
      "project": "bahn-commuter",            # project folder slug
      "study": "s1-concepts",                # study folder name
      "mode": "concept-reaction",            # or "explore-sample", "explore-practice"
      "language": "English",
      "personas": ["late-commuter", "rejecter"],   # ids; cards/<id>.md must exist
      "runs_per_persona": 3,
      "concepts": [{"id": "A", "name": "…", "description": "…"}],   # concept-reaction only
      "questions": [                          # optional for concept-reaction (defaults below)
        {"id": "q1", "text": "…", "code": {"type": "text"}},
        {"id": "q2", "text": "…", "per_concept": true, "code": {"type": "scale", "min": 1, "max": 5}},
        {"id": "q3", "text": "…", "code": {"type": "choice", "options": ["A", "B", "none"]}}
      ],
      "variation": {"late-commuter": {"delay": ["5 min", "15 min"], "time pressure": ["high", "medium"]}},
      "seed": 1
    }

Standard library only, so it runs in any Open Terminal sandbox.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import json
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

MODES = ("concept-reaction", "explore-sample", "explore-practice")
SAMPLE_MODES = ("concept-reaction", "explore-sample")
CODE_TYPES = ("scale", "choice", "text")

DEFAULT_CONCEPT_QUESTIONS = [
    {"id": "reaction", "per_concept": True, "code": {"type": "text"},
     "text": "Here is an idea: {concept}. What's your first reaction, honestly?"},
    {"id": "likelihood", "per_concept": True, "code": {"type": "scale", "min": 1, "max": 5},
     "text": "The next time you're in this situation, how likely would you be to use it? (1 = certainly not, 5 = certainly)"},
    {"id": "against", "per_concept": True, "code": {"type": "text"},
     "text": "What would stop you from using it?"},
    {"id": "choice", "per_concept": False, "code": {"type": "choice"},
     "text": "If you could have only one of these, which would it be, or none of them?"},
    {"id": "why", "per_concept": False, "code": {"type": "text"},
     "text": "Why that one (or why none)?"},
]

SYNTHETIC_BANNER = "SYNTHETIC (S): simulated interviews with AI personas, not real participants."
EVIDENCE_LABEL = "S"  # the course's label for synthetic evidence (od/LABELS.md)


class StudyError(ValueError):
    pass


# -- study ------------------------------------------------------------------------

def load_study(study_dir: Path) -> dict:
    path = study_dir / "study.json"
    if not path.is_file():
        raise StudyError(f"{path} not found")
    try:
        study = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StudyError(f"study.json is not valid JSON: {exc}") from exc
    for key in ("project", "study", "mode", "personas"):
        if not study.get(key):
            raise StudyError(f"study.json: `{key}` is required")
    if study["mode"] not in MODES:
        raise StudyError(f"study.json: mode must be one of {', '.join(MODES)}")
    study.setdefault("language", "English")
    study.setdefault("runs_per_persona", 3)
    study.setdefault("variation", {})
    study.setdefault("seed", int(hashlib.sha256(study["study"].encode()).hexdigest()[:8], 16))
    if not isinstance(study["runs_per_persona"], int) or not 1 <= study["runs_per_persona"] <= 50:
        raise StudyError("study.json: runs_per_persona must be an integer from 1 to 50")
    concepts = study.get("concepts") or []
    if study["mode"] == "concept-reaction":
        if len(concepts) < 1:
            raise StudyError("study.json: concept-reaction needs `concepts`")
        if not study.get("questions"):
            study["questions"] = [dict(q) for q in DEFAULT_CONCEPT_QUESTIONS]
    elif study["mode"] == "explore-sample" and not study.get("questions"):
        raise StudyError("study.json: explore-sample needs `questions`")
    study.setdefault("questions", [])
    ids = set()
    for c in concepts:
        if not c.get("id") or not c.get("name"):
            raise StudyError("study.json: every concept needs `id` and `name`")
        if c["id"] in ids:
            raise StudyError(f"study.json: concept id {c['id']!r} used twice")
        ids.add(c["id"])
    qids = set()
    for q in study["questions"]:
        if not q.get("id") or not q.get("text"):
            raise StudyError("study.json: every question needs `id` and `text`")
        if q["id"] in qids:
            raise StudyError(f"study.json: question id {q['id']!r} used twice")
        qids.add(q["id"])
        q.setdefault("per_concept", False)
        code = q.setdefault("code", {"type": "text"})
        if code.get("type") not in CODE_TYPES:
            raise StudyError(f"question {q['id']}: code type must be one of {', '.join(CODE_TYPES)}")
        if q["per_concept"] and not concepts:
            raise StudyError(f"question {q['id']}: per_concept needs `concepts`")
        if code["type"] == "scale":
            code.setdefault("min", 1)
            code.setdefault("max", 5)
            if code["min"] >= code["max"]:
                raise StudyError(f"question {q['id']}: scale min must be below max")
        if code["type"] == "choice" and not code.get("options"):
            if study["mode"] == "concept-reaction":
                code["options"] = [c["id"] for c in concepts] + ["none"]
            else:
                raise StudyError(f"question {q['id']}: choice needs `options`")
    for p in study["personas"]:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", p):
            raise StudyError(f"persona id {p!r}: use lowercase letters, digits and hyphens")
        if not (study_dir / "cards" / f"{p}.md").is_file():
            raise StudyError(f"cards/{p}.md is missing")
    for p in study["variation"]:
        if p not in study["personas"]:
            raise StudyError(f"variation for unknown persona {p!r}")
    return study


def run_id(persona: str, n: int) -> str:
    return f"{persona}-r{n:02d}"


def run_code(study: dict, persona: str, n: int) -> str:
    return f"{study['project']}/{study['study']}/{persona}/r{n:02d}"


def concept_order(study: dict, persona_index: int, n: int) -> list[dict]:
    concepts = study.get("concepts") or []
    if not concepts:
        return []
    k = (n - 1 + persona_index) % len(concepts)
    return concepts[k:] + concepts[:k]


def variation_for(study: dict, persona: str, n: int) -> dict:
    out = {}
    for dim, values in (study["variation"].get(persona) or {}).items():
        if not values:
            continue
        order = list(values)
        random.Random(f"{study['seed']}:{persona}:{dim}").shuffle(order)
        out[dim] = order[(n - 1) % len(order)]
    return out


def answer_template(study: dict, concepts: list[dict]) -> dict:
    tpl: dict = {}
    for q in study["questions"]:
        code = q["code"]
        hint = {"scale": f"<integer {code.get('min')}–{code.get('max')}>",
                "choice": "<one of: " + ", ".join(map(str, code.get("options", []))) + ">",
                "text": "<one or two short sentences, persona's words>"}[code["type"]]
        tpl[q["id"]] = {c["id"]: hint for c in concepts} if q["per_concept"] else hint
    return tpl


# -- plan ---------------------------------------------------------------------------

def plan(study_dir: Path, force: bool = False) -> list[str]:
    study = load_study(study_dir)
    slots = study_dir / "slots"
    existing = sorted(slots.glob("*.md")) if slots.is_dir() else []
    if existing and not force:
        raise StudyError(f"slots/ already has {len(existing)} files; use --force to rewrite (runs keep their old slots)")
    slots.mkdir(parents=True, exist_ok=True)
    (study_dir / "runs").mkdir(exist_ok=True)
    codes = []
    base = study_dir.resolve()
    for pi, persona in enumerate(study["personas"]):
        for n in range(1, study["runs_per_persona"] + 1):
            rid, code = run_id(persona, n), run_code(study, persona, n)
            concepts = concept_order(study, pi, n)
            variation = variation_for(study, persona, n)
            slot = {
                "run_code": code,
                "mode": study["mode"],
                "language": study["language"],
                "persona": persona,
                "persona_card": str(base / "cards" / f"{persona}.md"),
                "run_file": str(base / "runs" / f"{rid}.md"),
                "situation_variation": variation,
                "concepts_in_order": concepts,
                "questions": study["questions"] if study["mode"] in SAMPLE_MODES else [],
                "answer_template": answer_template(study, concepts) if study["mode"] in SAMPLE_MODES else {},
            }
            (slots / f"{rid}.md").write_text(render_slot(slot), encoding="utf-8")
            codes.append(code)
    return codes


def render_slot(slot: dict) -> str:
    lines = [
        "<!-- persona-lab slot, written by persona_lab.py plan. Do not edit; re-plan instead. -->",
        f"# Run slot {slot['run_code']}",
        "",
        f"- **Mode:** {slot['mode']}",
        f"- **Language:** {slot['language']}",
        f"- **Persona card:** `{slot['persona_card']}` (read it, nothing else)",
        f"- **Save the run to:** `{slot['run_file']}`",
    ]
    if slot["situation_variation"]:
        lines.append("- **In this run, the situation is:** "
                     + "; ".join(f"{k}: {v}" for k, v in slot["situation_variation"].items()))
    if slot["concepts_in_order"]:
        lines += ["", "## Concepts, in this order", ""]
        for c in slot["concepts_in_order"]:
            lines.append(f"- **{c['id']}: {c['name']}**: {c.get('description', '').strip()}")
    if slot["questions"]:
        lines += ["", "## Questions, in this order", ""]
        for q in slot["questions"]:
            scope = " (ask for each concept, in the order above)" if q["per_concept"] else ""
            lines.append(f"- `{q['id']}`{scope}: {q['text']}")
        lines += ["", "## Answer block template (fill in, keep the keys)", "", "```json",
                  json.dumps(slot["answer_template"], indent=2, ensure_ascii=False), "```"]
    if slot["mode"] == "explore-practice":
        lines += ["", "The student asks the questions. Answer in role until they write \"end interview\"."]
    lines += ["", "## Machine-readable slot", "", "```json", json.dumps(slot, indent=2, ensure_ascii=False), "```", ""]
    return "\n".join(lines)


def read_slot(path: Path) -> dict:
    blocks = re.findall(r"```json\n(.*?)\n```", path.read_text(encoding="utf-8"), re.S)
    return json.loads(blocks[-1])


# -- runs ---------------------------------------------------------------------------

def parse_run(path: Path) -> tuple[dict | None, str, str | None]:
    """Return (answer_block, transcript, error)."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"## Transcript\s*\n(.*?)(?:\n## Answers|\Z)", text, re.S)
    transcript = m.group(1).strip() if m else ""
    blocks = re.findall(r"```json\s*\n(.*?)\n```", text, re.S)
    if not blocks:
        return None, transcript, "no ```json answer block"
    try:
        block = json.loads(blocks[-1])
    except json.JSONDecodeError as exc:
        return None, transcript, f"answer block is not valid JSON ({exc.msg})"
    if not isinstance(block, dict):
        return None, transcript, "answer block is not an object"
    return block, transcript, None


def collect(study_dir: Path, study: dict) -> dict:
    slots = {}
    for p in sorted((study_dir / "slots").glob("*.md")):
        try:
            s = read_slot(p)
            slots[s["run_code"]] = s
        except (OSError, ValueError, KeyError, IndexError):
            continue
    runs, problems, practice = [], [], []
    seen = set()
    for path in sorted((study_dir / "runs").glob("*.md")):
        block, transcript, err = parse_run(path)
        if err:
            problems.append(f"{path.name}: {err}")
            continue
        code = block.get("run")
        if code not in slots:
            problems.append(f"{path.name}: run code {code!r} has no slot")
            continue
        if code in seen:
            problems.append(f"{path.name}: run {code} saved twice; counted once")
            continue
        seen.add(code)
        if block.get("synthetic") is not True:
            problems.append(f"{path.name}: not marked \"synthetic\": true; excluded")
            continue
        mode = block.get("mode", slots[code]["mode"])
        if mode == "explore-practice":
            practice.append(code)
            continue
        issues = validate_answers(block.get("answers") or {}, slots[code], study)
        problems += [f"{path.name}: {i}" for i in issues]
        runs.append({"code": code, "persona": slots[code]["persona"], "model": block.get("model_label", "unknown"),
                     "answers": block.get("answers") or {}, "transcript": transcript, "file": path.name})
    return {"slots": slots, "runs": runs, "problems": problems, "practice": practice}


def validate_answers(answers: dict, slot: dict, study: dict) -> list[str]:
    out = []
    concept_ids = [c["id"] for c in slot["concepts_in_order"]]
    for q in study["questions"]:
        v = answers.get(q["id"])
        if v is None:
            out.append(f"missing answer `{q['id']}`")
            continue
        values = v.items() if q["per_concept"] and isinstance(v, dict) else [(None, v)]
        if q["per_concept"] and not isinstance(v, dict):
            out.append(f"`{q['id']}` should have one answer per concept")
            continue
        if q["per_concept"]:
            missing = [c for c in concept_ids if c not in v]
            if missing:
                out.append(f"`{q['id']}` misses concepts {', '.join(missing)}")
        for cid, val in values:
            where = f"`{q['id']}`" + (f"[{cid}]" if cid else "")
            code = q["code"]
            if code["type"] == "scale" and not (isinstance(val, int) and code["min"] <= val <= code["max"]):
                out.append(f"{where}: {val!r} is not an integer {code['min']}–{code['max']}")
            if code["type"] == "choice" and val not in code["options"]:
                out.append(f"{where}: {val!r} is not one of {code['options']}")
    return out


# -- stats --------------------------------------------------------------------------

def _scale_summary(vals: list[int], lo: int, hi: int) -> dict:
    return {"n": len(vals), "mean": round(statistics.fmean(vals), 2) if vals else None,
            "median": statistics.median(vals) if vals else None,
            "min": min(vals) if vals else None, "max": max(vals) if vals else None,
            "counts": {str(k): vals.count(k) for k in range(lo, hi + 1)}}


def compute_stats(study_dir: Path) -> dict:
    study = load_study(study_dir)
    data = collect(study_dir, study)
    runs = data["runs"]
    coding = {}
    cpath = study_dir / "coding.json"
    if cpath.is_file():
        try:
            coding = json.loads(cpath.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            data["problems"].append(f"coding.json is not valid JSON ({exc.msg}); themes skipped")
    personas = study["personas"]
    concepts = [c["id"] for c in study.get("concepts") or []]
    results: dict = {}
    for q in study["questions"]:
        code = q["code"]
        groups = {"all": runs, **{p: [r for r in runs if r["persona"] == p] for p in personas}}
        keys = concepts if q["per_concept"] else [None]
        res: dict = {"text": q["text"], "type": code["type"], "per_concept": q["per_concept"], "groups": {}}
        for g, rs in groups.items():
            gres = {}
            for key in keys:
                vals = []
                for r in rs:
                    v = r["answers"].get(q["id"])
                    v = v.get(key) if key and isinstance(v, dict) else (v if not key else None)
                    if v is not None:
                        vals.append(v)
                label = key or "_"
                if code["type"] == "scale":
                    gres[label] = _scale_summary([v for v in vals if isinstance(v, int)], code["min"], code["max"])
                elif code["type"] == "choice":
                    c = Counter(vals)
                    gres[label] = {"n": len(vals), "counts": {o: c.get(o, 0) for o in code["options"]}}
                else:
                    themes = Counter()
                    for r in rs:
                        t = (coding.get(r["code"]) or {}).get(q["id"])
                        t = t.get(key) if key and isinstance(t, dict) else (t if not key else None)
                        themes.update(t or [])
                    gres[label] = {"n": len(vals), "themes": dict(themes.most_common())}
            res["groups"][g] = gres
        results[q["id"]] = res

    planned = Counter(s["persona"] for s in data["slots"].values())
    done = Counter(r["persona"] for r in runs)
    models = Counter(r["model"] for r in runs)
    warnings = list(data["problems"])
    for p in personas:
        if done[p] < planned[p]:
            warnings.append(f"{p}: {done[p]} of {planned[p]} planned runs completed")
        if 0 < done[p] < 3:
            warnings.append(f"{p}: only {done[p]} run(s); treat its numbers as anecdotes")
        prs = [r for r in runs if r["persona"] == p]
        coded = [json.dumps({q["id"]: r["answers"].get(q["id"]) for q in study["questions"]
                             if q["code"]["type"] != "text"}, sort_keys=True) for r in prs]
        if len(prs) >= 2 and coded and len(set(coded)) == 1 and any(q["code"]["type"] != "text" for q in study["questions"]):
            warnings.append(f"{p}: all {len(prs)} runs gave identical coded answers; little information (check variation, temperature)")
        for i in range(len(prs)):
            for j in range(i + 1, len(prs)):
                a, b = prs[i]["transcript"][:4000], prs[j]["transcript"][:4000]
                if a and b and difflib.SequenceMatcher(None, a, b).ratio() > 0.85:
                    warnings.append(f"{p}: {prs[i]['file']} and {prs[j]['file']} are near-identical; were they separate chats?")
    if runs and len(models) == 1:
        warnings.append(f"all runs come from one Persona model ({next(iter(models))}); robustness across models not checked")
    sample = (f"[{EVIDENCE_LABEL}: {study['study']}] {len(runs)} synthetic runs ({len([p for p in personas if done[p]])} personas, "
              f"{', '.join(f'{p}: {done[p]}' for p in personas)}); Persona model(s): "
              f"{', '.join(f'{m} ({n})' for m, n in models.items()) or 'none'}; "
              f"practice runs excluded: {len(data['practice'])}")
    return {"synthetic": True, "evidence_label": EVIDENCE_LABEL, "study": study["study"], "project": study["project"], "mode": study["mode"],
            "sample": sample, "planned": dict(planned), "completed": dict(done), "models": dict(models),
            "results": results, "warnings": warnings,
            "runs": [{"code": r["code"], "persona": r["persona"], "model": r["model"], "file": r["file"]} for r in runs]}


def render_stats_md(st: dict) -> str:
    lines = [f"# Synthetic study `{st['study']}` (project `{st['project']}`)", "", f"> **{SYNTHETIC_BANNER}**", "",
             f"**Sample:** {st['sample']}", ""]
    for qid, res in st["results"].items():
        lines += [f"## `{qid}`: {res['text']}", ""]
        for g, gres in res["groups"].items():
            for key, s in gres.items():
                label = g + ("" if key == "_" else f" · concept {key}")
                if res["type"] == "scale":
                    if s["n"]:
                        dist = ", ".join(f"{k}: {v}" for k, v in s["counts"].items())
                        lines.append(f"- **{label}:** n={s['n']}, mean {s['mean']}, median {s['median']}, range {s['min']}–{s['max']} ({dist})")
                elif res["type"] == "choice":
                    if s["n"]:
                        lines.append(f"- **{label}:** " + ", ".join(f"{k}: {v} of {s['n']}" for k, v in s["counts"].items()))
                else:
                    themes = ", ".join(f"{t} ({n})" for t, n in s["themes"].items()) or "not coded yet"
                    lines.append(f"- **{label}:** {s['n']} answers; themes: {themes}")
        lines.append("")
    lines += ["## Warnings", ""] + ([f"- {w}" for w in st["warnings"]] or ["- none"]) + [""]
    lines += ["## Runs counted", ""] + [f"- `{r['code']}` ({r['model']})" for r in st["runs"]] + [""]
    return "\n".join(lines)


def render_stats_html(st: dict) -> str:
    e = html.escape
    parts = [f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Synthetic study {e(st['study'])}</title>",
             "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:56rem;margin:2rem auto;padding:0 1rem;color:#1d2330}"
             ".banner{background:#fff4d6;border:1px solid #e0b84a;padding:.6rem .9rem;border-radius:6px;font-weight:600}"
             "table{border-collapse:collapse;margin:.5rem 0 1.5rem}td,th{padding:.25rem .6rem;text-align:left;border-bottom:1px solid #e3e6ec}"
             ".bar{display:inline-block;height:.8rem;background:#3d6bd9;border-radius:2px;vertical-align:middle}"
             "h2{font-size:1.05rem;margin-top:2rem}.warn li{color:#8a4b00}</style></head><body>",
             f"<h1>Synthetic study <code>{e(st['study'])}</code></h1>",
             f"<p class=\"banner\">{e(SYNTHETIC_BANNER)}</p>", f"<p><strong>Sample:</strong> {e(st['sample'])}</p>"]
    for qid, res in st["results"].items():
        parts.append(f"<h2><code>{e(qid)}</code> {e(res['text'])}</h2>")
        if res["type"] == "text":
            parts.append("<table><tr><th>Group</th><th>Answers</th><th>Themes</th></tr>")
            for g, gres in res["groups"].items():
                for key, s in gres.items():
                    label = g + ("" if key == "_" else f" · {key}")
                    themes = ", ".join(f"{t} ({n})" for t, n in s["themes"].items()) or "not coded yet"
                    parts.append(f"<tr><td>{e(label)}</td><td>{s['n']}</td><td>{e(themes)}</td></tr>")
            parts.append("</table>")
            continue
        parts.append("<table><tr><th>Group</th><th>Value</th><th>Count</th><th></th></tr>")
        for g, gres in res["groups"].items():
            for key, s in gres.items():
                if not s["n"]:
                    continue
                label = g + ("" if key == "_" else f" · {key}")
                summary = f" (mean {s['mean']})" if res["type"] == "scale" else ""
                for k, v in s["counts"].items():
                    w = round(160 * v / s["n"]) if s["n"] else 0
                    parts.append(f"<tr><td>{e(label)}{e(summary)}</td><td>{e(str(k))}</td><td>{v} of {s['n']}</td>"
                                 f"<td><span class=\"bar\" style=\"width:{w}px\"></span></td></tr>")
                    label, summary = "", ""
        parts.append("</table>")
    parts.append("<h2>Warnings</h2><ul class=\"warn\">" + ("".join(f"<li>{e(w)}</li>" for w in st["warnings"]) or "<li>none</li>") + "</ul>")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"


# -- status -------------------------------------------------------------------------

def status(study_dir: Path) -> str:
    study = load_study(study_dir)
    data = collect(study_dir, study)
    done = {r["code"] for r in data["runs"]} | set(data["practice"])
    lines = [f"Study {study['study']} ({study['mode']}), project {study['project']}", ""]
    for p in study["personas"]:
        codes = sorted(c for c, s in data["slots"].items() if s["persona"] == p)
        missing = [c for c in codes if c not in done]
        lines.append(f"{p}: {len(codes) - len(missing)} of {len(codes)} runs done")
        lines += [f"    missing: {c}" for c in missing]
    if not data["slots"]:
        lines.append("No slots yet: run `persona_lab.py plan`.")
    if data["problems"]:
        lines += ["", "Problems:"] + [f"    {x}" for x in data["problems"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["plan", "status", "stats"])
    ap.add_argument("study_dir", type=Path)
    ap.add_argument("--force", action="store_true", help="plan: rewrite existing slots")
    args = ap.parse_args(argv)
    d = args.study_dir.expanduser()
    try:
        if args.command == "plan":
            codes = plan(d, args.force)
            print(f"Planned {len(codes)} runs. Run codes (one new Persona chat each):")
            print("\n".join(f"  {c}" for c in codes))
        elif args.command == "status":
            print(status(d))
        else:
            st = compute_stats(d)
            (d / "stats.json").write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            (d / "stats.md").write_text(render_stats_md(st), encoding="utf-8")
            (d / "stats.html").write_text(render_stats_html(st), encoding="utf-8")
            print(render_stats_md(st))
    except StudyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
