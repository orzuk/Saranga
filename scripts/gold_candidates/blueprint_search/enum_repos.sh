#!/bin/bash
cd "${BLUEPRINT_SURVEY_DIR:-/tmp/claude-1000/blueprint_survey}"; : > enum_repos.txt; : > enum_repos.log
q1() { for try in 1 2 3 4 5 6; do res=$(gh api -X GET search/repositories -f q="$1" -f per_page=100 -f page=$2 2>&1); echo "$res" | jq -e '.items' >/dev/null 2>&1 && { echo "$res"; return; }; sleep 30; done; }
for base in 'blueprint language:Lean' 'blueprint in:readme language:Lean' 'blueprint lean in:name' 'leanblueprint in:readme' 'blueprint lean in:description' 'formalization blueprint in:readme' 'dep_graph_document in:readme' 'topic:lean-blueprint' 'blueprint in:readme language:TeX lean' 'leanblueprint'; do
 for cr in '<2024-01-01' '2024-01-01..2024-12-31' '2025-01-01..2025-06-30' '2025-07-01..2025-12-31' '2026-01-01..2026-05-31' '>2026-05-31'; do
  for p in 1 2 3 4 5 6 7 8 9 10; do res=$(q1 "$base created:$cr" $p)
   n=$(echo "$res" | jq -r '.items|length' 2>/dev/null); echo "$res" | jq -r '.items[].full_name' 2>/dev/null >> enum_repos.txt
   echo "[$base $cr] p$p n=$n tot=$(echo "$res"|jq -r .total_count 2>/dev/null)" >> enum_repos.log
   [ "${n:-0}" -lt 100 ] && break; sleep 3; done; sleep 3; done; done
# forks of leanblueprint and LeanProject template
for r in PatrickMassot/leanblueprint leanprover-community/LeanProject; do for p in 1 2 3 4 5; do gh api "repos/$r/forks?per_page=100&page=$p" --jq '.[].full_name' >> enum_repos.txt 2>/dev/null; done; done
echo DONE >> enum_repos.log
