"""Join the judge verdicts to the full pair texts; write the hit lists and the statistics."""
import collections, csv, glob, json, os, sys
W=os.path.dirname(os.path.abspath(__file__)); OUT=sys.argv[1] if len(sys.argv)>1 else W+'/out'; os.makedirs(OUT,exist_ok=True)
P={}
for l in open(W+'/pairs_full.jsonl'):
    o=json.loads(l); P[o['pair']]=o
V={}; bad=[]
for f in sorted(glob.glob(W+'/verdicts/batch_*.tsv')):
    for l in open(f):
        p=[x.strip() for x in l.rstrip('\n').split('\t')]
        if len(p)<5 or not p[0].isdigit() or int(p[0]) not in P: bad.append((os.path.basename(f),l[:80])); continue
        V[int(p[0])]=dict(relationship=p[1].upper(),verdict=p[2].upper(),confidence=p[3],note=' '.join(p[4:]))
ROLL={'DIRECT':'YES','GENERALIZES':'YES','SPECIAL_HARD':'YES','COUNTER':'YES','SPECIAL_CORNER':'PARTIAL','CONDITIONAL':'NO','RESTATES':'NO','UNRELATED':'NO'}
rows=[]
for k,o in sorted(P.items()):
    v=V.get(k)
    if not v: continue
    v['verdict']=ROLL.get(v['relationship'],v['verdict']); rows.append({**o,**v})
C=collections.Counter
CITE={}
if len(sys.argv)>2 and os.path.exists(sys.argv[2]): CITE=json.load(open(sys.argv[2]))
DEEP={}
if len(sys.argv)>3 and os.path.exists(sys.argv[3]): DEEP=json.load(open(sys.argv[3]))
CK=['cite_status','cite_evidence','shared_authors','bib_source','problem_title','problem_authors','theorem_title','theorem_authors']
for r in rows:
    for k in CK: r[k]=CITE.get(str(r['pair']),{}).get(k,'')
    for k in ('close_read','close_read_note'): r[k]=DEEP.get(str(r['pair']),{}).get(k,'')
    if r['verdict']=='YES' and CITE and not r['close_read']: r['close_read']='SELF_RESOLUTION' if 'shared_author' in r['cite_status'] else 'ACKNOWLEDGED' if r['cite_status']=='cites' else ''
def arx(i):
    i=i.split('/')[-1]; return (int(i[:2])+(1900 if int(i[:2])>90 else 2000))*100+int(i[2:4])
