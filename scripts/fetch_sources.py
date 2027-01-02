#!/usr/bin/env python3
"""Download the LaTeX sources of the corpus papers from arXiv and prepare them as the pipeline reads them.

The repository does not redistribute the papers' sources. corpus/sources_manifest.csv lists, for each
source file, the arXiv version it comes from and its SHA-256; this script rebuilds the files and checks
them against that list.

    python3 scripts/fetch_sources.py                 # every missing source, into the repository
    python3 scripts/fetch_sources.py --set silver    # silver | diagram | blueprint
    python3 scripts/fetch_sources.py --ids 1001.2291v2,0910.4081
    python3 scripts/fetch_sources.py --out DIR --redo   # rebuild everything under DIR (a check of the script)

Sets
  silver   corpus/silver/tex_pool/<id>.tex and corpus/silver/tex_staged/<id>/source/<id>.tex (the same
           file): the main .tex of the e-print with its \\input files spliced in (fetch_tex_for_targets.py).
  diagram  corpus/gold_candidates/papers/<id>/paper.tex: the main .tex with comments removed and every
           \\input inlined (latex_facts.read_tex). For the papers of eval_subset.txt, strip_diagram.py then
           writes paper_nodiag.tex (the source without the authors' diagram), copied to tex_pool/<id>.tex.

  blueprint corpus/gold_blueprints/<id>/all.tex and macros.tex: the LaTeX files of the blueprint's GitHub
           repository, one after the other under "%%FILE <path>" lines. corpus/blueprint_sources_manifest.json
           names, for each file, a commit that holds it.

arXiv is asked for one e-print every --delay seconds; e-prints are cached under --cache.
A file whose checksum differs from the manifest is reported and, with --out, still written.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "scripts")]
import latex_facts                                   # noqa: E402
import fetch_tex_for_targets as silver_fetch         # noqa: E402

MANIFEST = REPO / "corpus/sources_manifest.csv"
BP_MANIFEST = REPO / "corpus/blueprint_sources_manifest.json"
UA = "saranga-fetch/1.0"
_last = [0.0]


def eprint(aid, cache, delay):
    """The bytes of arXiv's e-print for aid (an id with or without a version), cached."""
    f = cache / (aid.replace("/", "_") + ".eprint")
    if f.is_file() and f.stat().st_size:
        return f.read_bytes()
    if (cache / (f.name + ".404")).is_file():
        raise RuntimeError(f"{aid}: HTTP Error 404")
    for attempt in range(4):
        time.sleep(max(0.0, delay - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            url_id = re.sub(r"^([a-z-]+)(\d{7})", r"\1/\2", aid)      # math0208229 is arXiv's math/0208229
            req = urllib.request.Request(f"https://arxiv.org/e-print/{url_id}", headers={"User-Agent": UA})
            raw = urllib.request.urlopen(req, timeout=120).read()
            f.write_bytes(raw)
            return raw
        except Exception as e:                       # noqa: BLE001
            err = e
            if "404" in str(e) or "400" in str(e):   # no such version
                (cache / (f.name + ".404")).write_text("")
                raise RuntimeError(f"{aid}: HTTP Error 404")
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"{aid}: download failed ({err})")


def silver_tex(raw, main_name="", want=None):
    """The silver source: the e-print's main .tex with its \\input files spliced in (fetch_tex_for_targets.py).
    main_name names the main file when it is not the one that script picks today. With want (a SHA-256),
    every .tex member is tried as the main file: returns (bytes, main_name) or None."""
    if not main_name and want is None:
        body, how = silver_fetch.body_from_eprint(raw)
        if body is None:
            raise RuntimeError(how)
        return body
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        mb = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile() and m.name.lower().endswith(".tex")}
    if want is None:
        return silver_fetch.inline_inputs(mb[main_name], mb)
    for name in mb:
        if sha(silver_fetch.inline_inputs(mb[name], mb)) == want:
            return silver_fetch.inline_inputs(mb[name], mb), name
    return None


_INPUT_RE = re.compile(r'\\(input|include)\s*\{([^}]+)\}')


def inline_keep_comments(tex_path, root_dir, _seen=frozenset()):
    """The arXiv downloader's first flattener (src/extract_arxiv_funcs.py until commit 1ac59b08), kept here
    unchanged so that the files it wrote can be rebuilt: \\input and \\include inlined, comments kept."""
    resolved = str(tex_path.resolve())
    if resolved in _seen:
        return f"% [flatten_tex] Circular reference skipped: {tex_path.name}\n"
    _seen = _seen | {resolved}
    try:
        content = tex_path.read_text(errors='replace')
    except Exception as e:                           # noqa: BLE001
        return f"% [flatten_tex] Cannot read {tex_path.name}: {e}\n"
    out = []
    for line in content.splitlines(keepends=True):
        if line.lstrip().startswith('%'):
            out.append(line)
            continue
        match = _INPUT_RE.search(line)
        if match:
            comment_pos = line.find('%')
            if comment_pos != -1 and comment_pos < match.start():
                out.append(line)
                continue
            arg = match.group(2).strip()
            arg_tex = arg if arg.endswith('.tex') else arg + '.tex'
            sub_path = next((d / arg_tex for d in (root_dir, tex_path.parent) if (d / arg_tex).exists()), None)
            if sub_path is None:
                out.append(f"% [flatten_tex] Not found: {arg_tex}\n")
                out.append(line)
            else:
                out.append(f"% --- begin {arg_tex} ---\n")
                out.append(inline_keep_comments(sub_path, root_dir, _seen))
                out.append(f"% --- end {arg_tex} ---\n")
        else:
            out.append(line)
    return ''.join(out)


