#!/usr/bin/env python3
"""Download the extracted graphs from the Hugging Face dataset into the folders the scripts read.

The graphs are data, and live in the dataset (saranga-project/saranga), not in this repository:

    dataset folder                               repository folder
    silver/                                      corpus/silver/opus-5.5__v7/            the 200 silver papers
    silver/rules_units/                          corpus/silver/opus-5.5__v7/rules_units/  the deterministic extractor on them
    gold_diagrams/llm_graphs/                    corpus/silver/opus-5.5__v7_gold/       the 146 scored diagram papers
    gold_blueprints/llm_graphs/                  corpus/silver/opus-5.5__v7_blueprint/  blueprints, statements in dependency order
    gold_blueprints/llm_graphs_source_order/     corpus/silver/opus-5.5__v7_bpsource/   blueprints, statements in source order
    gold_diagrams/papers/<id>/rules.json         corpus/gold_candidates/papers/<id>/    the deterministic extractor on each diagram paper
    gold_blueprints/<id>/rules.json              corpus/gold_blueprints/<id>/           the deterministic extractor on each blueprint
    gold_blueprints/<id>/graph.json              corpus/gold_blueprints/<id>/           the gold graph of each blueprint

    python3 scripts/fetch_data.py              # every missing graph
    python3 scripts/fetch_data.py --redo       # download again and overwrite
    python3 scripts/fetch_data.py --out DIR    # write under DIR instead of the repository

Needs the huggingface_hub package (pip install huggingface_hub).
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DATASET = "saranga-project/saranga"
FOLDERS = {"silver": "corpus/silver/opus-5.5__v7",
           "silver/rules_units": "corpus/silver/opus-5.5__v7/rules_units",
           "gold_diagrams/llm_graphs": "corpus/silver/opus-5.5__v7_gold",
           "gold_blueprints/llm_graphs": "corpus/silver/opus-5.5__v7_blueprint",
           "gold_blueprints/llm_graphs_source_order": "corpus/silver/opus-5.5__v7_bpsource"}
NESTED = {"gold_diagrams/papers": ("corpus/gold_candidates/papers", ("rules.json",)),      # <id>/<file> under each
          "gold_blueprints": ("corpus/gold_blueprints", ("rules.json", "graph.json"))}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=REPO, help="root to write under (default: the repository)")
    ap.add_argument("--redo", action="store_true", help="overwrite graphs that already exist")
    a = ap.parse_args()
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        sys.exit("fetch_data.py needs huggingface_hub: pip install huggingface_hub")
    with tempfile.TemporaryDirectory() as t:
        snap = Path(snapshot_download(DATASET, repo_type="dataset", local_dir=t,
                                      allow_patterns=[f"{src}/*.json" for src in FOLDERS]
                                      + [f"{src}/*/{n}" for src, (_, names) in NESTED.items() for n in names]))
        for src, dst in FOLDERS.items():
            new = have = 0
            (a.out / dst).mkdir(parents=True, exist_ok=True)
            for f in sorted((snap / src).glob("*.json")):
                d = a.out / dst / f.name
                if d.is_file() and not a.redo:
                    have += 1
                    continue
                shutil.copy(f, d)
                new += 1
            print(f"{dst}: {new} graphs written, {have} already there")
        for src, (dst, names) in NESTED.items():
            new = have = 0
            for f in sorted(g for n in names for g in (snap / src).glob(f"*/{n}")):
                d = a.out / dst / f.parent.name / f.name
                if d.is_file() and not a.redo:
                    have += 1
                    continue
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, d)
                new += 1
            print(f"{dst}/<id>/: {new} graphs written, {have} already there")


if __name__ == "__main__":
    main()
