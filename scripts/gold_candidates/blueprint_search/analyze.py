#!/usr/bin/env python3
"""Measure leanblueprint projects. usage: analyze.py repos.txt out.jsonl"""
import sys, os, re, json, subprocess, urllib.request, urllib.parse, concurrent.futures as cf, time
TOKEN = subprocess.run(['gh','auth','token'],capture_output=True,text=True).stdout.strip()
SURVEY=os.environ.get('BLUEPRINT_SURVEY_DIR','/tmp/claude-1000/blueprint_survey')   # working folder of the survey
BASE=SURVEY+'/repos'
ENVS=['theorem','lemma','proposition','corollary','definition','claim','conjecture','remark','example','notation','axiom','hypothesis','assumption','question']
def get(url, api=False, method='GET', timeout=30):
    for a in range(4):
        try:
            req=urllib.request.Request(url, method=method)
            if api: req.add_header('Authorization','token '+TOKEN); req.add_header('Accept','application/vnd.github+json')
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403,429) and api: time.sleep(60); continue
            return e.code, b''
        except Exception: time.sleep(3)
    return 0, b''
ARX=re.compile(r'(?:arxiv\.org/(?:abs|pdf)/|arXiv[:\s]*)(\d{4}\.\d{4,5})', re.I)
BEGIN=re.compile(r'\\begin\{(%s)\*?\}' % '|'.join(ENVS+['proof']))
def parse(tex):
    tex=re.sub(r'(?<!\\)%.*','',tex)
    out={'env_counts':{},'statements':0,'stmt_with_uses':0,'stmt_with_uses_incl_proof':0,'proofs':0,'proofs_with_uses':0,
         'labels':len(re.findall(r'\\label\{',tex)),'uses_cmds':len(re.findall(r'\\uses\{',tex)),
         'lean':len(re.findall(r'\\lean\{',tex)),'leanok':len(re.findall(r'\\leanok',tex)),'mathlibok':len(re.findall(r'\\mathlibok',tex))}
    items=[]
    for m in re.finditer(r'\\uses\{([^}]*)\}',tex): items+= [x.strip() for x in m.group(1).split(',') if x.strip()]
    out['uses_edges']=len(items); out['uses_distinct_targets']=len(set(items))
    labels=set(re.findall(r'\\label\{([^}]*)\}',tex)); out['uses_targets_resolved']=sum(1 for x in set(items) if x in labels)
    # walk environments
    pos=0; last_stmt=None
    for m in BEGIN.finditer(tex):
        env=m.group(1); end=tex.find('\\end{%s'%env, m.end())
        body=tex[m.end(): end if end>0 else m.end()+3000]
        hasu='\\uses{' in body
        if env=='proof':
            out['proofs']+=1
            if hasu: out['proofs_with_uses']+=1
            if hasu and last_stmt is not None and not last_stmt['u']: last_stmt['u']=True; out['stmt_with_uses_incl_proof']+=1
        else:
            out['env_counts'][env]=out['env_counts'].get(env,0)+1
            if env in ('remark','example','notation'): last_stmt=None; continue
            out['statements']+=1
            last_stmt={'u':hasu}
            if hasu: out['stmt_with_uses']+=1; out['stmt_with_uses_incl_proof']+=1
    return out
