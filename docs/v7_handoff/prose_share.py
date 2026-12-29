#!/usr/bin/env python3
"""Share of the scored silver nodes that are stated in running prose.

A silver node is scored if its type is one of the fourteen types that distillation scores
(scripts/distill_common.py: TYPES; proof steps, algorithm steps and equations are not among them) and it has a
statement. Its stratum is that of prose_units.Locator, exactly as scripts/compare_distillers.py (class Strata)
and alg3/runs/v7_lc/coverage.py assign it:

    env    its text is the body of a LaTeX environment
    prose  its text lies in the running prose (it overlaps a sentence of prose_units.sentences)
    other  neither: nested inside an environment, in a float or the abstract, or not located in the source

Printed, per set of papers: the three counts, prose / all, (prose + other) / all = not an environment body, and
prose / (prose + env) = prose among the located nodes.

    python3 docs/v7_handoff/prose_share.py                  # current labels (alg3/cache/v7_346)
    python3 docs/v7_handoff/prose_share.py --labels old     # the older labels (corpus/silver/opus-5.5__v6)

Counts (2026-12-29). Current labels, 200 silver papers: 18,799 scored nodes = 6,828 env + 11,375 prose + 596 other,
prose 60.5%. Older labels, 200 papers: 18,010 = 6,768 + 10,546 + 696, prose 58.6% (with the code of 2026-10-10:
6,837 + 10,611 + 562, prose 58.9%). The documented "61% of the scored nodes (11,010 of 18,010)" of
docs/distillation_units.md is NOT reproduced by any of the three ratios on the 200 papers; on the 160 training and
validation papers of the older labels the prose share is 60.7% (8,573 of 14,130; 8,573 is also the number of silver
prose nodes in the training logs of runs/compare/v6_6-2-2).

Nothing is written except with --out FILE (per-paper counts, JSON). --code-root reads prose_units / latex_facts
from another checkout of the repository (to repeat a count with the code of an earlier commit).
"""
import argparse
import csv
import json
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import config  # noqa: E402

REPO = Path(config.CODE_DIR)
SETS = {
    # labels: (silver graphs, staged sources <paper>/source/, split file)
    "old": (REPO / "corpus/silver/opus-5.5__v6", REPO / "corpus/silver/tex_staged",
            REPO / "corpus/silver/split_v6_6-2-2.csv"),
    "current": (REPO / "alg3/cache/v7_346/silver", REPO / "alg3/cache/v7_346/tex",
                REPO / "alg3/cache/v7_346/split_A.csv"),
}
_W = {}


def _init(code_root, silver, tex):
    root = Path(code_root)
    sys.path[:0] = [str(root / "scripts"), str(root / "src" / "LLMVersion"), str(root / "src")]
    import latex_facts as L
    import prose_units as U
    import distill_common as C
    _W.update(L=L, U=U, types=set(C.TYPES), silver=Path(silver), tex=Path(tex))


def _one(pid):
    L, U = _W["L"], _W["U"]
    nodes = json.load(open(_W["silver"] / f"{pid}.json", encoding="utf-8"))["nodes"]
    texts = []
    for n in nodes:                                    # as distill_common.convert_t2_to_gold_csv
        raw = n.get("statement_latex") or n.get("statement") or n.get("raw_latex") or ""
        if n.get("type") in _W["types"] and raw.strip():
            texts.append(raw)
    c = Counter()
    main = L.find_main_tex(_W["tex"] / pid / "source")
    if not main:
        c["other"] = len(texts)
        return pid, dict(c)
    loc = U.Locator(L.read_tex(str(main)))
    for x in loc.prepare(texts):
        c[loc.stratum(loc.locate(x))] += 1
    return pid, dict(c)


def show(name, per, pids):
    t = Counter()
    for p in pids:
        t.update(per[p])
    n = sum(t.values())
    if not n:
        return
    print(f"{name:34s} papers {len(pids):3d}  scored nodes {n:6d}  env {t['env']:6d}  prose {t['prose']:6d}  "
          f"other {t['other']:5d} | prose/all {100 * t['prose'] / n:5.1f}%  not-env/all "
          f"{100 * (t['prose'] + t['other']) / n:5.1f}%  prose/(prose+env) "
          f"{100 * t['prose'] / max(1, t['prose'] + t['env']):5.1f}%")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--labels", choices=list(SETS), default="current")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--code-root", default=str(REPO), help="checkout whose prose_units / latex_facts are used")
    ap.add_argument("--out", default=None, help="write the per-paper counts here (JSON)")
    a = ap.parse_args()
    silver, tex, split_file = SETS[a.labels]
    rows = list(csv.DictReader(open(split_file, encoding="utf-8")))
    rows = [r for r in rows if (silver / f"{r['arxiv_id']}.json").is_file()]
    pids = [r["arxiv_id"] for r in rows]
    with mp.Pool(max(1, a.workers), initializer=_init, initargs=(a.code_root, silver, tex)) as pool:
        per = dict(pool.imap_unordered(_one, pids, chunksize=2))
    print(f"labels: {a.labels} ({silver.relative_to(REPO)}), split {split_file.relative_to(REPO)}")
    src = lambda r: r.get("source") or "silver"                                  # noqa: E731
    sil = [r["arxiv_id"] for r in rows if src(r) == "silver"]
    show("silver papers", per, sil)
    for s in ("train", "val", "test"):
        show(f"silver papers, {s}", per, [r["arxiv_id"] for r in rows if src(r) == "silver" and r["split"] == s])
    show("silver papers, train + val", per, [r["arxiv_id"] for r in rows if src(r) == "silver" and r["split"] != "test"])
    if any(src(r) != "silver" for r in rows):
        show("all papers of the split file", per, pids)
        show("training papers (split = train)", per, [r["arxiv_id"] for r in rows if r["split"] == "train"])
        show("  of which silver", per, [r["arxiv_id"] for r in rows if r["split"] == "train" and src(r) == "silver"])
        show("  of which author-diagram papers", per, [r["arxiv_id"] for r in rows if r["split"] == "train" and src(r) != "silver"])
    if a.out:
        Path(a.out).write_text(json.dumps(per, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
