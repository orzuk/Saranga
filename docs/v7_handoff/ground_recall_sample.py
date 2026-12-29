"""Sample 100 nodes for grounding recall from the HF all_v7g bundles: bundle ~ size, paper ~ size (as the
precision sample of ground_prec/sample.py), then one random Level-1 node that has prose (not an equation,
at least 15 words). The node is drawn whether or not it has grounding edges; all its edges are kept."""
import json, lzma, random, re, urllib.request, time
random.seed(20261225)
BASE="https://huggingface.co/datasets/saranga-project/saranga/resolve/main/"
def get(url,h=None):
    for i in range(6):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers=h or {}),timeout=120); return r.read()
        except Exception as e:
            err=e; time.sleep(5*(i+1))
    raise err
files=json.load(open('../ground_prec/bundles.json'))
out=[]; tries=0
while len(out)<100 and tries<400:
    tries+=1
    path,size=random.choices(files,weights=[x[1] for x in files])[0]
    try:
        idx=json.loads(get(BASE+path[:-8]+'.idx.json'))
        stems=list(idx); st=random.choices(stems,weights=[idx[s][1] for s in stems])[0]; off,n=idx[st][:2]
        d=json.loads(lzma.decompress(get(BASE+path,{'Range':f'bytes={off}-{off+n-1}'})))
    except Exception as e:
        print('ERR',path,e,flush=True); continue
    cand=[x for x in d['nodes'] if x['type'] not in ('equation','proof_step','algorithm_step')
          and len(re.findall(r"[A-Za-z]{2,}", re.sub(r"\$[^$]*\$", " ", x.get('raw_latex') or x.get('statement') or '')))>=15]
    if not cand: print('nonode',st,flush=True); continue
    nd=random.choice(cand)
    ed=[e for e in d['edges'] if e.get('type')=='grounded_to' and e.get('source')==nd['id']]
    out.append({'paper':st,'bundle':path,'node':nd,'edges':ed,'n_ground_paper':sum(e.get('type')=='grounded_to' for e in d['edges']),
                'meta':{k:d['metadata'].get(k) for k in('title','categories','primary_category')}})
    json.dump(out,open('sample.json','w')); print(len(out),st,nd['type'],len(ed),flush=True)
