#!/usr/bin/env python3
"""The foundation graph (textbooks + ProofWiki concepts) and the grounding of papers in it: one entry point.

    python3 src/structured_math/books/run_foundation.py                      # list the stages
    python3 src/structured_math/books/run_foundation.py --stages assemble,concepts --dry-run
    python3 src/structured_math/books/run_foundation.py --stages prepare,prompts --book n_lebl_ba \\
            --src textbooks/source/n02_lebl_basic_analysis_latex --prepared n02_lebl_basic_analysis_latex \\
            --title "Basic Analysis" --authors "Jiri Lebl" --year 2023 --dry-run

This file documents the order of the steps and calls the existing scripts; it holds no logic of its own. Without
--stages it only lists the stages. A stage of kind `manual` (it has a step done by LLM agents) or `cluster` (SLURM)
is never run from here: its commands and its prompt file are printed, to be run by hand in that order. All data paths come from src/config.py: ROOT below is
<DATASET_ROOT>/foundation/books_v7b (structured_math.books.assemble_book.ROOT).

Stages, in order:

  status       books_status.py: which books of foundation_books.json have a source, which chapters are extracted.
  prepare      prepare_book.py SRC ROOT/prepared/<prepared>: one LaTeX file per chapter (chNN.tex) and the book's
               label table labels.json. PreTeXt and plain-LaTeX books; three books have their own converter with the
               same output (openlogic_to_latex.py, openintro_to_latex.py, d2l_to_latex.py). One book at a time.
  prompts      render_book_prompt.py: the extraction prompt of each chapter (prompt_chNN.md, labels_chNN.json) from
               the template scripts/opus_extract_prompt_v7_books.md, into ROOT/graphs/<book>/.
  extract      MANUAL (LLM agents, Claude Opus 5.5, one agent per chapter, no API call from this repository): each
               agent follows its prompt_chNN.md and writes ROOT/graphs/<book>/chNN.json.
  assemble     assemble_book.py --all: one graph per book from its chapter graphs, ROOT/assembled/<book>.json.
  proofwiki    naturalproofs/convert_to_midlevel.py --unified: the definitions and named results of ProofWiki
               (NaturalProofs dump) as one more "book", ROOT/assembled/proofwiki.json.
  candidates   concepts.py --candidates: builds the concept layer and writes the groups of concepts that may be
               one notion, for the judge (here to ROOT/concepts_unmerged.json and ROOT/concept_candidates.json,
               names chosen in this file so that the released concepts.json is not overwritten).
  merge-judge  MANUAL (LLM agents, no fixed prompt in the repository): judge each candidate group; the result is a
               JSON list of concept-id lists to merge, and a list of the merged concepts that are symbols.
  concepts     concepts.py --merges ... --notation ...: the final concept layer (--concepts-out, default
               ROOT/concepts.json, which this stage OVERWRITES).
  prune        concepts.py --prune-stubs ROOT/concepts.json: drops members without text (in place, keeps a .bak).
  ground       ground_papers.py: grounding edges from paper nodes to concepts, a separate layer
               (ROOT/grounding/<name>/<category>.jsonl, summary.json). Local corpora (corpus_io layout or bundles).
  ground-all   CLUSTER: scripts/ground_all_arxiv.sh, the whole-arXiv run (one SLURM task per year, then a pooling
               job); portal/bundle_t3.py --grounding then copies the edges into the portal bundles.
  precision    docs/v7_handoff/ground_prec/: sample.py (100 edges), mk.py (the judges' input), MANUAL judges
               (two LLM agents, no fixed prompt), kappa.py (the agreement). See its README.md.
  recall       docs/v7_handoff/: ground_recall_sample.py (100 nodes), ground_recall/make_batches.py (the judges'
               input), MANUAL judges (four agents, ground_recall/JUDGE_PROMPT.md), ground_recall_score.py.

TODO (not documented in the repository; confirm before relying on this file for them):
  - merge-judge: the instruction given to the judging agents was not kept. The data root holds four rounds
    (ROOT/concept_candidates_*.json, concept_merges_v1..v4.json with *_notes.json, concept_notation_v4.json,
    concept_remap_v3_to_v4.json); which rounds were cumulative and the exact command that wrote the released
    concepts.json are not recorded. The `concepts` stage below uses the last round (v4).
  - proofwiki: where naturalproofs_proofwiki.json is kept (--proofwiki-json; the NaturalProofs dump under
    config.NATURALPROOFS_DIR is assumed), and whether proofwiki.json was assembled before or after the first
    merge rounds.
  - prune: whether --prune-stubs ran before or after the last merge (metadata of concepts.json: merged 462,
    stub_members_pruned 362).
  - ground: the arguments of the local runs ROOT/grounding/{v7, v7_books_only, v7_c4} (which corpus root and
    which concepts file each used) are not recorded; summary.json of each has max_df and min_margin only.
"""
import argparse
import shlex
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "src"
sys.path.insert(0, str(SRC))
import config                                                             # noqa: E402
from structured_math.books.assemble_book import ROOT                       # noqa: E402  (<DATASET_ROOT>/foundation/books_v7b)

