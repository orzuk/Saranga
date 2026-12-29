import json,collections
C={c['id']:c for c in json.load(open('/mnt/c/Datasets/Saranga_data/foundation/books_v7b/concepts.json'))['concepts']}
S=json.load(open('sample.json'))[:100]
print(len(S))
out=[]
for i,s in enumerate(S,1):
    e=s['edge']; c=C.get(e['target'],{}); n=s['node'] or {}
    defs="\n".join(f"  [{m['book']}] {m.get('name','')}: {m['statement'][:500]}" for m in c.get('members',[])[:4])
    out.append(f"=== EDGE {i} ===\nPAPER: arXiv {s['paper']} | category: {s['bundle'].split('/')[1]}\nNODE ({n.get('type')}) {n.get('name') or ''}:\n{(n.get('statement') or '')[:1500]}\nMATCHED TERM in the node: \"{e.get('term')}\"\nCONCEPT {e['target']}: {c.get('term')} ({c.get('kind')}); sources: {', '.join(c.get('books',[]))}\n{defs}\n")
open('batch.txt','w').write("\n".join(out))
cat=collections.Counter((s['bundle'].split('/')[1].split('_')[0]) for s in S); print(cat.most_common())
print(sum(1 for s in S if not s['node']), sum(1 for s in S if s['edge']['target'] not in C))
