import json, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET, sys
H=[json.loads(l) for l in open(sys.argv[1])]
ids=sorted({r['problem_paper'] for r in H}|{r['theorem_paper'] for r in H})
try: M=json.load(open('meta.json'))
except Exception: M={}
ns={'a':'http://www.w3.org/2005/Atom','x':'http://arxiv.org/schemas/atom'}
todo=[i for i in ids if i not in M]
for k in range(0,len(todo),50):
    q=urllib.parse.urlencode({'id_list':','.join(todo[k:k+50]),'max_results':50})
    for t in range(4):
        try:
            x=urllib.request.urlopen(urllib.request.Request('https://export.arxiv.org/api/query?'+q,headers={'User-Agent':'research-script/1.0'}),timeout=60).read(); break
        except Exception as e: time.sleep(5); x=None
    if not x: print('fail',k); continue
    for e in ET.fromstring(x).findall('a:entry',ns):
        i=e.find('a:id',ns).text.split('/abs/')[-1]; i=i.rsplit('v',1)[0]
        M[i]=dict(title=' '.join(e.find('a:title',ns).text.split()),authors=[a.find('a:name',ns).text for a in e.findall('a:author',ns)],
                  published=e.find('a:published',ns).text[:10],journal=(e.find('x:journal_ref',ns).text if e.find('x:journal_ref',ns) is not None else ''),
                  doi=(e.find('x:doi',ns).text if e.find('x:doi',ns) is not None else ''))
    json.dump(M,open('meta.json','w'),ensure_ascii=False,indent=0); time.sleep(3)
print(len(ids),'ids',len(M),'with metadata; missing',[i for i in ids if i not in M][:10])
