# Author-drawn dependency diagrams in arXiv: survey summary
_Generated 2026-10-13. All files are in `/tmp/claude-1000/diagram_survey_cluster/final/` (local) and `$DIAGRAM_SURVEY_DIR/final/` (cluster; see `_paths.py`)._

## Method
1. **Scanner** (`scan_diagrams.py`, pure regex, standard library only). It reads each flattened `.tex` file (≤12 MB, 20 s limit per file) and strips comments. It then collects every figure-like float (`figure`, `figure*`, `wrapfigure`, ...) that holds a drawing or graphics, plus standalone `tikzpicture`, `tikzcd`, `xymatrix`, `\xy`, `diagram`, `pspicture`, `psmatrix`, `dot2tex`, `forest` and `picture` environments, and math arrays with implication arrows and theorem names. For each one it records:
   - the caption;
   - ±15 lines of context, plus the text around every `\ref` to the figure's label;
   - vocabulary hits in three tiers: *DEP* (dependence between sections/results, logical dependence, Leitfaden, "arrow ... means ... used in the proof", reading order, Abhängigkeit/dépendance ...), *STRUCT* (structure/outline/scheme/flowchart of the proof, proof strategy, organization of the paper ...) and *MID* (dependency graph, roadmap, flowchart);
   - node and edge counts;
   - the number of nodes whose text carries `\ref`/`\cref`/user ref-macros (including `\newcommand{\lemref}...`) to labels of theorem-like environments or sections, and the number of nodes with "Lemma 3.2"-style names;
   - a 3 KB source snippet;
   - a score. Commutative-diagram environments with no vocabulary, image-only figures without caption evidence, and physics/CS negative phrases are penalised.
