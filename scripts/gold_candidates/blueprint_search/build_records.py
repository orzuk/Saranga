#!/usr/bin/env python3
"""Merge projects.jsonl + provenance.jsonl (+ arxiv_meta.json, judgments.json) into
blueprints.jsonl (shared gold schema + extra measurement fields), blueprints.csv, SUMMARY.md."""
import json, os, re, hashlib, csv, time, urllib.request, xml.etree.ElementTree as ET, collections

D = os.environ.get('BLUEPRINT_SURVEY_DIR', '/tmp/claude-1000/blueprint_survey')   # working folder of the survey
os.chdir(D)
from load import load_projects
recs = load_projects()
prov = {}
for f in ('provenance.jsonl',):
    if os.path.exists(f):
        for l in open(f):
            p = json.loads(l); prov[p['repo'].lower()] = p
J = json.load(open('judgments.json')) if os.path.exists('judgments.json') else {}
J = {k.lower(): v for k, v in J.items()}

# ---- duplicate detection on normalized blueprint text
def norm_hash(r):
    p = os.path.join(D, 'repos', r['_in'].replace('/', '__'), 'all.tex')
    if not os.path.exists(p): return None
    t = open(p, errors='replace').read()
    t = re.sub(r'%%FILE .*', '', t)
    stm = re.findall(r'\\label\{([^}]*)\}', t)
    if len(stm) < 5: return None
    return hashlib.md5(' '.join(sorted(stm)).encode()).hexdigest()

def label_set(r):
    p = os.path.join(D, 'repos', r['_in'].replace('/', '__'), 'all.tex')
    if not os.path.exists(p): return set()
    return set(re.findall(r'\\label\{([^}]*)\}', open(p, errors='replace').read()))
LS = {k: label_set(r) for k, r in recs.items() if r.get('uses_cmds', 0) > 0}
LS = {k: v for k, v in LS.items() if len(v) >= 8}
def rank_key(k):
    r = recs[k]
    return (bool(r.get('fork')), -(r.get('stars') or 0), r.get('created_at') or '9999')
dup_of = {}
keys = sorted(LS, key=rank_key)
for i, a in enumerate(keys):
    if a in dup_of: continue
    for b in keys[i + 1:]:
        if b in dup_of: continue
        inter = len(LS[a] & LS[b])
        if inter / min(len(LS[a]), len(LS[b])) >= 0.7:
            dup_of[b] = recs[a]['repo']
# ---- arXiv metadata
meta = json.load(open('arxiv_meta.json')) if os.path.exists('arxiv_meta.json') else {}
def arx_primary(r):
    j = J.get(r['repo'].lower(), {})
    if 'arxiv' in j: return j['arxiv']
    a = r.get('arxiv_in_readme') or []
    return a[0] if a else None
need = set()
for k, r in recs.items():
    a = arx_primary(r)
    if a and a not in meta and r.get('stmt_with_uses_incl_proof', 0) >= 10: need.add(a)
need = []  # arXiv API rate-limited; metadata filled by arxiv_abs.py for judged ids
for i in range(0, len(need), 50):
    ids = ','.join(need[i:i + 50])
    x = None
    for att in range(5):
        try:
            x = urllib.request.urlopen(f'http://export.arxiv.org/api/query?id_list={ids}&max_results=60', timeout=60).read(); break
        except Exception as ex:
            time.sleep(20 * (att + 1))
    try:
        ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
        for e in ET.fromstring(x).findall('a:entry', ns):
            idu = e.find('a:id', ns).text
            m = re.search(r'abs/(\d{4}\.\d{4,5})(v\d+)?', idu)
            if not m: continue
            meta[m.group(1)] = {'title': ' '.join(e.find('a:title', ns).text.split()),
                                'year': e.find('a:published', ns).text[:4],
                                'primary_category': e.find('x:primary_category', ns).attrib.get('term'),
                                'versioned': m.group(1) + (m.group(2) or '')}
    except Exception as ex:
        print('arxiv fetch failed', ex)
    time.sleep(3)
