#!/usr/bin/env python3
"""Rank of the known resolution, per scoring function, against every theorem of the full-arXiv node store.

For each benchmark pair (Y, X) and each problem node q of Y, the gold score g_s(q) is the best score any
theorem-like node of X (in the pool) gets under scorer s. The rank of the pair under s is 1 + the number of
pool theorems of other papers that beat g_s(q), minimised over the problem nodes of Y (the sweep keeps 20
per problem node). Gates as in the sweep: different paper, theorem year >= problem year.

--pool  all     every theorem-like node
        own     not marked origin = external (a cited result restated)
        proved  own, and a proof node is attached by a `proves` edge

Scorers. A statement is a set of words; idf(w) = ln(1 + (N - df + 0.5)/(df + 0.5)), df over the pool's
statements; L(T) = (k1+1) / (1 + k1 (1 - b + b |T|/avg|T|)), k1 = 1.2.
  jaccard     |P & T| / |P | T|, all words; needs a shared non-common word        (the current sweep)
  jaccard_c   the same over non-common words only
  bm25_b75    L(T) x sum of idf over shared words, b = 0.75
  bm25        the same with b = 0.4
Context scorers: each node also has the words of the definitions it depends on (definition nodes with an
edge into it), minus its own statement's words. A word shared through a statement counts 1, through one
side's definitions lam, through both lam^2:
  ctxT_l      bm25, theorem side extended by its definitions (lam = l)
  ctxPT_l     bm25, both sides extended
"""
import argparse
import collections
import glob
import gzip
import json
import math
import multiprocessing as mp
import os
import time

SCORERS = ["jaccard", "jaccard_c", "bm25_b75", "bm25", "ctxT_0.3", "ctxT_0.6", "ctxT_1", "ctxPT_0.3", "ctxPT_0.6"]
NS = len(SCORERS)
K1 = 1.2
G = {}          # worker globals (set before the pool forks)


def _lines(f, pool=None):
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if pool == "own" and r.get("o"):
                continue
            if pool == "proved" and (r.get("o") or not r.get("pf")):
                continue
            yield r


def scan_problems(f):
    Y = G["Y"]
    return [r for r in _lines(f) if r["p"] in Y]


def pass1(files):
    """N, total length, df of the query vocabulary and of frequent words, the theorems of the X papers,
    and how many pool theorems carry definition context."""
    X, vocab, pool = G["X"], G["vocab"], G["pool"]
    n = tot = nctx = 0
    df = collections.Counter()
    xs = []
    for f in files:
        c = collections.Counter()
        m = 0
        for r in _lines(f, pool):
            toks = r["x"].split()
            m += 1
            tot += len(toks)
            nctx += "d" in r
            c.update(toks)
            if r["p"] in X:
                xs.append(r)
        n += m
        cut = 0.002 * m
        for w, k in c.items():
            if k >= cut or w in vocab:
                df[w] += k
    return n, tot, df, xs, nctx


def scores(q, ts, tc, common, idf, avgdl):
    """All scorers for problem q against a theorem with statement words ts and context words tc."""
    qs, qc = q["set"], q["ctx"]
    nt = len(ts)
    sh = qs & ts
    k = len(sh)
    kc = 0
    ov = 0.0
    for w in sh:
        if w not in common:
            kc += 1
        ov += idf.get(w, 0.0)
    l75 = (K1 + 1) / (1 + K1 * (0.25 + 0.75 * nt / avgdl))
    l40 = (K1 + 1) / (1 + K1 * (0.6 + 0.4 * nt / avgdl))
    a = sum(idf.get(w, 0.0) for w in qs & tc) if tc else 0.0            # problem statement, theorem definitions
    if qc:
        b = sum(idf.get(w, 0.0) for w in qc & ts)                      # problem definitions, theorem statement
        c = sum(idf.get(w, 0.0) for w in qc & tc) if tc else 0.0       # both definitions
    else:
        b = c = 0.0
    if kc:
        tlen_c = sum(1 for w in ts if w not in common)
        den_c = q["nc"] + tlen_c - kc
        j, jc = k / (len(qs) + nt - k), (kc / den_c if den_c else 0.0)
        b75, b40 = ov * l75, ov * l40
    else:                         # the sweep only sees a theorem that shares a non-common word
        j = jc = b75 = b40 = 0.0
    return (j, jc, b75, b40,
            (ov + 0.3 * a) * l40, (ov + 0.6 * a) * l40, (ov + a) * l40,
            (ov + 0.3 * (a + b) + 0.09 * c) * l40, (ov + 0.6 * (a + b) + 0.36 * c) * l40)


