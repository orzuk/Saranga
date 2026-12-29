# Precision of the grounding edges (100 edges, 2026-11-12)

- `sample.py`: draws the 100 edges from the Hugging Face bundles `all_v7g` (bundle and paper with probability
  proportional to their size, one edge per paper; seed in the script). Writes `bundles.json` (the list of bundles
  and sizes at that date, also read by the recall sample) and `sample.json`; log in `sample.log`. The sample is
  stored as `sample.json.gz`: run `gunzip -k sample.json.gz` before `mk.py`.
- `mk.py`: `sample.json` (first 100) + the concepts file of the foundation graph -> `batch.txt`, the judges' input
  (not tracked; `mk.py` rewrites it). It reads `<data root>/foundation/books_v7b/concepts.json`.
- `verdicts.json`: the first judge, the edges labeled wrong and close (the others are exact): 73 / 13 / 14.
  `verdicts_judge2.json`: the second judge, one label per edge: 65 / 22 / 13. The two agree on 89 edges, and on
  99 on whether the edge is wrong. Both judges are LLM agents of an interactive session, with no fixed prompt.

Run the scripts from this folder. `kappa.py` prints the agreement and Cohen's kappa from the two label files.
