# Distillation numbers recomputed on v7 labels only (run 2026-12-28/29)

Everything here is scored against the v7 silver (`alg3/cache/v7_346/silver`), split `alg3/cache/v7_346/split_{S,A}.csv`
(= `corpus/silver/split_v7_346.csv`, checked identical). Test papers: 68 = 40 silver + 28 diagram.
Node score: graded one-to-one match (m1g), pooled, 95% paper bootstrap (1000 resamples, seed 0), computed with the
`f1`/`boot`/`node_f` functions of `alg3/experiments/v7_346/score.py`, imported unchanged by `score_lc.py`.
Full tables: `scores_test.md` (test) and `scores_val.md` (validation, nodes only) in this folder.

**Computed here** unless a cell is marked *(copied)*. Copied numbers come from
`alg3/experiments/v7_346/RESULTS_test_oct22.md` or from the paper.

## 1. Node F1 against the number of training papers (v7 labels)

Base parser (no training): 68 test papers **0.653 [0.607, 0.688]**, 40 silver test papers **0.617 [0.531, 0.670]**.

| training papers | sentence rules, 68 test | tagger, 68 test | sentence rules, 40 silver test | tagger, 40 silver test |
|---|---|---|---|---|
| 40 (subset of silver) | 0.715 [0.683, 0.738] | 0.736 [0.710, 0.756] | 0.687 [0.631, 0.722] | 0.715 [0.672, 0.746] |
| 80 (subset of silver) | 0.724 [0.690, 0.748] | 0.743 [0.715, 0.763] | 0.697 [0.639, 0.732] | 0.718 [0.674, 0.747] |
| 120 (silver) | 0.728 [0.694, 0.752] | 0.749 [0.722, 0.769] | 0.701 [0.643, 0.735] | 0.722 [0.680, 0.750] |
| 210 (silver + diagram) | 0.731 [0.698, 0.754] (a) | 0.756 [0.731, 0.776] (b) | 0.699 [0.644, 0.735] (a) | 0.729 [0.690, 0.755] (b) |

(a) The 210-paper rule run stopped at the 2,000-call limit inside round 1, so it is not a finished run (see section 7).
(b) Tagger at 210 = the released model `extractors/rules/silver_v7__sentence_tagger__2026-10` (T-A), re-parsed and
re-scored here. A T-A model retrained here with the current code gives 0.757 [0.732, 0.777] (68) and
0.731 [0.692, 0.757] (40); retrained minus released +0.001 [-0.002, +0.004].

Tagger at 120 = T-S retrained here (the Oct 20 model was not on disk). Check against the existing result file:

| arm | here (68 test) | RESULTS_test_oct22.md *(copied)* |
|---|---|---|
| base | 0.653 [0.607, 0.688] P 0.944 R 0.500 | 0.654 [0.607, 0.689] P 0.945 R 0.500 |
| sentence rules, v6-trained | 0.722 [0.690, 0.746] P 0.818 R 0.647 | 0.723 [0.690, 0.746] P 0.818 R 0.647 |
| tagger, v6 release | 0.749 [0.720, 0.771] P 0.841 R 0.675 | 0.749 [0.720, 0.772] P 0.841 R 0.675 |
| tagger T-S (120, v7) | 0.749 [0.722, 0.769] P 0.798 R 0.705 | 0.749 [0.722, 0.771] P 0.783 R 0.718 |
| tagger T-A (210, v7) | 0.756 [0.731, 0.776] P 0.817 R 0.703 | 0.756 [0.732, 0.776] P 0.817 R 0.704 |

The fixed extractors reproduce to within 0.001 (the parser changed slightly since October). The retrained T-S has the
same F1 as the October T-S but a different precision/recall balance (other thresholds), on the 40 silver papers
0.722 against 0.725.

Nested subsets: the `n40` and `n80` ids of `alg3/learning_curve_subsets.json` are all training papers of `split_S.csv`
(40 and 80 ids, n40 inside n80), so they were used as they are. Note: the 40 ids are not 2 per category (they cover
16 of the 20 categories, 1 to 4 papers each), which differs from what the caption of `tab:learning-curve` says.

## 2. Sentence-rules row for `tab:distill-main` (rules learned from v7 labels of the 120 silver training papers)

| extractor | node P | node R | node F1 [95% CI] | edge P | edge R | edge F1 [95% CI] | diagrams edge F1 [95% CI] (28 papers) |
|---|---|---|---|---|---|---|---|
| base parser | 0.944 | 0.500 | 0.653 [0.607, 0.688] | 0.422 | 0.216 | 0.286 [0.256, 0.313] | 0.548 [0.455, 0.648] |
| sentence rules, 120 v6 (current row) | 0.818 | 0.647 | 0.722 [0.690, 0.746] | 0.396 | 0.224 | 0.286 [0.258, 0.313] | 0.551 [0.454, 0.648] |
| **sentence rules, 120 v7 (new)** | **0.820** | **0.655** | **0.728 [0.694, 0.752]** | 0.395 | 0.223 | **0.285 [0.255, 0.313]** | **0.550 [0.457, 0.649]** |
| sentence rules, 210 v7 (call limit reached) | 0.843 | 0.645 | 0.731 [0.698, 0.754] | 0.401 | 0.224 | 0.287 [0.259, 0.313] | 0.556 [0.460, 0.654] |