PY = sys.executable
HANDOFF = REPO / "docs" / "v7_handoff"
MOD = "structured_math.books."


def stages(a) -> list:
    """(name, kind, working directory, commands or notes). kind: run | manual | cluster."""
    book = a.book or "<BOOK_ID>"
    prepared = ROOT / "prepared" / (a.prepared or "<PREPARED_FOLDER>")
    graphs = ROOT / "graphs" / book
    pw_json = a.proofwiki_json or str(Path(config.NATURALPROOFS_DIR) / "naturalproofs_proofwiki.json")
    name = a.grounding_name
    concepts = a.concepts_out or str(ROOT / "concepts.json")
    return [
        ("status", "run", SRC, [[PY, "-m", MOD + "books_status", str(ROOT)]]),
        ("prepare", "run", SRC, [[PY, "-m", MOD + "prepare_book", a.src or "<BOOK_SOURCE>", str(prepared)]]),
        ("prompts", "run", SRC, [[PY, "-m", MOD + "render_book_prompt", str(prepared), str(graphs),
                                  "--title", a.title or "<TITLE>", "--authors", a.authors or "<AUTHORS>",
                                  "--year", a.year or "<YEAR>"]]),
        ("extract", "manual", REPO, [
            f"one LLM agent (Claude Opus 5.5) per chapter: follow {graphs}/prompt_chNN.md "
            f"(template: scripts/opus_extract_prompt_v7_books.md), write {graphs}/chNN.json"]),
        ("assemble", "run", SRC, [[PY, "-m", MOD + "assemble_book", "--all"]]),
        ("proofwiki", "run", SRC / "structured_math" / "naturalproofs",
         [[PY, "convert_to_midlevel.py", "--input-file", pw_json, "--output-dir", a.proofwiki_out or "<MIDLEVEL_OUT_DIR>",
           "--unified", str(ROOT / "assembled" / "proofwiki.json")]]),
        ("candidates", "run", SRC, [[PY, "-m", MOD + "concepts", "--out", str(ROOT / "concepts_unmerged.json"),
                                     "--candidates", str(ROOT / "concept_candidates.json")]]),
        ("merge-judge", "manual", REPO, [
            f"LLM agents judge the groups of {ROOT}/concept_candidates.json (SAME / not); write the merges as a JSON list "
            f"of concept-id lists and the symbols as a JSON list (see TODO in the docstring: the instruction was not kept)"]),
        ("concepts", "run", SRC, [[PY, "-m", MOD + "concepts", "--out", concepts,
                                   "--merges", a.merges or str(ROOT / "concept_merges_v4.json"),
                                   "--notation", a.notation or str(ROOT / "concept_notation_v4.json")]]),
        ("prune", "run", SRC, [[PY, "-m", MOD + "concepts", "--prune-stubs", concepts]]),
        ("ground", "run", SRC, [[PY, "-m", MOD + "ground_papers", a.papers_root or "<PAPER_GRAPHS_ROOT>",
                                 "--out", str(ROOT / "grounding" / name), "--concepts", concepts]]),
        ("ground-all", "cluster", REPO, [
            f"bash scripts/ground_all_arxiv.sh {name}    # on the cluster: scan (array over years) -> finalize",
            "python3 portal/bundle_t3.py ... --grounding <grounding dir> --concepts <concepts.json>    # copies the edges into the bundles"]),
        ("precision", "manual", HANDOFF / "ground_prec", [
            [PY, "sample.py"],
            "gunzip -k sample.json.gz    # only when starting from the stored sample instead of sample.py",
            [PY, "mk.py"],
            "MANUAL: two LLM agents label the 100 edges of batch.txt exact / close / wrong (no fixed prompt) -> verdicts.json, verdicts_judge2.json",
            [PY, "kappa.py"]]),
        ("recall", "manual", HANDOFF / "ground_recall", [
            [PY, "../ground_recall_sample.py"],
            [PY, "make_batches.py"],
            "MANUAL: four LLM agents (Claude Sonnet 5.5) follow JUDGE_PROMPT.md on batch_1..4.txt -> judge_1..4.json",
            [PY, "../ground_recall_score.py"]]),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 epilog="Without --stages the stages are listed and nothing runs.")
    ap.add_argument("--stages", default="", help="comma-separated stage names, run in pipeline order")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    g = ap.add_argument_group("one book (stages prepare, prompts, extract)")
    g.add_argument("--book", help="book id, the folder under ROOT/graphs (e.g. b026_judson)")
    g.add_argument("--src", help="the book's source: a PreTeXt or LaTeX folder (textbooks/source/...)")
    g.add_argument("--prepared", help="folder name under ROOT/prepared")
    g.add_argument("--title"), g.add_argument("--authors"), g.add_argument("--year")
    g = ap.add_argument_group("concept layer and grounding")
    g.add_argument("--proofwiki-json", help="naturalproofs_proofwiki.json (default: under config.NATURALPROOFS_DIR)")
    g.add_argument("--proofwiki-out", help="output folder of convert_to_midlevel.py (its mid-level files)")
    g.add_argument("--merges", help="the judge's merges (default: ROOT/concept_merges_v4.json)")
    g.add_argument("--notation", help="the merged concepts that are symbols (default: ROOT/concept_notation_v4.json)")
    g.add_argument("--concepts-out", help="the concept layer written by `concepts`, read by `prune` and `ground` (default: ROOT/concepts.json)")
    g.add_argument("--papers-root", help="paper graphs to ground (corpus_io layout or bundles)")
    g.add_argument("--grounding-name", default="all_v7", help="output name under ROOT/grounding (default: all_v7)")
    a = ap.parse_args()
    S = stages(a)
    names = [s[0] for s in S]
    want = [x for x in a.stages.split(",") if x]
    unknown = [x for x in want if x not in names]
    if unknown:
        sys.exit(f"unknown stage(s): {', '.join(unknown)}; stages: {', '.join(names)}")
    if not want:
        print(f"ROOT = {ROOT}\nstages (give --stages NAME[,NAME...]; --dry-run prints the commands):")
        for n, kind, _, cmds in S:
            print(f"  {n:12s} {kind:8s} {len(cmds)} step(s)")
        return
    for n, kind, cwd, cmds in S:                               # always in pipeline order
        if n not in want:
            continue
        print(f"== {n} [{kind}{'' if kind == 'run' else ', not run from here'}]  (cwd: {cwd})", flush=True)
        for c in cmds:
            if isinstance(c, str):                             # a manual or cluster step: printed, never run
                print(f"   {c}", flush=True)
                continue
            line = " ".join(shlex.quote(x) for x in c[1:])
            print(f"   python3 {line}", flush=True)
            if a.dry_run or kind != "run":
                continue
            if "<" in line:
                sys.exit(f"stage {n}: an argument is missing ({line}); see --help")
            subprocess.run(c, cwd=cwd, check=True)


if __name__ == "__main__":
    main()
