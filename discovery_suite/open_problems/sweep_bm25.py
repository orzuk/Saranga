#!/usr/bin/env python3
"""T-OPEN at full-arXiv scale: BM25 problem -> theorem candidates, within arXiv classes.

Reads the node store written by `sweep_full.py extract` (one record per problem / theorem-like node:
k key, p paper, y year, c primary class, t type, x sorted word set, s snippet, and the flags o = origin
external, pf = a proof is attached, d = words of the definitions the node depends on).

A problem is compared with a theorem when (1) the theorem is in the pool: `own` = not a cited result
restated (o unset), `proved` = own and with a proof attached, `all` = every theorem-like node; (2) the two
papers differ and share at least one listed arXiv class; (3) the theorem's year is not before the
problem's; (4) the two statements share a word that is not common (in more than --df-frac of the pool).

Score, with statements as word sets P and T (binary term frequency):
    idf(w)  = ln(1 + (N - df(w) + 0.5) / (df(w) + 0.5))            df over the pool's statements
    L(T)    = (k1 + 1) / (1 + k1 (1 - b + b |T| / mean|T|))        k1 = 1.2, b = 0.4
    score   = L(T) * sum of idf(w) over w in P & T
With --lam > 0 a word shared through the definitions of one side counts lam, of both sides lam^2
(non-common words only). `match` = the share of the problem's idf mass found in the theorem's statement.

    stats      N, mean length, document frequencies            -> STORE/bm25_<pool>.json.gz
    partition  the store by listed class                         -> BYCAT/<class>/{problems,theorems}.part-NN.jsonl.gz
    rank       per class, top-k theorems per problem             -> RANK/<class>.csv.gz
    merge      per problem, top-k over its classes               -> OUT/pairs/part-NNN.csv.gz, OUT/top.csv
    check      which benchmark pairs (bench_gold.py) are in the merged output
"""
from __future__ import annotations

import argparse
import array
import collections
import csv
import gzip
import json
import math
import multiprocessing as mp
import os
import sys
import time
import zlib
from pathlib import Path

import numpy as np

K1 = 1.2
# arXiv classes that are a second name of another class: every paper in one is in the other
ALIASES = {"math_MP": "math-ph", "math_IT": "cs_IT", "stat_TH": "math_ST", "math_NA": "cs_NA", "eess_SY": "cs_SY",
           "econ_GN": "q-fin_EC"}
HEAD = ["score", "problem_key", "problem_cat", "problem_type", "theorem_key", "theorem_cat", "cross_category",
        "problem_snippet", "theorem_snippet", "match", "problem_year", "theorem_year", "theorem_type",
        "theorem_has_proof", "problem_external", "problem_cats", "theorem_cats"]
_G: dict = {}


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def _workers():
    return int(os.environ.get("SLURM_CPUS_PER_TASK") or os.cpu_count() or 1)