2. **Test slice** 2015/01 (7,073 papers): tuned by hand (e.g. "chronological order", "cross section depends on", "dependence of the results on the mass" and astronomy "reading order" all removed).
3. **SLURM**: 420 year-month array tasks on glacier, 8 cores each, resumable per day. Full v1 run, then a v2 rescan after a TikZ node-syntax fix. **2,920,489 papers listed, 2,654,258 with .tex; throughput 16.6 papers/s/core.** 220 files hit the 20 s limit and are being rerun with a 600 s limit.
4. **Merge** with arXiv metadata (title, categories) and the 100K sample. Duplicate figures are removed and the score is adjusted (math-category bonus; logic "proof tree" figures demoted). Final ranking uses the feature tiers Q1–Q6 below.
5. **Verification**: 2,995 papers were classified by the agent reading compact per-paper views; no LLM API calls or scripts assigned classes. Drawn figures (verified_by=`agent_read_snippet`) were judged from the caption, context and the first ~200 characters of the source/node texts. Image-only figures (`agent_read_caption_only`) were judged from the caption only, so treat them as lower confidence. Classes:
   - **a** results-level dependency graph (lemmas/theorems; also diagrams whose arrows are labelled by, or whose nodes are, the paper's numbered results);
   - **b** section/chapter-level structure;
   - **c** concept/method flowchart, case tree, or implication map between notions;
   - **d** false positive.
6. **100K flag**: `in_100k` = id in `sampled_100k_papers.csv`.
7. **Stage 7** (`fetch_eprints.py`): downloads the e-print (≤1 request/3 s, resumable) to `$GOLD_AUTHOR_DIAGRAMS_DIR/<id>/`, unpacks it, and locates the figure (`figure.json`: environment, caption, label, graphics files, TikZ/xy code, where it is referenced). It then parses TikZ/tikzcd/xymatrix/picture into nodes (with `\ref` resolved to the paper's own label → environment/section) and edges (`graph_tikz.json`), and converts image figures to PNG (pdftoppm/gs). No LLM or vision model was run.

## Counts
| Stage | Count |
|---|---|
| papers scanned (with .tex) | 2,654,258 |
| candidate figures | 36,786 |
| papers with ≥1 candidate | 30,581 |
| candidate papers in the 100K set | 762 |
| papers verified | 2,995 (a=623, b=528, c=898, d=946) |
| of which drawn (`agent_read_snippet`) | a=478, b=158, c=690, d=136 |
| of which image, caption only | a=145, b=370, c=208, d=810 |
| verified a/b in the 100K set | 59 |
| stage 7: e-prints fetched / figure located / TikZ-xy graph parsed / graph with ≥1 edge / PNG | 1380 / 1377 / 803 / 729 / 418 |

## Tiers and precision
In the "verified a/b/c/d" column, precision among verified papers is biased upward for tiers verified top-down by score. The last column is the stratified random sample (seeded) and is the unbiased estimate.

| Tier | Definition | Papers | Verified | a / b / c / d | a+b among verified | a+b in random sample |
|---|---|---|---|---|---|---|
| Q1 | drawn figure, >=2 nodes naming results/sections, dependency/structure vocabulary | 555 | 555 | 289 / 108 / 150 / 8 | 72% | 20/34 |
| Q2 | drawn, >=2 ref nodes, only flowchart/roadmap/dependency-graph words | 338 | 338 | 78 / 28 / 230 / 2 | 31% | 6/19 |
| Q3a | image-only figure, structure/dependency phrase in caption or figure-reference text | 3,561 | 1,464 | 145 / 370 / 164 / 785 | 35% | 15/45 |
| Q3b | image-only, only 'used in the proof of'-type phrase | 566 | 17 | 0 / 0 / 0 / 17 | 0% | 0/17 |
| Q4 | drawn graph, >=3 ref nodes, no vocabulary (TikZ/picture/pstricks) | 1,651 | 267 | 65 / 6 / 139 / 57 | 27% | 12/56 |
| Q4cd | same, tikzcd/xymatrix | 703 | 255 | 40 / 14 / 156 / 45 | 21% | 7/23 |
| Q5 | drawn, vocabulary, <2 ref nodes | 1,517 | 35 | 5 / 2 / 8 / 20 | 20% | 5/33 |
| Q6 | everything else (mostly CS/physics method flowcharts) | 21,690 | 64 | 1 / 0 / 51 / 12 | 2% | 0/63 |

**Estimated precision of the unverified remainder** (class a+b), from the random samples and from top-down verification:
- Q3a figure-reference-only images (~2,100): ~5%.
- Q3b: ~0%.
- Q4 rank >200 (~1,400): ~15–20%.
- Q4cd rank >255 (~450): ~10–15%.
- Q5 (~1,480): ~15–17%.
- Q6 (~21,600): 0/63 sampled, so the 95% upper bound is ≈5%.

Expected further true diagrams among the unverified tiers: roughly 600–700 (mostly in Q4/Q5), plus an uncertain tail in Q6.

**Caveats**
- Class *a* includes "implication maps" whose nodes are the paper's own numbered statements. Concept-level implication maps (between named properties, even with theorem-labelled arrows) were put in *c*.
- Image-only verdicts come from the caption alone.
- Node and edge counts come from the regex scanner, or from `graph_tikz.json` where stage 7 parsed the figure. Counts for image figures are empty. Edges between bare coordinates are recovered only when the nodes have numeric positions.

## Best 50 (class a, ranked by ref-labelled nodes + edges)
| arXiv | cat | kind | nodes | edges | ref nodes | 100K | description |
|---|---|---|---|---|---|---|---|
| 2401.16225 | quant-ph | tikz | 44 | 85 | 44 |  | Dependencies between lemmas/props/thms, 44 nodes (graphviz-generated) |
| 2510.15363 | stat.ML | tikz | 41 | 75 | 41 |  | Proof dependency graph; arrow x->y = proof of y relies on x |
| 2510.18259 | stat.ML | tikz | 28 | 36 | 28 |  | Proof dependency graph; x->y = proof of y relies on x |
| 2105.00422 | math.OA | xymatrix | 24 | 43 | 15 |  | Diagram with main results (implications) |
| 2510.21314 | cs.LG | tikz | 22 | 34 | 22 |  | Proof dependency: lemma->theorem arrows |
| 2310.16286 | math.NT | tikzcd | 28 | 28 | 25 |  | Structure of proof of main result (tikzcd) |
| 2405.04001 | math.DG | tikz | 15 | 36 | 15 |  | Structure of proof of main thm |
| 2010.15928 | cs.IT | tikz | 62 | 26 | 24 |  | Proof strategy for main theorem (props/eqs) |
| 1301.0802 | math.ST | xymatrix | 22 | 30 | 17 |  | Chart of dependence structure of main theorems and lemmas (xymatrix) |
| 1404.6157 | math.SG | xymatrix | 21 | 25 | 21 |  | Borman-Eliashberg-Murphy overtwisted: arrows between props = used in proof |
| 2502.18167 | cs.LG | tikz | 22 | 25 | 20 |  | Proof structure diagram of main results |
| 2506.15295 | cs.GT | tikz | 16 | 28 | 16 |  | Dependencies among statements (dot2tex-generated tikz) |
| 2411.17599 | math.NT | tikz | 21 | 21 | 21 |  | Dependency graph; arrow a->b = proof of b depends on a |
| 2305.11233 | math.CO | tikz | 19 | 23 | 19 |  | Diagram of main results and interrelations (defs+thms) |
| 1811.00966 | math.NT | tikzcd | 24 | 22 | 20 |  | Structure of proof (tikzcd) |
| 2106.10357 | math.NT | tikzcd | 25 | 21 | 21 |  | Structure of proof (tikzcd) |
| 2303.03992 | math.AP | tikz | 18 | 23 | 18 |  | Connections between sections and propositions |
| 2003.07517 | math.NT | tikzcd | 24 | 22 | 19 |  | Structure of proof of main theorem (tikzcd) |
| math/0306065 | math.AG | xymatrix | 42 | 26 | 15 |  | Structure of paper: case tree with theorem refs (Kawakita) |
| 2306.03640 | cs.CC | tikz | 48 | 18 | 22 |  | Outline of proof of lower bounds (reduction chain) |
| 1802.00756 | cs.LO | tikz | 16 | 29 | 11 |  | Diagrammatic summary of results (proof systems) |
| 1611.04460 | math.ST | tikz | 20 | 26 | 13 |  | Map of results proved in appendix (lemma dependence) |
| 2410.04458 | cs.LG | tikz | 15 | 22 | 15 |  | Dependency graph of lemmas (Adam convergence) |
| 2408.12785 | math.DS | tikzcd | 48 | 18 | 18 |  | Results and logical dependencies (tikzcd with boxed theorems) |
| 2505.02487 | quant-ph | tikz | 17 | 21 | 15 |  | Structure of the proofs |
| 1803.01284 | math.AT | tikz | 18 | 18 | 18 | yes | Concordance of results (cref nodes) |
| 2503.05527 | math.GR | tikz | 25 | 25 | 10 |  | Dependency diagram for a section, results of paper + cited paper |
| 1407.3341 | cs.AI | picture | 36 | 13 | 22 |  | Dependencies between results (picture env, ovals) |
| 2310.14959 | cs.DS | tikz | 18 | 18 | 16 |  | Proof structure with section boxes and lemma refs |
| 2504.10428 | stat.ML | tikz | 17 | 18 | 16 |  | Outline of proof of main theorem |
| 2010.15751 | math.CO | tikz | 16 | 17 | 16 |  | Structure of proof of Thm; arrow A->B = A used in proof of B; nodes carry section refs |
| 2312.08049 | math.CO | tikz | 26 | 7 | 26 |  | Outline of proof of stability thm, lemmas grouped by section |
| 2312.14012 | hep-ph | tikz | 20 | 22 | 11 |  | Flowchart of proof of on-shell region theorem via lemmas |
| 2207.05617 | cs.PL | tikz | 39 | 33 | 0 |  | Logical dependencies in metatheory; tail lemma used in proof of head |
| 2205.15352 | math.GT | tikzcd | 17 | 18 | 14 |  | Structure of proof of main result (boat-shaped tikzcd) |
| 1908.09889 | math.PR | tikz | 42 | 10 | 21 | yes | Dependencies among lemmas/props in Section 4 |
| 1607.05980 | math.ST | tikz | 24 | 12 | 19 | yes | Proof structure for characterization results |
| 1603.03024 | cs.DS | tikz | 14 | 17 | 14 | yes | Claim chart: interdependencies of claims in analysis section |
| 2205.14466 | math.CO | xymatrix | 19 | 18 | 13 |  | Overall flowchart for results (lemmas) |
| 1904.03818 | math.CO | xymatrix | 26 | 21 | 9 |  | Overall flowchart of proof (xymatrix with Theorem/section refs) |
| 2204.08798 | econ.TH | pstricks | 17 | 13 | 17 |  | Proof of theorem: arrows between L/C/T refs (pstricks) |
| 2402.14294 | cs.LG | tikzcd | 40 | 21 | 8 |  | Implication diagram of properties; arrow labels = propositions proving them |
| 2006.12363 | cs.DS | tikz | 11 | 17 | 11 |  | Diagram of proof of main theorem; arrows = used to prove |
| 2509.24820 | stat.CO | tikz | 17 | 14 | 14 |  | Diagram of proof of Thm 1 (assumptions/theorems) |
| 2505.01786 | math-ph | tikz | 32 | 14 | 14 |  | Flowchart of proof structure of Thm 4 (concept boxes with refs) |
| 1404.4020 | cs.CC | tikz | 26 | 14 | 14 | yes | Flow chart of hardness reductions in proof of dichotomy |
| 2004.00396 | cs.PL | tikz | 6 | 23 | 5 |  | Dependencies between properties in a section |
| 2305.01459 | cs.IT | tikz | 0 | 28 | 0 |  | A->B = A used in proof of B |
| 1104.4525 | math.CA | picture | 15 | 12 | 15 | yes | Flow chart of proof of Thm 1 (picture env, lemma boxes) |
| 2205.03118 | eess.SY | tikz | 12 | 15 | 12 |  | Structure of proof of main results (assumptions/lemmas) |

## Files
- `candidates.jsonl`: every candidate figure, with all evidence (caption, context, figure-ref context, vocabulary hits, sample node texts, 3 KB source snippet, counts, score, tier, title, categories, in_100k, verified_class).
- `verified.csv`: arxiv_id, title, year, primary_category, in_100k, class, figure_kind, nodes, edges, ref_labelled_nodes, verified_by, notes, score, tier, caption.
- `verified.jsonl`: classes a/b/c in the shared gold schema (`/tmp/claude-1000/gold_collection/SCHEMA.md`).
- Cluster: `gold_author_diagrams/<id>/{eprint.*, src/, figure.json, graph_tikz.json, fig*.png}`.
- Scripts: `scan_diagrams.py`, `merge.py`, `fetch_eprints.py`, `build_final.py`, `tiers2.py` (local and in `$DIAGRAM_SURVEY_DIR/`).
