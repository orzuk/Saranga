import csv, json, random, collections
from pathlib import Path
W=Path(__file__).parent; cache={}
def paper(pid):
    if pid not in cache: cache[pid]=json.load(open(W/'papers'/(pid.replace('/','_')+'.json')))
    return cache[pid]
def node(pid,nid):
    d=paper(pid); n=next((x for x in d['nodes'] if x['id']==nid),None)
    pr=None
    if n:
        src=[e['source'] for e in d['edges'] if e['type']=='proves' and e['target']==nid]
        pr=next((x for x in d['nodes'] if x['id'] in src),None)
    return n,pr
def txt(n): return ((n.get('raw_latex') or n.get('statement') or '') if n else '').strip()
rows=list(csv.DictReader(open(W/'pairs.csv'))); out=[]; miss=collections.Counter()
for i,r in enumerate(rows):
    pp,pn=r['problem_key'].split('::'); tp,tn=r['theorem_key'].split('::')
    P,_=node(pp,pn); T,PR=node(tp,tn)
    if not P: miss['problem']+=1
    if not T: miss['theorem']+=1
    if not PR: miss['proof']+=1
    out.append(dict(pair=i+1,match=float(r['match']),bm25=float(r['score']),cross_category=int(r['cross_category']),
        problem_paper=pp,problem_node=pn,problem_type=r['problem_type'],problem_cat=r['problem_cat'],problem_year=r['problem_year'],
        problem_name=(P or {}).get('name'),problem=txt(P) or r['problem_snippet'],
        theorem_paper=tp,theorem_node=tn,theorem_type=r['theorem_type'],theorem_cat=r['theorem_cat'],theorem_year=r['theorem_year'],
        theorem_name=(T or {}).get('name'),theorem=txt(T) or r['theorem_snippet'],proof=txt(PR)))
print(len(out),dict(miss))
random.seed(7); random.shuffle(out)
for i,o in enumerate(out): o['pair']=i+1
with open(W/'pairs_full.jsonl','w') as f:
    for o in out: f.write(json.dumps(o,ensure_ascii=False)+'\n')
def cut(s,n): return s if len(s)<=n else s[:n]+' …[truncated]'
B=50
for b in range(0,len(out),B):
    with open(W/'batches'/f'batch_{b//B+1:02d}.txt','w') as f:
        for o in out[b:b+B]:
            f.write(f"=== PAIR {o['pair']} ===\nPROBLEM ({o['problem_type']}, arXiv:{o['problem_paper']}, {o['problem_year']}):\n{cut(o['problem'],2500)}\n\n"
                    f"THEOREM ({o['theorem_type']}, arXiv:{o['theorem_paper']}, {o['theorem_year']}):\n{cut(o['theorem'],2500)}\n\nPROOF (start):\n{cut(o['proof'],1200) or '(not available)'}\n\n")
import os
L=[os.path.getsize(p) for p in sorted((W/'batches').glob('*.txt'))]; print(len(L),'batches; bytes min/max',min(L),max(L))
