# Sentence rules learned from the v7 silver (December 2026)

163 sentence rules written by Claude Haiku 5.5 with `scripts/silver_distillation_merged.py --alg units`,
from the v7 LLM extractions of the 120 silver training papers of `corpus/silver/split_v7_346.csv`.
Same options as `silver_v6__sentence_rules_haiku__2026-10`, which it replaces as the paper's
sentence-rules baseline; only the labels and the split differ. 1,606 model calls, $1.86.

Node F1 on the 68 test papers: 0.728 [0.694, 0.752] (v6 rule set: 0.722). The rules add no edges.
Files: `unit_rules.json` (the rules), `distilled_rules.py` (the importer the parser loads), `recipe.json`.
