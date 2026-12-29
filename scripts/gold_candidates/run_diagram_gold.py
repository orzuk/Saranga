#!/usr/bin/env python3
"""The author-diagram gold set, end to end: one entry point for the steps behind the paper's numbers.

    python3 scripts/gold_candidates/run_diagram_gold.py [--steps build,direction,index,subset,strip,score] [--dry-run]

Steps, in order. Steps 0 and 5 are not run from here; they are listed so that the whole path is in one place.

  0 search     (done once, on the cluster; not re-run here) scripts/gold_candidates/search/:
               scan_diagrams.py scores every figure of every arXiv source (regular expressions on the caption,
               the surrounding text and the boxes' \\ref's; scan_array_v2.sbatch runs it per month), merge.py and
               tiers2.py rank the candidates, and an LLM agent (a Claude Code session, no fixed prompt and no API
               call) reads the caption and the drawing code of the best-scoring papers and labels each
               a = diagram of results, b = diagram of sections, c = other chart, d = not a diagram
               (agent_verdicts.tsv; method and counts in CLUSTER_SCAN.md). A second, keyword search is in
               KEYWORD_SEARCH.md, and merge_two_searches.py joins the two. fetch_eprints.py downloads the
               sources. Result: corpus/gold_candidates/candidates.json and papers/<id>/{paper.tex, figure.json}.
  1 build      build_gold_review.py: parses each drawing (diagram_parser.py), identifies its boxes with the
               paper's results, applies gold_corrections.json (manual), writes papers/<id>/gold.json, meta.json.
  2 direction  score_gold.py --sets author --extractors rules: detects once which way each diagram's arrows
               point (kept in meta.json) and writes the rule-based graph rules.json.
  3 index      build_gold_review.py --index-only: index.json with, per diagram, `good` (the gold set, 280) and
               `class` ('results, reliable': boxes are results, no typed numbers, arrows not reversed or mixed).
  4 subset     track_gold.py: eval_subset.txt, the reliable diagrams with >= 0.05 arrows per KB (146).
               NOT in the default steps: eval_subset.txt is frozen (2026-10), since the LLM extractions and the
               train / validation / test split of the T3 extractor were made on it. With the parser fixes made
               after that date the same rule selects 143 of the 146 (2411.08179 and 2002.01432 fall below 0.05,
               2412.17070 has a box that is no longer a result). Run it only to make a new subset on purpose.
  5 strip      strip_diagram.py: papers/<id>/paper_nodiag.tex, the source without the diagram.
  - extract    (not run here) the LLM extractor on paper_nodiag.tex: Claude Opus 5.5 with the prompt
               scripts/opus_extract_prompt_v7.md (rendered per paper by scripts/render_v6_prompt.py --prompt v7),
               output in corpus/silver/opus-5.5__v7_gold/; the T3 extractor: alg3 (score_gold.py --extractors ta).
  6 score      docs/v7_handoff/gold_eval_v7.py: scores the extractions against the diagrams (pooled, with
               bootstrap intervals) into gold_eval_v7_acyclic.json, the numbers of the paper's gold table. The
               rows on the 28 test papers come from alg3/experiments/v7_346/score.py --split test.
"""
import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STEPS = {
    "build": [str(HERE / "build_gold_review.py"), "--no-pdf"],
    "direction": [str(HERE / "score_gold.py"), "--sets", "author", "--extractors", "rules"],
    "index": [str(HERE / "build_gold_review.py"), "--index-only"],
    "subset": [str(HERE / "track_gold.py")],
    "strip": [str(HERE / "strip_diagram.py")],
    "score": [str(REPO / "docs/v7_handoff/gold_eval_v7.py"), "--out", str(REPO / "docs/v7_handoff/gold_eval_v7_acyclic.json")],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--steps", default=",".join(s for s in STEPS if s != "subset"),
                    help="comma-separated, from: " + ", ".join(STEPS) + " (default: all but subset, which is frozen)")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    a = ap.parse_args()
    steps = [s for s in a.steps.split(",") if s]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        sys.exit(f"unknown step(s): {', '.join(unknown)}")
    for s in STEPS:                                        # always in pipeline order
        if s not in steps:
            continue
        cmd = [sys.executable, *STEPS[s]]
        print(f"== {s}: {' '.join(cmd[1:])}", flush=True)
        if not a.dry_run:
            subprocess.run(cmd, cwd=REPO, check=True)


if __name__ == "__main__":
    main()
