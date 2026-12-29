#!/bin/bash
# paginated code search with rate-limit handling; appends repo names to enum_code.txt
out=enum_code.txt
run() { q="$1"
  for p in 1 2 3 4 5 6 7 8 9 10; do
    for try in 1 2 3 4 5; do
      res=$(gh api -X GET search/code -f q="$q" -f per_page=100 -f page=$p 2>&1)
      if echo "$res" | grep -qiE 'rate limit|secondary|abuse|403'; then sleep 65; continue; fi
      break; done
    n=$(echo "$res" | jq -r '.items|length' 2>/dev/null); tot=$(echo "$res" | jq -r '.total_count' 2>/dev/null)
    echo "$res" | jq -r '.items[].repository.full_name' 2>/dev/null >> $out
    echo "q=[$q] p=$p n=$n total=$tot" >&2
    [ "${n:-0}" -lt 100 ] && break; sleep 7; done; sleep 7; }
for base in 'leanok extension:tex' 'uses leanok extension:tex' 'lean leanok extension:tex' 'mathlibok extension:tex' 'notready extension:tex' 'usepackage blueprint extension:tex' 'uses label lemma extension:tex path:blueprint' 'leanblueprint filename:plastex.cfg' 'plugins leanblueprint' 'filename:content.tex path:blueprint/src' 'filename:web.tex path:blueprint' 'leanok extension:md' 'leanok extension:lean'; do
  for sz in '<2000' '2000..8000' '8000..30000' '>30000'; do run "$base size:$sz"; done; done
