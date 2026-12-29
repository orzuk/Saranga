"""Build the SARANGA v7 extraction of Ivanisvili & Xie 2025 (arXiv 2510.20013).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/ivanisvili_xie_nicd_2025"
TEX = f"{CASE}/arxiv_src/Version4-3.tex"
OUT = f"{CASE}/ivanisvili_xie_nicd_2025.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_ivanisvili_xie_nicd_2025")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = sorted(facts["sections"], key=lambda s: s["start"])


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def plain_title(s):
    t = re.sub(r"\\texorpdfstring\{([^{}]*)\}\{[^{}]*\}", r"\1", s["title"])
    return f"{s['number']} {t}" if s.get("number") else t


def section_at(pos):
    cur = ""
    for s in SECS:
        if s["inside"] is None and s["start"] <= pos:
            cur = plain_title(s)
    return cur


def span(start, end, after=0):
    """Verbatim span from the first occurrence of `start` (at or after `after`) through `end`."""
    def rx(t):
        return r"\s+".join(re.escape(w) for w in t.split())
    m = re.compile(rx(start)).search(SRC, after)
    e = re.compile(rx(end)).search(SRC, m.start())
    return ws(SRC[m.start():e.end()]), m.start()


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]]), f["start"]


nodes, edges = [], []


def node(stmt, **kw):
    text, pos = stmt
    kw["statement"] = text
    kw.setdefault("section", section_at(pos))
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


STD = "standard (uncited)"

# ================= Section 1: Problem statement (prose) =================
node(span("A Boolean function is", "\\to\\{-1,1\\}\\)."), id="DP1", type="definition",
     name="Boolean function", confidence=0.85, origin="external", origin_citation=STD,
     definiendum="Boolean function", tags=["boolean_functions"])
node(span("We say \\(f\\) is \\emph{unbiased}", "=0\\)."), id="DP2", type="definition",
     name="Unbiased Boolean function", confidence=0.9, origin="external", origin_citation=STD,
     definiendum="unbiased", differentia=["\\(\\mathbb{E}[f]=0\\)"], tags=["boolean_functions"])
node(span("A sufficient condition is \\emph{oddness}", "=-f(x)\\)."), id="ClP1", type="claim",
     name="Oddness implies unbiasedness", confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["\\(f(-x)=-f(x)\\)"], conclusions=["A sufficient condition is \\emph{oddness}"],
     statement_short="An odd Boolean function ($f(-x)=-f(x)$) is unbiased; also names this property oddness.",
     tags=["boolean_functions"])
node(span("Every \\(f\\) has a unique multilinear polynomial", "\\mathrm{unif}(\\{-1,1\\}^{n})\\)."),
     id="DP3", type="definition", name="Multilinear extension (Fourier expansion)", confidence=0.8,
     origin="external", origin_citation=STD,
     definiendum=["multilinear extension", "$\\widehat f(S)$"],
     statement_short="Each $f$ is a unique multilinear polynomial $\\sum_S \\widehat f(S)\\prod_{i\\in S} z_i$ on $[-1,1]^n$, with Fourier coefficients $\\widehat f(S)=\\mathbb{E}[f(x)\\prod_{i\\in S}x_i]$.",
     tags=["fourier_analysis", "boolean_functions"])
node(span("Fix \\(p\\in(0,1)\\). Let \\(z\\in\\{-1,0,1\\}^n\\)", "(cf.\\ Yang~\\cite{Yang2007})."),
     id="DP4", type="definition", name="Binary erasure NICD model", confidence=0.85,
     origin="external", origin_citation="Yang 2007",
     definiendum="binary erasure NICD model", genus="\\(z\\in\\{-1,0,1\\}^n\\) have independent coordinates",
     differentia=["\\Pr[z_i=1]=\\Pr[z_i=-1]=\\tfrac{p}{2}, \\qquad \\Pr[z_i=0]=1-p."],
     statement_short="Erasure sample $z\\in\\{-1,0,1\\}^n$: independent coordinates, each $\\pm1$ with prob. $p/2$ and erased (0) with prob. $1-p$.",
     tags=["noise_model", "probability"])
node(span("For unbiased Boolean \\(f\\), define", "at the erasure sample \\(z\\)."), id="DP5",
     type="definition", name="NICD-with-erasures objective Phi_p", confidence=0.9,
     origin="external", origin_citation="Yang 2007; Filmus et al. 2014 (Simons open problems)",
     definiendum="$\\Phi_p(f)$",
     statement_short="$\\Phi_p(f)=\\mathbb{E}_z|f(z)|$: expected absolute value of the multilinear extension at an erasure sample.",
     tags=["noise_model", "boolean_functions"])
nicd_restated, _ = span("By contrast, the NICD‑with‑erasures question asks", "among unbiased $f$.")
node(span("For \\(p<\\tfrac12\\), is \\(\\Phi_p(f)\\) maximized", "by a majority function?"),
     id="OpenP1", type="open_problem", name="NICD with erasures: optimality of majority",
     confidence=0.9, origin="external",
     origin_citation="Filmus et al. 2014 (Simons 'Real Analysis in Computer Science' open problems); O'Donnell 2012",
     also_stated_at=[nicd_restated],
     statement_short="For erasure rate $p<1/2$, is $\\Phi_p(f)$ maximized over unbiased Boolean $f$ by a majority function?",
     tags=["noise_model", "majority", "optimization"])
node(span("(When \\(p\\ge \\tfrac12\\), dictators", "\\cite{ODWright2012,ODonnellOP}.)"),
     id="TP1", type="theorem", name="Dictators are optimal for p >= 1/2", confidence=0.7,
     origin="external", origin_citation="O'Donnell & Wright 2012; O'Donnell 2012",
     assumptions=["\\(p\\ge \\tfrac12\\)"], conclusions=["dictators are optimal"],
     tags=["noise_model", "optimization"])

# ================= Section 2: counterexample =================
node(span("Consider the linear threshold function", "note \\(t\\neq 0\\) in our case)."),
     id="DP6", type="definition", name="GPT-5 Pro counterexample LTF f on 5 bits", confidence=0.8,
     definiendum="$f$", genus="linear threshold function",
     differentia=["f(x_1,\\ldots,x_5)\\;=\\;\\mathrm{sgn}\\!\\big(x_1-3x_2+x_3-x_4+3x_5\\big)"],
     statement_short="$f=\\mathrm{sgn}(x_1-3x_2+x_3-x_4+3x_5)$ on $\\{-1,1\\}^5$ (the argument is never 0).",
     tags=["linear_threshold_functions", "counterexample"])
node(span("Then \\(f(-x)=-f(x)\\), hence", "is unbiased."), id="ClP2", type="claim",
     name="The counterexample f is odd, hence unbiased", confidence=0.75,
     assumptions=[], conclusions=["\\(f(-x)=-f(x)\\)", "\\(f\\) is unbiased"],
     tags=["boolean_functions"])
node(fact("F1"), id="TP2", type="theorem", name="Majority is not optimal for NICD with erasures at p=0.4, n=5",
     confidence=1.0, main=True,
     assumptions=["\\(p=0.40\\)"],
     conclusions=["&\\Phi_{0.40}(f)=\\frac{2689}{6250}=0.43024,\\quad \\Phi_{0.40}(\\mathrm{Maj}_5)=\\frac{5363}{12500}=0.42904,",
                  "\\(\\Phi_{0.40}(f)> \\Phi_{0.40}(\\mathrm{Maj}_5)\\)",
                  "majority is not optimal at \\(p=0.4\\) already for \\(n=5\\)"],
     statement_short="At erasure rate $p=0.4$ the 5-bit LTF $f$ beats $\\mathrm{Maj}_5$: $\\Phi(f)=0.43024>0.42904=\\Phi(\\mathrm{Maj}_5)$.",
     tags=["counterexample", "noise_model", "majority"])
node(fact("F3"), id="PP1", type="proof", name="Proof of Theorem 1 (pointer)", confidence=1.0,
     proves="TP2", proof_strategy=["direct"],
     statement_short="Pointer: the verification is carried out in Appendix A.")

# ================= Section 3: Majority is least stable =================
node(span("The ``Majority‑is‑Least‑Stable'' conjecture states:", "by the majority function $\\mathrm{Maj}_n$."),
     id="CnjP1", type="conjecture", name="Majority is Least Stable conjecture", confidence=0.9,
     origin="external", origin_citation="Majority is Least Stable conjecture (Benjamini, Kalai, Schramm); cf. Jain 2017; Biswas & Sarkar 2023",
     assumptions=["linear threshold functions $f:\\{-1,1\\}^n\\to\\{-1,1\\}$", "odd $n$", "$p \\in [0,1]$"],
     conclusions=["the noise stability \\[ \\mathrm{Stab}_{p}[f]\\ :=\\ \\sum_{S \\subseteq [n]}p^{|S|}\\,\\widehat{f}(S)^2 \\] is minimized by the majority function $\\mathrm{Maj}_n$"],
     statement_short="Among LTFs on an odd number of bits, majority minimizes the noise stability $\\mathrm{Stab}_p[f]=\\sum_S p^{|S|}\\widehat f(S)^2$ for every $p$.",
     tags=["noise_stability", "linear_threshold_functions", "majority"])
node(span("Equivalently, with $z$ drawn from the erasure model", "of $f(z)$ among LTFs."),
     id="ClP3", type="claim", name="Noise stability as L2 norm under erasures", confidence=0.75,
     origin="external", origin_citation=STD,
     assumptions=["$z$ drawn from the erasure model at rate $p$"],
     conclusions=["$\\mathrm{Stab}_{p}(f)=\\mathbb{E}\\big[f(z)^2\\big]$",
                  "the conjecture asserts that the majority functions minimize the \\(L_2\\)-norm of $f(z)$ among LTFs"],
     statement_short="$\\mathrm{Stab}_p(f)=\\mathbb{E}[f(z)^2]$ for an erasure sample $z$, so the conjecture is an $L_2$-minimization statement.",
     tags=["noise_stability", "identity"])
node(span("Although \\(\\mathbb{E}|f(z)| \\le", "between these two optimization problems."),
     id="RP1", type="remark", name="No known implication between L1 and L2 problems", confidence=0.7,
     tags=["noise_stability", "noise_model"])
node(span("After identifying the counterexample presented here", "they are the same function."),
     id="ClP4", type="claim", name="The counterexample coincides with Jain's LTF up to symmetries",
     confidence=0.7, rigor="semi_formal",
     assumptions=[],
     conclusions=["up to permutation and flips of variables, they are the same function"],
     statement_short="$f$ equals Jain's counterexample $\\mathrm{sgn}(2x_1+2x_2+x_3+x_4+x_5)$ up to permuting and flipping variables.",
     tags=["linear_threshold_functions", "counterexample"])
node(fact("F4"), id="RP2", type="remark", name="L1 comparison is more delicate than L2", confidence=1.0,
     statement_short="Comparing $L_1$ norms lacks orthogonality and needs more casework, which may explain why the Jain counterexample was not tried before.",
     tags=["noise_model"])
node(fact("F5"), id="RP3", type="remark", name="No counterexample near p=0 for NICD with erasures", confidence=1.0,
     statement_short="Unlike Majority-is-Least-Stable, whose counterexample works near $p=0$, the NICD question has none near $p=0$ for fixed $n$.",
     tags=["noise_model", "majority"])
node(fact("F6"), id="RP4", type="remark", name="Brute-force search and the AI contribution", confidence=1.0,
     tags=["ai_assisted"])

# ================= Section 4: optimality near p=0 =================
node(fact("F7"), id="LP1", type="lemma", name="First-order expansion of Phi_p", confidence=1.0,
     assumptions=["unbiased $f:\\{\\pm1\\}^n\\to\\{\\pm1\\}$"],
     conclusions=["\\Bigl|\\Phi_p(f)-p\\sum_{i=1}^n|\\hat f(i)|\\Bigr| \\;\\le\\; \\Bigl((n-1)\\sqrt n+\\tbinom{n}{2}\\Bigr)p^2."],
     statement_short="For unbiased $f$, $\\Phi_p(f)=p\\sum_i|\\hat f(i)|+O_n(p^2)$ with explicit constant $(n-1)\\sqrt n+\\binom n2$.",
     tags=["bound", "fourier_analysis"])
pp2 = node(fact("F8"), id="PP2", type="proof", name="Proof of Lemma 5", confidence=1.0, proves="LP1",
           proof_strategy=["case_analysis"],
           statement_short="Condition on the number $K$ of non-erased coordinates: $K=0$ gives 0, $K=1$ gives the level-1 term, $K\\ge2$ is $O(p^2)$.")
node(fact("F9"), id="LP2", type="lemma", name="Majority maximizes the sum of degree-1 Fourier coefficients",
     confidence=1.0, origin="external", origin_citation="O'Donnell, Analysis of Boolean Functions, Thm. 2.33",
     assumptions=["$n$ be odd", "all Boolean functions $f:\\{-1,1\\}^n\\to\\{-1,1\\}$"],
     conclusions=["the quantity \\[ \\sum_{i=1}^n \\widehat{f}(i) \\] is uniquely maximized by the majority function \\[ \\mathrm{Maj}_n(x)\\;=\\;\\mathrm{sgn}(x_1+\\cdots+x_n). \\]"],
     statement_short="For odd $n$, $\\mathrm{Maj}_n$ is the unique Boolean function maximizing $\\sum_i \\widehat f(i)$.",
     tags=["fourier_analysis", "majority", "optimization"])
node(fact("F10"), id="TP3", type="theorem", name="Majority is optimal for NICD with erasures near p=0",
     confidence=1.0, main=True,
     assumptions=["Fix odd $n$."],
     conclusions=["There exists $p_0=p_0(n)>0$ such that for all $p\\in(0,p_0)$, the function $\\mathrm{Maj}_n$ is the unique maximizer of $\\Phi_p$ over unbiased Boolean $f$",
                  "\\Phi_p(\\mathrm{Maj}_n) > \\Phi_p(f)\\qquad\\text{for all unbiased }f\\neq \\mathrm{Maj}_n."],
     statement_short="For each fixed odd $n$ there is $p_0(n)>0$ such that $\\mathrm{Maj}_n$ uniquely maximizes $\\Phi_p$ over unbiased $f$ for $p<p_0$.",
     tags=["optimization", "majority", "noise_model"])
node(fact("F11"), id="PP3", type="proof", name="Proof of Theorem 7", confidence=1.0, proves="TP3",
     proof_strategy=["direct"],
     statement_short="First-order perturbation: Lemma 5 reduces $\\Phi_p$ to $p\\sum_i|\\hat f(i)|+O(p^2)$, and Lemma 6 gives a positive gap $\\delta_n$ at first order.")

# ================= Appendix A =================
node(span("The majority function $\\mathrm{Maj}_n: \\{-1,1\\}^n", "and $-1$ otherwise."), id="DP7",
     type="definition", name="Majority function", confidence=0.9, origin="external", origin_citation=STD,
     definiendum="$\\mathrm{Maj}_n$",
     differentia=["\\mathrm{Maj}_n(x_1,\\dots,x_n)=\\mathrm{sgn}(x_1+\\cdots+x_n)"],
     tags=["majority", "boolean_functions"])
app_start = SRC.index("Its unique multilinear expansions for $n=3,5$")
node(span("Its unique multilinear expansions for $n=3,5$", "=\\frac{5363}{12500}=0.42904$."),
     id="PP4", type="proof", name="Manual verification of Theorem 1 (Appendix A)", confidence=0.85,
     proves="TP2", proof_strategy=["case_analysis", "algebraic_manipulation"],
     statement_short="Exact computation of $\\mathbb{E}|\\mathrm{Maj}_5(z)|$ and $\\mathbb{E}|f(z)|$ as polynomials in $p$ by conditioning on erased coordinates. Key step: writing $f=\\mathrm{Maj}_3(-x_2,x_5,\\mathrm{Maj}_3(x_1,x_3,-x_4))$.")

# ================= proof steps =================
def step(stmt, id, parent, order, subclass, name, short, conf=0.75):
    p = next(n for n in nodes if n["id"] == parent)
    text, pos = stmt
    nodes.append({"id": id, "type": "proof_step", "parent_id": parent, "step_order": order,
                  "subclass": subclass, "name": name, "statement": text, "statement_short": short,
                  "section": p["section"], "origin": p["origin"], "confidence": conf})

f8 = F["F8"]["start"]
step(span("Let $K:=|\\{i:Z_i\\neq 0\\}|$", "We treat three cases.", f8), "PSP1", "PP2", 1, "setup",
     "Condition on the number of non-erased coordinates", "Let $K\\sim\\mathrm{Bin}(n,p)$ count non-erased coordinates and condition on it.")
step(span("\\textbf{Case \\(K=0\\).}", "since $f$ is unbiased.", f8), "PSP2", "PP2", 2, "case_split",
     "Case K=0", "No coordinate survives, so $f(Z)=\\hat f(\\emptyset)=0$ by unbiasedness.", 0.95)
step(span("\\textbf{Case \\(K=1\\).}", "(by Cauchy--Schwarz).", f8), "PSP3", "PP2", 3, "case_split",
     "Case K=1", "One survivor gives $p(1-p)^{n-1}\\sum_i|\\hat f(i)|$, within $(n-1)\\sqrt n\\,p^2$ of $p\\sum_i|\\hat f(i)|$ by Cauchy-Schwarz.", 0.95)
step(span("\\textbf{Case \\(K\\ge2\\).}", "=\\binom{n}{2}p^2. \\]", f8), "PSP4", "PP2", 4, "case_split",
     "Case K>=2", "Bound the contribution by $\\Pr[K\\ge2]\\le\\binom n2p^2$ using $|f(Z)|\\le1$ and a union bound.", 0.95)
step(span("Combining the three cases gives", "as claimed.", f8), "PSP5", "PP2", 5, "conclude",
     "Combine the cases", "Add the three case bounds to get the lemma.")

f11 = F["F11"]["start"]
step(span("By Lemma~\\ref{lemma1},", "where $C_n:=(n-1)\\sqrt n+\\binom{n}{2}$.", f11), "PSP6", "PP3", 1, "apply_lemma",
     "Apply Lemma 5", "Write $\\Phi_p(g)=p\\sum_i|\\hat g(i)|+E_g(p)$ with $|E_g(p)|\\le C_np^2$ by Lemma 5.")
step(span("Since $\\Phi_p$ and $\\sum_i|\\hat g(i)|$ are invariant", "likewise for $\\mathrm{Maj}_n$.", f11), "PSP7", "PP3", 2, "setup",
     "WLOG nonnegative level-1 coefficients", "By invariance under coordinate flips, assume all level-1 coefficients of the competitor are nonnegative.")
step(span("Let \\[ \\delta_n", "implies a positive gap).", f11), "PSP8", "PP3", 3, "introduce_variable",
     "Define the first-order gap delta_n", "Define the gap $\\delta_n>0$ between $\\sum_i\\widehat{\\mathrm{Maj}_n}(i)$ and any other $f$, positive by Lemma 6 and finiteness.")
step(span("Then for any unbiased \\(f\\ne \\mathrm{Maj}_n\\),", "- 2C_n\\,p^2. \\]", f11), "PSP9", "PP3", 4, "bound_estimate",
     "Lower-bound the difference", "$\\Phi_p(\\mathrm{Maj}_n)-\\Phi_p(f)\\ge p\\delta_n-2C_np^2$.")
step(span("Choose \\(p_0:=", "proving the claim and the uniqueness.", f11), "PSP10", "PP3", 5, "conclude",
     "Choose p_0", "With $p_0=\\min\\{\\delta_n/(4C_n),1\\}$ the difference is at least $p\\delta_n/2>0$.")

a = app_start
step(span("Its unique multilinear expansions", "when $n$ is odd.", a), "PSP11", "PP4", 1, "setup",
     "Fourier expansions of Maj_3 and Maj_5", "Recall the multilinear expansions of $\\mathrm{Maj}_3$ and $\\mathrm{Maj}_5$ (O'Donnell Thm. 5.19).")
step(span("\\paragraph{Multilinear expansion of the counterexample $f$.}", "gives the displayed formula.", a), "PSP12", "PP4", 2,
     "algebraic_manipulation", "Multilinear expansion of f", "Derive the factorized multilinear form of $f$.", 0.95)
step(span("The counterexample found by GPT‑5 Pro,", "x_1x_3x_4)\\Big). \\]", a), "PSP13", "PSP12", 1, "other",
     "State the factorized form", "$f=\\tfrac14(2(-x_2+x_5)+(1+x_2x_5)(x_1+x_3-x_4+x_1x_3x_4))$.")
step(span("Indeed, $f$ acts as follows:", "\\mathrm{Maj}_3(x_1,x_3,-x_4)\\big). \\]", a), "PSP14", "PSP12", 2, "case_split",
     "f as nested majority", "Casework on $-x_2+x_5$ shows $f=\\mathrm{Maj}_3(-x_2,x_5,\\mathrm{Maj}_3(x_1,x_3,-x_4))$.")
step(span("Plugging in $\\mathrm{Maj}_3(a,b,c)", "gives the displayed formula.", a), "PSP15", "PSP12", 3, "substitute",
     "Substitute Maj_3 expansion", "Substituting $\\mathrm{Maj}_3(a,b,c)=\\tfrac12(a+b+c-abc)$ yields the factorized form.")
step(span("\\paragraph{Expected value of $|\\mathrm{Maj}_5(z)|$.}", "trivially the value is $1$.", a), "PSP16", "PP4", 3,
     "algebraic_manipulation", "Expected value of |Maj_5(z)|", "Compute $\\mathbb{E}|\\mathrm{Maj}_5(z)|$ as a polynomial in $p$.", 0.95)
step(span("Extend functions on $\\{-1,1\\}^5$", "p^{k}(1-p)^{5-k}. \\]", a), "PSP17", "PSP16", 1, "introduce_variable",
     "Extend to erasure samples and define K", "Evaluate the multilinear extension at erasure samples; $K\\sim\\mathrm{Bin}(5,p)$ counts nonzeros.")
step(span("Then \\begin{align*} \\mathbb{E}\\,|\\mathrm{Maj}_5(z)|", "\\end{align*}", a), "PSP18", "PSP16", 2, "algebraic_manipulation",
     "Sum over K", "Sum conditional expectations weighted by $\\Pr(K=k)$ to get $\\tfrac{15}{8}p-\\tfrac{15}{4}p^2+\\dots+\\tfrac94p^5$.")
step(span("Here are the conditional expectations, by symmetry", "trivially the value is $1$.", a), "PSP19", "PSP16", 3, "case_split",
     "Conditional expectations by K", "Justify each conditional expectation $0,\\tfrac38,\\tfrac38,\\tfrac58,\\tfrac58,1$ case by case.")
step(span("Here are the conditional expectations, by symmetry", "average over their signs).", a), "PSP20", "PSP19", 1, "setup",
     "Symmetry reduction", "By symmetry fix the nonzero coordinates and average over signs.")
cases = [("\\textbf{Case \\(K=0\\)}:", "=0\\).", "0"), ("\\textbf{Case \\(K=1\\)}:", "=\\tfrac{3}{8}\\).", "1"),
         ("\\textbf{Case \\(K=2\\)}:", "conditional expectation is $\\tfrac{3}{8}$.", "2"),
         ("\\textbf{Case \\(K=3\\)}:", "gives $\\tfrac{5}{8}$.", "3"),
         ("\\textbf{Case \\(K=4\\)}:", "hence $\\tfrac{5}{8}$.", "4"),
         ("\\textbf{Case \\(K=5\\)}:", "trivially the value is $1$.", "5")]
shorts = ["All coordinates erased: value 0.", "One survivor: $|\\mathrm{Maj}_5(z)|=3/8$.",
          "Two survivors: $\\tfrac38(z_1+z_2)$ averages to $3/8$.", "Three survivors: average $5/8$ by checking $\\{\\pm1\\}^3$.",
          "Four survivors: zero iff two $-1$'s (6 of 16), else 1, average $5/8$.", "No erasure: value 1."]
appB = SRC.index("Here are the conditional expectations", a)
for k, ((s0, s1, kk), sh) in enumerate(zip(cases, shorts)):
    step(span(s0, s1, appB), f"PSP{21+k}", "PSP19", 2 + k, "case_split", f"Case K={kk}", sh, 0.95)
step(span("\\paragraph{Expected value of $|f(z)|$.}", "=\\frac{5363}{12500}=0.42904$.", a), "PSP27", "PP4", 4,
     "algebraic_manipulation", "Expected value of |f(z)|", "Compute $\\mathbb{E}|f(z)|$ and compare at $p=0.4$.", 0.95)
step(span("Set \\[ M:=", "\\tfrac12(1+z_2z_5)M . \\]", a), "PSP28", "PSP27", 1, "introduce_variable",
     "Introduce inner majority M", "Let $M=\\mathrm{Maj}_3(z_1,z_3,-z_4)$ and write $f(z)=\\tfrac12(-z_2+z_5)+\\tfrac12(1+z_2z_5)M$.")
step(span("Taking the conditional expectation over $(z_2,z_5)$", "and opposite (prob.\\ $p^2/2$), giving $1$.", a), "PSP29", "PSP27", 2,
     "algebraic_manipulation", "Average over (z_2,z_5)", "Four cases on $(z_2,z_5)$ give $\\mathbb{E}|f|=\\tfrac{1-2p+2p^2}{2}\\mathbb{E}|M|+p-\\tfrac{p^2}{2}$.")
step(span("It remains to compute $\\mathbb{E}|M|$", "and $|M|=1$.", a), "PSP30", "PSP27", 3, "setup",
     "Cases for E|M|", "Reduce to $\\mathbb{E}|M|$ and compute it by the number of nonzeros among $(z_1,z_3,z_4)$.")
step(span("Therefore, \\[ \\mathbb{E}|M|", "+p^5. \\]", a), "PSP31", "PSP27", 4, "algebraic_manipulation",
     "Polynomial for E|f(z)|", "$\\mathbb{E}|M|=\\tfrac32p-\\tfrac32p^2+p^3$, hence $\\mathbb{E}|f(z)|=\\tfrac74p-\\dots+p^5$.")
step(span("At $p=0.4$ this gives", "=\\frac{5363}{12500}=0.42904$.", a), "PSP32", "PSP27", 5, "conclude",
     "Evaluate at p=0.4", "Evaluate both polynomials at $p=0.4$: $0.43024>0.42904$.")

# ================= edges =================
# pass 2: defined terms
for t in ["DP2", "DP3", "LP1", "LP2", "TP3", "DP7"]:
    edge("DP1", t, conf=0.75, basis="term")
for t in ["ClP1", "DP5", "OpenP1", "ClP2", "LP1", "PP2", "TP3", "PP3", "RP1"]:
    edge("DP2", t, conf=0.8, basis="term")
for t in ["DP5", "LP1", "PP2", "PP3", "PP4", "CnjP1", "LP2"]:
    edge("DP3", t, conf=0.75, basis="term")
for t in ["DP5", "ClP3", "PP2", "PP4"]:
    edge("DP4", t, conf=0.8, basis="term")
for t in ["OpenP1", "TP2", "RP1", "LP1", "PP2", "TP3", "PP3"]:
    edge("DP5", t, conf=0.85, basis="term")
for t in ["ClP2", "TP2", "ClP4", "PP4"]:
    edge("DP6", t, conf=0.85, basis="term")
for t in ["TP2", "CnjP1", "TP3", "PP3", "PP4", "OpenP1"]:
    edge("DP7", t, conf=0.75, basis="term")
edge("ClP1", "ClP2", conf=0.75, basis="inferred")
edge("ClP2", "TP2", conf=0.7, basis="inferred")
edge("CnjP1", "ClP3", conf=0.9, basis="named")           # "the conjecture asserts"
edge("ClP3", "RP1", conf=0.75, basis="inferred")
edge("OpenP1", "RP1", conf=0.85, basis="named", mention=True)
edge("CnjP1", "RP1", conf=0.75, basis="inferred", mention=True)
edge("CnjP1", "ClP4", conf=0.7, basis="inferred", mention=True)
edge("TP2", "ClP4", conf=0.7, basis="inferred", mention=True)
edge("CnjP1", "RP2", conf=0.85, basis="named", mention=True)
edge("OpenP1", "RP2", conf=0.85, basis="named", mention=True)
edge("PP4", "RP2", conf=0.85, basis="named", mention=True)  # "reflected in Appendix A"
edge("CnjP1", "RP3", conf=0.85, basis="named", mention=True)
edge("OpenP1", "RP3", conf=0.85, basis="named", mention=True)
edge("TP3", "RP3", conf=0.9, basis="named")                 # "we show that majority is optimal (see Section 4)"
edge("OpenP1", "RP4", conf=0.6, basis="inferred", mention=True)
edge("TP1", "OpenP1", conf=0.75, basis="named", mention=True)
# resolves
edge("OpenP1", "TP2", "resolves", conf=0.9, basis="named")
edge("OpenP1", "TP3", conf=0.7, basis="inferred", mention=True)
# proofs
edge("PP4", "TP2", "proves", conf=0.9, basis="named")
edge("PP4", "PP1", conf=0.9, basis="named")   # continuation: "See Appendix A"
# pass 3: results used in proofs (refs added by finalize for PP3)
# pass 4: inside proofs
for s in ["PSP2", "PSP3", "PSP4"]:
    edge(s, "PSP5", conf=0.9, basis="named")  # "Combining the three cases"
edge("PSP1", "PSP3", conf=0.7, basis="inferred")
edge("PSP1", "PSP4", conf=0.7, basis="inferred")
edge("PSP6", "PSP9", conf=0.8, basis="inferred")
edge("PSP7", "PSP8", conf=0.7, basis="inferred")
edge("PSP8", "PSP9", conf=0.8, basis="inferred")
edge("PSP9", "PSP10", conf=0.8, basis="inferred")
edge("PSP6", "PSP10", conf=0.75, basis="inferred")
edge("PSP11", "PSP16", conf=0.8, basis="inferred")
edge("PSP17", "PSP18", conf=0.75, basis="inferred")
edge("PSP19", "PSP18", conf=0.8, basis="inferred")
edge("PSP12", "PSP28", conf=0.9, basis="named")   # "Using the factorized form"
edge("PSP14", "PSP28", conf=0.7, basis="inferred")
edge("PSP28", "PSP29", conf=0.8, basis="inferred")
edge("PSP29", "PSP31", conf=0.8, basis="inferred")
edge("PSP30", "PSP31", conf=0.8, basis="inferred")
edge("PSP16", "PSP32", conf=0.9, basis="named")   # "the earlier computation yields"

graph = {
    "metadata": {
        "title": "Counterexample to majority optimality in NICD with erasures",
        "arxiv_id": "2510.20013", "authors": ["Paata Ivanisvili", "Xinyuan Xie"], "year": 2025,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "boundary_uncertain", "nodes": ["PP1", "PP4", "DP7"],
             "note": "Theorem 1's proof is the pointer 'See Appendix A'; the appendix's manual verification is a separate prose proof PP4 (proves TP2, uses-edge PP4->PP1 as continuation). PP4 starts after the appendix's definition of Maj_n, which is kept as its own definition DP7 since Theorem 1 and Theorem 7 use Maj_n."},
            {"category": "type_uncertain", "nodes": ["DP3"],
             "note": "definition or external theorem: the sentence asserts existence/uniqueness of the multilinear representation and defines the Fourier coefficients; kept as definition (the heading is 'Multilinear extension')."},
            {"category": "type_uncertain", "nodes": ["ClP1"],
             "note": "definition or claim: the sentence names 'oddness' and asserts it implies unbiasedness; kept as an external standard claim."},
            {"category": "not_extracted", "nodes": [],
             "note": "The appendix's verbatim block (link to the GPT-5 Pro chat), the preface, the acknowledgments and the sentence 'Set n=5 and p=0.40' (the values are restated in Theorem 1) get no nodes."},
            {"category": "source_problem", "nodes": ["PP2"],
             "note": "Lemma 5's proof writes the erasure sample as capital Z while the model (DP4) uses lowercase z; treated as the same object."},
        ],
        "extraction_comment": "Theorem 7's uniqueness claim conflicts with the invariance its own proof invokes: Phi_p is unchanged by flipping coordinates (and by f -> -f), so flipped majorities attain the same value; uniqueness can hold only up to these symmetries.",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