def diagram_tex(raw, prep, main_name="", want=None):
    """paper.tex of a diagram paper, from its e-print. prep says how the stored file was made:
      main       the main .tex as it is                                  (the arXiv downloader)
      inlined    \\input files inlined, comments kept                     (the downloader's first flattener)
      flattened  comments removed and every \\input inlined               (prep_local_eprint.py)
    main_name names the main file inside the e-print (default: latex_facts.find_main_tex).
    With want (a SHA-256), every .tex file and every prep is tried: returns (bytes, prep, main_name) or None."""
    data = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    with tempfile.TemporaryDirectory() as t:
        sd = Path(t) / "src"
        sd.mkdir()
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                for m in tf.getmembers():
                    if m.isfile() and not m.name.startswith("/") and ".." not in m.name:
                        tf.extract(m, sd)
        except tarfile.TarError:
            (sd / "main.tex").write_bytes(data)
        for f in list(sd.rglob("*")):                # old e-prints: LaTeX files without an extension
            if f.is_file() and not f.suffix and f.stat().st_size < 5_000_000:
                if b"\\" in f.read_bytes()[:4000] and not f.with_suffix(".tex").exists():
                    shutil.copy(f, f.with_suffix(".tex"))
        def make(main, q):
            if q == "main":
                return main.read_bytes()
            if q == "inlined":
                return inline_keep_comments(main, sd).encode("utf-8", "replace")
            return latex_facts.read_tex(str(main), sd).encode("utf-8")
        best = latex_facts.find_main_tex(sd)
        if best is None:
            raise RuntimeError("no .tex in the e-print")
        if want is None:
            return make(sd / main_name if main_name else best, prep)
        texs = sorted((f for f in sd.rglob("*.tex") if f.is_file()), key=lambda f: (f != best, -f.stat().st_size))
        for main in texs[:40]:
            for q in ("main", "inlined", "flattened"):
                try:
                    b = make(main, q)
                except Exception:                    # noqa: BLE001
                    continue
                if sha(b) == want:
                    return b, q, str(main.relative_to(sd))
        return None