def _read(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def _in_pool(r, pool):
    if pool == "all":
        return True
    if r.get("o"):
        return False
    return pool == "own" or bool(r.get("pf"))


def _shards(store: Path, kind: str) -> list:
    return sorted(store.glob(f"*.{kind}.jsonl.gz"))


# ── stats ─────────────────────────────────────────────────────────────────────────────────────────────
def _problem_vocab(files):
    v = set()
    for f in files:
        for r in _read(f):
            v.update(r["x"].split())
            if "d" in r:
                v.update(r["d"].split())
    return v


def _df_part(files):
    vocab, pool = _G["vocab"], _G["pool"]
    n = tot = 0
    df = collections.Counter()
    for f in files:
        for r in _read(f):
            if not _in_pool(r, pool):
                continue
            words = r["x"].split()
            n += 1
            tot += len(words)
            for w in words:
                if w in vocab:
                    df[w] += 1
    return n, tot, df


def cmd_stats(a):
    """Document frequencies of the words that occur in some problem, over the pool's theorem statements."""
    store = Path(a.store)
    W = a.workers
    with mp.get_context("fork").Pool(W) as pool:
        parts = pool.map(_problem_vocab, [_shards(store, "problems")[i::W * 2] for i in range(W * 2)])
    vocab = set().union(*parts)
    _G.update(vocab=vocab, pool=a.pool)
    with mp.get_context("fork").Pool(W) as pool:
        parts = pool.map(_df_part, [_shards(store, "theorems")[i::W * 2] for i in range(W * 2)])
    N = sum(p[0] for p in parts)
    tot = sum(p[1] for p in parts)
    df = collections.Counter()
    for p in parts:
        df.update(p[2])
    common = sorted(w for w, c in df.items() if c > a.df_frac * N)
    out = store / f"bm25_{a.pool}.json.gz"
    with gzip.open(out, "wt", encoding="utf-8") as fh:
        json.dump({"pool": a.pool, "N": N, "avgdl": tot / N, "df_frac": a.df_frac, "common": common, "df": df}, fh)
    log(f"stats[{a.pool}]: {N} theorems, mean {tot / N:.1f} words, {len(vocab)} problem words, "
        f"{len(df)} of them in a theorem, {len(common)} common -> {out}")


def _load_stats(store: Path, pool: str):
    with gzip.open(store / f"bm25_{pool}.json.gz", "rt", encoding="utf-8") as fh:
        s = json.load(fh)
    N = s["N"]
    s["idf"] = {w: math.log(1 + (N - c + 0.5) / (c + 0.5)) for w, c in s["df"].items()}
    return s


# ── partition ─────────────────────────────────────────────────────────────────────────────────────────
def _partition_part(job):
    i, shards = job
    store, out, pool, cats = _G["store"], _G["out"], _G["pool"], _G["cats"]
    handles, counts = {}, collections.Counter()

    def put(cls, kind, line):
        h = handles.get((cls, kind))
        if h is None:
            d = out / cls
            d.mkdir(parents=True, exist_ok=True)
            h = handles[(cls, kind)] = gzip.open(d / f"{kind}.part-{i:02d}.jsonl.gz", "wt", encoding="utf-8",
                                                 compresslevel=3)
        h.write(line)
        counts[(cls, kind)] += 1

    for s in shards:
        for kind in ("problems", "theorems"):
            f = store / f"{s}.{kind}.jsonl.gz"
            if not f.exists():
                continue
            for r in _read(f):
                if kind == "theorems" and not _in_pool(r, pool):
                    continue
                cl = cats.get(r["p"]) or ([r["c"]] if r.get("c") else ["unknown"])
                r["ca"] = " ".join(cl)
                line = json.dumps(r, ensure_ascii=False) + "\n"
                for c in cl:
                    put(c, kind, line)
    for h in handles.values():
        h.close()
    return counts


def cmd_partition(a):
    """Every record goes to each class its paper lists, so that a class directory holds exactly the problems
    and the pool theorems that can be paired within it."""
    store, out = Path(a.store), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cats = {}
    with gzip.open(a.cats_all, "rt", encoding="utf-8") as fh:
        for line in fh:
            k, _, v = line.rstrip("\n").partition("\t")
            if v:
                cats[k] = v.split()
    shards = sorted({f.name.split(".")[0] for f in store.glob("*.theorems.jsonl.gz")})
    _G.update(store=store, out=out, pool=a.pool, cats=cats)
    W = a.workers
    with mp.get_context("fork").Pool(W) as pool:
        parts = pool.map(_partition_part, [(i, shards[i::W]) for i in range(W)])
    tot = collections.Counter()
    for p in parts:
        tot.update(p)
    sizes = {c: [tot.get((c, "problems"), 0), tot.get((c, "theorems"), 0)] for c in sorted({k[0] for k in tot})}
    (out / "sizes.json").write_text(json.dumps({"pool": a.pool, "classes": sizes}))
    log(f"partition[{a.pool}]: {len(sizes)} classes, {sum(v[0] for v in sizes.values())} problem copies, "
        f"{sum(v[1] for v in sizes.values())} theorem copies; within-class pairs "
        f"{sum(v[0] * v[1] for v in sizes.values()):.3g} -> {out}")


# ── rank ──────────────────────────────────────────────────────────────────────────────────────────────
def _csr(W, T, nv):
    W = np.frombuffer(W, np.int32) if len(W) else np.zeros(0, np.int32)
    post = (np.frombuffer(T, np.int32) if len(T) else np.zeros(0, np.int32))[np.argsort(W, kind="stable")]
    indptr = np.concatenate([[0], np.cumsum(np.bincount(W, minlength=nv))])
    return post, indptr


def _load_class(d: Path, st: dict, b: float, lam: float) -> dict:
    idf, cidx = st["idf"], {w: k for k, w in enumerate(st["common"])}
    nw = max(1, (len(cidx) + 63) // 64)
    keys, snips, cat, cats, typ, years, pids, sizes, pf, masks = [], [], [], [], [], [], [], [], [], []
    Ws, Ts, Wc, Tc = (array.array("i") for _ in range(4))      # 4 bytes per posting while loading
    vocab, pid = {}, {}
    for f in sorted(d.glob("theorems.part-*.jsonl.gz")):
        for r in _read(f):
            i = len(keys)
            words = r["x"].split()
            keys.append(r["k"]); snips.append(r["s"]); cat.append(r["c"]); cats.append(r.get("ca", ""))
            typ.append(r["t"]); years.append(r["y"]); pf.append(1 if r.get("pf") else 0)
            pids.append(pid.setdefault(r["p"], len(pid))); sizes.append(len(words))
            m = [0] * nw
            for w in words:
                j = cidx.get(w)
                if j is not None:
                    m[j >> 6] |= 1 << (j & 63)
                elif w in idf:
                    Ws.append(vocab.setdefault(w, len(vocab))); Ts.append(i)
            masks.append(m)
            if lam > 0 and "d" in r:
                for w in r["d"].split():
                    if w in idf and w not in cidx:
                        Wc.append(vocab.setdefault(w, len(vocab))); Tc.append(i)
    n = len(keys)
    if not n:
        return {"n": 0}
    nv = len(vocab)
    g = {"n": n, "keys": keys, "snips": snips, "cat": cat, "cats": cats, "typ": typ, "pf": pf, "pid": pid,
         "vocab": vocab, "cidx": cidx, "nw": nw, "year": np.array(years, np.int64),
         "tpid": np.array(pids, np.int64), "masks": np.array(masks, np.uint64).reshape(n, nw),
         "L": (K1 + 1) / (1 + K1 * (1 - b + b * np.array(sizes, np.float64) / st["avgdl"]))}
    g["post"], g["indptr"] = _csr(Ws, Ts, nv)
    if lam > 0:
        g["cpost"], g["cindptr"] = _csr(Wc, Tc, nv)
    widf = np.zeros(nv)
    for w, k in vocab.items():
        widf[k] = idf[w]
    g["widf"] = widf
    g["cidf"] = np.array([idf.get(w, 0.0) for w in st["common"]])
    return g


def _acc(post, indptr, ids, widf, n, scale=1.0):
    """Sum of scale * idf over the given words, per theorem."""
    segs = [post[indptr[i]:indptr[i + 1]] for i in ids]
    lens = [len(s) for s in segs]
    if not sum(lens):
        return None
    return np.bincount(np.concatenate(segs), weights=np.repeat(widf[ids] * scale, lens), minlength=n)


def _score_problem(r, g, a):
    vocab, cidx, n = g["vocab"], g["cidx"], g["n"]
    words = r["x"].split()
    ids = [vocab[w] for w in words if w in vocab]
    ov = _acc(g["post"], g["indptr"], ids, g["widf"], n) if ids else None
    extra = None
    if a.lam > 0:
        parts = []
        if ids:
            parts.append(_acc(g["cpost"], g["cindptr"], ids, g["widf"], n, a.lam))
        if "d" in r:
            cids = [vocab[w] for w in r["d"].split() if w in vocab]
            if cids:
                parts.append(_acc(g["post"], g["indptr"], cids, g["widf"], n, a.lam))
                parts.append(_acc(g["cpost"], g["cindptr"], cids, g["widf"], n, a.lam * a.lam))
        parts = [p for p in parts if p is not None]
        if parts:
            extra = sum(parts)
    if ov is None and extra is None:
        return []
    tot = (ov if ov is not None else 0) + (extra if extra is not None else 0)
    cand = np.flatnonzero(tot)
    cand = cand[(g["tpid"][cand] != g["pid"].get(r["p"], -1)) & (g["year"][cand] >= r["y"])]
    if not len(cand):
        return []
    pc = [cidx[w] for w in words if w in cidx]
    stmt = ov[cand].copy() if ov is not None else np.zeros(len(cand))
    has = stmt > 0                                   # the statements share a non-common word
    if pc and has.any():
        mk = g["masks"][cand]
        cm = np.zeros(len(cand))
        for j in pc:
            cm += g["cidf"][j] * ((mk[:, j >> 6] >> np.uint64(j & 63)) & np.uint64(1))
        stmt += np.where(has, cm, 0.0)
    score = (stmt + (extra[cand] if extra is not None else 0.0)) * g["L"][cand]
    k = a.top_k
    if len(cand) > k:
        sel = np.argpartition(score, -k)[-k:]
        thr = score[sel].min()
        sel = np.flatnonzero(score >= thr)
    else:
        sel = np.arange(len(cand))
    order = sorted(zip((-score[sel]).tolist(), [g["keys"][i] for i in cand[sel].tolist()], sel.tolist()))[:k]
    own = sum(g["widf"][i] for i in ids) + sum(g["cidf"][j] for j in pc)
    rows = []
    for _s, _k, q in order:
        ti = int(cand[q])
        tc = g["cat"][ti]
        rows.append((f"{score[q]:.4f}", r["k"], r["c"], r["t"], g["keys"][ti], tc,
                     int(bool(r["c"] and tc and r["c"] != tc)), r["s"], g["snips"][ti],
                     f"{stmt[q] / own if own else 0.0:.4f}", r["y"], int(g["year"][ti]), g["typ"][ti], g["pf"][ti],
                     1 if r.get("o") else 0, r.get("ca", ""), g["cats"][ti]))
    return rows


def _score_chunk(chunk):
    g, a = _G["g"], _G["a"]
    rows = []
    for r in chunk:
        rows.extend(_score_problem(r, g, a))
    return len(chunk), rows


def _rank_class(by: Path, out: Path, cls: str, st: dict, a) -> None:
    done = out / f"{cls}.done.json"
    if done.exists() and not a.force:
        return
    t0 = time.time()
    g = _load_class(by / cls, st, a.b, a.lam)
    n_prob = n_rows = 0
    tmp = out / f".tmp.{cls}.csv.gz"
    if g["n"]:
        _G.update(g=g, a=a)
        t1 = time.time()
        chunks, chunk = [], []
        for f in sorted((by / cls).glob("problems.part-*.jsonl.gz")):
            for r in _read(f):
                if a.problem_mod > 1 and zlib.crc32(r["k"].encode()) % a.problem_mod != a.problem_rem:
                    continue
                chunk.append(r)
                if len(chunk) == 128:
                    chunks.append(chunk)
                    chunk = []
        if chunk:
            chunks.append(chunk)
        with mp.get_context("fork").Pool(a.workers) as pool, gzip.open(tmp, "wt", encoding="utf-8", newline="",
                                                                       compresslevel=4) as fh:
            w = csv.writer(fh)
            for n, rows in pool.imap_unordered(_score_chunk, chunks):
                n_prob += n
                n_rows += len(rows)
                w.writerows(rows)
        os.replace(tmp, out / f"{cls}.csv.gz")
        log(f"rank {cls}: {g['n']} theorems (index {t1 - t0:.0f}s), {n_prob} problems -> {n_rows} rows "
            f"in {time.time() - t0:.0f}s")
    done.write_text(json.dumps({"class": cls, "theorems": g["n"], "problems": n_prob, "rows": n_rows,
                                "seconds": round(time.time() - t0, 1), "workers": a.workers, "b": a.b,
                                "lam": a.lam, "top_k": a.top_k}))


def cmd_rank(a):
    by, out = Path(a.bycat), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((by / "sizes.json").read_text())
    sizes = meta["classes"]
    order = sorted(sizes, key=lambda c: -(sizes[c][0] * sizes[c][1]))
    if a.list:
        for c in order:
            print(c, *sizes[c])
        return
    order = [c for c in order if sizes[c][0] and sizes[c][1]]
    dup = [c for c in order if c in ALIASES and sizes.get(ALIASES[c]) == sizes[c]]      # the same papers twice
    order = [c for c in order if c not in dup]
    mine = order[a.task::a.ntasks]
    if a.classes:
        mine = [c for c in a.classes.split(",") if c in sizes]
    st = _load_stats(Path(a.store), meta["pool"])
    log(f"rank: {len(mine)} of {len(order)} classes in this task ({len(dup)} alias classes skipped), pool {meta['pool']}, b {a.b}, lam {a.lam}, "
        f"workers {a.workers}")
    for c in mine:
        _rank_class(by, out, c, st, a)


# ── merge ─────────────────────────────────────────────────────────────────────────────────────────────
def cmd_merge(a):
    """Per problem, the top-k theorems over its classes (a pair found in two classes is kept once)."""
    rank, out = Path(a.rank), Path(a.out)
    (out / "pairs").mkdir(parents=True, exist_ok=True)
    files = sorted(rank.glob("*.csv.gz"))
    B = a.buckets
    tmp = [gzip.open(out / f".bucket-{b:03d}.csv.gz", "wt", encoding="utf-8", newline="", compresslevel=1)
           for b in range(B)]
    wr = [csv.writer(t) for t in tmp]
    n_in = 0
    for f in files:
        with gzip.open(f, "rt", encoding="utf-8", newline="") as fh:
            for row in csv.reader(fh):
                n_in += 1
                wr[zlib.crc32(row[1].encode()) % B].writerow(row)
    for t in tmp:
        t.close()
    hist, cross, top = collections.Counter(), collections.Counter(), []
    n_out = n_prob = 0
    for b in range(B):
        per = collections.defaultdict(dict)
        bf = out / f".bucket-{b:03d}.csv.gz"
        with gzip.open(bf, "rt", encoding="utf-8", newline="") as fh:
            for row in csv.reader(fh):
                per[row[1]].setdefault(row[4], row)
        rows = []
        for rs in per.values():
            rows.extend(sorted(rs.values(), key=lambda r: (-float(r[0]), r[4]))[:a.top_k])
        n_prob += len(per)
        rows.sort(key=lambda r: (r[1], -float(r[0]), r[4]))
        with gzip.open(out / "pairs" / f"part-{b:03d}.csv.gz", "wt", encoding="utf-8", newline="",
                       compresslevel=4) as fh:
            w = csv.writer(fh)
            w.writerow(HEAD)
            w.writerows(rows)
        for r in rows:
            m = float(r[9])
            hist[min(int(m * 10), 9)] += 1
            cross[(min(int(m * 10), 9), r[6])] += 1
            if m >= a.top_match:
                top.append(r)
        n_out += len(rows)
        os.remove(bf)
    top.sort(key=lambda r: (-float(r[9]), -float(r[0]), r[1], r[4]))
    with (out / "top.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(HEAD)
        w.writerows(top)
    (out / "merge.json").write_text(json.dumps({
        "rows_in": n_in, "rows_out": n_out, "problems_with_candidates": n_prob, "top_k": a.top_k,
        "top_match": a.top_match, "top_rows": len(top),
        "rows_by_match_band": {f"{k / 10:.1f}": hist[k] for k in sorted(hist)},
        "cross_category_rows_by_match_band": {f"{k / 10:.1f}": cross[(k, "1")] for k in sorted(hist)}}, indent=1))
    log(f"merge: {n_in} rows -> {n_out} for {n_prob} problems; {len(top)} with match >= {a.top_match} -> {out}/top.csv")


def cmd_check(a):
    """Benchmark pairs (posing paper Y, settling paper X) present in the merged output."""
    gold = json.load(open(a.gold))
    want = {(g["Y"], g["X"]) for g in gold}
    best = {}
    for f in sorted(Path(a.pairs).glob("pairs/part-*.csv.gz")):
        with gzip.open(f, "rt", encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            next(rd)
            cur, rank = None, 0
            for r in rd:
                rank = rank + 1 if r[1] == cur else 1
                cur = r[1]
                key = (r[1].split("::")[0], r[4].split("::")[0])
                if key in want and (key not in best or rank < best[key][0]):
                    best[key] = (rank, r[0], r[9], r[1], r[4])
    for k in (1, 5, 20):
        print(f"top-{k}: {sum(1 for v in best.values() if v[0] <= k)} of {len(want)} benchmark pairs")
    if a.verbose:
        for key, v in sorted(best.items(), key=lambda kv: kv[1][0]):
            print(key, v)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("stats")
    p.add_argument("--store", required=True); p.add_argument("--pool", default="own", choices=["all", "own", "proved"])
    p.add_argument("--df-frac", type=float, default=0.02); p.add_argument("--workers", type=int, default=_workers())
    p = sub.add_parser("partition")
    p.add_argument("--store", required=True); p.add_argument("--out", required=True)
    p.add_argument("--cats-all", required=True, help="id -> every listed class (sweep_full.py cats --out-all)")
    p.add_argument("--pool", default="own", choices=["all", "own", "proved"])
    p.add_argument("--workers", type=int, default=_workers())
    p = sub.add_parser("rank")
    p.add_argument("--store", required=True, help="for bm25_<pool>.json.gz"); p.add_argument("--bycat", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--task", type=int, default=0); p.add_argument("--ntasks", type=int, default=1)
    p.add_argument("--classes", default=None, help="comma-separated classes instead of --task/--ntasks")
    p.add_argument("--b", type=float, default=0.4); p.add_argument("--lam", type=float, default=0.0)
    p.add_argument("--top-k", type=int, default=20)
    p.add_argument("--problem-mod", type=int, default=1); p.add_argument("--problem-rem", type=int, default=0)
    p.add_argument("--workers", type=int, default=_workers())
    p.add_argument("--list", action="store_true"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("merge")
    p.add_argument("--rank", required=True); p.add_argument("--out", required=True)
    p.add_argument("--top-k", type=int, default=20); p.add_argument("--buckets", type=int, default=16)
    p.add_argument("--top-match", type=float, default=0.6, help="match needed for a row to enter top.csv")
    p = sub.add_parser("check")
    p.add_argument("--gold", required=True); p.add_argument("--pairs", required=True)
    p.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    {"stats": cmd_stats, "partition": cmd_partition, "rank": cmd_rank, "merge": cmd_merge, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    main()
