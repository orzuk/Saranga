#!/usr/bin/env python3
"""Build final deliverables on the cluster.
Inputs: candidates.jsonl (merged), verdicts*.tsv (uploaded), gold_author_diagrams/<id>/{figure,graph_tikz}.json
Outputs (in final/): candidates.jsonl (+tier), verified.csv, verified.jsonl (shared schema), stage7_stats.json
"""
import os, re, json, csv, glob, collections, sys
from _paths import survey_dir, gold_dir, arxiv_data_dir   # environment variables, or src/config.py
W = survey_dir()
G = gold_dir()
OUT = f"{W}/final"
os.makedirs(OUT, exist_ok=True)
USED = re.compile(r"used (in|to|for)|depends? on|relies on|rely on|depend on")


def tier(r):
    cap = r['cap_strong'] + r['figref_strong']; ctx = r['ctx_strong']
    dep = lambda L: [h for h in L if h[0] not in '~^']
    st = lambda L: [h for h in L if h[0] == '^']
    mid = lambda L: [h for h in L if h[0] == '~']
    ref = r['ref_res_nodes'] + r['ref_sec_nodes'] + r['thm_named_nodes']
    img = r['kind'] == 'image'
    strongcap = bool(dep(cap) or st(cap)); strongctx = bool(dep(ctx))
    cd = any(k in r['kind'] for k in ('tikzcd', 'xymatrix', 'xy', 'CD', 'diagram', 'psmatrix'))
    if not img and ref >= 2 and (strongcap or strongctx): return 'Q1'
    if not img and ref >= 2 and mid(cap + ctx): return 'Q2'
    if img and (dep(cap) or st(cap)):
        return 'Q3b' if all(USED.search(h) for h in dep(cap) + st(cap)) else 'Q3a'
    if not img and ref >= 3 and r['edges'] >= 2: return 'Q4cd' if cd else 'Q4'
    if not img and (strongcap or strongctx): return 'Q5'
    return 'Q6'


def safe(v):
    return v.replace('/', '_')


V = {}
for fn in sorted(glob.glob(f"{W}/verdicts*.tsv")):
    for l in open(fn):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 2:
            V[p[0]] = {"class": p[1], "gran": p[2] if len(p) > 2 and p[2] in ("results", "sections", "mixed", "concepts", "other") else "", "note": p[3] if len(p) > 3 else ""}

recs = [json.loads(l) for l in open(f"{W}/candidates.jsonl")]
best = {}
for r in recs:
    r['tier'] = tier(r)
    if r['arxiv_id'] not in best or r['score'] > best[r['arxiv_id']]['score']:
        best[r['arxiv_id']] = r
with open(f"{OUT}/candidates.jsonl", "w") as fo:
    for r in recs:
        r2 = dict(r); r2['verified_class'] = V.get(r['arxiv_id'], {}).get('class')
        fo.write(json.dumps(r2, ensure_ascii=False) + "\n")


def stage7(vid):
    d = os.path.join(G, safe(vid))
    info = {"fetched": False}
    fj = os.path.join(d, "figure.json")
    if os.path.exists(fj):
        try:
            fd = json.load(open(fj))
        except Exception:
            fd = {}
        info["fetched"] = True
        info["status"] = fd.get("status")
        figs = [f for f in fd.get("figures", []) if f.get("found")]
        info["found"] = bool(figs)
        exts = []
        for f in figs[:1]:
            for g in f.get("graphics", []):
                for fl in g.get("files", []):
                    exts.append(fl.rsplit(".", 1)[-1].lower())
        info["img_ext"] = exts[0] if exts else None
        info["pngs"] = sorted(os.path.basename(p) for p in glob.glob(os.path.join(d, "*.png")))
    gj = os.path.join(d, "graph_tikz.json")
    if os.path.exists(gj):
        try:
            g = json.load(open(gj))
            bg = max(g, key=lambda x: (len(x["edges"]) > 0, len(x["nodes"])))
            info["graph"] = {"format": bg["format"], "n_nodes": len(bg["nodes"]), "n_edges": len(bg["edges"]),
                             "n_ref_nodes": sum(1 for n in bg["nodes"] if n.get("refs"))}
        except Exception:
            pass
    info["location"] = d if os.path.isdir(d) else None
    return info


def origin_format(r, s7):
    k = r['kind']
    if k == 'image':
        e = (s7.get('img_ext') or '')
        return {'pdf': 'image_pdf', 'png': 'image_png', 'jpg': 'image_png', 'jpeg': 'image_png', 'eps': 'image_eps', 'ps': 'image_eps'}.get(e, 'other')
    if 'tikzcd' in k: return 'tikzcd'
    if any(x in k for x in ('xymatrix', 'xy', 'diagram', 'CD')): return 'xy'
    if 'tikz' in k or 'forest' in k: return 'tikz'
    if 'pstricks' in k or 'psmatrix' in k: return 'pstricks'
    return 'other'


