#!/usr/bin/env python3
"""Benchmark pairs for problem -> theorem retrieval, from the open-problem atlas (100K corpus).

A pair is (Y, X): paper X has a theorem-like node saying it settles a problem and cites paper Y where the
problem was posed. Kept: claim links the atlas judge kept, with status proved / disproved / answered /
resolved / partial, role of the cited paper = origin, and an UNAMBIGUOUS cited paper: the only citation of
the sentence, or the only one whose pinpoint names a problem ("Conjecture 1.2", "Question 5.3").
"""
import collections
import json
import os
import re
import sys

# the atlas output folder (links_rc.json, verdicts.json), written on the cluster by ../atlas/atlas_pilot.py
AT = os.environ.get("ATLAS_DIR") or sys.exit("set ATLAS_DIR to the atlas output folder (.../atlas_out/atlas)")
SETTLED = {"proved", "disproved", "answered", "resolved", "partial"}
NAMED = re.compile(r"conj|question|problem|open", re.I)


def main(out):
    links = json.load(open(f"{AT}/links_rc.json"))
    verd = json.load(open(f"{AT}/verdicts.json"))
    why = collections.Counter()
    gold = {}
    for l in links:
        v = verd.get(str(l["lid"]))
        if l["kind"] != "claim" or not v or v[1] != "y":
            continue
        if v[2] not in SETTLED or v[3] != "origin":
            why["not settled-by-this-paper + origin"] += 1
            continue
        cited = l.get("cited", [])
        ax = [c for c in cited if c.get("arxiv")]
        if not ax:
            why["cited paper not on arXiv"] += 1
            continue
        named = [c for c in ax if NAMED.search(c.get("opt") or "")]
        if len(named) == 1:
            y, how = named[0], "pinpoint"
        elif len(cited) == 1:
            y, how = ax[0], "single cite"
        else:
            why["ambiguous: several citations, none pinpointed"] += 1
            continue
        x, yid = l["paper"], y["arxiv"]
        if x == yid:
            why["self"] += 1
            continue
        why[f"kept ({how})"] += 1
        g = gold.setdefault((yid, x), {"Y": yid, "X": x, "status": v[2], "name": v[4], "how": how,
                                       "opt": y.get("opt") or "", "note": v[6], "lids": [], "text": l["text"][:600]})
        g["lids"].append(l["lid"])
    json.dump(list(gold.values()), open(out, "w"), indent=1)
    for k, n in why.most_common():
        print(f"{n:6}  {k}")
    print(f"{len(gold)} pairs, {len({g['Y'] for g in gold.values()})} posing papers, "
          f"{len({g['X'] for g in gold.values()})} settling papers -> {out}")
    print("status:", collections.Counter(g["status"] for g in gold.values()).most_common())


if __name__ == "__main__":
    main(sys.argv[1])
