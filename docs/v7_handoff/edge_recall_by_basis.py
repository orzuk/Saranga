"""Recall of the v7 silver's Level-1 edges on the 68 test papers, by the silver's
`basis` field (how the dependency is known), for the base parser and the released
T3 extractor; and precision of the T3 edges by their source (parser or edge model).
Same alignment and edge matching as edge_metrics.score_paper.

    python3 docs/v7_handoff/edge_recall_by_basis.py
"""
import sys, csv, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / d) for d in ("src/LLMVersion", "src", "alg3", "scripts")]
import edge_metrics as EM, node_similarity as NS
NS.set_match_metric("containment")
C = ROOT / "alg3/cache/v7_346"
G = ROOT / "alg3/runs/v7_346/graphs"
ARMS = {"base parser": ROOT / "alg3/runs/single_pass/base", "T3 released": G / "T-A+allpairs_acyclic"}
pids = [r["arxiv_id"] for r in csv.DictReader(open(C / "split_A.csv")) if r["split"] == "test"]
ref = collections.Counter(); found = {a: collections.Counter() for a in ARMS}
prec = collections.Counter()
for p in pids:
    rn, re_ = EM.load_graph(C / "silver" / f"{p}.json"); rn, re_ = EM.level1(rn, re_)
    ids = {n["id"] for n in rn}
    redges = {(e["source"], e["target"]): e for e in re_ if e["source"] in ids and e["target"] in ids}
    for e in redges.values(): ref[e.get("basis") or "none"] += 1
    for a, d in ARMS.items():
        pn, pe = EM.load_graph(d / f"{p}.json"); m = EM.align(pn, rn)
        hit = set()
        for e in pe:
            s, t = m.get(e["source"]), m.get(e["target"])
            if s is not None and s == t: continue
            ok = (s, t) in redges
            if ok: hit.add((s, t))
            if a == "T3 released":
                k = "edge model" if e.get("provenance") else "parser"
                prec[k, "n"] += 1; prec[k, "tp"] += ok
                prec[k, "unaligned"] += s is None or t is None
        for st in hit: found[a][redges[st].get("basis") or "none"] += 1
tot = sum(ref.values())
print(f"papers {len(pids)}  silver Level-1 edges {tot}")
print(f"{'basis':10s} {'edges':>7s} {'share':>6s} " + " ".join(f"{a:>12s}" for a in ARMS))
for b, n in ref.most_common():
    print(f"{b:10s} {n:7d} {n/tot:6.1%} " + " ".join(f"{found[a][b]/n:12.3f}" for a in ARMS))
print(f"{'all':10s} {tot:7d} {1:6.0%} " + " ".join(f"{sum(found[a].values())/tot:12.3f}" for a in ARMS))
print("\nT3 edges by source: n, share matching a silver edge, share with an endpoint not in the silver")
for k in ("parser", "edge model"):
    print(f"{k:10s} {prec[k,'n']:7d} {prec[k,'tp']/prec[k,'n']:.3f} {prec[k,'unaligned']/prec[k,'n']:.3f}")
