# Sentence-rules baseline rows of `tab:gold-results` with the v7 rule set (run 2026-12-29)

Old rule set: `extractors/rules/silver_v6__sentence_rules_haiku__2026-10` (134 rules, v6 labels).
New rule set: `alg3/runs/v7_lc/units_n120` (163 rules, v7 labels of the 120 silver training papers).
Everything below is **computed here** except the column "paper", which is copied from
`Papers/Saranga/saranga_common.tex`. No model or API call; the paper, `corpus/`, `docs/v7_handoff/` and git were
not changed (one side effect: Python wrote `docs/v7_handoff/__pycache__/gold_eval_bp_v7.cpython-312.pyc` on import).

**Result: the new rule set changes no baseline row by more than 0.002.** Edge F1 moves by -0.001 on the diagrams
and +0.001 on the blueprints, far inside the intervals; node recall is unchanged to three decimals.

## 1. Recipe of the existing rows, and reproduction

| row | graphs | scoring | reproduced |
|---|---|---|---|
| Author diagrams, 146 | `corpus/gold_candidates/papers/<id>/rules.json` | `docs/v7_handoff/gold_eval_v7.py`: `graph_score` preset `author`, `gold_of` (direction of `meta.json`), pooled, `boot` (1000 resamples, `Random(0)`); last column = preset `author_inv`, pooled F1 | exact |
| 28 test papers | same graphs, the 28 ids with `source=gold_author, split=test` in `corpus/silver/split_v7_346.csv` (in the paper it comes from `alg3/experiments/v7_346/score.py --split test`, arm `units_v6`, equal to "Or's rules.json") | same | exact |
| Blueprints, 91 | `corpus/gold_blueprints/<id>/rules.json` | `docs/v7_handoff/gold_eval_bp_v7.py`: presets `blueprint` / `blueprint_inv`, `score_gold.summary` (1000, one `Random(0)` stream shared over the extractors v7, rules, tagger, ta in that order) | exact |
| 77 TheoremGraph papers | `rules.json` of the 77 ids with a non-absent `theoremgraph.json` | `scripts/gold_candidates/compare_theoremgraph.py`: preset `author`, `boot` (1000, `Random(0)`) | exact |

No acyclicity step is applied to the sentence-rules arm (it only exists for the edge model in `ta.json`).
The table's first number is node **recall** (column "Node R"), not node precision.

| row | paper (copied) | reproduced from the saved `rules.json` |
|---|---|---|
| Author diagrams, 146 | 0.974, 0.770, 0.520, 0.621 [0.579, 0.663], inv 0.556 | 0.974, 0.770, 0.520, 0.621 [0.579, 0.663], inv 0.556 |
| 28 test papers | 0.967, 0.675, 0.465, 0.551 [0.454, 0.648] | 0.967, 0.675, 0.465, 0.551 [0.454, 0.648] |
| Blueprints, 91 | 0.948, 0.418, 0.390, 0.403 [0.306, 0.494], inv 0.483 | 0.948, 0.418, 0.390, 0.403 [0.306, 0.494], inv 0.483 |
| 77 TheoremGraph papers | 0.977, 0.806, 0.481, 0.603 [0.537, 0.667] | 0.977, 0.806, 0.481, 0.603 [0.537, 0.667] |

Re-parsing with the OLD rule set and today's code (`parse_to_unified(paper.tex, id, rules_dir)`, the call of
`score_gold.py`) gives graphs whose nodes and edges are identical to the saved `rules.json` on 146 of 146 diagram
papers, and identical scores on the 91 blueprints. So there is no parser drift, and old-vs-new below is the rule set alone.

## 2. New rows

Columns: node R, edge P, edge R, edge F1 [95%], hierarchy-invariant edge F1.

