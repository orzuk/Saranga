import json, os
def load_projects():
    meta = {}
    if os.path.exists('meta.jsonl'):
        for l in open('meta.jsonl'):
            m = json.loads(l); meta[m['_in']] = m
    recs = {}
    for l in open('projects.jsonl'):
        r = json.loads(l)
        if 'error' in r: continue
        if r['_in'] in meta:
            m = meta[r['_in']]; dg = r.get('dep_graph_url')
            r.update({k: v for k, v in m.items() if k != '_in'}); r['dep_graph_url'] = m.get('dep_graph_url') or dg; r['meta_pending'] = False
        recs[r['repo'].lower()] = r
    if os.path.exists('dg_extra.json'):
        dg = json.load(open('dg_extra.json'))
        for r in recs.values():
            if not r.get('dep_graph_url') and dg.get(r['repo']): r['dep_graph_url'] = dg[r['repo']]
    return recs
