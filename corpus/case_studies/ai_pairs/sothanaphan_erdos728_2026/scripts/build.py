"""Build the SARANGA v7 extraction of Sothanaphan 2026 (arXiv 2601.07421),
"Resolution of Erdos Problem #728: a writeup of Aristotle's Lean proof".

Nodes, types and spans were chosen by reading the prepared source; this script
only slices the chosen spans out of facts.json's `source`, builds the JSON and
runs finalize()."""
import json, re, subprocess, sys, datetime, os, bisect
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/sothanaphan_erdos728_2026"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/sothanaphan_erdos728_2026.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_sothanaphan_erdos728_2026")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = sorted([s for s in facts["sections"] if s["inside"] is None], key=lambda s: s["start"])
SEC_STARTS = [s["start"] for s in SECS]

def sec_title(pos):
    i = bisect.bisect_right(SEC_STARTS, pos) - 1
    if i < 0:
        return ""
    s = SECS[i]
    return f"{s['number']} {s['title']}" if s["number"] else s["title"]

def ws(s):
    s = re.sub(r"\\label\s*\{[^{}]*\}", "", s)
    return re.sub(r"\s+", " ", s).strip()

def _find(start, end, lo=0, hi=None):
    hi = len(SRC) if hi is None else hi
    i = SRC.index(start, lo)
    assert i < hi, (start, "outside range")
    j = SRC.index(end, i) + len(end)
    assert j <= hi, (end, "outside range")
    return i, j

def span(start, end, after=None):
    """Verbatim span from `start` through `end` (first match after `after`)."""
    lo = SRC.index(after) if after else 0
    i, j = _find(start, end, lo)
    return ws(SRC[i:j]), i

def sub(fid, start, end):
    f = F[fid]
    i, j = _find(start, end, f["start"], f["end"])
    return ws(SRC[i:j])

def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])

nodes, edges = [], []
NODE = {}
def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw); NODE[kw["id"]] = kw; return kw
def env(fid, **kw):
    kw.setdefault("confidence", 1.0)
    return node(statement=fact(fid), section=sec_title(F[fid]["start"]), **kw)
def prose(start, end, after=None, **kw):
    st, pos = span(start, end, after)
    return node(statement=st, section=sec_title(pos), **kw)
def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis is not None:
        e["basis"] = basis
    e.update(kw); edges.append(e)
def mention(s, t, conf=0.95):
    """Mention stated by a \\ref: no basis (finalize gives it basis 'ref')."""
    edge(s, t, "uses", conf, None, mention=True)
def steps(parent, items, conf=0.75):
    """items: (id, name, subclass, statement, short[, parent_override])."""
    order = {}
    for it in items:
        sid, nm, subc, st, short = it[:5]
        par = it[5] if len(it) > 5 else parent
        order[par] = order.get(par, 0) + 1
        c = it[6] if len(it) > 6 else conf
        node(id=sid, type="proof_step", name=nm, subclass=subc, statement=st,
             statement_short=short, parent_id=par, step_order=order[par],
             confidence=c, section=NODE[parent]["section"], origin=NODE[parent]["origin"])

# =====================================================================
# Section 1: Introduction
# =====================================================================
prose("Erd\\H{o}s Problem \\#728 \\cite{Bloom728} asks how large the gap", "n!\\,k!.\n\\]",
      id="OpenP1", type="open_problem", name="Erdős Problem #728",
      confidence=0.85, origin="external",
      origin_citation="Erdős; Erdős Problems website #728 (Bloom); Erdős-Graham-Ruzsa-Straus 1975",
      also_stated_at=[span("Erd\\H{o}s Problem \\#728, as stated in \\cite{Bloom728}, asks how large",
                           "n!\\,(a+b-n)!.\n\\]")[0]],
      statement_short="How large can the gap $k=a+b-n$ be under the factorial divisibility $a!\\,b!\\mid n!\\,k!$?",
      tags=["factorial_divisibility", "erdos_problem"])

env("F1", id="TP1", type="theorem", name="Logarithmic gap window", main=True,
    assumptions=["Fix $0<C_1<C_2$.", "Let $0 < \\varepsilon < 1/2$."],
    conclusions=["There exist infinitely many $(a,b,n)\\in\\mathbb N^3$ with $\\varepsilon n \\le a,b \\le (1-\\varepsilon)n$ such that \\[ a!\\,b!\\mid n!\\,(a+b-n)!\\qquad\\text{and}\\qquad C_1\\log n < a+b-n < C_2\\log n. \\]"],
    also_stated_at=[span("For any constants $0<C_1<C_2$ and $0 < \\varepsilon < 1/2$", "C_2\\log n.\n\\]")[0]],
    statement_short="For any $0<C_1<C_2$ and $\\varepsilon$, infinitely many balanced triples with $a!b!\\mid n!(a+b-n)!$ and gap $a+b-n$ strictly between $C_1\\log n$ and $C_2\\log n$.",
    tags=["factorial_divisibility", "existence", "erdos_problem"])

env("F2", id="RP1", type="remark", name="Tao's observation that the result can be strengthened",
    origin="external", origin_citation="T. Tao, Erdős Problems forum #728",
    statement_short="Tao: the bottleneck $k e^{-\\tilde\\mu(M)/8}=o(1)$ in the union bound allows $k$ up to $\\exp(c\\sqrt{\\log n})$.",
    tags=["improvement", "bound"])

# =====================================================================
# Section 2: Related literature (cited results stated in full)
# =====================================================================
prose("Erd\\H{o}s' problem \\emph{Aufgabe~557}", "sharp up to the constant.",
      id="TP2", type="theorem", name="Erdős' bound for Aufgabe 557",
      confidence=0.8, origin="external", origin_citation="Erdős 1968 (Aufgabe 557, Elemente der Mathematik)",
      assumptions=["the stronger divisibility $a!\\,b!\\mid n!$"],
      conclusions=["an upper bound $a+b<n+O(\\log n)$ in this setting", "this is sharp up to the constant"],
      statement_short="If $a!\\,b!\\mid n!$ then $a+b<n+O(\\log n)$, and this is sharp up to the constant.",
      tags=["factorial_divisibility", "bound"])
prose("The published solutions show a strong", "\\binom{2n}{n}.\n\\]",
      id="TP3", type="theorem", name="Interval product divides the central binomial coefficient for almost all n",
      confidence=0.8, origin="external", origin_citation="published solutions to Erdős' Aufgabe 557 (1968)",
      assumptions=["a sufficiently small absolute constant $C>0$ and $a=\\lfloor C\\log n\\rfloor$"],
      conclusions=["one has for almost all $n$ the interval product divisibility \\[ (n+1)\\cdots(n+a)\\ \\Big|\\ \\binom{2n}{n}. \\]"],
      statement_short="For small $C>0$ and $a=\\lfloor C\\log n\\rfloor$, $(n+1)\\cdots(n+a)\\mid\\binom{2n}{n}$ for almost all $n$.",
      tags=["central_binomial_coefficient", "divisibility", "almost_all"])