| row | old rules (paper) | NEW rules, same input as the old row | new - old, edge F1, paired [95%] |
|---|---|---|---|
| Author diagrams, 146 | 0.974, 0.770, 0.520, 0.621 [0.579, 0.663], 0.556 | **0.974, 0.772, 0.519, 0.620 [0.578, 0.663], 0.555** | -0.001 [-0.003, +0.001] |
| 28 test papers | 0.967, 0.675, 0.465, 0.551 [0.454, 0.648] | **0.968, 0.667, 0.467, 0.550 [0.457, 0.649]** | -0.001 [-0.009, +0.006] |
| Blueprints, 91 | 0.948, 0.418, 0.390, 0.403 [0.306, 0.494], 0.483 | **0.948, 0.419, 0.390, 0.404 [0.307, 0.495], 0.483** | +0.001 [-0.000, +0.002] |
| 77 TheoremGraph papers | 0.977, 0.806, 0.481, 0.603 [0.537, 0.667] | **0.977, 0.814, 0.478, 0.602 [0.536, 0.667]** | -0.001 [-0.006, +0.003] |

Per-column differences new - old: 146: 0.000, +0.002, -0.001, -0.001, inv -0.001. 28: +0.001, -0.008, +0.002, -0.001.
Blueprints: 0.000, +0.001, 0.000, +0.001, inv 0.000. 77: 0.000, +0.008, -0.003, -0.001.
Other blueprint numbers: declared only 0.358 [0.253, 0.450] (old 0.357 [0.252, 0.448]); recall of dependencies on
definitions 0.182 and on results 0.596 (both unchanged, so the text's "0.18" and "0.60" stand).
Sentence rules minus TheoremGraph (all edges) on the 77: +0.180 [+0.117, +0.244] (old +0.181 [+0.118, +0.245]).
Node counts: diagrams 40,375 -> 40,667; blueprints 25,313 -> 25,307.

### Input: `paper.tex` or `paper_nodiag.tex` (unexpected)

The saved `rules.json` of the diagram papers is a copy of `full.json`, which `build_gold_review.py` parses from
`paper.tex`, i.e. the source **with** the diagram; `score_gold.py` also parses `ta.json` from `paper.tex`. The
table caption says the gold is removed from the input. On the 28 test papers the two inputs give identical scores;
on all 146 they differ by at most 0.002:

| arm, 146 papers | node R | edge P | edge R | edge F1 [95%] | hier.-inv. F1 |
|---|---|---|---|---|---|
| old rules, `paper.tex` (the paper's row) | 0.974 | 0.770 | 0.520 | 0.621 [0.579, 0.663] | 0.556 |
| old rules, `paper_nodiag.tex` | 0.974 | 0.772 | 0.521 | 0.622 [0.581, 0.665] | 0.556 |
| NEW rules, `paper.tex` | 0.974 | 0.772 | 0.519 | 0.620 [0.578, 0.663] | 0.555 |
| NEW rules, `paper_nodiag.tex` | 0.974 | 0.773 | 0.519 | 0.621 [0.579, 0.664] | 0.556 |
| T3 `ta.json` (`paper.tex`; the paper's row) | 0.974 | 0.776 | 0.542 | 0.638 [0.599, 0.678] | 0.555 |
| T3 `alg3/runs/v7_346/graphs/T-A+allpairs_acyclic` (no diagram) | 0.974 | 0.779 | 0.542 | 0.639 [0.600, 0.679] | 0.556 |

77 papers, `paper_nodiag.tex`: old 0.977, 0.809, 0.480, 0.603 [0.537, 0.667]; new 0.977, 0.817, 0.477, 0.602 [0.536, 0.667].
The NEW `paper_nodiag.tex` scores equal those of `alg3/runs/v7_lc/graphs/units_v7_n120` (parsed yesterday by `parse_all.py`).

## 3. Paired differences, T3 extractor minus sentence rules (edge F1)

Paired bootstrap over items, 1000 resamples, `random.Random(0)`, the `paired` function of `compare_theoremgraph.py`
(no script for these two numbers of the text was found; this recipe reproduces the diagram number exactly).
T3 = `ta.json`; on the 28 test papers `T-A+allpairs_acyclic` gives the same values.

| set | paper (copied) | T3 - old rules, here | T3 - NEW rules |
|---|---|---|---|
| 28 test diagram papers | 0.034 [0.011, 0.053] | +0.034 [+0.011, +0.053] | **+0.035 [+0.015, +0.053]** |
| Blueprints, 91 | 0.090 [0.018, 0.169] | +0.090 [+0.018, +0.171] | **+0.089 [+0.018, +0.170]** |
| Author diagrams, 146 | not in the text | +0.017 [+0.005, +0.028] | +0.018 [+0.006, +0.029] (`paper_nodiag.tex`: +0.017 [+0.005, +0.028]) |
| 77 TheoremGraph papers | not in the text | +0.008 [-0.006, +0.022] | +0.008 [-0.005, +0.023] |
| Blueprints, hierarchy-invariant | not in the text | +0.082 [+0.058, +0.106] | +0.082 [+0.057, +0.106] |

The blueprint upper bound of the text (0.169) is not reproduced: 0.171 with 1000 and with 10,000 resamples. With
10,000 resamples the 28-paper interval is [0.011, 0.054] (old) and [0.015, 0.053] (new).
The sentence of the text with the T3 extractor's node recall and dependency recall (54% diagrams, 57% blueprints)
does not involve the rule set and is unchanged.

## 4. Figure

`fig:quality-bars` is drawn by `/mnt/c/Code/Github/Papers/Saranga/scripts/make_quality_bars.py`. It reads **no
input file**: the values are typed into the script (dict `A`, key `"Sentence rules"`, for the three gold groups:
(.621, .579, .663), (.403, .306, .494), (.603, .537, .667); list `B`, entry `"Sentence\nrules"`, for the test
papers). To regenerate, edit these tuples and run the script; it writes `figures/quality_bars.{pdf,png}`.
With the new rule set and the old row's input the tuples would be (.620, .578, .663), (.404, .307, .495),
(.602, .536, .667). Not regenerated.

## 5. Commands and files

    cd /mnt/c/Code/Github/Saranga
    PYTHONHASHSEED=0 python3 alg3/runs/v7_lc/gold_rules_v7/parse_gold.py alg3/runs/v7_lc/units_n120 new 3
    PYTHONHASHSEED=0 python3 alg3/runs/v7_lc/gold_rules_v7/parse_gold.py extractors/rules/silver_v6__sentence_rules_haiku__2026-10 old 3
    PYTHONHASHSEED=0 python3 alg3/runs/v7_lc/gold_rules_v7/score_gold_rules.py

- `gold_rules_v7/parse_gold.py`: `math_paper_parser.parse_to_unified(tex, id, rules_dir)` on `paper.tex` and
  `paper_nodiag.tex` of the 146 papers and on the existing `blueprint.tex` of the 91 blueprints (read only; not
  regenerated from `all.tex`), 3 workers, about 90 s per rule set. Output `gold_rules_v7/graphs/{old,new}/{author_paper,author_nodiag,blueprint}/<id>.json`.
- `gold_rules_v7/score_gold_rules.py`: imports `gold_eval_v7`, `gold_eval_bp_v7`, `score_gold`, `compare_theoremgraph`
  and uses their `gold_of`, `boot`, `summary` unchanged. Output `gold_rules_v7/logs/score.log` (all tables, also
  with 10,000 resamples) and `gold_rules_v7/scores.json`.

## 6. Diagram-stripped input (added 2026-12-29)

Every extractor row on the diagram papers recomputed from `paper_nodiag.tex`. All numbers are **computed here**;
the column "paper" is the value now printed (from `paper.tex` where it says so). Bootstrap: 1000 resamples,
`Random(0)` (`gold_eval_v7.boot`, `compare_theoremgraph.paired`).

**Result: stripping the diagram changes two of the 146 papers' scores, both training papers
(2402.07419: edge F1 0.58 -> 0.56; 2606.28030: 0.47 -> 0.61 for T3, 0.53 -> 0.61 for the rules). The 28 test
papers and the 16 TheoremGraph test papers are unchanged to the last digit; the 146 rows move by at most 0.003
and the 77 rows by at most 0.003 (edge P only).**

### 6.1 Recipe and reproduction of the T3 rows

`score_gold.py`, arm `ta`: `parse_to_unified(paper.tex, id, extractors/rules/silver_v7__sentence_tagger__2026-10)`,
then `alg3/edges.add_edges(g, EdgeModel(extractors/edges/silver_v7__edges_allpairs__2026-10), tex=<the source>)`.
The acyclicity step is the cycle check inside `alg3/edges_all.apply` (no separate pass). Re-run from `paper.tex`,
the graphs equal the saved `ta.json` (nodes and edges) on 146 of 146 papers, so the three paper rows reproduce
exactly. Re-run from `paper_nodiag.tex`, they equal the saved `alg3/runs/v7_346/graphs/T-A+allpairs_acyclic`
on 146 of 146 (those were parsed from `alg3/cache/v7_346/tex`, which is the stripped source).

### 6.2 Check of the stripped sources

All 146 `paper_nodiag.tex` exist, none is identical to `paper.tex`, all contain the placeholder
"[omitted: a diagram of this paper's results, not reproduced here]", none has a remaining drawing
(`tikzpicture`, `tikzcd`, `picture`, `xy`, `\xymatrix`) that cites a `\ref` key of the gold boxes, and all are
byte-identical to `corpus/silver/tex_pool/<id>.tex`, `corpus/silver/tex_staged/<id>/source/<id>.tex` and
`alg3/cache/v7_346/tex/<id>/source/<id>.tex`. Nothing to list.
With and without the diagram the T3 graph differs on 24 papers and the sentence-rules graph on 20, but the scores
differ on the two papers above only.

### 6.3 Rows of `tab:gold-results` (node R, edge P, edge R, edge F1 [95%], hier.-inv. F1)

| row | paper now | from `paper_nodiag.tex` |
|---|---|---|
| T3, author diagrams, 146 | 0.974, 0.776, 0.542, 0.638 [0.599, 0.678], 0.555 (`paper.tex`) | **0.974, 0.779, 0.542, 0.639 [0.600, 0.679], 0.556** |
| T3, 28 test | 0.968, 0.739, 0.483, 0.584 [0.491, 0.677] (already stripped: `score.py`) | 0.968, 0.739, 0.483, 0.584 [0.491, 0.677] (same) |
| T3, 77 TheoremGraph papers | 0.978, 0.786, 0.499, 0.610 [0.547, 0.668] (`paper.tex`) | **0.978, 0.789, 0.498, 0.610 [0.547, 0.668]** |
| Sentence rules (new set), 146 | 0.974, 0.772, 0.519, 0.620 [0.578, 0.663], 0.555 (`paper.tex`, section 2) | **0.974, 0.773, 0.519, 0.621 [0.579, 0.664], 0.556** |
| Sentence rules (new set), 28 test | 0.968, 0.667, 0.467, 0.550 [0.457, 0.649] | same |
| Sentence rules (new set), 77 | 0.977, 0.814, 0.478, 0.602 [0.536, 0.667] (`paper.tex`) | **0.977, 0.817, 0.477, 0.602 [0.536, 0.667]** |

(The "paper now" sentence-rules values are those of section 2 above; check them against the current .tex.)

### 6.4 Paired differences from the stripped sources (edge F1)

| difference | from `paper.tex` | from `paper_nodiag.tex` |
|---|---|---|
| T3 - new sentence rules, 28 test | +0.035 [+0.015, +0.053] | +0.035 [+0.015, +0.053] |
| T3 - new sentence rules, 146 | +0.018 [+0.006, +0.029] | +0.018 [+0.006, +0.029] |
| T3 - new sentence rules, 77 | +0.008 [-0.005, +0.023] | +0.008 [-0.005, +0.023] |
| T3 - old (v6) sentence rules, 28 test | +0.034 [+0.011, +0.053] | +0.034 [+0.011, +0.053] |
| T3 - TheoremGraph (all edges), 77 | +0.189 [+0.130, +0.249] | +0.189 [+0.129, +0.249] |
| new sentence rules - TheoremGraph, 77 | +0.180 [+0.117, +0.244] | +0.180 [+0.117, +0.244] |
| T3 - TheoremGraph, 16 test papers | +0.377 [+0.223, +0.532] | same (T3 0.681, TheoremGraph 0.304) |
| stripped - unstripped, T3, 146 | | +0.001 [-0.000, +0.004] |

### 6.5 Other numbers of Section 3.1 and the test tables

| number in the paper | input it was computed from | from the stripped source |
|---|---|---|
| T3 "recovers 54%" of the drawn dependencies (146) | `ta.json`, `paper.tex` | edge R 0.542, 54% (unchanged) |
| T3 "matches the node recall of the LLM" | `paper.tex` | node R 0.974 (unchanged) |
| T3 "50%" on the 77 TheoremGraph papers | `paper.tex` | edge R 0.498 (was 0.499), still 50% |
| 16 test TheoremGraph papers: 0.68 vs 0.30, paired 0.38 [0.22, 0.53] | `ta.json`, `paper.tex` (`depth_t2_t3_and_tg_test.py`) | 0.681 vs 0.304, +0.377 [0.223, 0.532] (unchanged) |
| 28 test: 0.58 vs 0.55 vs 0.79 | stripped (`alg3/cache/v7_346/tex`) | unchanged |
| `tab:distill-main` / `tab:alg3-test`, Diagrams column: environment parser 0.548 [0.455, 0.648] | stripped (`score.py`, graphs parsed from `alg3/cache/v7_346/tex`) | 0.548 [0.455, 0.648], recomputed (rules dir `alg3/cache/_empty_rules`) |
| sentence rules 0.550 [0.457, 0.649] (new set; old set 0.551 [0.454, 0.648]) | stripped | same, recomputed |
| tagger + definition edges 0.567 [0.472, 0.661] | stripped | 0.567 [0.472, 0.661], recomputed with `extractors/edges/silver_v7__edges_stack__2026-10` |
| tagger + all pairs 0.587 [0.491, 0.683] | stripped | 0.587 [0.491, 0.683], recomputed: released all-pairs model with `edges_all._reaches` patched to False |
| tagger + all pairs, acyclic 0.584 [0.491, 0.677] | stripped | 0.584 [0.491, 0.677], recomputed |

So only the "all 146" and "77" rows of the T3 extractor and of the sentence rules in `tab:gold-results` were
computed with the diagram in the source; the test tables were already stripped. The blueprint rows have no diagram.
The saved result files `gold_eval_v7_acyclic.json`, `compare_theoremgraph_acyclic.json` and the per-paper
`rules.json` / `ta.json` / `scores.json` under `corpus/` still hold the `paper.tex` values (not changed here);
`score_gold.py` would need `paper_nodiag.tex` in place of `paper.tex` to regenerate them stripped.

Not recomputed, model not on disk: the original run folders `alg3/runs/v7_346/T-A/{model,edges}` and the graph
folders `T-A+edges`, `T-A+allpairs_old` are gone; the released copies under `extractors/` were used and reproduce
the printed values exactly. The arms `alg3_TS`, `alg3_TG` and the v6 arms have no diagram number in these tables
and were not run.

### 6.6 The LLM extractor's diagram rows

Not rerun. Evidence that its 146 extractions (`corpus/silver/opus-5.5__v7_gold`) read the stripped source:
`metadata.provenance.source` of all 146 is `corpus/silver/tex_staged/<id>/source/<id>.tex`, which is
byte-identical to `paper_nodiag.tex` for all 146 and to `paper.tex` for none; `paper_nodiag.tex` was written on
2026-10-19 03:30, before every extraction file; 5 of the extractions quote the placeholder text; an earlier run that
read the diagram is kept apart as `corpus/silver/opus-5.5__v7_gold_leaky` (61 files) and `docs/v7_handoff/run_stats.py`
marks the gold-author prompts as stripped. Caveat: the provenance stamp is a backfill (`stamped: backfill`,
2026-10-24), so it records where the source was staged, not a log of what each agent opened.

### 6.7 Caveats

- The direction of each diagram's arrows (`meta.json`, part of the gold) was detected once from the sentence-rules
  graph of `paper.tex`; it is kept as is, so the gold is the same for both inputs.
- The gold itself (`gold.json`) is built from the diagram in `paper.tex`, as it must be.

### 6.8 Commands

    PYTHONHASHSEED=0 python3 alg3/runs/v7_lc/gold_rules_v7/parse_t3.py 3        # 4.5 min; graphs/{t3,t3_nocheck,t3_stack,base}/{author_paper,author_nodiag}/
    PYTHONHASHSEED=0 python3 alg3/runs/v7_lc/gold_rules_v7/score_stripped.py    # logs/score_stripped.log, scores_stripped.json
