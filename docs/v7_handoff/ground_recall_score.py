"""Grounding recall: the linker's edges on the 100 sampled nodes against the judges' concept lists."""
import json, re, random, collections
S=json.load(open('sample.json'))
J={}
for b in range(1,5):
    for r in json.load(open(f'judge_{b}.json')): J[int(r['node'])]=r['notions']
C={c['id']:c for c in json.load(open('/mnt/c/Datasets/Saranga_data/foundation/books_v7b/concepts.json'))['concepts']}
assert len(J)==100, len(J)
rows=[]; bad=0
for i,s in enumerate(S,1):
    link={e['target'] for e in s['edges']}
    gold=collections.OrderedDict()
    for n in J[i]:
        cid=n.get('concept_id')
        if cid and cid not in C: bad+=1; cid=None
        if cid: gold[cid]=min(gold.get(cid,True), bool(n.get('basic')))
    rows.append({'i':i,'math':s['bundle'].split('/')[1].startswith(('math','stat')),'link':link,'gold':gold,
                 'no_concept':[n for n in J[i] if not n.get('concept_id')], 'notions':J[i]})
print('concept ids not in the index:',bad)
def rec(R, nonbasic=False):
    g=sum(len([c for c,b in r['gold'].items() if not (nonbasic and b)]) for r in R)
    h=sum(len([c for c,b in r['gold'].items() if not (nonbasic and b) and c in r['link']]) for r in R)
    return h,g
def ci(R,nb):
    rnd=random.Random(0); xs=[]
    for _ in range(2000):
        B=[R[rnd.randrange(len(R))] for _ in R]; h,g=rec(B,nb); xs.append(h/g if g else 0)
    xs.sort(); return xs[50],xs[1949]
for name,R in (('all 100 nodes',rows),('math+stat',[r for r in rows if r['math']]),('other fields',[r for r in rows if not r['math']])):
    for nb in (False,True):
        h,g=rec(R,nb); lo,hi=ci(R,nb)
        print(f"{name:14s} {'non-basic notions' if nb else 'all notions      '}: nodes {len(R)}, gold concepts {g}, found by the linker {h}, recall {h/g:.3f} [{lo:.2f}, {hi:.2f}]")
tot=sum(len(r['notions']) for r in rows); noc=sum(len(r['no_concept']) for r in rows)
print(f"notions listed {tot}; with a concept in the index {tot-noc} ({(tot-noc)/tot:.0%}); no concept for this sense {noc}")
L=sum(len(r['link']) for r in rows); LG=sum(len(r['link']&set(r['gold'])) for r in rows)
print(f"linker edges on these nodes {L}; also in the judges' lists {LG}; not listed by the judges {L-LG}")
# why misses: does the concept's term (or name/alias) occur literally in the node's cleaned text?
def norm(t): return re.sub(r"[^a-z0-9 ]"," ",(t or "").lower())
miss=collections.Counter(); ex=collections.defaultdict(list)
for r in rows:
    s=S[r['i']-1]['node']; text=" "+re.sub(r"\s+"," ",norm(s.get('statement') or s.get('raw_latex')))+" "
    for c,b in r['gold'].items():
        if c in r['link']: continue
        cc=C[c]; terms=[cc['term'],cc['name']]+list(cc.get('aliases') or [])+[m.get('term') for m in cc['members']]
        terms={re.sub(r"\s+"," ",norm(t)).strip() for t in terms if t}; terms={t for t in terms if t}
        lit=[t for t in terms if f" {t} " in text or f" {t}s " in text]
        k=('basic vocabulary' if b else ('literal one-word term in the text' if lit and all(' ' not in t for t in lit) else 'literal multi-word term in the text' if lit else 'term not in the text as the sources write it'))
        miss[k]+=1; ex[k].append((r['i'],cc['name']))
print('missed gold concepts by kind:',dict(miss))
for k,v in ex.items(): print(' ',k,':',v[:8])
print('linker edges the judges did not list:',[(r['i'],C[c]['name']) for r in rows for c in r['link']-set(r['gold'])][:25])
json.dump([{**r,'link':sorted(r['link'])} for r in rows],open('recall_rows.json','w'))
