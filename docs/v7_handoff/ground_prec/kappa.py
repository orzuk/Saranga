#!/usr/bin/env python3
"""Agreement of the two judges on the 100 sampled grounding edges (Cohen's kappa).

Reads the two label files of this folder and prints the figures the paper states (Section "grounding",
main text): each judge's counts of exact / close / wrong, the number of edges with the same label and its
kappa (three labels), and the number of edges on which the judges agree whether the edge is wrong and its
kappa (two labels: wrong, not wrong).

  verdicts.json         first judge: the edge numbers labeled wrong and close; every other edge is exact
  verdicts_judge2.json  second judge: one {"edge", "label"} per edge

    python3 docs/v7_handoff/ground_prec/kappa.py

Cohen's kappa = (p_o - p_e) / (1 - p_e), with p_o the share of edges with the same label and p_e the
agreement expected from the two judges' own label frequencies.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = ("exact", "close", "wrong")
N = 100


def kappa(a: list, b: list) -> tuple:
    """(number of agreements, Cohen's kappa) of two label lists of the same items."""
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b))
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return agree, (agree / n - pe) / (1 - pe)


def main():
    v1 = json.load(open(HERE / "verdicts.json", encoding="utf-8"))
    wrong, close = set(v1["wrong"]), set(v1["close"])
    assert not wrong & close and (wrong | close) <= set(range(1, N + 1))
    j1 = ["wrong" if i in wrong else "close" if i in close else "exact" for i in range(1, N + 1)]
    v2 = {r["edge"]: r["label"] for r in json.load(open(HERE / "verdicts_judge2.json", encoding="utf-8"))}
    assert sorted(v2) == list(range(1, N + 1)) and set(v2.values()) <= set(LABELS)
    j2 = [v2[i] for i in range(1, N + 1)]

    for name, j in (("judge 1", j1), ("judge 2", j2)):
        c = Counter(j)
        print(f"{name}: " + " / ".join(f"{c[k]} {k}" for k in LABELS))
    a3, k3 = kappa(j1, j2)
    print(f"same label (exact / close / wrong): {a3} of {N} edges, kappa = {k3:.3f}")
    b1, b2 = [x == "wrong" for x in j1], [x == "wrong" for x in j2]
    a2, k2 = kappa(b1, b2)
    print(f"same on wrong / not wrong:          {a2} of {N} edges, kappa = {k2:.3f}")
    print("confusion (rows judge 1, columns judge 2):")
    t = Counter(zip(j1, j2))
    print("         " + "".join(f"{k:>7s}" for k in LABELS))
    for r in LABELS:
        print(f"  {r:7s}" + "".join(f"{t[(r, c)]:7d}" for c in LABELS))


if __name__ == "__main__":
    main()
