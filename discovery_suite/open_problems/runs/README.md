# Open-problem search: the judge runs and the citation check

The full-arXiv search for a theorem that settles an open problem has three stages (paper, Section "Open problems"
and its appendix). Stage 1, the retrieval, is `../sweep_full.py extract` (the node store) and `../sweep_bm25.py`
(`stats`, `partition`, `rank`, `merge`, `check`), run on the cluster by `../sweep_full_cluster.sh` and
`../sweep_bm25_cluster.sh`. The folders here hold stages 2 and 3.

| Folder | Pairs | What |
|---|---|---|
| `judge_m09/` | 1,466 | match >= 0.9 |
| `judge_m08/` | 3,771 | 0.8 <= match < 0.9, score >= 25, the theorem not a lemma and not from an earlier month |
| `judge_m08b/` | 2,210 | 0.8 <= match < 0.9, the pairs that `judge_m08` left out (a lemma, an earlier month, or a score below 25) |
| `lowmatch_sample/` | 550 | sample of the pairs with 0.3 <= match < 0.8 (see its README) |

In all runs the problem has at least 20 words and the theorem has a proof. The title line of each `STATS.md` is
the same text in the three folders and describes `judge_m09` only. The first three runs are the 7,447 judged
pairs of the paper (507 settled, 1,680 partial, 5,260 rejected).

Tracked in each `judge_*` folder:

- `JUDGE_INSTRUCTIONS.md`: the fixed instruction of the LLM judge (Claude Sonnet 5.5, one agent per batch of 50).
- `build.py`: `pairs.csv` + `papers/` -> `pairs_full.jsonl` and `batches/batch_NN.txt`, the judge's input.
  `fetch.py`: downloads the two papers' graphs of every pair into `papers/` from the Hugging Face dataset.
- `make_hits.py [out] [cite.json] [deep.json]`: joins `verdicts/batch_NN.tsv` to the pairs and writes
  `all_verdicts.csv`, `hits_yes.*`, `hits_partial.*` and `STATS.md`.
- `all_verdicts.csv.gz` (the gzipped `all_verdicts.csv` of `make_hits.py`): one row per judged pair, with the verdict, the relation, the confidence, the judge's note,
  the retrieval score and match, and for the settled pairs the citation check and the close reading.
  `STATS.md`: the counts that the paper reports.
- `deep.json`: the close reading of the settled pairs that are neither a self-resolution nor acknowledged.
- in `judge_m09/` also the stage-3 scripts `meta.py` (arXiv metadata of the papers), `getsrc.py` (sources of the
  theorem papers), `cite.py` (the citation check, writes `cite.json`), and two audits.

Not tracked (bulk, `runs/` is in `.gitignore`; regenerated as said above): `pairs.csv` (the candidate pairs of the
run, selected on the cluster from the output of `sweep_bm25.py merge` by the thresholds in the table), `papers/`,
`pairs_full.jsonl`, `batches/`, `verdicts/`, `cite.json`, `hits_*.jsonl`, `hits_*.md`, and in `judge_m09/` the two
audit notes. The columns of
`cite.json` and of `verdicts/` are in `all_verdicts.csv`. `cite.py` reads the graphs from the `papers/` folders of
the run folders next to it, or of `$JUDGE_RUNS_DIR`.
