#!/usr/bin/env python3
"""The Lean-blueprint gold set, end to end: one entry point for the steps behind the paper's numbers.

    python3 scripts/gold_candidates/run_blueprint_gold.py [--steps t3,score,score_text] [--dry-run]

Steps, in order. Those marked (not run here) are listed so that the whole path is in one place.

  0 search     (done once, 2026-10; not run here) scripts/gold_candidates/blueprint_search/: enum_code.sh,
               enum_repos.sh and bp_enum.py search GitHub for repositories that use leanblueprint, analyze.py
               counts statements, proofs and \\uses, provenance.py labels each blueprint human / mixed /
               likely_ai / unknown from the repository's history, and build_records.py removes copies (label
               overlap >= 0.7) and applies judgments.json. judgments.json holds the labels of an LLM agent
               (a Claude Code session, no fixed prompt and no API call) that read 84 of the repositories;
               it changed 2 labels. Method and counts: SEARCH.md.
  1 build      (not in the default steps: needs the survey folder with repos/<owner>__<repo>/all.tex)
               build_blueprint_review.py <survey dir>: blueprint_to_graph.py turns each blueprint into
               corpus/gold_blueprints/<id>/{all.tex, graph.json, meta.json}, and writes index.json.
  2 check      (not in the default steps: writes its report outside the repository) check_blueprints.py:
               our graphs against the projects' published dependency graphs, and \\ref against \\uses.
  3 select     no script: the gold set is the human or mixed blueprints with at least one proof
               (score_gold.items('blueprint'), 104); the thirteen in corpus/gold_blueprints/excluded.json
               are left out by hand (91 scored). blueprint_quality.py writes quality.json, flags only.
  4 t3         score_gold.py --sets blueprint --extractors rules,tagger,ta: writes blueprint.tex (the blueprint
               without \\uses, \\lean, \\leanok, \\proves) and the rule-based and T3 graphs of each blueprint.
  - extract    (not run here) the LLM extractor on blueprint.tex: Claude Opus 5.5, one agent per blueprint, with
               the prompt scripts/opus_extract_prompt_v7.md (rendered by scripts/render_v6_prompt.py --prompt
               v7); output in corpus/silver/opus-5.5__v7_blueprint/.
  5 score      docs/v7_handoff/gold_eval_bp_v7.py --out docs/v7_handoff/gold_eval_bp_v7_acyclic.json
  6 score_text the same with --text-only (statements and proofs without text left out)
               --out docs/v7_handoff/gold_eval_bp_v7_textonly.json. These two files hold the paper's numbers.
"""
import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EVAL = str(REPO / "docs/v7_handoff/gold_eval_bp_v7.py")
OUT = REPO / "docs/v7_handoff"
STEPS = {
    "build": [str(HERE / "build_blueprint_review.py")],                       # + the survey folder (--survey)
    "check": [str(HERE / "check_blueprints.py")],
    "t3": [str(HERE / "score_gold.py"), "--sets", "blueprint", "--extractors", "rules,tagger,ta"],
    "score": [EVAL, "--out", str(OUT / "gold_eval_bp_v7_acyclic.json")],
    "score_text": [EVAL, "--text-only", "--out", str(OUT / "gold_eval_bp_v7_textonly.json")],
}
DEFAULT = ("t3", "score", "score_text")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--steps", default=",".join(DEFAULT), help="comma-separated, from: " + ", ".join(STEPS))
    ap.add_argument("--survey", default="", help="the blueprint survey folder, for the build step")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    a = ap.parse_args()
    steps = [s for s in a.steps.split(",") if s]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        sys.exit(f"unknown step(s): {', '.join(unknown)}")
    if "build" in steps and not a.survey:
        sys.exit("the build step needs --survey <folder>")
    for s in STEPS:                                        # always in pipeline order
        if s not in steps:
            continue
        cmd = [sys.executable, *STEPS[s], *([a.survey] if s == "build" else [])]
        print(f"== {s}: {' '.join(cmd[1:])}", flush=True)
        if not a.dry_run:
            subprocess.run(cmd, cwd=REPO, check=True)


if __name__ == "__main__":
    main()