json.dump(meta, open('arxiv_meta.json', 'w'), indent=1)

AREA_KW = [('probability/statistics', r'probab|brownian|martingale|statist|hypothesis test|random|gaussian|e-value|stochastic|extreme value|central limit|semicircle|exchangeab|gibbs|markov'),
           ('combinatorics', r'combinat|ramsey|graph|freiman|ruzsa|sumset|additive comb|roth|hypergraph|matroid|turan|young diagram|flag algebra|polya|chandra'),
           ('number theory', r'prime|number theor|fermat|zeta|diophant|abc|modular form|class field|p-adic|quadratic (field|integer)|kummer|exponent pair|riemann hyp|goldbach'),
           ('analysis', r'analys|carleson|fourier|measure|integral|spectral|banach|sobolev|caratheodory|radii polynomial|differential'),
           ('optimization', r'optimi[sz]|convex|gradient|first-order algorithm|linear program'),
           ('linear algebra', r'linear algebra|matrix|matrices|eigen'),
           ('algebra', r'algebra|ring|group|galois|wedderburn|toric|scheme|lie '),
           ('topology/geometry', r'topolog|manifold|eversion|sphere|homotop|geometr|cosmos|categor|ricci'),
           ('logic/set theory', r'set theory|new foundations|logic|equational|magma|goodstein|lambda'),
           ('TCS/crypto', r'complexity|crypto|zk|snark|protocol|stir|whir|evm|mip|quantum')]

def area(r):
    j = J.get(r['repo'].lower(), {})
    if 'area' in j: return j['area']
    a = arx_primary(r)
    if a and a in meta and meta[a].get('primary_category'):
        c = meta[a]['primary_category']
        m = {'math.CO': 'combinatorics', 'math.NT': 'number theory', 'math.PR': 'probability/statistics', 'math.ST': 'probability/statistics',
             'stat.ML': 'probability/statistics', 'stat.TH': 'probability/statistics', 'math.CA': 'analysis', 'math.FA': 'analysis',
             'math.OC': 'optimization', 'cs.CC': 'TCS/crypto', 'quant-ph': 'TCS/crypto', 'cs.CR': 'TCS/crypto', 'math.AG': 'algebra',
             'math.GR': 'algebra', 'math.RA': 'algebra', 'math.GT': 'topology/geometry', 'math.MG': 'topology/geometry', 'math.LO': 'logic/set theory',
             'math.AT': 'topology/geometry', 'math.CT': 'topology/geometry', 'math.DG': 'topology/geometry', 'cs.IT': 'probability/statistics',
             'math.IT': 'probability/statistics', 'cs.LG': 'probability/statistics', 'math.DS': 'analysis', 'math.AP': 'analysis', 'math.RT': 'algebra', 'math.AC': 'algebra'}
        if c in m: return m[c] + ' (arXiv)'
    txt = ((r.get('description') or '') + ' ' + r['repo'] + ' ' + ' '.join(r.get('topics') or [])).lower()
    for a_, rx in AREA_KW:
        if re.search(rx, txt): return a_ + ' (kw)'
    return 'unknown'

def has_remarks(r):
    ec = r.get('env_counts') or {}
    return (ec.get('remark', 0) + ec.get('example', 0)) > 0

