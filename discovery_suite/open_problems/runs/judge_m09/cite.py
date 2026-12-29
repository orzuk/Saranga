"""Citation check for judged hits: does the theorem paper know the problem paper?
Evidence, strongest first: shared author; the problem's arXiv id in the theorem paper's bibliography (JSON) or
source; the problem's title in the bibliography or source; else the first author's surname next to the year.
Writes cite.json: pair -> {cite_status, cite_evidence, shared_authors, bib_source}."""
import json, os, re, sys, unicodedata
H=[json.loads(l) for l in open(sys.argv[1])]; M=json.load(open('meta.json')); JD=[os.environ.get('JUDGE_RUNS_DIR',os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'+d+'/papers/' for d in ('judge_m09','judge_m08','judge_m08b','lowmatch_sample')]
def pj(pid):
    for d in JD:
        if os.path.exists(d+pid.replace('/','_')+'.json'): return d+pid.replace('/','_')+'.json'
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    s=re.sub(r'\\[a-z]+\s*|[{}$~^_"\'`]',' ',s); return ' '.join(re.sub(r'[^a-z0-9]+',' ',s).split())
def surname(a): return norm(a).split()[-1] if norm(a) else ''
def title_in(title,text_norm):
    w=norm(title).split()
    if len(w)<4: return False
    t=' '.join(w)
    if t in text_norm: return True
    k=min(len(w),7)                       # a long run of the title's words (titles get cut or re-punctuated)
    return any(' '.join(w[i:i+k]) in text_norm for i in range(len(w)-k+1)) if len(w)>=6 else False
STOP=set('a an the of on in for and to with by from at some its their via'.split())
def near(a,b):
    if a==b: return True
    if abs(len(a)-len(b))>1 or min(len(a),len(b))<5: return False
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))<=1 or any(a[:i]+a[i+1]+a[i]+a[i+2:]==b for i in range(len(a)-1))
    if len(a)>len(b): a,b=b,a
    return any(b[:i]+b[i+1:]==a for i in range(len(b)))
def entry_match(src,mp):
    # one bibliography entry that names a problem author (one typo allowed) and has most of the title's content words
    tw=[w for w in norm(mp.get('title','')).split() if w not in STOP and len(w)>2]; sn=[surname(a) for a in mp.get('authors',[])]
    if len(tw)<3: return False
    for e in re.split(r'\\bibitem|@[a-zA-Z]+\{',src)[1:]:
        ws=norm(e[:1500]).split(); wset=set(ws)
        if any(any(near(s,w) for w in ws[:60]) for s in sn if len(s)>3) and sum(w in wset for w in tw)>=0.7*len(tw): return True
    return False
out={}; srcc={}
for r in H:
    pp,tp=r['problem_paper'],r['theorem_paper']; mp,mt=M.get(pp,{}),M.get(tp,{})
    bib=json.load(open(pj(tp)))['metadata'].get('bibliography') or {}
    bibtxt=' '.join((v.get('text') or '')+' '+str(v.get('arxiv') or '') for v in bib.values())
    f='src/'+tp.replace('/','_')+'.txt'
    if tp not in srcc: srcc[tp]=open(f).read() if os.path.exists(f) else ''
    src=srcc[tp]; have_src=len(src)>2000 and src!='PDF-ONLY'
    shared=sorted({surname(a) for a in mp.get('authors',[])}&{surname(a) for a in mt.get('authors',[])}-{''})
    idpat=re.escape(pp.split('/')[-1]) if '/' in pp else re.escape(pp)
    ev=[]; status='not_found'
    if shared: ev.append('shared author: '+', '.join(shared))
    for name,txt in (('bibliography',bibtxt),('source',src)):
        if txt and re.search(r'(?<![\d.])'+idpat+r'(?![\d])',txt): ev.append(f'arXiv id in {name}'); status='cites'; break
    nb,ns=norm(bibtxt),norm(src)
    if status!='cites' and mp.get('title'):
        if title_in(mp['title'],nb): ev.append('title in bibliography'); status='cites'
        elif title_in(mp['title'],ns): ev.append('title in source'); status='cites'
        elif entry_match(src,mp) or entry_match('\\bibitem '+' \\bibitem '.join((v.get('text') or '') for v in bib.values()),mp): ev.append('author + title words in one bibliography entry'); status='cites'
    if status!='cites':
        sn=[surname(a) for a in mp.get('authors',[])][:3]; yr=mp.get('published','')[:4]
        hit=[s for s in sn if len(s)>3 and re.search(r'\b'+re.escape(s)+r'\b',ns)]
        if hit: ev.append('author surname in text: '+', '.join(hit)); status='author_mentioned'
    if shared and status!='cites': status='shared_author'
    elif shared: status='cites+shared_author'
    if status=='not_found' and not have_src and not bib: status='no_text'; ev.append('no bibliography and no source')
    out[r['pair']]=dict(cite_status=status,cite_evidence='; '.join(ev),shared_authors=' '.join(shared),
        bib_source=('json+source' if bib and have_src else 'source' if have_src else 'json' if bib else 'none'),
        problem_title=mp.get('title',''),problem_authors=', '.join(mp.get('authors',[])[:4]),theorem_title=mt.get('title',''),
        theorem_authors=', '.join(mt.get('authors',[])[:4]),problem_journal=mp.get('journal',''))
json.dump(out,open(sys.argv[2] if len(sys.argv)>2 else 'cite.json','w'),ensure_ascii=False,indent=0)
import collections; print(collections.Counter(v['cite_status'] for v in out.values())); print(collections.Counter(v['bib_source'] for v in out.values()))
