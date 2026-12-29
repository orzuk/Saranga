#!/usr/bin/env python3
"""The whole-arXiv search for theorems that settle an open problem (T-OPEN): one entry point.

    python3 discovery_suite/open_problems/run_open_problems.py                       # list the stages
    python3 discovery_suite/open_problems/run_open_problems.py --stages judge-input,hits --run judge_m09 --dry-run
    RUN=<run folder> python3 discovery_suite/open_problems/run_open_problems.py --stages store,bm25 --dry-run

This file documents the order of the steps and calls the existing scripts; it holds no logic of its own. Without
--stages it only lists the stages. A stage of kind `cluster` (SLURM, hours of CPU on the whole corpus) or `manual`
(it has a step done by LLM agents, or a step that was not kept as a script) is never run from here: its commands
are printed, to be run by hand in that order. The paper's three stages are retrieval (store, bm25), the judge
(select, judge-input, judge, hits) and the awareness check (cite, close-reading); see runs/README.md.

Paths. The cluster run folder is $RUN = <data root of src/config.py>/discovery/open_full (code/, cats.tsv.gz,
full/, bench/, logs/); the parsed corpus is $ROOT = <arXiv corpus folder>/parsed_all_v7 (config.py:
cluster_arxiv_corpus_legacy). Both are read from the environment and printed as $RUN / $ROOT when unset. The judge
runs are the folders runs/<run>/ next to this file (--run: judge_m09, judge_m08, judge_m08b, lowmatch_sample).

Stages, in order:

  cats         sweep_full.py cats: arXiv id -> primary category (and --out-all: every listed class), once, from
               the arXiv metadata snapshot (config.ARXIV_META_DATA).
  store        CLUSTER. sweep_full.py extract: the open-problem nodes and the theorem-like nodes of every paper,
               as word sets, one shard per submission month ($RUN/full/store_v3). sweep_full_cluster.sh runs this
               step as the first of its chain; the rest of that chain (df, rank, merge: the Jaccard sweep) is the
               earlier method and is not what the paper reports.
  bm25-prep    CLUSTER. sweep_bm25.py stats (document frequencies of the pool `own`) and partition (the store by
               listed arXiv class).
  bm25         CLUSTER. sweep_bm25_cluster.sh [LAM] [NAME]: rank (array over classes) -> merge -> check. Output:
               $RUN/full/<NAME>/pairs/part-*.csv.gz (top-20 theorems per problem, 25.9 million pairs) and top.csv.
               This is the script that the paper names for the retrieval.
  select       MANUAL. The candidate pairs of each judge run, runs/<run>/pairs.csv, by the thresholds of the table
               in runs/README.md (match, score, problem length, the theorem has a proof, not a lemma, not from an
               earlier month).
  judge-input  runs/<run>/fetch.py (the two papers' graphs of every pair, from the Hugging Face bundles) and
               build.py (pairs_full.jsonl and batches/batch_NN.txt, 50 pairs per batch).
  judge        MANUAL (LLM agents, Claude Sonnet 5.5, one agent per batch, no API call from this repository): each
               agent follows runs/<run>/JUDGE_INSTRUCTIONS.md on one batch and writes verdicts/batch_NN.tsv.
  hits         runs/<run>/make_hits.py OUT cite.json deep.json: joins the verdicts to the pairs -> all_verdicts.csv,
               hits_yes.*, hits_partial.*, STATS.md in OUT (--hits-out, default `out`, a new folder; the tracked
               copies lie in the run folder itself, i.e., OUT = `.`, which overwrites them). cite.json and deep.json
               are optional: run once before `cite`, and again after it to add their columns.
  cite         runs/judge_m09/: meta.py (arXiv metadata of the papers), getsrc.py (the theorem papers' sources),
               cite.py (shared author, the problem's arXiv id or title in the theorem paper's bibliography or
               source) -> cite.json. Run on the settled pairs (hits_yes.jsonl) of each run.
  close-reading MANUAL (LLM agents): the settled pairs that are neither a self-resolution nor acknowledged are read
               closely -> deep.json (tracked in each judge_* folder).
  lowmatch     runs/lowmatch_sample/: funnel.py (one pass over all candidate pairs, 0.3 <= match < 0.8), then the
               sample of 550 pairs, judged and checked as above (see its README.md).

TODO (not documented in the repository; confirm before relying on this file for them):
  - bm25-prep: sweep_bm25_cluster.sh names `prep_bm25.sbatch` for stats / partition, and that file is not in the
    repository. The two commands below are built from sweep_bm25.py's own arguments; the store name (store_v3),
    the pool (own) and the folder bycat_own are those the wrapper reads. Where cats_all.tsv.gz was written
    (sweep_full.py cats --out-all) is assumed to be $RUN.
  - store: which options the store_v3 extraction used beyond those of sweep_full_cluster.sh (which writes
    $RUN/<NAME>/store, not full/store_v3), e.g. --include-problem and --min-words, is not recorded.
  - select: no script. pairs.csv of each run was cut on the cluster from the output of `sweep_bm25.py merge` by
    the thresholds in runs/README.md; the command was not kept.
  - hits: the tracked STATS.md and all_verdicts.csv.gz lie in the run folder, so the original call was probably
    `make_hits.py . cite.json deep.json`; the default here writes to out/ so that nothing tracked is overwritten.
  - cite: the order meta.py -> getsrc.py -> cite.py is inferred from what each reads (cite.py reads meta.json and
    src/<id>.txt from the working folder); there is no README for it. meta.py and getsrc.py call arXiv.
  - close-reading: the instruction of the close reading was not kept as a file.
  - lowmatch: the pool (pool.csv, pool_fg.csv) and the command that drew the 550 pairs from it were not kept
    (runs/lowmatch_sample/README.md), so the sample cannot be redrawn.
  - atlas/JUDGE_INSTRUCTIONS.md is the judge of the earlier 100K-paper atlas pilot (atlas/README.md, step 3), a
    different file from runs/<run>/JUDGE_INSTRUCTIONS.md, which is the judge of the runs in the paper.
"""
import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
import config                                                             # noqa: E402

