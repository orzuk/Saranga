# Recall of the grounding edges (100 nodes, 2026-12-25)

Run from this folder:

    python3 ../ground_recall_sample.py   # draws the 100 nodes -> sample.json (reads ../ground_prec/bundles.json)
    python3 make_batches.py              # concept_index.tsv and batch_1..4.txt, the judges' input
    python3 ../ground_recall_score.py    # judge_1..4.json + sample.json -> the recall, and recall_rows.json

- `JUDGE_PROMPT.md`: the fixed instruction of the four judges (Claude Sonnet 5.5).
- `judge_1..4.json`: their output, per node the notions and for each the concept of the foundation graph, or none.
- `sample.json`, `recall_rows.json`: as written by the scripts on that date. The sample is drawn
  from the Hugging Face bundles `all_v7g` over the network, so a rerun depends on the bundles being unchanged.

Not tracked: `batch_1..4.txt` and `concept_index.tsv` (4 MB); `make_batches.py` writes them. `make_batches.py` and the scoring script
read `<data root>/foundation/books_v7b/concepts.json` (17,023 concepts; the path is written in the two scripts).
With these files the scoring script prints the paper's numbers: 330 notions, 146 with a concept, 145 concepts,
26 found by the linker, recall 0.179 [0.11, 0.25], and 0.207 without the everyday vocabulary.
