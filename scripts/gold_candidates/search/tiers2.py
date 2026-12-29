import json,collections,random,re,sys
L=[json.loads(l) for l in open('candidates.jsonl')]
best={}
for r in L:
    if r['arxiv_id'] not in best: best[r['arxiv_id']]=r
USED=re.compile(r"used (in|to|for)|depends? on|relies on|rely on|depend on")
def feats(r):
    cap=r['cap_strong']+r['figref_strong']; ctx=r['ctx_strong']
    dep=lambda L:[h for h in L if h[0] not in '~^']
    st=lambda L:[h for h in L if h[0]=='^']
    mid=lambda L:[h for h in L if h[0]=='~']
    ref=r['ref_res_nodes']+r['ref_sec_nodes']+r['thm_named_nodes']
    img=r['kind']=='image'
    strongcap=bool(dep(cap) or st(cap)); strongctx=bool(dep(ctx))
    cd=any(k in r['kind'] for k in ('tikzcd','xymatrix','xy','CD','diagram','psmatrix'))
    if not img and ref>=2 and (strongcap or strongctx): return 'Q1'
    if not img and ref>=2 and mid(cap+ctx): return 'Q2'
    if img and (dep(cap) or st(cap)):
        hs=dep(cap)+st(cap)
        return 'Q3b' if all(USED.search(h) for h in hs) else 'Q3a'
    if not img and ref>=3 and r['edges']>=2: return 'Q4cd' if cd else 'Q4'
    if not img and (strongcap or strongctx): return 'Q5'
    return 'Q6'
if __name__=='__main__':
    V={}
    for fn in ['verdicts.tsv','verdicts_sample.tsv','verdicts_sample2.tsv']:
        try:
            for l in open(fn):
                p=l.rstrip('\n').split('\t'); V[p[0]]=(p[1],fn)
        except FileNotFoundError: pass
    cnt=collections.Counter(feats(r) for r in best.values())
    for q in sorted(cnt):
        vs=collections.Counter(V[a][0] for a,r in best.items() if a in V and feats(r)==q)
        vr=collections.Counter(V[a][0] for a,r in best.items() if a in V and V[a][1]!='verdicts.tsv' and feats(r)==q)
        print(q,cnt[q],'all-verified',dict(vs),'| random',dict(vr))
    if len(sys.argv)>1:
        want={'Q1':25,'Q2':15,'Q3a':25,'Q3b':10,'Q4':25,'Q4cd':15,'Q5':15}
        random.seed(11); out=[]
        for q,n in want.items():
            pool=[r for a,r in best.items() if a not in V and feats(r)==q]
            out+=[(q,r) for r in random.sample(pool,min(n,len(pool)))]
        json.dump([[q,r['arxiv_id']] for q,r in out],open('sample2_ids.json','w'))
        c=lambda s,n: re.sub(r'\s+',' ',s or '')[:n]
        for i,(q,r) in enumerate(out):
            print(f"#{q}-{i} {r['arxiv_id']} s={r['score']} {r['primary_category']} {r['kind']} n={r['nodes']} e={r['edges']} rr={r['ref_res_nodes']} rs={r['ref_sec_nodes']} tn={r['thm_named_nodes']} | {c(r['title'],60)}")
            print("  HITS:",(r['cap_strong']+r['ctx_strong']+r['figref_strong'])[:2])
            if r['caption']: print("  CAP:",c(r['caption'],150))
            else: print("  CTX:",c(r['ctx'][max(0,len(r['ctx'])//2-400):len(r['ctx'])//2+50],230))
            if r['kind']!='image': print("  SRC:",c(r['src_snip'],200))