def pass2(files):
    Q, rare, common, idf, avgdl, tgt, pool = G["Q"], G["rare"], G["common"], G["idf"], G["avgdl"], G["tgt"], G["pool"]
    cnt = {key: [0] * NS for key in G["tgt_keys"]}
    ncand = 0
    for f in files:
        for r in _lines(f, pool):
            toks = r["x"].split()
            ctoks = r["d"].split() if "d" in r else ()
            cand = set()
            for w in toks:
                lst = rare.get(w)
                if lst:
                    cand.update(lst)
            for w in ctoks:
                lst = rare.get(w)
                if lst:
                    cand.update(lst)
            if not cand:
                continue
            ts, tc = set(toks), set(ctoks)
            p, y = r["p"], r["y"]
            for qi in cand:
                q = Q[qi]
                if p == q["p"] or y < q["y"]:
                    continue
                ncand += 1
                s = scores(q, ts, tc, common, idf, avgdl)
                for x, g in tgt[qi]:
                    if p == x:
                        continue
                    c = cnt[(qi, x)]
                    for i in range(NS):
                        if s[i] > g[i]:
                            c[i] += 1
    return cnt, ncand


def chunks(files, n):
    return [files[i::n] for i in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pool", default="all", choices=["all", "own", "proved"])
    ap.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 8)))
    ap.add_argument("--df-frac", type=float, default=0.02)
    a = ap.parse_args()
    t0 = time.time()
    gold = json.load(open(a.gold))
    G["pool"] = a.pool
    G["Y"] = {g["Y"] for g in gold}
    G["X"] = {g["X"] for g in gold}
    pf = sorted(glob.glob(f"{a.store}/*.problems.jsonl.gz"))
    tf = sorted(glob.glob(f"{a.store}/*.theorems.jsonl.gz"))
    with mp.Pool(a.workers) as pool:
        Q = [r for part in pool.map(scan_problems, pf, chunksize=8) for r in part]
    for q in Q:
        q["set"] = frozenset(q["x"].split())
        q["ctx"] = frozenset(q["d"].split()) if "d" in q else frozenset()
    Q = [q for q in Q if q["set"]]
    G["vocab"] = frozenset().union(*[q["set"] | q["ctx"] for q in Q])
    print(f"\n===== pool = {a.pool} =====")
    print(f"[{time.time()-t0:5.0f}s] {len(Q)} problem nodes in {len({q['p'] for q in Q})} of {len(G['Y'])} posing papers "
          f"({sum(1 for q in Q if q['ctx'])} with definitions, {sum(1 for q in Q if q.get('o'))} marked external)", flush=True)

    with mp.Pool(a.workers) as pool:
        parts = pool.map(pass1, chunks(tf, a.workers * 4))
    N = sum(p[0] for p in parts)
    avgdl = sum(p[1] for p in parts) / N
    nctx = sum(p[4] for p in parts)
    df = collections.Counter()
    xs = collections.defaultdict(list)
    for _n, _t, d, x, _c in parts:
        df.update(d)
        for r in x:
            xs[r["p"]].append(r)
    common = frozenset(w for w, k in df.items() if k > a.df_frac * N)
    idf = {w: math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5)) for w in G["vocab"]}
    print(f"[{time.time()-t0:5.0f}s] {N} theorems in the pool, mean {avgdl:.1f} words, {100*nctx/N:.0f}% with definitions; "
          f"{len(common)} common words; theorem nodes for {len(xs)} of {len(G['X'])} settling papers", flush=True)

    byY = collections.defaultdict(list)
    for qi, q in enumerate(Q):
        q["nc"] = sum(1 for w in q["set"] if w not in common)
        byY[q["p"]].append(qi)
    tgt = collections.defaultdict(list)       # qi -> [(X, gold scores)]
    best = {}                                 # (qi, X) -> per scorer, the X theorem that gives the gold score
    status = {}
    for g in gold:
        y, x = g["Y"], g["X"]
        if y not in byY:
            status[(y, x)] = "no problem node in the posing paper"
            continue
        if x not in xs:
            status[(y, x)] = "no theorem node of the settling paper in the pool"
            continue
        ok = False
        for qi in byY[y]:
            q = Q[qi]
            gs = [0.0] * NS
            arg = [None] * NS
            for r in xs[x]:
                if r["y"] < q["y"]:
                    continue
                s = scores(q, set(r["x"].split()), set(r["d"].split()) if "d" in r else set(), common, idf, avgdl)
                for i in range(NS):
                    if s[i] > gs[i]:
                        gs[i], arg[i] = s[i], r
            if any(arg):
                ok = True
                tgt[qi].append((x, tuple(gs)))
                best[(qi, x)] = arg
        status[(y, x)] = "scored" if ok else "no theorem of the settling paper passes the gates"
    rare = collections.defaultdict(list)
    for qi in tgt:
        for w in Q[qi]["set"] | Q[qi]["ctx"]:
            if w not in common:
                rare[w].append(qi)
    G.update(Q=Q, rare=dict(rare), common=common, idf=idf, avgdl=avgdl, tgt=dict(tgt),
             tgt_keys=[(qi, x) for qi, l in tgt.items() for x, _ in l])
    print(f"[{time.time()-t0:5.0f}s] pair status: {collections.Counter(status.values()).most_common()}", flush=True)

    with mp.Pool(a.workers) as pool:
        parts = pool.map(pass2, chunks(tf, a.workers * 4))
    cnt = collections.defaultdict(lambda: [0] * NS)
    ncand = 0
    for c, n in parts:
        ncand += n
        for key, v in c.items():
            for i in range(NS):
                cnt[key][i] += v[i]
    print(f"[{time.time()-t0:5.0f}s] scored {ncand} candidate pairs", flush=True)

    rows = []
    for g in gold:
        y, x = g["Y"], g["X"]
        row = dict(g, state=status[(y, x)], n_problem_nodes=len(byY.get(y, [])), scorers={})
        if status[(y, x)] == "scored":
            for i, s in enumerate(SCORERS):
                cands = []
                for qi in byY[y]:
                    gs = dict(tgt.get(qi, [])).get(x)
                    if gs is None or best[(qi, x)][i] is None:
                        continue
                    cands.append((cnt[(qi, x)][i] + 1, -gs[i], qi))
                if not cands:
                    continue
                rank, negs, qi = min(cands)
                t = best[(qi, x)][i]
                row["scorers"][s] = {"rank": rank, "score": round(-negs, 4), "problem": Q[qi]["k"], "problem_text": Q[qi]["s"],
                                     "theorem": t["k"], "theorem_text": t["s"], "theorem_proof": t.get("pf", 0),
                                     "theorem_external": t.get("o", 0)}
        rows.append(row)
    json.dump({"pool": a.pool, "N": N, "avgdl": avgdl, "scorers": SCORERS, "rows": rows}, open(a.out, "w"), indent=1)

    n_all = len(rows)
    print(f"{n_all} benchmark pairs; counts below are pairs found, out of all {n_all}")
    print(f"{'scorer':<11}" + "".join(f"{'top-' + str(k):>9}" for k in (1, 5, 20, 100, 1000)) + "   median rank")
    for s in SCORERS:
        rk = sorted(r["scorers"][s]["rank"] if s in r["scorers"] else 10 ** 12 for r in rows)
        line = "".join(f"{sum(1 for v in rk if v <= k):>5} {100 * sum(1 for v in rk if v <= k) / n_all:2.0f}%" for k in (1, 5, 20, 100, 1000))
        med = rk[len(rk) // 2]
        print(f"{s:<11}{line}   {med if med < 10 ** 12 else 'not found'}")
    print(f"[{time.time()-t0:5.0f}s] wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