The new rule set has **163 rules** (v6: 134). Edges are the base parser's edge builder on the rule set's nodes;
new rules minus base on edges: -0.001 [-0.003, +0.001]. New rules minus v6 rules on nodes: +0.006 [+0.000, +0.010].
On the 40 silver test papers the new row is P 0.823 R 0.610 F1 0.701 [0.643, 0.735]; on the 28 diagram papers
P 0.817 R 0.709 F1 0.759 [0.725, 0.790].

## 3. Paired differences on v7 (paired paper bootstrap, as score.py)

| difference | 68 test papers | 40 silver test papers | 28 diagram test papers |
|---|---|---|---|
| tagger − sentence rules, both 120 v7 | **+0.020 [+0.012, +0.032]** (0.749 vs 0.728) | +0.021 [+0.008, +0.042] (0.722 vs 0.701) | +0.020 [+0.008, +0.034] |
| tagger 210 (released) − tagger 120 (retrained here) | **+0.007 [+0.002, +0.013]** (0.756 vs 0.749) | +0.007 [+0.002, +0.015] | +0.007 [-0.002, +0.015] |
| tagger 210 (retrained here) − tagger 120 (retrained here) | +0.008 [+0.003, +0.013] (0.757 vs 0.749) | +0.009 [+0.004, +0.016] | +0.007 [-0.002, +0.016] |
| tagger − sentence rules at 40 | +0.021 [+0.012, +0.033] | +0.028 [+0.012, +0.051] | +0.014 [+0.004, +0.025] |
| tagger − sentence rules at 80 | +0.019 [+0.010, +0.030] | +0.021 [+0.008, +0.041] | +0.017 [+0.006, +0.032] |
| tagger 210 (released) − sentence rules 210 (call limit) | +0.025 [+0.015, +0.038] | +0.030 [+0.015, +0.056] | +0.020 [+0.010, +0.031] |
| sentence rules 80 − 40 | +0.009 [+0.003, +0.015] | +0.010 [+0.001, +0.019] | +0.007 [-0.001, +0.015] |
| sentence rules 120 − 80 | +0.004 [-0.000, +0.009] | +0.004 [-0.002, +0.010] | +0.005 [-0.003, +0.012] |
| sentence rules 210 − 120 | +0.003 [-0.002, +0.008] | -0.002 [-0.008, +0.004] | +0.007 [+0.000, +0.015] |
| tagger 80 − 40 | +0.007 [+0.000, +0.013] | +0.003 [-0.009, +0.013] | +0.011 [+0.004, +0.018] |
| tagger 120 − 80 | +0.006 [+0.001, +0.011] | +0.004 [-0.002, +0.012] | +0.008 [+0.001, +0.014] |

Paper now (v6, 40 test papers) *(copied)*: tagger − rules +0.027 [+0.015, +0.043], 0.729 against 0.702; tagger 210 − 120
+0.007 [+0.001, +0.014] (the latter from RESULTS_test_oct22.md with the October T-S model).

## 4. Base-parser coverage of the teacher's environment nodes

The original computation of "98.8%" (docs/v6_changelog.md, entry of 2026-10-10; repeated in docs/distillation_units.md
and alg3/doc/alg3_method.tex) is **not in the repository**: no script, and `alg3/analyze.py` does not compute it.
Re-implementation (`coverage.py` here): parse, silver texts and the "env" stratum exactly as
`scripts/compare_distillers.py` (a silver node is an environment node if its text is the body of a LaTeX environment,
`prose_units.Locator`). A silver environment node is *recovered with the teacher's type* if some base-parser node of
the same type has token containment >= 0.7 with it (not one-to-one). On v6 this gives 98.7%, with 0.15% missed and 98.6%
precision, against the documented 98.8% / 0.1% / 98%, so the definition is very likely the original one, and the
0.1 difference is the parser's changes since October.

| 200 silver papers | v6 silver | **v7 silver** |
|---|---|---|
| silver nodes / environment nodes | 18,010 / 6,768 | 18,799 / 6,828 |
| recovered with the teacher's type (any match) | 98.7% (documented 98.8%) | **98.1%** |
| found with any type | 99.85% | 99.84% |
| missed | 0.15% | 0.16% |
| one-to-one, same type (m1 recall of the env stratum) | 98.0% | 97.3% |
| one-to-one, graded (m1g recall) | 98.4% | 97.9% |
| precision of the base parser's environment nodes (m1) | 98.6% | 97.8% |