def analyze(r):
    d=os.path.join(BASE,r.replace('/','__')); os.makedirs(d,exist_ok=True)
    import shutil, tempfile
    g=tempfile.mkdtemp(dir=SURVEY+'/gitcache')
    cp=subprocess.run(['git','clone','-q','--depth','1','--filter=blob:none','--no-checkout','https://github.com/'+r,g],capture_output=True,text=True,timeout=300,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
    if cp.returncode!=0:
        shutil.rmtree(g,ignore_errors=True); return {'repo':r,'error':'clone:'+cp.stderr.strip()[:80]}
    br=subprocess.run(['git','-C',g,'rev-parse','--abbrev-ref','HEAD'],capture_output=True,text=True).stdout.strip()
    tree=subprocess.run(['git','-C',g,'ls-tree','-r','--name-only','HEAD'],capture_output=True,text=True).stdout.splitlines()
    shutil.rmtree(g,ignore_errors=True)
    full=r
    rec={'repo':full,'url':'https://github.com/'+full,'stars':None,'description':None,'homepage':None,'fork':None,'pushed_at':None,'created_at':None,'language':None,'topics':[],'branch':br,'meta_pending':True}
    m={}
    tex=[p for p in tree if p.lower().endswith('.tex') and not re.search(r'(^|/)(\.claude|\.lake|worktrees|node_modules|_build|\.git|lake-packages|vendor|backup|old|archive)/', p, re.I)]
    bp=[p for p in tex if 'blueprint' in p.lower() and not re.search(r'(^|/)(print|web|macros?/.*|preamble.*|.*macros?)\.tex$',p.lower()) and '/macros/' not in p.lower()]
    rec['blueprint_layout']=bool(bp); files=bp or [p for p in tex if not re.search(r'(print|web)\.tex$',p)]
    rec['n_tex_files']=len(files)
    if files: rec['blueprint_dir']=os.path.commonpath(files) if len(files)>1 else os.path.dirname(files[0])
    else: rec['blueprint_dir']=None
    rec['blueprint_src_url']=f"https://github.com/{full}/tree/{br}/{rec['blueprint_dir']}" if rec['blueprint_dir'] else (f"https://github.com/{full}/blob/{br}/{files[0]}" if files else None)
    cache=os.path.join(d,'all.tex')
    alltex=''
    # prefer likely blueprint files first; give up early if nothing blueprint-like appears
    files=sorted(files,key=lambda p:(0 if re.search(r'blueprint/src/(content|chapter|sections?)',p) else 1 if 'blueprint' in p.lower() else 2, p))
    seen_bp=False
    for i,p in enumerate(files[:300]):
        if i>=12 and not seen_bp: rec['truncated_no_bp']=True; break
        st,b=get(f'https://raw.githubusercontent.com/{full}/{br}/'+urllib.parse.quote(p))
        if st==200:
            t=b.decode('utf8','replace'); alltex+='\n%%FILE '+p+'\n'+t+'\n'
            if re.search(r'\\(uses|leanok|lean|mathlibok)\{|\\leanok|\\input\{|\\include\{',t): seen_bp=True
    open(cache,'w').write(alltex)
    rec['tex_kb']=len(alltex)//1024
    rec.update(parse(alltex))
    rec['has_lean_web_tex']=any(re.search(r'blueprint/src/web\.tex$',p) for p in tree)
    st,b=get(f'https://raw.githubusercontent.com/{full}/{br}/README.md'); readme=b.decode('utf8','replace') if st==200 else ''
    open(os.path.join(d,'README.md'),'w').write(readme)
    from collections import Counter
    c=Counter(ARX.findall(readme+'\n'+alltex)); rec['arxiv_ids_found']=[f'{k}({v})' for k,v in c.most_common(5)]
    rec['arxiv_in_readme']=list(dict.fromkeys(ARX.findall(readme)))[:5]
    # dep graph page
    owner,name=full.split('/'); cands=[f'https://{owner.lower()}.github.io/{name}/blueprint/dep_graph_document.html']
    hp=''
    if hp.startswith('http'):
        cands += [hp+'/dep_graph_document.html', hp+'/blueprint/dep_graph_document.html']
    rec['dep_graph_url']=None
    for u in cands:
        st,_=get(u, timeout=15)
        if st==200: rec['dep_graph_url']=u; break
    return rec
if __name__=='__main__':
    repos=[l.strip() for l in open(sys.argv[1]) if l.strip()]
    done=set()
    if os.path.exists(sys.argv[2]):
        for l in open(sys.argv[2]):
            try: done.add(json.loads(l)['_in'])
            except: pass
    todo=[r for r in repos if r not in done]
    with cf.ThreadPoolExecutor(12) as ex, open(sys.argv[2],'a') as f:
        for r,res in zip(todo, ex.map(lambda r:(analyze(r)), todo)):
            res['_in']=r; f.write(json.dumps(res)+'\n'); f.flush()
