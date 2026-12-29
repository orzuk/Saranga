"""T-OPEN sweep at full-arXiv scale: the lexical problem -> theorem candidate stage of sweep_open.py, split
so that no step holds the corpus in memory. CPU only, no model, no API.

The corpus is read ONCE into a node store (only the problem and theorem-like nodes, as token sets), one
shard per submission month; ranking then scores every problem against one group of theorem shards at a
time, so tasks are independent (a SLURM array) and each holds one group's index. Tokenisation, the
inverted-index candidate generation, the exact Jaccard score and the year gate (a theorem of an earlier
year than the problem is skipped) are sweep_open's own functions, so a single-group run gives the rows
sweep_open gives on the same papers.

    # 0. id -> primary category, once (the day archives carry no category)
    python3 sweep_full.py cats --snapshot arxiv-metadata-oai-snapshot.json --out cats.tsv.gz
    # 1. node store, one shard per month (array over months; --sample-every 100 keeps 1% of the days)
    python3 sweep_full.py extract --root parsed_all_v7 --store STORE --cats cats.tsv.gz --task 3 --ntasks 32
    # 2. the words too common to generate candidates from, over the whole store (so that the result does
    #    not depend on how the theorems are grouped), then rank: every problem against one group of
    #    theorem months (array over groups)
    python3 sweep_full.py df --store STORE
    python3 sweep_full.py rank --store STORE --out RANK --task 3 --ntasks 64
    # 3. global top-k per problem, in sweep_open's CSV format (triage_open.py reads it unchanged)
    python3 sweep_full.py merge --rank RANK --out OUT [--buckets 64 --by-content --csv-min 0.4]
    # counts and score distribution; nodes by category and year
    python3 sweep_full.py stats --store STORE --sweep OUT/sweep.csv
    python3 sweep_full.py nodes --store STORE --out nodes_by_category_year.csv

Scoring is done on integer arrays: for one problem, the index lists of its non-common words are
concatenated and counted, which gives the number of shared non-common words with every candidate at once;
the shared common words are a popcount of two bit masks, computed only for candidates that can still reach
the threshold. The candidates, the score and the ties are sweep_open's (the same rows on a test corpus).
Next to the Jaccard score over all words each row carries the content score, the Jaccard over the
non-common words alone, since on short statements the first is dominated by filler words; with --tau-c a
pair is also kept on its content score. Rows carry both papers' categories and years, and merge writes the
pair counts by (problem category, theorem category, score band), so that results can be aggregated at any
granularity afterwards.

The corpus root may be any layout corpus_io reads (per-paper JSONs, the 100K bundles, the full run's
<YYYY>/<MM>/<DD>.tar.gz day archives). A shard is the month of the archive path for day archives, else
<year>-00.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import heapq
import json
import multiprocessing as mp
import os
import re
import sys
import time
import zlib
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
_SUITE = _HERE.parent
for _p in (_SUITE, _SUITE / "shared", _SUITE / "open_problems"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shared.corpus import node_norm_text  # noqa: E402
from common import corpus_io  # noqa: E402
from o1_retrieve import THEOREM_TYPES  # noqa: E402
from sweep_open import _compute_workers  # noqa: E402

PROBLEM_TYPES = {"open_problem", "conjecture"}
_MONTH_RE = re.compile(r"(\d{4})[/\\](\d{2})[/\\]\d{2}\.tar\.gz")
CSV_HEAD = ["score", "problem_key", "problem_cat", "problem_type", "theorem_key", "theorem_cat",
            "cross_category", "problem_snippet", "theorem_snippet"]           # sweep_open's nine columns
CSV_MORE = ["content_score", "shared_content", "problem_content_words", "theorem_content_words",
            "problem_year", "theorem_year"]
CSV_CATS = ["problem_cats", "theorem_cats"]             # every listed category (merge --cats-all)


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


# ── cats ──────────────────────────────────────────────────────────────────────────────────────────────
def cmd_cats(a):
    """id -> primary category (math.CO written math_CO, as the corpus directories are) from the arXiv
    metadata snapshot (one JSON object per line with "id" and "categories")."""
    n = 0
    allf = gzip.open(a.out_all, "wt", encoding="utf-8") if a.out_all else None
    with open(a.snapshot, encoding="utf-8") as fh, gzip.open(a.out, "wt", encoding="utf-8") as out:
        for line in fh:
            try:
                d = json.loads(line)
                cats = d["categories"].replace(".", "_").split()
                out.write(f"{d['id']}\t{cats[0]}\n")
                if allf:
                    allf.write(f"{d['id']}\t{' '.join(cats)}\n")
                n += 1
            except (ValueError, KeyError, IndexError):
                continue
    if allf:
        allf.close()
    log(f"cats: {n} ids -> {a.out}" + (f", all listed categories -> {a.out_all}" if a.out_all else ""))


# ── extract ───────────────────────────────────────────────────────────────────────────────────────────
def _shards(root: Path, sample_every: int, sample_offset: int) -> dict:
    """{shard: [paths walk() yields]} in order. Day archives are grouped by the month of their path and
    sampled by their position in the sorted list; other layouts go to <year>-00 at read time (shard "*")."""
    out = collections.OrderedDict()
    days = 0
    for jp in corpus_io.walk(root):
        m = _MONTH_RE.search(str(jp))
        if m:
            days += 1
            if sample_every > 1 and (days - 1) % sample_every != sample_offset:
                continue
            out.setdefault(f"{m.group(1)}-{m.group(2)}", []).append(jp)
        else:
            out.setdefault("*", []).append(jp)
    return out


def _records(paper, ptypes, min_words):
    """One record per problem / theorem-like node. Two optional flags say whether the node is a result of
    THIS paper: "o": 1 when its origin is external (a cited result, restated), and "pf": 1 when a proof node
    with text is attached to it by a `proves` edge. "d" holds the words of the definitions the node depends on
    (definition nodes with an edge into it) that are not already in its own statement, at most 200."""
    by = {str(n.get("id")): n for n in paper.nodes if isinstance(n, dict)}
    proved = set()
    defs = {}
    for e in paper.edges:
        if not isinstance(e, dict):
            continue
        src = by.get(str(e.get("source")))
        if src is None:
            continue
        if e.get("type") == "proves":
            if len(src.get("raw_latex") or src.get("statement") or "") >= 40:
                proved.add(str(e.get("target")))
        elif (src.get("type") or "").lower() == "definition":
            defs.setdefault(str(e.get("target")), []).append(src)
    for n in paper.nodes:
        t = (n.get("type") or "").lower()
        if t not in ptypes and t not in THEOREM_TYPES:
            continue
        txt = node_norm_text(n, prefer_raw=True) or ""
        toks = set(txt.split())
        if len(toks) < min_words:
            continue
        rec = {"k": f"{paper.paper_id}::{n.get('id')}", "p": paper.paper_id, "y": paper.year,
               "c": paper.category, "t": t, "x": " ".join(sorted(toks)),
               "s": txt[:160].replace("\n", " ")}
        if (n.get("origin") or "paper") == "external":
            rec["o"] = 1
        if str(n.get("id")) in proved:
            rec["pf"] = 1
        ctx = set()
        for dn in defs.get(str(n.get("id")), ()):
            ctx.update((node_norm_text(dn, prefer_raw=True) or "").split())
        ctx -= toks
        if ctx:
            rec["d"] = " ".join(sorted(ctx)[:200])
            rec["nd"] = len(defs[str(n.get("id"))])
        yield t, rec


def _extract_shard(job):
    root, store, shard, paths, ptypes, min_words, cats = job
    if cats and not corpus_io._CATEGORIES:
        corpus_io.set_categories(cats)
    t0 = time.time()
    counts = collections.Counter()
    by_cat = collections.Counter()
    writers = {}

    def writer(sh, kind):
        if (sh, kind) not in writers:
            writers[(sh, kind)] = gzip.open(store / f".tmp.{sh}.{kind}.jsonl.gz", "wt", encoding="utf-8",
                                            compresslevel=4)
        return writers[(sh, kind)]

    shards = set()
    for jp in paths:
        for paper in corpus_io.read_papers(jp, root):
            sh = shard if shard != "*" else f"{paper.year}-00"
            shards.add(sh)
            counts["papers"] += 1
            by_cat[paper.category or "?"] += 1
            counts["nodes"] += len(paper.nodes)
            counts["edges"] += len(paper.edges)
            for t, rec in _records(paper, ptypes, min_words):
                kind = "problems" if t in ptypes else "theorems"
                writer(sh, kind).write(json.dumps(rec, ensure_ascii=False) + "\n")
                counts[kind] += 1
                counts[f"type:{t}"] += 1
    for w in writers.values():
        w.close()
    for sh in shards:
        for kind in ("problems", "theorems"):
            tmp = store / f".tmp.{sh}.{kind}.jsonl.gz"
            if not tmp.exists():                         # a shard with no node of this kind: an empty file
                gzip.open(tmp, "wt").close()
            os.replace(tmp, store / f"{sh}.{kind}.jsonl.gz")
    if shard != "*":                                     # counts are per shard only for the month layout
        (store / f"{shard}.counts.json").write_text(json.dumps(
            {"shard": shard, "archives": len(paths), "seconds": round(time.time() - t0, 1),
             **counts, "by_category": dict(by_cat)}))
    return shard, dict(counts), dict(by_cat), time.time() - t0


def cmd_extract(a):
    root, store = Path(a.root), Path(a.store)
    store.mkdir(parents=True, exist_ok=True)
    ptypes = set(PROBLEM_TYPES) | ({"problem"} if a.include_problem else set())
    shards = _shards(root, a.sample_every, a.sample_offset)
    names = list(shards)
    mine = names[a.task::a.ntasks]
    todo = [s for s in mine if a.force or s == "*" or not (store / f"{s}.counts.json").exists()]
    log(f"extract: {len(names)} shards, {sum(map(len, shards.values()))} paths; this task {len(mine)} "
        f"shards, {len(todo)} to do (sample every {a.sample_every})")
    jobs = [(root, store, s, shards[s], ptypes, a.min_words, a.cats) for s in todo]
    tot, cats = collections.Counter(), collections.Counter()
    with mp.get_context("fork").Pool(max(1, min(a.workers, len(jobs) or 1))) as pool:
        for i, (s, c, bc, sec) in enumerate(pool.imap_unordered(_extract_shard, jobs), 1):
            tot.update(c)
            cats.update(bc)
            log(f"  {s}: papers {c.get('papers', 0)}, problems {c.get('problems', 0)}, theorems "
                f"{c.get('theorems', 0)} ({sec:.0f}s) [{i}/{len(jobs)}]")
    if "*" in todo:                                      # one counts file for a non-archive layout
        (store / "all.counts.json").write_text(json.dumps({"shard": "all", **tot, "by_category": dict(cats)}))
    log(f"extract done: {dict(tot)}")


# ── df ────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_df(a):
    """The words in more than df_frac of the theorems (sweep_open skips them when generating candidates),
    counted over every n-th theorem of every shard and written to <store>/common_tokens.json."""
    store = Path(a.store)
    df, n = collections.Counter(), 0
    for s in _store_shards(store):
        for i, r in enumerate(_read(store / f"{s}.theorems.jsonl.gz")):
            if i % a.every == 0:
                n += 1
                df.update(r["x"].split())
    max_df = max(1, int(n * a.df_frac))
    common = sorted(t for t, c in df.items() if c > max_df)
    (store / "common_tokens.json").write_text(json.dumps(
        {"df_frac": a.df_frac, "every": a.every, "theorems_counted": n, "max_df": max_df, "tokens": common}))
    log(f"df: {n} theorems counted (every {a.every}), {len(df)} words, {len(common)} common (> {max_df})")


# ── rank ──────────────────────────────────────────────────────────────────────────────────────────────
def _store_shards(store: Path) -> list:
    return sorted(f.name[: -len(".theorems.jsonl.gz")] for f in store.glob("*.theorems.jsonl.gz"))


def _count_lines(path: Path) -> int:
    n = 0
    with gzip.open(path, "rb") as fh:
        for _ in fh:
            n += 1
    return n


def _groups(store: Path, group_size: int) -> list:
    """Consecutive theorem shards grouped until a group holds about group_size theorems."""
    sizes_file = store / "theorem_sizes.json"
    shards = _store_shards(store)
    sizes = json.loads(sizes_file.read_text()) if sizes_file.exists() else {}
    if set(sizes) != set(shards):
        sizes = {s: _count_lines(store / f"{s}.theorems.jsonl.gz") for s in shards}
        sizes_file.write_text(json.dumps(sizes))
    groups, cur, n = [], [], 0
    for s in shards:
        cur.append(s)
        n += sizes[s]
        if n >= group_size:
            groups.append(cur)
            cur, n = [], 0
    if cur:
        groups.append(cur)
    return groups


def _read(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


_R: dict = {}
_POP = getattr(np, "bitwise_count", None)


def _popcount(a):
    """Set bits per row of a uint64 array of shape (..., words)."""
    if _POP is not None:
        return _POP(a).sum(axis=-1).astype(np.int64)
    return np.unpackbits(np.ascontiguousarray(a).view(np.uint8), axis=-1).sum(axis=-1).astype(np.int64)


def _mask(words, cidx, nw):
    m = [0] * nw
    for w in words:
        j = cidx.get(w)
        if j is not None:
            m[j >> 6] |= 1 << (j & 63)
    return np.array(m, np.uint64)


def _load_group(store: Path, group: list, common: list) -> dict:
    """The arrays of one theorem group: an inverted index over the non-common words (CSR: post, indptr),
    a bit mask of the common words per theorem, sizes, years, papers."""
    cidx = {w: k for k, w in enumerate(common)}
    nw = max(1, (len(common) + 63) // 64)
    keys, cats, snips, pids, years, sizes, W, TH, masks = [], [], [], [], [], [], [], [], []
    vocab, pid = {}, {}
    for s in group:
        for r in _read(store / f"{s}.theorems.jsonl.gz"):
            i = len(keys)
            words = r["x"].split()
            keys.append(r["k"]); cats.append(r["c"]); snips.append(r["s"]); years.append(r["y"])
            pids.append(pid.setdefault(r["p"], len(pid))); sizes.append(len(words))
            m = [0] * nw
            for w in words:
                j = cidx.get(w)
                if j is not None:
                    m[j >> 6] |= 1 << (j & 63)
                else:
                    W.append(vocab.setdefault(w, len(vocab))); TH.append(i)
            masks.append(m)
    n = len(keys)
    if not n:
        return {"n": 0}
    W = np.array(W, np.int64)
    post = np.array(TH, np.int32)[np.argsort(W, kind="stable")]
    indptr = np.concatenate([[0], np.cumsum(np.bincount(W, minlength=len(vocab)))])
    masks = np.array(masks, np.uint64).reshape(n, nw)
    tcc = _popcount(masks)
    sizes = np.array(sizes, np.int64)
    return {"n": n, "keys": keys, "cats": cats, "snips": snips, "pid": pid, "vocab": vocab, "cidx": cidx,
            "nw": nw, "post": post, "indptr": indptr, "masks": masks, "tcc": tcc, "size": sizes,
            "content": sizes - tcc, "year": np.array(years, np.int64), "tpid": np.array(pids, np.int64),
            "max_year": max(years)}


def _topk(idx, score, keys, k):
    """The k entries of idx with the largest score, ties by theorem key (sweep_open's order)."""
    if len(idx) > k:
        thr = np.partition(score, -k)[-k]
        sel = score >= thr
        idx, score = idx[sel], score[sel]
    order = sorted(zip((-score).tolist(), [keys[i] for i in idx.tolist()], idx.tolist()))[:k]
    return [o[2] for o in order]


def _score_problem_arr(r, g, tau, tau_c, min_shared, top_k):
    """Rows for one problem against the group g. Kept: Jaccard over all words >= tau (top_k by it), and,
    with tau_c > 0, content Jaccard >= tau_c with at least min_shared shared content words (top_k by it)."""
    words = r["x"].split()
    vocab, cidx = g["vocab"], g["cidx"]
    ids = [vocab[w] for w in words if w not in cidx and w in vocab]
    if not ids:
        return []
    post, indptr = g["post"], g["indptr"]
    cnt = np.bincount(np.concatenate([post[indptr[i]:indptr[i + 1]] for i in ids]), minlength=g["n"])
    cand = np.flatnonzero(cnt)
    ok = (g["tpid"][cand] != g["pid"].get(r["p"], -1)) & (g["year"][cand] >= r["y"])
    cand = cand[ok]
    if not len(cand):
        return []
    m = cnt[cand]
    ps = len(words)
    pm = _mask(words, cidx, g["nw"])
    pc = int(_popcount(pm))
    pn = ps - pc                                          # the problem's content words
    tn = g["content"][cand]
    jc = m / np.maximum(pn + tn - m, 1)
    cmax = np.minimum(pc, g["tcc"][cand])
    keep = (m + cmax) / (ps + g["size"][cand] - m - cmax) >= tau        # can still reach tau
    if tau_c > 0:
        keep |= (jc >= tau_c) & (m >= min_shared)
    cand, m, jc, tn = cand[keep], m[keep], jc[keep], tn[keep]
    if not len(cand):
        return []
    inter = m + _popcount(g["masks"][cand] & pm)
    j = inter / (ps + g["size"][cand] - inter)
    sa = j >= tau
    pos = np.arange(len(cand))
    chosen = _topk(pos[sa], j[sa], [g["keys"][i] for i in cand.tolist()], top_k) if sa.any() else []
    if tau_c > 0:
        sc = (jc >= tau_c) & (m >= min_shared)
        if sc.any():
            keys_local = [g["keys"][i] for i in cand.tolist()]
            chosen = list(dict.fromkeys(chosen + _topk(pos[sc], jc[sc], keys_local, top_k)))
    rows = []
    for q in chosen:
        ti = int(cand[q])
        tc = g["cats"][ti]
        rows.append((f"{j[q]:.6f}", r["k"], r["c"], r["t"], g["keys"][ti], tc,
                     int(bool(r["c"] and tc and r["c"] != tc)), r["s"], g["snips"][ti],
                     f"{jc[q]:.6f}", int(m[q]), pn, int(tn[q]), r["y"], int(g["year"][ti])))
    return rows


def _score_chunk(chunk):
    g, a = _R["g"], _R["a"]
    rows = []
    for r in chunk:
        rows.extend(_score_problem_arr(r, g, a.min_score, a.tau_c, a.min_shared, a.top_k))
    return len(chunk), rows


def _rank_group(store: Path, out: Path, group: list, a) -> None:
    name = group[0] if len(group) == 1 else f"{group[0]}_{group[-1]}"
    done = out / f"{name}.done.json"
    if done.exists() and not a.force:
        log(f"rank {name}: done already")
        return
    t0 = time.time()
    cf = store / "common_tokens.json"
    if not cf.exists():
        raise SystemExit(f"{cf} is missing: run `sweep_full.py df --store {store}` first")
    g = _load_group(store, group, json.loads(cf.read_text())["tokens"])
    if not g["n"]:
        done.write_text(json.dumps({"group": name, "theorems": 0, "problems": 0, "rows": 0}))
        return
    _R.update(g=g, a=a)
    log(f"rank {name}: {g['n']} theorems (years to {g['max_year']}), {len(g['post'])} postings, "
        f"index in {time.time() - t0:.0f}s")
    n_prob = n_rows = 0
    tmp = out / f".tmp.{name}.csv.gz"
    with mp.get_context("fork").Pool(a.workers) as pool, gzip.open(tmp, "wt", encoding="utf-8", newline="",
                                                                   compresslevel=4) as fh:
        w = csv.writer(fh)
        for s in _store_shards(store):
            if int(s[:4]) > g["max_year"]:                # the year gate: no theorem here is late enough
                continue
            chunk, chunks = [], []
            for r in _read(store / f"{s}.problems.jsonl.gz"):
                if a.problem_mod > 1 and zlib.crc32(r["k"].encode()) % a.problem_mod != a.problem_rem:
                    continue
                chunk.append(r)
                if len(chunk) == 256:
                    chunks.append(chunk)
                    chunk = []
            if chunk:
                chunks.append(chunk)
            for n, rows in pool.imap_unordered(_score_chunk, chunks):
                n_prob += n
                n_rows += len(rows)
                w.writerows(rows)
    os.replace(tmp, out / f"{name}.csv.gz")
    sec = time.time() - t0
    done.write_text(json.dumps({"group": name, "shards": group, "theorems": g["n"], "problems": n_prob,
                                "rows": n_rows, "seconds": round(sec, 1), "workers": a.workers,
                                "min_score": a.min_score, "tau_c": a.tau_c, "min_shared": a.min_shared}))
    log(f"rank {name}: {n_prob} problems -> {n_rows} rows in {sec:.0f}s")


def cmd_rank(a):
    store, out = Path(a.store), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    groups = _groups(store, a.group_size)
    if a.list:
        for i, g in enumerate(groups):
            print(i, g[0], g[-1], len(g))
        return
    mine = groups[a.task::a.ntasks]
    log(f"rank: {len(groups)} groups, this task {len(mine)}; workers {a.workers}, problems "
        f"{'all' if a.problem_mod <= 1 else f'1/{a.problem_mod}'}")
    for g in mine:
        _rank_group(store, out, g, a)


# ── merge ─────────────────────────────────────────────────────────────────────────────────────────────
class _Rev(str):
    """A theorem key that orders in reverse, so a heap keeps the smaller key on ties (sweep_open's tie rule)."""
    def __lt__(self, o):
        return str.__gt__(self, o)

    def __gt__(self, o):
        return str.__lt__(self, o)


def _best(rows, col, k):
    """The k rows with the largest float in column col, ties to the smaller theorem key."""
    h = []
    for row in rows:
        item = (float(row[col]), _Rev(row[4]), id(row), row)
        if len(h) < k:
            heapq.heappush(h, item)
        elif item > h[0]:
            heapq.heapreplace(h, item)
    return [it[3] for it in h]


def cmd_merge(a):
    """Per problem, the top-k theorems over all groups (by score; with --by-content also the top-k by content
    score). Rows are routed to buckets by problem key, so memory is one bucket. Writes
      <out>/pairs/part-NNN.csv.gz   every kept row (all columns)
      <out>/sweep.csv               the rows with score >= --csv-min in sweep_open's order (its nine columns
                                    first), which triage_open.py reads
      <out>/category_matrix.csv     pair counts by problem category x theorem category x score band
      <out>/merge.json              totals"""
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
    log(f"merge: {n_in} rows in {len(files)} files routed to {B} buckets")
    cats_all = {}
    if a.cats_all:
        with gzip.open(a.cats_all, "rt", encoding="utf-8") as fh:
            for line in fh:
                k, _, v = line.rstrip("\n").partition("\t")
                cats_all[k] = v
    matrix, matrix_c = collections.Counter(), collections.Counter()
    top, n_out, n_prob = [], 0, 0
    for b in range(B):
        per = collections.defaultdict(list)
        bf = out / f".bucket-{b:03d}.csv.gz"
        with gzip.open(bf, "rt", encoding="utf-8", newline="") as fh:
            for row in csv.reader(fh):
                per[row[1]].append(row)
        rows = []
        for pk, rs in per.items():
            keep = _best(rs, 0, a.top_k)
            if a.by_content:
                seen = {id(r) for r in keep}
                keep += [r for r in _best(rs, 9, a.top_k) if id(r) not in seen]
            rows.extend(keep)
        n_prob += len(per)
        rows.sort(key=lambda r: (-float(r[0]), r[1], r[4]))
        with gzip.open(out / "pairs" / f"part-{b:03d}.csv.gz", "wt", encoding="utf-8", newline="",
                       compresslevel=4) as fh:
            w = csv.writer(fh)
            w.writerow(CSV_HEAD + CSV_MORE + (CSV_CATS if cats_all else []))
            for r in rows:
                sc, jc = float(r[0]), float(r[9])
                matrix[(r[2], r[5], min(int(sc * 10), 9))] += 1
                matrix_c[(r[2], r[5], min(int(jc * 10), 9))] += 1
                o = [f"{sc:.3f}"] + r[1:9] + [f"{jc:.3f}"] + r[10:]
                if cats_all:
                    o += [cats_all.get(r[1].split("::")[0], ""), cats_all.get(r[4].split("::")[0], "")]
                w.writerow(o)
                if sc >= a.csv_min:
                    top.append((sc, o))
        n_out += len(rows)
        os.remove(bf)
    top.sort(key=lambda t: (-t[0], t[1][1], t[1][4]))
    with (out / "sweep.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_HEAD + CSV_MORE + (CSV_CATS if cats_all else []))
        w.writerows(o for _, o in top)
    with (out / "category_matrix.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["problem_cat", "theorem_cat", "band_low", "pairs_by_score", "pairs_by_content_score"])
        for k in sorted(set(matrix) | set(matrix_c)):
            w.writerow([k[0], k[1], f"{k[2] / 10:.1f}", matrix.get(k, 0), matrix_c.get(k, 0)])
    (out / "merge.json").write_text(json.dumps({"rows_in": n_in, "rows_out": n_out, "problems": n_prob,
                                                "sweep_csv_rows": len(top), "csv_min": a.csv_min,
                                                "top_k": a.top_k, "by_content": a.by_content}))
    log(f"merge: {n_out} rows for {n_prob} problems -> {out}/pairs; {len(top)} rows (score >= {a.csv_min}) "
        f"-> {out}/sweep.csv; category matrix {len(matrix)} cells")


def cmd_nodes(a):
    """Problem and theorem nodes by primary category and year, from the store: <out> (csv)."""
    store = Path(a.store)
    c = collections.Counter()
    for kind in ("problems", "theorems"):
        for f in sorted(store.glob(f"*.{kind}.jsonl.gz")):
            for r in _read(f):
                c[(r["c"], r["y"], r["t"])] += 1
    papers = collections.Counter()
    for f in sorted(store.glob("*.counts.json")):
        d = json.loads(f.read_text())
        for k, v in d.get("by_category", {}).items():
            papers[(k, int(d["shard"][:4]))] += v
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "year", "what", "count"])
        for (cat, y), v in sorted(papers.items()):
            w.writerow([cat, y, "papers (by archive month)", v])
        for (cat, y, t), v in sorted(c.items()):
            w.writerow([cat, y, t, v])
    log(f"nodes: {len(c)} (category, year, type) cells -> {a.out}")


# ── stats ─────────────────────────────────────────────────────────────────────────────────────────────
def cmd_stats(a):
    store = Path(a.store)
    tot, cats, years = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    for f in sorted(store.glob("*.counts.json")):
        d = json.loads(f.read_text())
        for k, v in d.items():
            if isinstance(v, (int, float)) and k != "seconds":
                tot[k] += v
                years[d["shard"][:4]][k] += v
        cats.update(d.get("by_category", {}))
    print(f"store {store}: papers {tot['papers']:,}  nodes {tot['nodes']:,}  problems {tot['problems']:,}  "
          f"theorems {tot['theorems']:,}")
    print("  node types kept:", {k[5:]: v for k, v in sorted(tot.items()) if k.startswith("type:")})
    if tot["papers"]:
        print(f"  per paper: problems {tot['problems'] / tot['papers']:.2f}, theorems "
              f"{tot['theorems'] / tot['papers']:.1f}")
    print("  year   papers  problems  theorems")
    for y in sorted(years):
        c = years[y]
        print(f"  {y}  {c['papers']:>7,}  {c['problems']:>8,}  {c['theorems']:>9,}")
    print("  top categories:", ", ".join(f"{k} {v:,}" for k, v in cats.most_common(15)))
    if not a.sweep:
        return
    hist, per, cross, n = collections.Counter(), collections.Counter(), 0, 0
    with open(a.sweep, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            n += 1
            s = float(row["score"])
            hist[min(int(s * 10), 9)] += 1
            per[row["problem_key"]] += 1
            cross += row["cross_category"] == "1"
    print(f"sweep {a.sweep}: {n:,} pairs, {len(per):,} problems with a candidate"
          + (f" ({100 * len(per) / tot['problems']:.1f}% of problems)" if tot["problems"] else "")
          + f", cross-category {100 * cross / max(n, 1):.1f}%")
    print("  score     pairs")
    for b in range(1, 10):
        print(f"  {b / 10:.1f}-{(b + 1) / 10:.1f}  {hist[b]:>8,}")
    k = collections.Counter(per.values())
    print("  candidates per problem (count: problems):", dict(sorted(k.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("cats"); p.add_argument("--snapshot", required=True); p.add_argument("--out", required=True)
    p.add_argument("--out-all", default=None, help="also write id -> every listed category")
    p = sub.add_parser("extract")
    p.add_argument("--root", required=True); p.add_argument("--store", required=True)
    p.add_argument("--cats", default=None, help="id -> category table (cats subcommand) for day archives")
    p.add_argument("--task", type=int, default=0); p.add_argument("--ntasks", type=int, default=1)
    p.add_argument("--sample-every", type=int, default=1, help="keep every n-th day archive")
    p.add_argument("--sample-offset", type=int, default=0)
    p.add_argument("--include-problem", action="store_true", help="also query the generic `problem` type")
    p.add_argument("--min-words", type=int, default=6)
    p.add_argument("--workers", type=int, default=_compute_workers()); p.add_argument("--force", action="store_true")
    p = sub.add_parser("df")
    p.add_argument("--store", required=True); p.add_argument("--df-frac", type=float, default=0.02)
    p.add_argument("--every", type=int, default=1, help="count every n-th theorem (20 is enough at full scale)")
    p = sub.add_parser("rank")
    p.add_argument("--store", required=True); p.add_argument("--out", required=True)
    p.add_argument("--task", type=int, default=0); p.add_argument("--ntasks", type=int, default=1)
    p.add_argument("--group-size", type=int, default=400_000, help="theorems per group (one index in memory)")
    p.add_argument("--top-k", type=int, default=20); p.add_argument("--min-score", type=float, default=0.10)
    p.add_argument("--tau-c", type=float, default=0.0,
                   help="also keep pairs with content Jaccard >= this (0 = off, sweep_open's output)")
    p.add_argument("--min-shared", type=int, default=3, help="shared content words needed for --tau-c")
    p.add_argument("--problem-mod", type=int, default=1, help="score only problems with crc32(key) %% mod == rem")
    p.add_argument("--problem-rem", type=int, default=0)
    p.add_argument("--workers", type=int, default=_compute_workers())
    p.add_argument("--list", action="store_true", help="print the groups and exit")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("merge")
    p.add_argument("--rank", required=True); p.add_argument("--out", required=True, help="output directory")
    p.add_argument("--top-k", type=int, default=20); p.add_argument("--buckets", type=int, default=1)
    p.add_argument("--by-content", action="store_true", help="also keep the top-k by content score")
    p.add_argument("--csv-min", type=float, default=0.0, help="score needed for a row to enter sweep.csv")
    p.add_argument("--cats-all", default=None, help="id -> every listed category (cats --out-all)")
    p = sub.add_parser("nodes"); p.add_argument("--store", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("stats")
    p.add_argument("--store", required=True); p.add_argument("--sweep", default=None)
    a = ap.parse_args()
    {"cats": cmd_cats, "extract": cmd_extract, "df": cmd_df, "rank": cmd_rank, "merge": cmd_merge, "nodes": cmd_nodes, "stats": cmd_stats}[a.cmd](a)


if __name__ == "__main__":
    main()