PY = sys.executable
RUNS = ("judge_m09", "judge_m08", "judge_m08b", "lowmatch_sample")


def stages(a) -> list:
    """(name, kind, working directory, steps). kind: run | manual | cluster. A step is an argv list (a command of
    this repository) or a string (a shell line or a manual step, printed only)."""
    RUN = os.environ.get("RUN", "$RUN")
    ROOT = os.environ.get("ROOT", "$ROOT")
    store = f"{RUN}/full/store_v3"
    rd = HERE / "runs" / a.run
    hits = a.hits or str(rd / "hits_yes.jsonl")
    return [
        ("cats", "run", HERE, [[PY, "sweep_full.py", "cats", "--snapshot", str(config.ARXIV_META_DATA),
                                "--out", f"{RUN}/cats.tsv.gz", "--out-all", f"{RUN}/cats_all.tsv.gz"]]),
        ("store", "cluster", HERE, [
            f"python3 sweep_full.py extract --root {ROOT} --store {store} --cats {RUN}/cats.tsv.gz --task $SLURM_ARRAY_TASK_ID --ntasks 32 --workers 8"
            "    # array over months; the first job of sweep_full_cluster.sh"]),
        ("bm25-prep", "cluster", HERE, [
            f"python3 sweep_bm25.py stats --store {store} --pool own    # -> {store}/bm25_own.json.gz",
            f"python3 sweep_bm25.py partition --store {store} --out {RUN}/full/bycat_own --cats-all {RUN}/cats_all.tsv.gz --pool own"]),
        ("bm25", "cluster", HERE, [
            f"RUN={RUN} bash sweep_bm25_cluster.sh {a.lam}    # rank -> merge -> check; output {RUN}/full/bm25_own_lam{a.lam}"]),
        ("select", "manual", HERE, [
            f"cut {rd}/pairs.csv from {RUN}/full/bm25_own_lam{a.lam}/pairs/part-*.csv.gz by the thresholds of runs/README.md (no script, see TODO)"]),
        ("judge-input", "run", rd, [[PY, "fetch.py"], [PY, "build.py"]]),
        ("judge", "manual", rd, [
            f"one LLM agent (Claude Sonnet 5.5) per file of {rd}/batches/: follow {rd}/JUDGE_INSTRUCTIONS.md, "
            f"write {rd}/verdicts/batch_NN.tsv"]),
        ("hits", "run", rd, [[PY, "make_hits.py", a.hits_out, "cite.json", "deep.json"]]),
        ("cite", "run", HERE / "runs" / "judge_m09", [[PY, "meta.py", hits], [PY, "getsrc.py", hits],
                                                       [PY, "cite.py", hits, str(rd / "cite.json")]]),
        ("close-reading", "manual", rd, [
            f"LLM agents read the settled pairs of {rd}/hits_yes.jsonl that are neither a self-resolution nor acknowledged "
            f"(cite.json) -> {rd}/deep.json; then run the stage `hits` again"]),
        ("lowmatch", "manual", HERE / "runs" / "lowmatch_sample", [
            f"ssh <cluster> 'cat {RUN}/full/bm25_own_lam{a.lam}/pairs/part-*.csv.gz' | python3 funnel.py    # -> funnel.json, cand.csv.gz",
            "draw the 550 pairs of pairs.csv from the pool (not kept as a script, see TODO)",
            [PY, "fetch.py"], [PY, "build.py"],
            "LLM agents follow JUDGE_INSTRUCTIONS.md on batches/ -> verdicts/batch_NN.tsv",
            "citation check of the settled pairs: the stage `cite` with --run lowmatch_sample -> cite.json"]),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 epilog="Without --stages the stages are listed and nothing runs. "
                                        "Environment: RUN (cluster run folder), ROOT (parsed corpus).")
    ap.add_argument("--stages", default="", help="comma-separated stage names, run in pipeline order")
    ap.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    ap.add_argument("--run", default="judge_m09", choices=RUNS, help="the judge run folder under runs/ (default: judge_m09)")
    ap.add_argument("--lam", default="0.3", help="weight of definition words in the BM25 score (sweep_bm25_cluster.sh; default 0.3)")
    ap.add_argument("--hits-out", default="out", help="output folder of make_hits.py, relative to the run folder (default: out)")
    ap.add_argument("--hits", help="the settled pairs for the stage cite (default: runs/<run>/hits_yes.jsonl)")
    a = ap.parse_args()
    S = stages(a)
    names = [s[0] for s in S]
    want = [x for x in a.stages.split(",") if x]
    unknown = [x for x in want if x not in names]
    if unknown:
        sys.exit(f"unknown stage(s): {', '.join(unknown)}; stages: {', '.join(names)}")
    if not want:
        print("stages (give --stages NAME[,NAME...]; --dry-run prints the commands):")
        for n, kind, _, steps in S:
            print(f"  {n:14s} {kind:8s} {len(steps)} step(s)")
        return
    for n, kind, cwd, steps in S:                              # always in pipeline order
        if n not in want:
            continue
        print(f"== {n} [{kind}{'' if kind == 'run' else ', not run from here'}]  (cwd: {cwd})", flush=True)
        for c in steps:
            if isinstance(c, str):                             # a shell line or a manual step: printed, never run
                print(f"   {c}", flush=True)
                continue
            line = " ".join(shlex.quote(x) for x in c[1:])
            print(f"   python3 {line}", flush=True)
            if a.dry_run or kind != "run":
                continue
            if "$RUN" in line or "$ROOT" in line:
                sys.exit(f"stage {n}: set the environment variable(s) named in the command")
            subprocess.run(c, cwd=cwd, check=True)


if __name__ == "__main__":
    main()