def edge_sem(r):
    t = (r['caption'] + ' ' + ' '.join(r['cap_strong'] + r['figref_strong'] + r['ctx_strong'])).lower()
    if re.search(r'used in the proof|used to prove|proof of .* (uses|relies|depends)|relies on|depends on|is needed|dependenc', t): return 'uses'
    if re.search(r'impl(y|ies|ication)|\\rightarrow|\\implies|\\Rightarrow', t): return 'implies'
    if re.search(r'structure|outline|flow|roadmap|road map|organi[sz]ation|leitfaden|reading', t): return 'logical_flow'
    return 'unclear'


ids100 = set()
with open(arxiv_data_dir() + "/sampled_100k_papers.csv") as f:
    for row in csv.DictReader(f):
        ids100.add(row["paper_id"].strip())

s7stats = collections.Counter()
rows = []; jrecs = []
GRAN = {'a': 'results', 'b': 'sections', 'c': 'concepts', 'd': ''}
for aid, r in sorted(best.items(), key=lambda kv: -kv[1]['score']):
    if aid not in V:
        continue
    v = V[aid]; s7 = stage7(r['versioned_id'])
    g = s7.get('graph') or {}
    n_nodes = g.get('n_nodes') if g.get('n_nodes') else r['nodes']
    n_edges = g.get('n_edges') if g.get('n_edges') else r['edges']
    n_ref = g.get('n_ref_nodes') if g.get('n_ref_nodes') else r['ref_res_nodes'] + r['ref_sec_nodes']
    if r['kind'] == 'image':
        n_nodes = n_edges = n_ref = None
    note = v['note'] or ''
    if r['kind'] == 'image':
        note = (note + '; ' if note else '') + 'image-only figure: nodes/edges not countable from source'
    rows.append({"arxiv_id": aid, "title": r['title'], "year": r['year'], "primary_category": r['primary_category'],
                 "in_100k": aid in ids100, "class": v['class'], "figure_kind": r['kind'], "nodes": n_nodes, "edges": n_edges,
                 "ref_labelled_nodes": n_ref, "verified_by": ("agent_read_caption_only" if r['kind'] == 'image' else "agent_read_snippet"), "notes": note, "score": r['score'], "tier": r['tier'],
                 "caption": re.sub(r'\s+', ' ', r['caption'])[:300]})
    if v['class'] in ('a', 'b', 'c'):
        gran = v['gran'] or GRAN[v['class']]
        jrecs.append({
            "id": r['versioned_id'].replace('_', '/', 1) if not re.match(r'^\d{4}\.', r['versioned_id']) else r['versioned_id'],
            "title": r['title'], "year": int(r['year']), "primary_category": r['primary_category'], "in_100k": aid in ids100,
            "source_kind": "author_diagram", "origin_format": origin_format(r, s7),
            "extraction": "script_parsed" if (g.get('n_edges') or 0) > 0 else "not_yet",
            "provenance_guess": "human", "granularity": gran, "coverage": "unknown", "edge_semantics": edge_sem(r),
            "has_remarks": "unknown", "matches_arxiv": True, "n_nodes": n_nodes, "n_edges": n_edges, "n_ref_nodes": n_ref,
            "verified": "agent", "verified_by": ("agent_read_caption_only" if r['kind'] == 'image' else "agent_read_snippet"), "class": v['class'],
            "evidence": (re.sub(r'\s+', ' ', r['caption']) or ' | '.join(r['cap_strong'] + r['ctx_strong'] + r['figref_strong']))[:400],
            "location": (s7.get('location') or f"arxiv:{aid}") + (f" (fig_idx {r['fig_idx']})" if 'fig_idx' in r else ''),
            "notes": note})
with open(f"{OUT}/verified.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
with open(f"{OUT}/verified.jsonl", "w") as f:
    for j in jrecs:
        f.write(json.dumps(j, ensure_ascii=False) + "\n")

# stage 7 stats over all fetched
for d in glob.glob(f"{G}/*/"):
    s7stats['dirs'] += 1
    if glob.glob(d + "eprint.*"): s7stats['eprint'] += 1
    if os.path.exists(d + "download_error.txt") and not glob.glob(d + "eprint.*"): s7stats['download_error'] += 1
    if os.path.exists(d + "figure.json"):
        try:
            fd = json.load(open(d + "figure.json"))
            s7stats['figure_json'] += 1
            if fd.get('status') == 'pdf_only': s7stats['pdf_only'] += 1
            if any(f.get('found') for f in fd.get('figures', [])): s7stats['figure_located'] += 1
        except Exception:
            s7stats['figure_json_bad'] += 1
    if os.path.exists(d + "graph_tikz.json"):
        s7stats['graph_tikz'] += 1
        try:
            g = json.load(open(d + "graph_tikz.json"))
            if any(len(x['edges']) > 0 for x in g): s7stats['graph_with_edges'] += 1
        except Exception:
            pass
    if glob.glob(d + "*.png"): s7stats['png'] += 1
json.dump(dict(s7stats), open(f"{OUT}/stage7_stats.json", "w"), indent=1)
tc = collections.Counter(r['tier'] for r in best.values())
print(json.dumps({"verified_rows": len(rows), "schema_records": len(jrecs), "classes": dict(collections.Counter(x['class'] for x in rows)),
                  "tiers": dict(tc), "stage7": dict(s7stats)}))
