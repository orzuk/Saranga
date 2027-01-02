# Sources of the numbers in the paper

The README lists the scripts that reproduce the paper's tables and figures. This file records, for the numbers
in the text, which file holds them, and the run details that no other file records. Paths are in this
repository unless marked. It replaces the source comments that the paper's LaTeX files used to carry.

## Section 2.4, grounding

| Item | Source | Details |
|---|---|---|
| Precision of grounding edges | `docs/v7_handoff/ground_prec/` | Two judges, verdicts of 2026-11-16. |
| Recall of grounding edges | `docs/v7_handoff/ground_recall/` (README, `sample.json`) | Four judges, 2026-12-25. Nodes with a missed concept: mathematics and statistics 16 of 100, other fields 10 of 45. The linker has 49 edges on these nodes, of which 26 are in the judges' lists. |
| Longest term, six words (Appendix C) | `src/structured_math/books/ground_papers.py`, `_MAX_N = 6` | |

## Section 2.5 and Appendix D, gold sets

| Item | Source | Details |
|---|---|---|
| Papers searched for diagrams | `scripts/gold_candidates/search/CLUSTER_SCAN.md` | 2,920,489 papers listed, 2,654,258 with LaTeX source (2026-10-13). 36,786 candidate figures in 30,581 papers, and 2,995 papers read by the agent. |
| The 280 diagram papers and the 146 scored | `corpus/gold_candidates/index.json`, `eval_subset.txt` | Of the 280, 49 fail conditions 1 and 2, 13 fail condition 3 (9 reversed, 4 mixed) and 72 more fail condition 4. `eval_subset.txt` is frozen since 2026-10. With later parser fixes the same rule selects 143 of the 146 (see `scripts/gold_candidates/run_diagram_gold.py`). |
| Blueprint counts | `corpus/gold_blueprints/index.json` | Conversion of 2026-10-15. The scored blueprints are the gold set without the 13 excluded in Appendix D (run of 2026-10-20). |

## Section 3.1 and Appendix F, extraction quality

| Item | Source | Details |
|---|---|---|
| Main table of the T3 extractor by component | `alg3/experiments/v7_346/RESULTS_test_oct22.md`, columns E-A (68 papers) and E-D (28 papers) | Row 1 is arm `base`, row 2 `units_v6`, row 3 `alg3_TA` for nodes and `alg3_TA+edges` for edges, row 4 `alg3_TA+allpairs_prev` (the released model; the retrained `alg3_TA+allpairs` differs by -0.000), row 6 `v7 LLM (silver)`. |
| Row with the acyclicity step | `docs/v7_handoff/gold_eval_acyclic.md` (`alg3/experiments/v7_346/score.py --split test`, 2026-11-03) | Arm `alg3_TA+allpairs_acyclic`, commit `d8e9a8d2`. The same parse with the step off scores 0.456; paired difference -0.001 [-0.003, -0.000]; against the diagrams, paired -0.003 [-0.014, +0.004]. |
| Edge recall by the way a dependency is known | `docs/v7_handoff/edge_recall_by_basis.py` (2026-12-25) | 68 test papers, 22,745 silver Level-1 edges. T3 edges by source: parser 5,883 (0.848 matched, 0.067 with an unaligned endpoint), edge model 10,310 (0.375, 0.217). The environment-parser graphs come from the preparation step of `scripts/baselines/single_pass_llm.py` (edge F1 0.286, as in the main table). |
| Appendix table of all arms | `alg3/experiments/v7_346/RESULTS_test_oct22.md` (after the proof-attachment fix `38389e97`) | Arms: `base`, `units_v6`, `units_v6+stack`, `alg3_v6`, `alg3_v6+stack`, `alg3_TS`, `alg3_TG`, `alg3_TA`, `alg3_TA+edges`, `alg3_TA+allpairs_prev`, `v7 LLM (silver)`. `alg3_TS` and `alg3_TG` have node scores only ("T-S/T-G edges not re-run"). |
| Paired differences in the appendix text | same file | `alg3_TA+edges - alg3_v6+stack`; `alg3_TA+allpairs - alg3_TA+edges`; E-D; `alg3_TA - alg3_TS` (commit `11a99e1d`). The error analysis is in `alg3/experiments/v7_346/README.md`. |
| Learning curve | `alg3/runs/v7_lc/RESULTS_v7_only.md` (rerun of December 2026) | For the 90 diagram papers, `RESULTS_test_oct22.md`. |
| Errors by node type | `runs/compare/v7_346_alg3/results/metrics.csv` (not tracked), test, graded match, arms `base` and `alg3_TA` | Figure made by `scripts/make_node_type_figure.py` in the paper's repository. |
| Agreement of two prompt versions, F1 0.74 | `alg3/experiments/v7_346/README.md` ("F1 0.738"); `extractors/edges/silver_v7__edges_allpairs__2026-10/README.md`, "What limits it" | |
| Train, validation and test split | `corpus/silver/split_v7_346.csv` | The silver part is identical to the earlier 6-2-2 split (all 200 papers in the same part). |
| Share of nodes stated in running prose, 61% | `alg3/doc/alg3_method.tex` | Counted on the earlier silver set. Not recounted on the current one. |
| Tagger: features, regularization, thresholds | `alg3/features.py` (`FEATURES_VERSION alg3-f2`, `context_features`), `alg3/train.py` (`--folds 5`, `--span-C 0.3`, `GRID`, `--tau-rounds 3`), `extractors/rules/silver_v7__sentence_tagger__2026-10/sentence_model.json` (`min_count 3`, `C 0.3`, `class_weight sqrt`, `tau`) | Context features use one bucket per probability, with cuts 0.1, 0.25, 0.5, 0.75 and offsets -2, -1, 0, +1 within a region. Thresholds: commit `69fe19d7`. |
| Edge model | `alg3/edges_all.py` (`apply()`, `make_acyclic()`), `extractors/edges/silver_v7__edges_allpairs__2026-10/` (README, `recipe.json`: C 0.3, threshold 0.22) | Acyclicity step: commit `d8e9a8d2`. |
| Candidate pairs on the 210 training papers (1,000,757, of which 45,721 are silver edges) | Counted on the training candidates of the released edge model, on the cluster, 2026-11-14 | No tracked output file. |
| Edge scoring rule | `src/LLMVersion/edge_metrics.py` | |
| Training time | `alg3/experiments/v7_346/README.md` | About 2.5 CPU-hours for all parses, three taggers and three edge models together. The paper states no training time. An older figure, about nine minutes on a laptop, is for the earlier 120 training papers. |

