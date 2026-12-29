#!/bin/bash
# BM25 problem -> theorem sweep over the full-arXiv node store, on the HUJI cluster (CPU only, no model).
#   bash sweep_bm25_cluster.sh [LAM] [NAME]      LAM = weight of definition words (0 = statements only)
# Needs: full/store_v3 (sweep_full.py extract), full/store_v3/bm25_own.json.gz and full/bycat_own
# (sweep_bm25.py stats / partition; prep_bm25.sbatch). Chains: rank (array over classes) -> merge -> check.
set -euo pipefail
LAM="${1:-0.3}"
NAME="${2:-bm25_own_lam$LAM}"
NT="${NT:-16}"
RUN="${RUN:?set RUN to the run folder (code/, full/store_v3, bench/, logs/), under the cluster data root of src/config.py: <data root>/discovery/open_full}"
VENV="${VENV:-}"          # a python venv to activate in each job; empty = the current environment
S=$RUN/code/discovery_suite/open_problems/sweep_bm25.py
O=$RUN/full/$NAME
PRE=":"; [ -n "$VENV" ] && PRE="source $VENV/bin/activate"
mkdir -p "$O" "$RUN/logs"
sub() { sbatch --parsable --output="$RUN/logs/${NAME}_%x_%A_%a.log" "$@"; }
j1=$(sub --job-name=bm25_rank --array=0-$((NT-1)) --cpus-per-task=16 --mem=64G --time=6:00:00 --wrap \
  "bash -c '$PRE; python3 $S rank --store $RUN/full/store_v3 --bycat $RUN/full/bycat_own --out $O/rank --lam $LAM --task \$SLURM_ARRAY_TASK_ID --ntasks $NT --workers 16'")
j2=$(sub --job-name=bm25_merge --dependency=afterok:$j1 --cpus-per-task=4 --mem=32G --time=3:00:00 --wrap \
  "bash -c '$PRE; python3 $S merge --rank $O/rank --out $O --buckets 64; python3 $S check --gold $RUN/bench/gold.json --pairs $O --verbose > $O/check.txt; cat $O/merge.json; head -4 $O/check.txt'")
echo "rank $j1 -> merge+check $j2   (output: $O)"
