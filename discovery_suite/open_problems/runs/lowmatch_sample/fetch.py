"""Fetch the papers of pairs.csv from the HF all_v7g bundles (range requests) into papers/<id>.json."""
import csv, json, lzma, re, sys, urllib.request, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
W = Path(__file__).parent
BASE = "https://huggingface.co/datasets/saranga-project/saranga/resolve/main/all_v7g"
_NEW = re.compile(r"^(\d\d)\d\d\.\d{4,5}"); _OLD = re.compile(r"^(?:[a-z-]+(?:\.[A-Z]{2})?[/_])?(\d\d)\d{5}")
def bundle_key(pid):
    m = _NEW.match(pid) or _OLD.match(pid)
    if not m: return "other"
    yy = int(m.group(1)); return str((2000 if yy < 91 else 1900) + yy)
def get(url, headers=None, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=90) as r:
                return r.read()
        except Exception as e:
            err = e
    raise err
IDX = {}; LOCK = threading.Lock()
def index(cat, key):
    with LOCK:
        if (cat, key) in IDX: return IDX[(cat, key)]
    cf = W / 'idx' / f'{cat}__{key}.json'
    try:
        if cf.is_file(): d = json.loads(cf.read_text())
        else:
            raw = get(f"{BASE}/{cat}/{key}.idx.json"); d = json.loads(raw); cf.write_bytes(raw)
    except Exception as e: d = {}
    norm = {}
    for stem, e in d.items():
        s = re.sub(r"_(rules|manual|llm)$", "", stem); s = re.sub(r"v\d+$", "", s)
        norm[s] = (stem, e); norm[s.replace("_", "/", 1)] = (stem, e)
    with LOCK: IDX[(cat, key)] = norm
    return norm
def fetch(job):
    pid, cats = job
    dst = W / "papers" / (pid.replace("/", "_") + ".json")
    if dst.is_file(): return pid, "have"
    key = bundle_key(pid.split("/")[-1] if "/" in pid else pid)
    for cat in cats:
        norm = index(cat, key)
        hit = norm.get(pid) or norm.get(pid.split("/")[-1])
        if hit:
            stem, e = hit; off, n = e[:2]
            blob = get(f"{BASE}/{cat}/{key}.json.xz", {"Range": f"bytes={off}-{off+n-1}"})
            if len(blob) != n: blob = blob[off:off+n]
            dst.write_bytes(lzma.decompress(blob)); return pid, "ok"
    return pid, "MISSING " + " ".join(cats) + " " + key
jobs = {}
for r in csv.DictReader(open(W / "pool.csv")):
    for side in ("problem", "theorem"):
        pid = r[f"{side}_key"].split("::")[0]
        cats = [r[f"{side}_cat"]] + [c for c in r[f"{side}_cats"].split() if c != r[f"{side}_cat"]]
        jobs.setdefault(pid, cats)
res = {}
with ThreadPoolExecutor(16) as ex:
    for i, (pid, st) in enumerate(ex.map(fetch, jobs.items())):
        res[st.split()[0]] = res.get(st.split()[0], 0) + 1
        if st.startswith("MISSING"): print(pid, st)
        if i % 300 == 0: print(i, res, flush=True)
print("DONE", res)