for r in rows:
    r['theorem_predates']=int(arx(r['theorem_paper'])<arx(r['problem_paper'])); r['gap_months']=(arx(r['theorem_paper'])//100-arx(r['problem_paper'])//100)*12+arx(r['theorem_paper'])%100-arx(r['problem_paper'])%100
cols=['pair','verdict','relationship','confidence','cite_status','cite_evidence','close_read','close_read_note','note','match','bm25','cross_category','theorem_predates','gap_months','problem_paper','problem_node','problem_type','problem_cat','problem_year','theorem_paper','theorem_node','theorem_type','theorem_cat','theorem_year','problem_title','problem_authors','theorem_title','theorem_authors','bib_source']
with open(OUT+'/all_verdicts.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
order={'DIRECT':0,'GENERALIZES':1,'SPECIAL_HARD':2,'COUNTER':3}
dorder={'CANDIDATE_UNRECORDED':0,'TRIVIAL_COROLLARY':1,'KNOWN_CONJECTURE':2,'NOT_A_RESOLUTION':3,'ACKNOWLEDGED':4,'SELF_RESOLUTION':5,'':6}
corder={'not_found':0,'no_text':1,'author_mentioned':2,'cites':3,'shared_author':4,'cites+shared_author':5,'':6}
def dump(name,sel,title):
    sel=sorted(sel,key=lambda r:(dorder.get(r['close_read'],6),corder.get(r['cite_status'],6),order.get(r['relationship'],9),-int(r['confidence']) if r['confidence'].isdigit() else 0,-r['bm25']))
    with open(OUT+f'/{name}.jsonl','w') as f:
        for r in sel: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    with open(OUT+f'/{name}.md','w') as f:
        f.write(f"# {title}\n\n{len(sel)} pairs. Judge: Sonnet, statements + start of proof only. Labels are the judge's, not verified.\n\n")
        for i,r in enumerate(sel,1):
            pr=r['proof'] or '(no proof text)'
            if len(pr)>6000: pr=pr[:6000]+'\n… [proof truncated; full text in the .jsonl]'
            f.write(f"## {i}. {r['relationship']} (confidence {r['confidence']}) — pair {r['pair']}\n\n"
                    f"- **Problem:** arXiv:{r['problem_paper']} ({r['problem_year']}, {r['problem_cat']}), {r['problem_type']} `{r['problem_node']}` — https://arxiv.org/abs/{r['problem_paper']}\n"
                    f"- **Theorem:** arXiv:{r['theorem_paper']} ({r['theorem_year']}, {r['theorem_cat']}), {r['theorem_type']} `{r['theorem_node']}` — https://arxiv.org/abs/{r['theorem_paper']}\n"
                    f"- **Classification:** {r['close_read'] or 'not classified'}{' — '+r['close_read_note'] if r['close_read_note'] else ''}\n- **Citation check:** {r['cite_status'] or 'not run'}{' — '+r['cite_evidence'] if r['cite_evidence'] else ''}\n- **Problem paper:** {r['problem_authors']}, *{r['problem_title']}*\n- **Theorem paper:** {r['theorem_authors']}, *{r['theorem_title']}*\n- **Judge note:** {r['note']}\n- match {r['match']:.2f}, BM25 {r['bm25']:.1f}, gap {r['gap_months']} months"
                    f"{', cross-category' if r['cross_category'] else ''}{', THEOREM PAPER IS OLDER' if r['theorem_predates'] else ''}\n\n"
                    f"**Problem statement**\n\n```latex\n{r['problem']}\n```\n\n**Theorem statement**\n\n```latex\n{r['theorem']}\n```\n\n**Proof**\n\n```latex\n{pr}\n```\n\n---\n\n")
    return sel
yes=dump('hits_yes',[r for r in rows if r['verdict']=='YES'],'Open problem → theorem pairs judged as resolutions (YES)')
par=dump('hits_partial',[r for r in rows if r['verdict']=='PARTIAL'],'Open problem → theorem pairs judged as partial progress')
def tab(key,label,rs=rows,order=None):
    g=collections.defaultdict(C)
    for r in rs: g[key(r)][r['verdict']]+=1
    s=f"\n### By {label}\n\n| {label} | pairs | YES | PARTIAL | NO | YES % |\n|---|---|---|---|---|---|\n"
    for k in (order or sorted(g,key=lambda k:-sum(g[k].values()))):
        if k not in g: continue
        n=sum(g[k].values()); s+=f"| {k} | {n} | {g[k]['YES']} | {g[k]['PARTIAL']} | {g[k]['NO']} | {100*g[k]['YES']/n:.0f}% |\n"
    return s
n=len(rows); v=C(r['verdict'] for r in rows)
def gapb(r):
    g=r['gap_months']; return 'theorem older' if g<0 else '0-6 months' if g<=6 else '7-24 months' if g<=24 else '2-5 years' if g<=60 else '5+ years'
def catb(r): return r['problem_cat'] if r['problem_cat'].startswith('math_') else r['problem_cat'].split('_')[0]
S=f"# Judge run: match ≥ 0.9, problem ≥ 20 words, theorem with proof, same year or later\n\n"
S+=f"- Pairs selected: {len(P)}; judged: {n}; unparsable verdict lines: {len(bad)}\n- **YES {v['YES']} ({100*v['YES']/n:.1f}%)**, PARTIAL {v['PARTIAL']} ({100*v['PARTIAL']/n:.1f}%), NO {v['NO']} ({100*v['NO']/n:.1f}%)\n"
S+=f"- Distinct problems: {len({(r['problem_paper'],r['problem_node']) for r in rows})} judged; {len({(r['problem_paper'],r['problem_node']) for r in yes})} with a YES; {len({(r['problem_paper'],r['problem_node']) for r in par}-{(r['problem_paper'],r['problem_node']) for r in yes})} more with only a PARTIAL\n"
S+=f"- Distinct problem papers with a YES: {len({r['problem_paper'] for r in yes})}; distinct theorem papers: {len({r['theorem_paper'] for r in yes})}\n"
S+=f"- YES where the theorem paper is older than the problem paper (suspect): {sum(r['theorem_predates'] for r in yes)}\n- YES that are cross-category: {sum(r['cross_category'] for r in yes)}\n"
cs=C(r['cite_status'] for r in yes)
if CITE: S+='- **Classification of the YES pairs:** '+', '.join(f'{k} {v}' for k,v in C(r['close_read'] for r in yes).most_common())+'\n'
if CITE: S+='- **Citation check on the YES pairs:** '+', '.join(f'{k} {v}' for k,v in cs.most_common())+'\n'
S+=f"- YES by confidence: {dict(sorted(C(r['confidence'] for r in yes).items(),reverse=True))}\n"
rc=C(r['relationship'] for r in rows); S+="\n### By relationship\n\n| relationship | pairs |\n|---|---|\n"+''.join(f"| {k} | {c} |\n" for k,c in rc.most_common())
S+=tab(lambda r:'1.00' if r['match']>=0.99995 else '0.95-1.00' if r['match']>=0.95 else '0.90-0.95' if r['match']>=0.9 else '0.85-0.90' if r['match']>=0.85 else '0.80-0.85','match',order=['1.00','0.95-1.00','0.90-0.95','0.85-0.90','0.80-0.85'])
S+=tab(lambda r:'<25' if r['bm25']<25 else '25-50' if r['bm25']<50 else '50-100' if r['bm25']<100 else '100+','BM25 score',order=['<25','25-50','50-100','100+'])
S+=tab(gapb,'time gap',order=['theorem older','0-6 months','7-24 months','2-5 years','5+ years'])
S+=tab(lambda r:'cross-category' if r['cross_category'] else 'same category','category relation')
S+=tab(lambda r:r['problem_type'],'problem type'); S+=tab(lambda r:r['theorem_type'],'theorem type'); S+=tab(catb,'problem category')
open(OUT+'/STATS.md','w').write(S); print(S[:1500]); print('bad',bad[:5]); print('missing pairs',sorted(set(P)-set(V))[:20])