out = []
for k, r in recs.items():
    if r.get('uses_cmds', 0) == 0: continue
    p = prov.get(k, {})
    j = J.get(k, {})
    a = arx_primary(r)
    m = meta.get(a, {}) if a else {}
    pg = {'likely AI-generated': 'likely_ai'}.get(p.get('provenance_guess'), p.get('provenance_guess', 'unknown'))
    if p:
        spd = p.get('stmts_per_active_day') or 0
        if p.get('agent_files') and spd > 5: pg = 'likely_ai'
        elif (p.get('first_commit') or '9') < '2025-01-01' and (p.get('ai_commit_frac') or 0) < 0.1 and not p.get('agent_files') and pg in ('unknown', 'mixed'): pg = 'human'
    pg = j.get('provenance') or pg
    rec = {
        'id': (m.get('versioned') or a) if (a and j.get('matches_arxiv', True) is not False and a in (r.get('arxiv_in_readme') or []) + ([j['arxiv']] if 'arxiv' in j else [])) else r['repo'],
        'title': j.get('title') or m.get('title') or r.get('description') or r['repo'],
        'year': j.get('year') or m.get('year') or (r.get('created_at') or '')[:4],
        'primary_category': m.get('primary_category', 'NA'),
        'in_100k': 'unknown',
        'source_kind': 'lean_blueprint', 'origin_format': 'blueprint_tex', 'extraction': 'script_parsed',
        'provenance_guess': pg,
        'granularity': 'results',
        'coverage': j.get('coverage', 'unknown'),
        'edge_semantics': 'uses',
        'has_remarks': has_remarks(r),
        'matches_arxiv': j.get('matches_arxiv', (True if a else 'unknown')),
        'n_nodes': r.get('labels'), 'n_edges': r.get('uses_edges'), 'n_ref_nodes': r.get('statements'),
        'verified': j.get('verified', 'none'),
        'evidence': (j.get('evidence') or (r.get('description') or ''))[:200],
        'location': r.get('blueprint_src_url'),
        'notes': j.get('notes', ''),
        # extra measurement fields
        'repo': r['repo'], 'repo_url': r['url'], 'stars': r.get('stars'), 'fork': r.get('fork'), 'duplicate_of': dup_of.get(k),
        'area': area(r), 'arxiv_candidates': r.get('arxiv_in_readme'),
        'stmt_with_uses': r.get('stmt_with_uses_incl_proof'), 'stmt_with_uses_in_statement': r.get('stmt_with_uses'),
        'statements': r.get('statements'), 'env_counts': r.get('env_counts'), 'proofs': r.get('proofs'), 'proofs_with_uses': r.get('proofs_with_uses'),
        'labels': r.get('labels'), 'uses_cmds': r.get('uses_cmds'), 'uses_edges': r.get('uses_edges'), 'uses_targets_resolved': r.get('uses_targets_resolved'),
        'lean': r.get('lean'), 'leanok': r.get('leanok'), 'tex_kb': r.get('tex_kb'), 'dep_graph_url': j.get('dep_graph_url') or r.get('dep_graph_url'),
        'created_at': r.get('created_at'), 'pushed_at': r.get('pushed_at'),
        'prov_signals': {kk: p.get(kk) for kk in ('n_contributors', 'n_commits', 'active_days', 'stmts_per_active_day', 'ai_commit_frac', 'agent_files', 'readme_ai_mentions', 'ai_score', 'human_score')} if p else None,
    }
    out.append(rec)
out.sort(key=lambda x: -(x['stmt_with_uses'] or 0))
with open('blueprints.jsonl', 'w') as f:
    for x in out: f.write(json.dumps(x, ensure_ascii=False) + '\n')
cols = ['repo', 'provenance_guess', 'duplicate_of', 'fork', 'area', 'id', 'title', 'year', 'matches_arxiv', 'coverage', 'stmt_with_uses', 'statements', 'proofs_with_uses',
        'labels', 'uses_edges', 'uses_targets_resolved', 'lean', 'leanok', 'has_remarks', 'tex_kb', 'stars', 'verified', 'dep_graph_url', 'location', 'notes']
with open('blueprints.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(cols)
    for x in out: w.writerow([x.get(c) for c in cols])
print(len(recs), 'measured;', len(out), 'with \\uses;', sum(1 for x in out if x['duplicate_of']), 'duplicates;',
      collections.Counter(x['provenance_guess'] for x in out if not x['duplicate_of'] and (x['stmt_with_uses'] or 0) >= 10))
