#!/usr/bin/env python3
"""Merge scan outputs incrementally -> candidates.jsonl (+ progress stats)."""
import os, json, glob, csv, re, sys
from _paths import survey_dir, arxiv_data_dir          # environment variables, or src/config.py
W = survey_dir()
A = arxiv_data_dir()
MATHY = re.compile(r"^(math\.|math-ph|cs\.(LO|CC|DM|DS|FL|IT|GT|CG|SC|PL)|stat\.TH|nlin\.(SI|CD)|quant-ph|hep-th|gr-qc|cond-mat\.stat)")

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
months = [l.strip() for l in open(f"{W}/months.txt") if l.strip()]
done_months = 0; papers = 0; with_tex = 0; secs = 0.0; days_done = 0
recs = []
for m in months:
    od = f"{W}/{OUT}/{m.replace('/', '_')}"
    if os.path.exists(f"{od}/stats.json"):
        done_months += 1
    for df in glob.glob(f"{od}/*.done"):
        try:
            st = json.load(open(df))
        except Exception:
            continue
        days_done += 1
        papers += st.get("papers", 0); with_tex += st.get("with_tex", 0); secs += st.get("secs", 0)
        jf = df[:-5] + ".jsonl"
        if os.path.exists(jf):
            for line in open(jf, errors="replace"):
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if "score" in r:
                    recs.append(r)

rr = f"{W}/{OUT}_timeouts/rerun.jsonl"
if os.path.exists(rr):
    for line in open(rr, errors="replace"):
        try:
            r = json.loads(line)
        except Exception:
            continue
        if "score" in r:
            recs.append(r)

ids100 = set()
with open(f"{A}/sampled_100k_papers.csv") as f:
    for row in csv.DictReader(f):
        ids100.add(row["paper_id"].strip())

need = set(r["arxiv_id"] for r in recs)
meta = {}
mp = f"{W}/meta.tsv"
if os.path.exists(mp):
    with open(mp, errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 4 and p[0] in need:
                meta[p[0]] = (p[1], p[2], p[3])

def rescore(r):
    s = r["score"]
    hits = r["cap_strong"] + r["ctx_strong"] + r["figref_strong"]
    if hits and all(re.match(r"^\^proof (tree|graph)", h) or h.startswith("~") for h in hits) and any("proof tree" in h or "proof graph" in h for h in hits):
        s -= 3
    if r["kind"] == "array" and (r["nodes"] > 40 or r["edges"] < 2):
        s -= 5
    pc = r.get("primary_category") or ""
    if MATHY.match(pc):
        s += 1.5
    elif pc and not any(not h.startswith("~") for h in hits) and r["ref_res_nodes"] + r["ref_sec_nodes"] + r["thm_named_nodes"] < 2:
        s -= 1.5
    return round(s, 2)

seen = set(); dedup = []
for r in recs:
    key = (r["versioned_id"], r["kind"], r["caption"][:200], r["nodes"], r["edges"], r["src_snip"][:300])
    if key in seen:
        continue
    seen.add(key); dedup.append(r)
recs = dedup
best = {}
for r in recs:
    pc, cats, title = meta.get(r["arxiv_id"], ("", "", ""))
    r["primary_category"] = pc; r["categories"] = cats; r["title"] = title
    r["in_100k"] = r["arxiv_id"] in ids100
    r["mathy"] = bool(MATHY.match(pc)) if pc else None
    r["raw_score"] = r["score"]; r["score"] = rescore(r)
    best[r["arxiv_id"]] = max(best.get(r["arxiv_id"], -99), r["score"])
recs.sort(key=lambda r: (-r["score"], r["arxiv_id"]))
with open(f"{W}/candidates.jsonl.tmp", "w") as fo:
    for r in recs:
        fo.write(json.dumps(r, ensure_ascii=False) + "\n")
os.replace(f"{W}/candidates.jsonl.tmp", f"{W}/candidates.jsonl")

def tier(s):
    return "T1" if s >= 12 else "T2" if s >= 8 else "T3" if s >= 5 else "T4"
tiers = {}
for a, s in best.items():
    tiers[tier(s)] = tiers.get(tier(s), 0) + 1
stats = {"months_done": done_months, "months_total": len(months), "days_done": days_done, "papers_listed": papers,
         "papers_with_tex": with_tex, "cpu_secs": round(secs), "papers_per_sec_core": round(with_tex / secs, 1) if secs else None,
         "figs": len(recs), "papers_with_candidates": len(best), "paper_tiers": tiers,
         "papers_mathy": sum(1 for a in best if MATHY.match(meta.get(a, ("",))[0] or "x")),
         "in_100k_papers": sum(1 for a in best if a in ids100), "meta_found": len(meta)}
json.dump(stats, open(f"{W}/merge_stats.json", "w"), indent=1)
print(json.dumps(stats))
