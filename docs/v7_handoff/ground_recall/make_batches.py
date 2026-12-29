"""The judges' inputs for grounding recall: concept_index.tsv (one line per concept of the foundation graph) and
batch_1..4.txt (25 nodes each, without the linker's edges). Run in the folder that holds sample.json. This is the
command that was run inline in the session (2026-12-25); only this header was added."""
import json,re
C=json.load(open('/mnt/c/Datasets/Saranga_data/foundation/books_v7b/concepts.json'))['concepts']
def one(s): return re.sub(r"\s+"," ",str(s or "")).strip()
with open('concept_index.tsv','w') as f:
    f.write("id\tname\tterm\taliases\tkind\tsources\tdefinition (start)\n")
    for c in C:
        m=c['members'][0] if c.get('members') else {}
        f.write("\t".join([c['id'],one(c['name']),one(c['term']),one("; ".join(c.get('aliases',[]) if isinstance(c.get('aliases'),list) else [str(c.get('aliases') or '')])),c['kind'],",".join(c['books']),one(m.get('statement'))[:170]])+"\n")
S=json.load(open('sample.json'))
L=[len(s['node'].get('raw_latex') or s['node'].get('statement') or '') for s in S]; print('len median',sorted(L)[50],'max',max(L),'>6000:',sum(l>6000 for l in L))
for b in range(4):
    out=[]
    for i in range(b*25,b*25+25):
        s=S[i]; n=s['node']; t=(n.get('raw_latex') or n.get('statement') or '')[:6000]
        out.append(f"=== NODE {i+1} ===\nPAPER: arXiv {s['paper'].replace('_rules','')} | category: {s['bundle'].split('/')[1]} | title: {s['meta'].get('title')}\nNODE TYPE: {n['type']}\nTEXT:\n{t}\n")
    open(f'batch_{b+1}.txt','w').write("\n".join(out))
