"""Folders of the diagram search. No folder is hard-coded in these scripts: each one comes from an environment
variable, or else from the cluster entries of src/config.py, the one place where paths live.

    DIAGRAM_SURVEY_DIR         working folder of the scan (months.txt, out_v2/, candidates.jsonl, meta.tsv, logs/)
    GOLD_AUTHOR_DIAGRAMS_DIR   where fetch_eprints.py unpacks the e-prints, one folder per paper
    ARXIV_DATA_DIR             the arXiv corpus folder (sampled_100k_papers.csv, all_arxiv_papers/<year>/<month>/)

A copy of these scripts outside the repository (as on the cluster) has no src/config.py and needs the variables."""
import os
import sys


def _config(env):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src"))
    try:
        import config
        config.cluster_data, config.cluster_arxiv_corpus_legacy
    except Exception:
        sys.exit(f"set the environment variable {env} (src/config.py with its cluster entries was not found)")
    return config


def survey_dir():
    return os.environ.get("DIAGRAM_SURVEY_DIR") or str(_config("DIAGRAM_SURVEY_DIR").cluster_data.parent / "diagram_survey")


def gold_dir():
    return os.environ.get("GOLD_AUTHOR_DIAGRAMS_DIR") or str(
        _config("GOLD_AUTHOR_DIAGRAMS_DIR").cluster_data.parent / "gold_author_diagrams")


def arxiv_data_dir():
    return os.environ.get("ARXIV_DATA_DIR") or str(_config("ARXIV_DATA_DIR").cluster_arxiv_corpus_legacy)