## 5. Choice of the tagger's settings, on v7 (information only)

No saved v7 result compares C or the other settings: `alg3/runs` held only parsed graphs, `alg3/experiments/v7_346`
has only the final recipe, and `alg3/doc/alg3_method.tex` (table `tab:tagger-dev`) has the v6 comparison only.
Retrained here on the v7 labels of the 120 silver training papers (T-S), recipe of run.sh with one setting changed at
a time. Out-of-fold = end-to-end F on the 120 training papers; validation = simulated end-to-end F on the 40
validation papers (both printed by train.py; no test paper involved).

| class weights | C | second pass | out-of-fold (v7) | validation (v7) | v6 values in alg3_method.tex *(copied)* |
|---|---|---|---|---|---|
| none | 0.3 | no | 0.685 | 0.722 | 0.676 / 0.720 |
| square root | 0.3 | no | 0.681 | 0.721 | 0.677 / 0.719 |
| square root | 0.1 | no | 0.687 | 0.724 | 0.682 / 0.720 |
| square root | 0.1 | yes | 0.695 | 0.725 | 0.688 / 0.726 |
| **square root** | **0.3** | **yes** | **0.698** | **0.728** | 0.694 / 0.726 |
| none | 0.3 | yes | 0.697 | 0.724 | not run on v6 |

On v7, C=0.3 against C=0.1 (with square-root weights and the second pass): out-of-fold 0.698 against 0.695,
validation 0.728 against 0.725. The same choice comes out on v7: C=0.3 and the second pass score highest on both
signals. The second pass is the only setting with a clear effect (+0.017 out of fold at C=0.3); the square-root
weights change nothing measurable with the second pass (0.698 against 0.697). The v6 column used the earlier
objective (`--objective unit`), so the two columns are not on the same scale.

## 6. Commands, runtimes, Haiku runs

All commands were run from the repo root with `PYTHONHASHSEED=0`. Scripts are in this folder; logs in `logs/`.

| step | command | runtime |
|---|---|---|
| parse 346 papers, v6 tagger (training graphs for `--objective e2e`) | `python3 -u alg3/experiments/v7_346/parse_all.py extractors/rules/silver_v6__sentence_tagger__2026-10 alg3/runs/v7_lc/graphs/release_v2b 7` | 48 s |
| parse, base | `... parse_all.py alg3/cache/_empty_rules alg3/runs/v7_lc/graphs/base 7` | 25 s |
| parse, v6 rules | `... parse_all.py extractors/rules/silver_v6__sentence_rules_haiku__2026-10 alg3/runs/v7_lc/graphs/units_v6 7` | 84 s |
| A: tagger n40, n80, T-S | `run_A.sh`: `alg3/data.py --splits train,val --tex-dir $C/tex --silver $C/silver --split-file $C/split_S.csv --out <D>/papers.pkl [--train-papers <ids>]`, then `alg3/train.py --data <D>/papers.pkl --out <D>/model --class-weight sqrt --stack --objective e2e --graphs alg3/runs/v7_lc/graphs/release_v2b --silver $C/silver` | n40 14+78 s, n80 22+123 s, T-S 20+213 s |
| A: tagger T-A retrained (check) | `run_A_TA.sh` (same with split_A.csv) | 39+325 s |
| B: dry check, stub teacher, no API | `PYTHONPATH=tests/stub_teacher python3 -u scripts/silver_distillation_merged.py --alg units --pilot-papers <8 ids> --splits $C/split_S.csv --t2-dir $C/silver --tex-dir $C/tex --eval-dir alg3/runs/v7_lc/stub_test --model claude-haiku-5-5 --threshold 0.7 --match-metric containment --val-papers val --accept f1 --train-metric m1g --max-llm-calls 12 --rounds 1` | 13 s |
| B: sentence rules | `run_B.sh n40|n80|n120|n210`: `ANTHROPIC_API_KEY="$(cat ~/.saranga_api_key)" python3 -u scripts/silver_distillation_merged.py --alg units --pilot-papers <ids> --splits <split_S.csv, or split_A.csv for n210> --t2-dir $C/silver --tex-dir $C/tex --eval-dir alg3/runs/v7_lc/units_<n> --model claude-haiku-5-5 --threshold 0.7 --match-metric containment --val-papers val --accept f1 --train-metric m1g --max-llm-calls 2000` | see below |
| node scores | `python3 scripts/compare_distillers.py run --config alg3/runs/v7_lc/v7_lc.json --stages eval --arms <arms> --workers 3..6` | reference arms 7 m 22 s; tagger arms 1 m 44 s; T-A 37 s; rules n40-n120 2 m 20 s; n210 21 s |
| graphs of the rule sets (edges, diagrams) | `python3 -u alg3/experiments/v7_346/parse_all.py alg3/runs/v7_lc/units_<n> alg3/runs/v7_lc/graphs/units_v7_<n>` | about 1 min each |
| tables | `python3 alg3/runs/v7_lc/score_lc.py > scores_test.md`; `... --split val --no-edges > scores_val.md` | 25 s |
| D: coverage | `python3 alg3/runs/v7_lc/coverage.py v6`; `... v7` | 1 m 53 s; 2 m 31 s |
| E: tagger variants | `run_E.sh`: train.py on `T-S/papers.pkl` with `--class-weight {sqrt,none} --C {0.1,0.3} [--stack]` | 106 to 166 s each, 5 runs |

