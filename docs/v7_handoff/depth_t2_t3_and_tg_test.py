import json, sys, csv, importlib.util
from pathlib import Path
import numpy as np, networkx as nx
from scipy.stats import spearmanr
REPO = Path('/mnt/c/Code/Github/Saranga')
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
T = load('t2t3', REPO/'docs/v7_handoff/t2_vs_t3.py')
split = {r['arxiv_id']: (r['split'], r['source']) for r in csv.DictReader(open(REPO/'corpus/silver/split_v7_346.csv'))}
def depth(g):
    G = T.graph(g, level1_only=True)
    acyc = nx.is_directed_acyclic_graph(G)
    C = nx.condensation(G)
    return acyc, nx.dag_longest_path_length(C), sum(n['type'] not in T.STEPS for n in g['nodes']), G.number_of_edges()
T3 = REPO/'alg3/runs/v7_346/graphs/T-A+allpairs_acyclic'
rows = []
for src, d in (('silver', REPO/'corpus/silver/opus-5.5__v7'), ('gold_author', REPO/'corpus/silver/opus-5.5__v7_gold')):
    for p in sorted(d.glob('*.json')):
        q = T3/p.name
        if not q.is_file() or p.stem not in split: continue
        a = depth(json.loads(p.read_text())); b = depth(json.loads(q.read_text()))
        rows.append((p.stem, src, split[p.stem][0], a, b))
print('papers', len(rows))
def rep(label, R):
    x = np.array([r[3][1] for r in R]); y = np.array([r[4][1] for r in R])
    nx_ = np.array([r[3][2] for r in R]); ny = np.array([r[4][2] for r in R])
    both = np.array([r[3][0] and r[4][0] for r in R])
    rb = np.corrcoef(x[both], y[both])[0,1] if both.sum()>2 else float('nan')
    # partial correlation of depth given T3 node count (log)
    def resid(u, z):
        A = np.c_[np.ones(len(z)), z]; return u - A @ np.linalg.lstsq(A, u, rcond=None)[0]
    pr = np.corrcoef(resid(x, np.log(ny+1)), resid(y, np.log(ny+1)))[0,1]
    print(f"{label:28s} n={len(R):3d} depth T2 mean {x.mean():5.2f} T3 mean {y.mean():5.2f} | Pearson {np.corrcoef(x,y)[0,1]:.2f} Spearman {spearmanr(x,y)[0]:.2f} | both-acyclic n={both.sum()} r={rb:.2f} | partial r given log T3 nodes {pr:.2f} | nodes r {np.corrcoef(nx_,ny)[0,1]:.2f} | mean abs diff {np.abs(x-y).mean():.2f} | T3 deeper in {(y>x).mean():.0%}")
rep('all', rows)
for src in ('silver','gold_author'):
    rep(src, [r for r in rows if r[1]==src])
    for sp in ('train','val','test'):
        R=[r for r in rows if r[1]==src and r[2]==sp]
        if R: rep(f'  {src} {sp}', R)
rep('test, both sources', [r for r in rows if r[2]=='test'])
json.dump([{'id':r[0],'source':r[1],'split':r[2],'t2_depth':r[3][1],'t3_depth':r[4][1],'t2_acyclic':r[3][0],'t3_acyclic':r[4][0],'t2_nodes':r[3][2],'t3_nodes':r[4][2]} for r in rows], open(''+str(REPO/'docs/v7_handoff/depth_t2_t3_rows.json')+'','w'))

# ---- TheoremGraph on test papers only
C = load('ctg', REPO/'scripts/gold_candidates/compare_theoremgraph.py')
GS = C.GS
root, gf, preset, v7dir = C.SETS['author']
ids = sorted(p.stem for p in v7dir.glob('*.json'))
both = [i for i in ids if (root/i/'theoremgraph.json').is_file() and not json.loads((root/i/'theoremgraph.json').read_text())['metadata'].get('absent')]
print('\nTheoremGraph papers', len(both), {s: sum(split.get(i,('?',))[0]==s for i in both) for s in ('train','val','test','?')})
for label, sub in (('all 77', both), ('test only', [i for i in both if split.get(i,('?',))[0]=='test']), ('val+test', [i for i in both if split.get(i,('?',))[0] in ('val','test')])):
    counts = {x: [] for x in C.PRED}
    for i in sub:
        d = root/i; gold = C.gold_of(d, gf)
        for x, f in C.PRED.items():
            p = v7dir/f"{i}.json" if f is None else d/f
            counts[x].append(GS.score(json.loads(p.read_text()), gold, **GS.PRESETS[preset]))
    print(f"-- {label}: {len(sub)} papers")
    for x, c in counts.items():
        r = GS.pooled(c); print(f"   {x:30s} P {r['edge_P']:.3f} R {r['edge_R']:.3f} F1 {r['edge_F1']:.3f} {C.boot(c)} nodeR {r['node_R']:.3f}")
    for x in C.PRED:
        if not x.startswith('TheoremGraph'):
            v, ci = C.paired(counts[x], counts['TheoremGraph (all edges)']); print(f"   {x:30s} - TG: {v:+.3f} {ci}")
