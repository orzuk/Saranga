# Pairs with lower word overlap (0.3 <= match < 0.8)

- `funnel.py`: one pass over the 25.9 million candidate pairs (the concatenated `pairs/part-*.csv.gz` of
  `sweep_bm25.py merge`, streamed from the cluster on stdin). Counts written to `funnel.json` (log: `funnel.log`):
  1,226,990 pairs with 0.3 <= match < 0.8, a problem of at least 20 words, a theorem with a proof and not from an
  earlier month, not a lemma, and a score of at least 25. Its output `cand.csv.gz` (134 MB) is not tracked.
- `pairs.csv`: the 550 pairs that the judge read. They were taken from a pool of 2,567 of the pairs above, those
  whose problem and theorem are grounded to a common concept of the foundation graph, and a smaller number of the
  others. The pool and the command that drew the 550 from it were not kept as a script (the pool files
  `pool.csv`, `pool_fg.csv` are in the working folder of the run, not here), hence the sample is not uniform and
  cannot be redrawn from this folder.
- `JUDGE_INSTRUCTIONS.md`, `build.py`, `fetch.py`: as in the `judge_*` folders (same instruction; `fetch.py`
  reads `pool.csv`).
- `verdicts/batch_NN.tsv`: the judge's lines (pair, relation, verdict, confidence, note); 6 of 550 settled.
  `hits_yes.jsonl`: these six with their texts. `cite.json`: their citation check (`../judge_m09/cite.py`).

Not tracked: `papers/`, `idx/`, `batches/`, `pairs_full.jsonl`, `sample_judged.json`.
