#!/bin/bash
#SBATCH --job-name=diag_scan
#SBATCH --partition=glacier
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --array=1-420%400
#SBATCH --output=logs/scan_%A_%a.out
#SBATCH --error=logs/scan_%A_%a.err
# Submit from the survey folder (it holds months.txt, scan_diagrams.py and logs/), with ARXIV_DATA_DIR set:
#   cd "$DIAGRAM_SURVEY_DIR" && ARXIV_DATA_DIR=<arXiv corpus folder> [VENV=<python venv>] sbatch scan_array_v2.sbatch
# The folders are the cluster entries of src/config.py (see _paths.py); none is written here.
W="${DIAGRAM_SURVEY_DIR:-${SLURM_SUBMIT_DIR:-$PWD}}"
D="${ARXIV_DATA_DIR:?set ARXIV_DATA_DIR to the arXiv corpus folder}/all_arxiv_papers"
VENV="${VENV:-}"
[ -n "$VENV" ] && source "$VENV/bin/activate"
M=$(sed -n "${SLURM_ARRAY_TASK_ID}p" $W/months.txt)
python $W/scan_diagrams.py $D/$M $W/out_v2 --procs 8
