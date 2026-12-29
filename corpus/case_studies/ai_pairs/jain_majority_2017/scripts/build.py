"""Build the SARANGA v7 extraction of Jain 2017 (arXiv 1703.07657).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/jain_majority_2017"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/jain_majority_2017.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_jain_majority_2017")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}

def ws(s):
    return re.sub(r"\s+", " ", s).strip()

def span(start, end):
    """Verbatim span from the first occurrence of `start` through the end of `end`."""
    i = SRC.index(start)
    j = SRC.index(end, i) + len(end)
    return ws(SRC[i:j])

def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])

nodes, edges = [], []
def node(**kw):
    kw.setdefault("section", "")
    kw.setdefault("origin", "paper")
    nodes.append(kw); return kw
def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw); edges.append(e)

# ---- environment facts ----
node(id="RP1", type="remark", name="Prior observations that the conjecture fails",
     statement=fact("F1"), confidence=1.0, origin="external",
     origin_citation="Gopi 2013; Heilman & Kane 2017 (private communication)",
     statement_short="Gopi (2013) and Heilman-Kane (2017) had already observed independently that the Majority is Least Stable conjecture is false.",
     tags=["noise_stability", "attribution"])
node(id="CnjP1", type="conjecture", name="Majority is Least Stable conjecture",
     statement=fact("F2"), confidence=1.0, origin="external",
     origin_citation="Benjamini, Kalai, Schramm 1999; via Filmus et al. 2014",
     assumptions=["$f\\colon\\{-1,1\\}^{n}\\rightarrow\\{-1,1\\}$ be a linear threshold function for $n$ odd",
                  "$\\rho\\in[0,1]$"],
     conclusions=["$\\text{Stab}_{\\rho}[f]\\geq\\text{Stab}_{\\rho}[\\text{Maj}_{n}]$"],
     statement_short="Among linear threshold functions on an odd number of bits, majority has the least noise stability for every $\\rho\\in[0,1]$.",
     tags=["noise_stability", "boolean_functions", "linear_threshold_functions"])

# ---- prose nodes ----
node(id="ClP1", type="claim", name="Counterexample announced for n=5",
     statement=span("In this note, we provide a simple counterexample", "even when $n=5$."),
     confidence=0.85, main=True,
     assumptions=[], conclusions=["we provide a simple counterexample to this conjecture, even when $n=5$"],
     statement_short="The Majority is Least Stable conjecture is false, already for $n=5$.",
     tags=["counterexample", "noise_stability"])
node(id="ClP2", type="claim", name="Lower degree-1 Fourier weight disproves the conjecture",
     statement=span("We begin by noting that for an unbiased", "would disprove the conjecture."),
     confidence=0.75, rigor="semi_formal",
     assumptions=["an unbiased linear threshold function $f:\\{-1,1\\}^{n}\\rightarrow\\{-1,1\\}$"],
     conclusions=["the statement $W^{1}[f]<W^{1}[\\text{Maj}_{n}]$ would disprove the conjecture"],
     statement_short="For unbiased LTFs, a degree-1 Fourier weight below that of $\\text{Maj}_n$ already contradicts the conjecture (small $\\rho$).",
     tags=["fourier_weight", "reduction"])
node(id="DP1", type="definition", name="Weighted-majority counterexample f on 5 bits",
     statement=span("An example of such an LTF is provided", "x_{3}+x_{4}+x_{5})\n\\]"),
     confidence=0.75, definiendum="$f$",
     genus="such an LTF",
     differentia=["f(x_{1},x_{2},x_{3},x_{4},x_{5})=\\text{sgn}(2x_{1}+2x_{2}+x_{3}+x_{4}+x_{5})"],
     statement_short="$f=\\text{sgn}(2x_1+2x_2+x_3+x_4+x_5)$ on $\\{-1,1\\}^5$, proposed as an LTF with $W^1[f]<W^1[\\text{Maj}_5]$.",
     tags=["linear_threshold_functions", "counterexample"])

pp_text = span("To show this, we explicitly compute", "which completes the verification.")
node(id="PP1", type="proof", name="Verification that W^1[f] < W^1[Maj_5]",
     statement=pp_text, confidence=0.8, proves="ClP1",
     proof_strategy=["construction", "direct"],
     statement_short="Explicit counting of influences of $\\text{Maj}_5$ and $f$. Monotonicity turns degree-1 Fourier coefficients into influences, giving $W^1[f]=44/64<45/64=W^1[\\text{Maj}_5]$.",
     tags=["influence", "fourier_weight"])

steps = [
    ("Reduce Fourier coefficients to influences", "setup",
     span("To show this, we explicitly compute", "the influence $\\text{Inf}_{i}[f]$."),
     "Monotonicity makes $\\hat f(i)=\\text{Inf}_i[f]$."),
    ("Reduce by symmetry to three influences", "setup",
     span("Moreover, by symmetry, it suffices", "and $\\text{Inf}_{3}[f]$."),
     "By symmetry, only $\\text{Inf}_1[\\text{Maj}_5]$, $\\text{Inf}_1[f]$, $\\text{Inf}_3[f]$ are needed."),
    ("Influence of a coordinate of Maj_5", "bound_estimate",
     span("Since coordinate $1$ is influential for $\\text{Maj}_{5}$", "=\\frac{3}{8}\n\\]"),
     "Count pivotal inputs: $\\text{Inf}_1[\\text{Maj}_5]=3/8$."),
    ("Influence of a heavy coordinate of f", "bound_estimate",
     span("Since coordinate $1$ is influential for $f$", "=\\frac{1}{2}\n\\]"),
     "Count pivotal inputs: $\\text{Inf}_1[f]=1/2$."),
    ("Influence of a light coordinate of f", "bound_estimate",
     span("Finally, coordinate $3$ is influential", "=\\frac{1}{4}\n\\]"),
     "Count pivotal inputs: $\\text{Inf}_3[f]=1/4$."),
    ("Compare degree-1 weights", "conclude",
     span("It follows that \n\\begin{eqnarray*}", "which completes the verification."),
     "Sum squares: $W^1[\\text{Maj}_5]=45/64>44/64=W^1[f]$."),
]
for k, (nm, sub, st, short) in enumerate(steps, 1):
    node(id=f"PSP{k}", type="proof_step", name=nm, statement=st, statement_short=short,
         subclass=sub, parent_id="PP1", step_order=k, confidence=0.75)

# ---- edges ----
edge("CnjP1", "ClP1", "resolves", 0.9, "named")          # "counterexample to this conjecture"
edge("CnjP1", "ClP2", "uses", 0.85, "named")             # "would disprove the conjecture"
edge("CnjP1", "RP1", "uses", 0.85, "named", mention=True)  # remark is about the conjecture
edge("ClP2", "DP1", "uses", 0.8, "named", mention=True)  # "such an LTF" refers back
edge("PP1", "ClP1", "proves", 0.8, "inferred")
edge("ClP2", "PP1", "uses", 0.8, "inferred")              # W^1 gap suffices
edge("DP1", "PP1", "uses", 0.85, "term")                  # f
edge("PSP1", "PSP6", "uses", 0.75, "inferred")
edge("PSP2", "PSP6", "uses", 0.75, "inferred")
for k in (3, 4, 5):
    edge(f"PSP{k}", "PSP6", "uses", 0.8, "inferred")
edge("PSP2", "PSP3", "uses", 0.7, "inferred")
edge("PSP2", "PSP4", "uses", 0.7, "inferred")
edge("PSP2", "PSP5", "uses", 0.7, "inferred")

graph = {
    "metadata": {
        "title": "A Counterexample to the \"Majority is Least Stable\" Conjecture",
        "arxiv_id": "1703.07657", "authors": ["Vishesh Jain"], "year": 2017,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "type_uncertain", "nodes": ["DP1"],
             "note": "definition or claim: the sentence both introduces $f$ (used throughout the proof) and asserts it is an LTF with smaller $W^1$; kept as definition, the assertion is carried by ClP1/PP1."},
            {"category": "type_uncertain", "nodes": ["RP1"],
             "note": "remark or external theorem: it reports others' observation that the conjecture fails, without statement or citation key; kept as an external remark."},
            {"category": "source_problem", "nodes": ["CnjP1", "RP1"],
             "note": "The bibliography uses the key key-1 twice (BKS99 and H17), so \\cite{key-1} in the conjecture's attribution is ambiguous; origin_citation follows the text (Benjamini, Kalai and Schramm)."},
            {"category": "not_extracted", "nodes": [],
             "note": "Standard notions used but not defined in the paper (linear threshold function, Stab_rho, Maj_n, W^1, Inf_i, unbiased) get no nodes: the paper states none of them."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