prose("One of his main theorems shows that for each fixed", "(\\cite[Theorem~2]{Pomerance2015}).",
      id="TP4", type="theorem", name="Pomerance's theorem on n+k dividing the central binomial coefficient",
      confidence=0.85, origin="external", origin_citation="Pomerance 2015, Theorem 2",
      assumptions=["for each fixed $k\\ge 1$"],
      conclusions=["the set of $n$ for which $n+k$ divides $\\binom{2n}{n}$ has asymptotic density~$1$"],
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("Ford and Konyagin \\cite{FordKonyagin2021} prove that", "as $\\ell\\to\\infty$.",
      id="TP5", type="theorem", name="Ford-Konyagin density of n^l dividing the central binomial coefficient",
      confidence=0.85, origin="external", origin_citation="Ford & Konyagin 2021",
      assumptions=["for each fixed $\\ell\\in\\mathbb N$"],
      conclusions=["the set of $n$ such that $n^\\ell\\mid \\binom{2n}{n}$ has a positive asymptotic density $c_\\ell$",
                   "they obtain an asymptotic formula for $c_\\ell$ as $\\ell\\to\\infty$"],
      statement_short="For fixed $\\ell$, $\\{n: n^\\ell\\mid\\binom{2n}{n}\\}$ has positive density $c_\\ell$, with an asymptotic formula for $c_\\ell$.",
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("They also show that $\\#\\{n\\le x", "for an explicit constant $c$.",
      id="TP6", type="theorem", name="Ford-Konyagin count of n coprime to the central binomial coefficient",
      confidence=0.8, origin="external", origin_citation="Ford & Konyagin 2021",
      assumptions=[], conclusions=["$\\#\\{n\\le x:(n,\\binom{2n}{n})=1\\}\\sim c x/\\log x$ for an explicit constant $c$"],
      tags=["central_binomial_coefficient", "coprimality", "asymptotic_count"])
prose("Croot, Mousavi, and Schmidt \\cite{CrootMousaviSchmidt2024} study", "(j=1,\\dots,r).\n\\]",
      id="TP7", type="theorem", name="Croot-Mousavi-Schmidt carry-poor integers in several bases",
      confidence=0.8, origin="external", origin_citation="Croot, Mousavi & Schmidt 2024",
      assumptions=["any fixed $r\\ge 1$", "any $0<\\varepsilon<1/(20r^2)$", "any distinct primes $p_1,\\dots,p_r\\ge p_0(r,\\varepsilon)$"],
      conclusions=["there exist infinitely many $n$ for which \\[ \\nu_{p_j}\\!\\left(\\binom{2n}{n}\\right)\\ \\le\\ \\varepsilon\\,\\frac{\\log n}{\\log p_j}\\qquad (j=1,\\dots,r). \\]"],
      statement_short="For large distinct primes $p_1,\\dots,p_r$, infinitely many $n$ have $\\nu_{p_j}\\binom{2n}{n}\\le\\varepsilon\\log n/\\log p_j$ for all $j$.",
      tags=["central_binomial_coefficient", "p_adic_valuation", "carries"])
prose("For distinct coprime bases $g_1,\\dots,g_r$", "simultaneously for all $i$.",
      id="TP8", type="theorem", name="Bloom-Croot integers with small digits in multiple bases",
      confidence=0.8, origin="external", origin_citation="Bloom & Croot 2025",
      assumptions=["distinct coprime bases $g_1,\\dots,g_r$ that are sufficiently large, depending on $r$", "any $\\varepsilon>0$"],
      conclusions=["they produce infinitely many $n$ for which all but $\\varepsilon\\log n$ base-$g_i$ digits are $\\le g_i/2$ simultaneously for all $i$"],
      statement_short="For large coprime bases $g_i$, infinitely many $n$ have all but $\\varepsilon\\log n$ digits $\\le g_i/2$ in every base $g_i$.",
      tags=["digits", "multiple_bases", "carries"])

# =====================================================================
# Section 3: Reduction to a valuation inequality
# =====================================================================
prose("Let $m\\ge 1$ and $k\\ge 1$ be integers and set", "\\end{equation}", after="\\section{Reduction",
      id="DP1", type="definition", name="The triple n=2m, b=m, a=m+k",
      confidence=0.8, definiendum=["$n$", "$b$", "$a$"],
      statement_short="Parametrize the triple by $n=2m$, $b=m$, $a=m+k$, so that the gap $a+b-n$ equals $k$.",
      tags=["change_of_variables"])
env("F3", id="EP1", type="equation", name="Change of variables (1)")
prose("We will choose a large scale $M$", "search for some $m\\in[M,2M]$.",
      id="DP2", type="definition", name="Scale M", confidence=0.7, definiendum="$M$",
      tags=["scale"])
prose("We set\n\\begin{equation}\\label{eq:kval}", "where $c>0$ is a constant.",
      id="DP3", type="definition", name="Gap length k = floor(c log M)", confidence=0.8,
      definiendum=["$k$", "$c$"], tags=["parameter_choice"])
env("F4", id="EP2", type="equation", name="Choice of k (2)")
env("F5", id="EP3", type="equation", name="Target factorial divisibility (3)",
    statement_short="The divisibility to prove: $(m+k)!\\,m!\\mid(2m)!\\,k!$.")
env("F6", id="LP1", type="lemma", name="Binomial reformulation", rigor="semi_formal",
    assumptions=["For all $m,k\\in\\mathbb{N}$"],
    conclusions=["(m+k)!\\,m!\\ \\mid\\ (2m)!\\,k! \\quad\\Longleftrightarrow\\quad \\binom{m+k}{k}\\ \\Big|\\ \\binom{2m}{m}"],
    equivalent_conditions=["(m+k)!\\,m!\\ \\mid\\ (2m)!\\,k!", "\\binom{m+k}{k}\\ \\Big|\\ \\binom{2m}{m}"],
    statement_short="$(m+k)!\\,m!\\mid(2m)!\\,k!$ iff $\\binom{m+k}{k}\\mid\\binom{2m}{m}$.",
    tags=["binomial_coefficients", "divisibility"])
env("F7", id="PP1", type="proof", name="Proof of the binomial reformulation",
    statement_short="Immediate (dividing both sides by $m!^2k!$); no argument given.", proof_strategy=["direct"])
prose("Fix a prime $p$. Define", "\\nu_p(m+i).\n\\]", after="\\begin{proof}\nImmediate.",
      id="DP4", type="definition", name="kappa_p, W_p and V_p", confidence=0.85,
      definiendum=["$\\kappa_p(m)$", "$W_p(m,k)$", "$V_p(m,k)$"],
      also_stated_at=[span("where $V_p(m,k):=\\max_{1\\le i\\le k}", "\\nu_p\\binom{2m}{m}$.")[0]],
      statement_short="$\\kappa_p(m)=\\nu_p\\binom{2m}{m}$, $W_p(m,k)=\\nu_p\\prod_{i\\le k}(m+i)$, $V_p(m,k)=\\max_{i\\le k}\\nu_p(m+i)$.",
      tags=["p_adic_valuation"])
env("F8", id="EP4", type="equation", name="Valuation identity (4)",
    statement_short="$\\nu_p\\binom{m+k}{k}=W_p(m,k)-\\nu_p(k!)$.")
env("F9", id="LP2", type="lemma", name="Valuation reduction",
    assumptions=["For all primes $p$ and all $m,k$"],
    conclusions=["\\nu_p\\!\\left(\\binom{m+k}{k}\\right)\\le \\kappa_p(m) \\quad\\Longleftrightarrow\\quad W_p(m,k)\\le \\kappa_p(m)+\\nu_p(k!)"],
    equivalent_conditions=["\\nu_p\\!\\left(\\binom{m+k}{k}\\right)\\le \\kappa_p(m)", "W_p(m,k)\\le \\kappa_p(m)+\\nu_p(k!)"],
    statement_short="$\\nu_p\\binom{m+k}{k}\\le\\kappa_p(m)$ iff $W_p(m,k)\\le\\kappa_p(m)+\\nu_p(k!)$.",
    tags=["p_adic_valuation", "reduction"])
env("F10", id="PP2", type="proof", name="Proof of the valuation reduction",
    statement_short="Rearrange the identity (4).", proof_strategy=["direct"])
prose("Thus, it suffices to show $W_p(m,k)", "for every prime $p$.", after="Immediate from \\eqref{eq:val-reduction}",
      id="RP2", type="remark", name="Reduction to W_p <= kappa_p + nu_p(k!)", confidence=0.7,
      statement_short="By Lemmas 1-2, it suffices to show $W_p(m,k)\\le\\kappa_p(m)+\\nu_p(k!)$ for every prime $p$.",
      tags=["reduction"])
env("F11", id="RP3", type="remark", name="Main terms of W_p and nu_p(k!) cancel", rigor="heuristic",
    statement_short="For small primes both $W_p(m,k)$ and $\\nu_p(k!)$ are typically $\\sim k/(p-1)$, so the subtraction helps.",
    tags=["heuristic", "p_adic_valuation"])
env("F12", id="LP3", type="lemma", name="Kummer's theorem", origin="external",
    origin_citation="Kummer (standard, uncited)",
    also_stated_at=[span("Kummer's theorem identifies $\\kappa_p(m)$", "in base~$p$.")[0],
                    span("By Kummer's theorem, $\\nu_{p}\\!\\bigl(\\binom{2n}{n}\\bigr)$ equals", "in base $p$.")[0]],
    assumptions=["For a prime $p$"],
    conclusions=["$\\kappa_p(m)$ equals the number of carries when adding $m+m$ in base $p$"],
    tags=["carries", "p_adic_valuation", "foundational"])
env("F13", id="LP4", type="lemma", name="Interval valuation bound",
    assumptions=["For every prime $p$ and all $m,k$"],
    conclusions=["W_p(m,k)\\ \\le\\ \\nu_p(k!) + V_p(m,k)"],
    statement_short="$W_p(m,k)\\le\\nu_p(k!)+V_p(m,k)$.", tags=["p_adic_valuation", "bound"])
env("F14", id="PP3", type="proof", name="Proof of the interval valuation bound",
    proof_strategy=["direct"],
    statement_short="Write $W_p=\\sum_j N_j$ with $N_j$ the multiples of $p^j$ in the block; bound $N_j\\le\\lfloor k/p^j\\rfloor+1$ for $j\\le J$ and $N_j\\le1$ above, then compare with Legendre's formula.",
    tags=["counting"])
steps("PP3", [
    ("PSP1", "Count multiples of p^j", "introduce_variable",
     sub("F14", "For $j\\ge 1$ let", "contributes $1$ to $N_j$."),
     "Introduce $N_j$ and write $W_p(m,k)=\\sum_j N_j$."),
    ("PSP2", "Bound N_j by ceil(k/p^j)", "bound_estimate",
     sub("F14", "Among $k$ consecutive integers", "(j\\ge 1).\n\\]"),
     "Among $k$ consecutive integers at most $\\lceil k/p^j\\rceil$ are multiples of $p^j$."),
    ("PSP3", "Split at J = floor(log_p k)", "bound_estimate",
     sub("F14", "Let $J:=\\lfloor \\log_p k\\rfloor$", "+ V_p(m,k).\n\\]"),
     "For $j\\le J$ use $\\lfloor k/p^j\\rfloor+1$, for $J<j\\le V_p$ use $N_j\\le1$, and $N_j=0$ beyond $V_p$."),
    ("PSP4", "Apply Legendre's formula", "conclude",
     sub("F14", "By Legendre's formula", "This establishes the claim."),
     "Legendre's formula identifies $\\sum_{j\\le J}\\lfloor k/p^j\\rfloor$ with $\\nu_p(k!)$."),
])
prose("Combining Lemma~\\ref{lem:val-reduction} with Lemma~\\ref{lem:W-upper}", "for every prime $p$}.\n\\]",
      id="RP4", type="remark", name="Reduction to V_p <= kappa_p", confidence=0.75,
      statement_short="By Lemmas 2 and 4 it is enough to show $V_p(m,k)\\le\\kappa_p(m)$ for every prime $p$.",
      tags=["reduction"])

# =====================================================================
# Section 4: Prime-by-prime analysis
# =====================================================================
env("F15", id="LP5", type="lemma", name="Large prime lemma",
    assumptions=["$p$ is prime and $p>2k$", "for all $m$"],
    conclusions=["\\kappa_p(m)\\ \\ge\\ W_p(m,k) = V_p(m,k)"],
    statement_short="For primes $p>2k$, $\\kappa_p(m)\\ge W_p(m,k)=V_p(m,k)$ for every $m$.",
    tags=["p_adic_valuation", "carries", "large_primes"])
env("F16", id="PP4", type="proof", name="Proof of the large prime lemma",
    proof_strategy=["case_analysis", "direct"],
    statement_short="At most one $m+i$ is divisible by each $p^j$, so $W_p=V_p$. If $p^J\\mid m+i$ then the low $J$ digits of $m$ are those of $p^J-i$, all $\\ge(p+1)/2$, forcing $J$ carries (Kummer).",
    tags=["carries"])
steps("PP4", [
    ("PSP5", "W_p equals V_p for p > k", "bound_estimate",
     sub("F16", "Because $p>k$", "Consequently, $W_p(m,k)=V_p(m,k)$."),
     "Since $p>k$, each $p^j$ divides at most one of $m+1,\\dots,m+k$, so $W_p=V_p$."),
    ("PSP6", "Case V_p = 0", "case_split",
     sub("F16", "If $V_p(m,k)=0$", "the claim is trivial."),
     "Trivial case $V_p(m,k)=0$."),
    ("PSP7", "Case V_p = J >= 1", "case_split",
     sub("F16", "Otherwise let $J:=V_p(m,k)\\ge 1$", "$\\kappa_p(m)\\ge J$."),
     "Case $J=V_p(m,k)\\ge1$: show $J$ carries in the low digits."),
    ("PSP8", "Pick the index attaining the maximum", "introduce_variable",
     sub("F16", "Otherwise let $J:=V_p(m,k)\\ge 1$", "with $p\\nmid u$."),
     "Pick $i$ with $p^J\\mid m+i$.", "PSP7"),
    ("PSP9", "Low digits of m are those of p^J - i", "algebraic_manipulation",
     sub("F16", "Since $i\\le k < p/2$", "agree with those of $p^J-i$."),
     "$m\\equiv -i \\pmod{p^J}$, so the lowest $J$ base-$p$ digits of $m$ are those of $p^J-i$.", "PSP7"),
    ("PSP10", "Digits of p^J - i are large", "bound_estimate",
     sub("F16", "But $p^J-i$ has base-$p$ expansion", "are $\\ge (p+1)/2$."),
     "Those digits are $p-i$ and $p-1$, all $\\ge(p+1)/2$.", "PSP7"),
    ("PSP11", "Large digits force J carries; apply Kummer", "conclude",
     sub("F16", "In the addition $m+m$ in base $p$", "$\\kappa_p(m)\\ge J$."),
     "Each such digit forces a carry, so Kummer's theorem gives $\\kappa_p(m)\\ge J$.", "PSP7"),
])
prose("Concretely, set\n\\[\n\\eta:=", "{\\log p}\\right\\rfloor.\n\\]",
      id="DP5", type="definition", name="Digit depth L_p", confidence=0.85,
      definiendum=["$\\eta$", "$L_p$"],
      statement_short="Fix $\\eta=1/10$ and the digit depth $L_p=\\lfloor(1-\\eta)\\log M/\\log p\\rfloor$, so $p^{L_p}\\le M^{1-\\eta}$.",
      tags=["parameter_choice", "digits"])
prose("Among residues modulo $p^{L_p}$, the base-$p$ digits are uniform", "\\{0,1,\\dots,p-1\\}$.",
      id="ClP1", type="claim", name="Digits of a uniform residue are uniform", confidence=0.7,
      origin="external", origin_citation="standard (uncited)",
      assumptions=["Among residues modulo $p^{L_p}$"],
      conclusions=["the base-$p$ digits are uniform in $\\{0,1,\\dots,p-1\\}$"],
      tags=["digits", "uniform_distribution"])
prose("A digit is at least $\\lceil p/2\\rceil$ with probability", "\\mu_p:=L_p\\,\\theta(p).\n\\]",
      id="DP6", type="definition", name="Large-digit probability theta(p) and mean mu_p", confidence=0.85,
      definiendum=["$\\theta(p)$", "$\\mu_p$"],
      statement_short="$\\theta(p)$ is the probability a uniform digit is $\\ge\\lceil p/2\\rceil$ ($1/2$ for $p=2$, $(p-1)/(2p)$ otherwise); $\\mu_p=L_p\\theta(p)$.",
      tags=["digits", "probability"])
prose("Let $X_p(m)$ be the number of the first $L_p$", "$\\ge \\lceil p/2\\rceil$.",
      id="DP7", type="definition", name="Large-digit count X_p(m)", confidence=0.85,
      definiendum="$X_p(m)$", genus="the number of the first $L_p$ base-$p$ digits of $m$",
      differentia=["which are $\\ge \\lceil p/2\\rceil$"], tags=["digits"])
env("F17", id="LP6", type="lemma", name="Forced carries from large digits",
    assumptions=["For every prime $p$ and every $m$"],
    conclusions=["\\kappa_p(m)\\ \\ge\\ X_p(m)"],
    statement_short="$\\kappa_p(m)\\ge X_p(m)$: every large low digit forces a carry when doubling.",
    tags=["carries", "digits"])
env("F18", id="PP5", type="proof", name="Proof of forced carries", proof_strategy=["direct"],
    statement_short="A digit $a_j\\ge\\lceil p/2\\rceil$ gives $2a_j\\ge p$, so a carry occurs at position $j$ whatever the incoming carry.")
steps("PP5", [
    ("PSP12", "Digit-wise doubling with carries", "setup",
     sub("F18", "Write $m$ in base $p$", "c_{j-1}\\in\\{0,1\\}$."),
     "Write $m$ in base $p$ and describe the doubling digit by digit."),
    ("PSP13", "A large digit forces a carry", "bound_estimate",
     sub("F18", "If $a_j\\ge \\lceil p/2\\rceil$", "at position $j$."),
     "$a_j\\ge\\lceil p/2\\rceil$ forces a carry at position $j$."),
    ("PSP14", "Count the forced carries", "conclude",
     sub("F18", "Therefore, each of the", "produces a carry."),
     "Each of the $X_p(m)$ counted positions produces a carry."),
])
prose("We set\n\\[\nJ_p:=", "$V_p(m,k)<J_p+t(M)$.",
      id="DP8", type="definition", name="Spike threshold J_p + t(M) and the no-spike condition", confidence=0.85,
      definiendum=["$J_p$", "$t(M)$", "no-spike condition"],
      statement_short="$J_p=\\lfloor\\log_p k\\rfloor$, $t(M)=\\lceil10\\log\\log M\\rceil$; no-spike means $V_p(m,k)<J_p+t(M)$.",
      tags=["parameter_choice", "p_adic_valuation"])
prose("On the other hand, we will also require the \\emph{carry} condition", "$X_p(m)\\ge \\mu_p/2$.",
      id="DP9", type="definition", name="Carry condition", confidence=0.8,
      definiendum="carry condition", tags=["carries"])
env("F19", id="LP7", type="lemma", name="Threshold inequality",
    assumptions=["for all $M\\ge M_0$ and all primes $p\\le 2k$"],
    conclusions=["There exists $M_0$ such that", "\\frac{\\mu_p}{2}\\ \\ge\\ J_p+t(M)+3"],
    statement_short="For large $M$ and all primes $p\\le 2k$, $\\mu_p/2\\ge J_p+t(M)+3$.",
    tags=["bound", "asymptotics"])
env("F20", id="PP6", type="proof", name="Proof of the threshold inequality", proof_strategy=["direct"],
    statement_short="$\\theta(p)\\ge1/3$ and $p\\le 2c\\log M$ give $\\mu_p/2\\gg\\log M/\\log\\log M$, while $J_p+t(M)\\ll\\log\\log M$.")
steps("PP6", [
    ("PSP15", "Lower bound mu_p/2 by L_p/6", "bound_estimate",
     sub("F20", "We have $\\theta(p)\\ge 1/3$", "-1\\right).\n\\]"),
     "Use $\\theta(p)\\ge1/3$ and the floor in $L_p$."),
    ("PSP16", "Use p <= 2c log M", "bound_estimate",
     sub("F20", "Since $p\\le 2k\\le 2c\\log M$", "- \\frac16.\n\\]"),
     "Substitute $p\\le 2c\\log M$ to get a bound uniform in $p$."),
    ("PSP17", "Compare growth rates", "conclude",
     sub("F20", "The right-hand side is $\\asymp", "holds for all large $M$."),
     "$\\log M/\\log\\log M$ beats $J_p+t(M)\\ll\\log\\log M$."),
])
prose("Now assume $M$ is large enough that Lemma~\\ref{lem:weak-threshold} holds.", "as desired.",
      id="ClP2", type="claim", name="Carry and no-spike conditions give V_p <= kappa_p", confidence=0.75,
      assumptions=["Now assume $M$ is large enough that Lemma~\\ref{lem:weak-threshold} holds.",
                   "Suppose $m\\in[M,2M]$ satisfies the two conditions \\[ X_p(m)\\ \\ge\\ \\frac{\\mu_p}{2} \\qquad\\text{and}\\qquad V_p(m,k)\\ <\\ J_p+t(M). \\]"],
      conclusions=["$V_p(m,k)\\le \\kappa_p(m)$"],
      statement_short="If $X_p(m)\\ge\\mu_p/2$ and $V_p(m,k)<J_p+t(M)$ then $V_p<J_p+t\\le\\mu_p/2\\le X_p\\le\\kappa_p$.",
      tags=["carries", "p_adic_valuation"])
prose("Thus, we need to find such $m$, which we will call", "\\emph{good for $p$}.",
      id="DP10", type="definition", name="Good for p", confidence=0.85,
      definiendum="good for $p$", tags=["carries"])
env("F21", id="DP11", type="definition", name="Bad carry set", definiendum="$\\mathrm{BadCarry}_p(M)$",
    genus="the set of $m\\in[M,2M]\\cap\\mathbb{N}$", differentia=["X_p(m) < \\mu_p/2"], tags=["carries"])
env("F22", id="DP12", type="definition", name="Bad spike set", definiendum="$\\mathrm{BadSpike}_p(M)$",
    genus="the set of $m\\in[M,2M]\\cap\\mathbb{N}$", differentia=["V_p(m,k)\\ge J_p+t(M)"], tags=["p_adic_valuation"])
prose("Let $\\mathrm{Bad}(M)$ be the union of these sets:", "\\mathrm{BadSpike}_p(M)\\big).\n\\]",
      id="DP13", type="definition", name="Bad set Bad(M)", confidence=0.85, definiendum="$\\mathrm{Bad}(M)$",
      statement_short="$\\mathrm{Bad}(M)$ is the union over primes $p\\le 2k$ of the bad-carry and bad-spike sets.")
env("F23", id="LP8", type="lemma", name="Residue-class counting",
    assumptions=["Let $Q\\ge 1$ and $S\\subset \\mathbb{Z}/Q\\mathbb{Z}$."],
    conclusions=["\\#\\{m\\in[M,2M]\\cap\\mathbb{N}:\\ m\\bmod Q\\in S\\} \\le |S|\\left(\\frac{M+1}{Q}+2\\right)"],
    statement_short="At most $|S|((M+1)/Q+2)$ integers of $[M,2M]$ lie in $|S|$ given residue classes mod $Q$.",
    tags=["counting", "residue_classes"])
env("F24", id="PP7", type="proof", name="Proof of residue-class counting", proof_strategy=["direct"],
    statement_short="Each residue class occurs at most $(M+1)/Q+2$ times; sum over $S$.")
env("F25", id="LP9", type="lemma", name="Uniformity consequence",
    assumptions=["Assume $Q\\le M^{1-\\eta}$", "let $S\\subset \\mathbb{Z}/Q\\mathbb{Z}$."],
    conclusions=["\\frac{1}{M+1}\\#\\{m\\in[M,2M]\\cap\\mathbb{N}:\\ m\\bmod Q\\in S\\} \\ \\le\\ \\frac{|S|}{Q} + \\frac{2}{M^{\\eta}}"],
    statement_short="For $Q\\le M^{1-\\eta}$, the proportion of $[M,2M]$ in $S$ mod $Q$ is at most $|S|/Q+2M^{-\\eta}$.",
    tags=["counting", "residue_classes"])
env("F26", id="PP8", type="proof", name="Proof of the uniformity consequence", proof_strategy=["direct"],
    statement_short="Divide the residue-class count by $M+1$ and use $|S|\\le Q$.")
env("F27", id="RP5", type="remark", name="Uniformity consequence is only used in the Lean file",
    statement_short="Lemma 9 is not used in the writeup, only in the Lean formalization.")
prose("Write residues $r\\bmod p^{L_p}$ in base $p$:", "X(r):=\\sum_{j=0}^{L_p-1}\\xi_j(r)$.",
      id="DP14", type="definition", name="Large-digit indicators xi_j(r) and count X(r)", confidence=0.8,
      definiendum=["$\\xi_j(r)$", "$X(r)$"],
      statement_short="For a residue $r$ mod $p^{L_p}$ with digits $a_j$, $\\xi_j(r)=1$ iff $a_j\\ge\\lceil p/2\\rceil$ and $X(r)=\\sum_j\\xi_j(r)$.",
      tags=["digits"])
prose("We have that $X(r)$ is exactly a binomial variable", "with mean $\\mu_p=L_p\\theta(p)$.",
      id="ClP3", type="claim", name="X(r) is binomial", confidence=0.75,
      assumptions=[], conclusions=["$X(r)$ is exactly a binomial variable $\\mathrm{Bin}(L_p,\\theta(p))$ with mean $\\mu_p=L_p\\theta(p)$"],
      statement_short="Over uniform residues mod $p^{L_p}$, $X(r)\\sim\\mathrm{Bin}(L_p,\\theta(p))$.",
      tags=["probability", "digits"])
env("F28", id="LP10", type="lemma", name="Chernoff lower tail", origin="external",
    origin_citation="Chernoff bound (standard, uncited)",
    assumptions=["$X\\sim \\mathrm{Bin}(L,q)$ has mean $\\mu=Lq$"],
    conclusions=["\\mathbb{P}(X\\le \\mu/2)\\ \\le\\ e^{-\\mu/8}"],
    tags=["concentration", "probability"])
env("F29", id="PP9", type="proof", name="Proof of the Chernoff lower tail", proof_strategy=["direct"],
    statement_short="Standard Chernoff bound $\\mathbb{P}(X\\le(1-\\delta)\\mu)\\le e^{-\\delta^2\\mu/2}$ with $\\delta=1/2$.")
prose("Let $\\mathcal{R}_p(M)\\subset", "$X(r)\\le \\mu_p/2$.",
      id="DP15", type="definition", name="Bad residue set R_p(M)", confidence=0.85,
      definiendum="$\\mathcal{R}_p(M)$", genus="the set of residues", differentia=["$X(r)\\le \\mu_p/2$"])
prose("Lemma~\\ref{lem:chernoff} gives $|\\mathcal{R}_p(M)|", "e^{-\\mu_p/8}$.",
      id="ClP4", type="claim", name="Size of the bad residue set", confidence=0.75,
      assumptions=[], conclusions=["$|\\mathcal{R}_p(M)|\\le p^{L_p}e^{-\\mu_p/8}$"],
      tags=["bound", "concentration"])
env("F30", id="LP11", type="lemma", name="Bad-carry count",
    assumptions=["For each prime $p\\le 2k$"],
    conclusions=["|\\mathrm{BadCarry}_p(M)| \\ \\le\\ (M+1)e^{-\\mu_p/8}+2p^{L_p}"],
    statement_short="$|\\mathrm{BadCarry}_p(M)|\\le(M+1)e^{-\\mu_p/8}+2p^{L_p}$.",
    tags=["counting", "carries"])
env("F31", id="PP10", type="proof", name="Proof of the bad-carry count", proof_strategy=["direct"],
    statement_short="Apply residue-class counting with $Q=p^{L_p}$ and $S=\\mathcal{R}_p(M)$.")
env("F32", id="LP12", type="lemma", name="Bad-spike count",
    assumptions=["For each prime $p\\le 2k$"],
    conclusions=["|\\mathrm{BadSpike}_p(M)| \\ \\le\\ k\\left(\\frac{M+1}{p^{J_p+t(M)}}+2\\right)",
                 "|\\mathrm{BadSpike}_p(M)|\\ \\le\\ (M+1)\\,p^{1-t(M)} + 2k"],
    statement_short="$|\\mathrm{BadSpike}_p(M)|\\le k((M+1)p^{-J_p-t(M)}+2)\\le(M+1)p^{1-t(M)}+2k$.",
    tags=["counting", "p_adic_valuation"])
env("F33", id="PP11", type="proof", name="Proof of the bad-spike count", proof_strategy=["direct"],
    statement_short="A spike puts $m$ in one class $-i$ mod $p^{J_p+t(M)}$; count each by residue-class counting and sum over $i\\le k$.")
steps("PP11", [
    ("PSP18", "A spike fixes a residue class", "setup",
     sub("F33", "If $V_p(m,k)\\ge J_p+t(M)$", "\\pmod{p^{J_p+t(M)}}$."),
     "A spike means $m\\equiv -i \\pmod{p^{J_p+t(M)}}$ for some $i\\le k$."),
    ("PSP19", "Count each class", "apply_lemma",
     sub("F33", "For a fixed $i$, Lemma~\\ref{lem:residue-uniform}", "solutions in $[M,2M]$."),
     "Residue-class counting with a singleton $S$."),
    ("PSP20", "Sum over i", "conclude",
     sub("F33", "Summing over the $k$ choices", "The second bound is immediate."),
     "Sum over the $k$ values of $i$."),
])
env("F34", id="LP13", type="lemma", name="Bad set size",
    assumptions=["for all $M\\ge M_0$"],
    conclusions=["There exists $M_0$ such that", "$|\\mathrm{Bad}(M)|<M+1$"],
    statement_short="For large $M$, $|\\mathrm{Bad}(M)|<M+1$.", tags=["union_bound", "counting"])
env("F35", id="PP12", type="proof", name="Proof that the bad set is small", proof_strategy=["probabilistic", "direct"],
    statement_short="Union bound over primes $p\\le 2k$: carry failures total $(M+1)\\,2k\\,e^{-\\tilde\\mu/8}+4kM^{1-\\eta}=o(M)$, spike failures $(M+1)\\,2k\\,2^{1-t(M)}+4k^2=o(M)$. The key step is $k e^{-\\tilde\\mu(M)/8}=o(1)$ since $\\tilde\\mu\\asymp\\log M/\\log\\log M$.",
    tags=["union_bound"])
steps("PP12", [
    ("PSP21", "Sum the two bounds over primes", "setup",
     sub("F35", "We sum the bounds from Lemmas", "M^{1-\\eta}.\n\\]"),
     "Sum Lemmas 11 and 12 over $p\\le 2k$, using $p^{L_p}\\le M^{1-\\eta}$."),
    ("PSP22", "Carry failures: sum", "bound_estimate",
     sub("F35", "For carry failures:", "4k\\,M^{1-\\eta}.\n\\]"),
     "Bound the carry-failure sum by $(M+1)2k\\max_p e^{-\\mu_p/8}+4kM^{1-\\eta}$."),
    ("PSP23", "Uniform lower bound for mu_p", "bound_estimate",
     sub("F35", "As in the proof of Lemma \\ref{lem:weak-threshold}", "uniformly for all $p\\le 2k$."),
     "$\\mu_p\\ge\\tilde\\mu(M)$ uniformly for $p\\le 2k$."),
    ("PSP24", "Carry failures are o(M)", "bound_estimate",
     sub("F35", "Since $\\tilde{\\mu}(M)\\asymp", "the carry sum is $<(M+1)/3$."),
     "$k e^{-\\tilde\\mu/8}=o(1)$, so the carry sum is $<(M+1)/3$."),
    ("PSP25", "Spike failures: sum", "bound_estimate",
     sub("F35", "For spike failures:", "prime counting function."),
     "Bound the spike sum by $(M+1)2k\\,2^{1-t(M)}+4k^2$."),
    ("PSP26", "Spike failures are o(M)", "bound_estimate",
     sub("F35", "Because $t(M)=\\lceil 10\\log\\log M\\rceil$", "the spike sum is also $<(M+1)/3$."),
     "$t(M)=\\lceil10\\log\\log M\\rceil$ makes the spike sum $<(M+1)/3$."),
    ("PSP27", "Conclude by the union bound", "conclude",
     sub("F35", "Therefore $|\\mathrm{Bad}(M)|<M+1$", "sufficiently large $M$."),
     "Add the two sums."),
])
env("F36", id="LP14", type="lemma", name="Existence of a good m",
    assumptions=["For all sufficiently large $M$"],
    conclusions=["there exists $m\\in[M,2M]\\cap\\mathbb{N}$ such that for every prime $p\\le 2k$, \\[ X_p(m)\\ge \\mu_p/2 \\quad\\text{and}\\quad V_p(m,k)<J_p+t(M). \\]"],
    statement_short="For large $M$ some $m\\in[M,2M]$ satisfies the carry and no-spike conditions for every prime $p\\le 2k$.",
    tags=["existence", "carries"])
env("F37", id="PP13", type="proof", name="Proof of the existence of a good m", proof_strategy=["probabilistic"],
    statement_short="Pigeonhole: the interval has $M+1$ integers and the bad set fewer.")

# =====================================================================
# Section 5: Completion of the proof
# =====================================================================
env("F38", id="PP14", type="proof", name="Proof of the logarithmic gap window",
    proof_strategy=["construction", "direct"],
    statement_short="Take $c\\in(C_1,C_2)$, $k=\\lfloor c\\log M\\rfloor$ and a good $m\\in[M,2M]$; small and large primes both give $V_p\\le\\kappa_p$, the reductions give the divisibility for $(n,b,a)=(2m,m,m+k)$, and $k/\\log n\\to c$.")
steps("PP14", [
    ("PSP28", "Choose c, k and a good m", "apply_lemma",
     sub("F38", "Choose any constant $c$", "for all primes $p\\le 2k$."),
     "Pick $c\\in(C_1,C_2)$, $k=\\lfloor c\\log M\\rfloor$ and a good $m$ by Lemma 14."),
    ("PSP29", "Small primes", "apply_lemma",
     sub("F38", "Fix such an $m$.", "imply $V_p(m,k)\\le \\kappa_p(m)$."),
     "For $p\\le 2k$ the good-$m$ conditions give $V_p\\le\\kappa_p$."),
    ("PSP30", "Large primes", "apply_lemma",
     sub("F38", "For primes $p>2k$, Lemma~\\ref{lem:large-primes}", "\\le \\kappa_p(m)$."),
     "For $p>2k$ use the large prime lemma."),
    ("PSP31", "Chain the reductions to the divisibility", "apply_lemma",
     sub("F38", "Therefore, using Lemma~\\ref{lem:W-upper}", "a:=m+k.\n\\]"),
     "Lemmas 4, 2, 1 turn $V_p\\le\\kappa_p$ into the factorial divisibility."),
    ("PSP32", "Window bounds remain", "setup",
     sub("F38", "It remains to verify the window bounds.", "Recall $k=a+b-n$."),
     "Only the window bounds remain; recall $k=a+b-n$."),
    ("PSP33", "k / log n tends to c", "bound_estimate",
     sub("F38", "Since $m\\in[M,2M]$, $\\log n", "< C_2\\log n.\n\\]"),
     "$\\log n=\\log M+O(1)$ so $k/\\log n\\to c\\in(C_1,C_2)$."),
    ("PSP34", "Infinitely many triples", "conclude",
     sub("F38", "Letting $M\\to\\infty$", "infinitely many triples."),
     "Let $M\\to\\infty$."),
])

# =====================================================================
# Appendix: beyond this proof
# =====================================================================
env("F39", id="TP9", type="theorem", name="General density-one gap theorem", rigor="semi_formal",
    assumptions=["Consider the set $S$ of $m \\in \\mathbb{N}$ such that, for all $0 \\le k \\le \\exp(c_1 \\sqrt{\\log m})$, \\[ \\nu_p\\left(\\binom{2m}{m}\\right) - \\nu_p\\left(\\binom{m+k}{m}\\right) \\ge c_2 \\frac{\\log m}{\\log p} \\cdot [p \\le 2k] \\] for all primes $p$."],
    conclusions=["There exist absolute constants $c_1,c_2 > 0$ with the following properties.", "Then $S$ has asymptotic density $1$."],
    statement_short="For small absolute $c_1,c_2$, almost all $m$ satisfy $\\kappa_p(m)-\\nu_p\\binom{m+k}{m}\\ge c_2\\log m/\\log p$ for all $p\\le 2k$ and $k\\le e^{c_1\\sqrt{\\log m}}$.",
    tags=["central_binomial_coefficient", "density", "p_adic_valuation"])
env("F40", id="PP15", type="proof", name="Sketch of proof of the general theorem", proof_strategy=["probabilistic"],
    statement_short="Rerun the main argument with $t(M)$ of order $\\sqrt{\\log M}$: the threshold lemma still gives the $c_2\\log m/\\log p$ gap and the union bound still gives $|\\mathrm{Bad}(M)|=o(M)$.")
steps("PP15", [
    ("PSP35", "Reduce to a gap for kappa_p - V_p", "setup",
     sub("F40", "If we follow the reductions", "for primes $p \\le 2k$."),
     "By the earlier reductions it suffices to show $\\kappa_p-V_p\\ge c_2\\log m/\\log p$ for $p\\le 2k$."),
    ("PSP36", "Leave t(M) free", "setup",
     sub("F40", "Consider $m \\in [M, 2M]$ as before.", "unspecified for now."),
     "Work on $[M,2M]$ with $t(M)$ still to be chosen."),
    ("PSP37", "Threshold lemma gives the gap", "apply_lemma",
     sub("F40", "If we look at Lemma \\ref{lem:weak-threshold}", "as required."),
     "The threshold lemma yields a gap of order $\\log m/\\log p$."),
    ("PSP38", "Union bound with t(M) of order sqrt(log M)", "conclude",
     sub("F40", "The remaining thing to consider", "this choice still works."),
     "The union bound still gives $o(M)$ bad $m$ when $t(M)\\asymp\\sqrt{\\log M}$, compatible with the threshold lemma."),
])
prose("To solve problem \\#728 \\cite{Bloom728}, it is enough", "immediate from the theorem.",
      id="RP6", type="remark", name="Problem #728 from the general theorem", confidence=0.75,
      statement_short="Problem #728 follows because the general theorem makes the left-hand side nonnegative.",
      tags=["erdos_problem"])
prose("To solve problem \\#729 \\cite{Bloom729}, this problem corresponds to the following.",
      "is not divisible by $p$.",
      id="OpenP2", type="open_problem", name="Erdős Problem #729", confidence=0.75, origin="external",
      origin_citation="Erdős; Erdős Problems website #729 (Bloom)",
      statement_short="For $k=\\lfloor c\\log m\\rfloor$, find $p_{\\min}(c)$ such that no prime $p\\ge p_{\\min}$ divides the denominator of $(2m)!/(m!(m+k)!)$.",
      tags=["erdos_problem", "factorial_divisibility"])
prose("By Theorem \\ref{thm:general}, we must show", "depending only on $c$, as required.",
      id="RP7", type="remark", name="Problem #729 from the general theorem", confidence=0.7,
      statement_short="Via the general theorem, #729 reduces to $c_2\\log m/\\log p\\ge\\nu_p(k!)$ for $p\\le 2k$, true for large $p$ as $\\nu_p(k!)\\le k/(p-1)$.",
      tags=["erdos_problem"])
prose("To solve problem \\#401 \\cite{Bloom401}, this problem is just", "so this is easy to satisfy.",
      id="RP8", type="remark", name="Problem #401 from the general theorem", confidence=0.7,
      statement_short="#401 is a sharper #729; the same $m$ work, and its extra condition holds since the left side is $O(\\log m)$ by Legendre's formula.",
      tags=["erdos_problem"])
prose("Finally, in \\cite{Pomerance2015} it was shown that", "grows slowly with $m$.",
      id="TP10", type="theorem", name="Pomerance's interval-product divisibility for almost all m",
      confidence=0.8, origin="external", origin_citation="Pomerance 2015",
      assumptions=["$m$ is in a set of asymptotic density $1$", "$k$ is fixed or grows slowly with $m$"],
      conclusions=["(m+1)(m+2)\\cdots (m+k)\\ \\Big|\\ \\binom{2m}{m}"],
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("In \\cite{Pomerance2026}, this was explicitly worked out", "for any $\\eta < 1/\\log 4$.",
      id="TP11", type="theorem", name="Pomerance's explicit range k <= eta log m", confidence=0.8,
      origin="external", origin_citation="Pomerance 2026",
      assumptions=["for any $\\eta < 1/\\log 4$"], conclusions=["$k \\le \\eta \\log m$"],
      statement_short="The interval-product divisibility holds for almost all $m$ when $k\\le\\eta\\log m$, $\\eta<1/\\log4$.",
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("We obtain a slightly weaker result, with $k \\le c \\log m$", "small constant $c > 0$.",
      id="ClP5", type="claim", name="Interval-product divisibility for k <= c log m", confidence=0.7,
      rigor="semi_formal", assumptions=["for some small constant $c > 0$"], conclusions=["$k \\le c \\log m$"],
      statement_short="Our method gives $(m+1)\\cdots(m+k)\\mid\\binom{2m}{m}$ for almost all $m$ when $k\\le c\\log m$, $c$ small.",
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("The key is again the reduction to", "Then we follow a similar reasoning.",
      id="PP16", type="proof", name="Sketch for the interval-product divisibility", confidence=0.7,
      proof_strategy=["direct"],
      statement_short="Reduce to $c_2\\log m/\\log p\\cdot[p\\le 2k]-\\nu_p(k!)\\ge0$ as for #729, then argue similarly.")
prose("In \\cite{Pomerance2026} it was also shown that", "asymptotic density $1$.",
      id="TP12", type="theorem", name="Pomerance's binomial divisibility for k <= exp(0.8 sqrt(log m))",
      confidence=0.8, origin="external", origin_citation="Pomerance 2026",
      assumptions=["$k \\le \\exp(.8 \\sqrt{\\log m})$", "$m$ is in a set of asymptotic density $1$"],
      conclusions=["$\\binom{m+k}{m} \\mid \\binom{2m}{m}$"],
      tags=["central_binomial_coefficient", "divisibility", "density"])
prose("This is slightly stronger than Theorem \\ref{thm:general}", "explicitly worked out.",
      id="RP9", type="remark", name="Pomerance's result is slightly stronger than the general theorem",
      confidence=0.7, tags=["comparison"])

# =====================================================================
# Appendix: effective bounds
# =====================================================================
env("F41", id="LP15", type="lemma", name="Carry chain",
    assumptions=["Let $p$ be a prime and $L\\ge 1$.", "Let $m$ be uniform in $\\{0,1,\\dots,p^L-1\\}$.",
                 "For any $s\\in(0,1)$ and any $\\lambda<0$,",
                 "Fix $\\delta\\in(0,1)$ and $\\varepsilon>0$, set $s:=(1-\\delta)/2$",
                 "For each fixed prime $p$ and each $\\delta\\in(0,1)$"],
    conclusions=[
        "\\mathbb{E}\\big[e^{\\lambda S_L}\\big]=e_0^\\top T_p(\\lambda)^L \\mathbf{1},",
        "there is a constant $C_p(\\lambda) > 0$, depending only on $p,\\lambda$ and not on $L$, such that \\[ \\mathbb{E}\\big[e^{\\lambda S_L}\\big]\\ \\le\\ C_p(\\lambda)\\,\\rho_p(\\lambda)^L. \\]",
        "For each fixed $\\lambda$ there exist $p_1(\\lambda)$ and $C(\\lambda)$ such that $\\sup_{p\\ge p_1(\\lambda)} C_p(\\lambda) =: C(\\lambda)<\\infty$.",
        "\\mathbb{P}(S_L\\le sL)\\ \\le\\ C_p(\\lambda)\\,\\exp\\!\\big(L(\\log\\rho_p(\\lambda)-\\lambda s)\\big).",
        "there exist $p_0=p_0(\\delta,\\varepsilon)$ and $C(\\delta) > 0$ such that for all primes $p\\ge p_0$ and all $L\\ge 1$, \\[ \\mathbb{P}(S_L\\le sL)\\ \\le\\ C(\\delta)\\,\\exp\\!\\big(-(I(\\delta)-\\varepsilon)L\\big). \\]",
        "constants $\\gamma_p(\\delta)>0$ and $C_p(\\delta) > 0$ such that for all $L\\ge 1$, \\[ \\mathbb{P}(S_L\\le sL)\\ \\le\\ C_p(\\delta)\\,e^{-\\gamma_p(\\delta)L}. \\]"],
    parts=[
        {"assumptions": [], "conclusions": ["\\mathbb{E}\\big[e^{\\lambda S_L}\\big]=e_0^\\top T_p(\\lambda)^L \\mathbf{1},",
                                            "there is a constant $C_p(\\lambda) > 0$, depending only on $p,\\lambda$ and not on $L$, such that \\[ \\mathbb{E}\\big[e^{\\lambda S_L}\\big]\\ \\le\\ C_p(\\lambda)\\,\\rho_p(\\lambda)^L. \\]",
                                            "For each fixed $\\lambda$ there exist $p_1(\\lambda)$ and $C(\\lambda)$ such that $\\sup_{p\\ge p_1(\\lambda)} C_p(\\lambda) =: C(\\lambda)<\\infty$."]},
        {"assumptions": ["For any $s\\in(0,1)$ and any $\\lambda<0$,"],
         "conclusions": ["\\mathbb{P}(S_L\\le sL)\\ \\le\\ C_p(\\lambda)\\,\\exp\\!\\big(L(\\log\\rho_p(\\lambda)-\\lambda s)\\big)."]},
        {"assumptions": ["Fix $\\delta\\in(0,1)$ and $\\varepsilon>0$, set $s:=(1-\\delta)/2$"],
         "conclusions": ["there exist $p_0=p_0(\\delta,\\varepsilon)$ and $C(\\delta) > 0$ such that for all primes $p\\ge p_0$ and all $L\\ge 1$, \\[ \\mathbb{P}(S_L\\le sL)\\ \\le\\ C(\\delta)\\,\\exp\\!\\big(-(I(\\delta)-\\varepsilon)L\\big). \\]"]},
        {"assumptions": ["For each fixed prime $p$ and each $\\delta\\in(0,1)$"],
         "conclusions": ["constants $\\gamma_p(\\delta)>0$ and $C_p(\\delta) > 0$ such that for all $L\\ge 1$, \\[ \\mathbb{P}(S_L\\le sL)\\ \\le\\ C_p(\\delta)\\,e^{-\\gamma_p(\\delta)L}. \\]"]}],
    statement_short="Carries of doubling a uniform $L$-digit base-$p$ number form a two-state Markov chain; tilted-matrix (Perron-Frobenius) bounds give lower-tail estimates for the carry count $S_L$, with rate near $I(\\delta)$ for large $p$.",
    tags=["carries", "markov_chain", "large_deviations"])
env("F42", id="PP17", type="proof", name="Proof of the carry chain lemma", proof_strategy=["direct"],
    statement_short="Compute the two-state transition matrix, bound $e_0^\\top T^L\\mathbf 1$ by a Perron-Frobenius eigenvector, then Markov's inequality with an exponential tilt. For large $p$ the chain tends to i.i.d. Bernoulli(1/2), giving the rate $I(\\delta)$.")
steps("PP17", [
    ("PSP39", "Transition matrix of the carry chain", "setup",
     sub("F42", "Conditioning on $C_i$", "both rows equal $(1/2,1/2)$."),
     "Carries form a two-state Markov chain with explicit $P_p$."),
    ("PSP40", "Part (1)", "bound_estimate",
     sub("F42", "(1) The identity", "C_p(\\lambda) <\\infty$."),
     "Moment identity, Perron-Frobenius bound, and uniformity in large $p$.", "PP17", 0.95),
    ("PSP41", "Moment identity", "invoke_identity",
     sub("F42", "(1) The identity", "iterating the recursion."),
     "Iterate the recursion to get $e_0^\\top T^L\\mathbf 1$.", "PSP40"),
    ("PSP42", "Perron-Frobenius bound", "bound_estimate",
     sub("F42", "Let $v_{p,\\lambda}>0$", "C_p(\\lambda):=R_{p,\\lambda}^2$."),
     "Sandwich $\\mathbf 1$ between multiples of the PF eigenvector to get $C_p=R^2$.", "PSP40"),
    ("PSP43", "Uniformity for large p", "bound_estimate",
     sub("F42", "For fixed $\\lambda$, the matrices", "C_p(\\lambda) <\\infty$."),
     "$T_p(\\lambda)\\to T_\\infty(\\lambda)$ entrywise, so $R_{p,\\lambda}$ stays bounded.", "PSP40"),
    ("PSP44", "Part (2): Markov's inequality", "apply_lemma",
     sub("F42", "(2) For $\\lambda<0$", "-\\lambda s)\\big).\n\\]"),
     "Exponential Markov inequality with $\\lambda<0$.", "PP17", 0.95),
    ("PSP45", "Part (3)", "bound_estimate",
     sub("F42", "(3) Fix $\\delta,\\varepsilon$.", "(I(\\delta)-\\varepsilon)L\\big).\n\\]"),
     "Optimal Bernoulli(1/2) tilt plus convergence $\\rho_p\\to\\rho_\\infty$.", "PP17", 0.95),
    ("PSP46", "Choose the optimal tilt", "introduce_variable",
     sub("F42", "(3) Fix $\\delta,\\varepsilon$.", "\\Big)<0.\n\\]"),
     "Take $\\lambda^*=\\log((1-\\delta)/(1+\\delta))$.", "PSP45"),
    ("PSP47", "Rate of the limit chain", "algebraic_manipulation",
     sub("F42", "For the limit matrix $T_\\infty(\\lambda)$", "=I(\\delta)$."),
     "$\\rho_\\infty=(1+e^\\lambda)/2$ and $\\lambda^*s-\\log\\rho_\\infty(\\lambda^*)=I(\\delta)$.", "PSP45"),
    ("PSP48", "Approximate for large p", "bound_estimate",
     sub("F42", "Since $\\rho_p(\\lambda^*)\\to", "for some finite $C(\\delta)$."),
     "For $p\\ge p_0$, $\\log\\rho_p(\\lambda^*)\\le\\log\\rho_\\infty(\\lambda^*)+\\varepsilon$ and $C_p(\\lambda^*)\\le C(\\delta)$.", "PSP45"),
    ("PSP49", "Combine with (2)", "conclude",
     sub("F42", "Now (2) gives, for $p\\ge p_0$,", "(I(\\delta)-\\varepsilon)L\\big).\n\\]"),
     "Plug into part (2).", "PSP45"),
    ("PSP50", "Part (4)", "bound_estimate",
     sub("F42", "(4) Fix $p,\\delta$.", "e^{-\\gamma_p(\\delta)L}.\n\\]"),
     "Convexity of $\\Lambda_p$ with $\\Lambda_p'(0)=1/2>s$ gives a positive rate.", "PP17", 0.95),
    ("PSP51", "Convexity of the log-eigenvalue", "bound_estimate",
     sub("F42", "(4) Fix $p,\\delta$.", "\\{\\lambda s-\\Lambda_p(\\lambda)\\}>0$."),
     "$\\Lambda_p$ convex with $\\Lambda_p(0)=0$, $\\Lambda_p'(0)=1/2$, so the Legendre transform at $s<1/2$ is positive.", "PSP50"),
    ("PSP52", "Pick lambda_0", "introduce_variable",
     sub("F42", "Choose $\\lambda_0<0$ such that", "C_p(\\delta):=C_p(\\lambda_0)$."),
     "Choose $\\lambda_0<0$ achieving a positive rate $\\gamma_p(\\delta)$.", "PSP50"),
    ("PSP53", "Apply (2)", "conclude",
     sub("F42", "By (2) with $\\lambda=\\lambda_0$", "e^{-\\gamma_p(\\delta)L}.\n\\]"),
     "Plug $\\lambda_0$ into part (2).", "PSP50"),
])
env("F43", id="TP13", type="theorem", name="General gap with a wider prime range",
    assumptions=["Fix constants $0<c<c_p<c_*$ and choose $\\delta\\in(0,1)$ such that $c_p^2<I(\\delta)$.",
                 "Let $S$ be the set of $m\\in\\mathbb{N}$ such that, for all integers $k$ with $0\\le k\\le K(m)$, \\[ \\nu_p\\!\\left(\\binom{2m}{m}\\right)-\\nu_p\\!\\left(\\binom{m+k}{m}\\right) \\ \\ge\\ \\frac{1-\\delta}{2}\\,\\frac{\\log m}{\\log p} \\cdot [\\,p\\le P(m)\\,] \\] for all primes $p$."],
    conclusions=["Then $S$ has asymptotic density $1$."],
    statement_short="Effective version: for $c<c_p<\\sqrt{\\log 2}$ and $c_p^2<I(\\delta)$, almost all $m$ have gap $\\ge\\frac{1-\\delta}{2}\\log m/\\log p$ for all $p\\le e^{c_p\\sqrt{\\log m}}$ and $k\\le e^{c\\sqrt{\\log m}}$.",
    tags=["central_binomial_coefficient", "density", "p_adic_valuation", "effective_bound"])
env("F44", id="PP18", type="proof", name="Proof of the general gap with a wider prime range",
    proof_strategy=["probabilistic", "direct"],
    statement_short="Rerun the bad-set union bound with the true carry count $Y_p$ and the carry-chain large deviations. The key step is the margin $c_p^2<(1-\\eta)(I(\\delta_0)-\\varepsilon)$ that makes the carry failures over $p\\le P$ total $o(M)$.")
CL = "PSP58"
steps("PP18", [
    ("PSP54", "Reduce to a dyadic scale", "setup",
     sub("F44", "We work on a scale", "The conclusion then follows."),
     "Show that all but $o(M)$ of $m\\in[M,2M]$ satisfy the inequalities."),
    ("PSP55", "Choose delta_0, eta, epsilon and t(M)", "introduce_variable",
     sub("F44", "Since $I$ is continuous", "t(M)=o(\\sqrt{\\log M})$."),
     "Pick $\\delta_0<\\delta$, small $\\eta,\\varepsilon$ satisfying the margins, and $t(M)=\\lceil\\log\\log M\\rceil$."),
    ("PSP56", "Digit depth and truncated carry count", "introduce_variable",
     sub("F44", "Let $K := K(2M)$", "Y_p(m):=\\sum_{i=1}^{L_p} C_i.\n\\]"),
     "Define $K,P,L_p,\\mu_p=L_p/2$ and the truncated carry count $Y_p(m)$."),
    ("PSP57", "Bad sets", "introduce_variable",
     sub("F44", "For each prime $p\\le P$, define\n\\[\n\\mathrm{BadCarry}", "\\mathrm{BadSpike}_p(M)\\Big).\n\\]"),
     "Define $\\mathrm{BadCarry}_p$, $\\mathrm{BadSpike}_p$ and $\\mathrm{Bad}(M)$ for $p\\le P$."),
    (CL, "Claim: the bad set is o(M)", "bound_estimate",
     sub("F44", "We claim $|\\mathrm{Bad}(M)|=o(M)$.", "Combining everything, we have shown $|\\mathrm{Bad}(M)|=o(M)$."),
     "Union bound showing $|\\mathrm{Bad}(M)|=o(M)$."),
    ("PSP66", "Lower bound on the gap", "apply_lemma",
     sub("F44", "Let $m\\in [M,2M] \\setminus", "- (J_p+t(M)).\n\\end{equation}"),
     "Kummer gives $\\kappa_p\\ge Y_p$ and Lemmas 2, 4 give $\\nu_p\\binom{m+k}{m}\\le V_p(m,K)$."),
    ("PSP67", "Absorb the subtracted terms", "bound_estimate",
     sub("F44", "Note\n\\[\n(1-\\delta_0)\\mu_p", "\\frac{\\log m}{\\log p}.\n\\]"),
     "The margin $(1-\\delta_0)(1-\\eta)>1-\\delta$ absorbs $J_p+t(M)+O(1)$."),
    ("PSP68", "Primes above P(m)", "conclude",
     sub("F44", "Finally, for primes $p>P(m)$", "\\ge 0.\n\\]"),
     "For $p>P(m)>2k$ the large prime lemma gives a nonnegative gap."),
])
# children of the inline claim (step rule 7)
steps("PP18", [
    ("PSP59", "Y_p has the carry-chain law", "setup",
     sub("F44", "The event $m\\in\\mathrm{BadCarry}_p(M)$ depends only", "as $S_{L_p}$ in that lemma."),
     "Over residues mod $p^{L_p}$, $Y_p$ is distributed as $S_{L_p}$.", CL),
    ("PSP60", "Large-deviation bound for p >= p_0", "apply_lemma",
     sub("F44", "By Lemma~\\ref{lem:carry-chain}(3)", "-(I(\\delta_0)-\\varepsilon)L_p\\big).\n\\]"),
     "Carry chain lemma part (3).", CL),
    ("PSP61", "Small primes p < p_0", "apply_lemma",
     sub("F44", "For the finitely many primes $p<p_0$", "may be absorbed."),
     "Part (4) for finitely many small primes; total $o(M)$.", CL),
    ("PSP62", "Bad-carry count for p >= p_0", "bound_estimate",
     sub("F44", "For $p \\ge p_0$, the same residue-counting argument", "+2p^{L_p}.\n\\]"),
     "Residue-class counting as in Lemma 11.", CL),
    ("PSP63", "Sum the carry failures", "bound_estimate",
     sub("F44", "Now sum over $p\\le P$.", "by \\eqref{eq:cp-margin}."),
     "With $L_p\\ge\\frac{1-\\eta}{c_p}\\sqrt{\\log M}+O(1)$ and the margin, the carry failures total $o(M)$.", CL),
    ("PSP64", "Sum the spike failures", "bound_estimate",
     sub("F44", "For spikes, the proof of Lemma~\\ref{lem:badspike-count}", "Also $K\\pi(P)=o(M)$."),
     "$\\sum_p p^{1-t(M)}\\le\\zeta(t(M)-1)-1=o(1)$ and $K\\pi(P)=o(M)$.", CL),
    ("PSP65", "Combine", "conclude",
     sub("F44", "Combining everything, we have shown", "=o(M)$."),
     "Hence $|\\mathrm{Bad}(M)|=o(M)$.", CL),
])
env("F45", id="EP5", type="equation", name="Margin conditions (5)")
env("F46", id="EP6", type="equation", name="Gap lower bound (6)")
env("F47", id="RP10", type="remark", name="sqrt(log 2) is the limit of the argument",
    statement_short="Since $I(1)=\\log2$, the constant $c_*=\\sqrt{\\log 2}$ is the limit of the method; the corollaries match Pomerance's constants.")
env("F48", id="CP1", type="corollary", name="Binomial divisibility for k up to exp(c sqrt(log m))",
    assumptions=["Let $c < \\sqrt{\\log 2} \\approx 0.833$."],
    conclusions=["Let $S$ be the set of $m \\in \\mathbb{N}$ such that \\[ \\binom{m+k}{m}\\ \\Big|\\ \\binom{2m}{m} \\] for all $k \\le \\exp(c \\sqrt{\\log m})$.", "Then $S$ has asymptotic density $1$."],
    statement_short="For $c<\\sqrt{\\log2}$, almost all $m$ have $\\binom{m+k}{m}\\mid\\binom{2m}{m}$ for all $k\\le e^{c\\sqrt{\\log m}}$.",
    tags=["central_binomial_coefficient", "divisibility", "density"])
env("F49", id="PP19", type="proof", name="Proof of the binomial divisibility corollary", proof_strategy=["direct"],
    statement_short="Immediate from the effective general theorem (the gap is nonnegative).")
env("F50", id="CP2", type="corollary", name="Interval-product divisibility for k up to c log m",
    assumptions=["Let $c < 1/(2 \\log 2) \\approx 0.721$."],
    conclusions=["Let $S$ be the set of $m \\in \\mathbb{N}$ such that \\[ (m+1)(m+2)\\cdots (m+k)\\ \\Big|\\ \\binom{2m}{m} \\] for all $k \\le c \\log m$.", "Then $S$ has asymptotic density $1$."],
    statement_short="For $c<1/(2\\log2)$, almost all $m$ have $(m+1)\\cdots(m+k)\\mid\\binom{2m}{m}$ for all $k\\le c\\log m$.",
    tags=["central_binomial_coefficient", "divisibility", "density"])
env("F51", id="PP20", type="proof", name="Proof of the interval-product corollary", proof_strategy=["direct"],
    statement_short="Reduce to $\\frac{1-\\delta}{2}\\frac{\\log m}{\\log p}\\ge\\nu_p(k!)$; with $\\nu_p(k!)\\le c\\log m/(p-1)$ this needs $c<(p-1)/(2\\log p)$, strictest at $p=2$.")
steps("PP20", [
    ("PSP69", "Reduce to a valuation inequality", "setup",
     sub("F51", "As in the previous Appendix", "- \\nu_p(k!) \\ge 0.\n\\]"),
     "As for #729, reduce to the gap exceeding $\\nu_p(k!)$."),
    ("PSP70", "Bound nu_p(k!) for p <= k", "bound_estimate",
     sub("F51", "If $p>k$ this is obvious", "- \\frac{c}{p-1} > 0.\n\\]"),
     "For $p\\le k$, $\\nu_p(k!)\\le c\\log m/(p-1)$, so $\\frac1{2\\log p}>\\frac c{p-1}$ suffices."),
    ("PSP71", "Strictest at p = 2", "conclude",
     sub("F51", "This is strictest at $p=2$", "corresponding to the assumption."),
     "At $p=2$ this is $c<1/(2\\log2)$."),
])
prose("Moreover, Corollary \\ref{cor:po-thm1-2} is plausibly optimal", "not able to prove this.",
      id="CnjP1", type="conjecture", name="Optimality of sqrt(log 2) in the binomial divisibility corollary",
      confidence=0.75,
      also_stated_at=[span("For Corollary \\ref{cor:po-thm1-2}, the value $\\sqrt{\\log 2}$ is plausibly optimal.",
                           "is plausibly optimal.")[0]],
      assumptions=[], conclusions=["Corollary \\ref{cor:po-thm1-2} is plausibly optimal"],
      statement_short="The constant $\\sqrt{\\log 2}$ in Corollary 1 cannot be improved.",
      tags=["optimality", "central_binomial_coefficient"])
env("F52", id="PrP1", type="proposition", name="Optimality of the interval-product corollary",
    assumptions=["Let $c>1/(2\\log 2)$ and $k(m):=\\lfloor c\\log m\\rfloor$."],
    conclusions=["for a set of $m \\in \\mathbb{N}$ with asymptotic density~$1$, \\[ (m+1)(m+2)\\cdots(m+k(m))\\ \\nmid\\ \\binom{2m}{m}. \\]"],
    statement_short="For $c>1/(2\\log2)$ and $k=\\lfloor c\\log m\\rfloor$, almost all $m$ fail $(m+1)\\cdots(m+k)\\mid\\binom{2m}{m}$.",
    tags=["optimality", "central_binomial_coefficient"])
env("F53", id="PP21", type="proof", name="Proof of optimality via the prime 2", proof_strategy=["direct"],
    statement_short="Take $p=2$: $\\nu_2\\binom{2m}{m}=s_2(m)\\le(\\frac12+\\varepsilon)\\log_2 m$ for almost all $m$, while $\\nu_2(k!)=(1-o(1))k$ is larger.")
steps("PP21", [
    ("PSP72", "Reduce to k! dividing and take p = 2", "setup",
     sub("F53", "We have that $(m+1)\\cdots(m+k)", "In fact, take $p=2$."),
     "It suffices that $\\nu_2(k!)>\\nu_2\\binom{2m}{m}$."),
    ("PSP73", "nu_2 of the central binomial coefficient", "invoke_identity",
     sub("F53", "By Legendre's formula $\\nu_2(n!)", "=2s_2(m)-s_2(2m)=s_2(m).\n\\]"),
     "Legendre's formula gives $\\nu_2\\binom{2m}{m}=s_2(m)$."),
    ("PSP74", "nu_2 of k!", "bound_estimate",
     sub("F53", "Now $\\nu_2(k!)=k-s_2(k)", "= (1-o(1))k$."),
     "$\\nu_2(k!)=(1-o(1))k$."),
    ("PSP75", "Typical binary digit sum", "conclude",
     sub("F53", "It is a standard fact", "The conclusion follows."),
     "For almost all $m$, $s_2(m)\\le(\\frac12+\\varepsilon)\\log_2 m<c\\log m$."),
])
prose("We record the following heuristic argument.", "precisely when $c>\\sqrt{\\log 2}$.",
      id="RP11", type="remark", name="Heuristic for the optimality of sqrt(log 2)", confidence=0.75,
      rigor="heuristic",
      statement_short="Primes $p\\in(K,(1+\\delta)K)$ with no doubling carry and a suitable last digit are expected in number $\\exp((c-\\log2/c)\\sqrt{\\log M})$, which diverges iff $c>\\sqrt{\\log2}$.",
      tags=["optimality", "heuristic", "carries"])

# =====================================================================
# Edges (beyond those finalize derives from \ref and proof syntax)
# =====================================================================
E = edge
# --- Section 1/2 ---
E("OpenP1", "TP1", "resolves", 0.9, "named")
E("TP1", "RP1", "uses", 0.85, "named", mention=True)          # "this result is not in its best possible form"
E("TP3", "TP1", "uses", 0.6, "named", mention=True)           # "close in spirit to the present proof"
E("TP4", "TP1", "uses", 0.6, "named", mention=True)           # "Our argument is in the same vein"
# --- Section 3 ---
E("DP2", "DP3", "uses", 0.8, "term")
E("DP1", "EP3", "uses", 0.8, "term")
E("DP4", "EP4", "uses", 0.85, "term")
E("DP4", "LP2", "uses", 0.85, "term")
E("LP2", "RP2", "uses", 0.8, "inferred")
E("DP4", "RP2", "uses", 0.8, "term")
E("DP4", "RP3", "uses", 0.8, "term")
E("DP4", "LP3", "uses", 0.85, "term")
E("DP4", "LP4", "uses", 0.85, "term")
E("DP4", "PP3", "uses", 0.8, "term")
E("DP4", "RP4", "uses", 0.8, "term")
# --- Section 4.1 ---
E("DP4", "LP5", "uses", 0.85, "term")
E("DP4", "PP4", "uses", 0.8, "term")
# --- Section 4.2 definitions ---
E("DP2", "DP5", "uses", 0.8, "term")
E("DP5", "ClP1", "uses", 0.8, "term")
E("DP5", "DP6", "uses", 0.85, "term")
E("ClP1", "DP6", "uses", 0.7, "inferred")
E("DP5", "DP7", "uses", 0.85, "term")
E("DP7", "LP6", "uses", 0.85, "term")
E("DP4", "LP6", "uses", 0.85, "term")
E("LP3", "PP5", "uses", 0.75, "inferred")            # Kummer used without mention
E("DP7", "PP5", "uses", 0.8, "term")
E("DP4", "DP8", "uses", 0.8, "term")
E("DP3", "DP8", "uses", 0.75, "term")
E("DP2", "DP8", "uses", 0.75, "term")
E("DP7", "DP9", "uses", 0.85, "term")
E("DP6", "DP9", "uses", 0.85, "term")
E("DP6", "LP7", "uses", 0.85, "term")
E("DP8", "LP7", "uses", 0.85, "term")
E("DP3", "LP7", "uses", 0.8, "term")
E("DP5", "PP6", "uses", 0.8, "term")
E("DP3", "PP6", "uses", 0.8, "term")
E("DP7", "ClP2", "uses", 0.85, "term")
E("DP6", "ClP2", "uses", 0.85, "term")
E("DP8", "ClP2", "uses", 0.85, "term")
E("DP4", "ClP2", "uses", 0.8, "term")
E("ClP2", "DP10", "uses", 0.8, "named")              # "such $m$"
E("DP7", "DP11", "uses", 0.85, "term")
E("DP6", "DP11", "uses", 0.85, "term")
E("DP2", "DP11", "uses", 0.8, "term")
E("DP4", "DP12", "uses", 0.85, "term")
E("DP8", "DP12", "uses", 0.85, "term")
E("DP11", "DP13", "uses", 0.85, "term")
E("DP12", "DP13", "uses", 0.85, "term")
E("DP5", "LP9", "uses", 0.75, "term")                # eta
E("DP5", "DP14", "uses", 0.8, "term")
E("DP14", "ClP3", "uses", 0.85, "term")
E("DP6", "ClP3", "uses", 0.85, "term")
E("ClP1", "ClP3", "uses", 0.8, "inferred")
E("DP14", "DP15", "uses", 0.85, "term")
E("DP6", "DP15", "uses", 0.8, "term")
E("DP15", "ClP4", "uses", 0.85, "term")
E("ClP3", "ClP4", "uses", 0.85, "inferred")
E("DP11", "LP11", "uses", 0.85, "term")
E("DP6", "LP11", "uses", 0.8, "term")
E("DP5", "LP11", "uses", 0.8, "term")
E("DP15", "PP10", "uses", 0.85, "term")
E("ClP4", "PP10", "uses", 0.85, "inferred")
E("DP12", "LP12", "uses", 0.85, "term")
E("DP8", "LP12", "uses", 0.85, "term")
E("DP13", "LP13", "uses", 0.85, "term")
E("DP6", "PP12", "uses", 0.8, "term")
E("DP5", "PP12", "uses", 0.8, "term")
E("DP3", "PP12", "uses", 0.75, "term")
E("DP7", "LP14", "uses", 0.85, "term")
E("DP6", "LP14", "uses", 0.8, "term")
E("DP8", "LP14", "uses", 0.85, "term")
E("DP4", "LP14", "uses", 0.8, "term")
E("DP13", "PP13", "uses", 0.8, "term")
mention("LP9", "RP5"); mention("LP8", "RP5")
# --- Section 5 ---
E("ClP2", "PP14", "uses", 0.85, "inferred")           # "the good-m conditions imply"
E("DP10", "PP14", "uses", 0.8, "term")
E("DP3", "PP14", "uses", 0.8, "term")
E("DP1", "PP14", "uses", 0.8, "term")
E("DP4", "PP14", "uses", 0.8, "term")
E("ClP2", "PSP29", "uses", 0.85, "inferred")
E("PSP28", "PSP29", "uses", 0.75, "inferred")
E("PSP29", "PSP31", "uses", 0.8, "inferred")
E("PSP30", "PSP31", "uses", 0.8, "inferred")
E("PSP28", "PSP33", "uses", 0.75, "inferred")
E("PSP33", "PSP34", "uses", 0.75, "inferred")
# --- steps of other proofs ---
E("PSP1", "PSP3", "uses", 0.75, "inferred"); E("PSP2", "PSP3", "uses", 0.8, "inferred"); E("PSP3", "PSP4", "uses", 0.8, "inferred")
E("PSP5", "PSP7", "uses", 0.6, "inferred")
E("PSP8", "PSP9", "uses", 0.8, "inferred"); E("PSP9", "PSP10", "uses", 0.8, "inferred"); E("PSP10", "PSP11", "uses", 0.8, "inferred")
E("PSP12", "PSP13", "uses", 0.75, "inferred"); E("PSP13", "PSP14", "uses", 0.8, "inferred")
E("PSP15", "PSP16", "uses", 0.8, "inferred"); E("PSP16", "PSP17", "uses", 0.8, "inferred")
E("PSP18", "PSP19", "uses", 0.8, "inferred"); E("PSP19", "PSP20", "uses", 0.8, "inferred")
E("PSP21", "PSP22", "uses", 0.75, "inferred"); E("PSP22", "PSP24", "uses", 0.8, "inferred"); E("PSP23", "PSP24", "uses", 0.8, "inferred")
E("PSP25", "PSP26", "uses", 0.8, "inferred"); E("PSP24", "PSP27", "uses", 0.8, "inferred"); E("PSP26", "PSP27", "uses", 0.8, "inferred")
# --- Appendix: beyond ---
E("LP1", "PP15", "uses", 0.7, "named"); E("LP2", "PP15", "uses", 0.7, "named")
E("LP4", "PP15", "uses", 0.7, "named"); E("LP5", "PP15", "uses", 0.65, "inferred")
E("DP4", "PP15", "uses", 0.8, "term"); E("DP8", "PP15", "uses", 0.75, "term")
E("TP9", "TP1", "specializes", 0.7, "inferred")       # #728 follows from Theorem 2 (RP6)
E("OpenP1", "RP6", "uses", 0.85, "named", mention=True)
E("OpenP2", "RP7", "uses", 0.85, "named", mention=True)
E("RP7", "RP8", "uses", 0.8, "named")                 # "a more precise version of #729. The same examples work."
E("TP9", "RP8", "uses", 0.7, "inferred")
E("TP10", "TP11", "uses", 0.75, "named", mention=True)  # "this was explicitly worked out"
E("TP11", "ClP5", "uses", 0.75, "named", mention=True)  # "slightly weaker result"
E("PP16", "ClP5", "proves", 0.7, "inferred")
E("RP7", "PP16", "uses", 0.85, "named")               # "as in problem #729"
E("TP9", "PP16", "uses", 0.7, "inferred")
E("TP12", "RP9", "uses", 0.85, "named", mention=True)
mention("TP9", "RP9")
# --- Appendix: effective bounds ---
E("PSP39", "PSP42", "uses", 0.7, "inferred"); E("PSP41", "PSP42", "uses", 0.8, "inferred")
E("PSP39", "PSP43", "uses", 0.75, "inferred")
E("PSP40", "PSP44", "uses", 0.85, "named")            # (2) uses the bound of (1)
E("PSP40", "PSP48", "uses", 0.9, "named")             # "By (1) applied to"
E("PSP44", "PSP49", "uses", 0.9, "named")             # "Now (2) gives"
E("PSP44", "PSP53", "uses", 0.9, "named")             # "By (2) with"
E("PSP46", "PSP47", "uses", 0.8, "inferred"); E("PSP47", "PSP49", "uses", 0.8, "inferred"); E("PSP48", "PSP49", "uses", 0.8, "inferred")
E("PSP51", "PSP52", "uses", 0.8, "inferred"); E("PSP52", "PSP53", "uses", 0.8, "inferred")
E("TP13", "TP9", "specializes", 0.75, "named")       # "an effective version of Theorem thm:general"
E("LP3", "PP18", "uses", 0.9, "named")                # "By Kummer's theorem"
E("LP8", "PP18", "uses", 0.75, "named")               # "the same residue-counting argument"
E("DP4", "PP18", "uses", 0.8, "term")
E("LP3", "PSP66", "uses", 0.9, "named")
E("LP8", "PSP62", "uses", 0.75, "named")
E("PSP55", "PSP63", "uses", 0.8, "inferred"); E("PSP56", "PSP59", "uses", 0.8, "inferred")
E("PSP57", CL, "uses", 0.8, "inferred")
E("PSP59", "PSP60", "uses", 0.8, "inferred"); E("PSP60", "PSP62", "uses", 0.8, "inferred")
E("PSP61", "PSP65", "uses", 0.8, "inferred"); E("PSP62", "PSP63", "uses", 0.8, "inferred")
E("PSP63", "PSP65", "uses", 0.8, "inferred"); E("PSP64", "PSP65", "uses", 0.8, "inferred")
E(CL, "PSP66", "uses", 0.8, "inferred"); E("PSP66", "PSP67", "uses", 0.8, "inferred")
E("PSP55", "PSP67", "uses", 0.8, "inferred")
E("TP13", "RP10", "uses", 0.8, "inferred", mention=True)
E("RP7", "PP20", "uses", 0.8, "named")                # "As in the previous Appendix, we are reduced to"
E("PSP69", "PSP70", "uses", 0.8, "inferred"); E("PSP70", "PSP71", "uses", 0.8, "inferred")
mention("CP1", "CnjP1")
E("RP11", "CnjP1", "uses", 0.8, "named")              # "by a heuristic"
E("LP3", "RP11", "uses", 0.9, "named")                # "By Kummer"
E("DP4", "RP11", "uses", 0.8, "term")
E("CP2", "PrP1", "uses", 0.9, "named", mention=True)  # "Corollary is optimal"
E("PSP72", "PSP75", "uses", 0.8, "inferred"); E("PSP73", "PSP75", "uses", 0.8, "inferred"); E("PSP74", "PSP75", "uses", 0.8, "inferred")

# term edges asked for by finalize (PP18 redefines L_p, mu_p, J_p, t(M) and the bad sets locally: no edges there)
for a, b in [("DP5", "ClP3"), ("DP5", "DP15"), ("DP5", "PP10"), ("DP6", "ClP4"), ("DP6", "PP10"),
             ("DP8", "PP11"), ("DP8", "PP12"), ("DP8", "PP14"), ("DP11", "PP10"), ("DP11", "PP12"),
             ("DP12", "PP12"), ("DP13", "PP12"), ("DP13", "PP15")]:
    E(a, b, "uses", 0.8, "term")

graph = {
    "metadata": {
        "title": "Resolution of Erdős Problem #728: a writeup of Aristotle's Lean proof",
        "arxiv_id": "2601.07421", "authors": ["Nat Sothanaphan"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "source_problem", "nodes": ["DP4", "EP4"],
             "note": "The raw LaTeX itself writes \\mathbb{P}od_{i=1}^k for \\prod_{i=1}^k (apparently a find-and-replace of \\P); copied verbatim."},
            {"category": "rule_conflict", "nodes": ["PSP58"],
             "note": "Step rule 7 would end the inline claim 'We claim |Bad(M)|=o(M)' at the paragraph break right after it; its argument plainly runs to 'Combining everything, we have shown |Bad(M)|=o(M)', so the claim step spans that and has 7 children."},
            {"category": "type_uncertain", "nodes": ["RP6", "RP7", "RP8"],
             "note": "remark or claim: each derives an Erdős problem (#728, #729, #401) from Theorem 2 in one self-contained paragraph with no separately stated result, so they are remarks."},
            {"category": "boundary_uncertain", "nodes": ["ClP2"],
             "note": "The claim's conclusion appears only in its justifying sentence ('By Lemma ... we have a chain of inequality resulting in V_p<=kappa_p'), so the claim node keeps that sentence and no separate proof node is made."},
            {"category": "rule_conflict", "nodes": ["LP15"],
             "note": "Carry chain items (1)-(4) are proved in labelled parts of one proof and used separately ((3), (4) in the proof of Theorem 3); recorded with parts[] instead of nested claims since they are proved in one place."},
            {"category": "type_uncertain", "nodes": ["CnjP1", "RP11"],
             "note": "Optimality of sqrt(log 2) is stated as 'plausibly optimal ... we are not able to prove this', so a conjecture; its heuristic argument is a remark (rigor heuristic) feeding it, not a proof."},
            {"category": "not_extracted", "nodes": [],
             "note": "Section 6 (table matching lemmas to Lean names), the first appendix (history of the AI proof) and the introduction's overview of the strategy are not extracted: no new mathematics."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
for e in report.get("errors", []):
    print("ERR", e)
assert not report["errors"], len(report["errors"])
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings", "errors")})
