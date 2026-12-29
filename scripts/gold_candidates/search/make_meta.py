"""meta.tsv (id, primary category, categories, title) from the arXiv metadata snapshot; read by merge.py."""
import json,sys
from _paths import survey_dir, arxiv_data_dir   # environment variables, or src/config.py
src=arxiv_data_dir()+'/arxiv-metadata-oai-snapshot.json'
with open(src) as f, open(survey_dir()+'/meta.tsv','w') as fo:
    for line in f:
        try: d=json.loads(line)
        except Exception: continue
        cats=d.get('categories','') or ''
        t=' '.join((d.get('title') or '').split()).replace('\t',' ')
        fo.write(f"{d['id']}\t{cats.split()[0] if cats else ''}\t{cats}\t{t}\n")
