"""Merge the two author-diagram surveys into one table, one row per arXiv paper (preliminary)."""
import csv, glob, json, os, re
B = os.environ.get("DIAGRAM_SURVEY_TMP", "/tmp/claude-1000/")   # folder of the two local survey folders
base = lambda i: re.sub(r"v\d+$", "", (i or "").strip())
CLS = {"a": "results", "b": "sections", "c": "flowchart", "d": "false_positive"}

verd = {}                                            # cluster agent verdicts
for f in sorted(glob.glob(B + "diagram_survey_cluster/verdicts*.tsv")):
    for line in open(f):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2 and p[1].strip() in CLS:
            verd[base(p[0])] = (p[1].strip(), p[2] if len(p) > 2 else "", p[3] if len(p) > 3 else "")

best = {}                                            # cluster: best-scoring figure per judged paper
for line in open(B + "diagram_survey_cluster/candidates.jsonl"):
    r = json.loads(line)
    k = base(r.get("arxiv_id"))
    if k in verd and (k not in best or r["score"] > best[k]["score"]):
        best[k] = r

pc = {}                                              # paperclip agent
for line in open(B + "diagram_survey/candidates.jsonl"):
    r = json.loads(line)
    if r.get("verdict") in ("yes", "maybe", "no"):
        pc[r["base_id"]] = r

rows = []
for k in set(verd) | set(pc):
    c, b, p = verd.get(k), best.get(k, {}), pc.get(k, {})
    cv = CLS[c[0]] if c else ""
    pv = p.get("verdict", "")
    ok_c, ok_p = cv in ("results", "sections"), pv == "yes"
    if not (ok_c or ok_p or pv == "maybe"):
        continue
    agree = "both" if ok_c and ok_p else ("cluster_only" if ok_c else "paperclip_only")
    if c and not ok_c and ok_p: agree = "DISAGREE(cluster:%s)" % cv
    if p and not ok_p and ok_c: agree = "DISAGREE(paperclip:%s)" % pv
    rows.append({
        "arxiv_id": k, "title": b.get("title") or p.get("title", ""), "year": b.get("year") or p.get("year", ""),
        "primary_category": b.get("primary_category") or p.get("primary_category", ""),
        "in_100k": b.get("in_100k", p.get("in_100k", "")),
        "granularity": cv if ok_c else p.get("granularity", ""),
        "origin_format": b.get("kind") or p.get("origin_format", ""),
        "n_nodes": b.get("nodes", p.get("n_nodes", "")), "n_edges": b.get("edges", p.get("n_edges", "")),
        "n_ref_nodes": (b.get("ref_res_nodes", 0) + b.get("ref_sec_nodes", 0)) if b else p.get("n_ref_nodes", ""),
        "found_by": agree, "paperclip_verdict": pv, "cluster_class": cv,
        "verified_how": "caption_only" if (b.get("kind") == "image" or p.get("origin_format", "").startswith("image")) else "caption+source_snippet",
        "possibly_ai": "yes" if "possibly_ai" in str(p.get("provenance_guess", "")) else "",
        "caption": re.sub(r"\s+", " ", (b.get("caption") or p.get("evidence") or ""))[:300],
        "note": (c[2] if c else "") or p.get("notes", ""),
    })
order = {"both": 0}
rows.sort(key=lambda r: (order.get(r["found_by"], 1), r["granularity"] != "results", -int(r["n_ref_nodes"] or 0)))
out = B + "gold_collection/author_diagrams_merged_prelim.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
print(len(rows), Counter(r["found_by"].split("(")[0] for r in rows), Counter(r["granularity"] for r in rows))
print("in_100k:", Counter(str(r["in_100k"]) for r in rows))
print("format:", Counter(r["origin_format"] for r in rows).most_common(8))
