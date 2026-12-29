"""Download the arXiv source of each theorem paper; keep its text (tex/bbl/bib) as src/<id>.txt."""
import gzip, io, json, sys, tarfile, time, urllib.request
H=[json.loads(l) for l in open(sys.argv[1])]
ids=sorted({r['theorem_paper'] for r in H}); import os
for n,i in enumerate(ids):
    dst='src/'+i.replace('/','_')+'.txt'
    if os.path.exists(dst): continue
    raw=None
    for t in range(3):
        try: raw=urllib.request.urlopen(urllib.request.Request('https://arxiv.org/e-print/'+i,headers={'User-Agent':'research-script/1.0'}),timeout=90).read(); break
        except Exception as e: err=e; time.sleep(8)
    if raw is None: print('FAIL',i,err,flush=True); continue
    out=[]
    try:
        tf=tarfile.open(fileobj=io.BytesIO(raw),mode='r:*')
        for m in tf:
            if m.isfile() and m.name.lower().endswith(('.tex','.bbl','.bib','.txt','.ltx')):
                out.append(f"%%%% FILE {m.name}\n"+tf.extractfile(m).read().decode('utf-8','replace'))
    except Exception:
        try: out.append(gzip.decompress(raw).decode('utf-8','replace'))
        except Exception: out.append(raw.decode('utf-8','replace') if raw[:4]!=b'%PDF' else 'PDF-ONLY')
    open(dst,'w').write('\n'.join(out)); time.sleep(3)
    if n%25==0: print(n,len(ids),flush=True)
print('DONE',len(os.listdir('src')))
