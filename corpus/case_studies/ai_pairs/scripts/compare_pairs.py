#!/usr/bin/env python3
"""Paired comparison of AI-written and human-written papers on the same question, from their v7 LLM graphs.
Reads ../pairs.csv plus the three earlier cases (Huang / OAI-132, OAI-156, OAI-165). Writes ../pairs_metrics.csv and
../pairs_summary.json. Usage: python3 compare_pairs.py"""
import csv, json, os, sys, collections, subprocess, statistics as st
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))   # the repository root
H = REPO + "/corpus/case_studies/ai_pairs"
sys.path.insert(0, REPO + "/src")
RES = {"theorem", "lemma", "proposition", "corollary", "claim"}; L2 = {"proof_step", "algorithm_step"}
DEP = {"uses", "generalizes", "specializes"}
EXTRA = [  # pair, side, slug, json, tex
    (0, "ai", "openai_132_sensitivity_separation", REPO + "/corpus/case_studies/ai/openai_132_sensitivity_separation/openai_132_sensitivity_separation.json", REPO + "/corpus/case_studies/ai/openai_132_sensitivity_separation/paper.tex"),
    (0, "human", "huang_2019", REPO + "/corpus/silver/opus-5.5__v7_cases/huang_2019.json", REPO + "/corpus/case_studies/huang_2019/paper.tex"),
    (1, "ai", "openai_156_borsuk_nine", REPO + "/corpus/case_studies/ai/openai_156_borsuk_nine/openai_156_borsuk_nine.json", REPO + "/corpus/case_studies/ai/openai_156_borsuk_nine/arxiv_src/main.tex"),
    (2, "ai", "openai_165_zarankiewicz_bipartite", REPO + "/corpus/case_studies/ai/openai_165_zarankiewicz_bipartite/openai_165_zarankiewicz_bipartite.json", REPO + "/corpus/case_studies/ai/openai_165_zarankiewicz_bipartite/paper.tex"),
]


def src_len(tex):
    from latex_facts import read_tex
    try:
        r = read_tex(tex); return len(r if isinstance(r, str) else r.get("source", ""))
    except Exception:
        return len(open(tex, encoding="utf-8", errors="replace").read())


def metrics(path, tex):
    d = json.load(open(path)); N = {n["id"]: n for n in d["nodes"]}; E = d["edges"]
    own = lambda n: (n.get("origin") or "paper") != "external"
    l1 = [n for n in N.values() if n["type"] not in L2]
    res_own = [n for n in l1 if n["type"] in RES and own(n)]; res_ext = [n for n in l1 if n["type"] in RES and not own(n)]
    def_own = [n for n in l1 if n["type"] == "definition" and own(n)]; def_ext = [n for n in l1 if n["type"] == "definition" and not own(n)]
    proofs = [n for n in l1 if n["type"] == "proof"]; steps = [n for n in N.values() if n["type"] == "proof_step"]
    inc = collections.defaultdict(set); kids = collections.defaultdict(set)
    for e in E:
        if e["source"] in N and e["target"] in N and (e["type"] in DEP or e["type"] == "proves"): inc[e["target"]].add(e["source"])
    for n in N.values():
        if n.get("parent_id") in N: kids[n["parent_id"]].add(n["id"])
    def closure(r):
        seen, st_ = set(), [r]
        while st_:
            x = st_.pop()
            for y in inc[x] | kids[x]:
                if y not in seen: seen.add(y); st_.append(y)
        return seen
    mains = [n for n in l1 if n["type"] in RES and n.get("main")] or res_own[:1]
    cl = set().union(*[closure(m["id"]) for m in mains]) if mains else set()
    c = lambda t, o: sum(1 for i in cl if (N[i]["type"] in t) and own(N[i]) == o)
    # depth over Level-1 dependency edges
    pre = collections.defaultdict(set)
    for e in E:
        if e["type"] in DEP and e["source"] in N and e["target"] in N and N[e["source"]]["type"] not in L2 and N[e["target"]]["type"] not in L2:
            pre[e["target"]].add(e["source"])
    memo = {}
    def dep(i, stack=()):
        if i in memo: return memo[i]
        if i in stack: return 0
        memo[i] = 1 + max([dep(j, stack + (i,)) for j in pre[i]] or [0]); return memo[i]
    depth = max([dep(n["id"]) for n in l1] or [0])
    basis = collections.Counter(e.get("basis") or "none" for e in E if e["type"] in DEP); nb = sum(basis.values()) or 1
    chars = src_len(tex); k = chars / 10000
    words = lambda n: len((n.get("statement") or "").split())
    return dict(chars=chars, nodes_l1=len(l1), results_own=len(res_own), results_ext=len(res_ext), defs_own=len(def_own), defs_ext=len(def_ext),
                proofs=len(proofs), steps=len(steps), equations=sum(1 for n in l1 if n["type"] == "equation"), remarks=sum(1 for n in l1 if n["type"] == "remark"),
                edges=len(E), depth=depth,
                nodes_per10k=round(len(l1) / k, 1), defs_own_per10k=round(len(def_own) / k, 2), defs_own_per_result=round(len(def_own) / max(1, len(res_own)), 2),
                ext_result_share=round(len(res_ext) / max(1, len(res_own) + len(res_ext)), 2), steps_per_proof=round(len(steps) / max(1, len(proofs)), 1),
                edges_per_node=round(len(E) / max(1, len(N)), 2), ref_share=round(basis["ref"] / nb, 2), inferred_share=round(basis["inferred"] / nb, 2), term_share=round(basis["term"] / nb, 2),
                proof_words_median=int(st.median([words(n) for n in proofs]) if proofs else 0),
                result_words_median=int(st.median([words(n) for n in res_own]) if res_own else 0),
                n_main=len(mains), main_res_own=c(RES, True), main_res_ext=c(RES, False), main_defs_own=c({"definition"}, True), main_defs_ext=c({"definition"}, False),
                nonformal=sum(1 for n in N.values() if n.get("rigor") and n.get("rigor") != "formal"))


rows = [(int(r["pair"]), r["side"], r["slug"], f"{H}/{r['slug']}/{r['slug']}.json", f"{H}/{r['slug']}/arxiv_src/{r['main_tex']}") for r in csv.DictReader(open(H + "/pairs.csv"))] + EXTRA
out = []
for pair, side, slug, js, tex in sorted(rows):
    if not os.path.exists(js): print("MISSING", slug); continue
    out.append(dict(pair=pair, side=side, slug=slug, **metrics(js, tex)))
keys = list(out[0])
csv.DictWriter(open(H + "/pairs_metrics.csv", "w", newline=""), keys).writeheader(); w = csv.DictWriter(open(H + "/pairs_metrics.csv", "a", newline=""), keys); w.writerows(out)
by = collections.defaultdict(dict)
for r in out: by[r["pair"]][r["side"]] = r
summ = {}
for k in keys[3:]:
    diffs = [(p, by[p]["ai"][k], by[p]["human"][k]) for p in sorted(by) if len(by[p]) == 2]
    up = sum(a > h for _, a, h in diffs); dn = sum(a < h for _, a, h in diffs)
    summ[k] = dict(ai_higher=up, human_higher=dn, ties=len(diffs) - up - dn, ai_median=st.median([a for _, a, _ in diffs]), human_median=st.median([h for _, _, h in diffs]))
    print(f"{k:22s} AI>H {up:2d}  H>AI {dn:2d}   median AI {summ[k]['ai_median']:<8} human {summ[k]['human_median']}")
json.dump(summ, open(H + "/pairs_summary.json", "w"), indent=1)
