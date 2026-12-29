"""Sample 100 grounding edges from the HF all_v7g bundles: bundle ~ size, paper ~ size, one random edge."""
import json, lzma, random, urllib.request, time, sys
random.seed(20261112)
API="https://huggingface.co/api/datasets/saranga-project/saranga/tree/main/all_v7g?recursive=true&limit=1000"
BASE="https://huggingface.co/datasets/saranga-project/saranga/resolve/main/"
def get(url,h=None):
    for i in range(6):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers=h or {}),timeout=120); return r.read(),r.headers
        except Exception as e:
            err=e; time.sleep(5*(i+1))
    raise err
files=[]; url=API
while url:
    raw,hd=get(url); files+= [f for f in json.loads(raw) if f['path'].endswith('.json.xz') and '_portal' not in f['path']]
    link=hd.get('Link') or ''; url=link[link.find('<')+1:link.find('>')] if 'rel="next"' in link else None
    print(len(files),flush=True)
json.dump([(f['path'],f['size']) for f in files],open('bundles.json','w'))
out=[]; tries=0
while len(out)<110 and tries<400:
    tries+=1
    f=random.choices(files,weights=[x['size'] for x in files])[0]
    try:
        idx=json.loads(get(BASE+f['path'][:-8]+'.idx.json')[0])
        stems=list(idx); st=random.choices(stems,weights=[idx[s][1] for s in stems])[0]; off,n=idx[st][:2]
        blob=get(BASE+f['path'],{'Range':f'bytes={off}-{off+n-1}'})[0]
        d=json.loads(lzma.decompress(blob))
    except Exception as e:
        print('ERR',f['path'],e,flush=True); continue
    ed=[e for e in d['edges'] if e.get('type')=='grounded_to' or e.get('edge_type')=='grounded_to']
    if not ed: print('noedge',st,flush=True); continue
    e=random.choice(ed); nodes={x['id']:x for x in d['nodes']}
    out.append({'paper':st,'bundle':f['path'],'edge':e,'node':nodes.get(e.get('source')),'meta':{k:d['metadata'].get(k) for k in('title','categories','primary_category')},'n_ground':len(ed)})
    json.dump(out,open('sample.json','w')); print(len(out),st,flush=True)
