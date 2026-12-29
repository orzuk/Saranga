#!/usr/bin/env python3
"""Enumerate leanblueprint-style repos via GitHub code + repository search.
usage: enum.py code|repos   -> appends to enum_hits.jsonl, logs to enum.log"""
import json, subprocess, time, sys, urllib.request, urllib.parse
TOK = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()


def search(kind, q, page):
    url = f'https://api.github.com/search/{kind}?' + urllib.parse.urlencode({'q': q, 'per_page': 100, 'page': page})
    for a in range(12):
        try:
            req = urllib.request.Request(url)
            req.add_header('Authorization', 'token ' + TOK)
            with urllib.request.urlopen(req, timeout=60) as r:
                rem = int(r.headers.get('X-RateLimit-Remaining', '5'))
                reset = int(r.headers.get('X-RateLimit-Reset', '0'))
                d = json.load(r)
                if rem <= 1:
                    time.sleep(max(1, reset - time.time()) + 2)
                return d
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                reset = int(e.headers.get('X-RateLimit-Reset', '0') or 0)
                time.sleep(max(20, reset - time.time() + 2))
                continue
            if e.code == 422:
                return {'total_count': 0, 'items': []}
            time.sleep(10)
        except Exception:
            time.sleep(10)
    return {'total_count': 0, 'items': []}


LOG = open('enum.log', 'a')
OUT = open('enum_hits.jsonl', 'a')


def run(kind, q, lo=None, hi=None):
    qq = q + (f' size:{lo}..{hi}' if lo is not None else '')
    d = search(kind, qq, 1)
    tot = d.get('total_count', 0)
    print(f'[{kind}] {qq} total={tot}', file=LOG, flush=True)
    if tot > 1000 and lo is not None and hi - lo > 1:
        mid = (lo + hi) // 2
        run(kind, q, lo, mid)
        run(kind, q, mid + 1, hi)
        return
    items = d.get('items', [])
    p = 1
    last = d
    while len(last.get('items', [])) == 100 and p < 10:
        p += 1
        time.sleep(6 if kind == 'code' else 2)
        last = search(kind, qq, p)
        items += last.get('items', [])
    for it in items:
        name = it['repository']['full_name'] if kind == 'code' else it['full_name']
        OUT.write(json.dumps({'kind': kind, 'q': qq, 'repo': name, 'path': it.get('path')}) + '\n')
    OUT.flush()
    time.sleep(6 if kind == 'code' else 2)


if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'code':
        for q in ['leanok extension:tex', 'uses leanok extension:tex', 'lean leanok extension:tex',
                  'mathlibok extension:tex', 'notready extension:tex', 'usepackage blueprint extension:tex',
                  'plugins leanblueprint', 'leanblueprint filename:plastex.cfg',
                  'filename:content.tex path:blueprint/src', 'uses label lemma extension:tex path:blueprint',
                  'leanok']:
            run('code', q, 0, 400000)
    else:
        for base in ['blueprint language:Lean', 'blueprint in:readme language:Lean', 'blueprint lean in:name',
                     'leanblueprint in:readme', 'blueprint lean in:description', 'formalization blueprint in:readme',
                     'dep_graph_document in:readme', 'topic:lean-blueprint', 'blueprint in:readme language:TeX lean',
                     'leanblueprint']:
            for cr in ['<2024-01-01', '2024-01-01..2024-12-31', '2025-01-01..2025-06-30', '2025-07-01..2025-12-31',
                       '2026-01-01..2026-05-31', '>2026-05-31']:
                run('repositories', base + ' created:' + cr)
        for r in ['PatrickMassot/leanblueprint', 'leanprover-community/LeanProject']:
            for p in range(1, 6):
                out = subprocess.run(['gh', 'api', f'repos/{r}/forks?per_page=100&page={p}', '--jq', '.[].full_name'],
                                     capture_output=True, text=True).stdout.split()
                for n in out:
                    OUT.write(json.dumps({'kind': 'fork', 'q': r, 'repo': n}) + '\n')
                OUT.flush()
                if len(out) < 100:
                    break
    print('DONE', which, file=LOG, flush=True)
