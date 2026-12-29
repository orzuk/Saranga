#!/bin/bash -l
#
# Full-arXiv lexical T-OPEN sweep as four chained SLURM stages (CPU only, no model, no API):
#   extract (array over months) -> df -> rank (array over theorem groups) -> merge + stats
# See sweep_full.py. Nothing here calls an LLM; the output is sweep_open's CSV, for triage_open.py.
#
#   export RUN=<cluster data root of src/config.py>/discovery/open_full   # code/, cats.tsv.gz, logs/
#   export ROOT=<arXiv corpus folder, cluster_arxiv_corpus_legacy in src/config.py>/parsed_all_v7
#   export VENV=<python venv>   # optional; empty = the current environment
#   export NAME=full            # outputs under $RUN/$NAME
#   PMOD=100 bash sweep_full_cluster.sh     # score 1% of the problems against all theorems (a preview)
#   bash sweep_full_cluster.sh              # everything
#
RUN="${RUN:?set RUN}"; ROOT="${ROOT:?set ROOT}"; NAME="${NAME:-full}"
NEX="${NEX:-32}"          # extract array tasks
NRANK="${NRANK:-64}"      # rank array tasks
PMOD="${PMOD:-1}"         # score problems with crc32(key) % PMOD == 0 (1 = all)
GROUP="${GROUP:-400000}"  # theorems per rank group (one index in memory)
VENV="${VENV:-}"
S="$RUN/code/discovery_suite/open_problems/sweep_full.py"
O="$RUN/$NAME"; mkdir -p "$O" "$RUN/logs"
PRE="set -x"; [ -n "$VENV" ] && PRE="source $VENV/bin/activate; set -x"
sub() { sbatch --parsable --output="$RUN/logs/${NAME}_%x_%A_%a.log" "$@"; }

j1=$(sub --job-name=of_extract --array=0-$((NEX-1)) --cpus-per-task=8 --mem=16G --time=8:00:00 --wrap \
  "$PRE; python3 $S extract --root $ROOT --store $O/store --cats $RUN/cats.tsv.gz --task \$SLURM_ARRAY_TASK_ID --ntasks $NEX --workers 8")
j2=$(sub --job-name=of_df --dependency=afterok:$j1 --cpus-per-task=1 --mem=16G --time=4:00:00 --wrap \
  "$PRE; python3 $S df --store $O/store --every 20; python3 $S rank --store $O/store --out $O/rank --group-size $GROUP --list | tail -3")
j3=$(sub --job-name=of_rank --dependency=afterok:$j2 --array=0-$((NRANK-1)) --cpus-per-task=16 --mem=48G --time=2-00:00:00 --wrap \
  "$PRE; python3 $S rank --store $O/store --out $O/rank --group-size $GROUP --task \$SLURM_ARRAY_TASK_ID --ntasks $NRANK --workers 16 --problem-mod $PMOD")
j4=$(sub --job-name=of_merge --dependency=afterok:$j3 --cpus-per-task=1 --mem=96G --time=8:00:00 --wrap \
  "$PRE; python3 $S merge --rank $O/rank --out $O/sweep_$NAME.csv; python3 $S stats --store $O/store --sweep $O/sweep_$NAME.csv | tee $O/stats.txt")
echo "extract $j1 -> df $j2 -> rank $j3 -> merge $j4   (outputs: $O)"