## Section 3.1, cost

| Item | Source | Details |
|---|---|---|
| CPU-hours and jobs of the whole-arXiv run | SLURM accounting (`sacct`), read on 2026-11-13 | All 12,541 job records. Nodes with 2 x 64 cores and 1 TB of memory; 8 GB requested per job; largest resident memory of a job 836 MB. No tracked output file. |
| LLM cost | Agent logs of the silver run | Claude Opus 5.5 list prices: $5 and $25 per million input and output tokens, $0.50 per million for cache reads, $6.25 for cache writes. Output tokens are estimated from the text that the agent wrote, since the logs under-record them for streamed calls. |

## Section 3.2, the corpus

| Item | Source | Details |
|---|---|---|
| Papers parsed (2,648,739) | Per-category statistics of the whole-arXiv run, recounted 2026-11-13 | 2,648,639 with an extraction and 100 failed. Duplicate versions are removed, and papers missing from the download logs are included. |
| Depth of the two tiers on the same papers | `docs/v7_handoff/depth_t2_t3_and_tg_test.py`, `depth_t2_t3_rows.json` (2026-12-17) | 346 papers: r 0.73, T3 deeper in 12%. 68 test papers: Pearson 0.64, Spearman 0.57, partial r given log T3 nodes 0.49. TheoremGraph on 16 test papers: 0.681 against 0.304. |
| Structural comparison of the two tiers (appendix table) | `docs/v7_handoff/t2_vs_t3_v7_alg3.json` | |
| Depth against nodes per paper | Linear fit over the 57 rows of the per-category table | Slope 0.030, r = 0.75. Residuals: cs.FL +2.9, math.LO +2.6, math.AC +2.4, math.GR +2.1; nlin.SI -3.1, math-ph -2.3, math.CA -1.9. |
| The same fit under other selections | `category_stats_all.csv` (ancillary file of the paper), checked 2026-11-13 | All categories with at least 500 papers: slope 0.049, r 0.92. Depth at least 4 (75 categories): 0.039, r 0.84. At least 60 nodes per paper (61 categories): 0.036. |

## Section 3.3, applications

| Item | Source | Details |
|---|---|---|
| Open problems, BM25 | `discovery_suite/open_problems/sweep_bm25.py` | |
| Huang's proof and the AI-written proof | `corpus/case_studies/huang_2019/SUMMARY.md`, `corpus/case_studies/ai/openai_132_sensitivity_separation/SUMMARY.md` ("Rules vs LLM"), `cross_paper_huang.json` | |
| Paired human and AI papers | `corpus/case_studies/ai_pairs/pairs_metrics.csv` (columns `main_res_own`, `main_res_ext`, `main_defs_own`), `scripts/compare_pairs.py` (2026-11-16) | |