def blueprints(a):
    """Rebuild the blueprint texts from their repositories, file by file at the recorded commits."""
    import urllib.parse
    man = json.loads(BP_MANIFEST.read_text())
    want = set(a.ids.split(",")) if a.ids else None
    ok = bad = skip = 0
    for d, rec in man.items():
        if want and d not in want:
            continue
        for name, f in rec["files"].items():
            dest = a.out / "corpus/gold_blueprints" / d / name
            if dest.is_file() and not a.redo:
                continue
            if f.get("not_reproduced"):
                print(f"SKIP blueprint {d}/{name}: this script cannot rebuild the stored file", flush=True)
                skip += 1
                continue
            text = f["head"]
            try:
                for path, commit, tail in f["parts"]:
                    c = a.cache / "bp" / hashlib.sha1(f"{rec['repo']} {commit} {path}".encode()).hexdigest()
                    if not c.is_file():
                        c.parent.mkdir(parents=True, exist_ok=True)
                        url = f"https://raw.githubusercontent.com/{rec['repo']}/{commit}/" + urllib.parse.quote(path)
                        time.sleep(0.1)
                        c.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read())
                    text += f"%%FILE {path}\n" + c.read_bytes().decode("utf-8", "replace") + "\n" * tail
            except Exception as e:                   # noqa: BLE001
                print(f"FAIL blueprint {d}/{name}: {e}", flush=True)
                skip += 1
                continue
            body = text.encode("utf-8")
            if sha(body) == f["sha256"]:
                ok += 1
            else:
                bad += 1
                print(f"DIFF blueprint {d}/{name}: {len(body)} bytes, manifest {f['bytes']}", flush=True)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
    print(f"blueprints: {ok} files identical to the manifest, {bad} differ, {skip} not rebuilt", flush=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", choices=("silver", "diagram", "blueprint", "all"), default="all")
    ap.add_argument("--ids", help="comma list of paper ids (default: every paper of the set)")
    ap.add_argument("--out", type=Path, default=REPO, help="root to write under (default: the repository)")
    ap.add_argument("--cache", type=Path, default=Path.home() / ".cache/saranga_eprints")
    ap.add_argument("--delay", type=float, default=3.0, help="seconds between requests to arXiv")
    ap.add_argument("--redo", action="store_true", help="rebuild files that already exist")
    ap.add_argument("--try-versions", action="store_true",
                    help="on a checksum mismatch, also try the other versions of the paper and report the one that matches")
    a = ap.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    if a.set in ("blueprint", "all"):
        blueprints(a)
        if a.set == "blueprint":
            return
    rows = [r for r in csv.DictReader(MANIFEST.open()) if a.set in ("all", r["set"])]
    if a.ids:
        want = set(a.ids.split(","))
        rows = [r for r in rows if r["id"] in want]
    primary = [r for r in rows if not r["derived_from"]]
    n_ok = n_bad = n_fail = 0
    for k, r in enumerate(primary, 1):
        dest = a.out / r["path"]
        if dest.is_file() and not a.redo:
            continue
        if r["prep"] == "not_reproduced" and not a.try_versions:
            print(f"SKIP {r['set']} {r['id']}: this script cannot rebuild the stored file", flush=True)
            n_fail += 1
            continue
        base = r["arxiv"].split("v")[0]
        tried = [r["arxiv"]] if not a.try_versions else \
            ([r["arxiv"]] if "v" in r["arxiv"] else []) + [f"{base}v{v}" for v in range(1, 12)] + [base]
        body = first = None
        for aid in dict.fromkeys(tried):
            try:
                raw = eprint(aid, a.cache, a.delay)
                if r["set"] == "silver":
                    built = [("spliced", r["main"], silver_tex(raw, r["main"]))]
                    if a.try_versions and sha(built[0][2]) != r["sha256"]:
                        try:
                            hit = silver_tex(raw, want=r["sha256"])
                        except tarfile.TarError:
                            hit = None
                        built = [("spliced", hit[1], hit[0])] if hit else built
                elif a.try_versions:
                    hit = diagram_tex(raw, "", want=r["sha256"])
                    built = [(hit[1], hit[2], hit[0])] if hit else [("main", "", diagram_tex(raw, "main"))]
                else:
                    built = [(r["prep"], r["main"], diagram_tex(raw, r["prep"], r["main"]))]
            except Exception as e:                   # noqa: BLE001
                if aid == tried[0]:
                    print(f"FAIL {r['set']} {r['id']}: {e}", flush=True)
                if a.try_versions and aid != r["arxiv"] and "404" in str(e):
                    break                            # no later version exists
                continue
            first = first if first is not None else built[0][2]
            if sha(built[0][2]) == r["sha256"]:
                body = built[0][2]
                print(f"MATCH\t{r['set']}\t{r['id']}\t{aid}\t{built[0][0]}\t{built[0][1]}", flush=True)
                break
        if body is None and first is None:
            n_fail += 1
            continue
        if body is None:
            n_bad += 1
            body = first
            print(f"DIFF {r['set']} {r['id']}: {len(body)} bytes, manifest {r['bytes']}", flush=True)
        else:
            n_ok += 1
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        if k % 25 == 0:
            print(f"  {k}/{len(primary)}  same {n_ok}  differ {n_bad}  failed {n_fail}", flush=True)
    print(f"downloaded: {n_ok} identical to the manifest, {n_bad} differ, {n_fail} failed", flush=True)

    # derived files: the diagram-stripped sources and the copies
    derived = [r for r in rows if r["derived_from"]]
    strip = sorted({r["id"] for r in derived if r["path"].endswith("paper_nodiag.tex")
                    and (a.out / r["derived_from"]).is_file()})
    if strip:
        if a.out != REPO:                            # strip_diagram.py reads the paper's folder: give it the records
            for pid in strip:
                for name in ("graph_tikz.json", "meta.json", "figure.json"):
                    s, d = REPO / "corpus/gold_candidates/papers" / pid / name, a.out / "corpus/gold_candidates/papers" / pid / name
                    if s.is_file() and not d.is_file():
                        shutil.copy(s, d)
        env = {"SARANGA_GOLD_PAPERS": str(a.out / "corpus/gold_candidates/papers")}
        import os
        subprocess.run([sys.executable, str(REPO / "scripts/gold_candidates/strip_diagram.py"), *strip],
                       check=True, env={**os.environ, **env}, stdout=subprocess.DEVNULL)
    d_ok = d_bad = d_miss = 0
    for r in derived:
        src, dest = a.out / r["derived_from"], a.out / r["path"]
        if not r["path"].endswith("paper_nodiag.tex") and src.is_file() and (a.redo or not dest.is_file()):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dest)
        if not dest.is_file():
            d_miss += 1
        elif sha(dest.read_bytes()) == r["sha256"]:
            d_ok += 1
        else:
            d_bad += 1
            print(f"DIFF derived {r['path']}", flush=True)
    print(f"derived: {d_ok} identical to the manifest, {d_bad} differ, {d_miss} missing", flush=True)


if __name__ == "__main__":
    main()