`$C` = `alg3/cache/v7_346`. The rule options are those of the v6 recipe (arm `g_units_haiku_f1` of
`scripts/compare_configs/v6.json`: `--accept f1 --train-metric m1g`, everything else at its default, validation
papers = the split's val papers), except `--max-llm-calls 2000` (v6: 5000, of which it used 1,644).
Validation papers: the 40 silver val papers for n40/n80/n120, all 68 val papers for n210. No test paper was used
(the script's test check was left on).

Haiku runs (teacher `claude-haiku-5-5`; cost as the script reports it, at $0.10 / $0.50 per million input / output tokens):

| run | training / validation papers | model calls | cost | rules kept | wall time | how it ended |
|---|---|---|---|---|---|---|
| v6 release *(copied from recipe.json)* | 120 / 40 | 1,644 | $1.93 | 134 | about 1.4 h | stop rule |
| v7 n40 | 40 / 40 | 511 | $0.58 | 41 | 29 min | stop rule after round 2 (validation gain +0.0008) |
| v7 n80 | 80 / 40 | 1,116 | $1.27 | 106 | 61 min | stop rule after round 2 (+0.0004) |
| **v7 n120** | 120 / 40 | **1,606** | **$1.86** | **163** | 1 h 46 min | stop rule after round 2 (+0.0009) |
| v7 n210 | 210 / 68 | 2,001 | $2.70 | 125 | 10 h 08 min (see 7) | **call limit reached in round 1** |

**Total API cost: $6.41** (limit $10). n40, n80 and n120 ran at the same time. The stub check made no API call.

## 7. What did not match expectations

1. **The 210-paper rule run is truncated.** It reached the 2,000-call limit before the end of its first round, so
   it has fewer rules (125) than the 120-paper run (163), and its score (0.731) is a lower bound for a finished run. A
   finished run needs a higher limit, by the per-call cost about $1.5 to $2.5 more
   (`run_B.sh n210` resumes from `units_n210/units/` with `--resume`; raise `--max-llm-calls` in the script first).
2. **Its wall time was 10 h 08 min**, although the teacher stages sum to about 5.5 h of overlapping calls and scoring
   took 3.4 h. The date changed during the run, so the machine most likely slept; the result is not affected.
3. **Models and graphs of the October arms were not on disk**: `alg3/runs/v7_346/` held only the graphs of T-A and its
   edge variants, no model, and `runs/compare/v7_346_alg3` did not exist. So T-S was retrained, and base, the v6 rules
   and the v6 tagger were parsed again, all into this folder. T-A = the released v7 tagger (plus a retrained check).
4. **The retrained T-S is not identical to the October T-S**: same F1 on 68 (0.749), other precision and recall
   (0.798 / 0.705 against 0.783 / 0.718), 0.722 against 0.725 on the 40 silver papers. The parser changed since
   October and the thresholds are tuned on parsed graphs. The paired difference T-A − T-S is unchanged at +0.007.
5. **Base and v6 rules score 0.001 lower** than in RESULTS_test_oct22.md (0.653, 0.722 against 0.654, 0.723), for the
   same reason. Edge and diagram scores of base and the v6 rules reproduce (0.286, 0.286; 0.548, 0.551; one interval end differs by 0.001).
6. **The sentence rules are not flat on v7**: 0.715, 0.724, 0.728 at 40, 80, 120 on the 68 test papers, with
   80 − 40 = +0.009 [+0.003, +0.015]; on the 40 silver test papers 0.687, 0.697, 0.701. On v6 the paper has 0.698,
   0.702, 0.702. Each point is one run; three v6 runs at 120 spread over 0.701 to 0.703.
7. **The n40 subset is not 2 per category** (see section 1).
8. The 98.8% has no saved computation (section 4).
9. The first attempt to queue the variant runs of section 5 waited on itself and never started; it was stopped and
   the runs were started directly. Nothing else was affected.
10. Nothing was written outside `alg3/runs/v7_lc/`, apart from `alg3/cache/_empty_rules` being used read-only (it
    existed). The units script wrote only into its `--eval-dir`. Git was not touched.
