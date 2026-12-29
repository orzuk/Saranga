"""Build the SARANGA v7 extraction of Dobriban 2026 (arXiv 2607.12208).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py, builds the JSON and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/dobriban_bh_fdr_2026"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/dobriban_bh_fdr_2026.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_dobriban_bh_fdr_2026")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def _pat(s):
    return r"\s*".join(re.escape(t) for t in s.split())


def find(s, pos=0):
    m = re.compile(_pat(s)).search(SRC, pos)
    if not m:
        raise ValueError(f"not found: {s!r} after {pos}")
    return m.start(), m.end()


def span(start, end, after=None):
    """Verbatim span (whitespace collapsed) from `start` through the end of `end`."""
    pos = find(after)[0] if after else 0
    i, _ = find(start, pos)
    _, j = find(end, i)
    return ws(SRC[i:j])


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


nodes, edges = [], []


def node(**kw):
    kw.setdefault("section", "")
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


def steps(parent, items, prefix, typ="proof_step", start_seq=None, conf=0.75):
    """items: (name, subclass, statement, short, [children]) ; returns next seq."""
    seq = start_seq
    for k, it in enumerate(items, 1):
        nm, sub, st, short = it[:4]
        kids = it[4] if len(it) > 4 else []
        sid = f"{prefix}{seq}"
        seq += 1
        n = node(id=sid, type=typ, name=nm, statement=st, subclass=sub,
                 parent_id=parent, step_order=k, confidence=conf)
        if short:
            n["statement_short"] = short
        if kids:
            seq = steps(sid, kids, prefix, typ, seq, conf)
    return seq


STD = "standard (uncited)"

# ===================== Section 1 =====================
node(id="TP1", type="theorem", name="FDR control of BH under independence or PRDS",
     statement=span("The Benjamini--Hochberg (BH) procedure is the standard method",
                    r"condition of \citet{BenjaminiYekutieli2001}."),
     confidence=0.75, origin="external",
     origin_citation="Benjamini & Hochberg 1995; Benjamini & Yekutieli 2001",
     assumptions=["when the $p$-values are independent",
                  "when they satisfy the weaker positive regression dependence condition"],
     conclusions=["It controls the FDR"],
     statement_short="BH controls the FDR for independent $p$-values and under positive regression dependence (PRDS).",
     tags=["false_discovery_rate", "multiple_testing"])
node(id="DP1", type="definition", name="Gaussian observation vector",
     statement=span(r"Let $X\sim \mathcal{N}_m(\mu,\Sigma)$", "is a correlation matrix."),
     confidence=0.8, origin="external", origin_citation=STD,
     definiendum="$X$", tags=["gaussian"])
node(id="DP2", type="definition", name="Two-sided Gaussian p-value",
     statement=span(r"For $1\le i\le m$, form the two-sided Gaussian", r"$\overline\Phi=1-\Phi$."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$P_i$", "$\\Phi$", "$\\overline\\Phi$"],
     statement_short="$P_i=2\\overline\\Phi(|X_i|)$, with $\\Phi$ the standard normal CDF.",
     tags=["p_value", "two_sided_test"])
node(id="AP1", type="algorithm", name="Benjamini--Hochberg procedure",
     statement=span(r"The Benjamini--Hochberg (BH) procedure \citep{BenjaminiHochberg1995}",
                    r"$P_i\le t_R$."),
     confidence=0.85, origin="external", origin_citation="Benjamini & Hochberg 1995",
     input=["level $\\alpha \\in (0,1)$"],
     output=["rejects those hypotheses $H_i:\\mu_i=0$ with $P_i\\le t_R$"],
     statement_short="Linear step-up rule: find the largest $r$ with at least $r$ $p$-values below $\\alpha r/m$ and reject those below $t_R$.",
     tags=["multiple_testing", "step_up"])
a1 = r"The Benjamini--Hochberg (BH) procedure \citep{BenjaminiHochberg1995}"
steps("AP1", [
    ("Critical values", "initialize", span(a1, r"$t_r=\alpha r/m$."), "Set critical values $t_r=\\alpha r/m$."),
    ("Rejection count R", "compute", span("Let $ R=\\max", "if the set is empty.", after=a1),
     "Largest $r$ with at least $r$ $p$-values below $t_r$."),
    ("Reject", "return", span("The BH procedure rejects", r"$P_i\le t_R$.", after=a1),
     "Reject hypotheses with $P_i\\le t_R$."),
], "ASP", "algorithm_step", 1, conf=0.75)
node(id="DP3", type="definition", name="True-null set and number of false rejections",
     statement=span(r"If $I_0=\{i:\mu_i=0\}$ denotes", r"I_0:P_i\le t_R\}. $"),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$I_0$", "$V$", "number of false rejections"], tags=["multiple_testing"])
node(id="DP4", type="definition", name="False discovery proportion and false discovery rate",
     statement=span("The false discovery proportion (FDP)", r"$\operatorname{FDR}=\mathbb E[\operatorname{FDP}]$."),
     confidence=0.9, origin="external", origin_citation="Benjamini & Hochberg 1995",
     definiendum=["false discovery proportion (FDP)", "false discovery rate"],
     statement_short="$\\mathrm{FDP}=V/\\max(R,1)$ and $\\mathrm{FDR}=\\mathbb E[\\mathrm{FDP}]$.",
     tags=["false_discovery_rate"])
node(id="CnjP1", type="conjecture", name="FDR control of BH for correlated two-sided Gaussian tests",
     statement=span("A key question about the BH procedure is the following:", r"\end{center}"),
     confidence=0.8, origin="external",
     origin_citation="Reiner-Benaim 2007; Benjamini 2010; Sarkar 2023",
     assumptions=["for every $m$, every mean vector, every correlation matrix, and every $\\alpha\\in(0,1)$"],
     conclusions=["the Benjamini--Hochberg procedure control the false discovery rate at level $\\alpha$, i.e., do we have $\\operatorname{FDR}\\le\\alpha$"],
     statement_short="BH at level $\\alpha$ has $\\mathrm{FDR}\\le\\alpha$ for two-sided Gaussian $p$-values with any correlation matrix, mean and $m$.",
     tags=["false_discovery_rate", "multiple_testing", "dependence"])
node(id="DP5", type="definition", name="Independent standard normal latent variables",
     statement=span(r"Let $ Z,\,(\varepsilon_i)_{i\ge1}", "standard normal random variables."),
     confidence=0.85,
     definiendum=["$Z$", "$\\varepsilon_i$", "$\\eta_j$", "$\\xi_k$"], tags=["gaussian", "factor_model"])
node(id="DP6", type="definition", name="Three-block Gaussian factor model",
     statement=span("For a fixed $N$, define three coordinate blocks by", r"\end{align}"),
     confidence=0.85,
     definiendum=["$X_i^{(0)}$", "$X_j^{(1)}$", "$X_k^{(2)}$"],
     statement_short="One latent factor $Z$: $96N$ null coordinates load $+3/10$ on $Z$, $N$ and $3N$ signal coordinates (means $12/5$, $22/5$) load $-3/10$, $-18/25$.",
     tags=["factor_model", "counterexample"])
node(id="TP2", type="theorem",
     name="The Benjamini--Hochberg Procedure Can Fail to Control the FDR for Correlated Two-Sided Gaussian Tests",
     statement=fact("F2"), confidence=1.0, main=True,
     assumptions=[r"For each integer $N\ge1$, let $m_N=100N$, let the first $96N$ hypotheses be true nulls, and let $\operatorname{FDR}_N$ denote the FDR in the model above",
                  r"the Benjamini--Hochberg procedure at level $\alpha=0.01$"],
     conclusions=[r"for all sufficiently large $N$, $$ \operatorname{FDR}_N>0.0104>\alpha. $$",
                  "Consequently, the conjecture is false."],
     statement_short="In the three-block factor model with $m=100N$, BH at $\\alpha=0.01$ has $\\mathrm{FDR}_N>0.0104$ for all large $N$, disproving the conjecture.",
     tags=["false_discovery_rate", "counterexample", "two_sided_test"])
node(id="PP1", type="proof", name="Proof of the main theorem (pointer)", statement=fact("F3"),
     confidence=1.0, proves="TP2", proof_strategy=["construction"],
     statement_short="Pointer: the argument fills the rest of the paper; the final strict inequality is the interval-arithmetic certificate of Appendix B.")

# ===================== Section 2 =====================
node(id="TP3", type="theorem", name="Benjamini--Hochberg theorem (FDR <= pi_0 alpha under independence)",
     statement=span("Under mutual independence of the null",
                    r"where $\pi_0=|I_0|/m$ \citep{BenjaminiHochberg1995}."),
     confidence=0.85, origin="external", origin_citation="Benjamini & Hochberg 1995",
     assumptions=["Under mutual independence of the null $p$-values and independence from the nonnull $p$-values"],
     conclusions=["ordinary BH satisfies the sharper bound $\\operatorname{FDR}\\le\\pi_0\\alpha$"],
     tags=["false_discovery_rate", "independence"])
node(id="TP4", type="theorem", name="BH FDR control under PRDS",
     statement=span("The same bound holds under positive regression dependence",
                    r"\citep{BenjaminiYekutieli2001,Sarkar2002,BlanchardRoquain2008}."),
     confidence=0.85, origin="external",
     origin_citation="Benjamini & Yekutieli 2001; Sarkar 2002; Blanchard & Roquain 2008",
     assumptions=["under positive regression dependence on the subset of true nulls (PRDS)"],
     conclusions=["The same bound holds"],
     tags=["false_discovery_rate", "positive_dependence"])
node(id="TP5", type="theorem", name="Benjamini--Yekutieli harmonic correction under arbitrary dependence",
     statement=span("By contrast, under completely arbitrary dependence",
                    r"control \citep{BenjaminiYekutieli2001}."),
     confidence=0.85, origin="external", origin_citation="Benjamini & Yekutieli 2001",
     assumptions=["under completely arbitrary dependence"],
     conclusions=["replacing $\\alpha$ by $\\alpha/H_m$, where $H_m=\\sum_{r=1}^m r^{-1}$, restores level-$\\alpha$ control"],
     tags=["false_discovery_rate", "arbitrary_dependence"])
node(id="TP6", type="theorem", name="One-sided Gaussian tests with nonnegative correlations are PRDS",
     statement=span("For one-sided Gaussian tests, nonnegative correlations",
                    r"PRDS setting \citep{BenjaminiYekutieli2001,Sarkar2002}."),
     confidence=0.7, origin="external", origin_citation="Benjamini & Yekutieli 2001; Sarkar 2002",
     assumptions=["For one-sided Gaussian tests, nonnegative correlations"],
     conclusions=["provide an important PRDS setting"], tags=["positive_dependence", "gaussian"])
node(id="RP1", type="remark", name="Two-sided folding breaks PRDS arguments",
     statement=span("The two-sided transformation is qualitatively different", "to the folded Gaussian vector."),
     confidence=0.75,
     statement_short="$\\{P_i\\le t\\}$ is a union of two Gaussian tails with opposite conditional shifts, so monotone-regression arguments do not transfer.",
     tags=["two_sided_test", "dependence"])

# ===================== Section 3 =====================
node(id="DP7", type="definition", name="Empirical p-value CDF",
     statement=span("For a sample of size $M_N$, let", r"0\le t\le1. $$"),
     confidence=0.85, definiendum="$\\widehat G_N$", tags=["empirical_cdf"])
node(id="DP8", type="definition", name="BH grid and BH p-value threshold",
     statement=span("Let the BH grid be", r"\cup\{0\}\right). $$"),
     confidence=0.85, definiendum=["$\\mathcal T_N$", "$\\tau_N$", "BH $p$-value threshold"],
     statement_short="$\\tau_N$ is the largest grid point $\\alpha r/M_N$ with $\\widehat G_N(t)\\ge t/\\alpha$, or $0$.",
     tags=["empirical_cdf", "multiple_testing"])
node(id="ClP1", type="claim", name="BH threshold equals alpha R_N / M_N",
     statement=span(r"This is exactly $\tau_N=\alpha R_N/M_N$", "the $r$th BH critical value."),
     confidence=0.7, assumptions=[], conclusions=[r"This is exactly $\tau_N=\alpha R_N/M_N$"],
     statement_short="The crossing threshold $\\tau_N$ equals the BH threshold $\\alpha R_N/M_N$.",
     tags=["multiple_testing"])
node(id="LP1", type="lemma", name="Two strict sign conditions bracket the BH threshold",
     statement=fact("F4"), confidence=1.0,
     assumptions=[r"Fix $\alpha\in(0,1)$",
                  r"Suppose $M_N\to\infty$ and, for a continuous distribution function $G$ on $[0,1]$, $ \|\widehat G_N-G\|_\infty\longrightarrow0. $",
                  r"Let $0<v\le w\le\alpha$",
                  r"G(t)<\frac{t}{\alpha} \quad\text{for every }t\in[w,\alpha]",
                  r"$G(v)>\frac{v}{\alpha}$"],
     conclusions=[r"$\limsup_{N\to\infty}\tau_N\le w$", r"$\liminf_{N\to\infty}\tau_N\ge v$"],
     statement_short="If $\\widehat G_N\\to G$ uniformly, $G<t/\\alpha$ on $[w,\\alpha]$ and $G(v)>v/\\alpha$, then asymptotically $v\\le\\tau_N\\le w$.",
     tags=["threshold_bracketing", "empirical_cdf", "bound"])
node(id="DP9", type="definition", name="True-null proportion and true-null empirical CDF",
     statement=span(r"Suppose that $|I_{0,N}|=\pi_0M_N$", r"\mathbf 1\{P_{i,N}\le t\}. $$",
                    after="We also need the corresponding lower bound"),
     confidence=0.8, definiendum=["$\\pi_0$", "$\\widehat F_{0,N}$", "true-null empirical CDF"],
     tags=["empirical_cdf"])
node(id="LP2", type="lemma", name="Threshold bracketing implies an FDP lower bound",
     statement=fact("F6"), confidence=1.0,
     assumptions=[r"In addition to the assumptions of Lemma~\ref{lem:threshold}",
                  r"$ \|\widehat F_{0,N}-F_0\|_\infty\longrightarrow0 $ for a continuous CDF $F_0$"],
     conclusions=[r"$$ \liminf_{N\to\infty}\operatorname{FDP}_N \ge \frac{\alpha\pi_0F_0(v)}{w}. $$"],
     statement_short="Under the bracketing of Lemma 2 and uniform convergence of the null empirical CDF, $\\liminf\\mathrm{FDP}_N\\ge\\alpha\\pi_0F_0(v)/w$.",
     tags=["false_discovery_rate", "bound"])

# ===================== Section 4 =====================
node(id="DP10", type="definition", name="Loading vector a_N",
     statement=span(r"Let $a_N\in\mathbb R^{100N}$", "on the third block."),
     confidence=0.8, definiendum="$a_N$", tags=["factor_model"])
node(id="DP11", type="definition", name="Residual variance matrix D_N",
     statement=span("Let $D_N$ be diagonal", "on the respective blocks."),
     confidence=0.8, definiendum="$D_N$", tags=["factor_model"])
node(id="ClP2", type="claim", name="Covariance of the factor model",
     statement=span("Then $ \\Sigma_N=a_Na_N^{\\mathsf T}+D_N.", r"+D_N. $", after=r"Let $D_N$ be diagonal"),
     confidence=0.7, assumptions=[], conclusions=[r"$ \Sigma_N=a_Na_N^{\mathsf T}+D_N. $"],
     tags=["factor_model", "covariance"])
node(id="PP2", type="proof", name="Diagonal of Sigma_N is one and Sigma_N is positive definite",
     statement=span("Since every diagonal entry of $D_N$", r"=1. $$"),
     confidence=0.7, proves="ClP3", proof_strategy=["direct", "algebraic_manipulation"],
     statement_short="$D_N\\succ0$ gives positive definiteness; loadings squared plus residual variances equal $1$.")
node(id="ClP3", type="claim", name="Sigma_N is a correlation matrix",
     statement=span(r"Thus every diagonal entry of $\Sigma_N$ is one", "is a correlation matrix."),
     confidence=0.8, assumptions=[], conclusions=[r"$\Sigma_N$ is a correlation matrix"],
     tags=["factor_model", "covariance"])
node(id="ClP4", type="claim", name="Mean vector of the factor model",
     statement=span("The mean vector is zero on the first block", "all nonnull means are positive."),
     confidence=0.7, assumptions=[], conclusions=["all nonnull means are positive"],
     tags=["factor_model"])
node(id="ClP5", type="claim", name="Null p-values are marginally uniform",
     statement=span("Every true-null coordinate is marginally", "uniform on $[0,1]$ marginally."),
     confidence=0.7, assumptions=["Every true-null coordinate is marginally $\\mathcal{N}(0,1)$"],
     conclusions=["its two-sided $p$-value is valid and uniform on $[0,1]$ marginally"],
     tags=["p_value"])
node(id="DP12", type="definition", name="p-value threshold map u(c)",
     statement=span(r"For $c\ge0$, define", r"u(c)=2\overline\Phi(c). $"),
     confidence=0.85, definiendum="$u(c)$", tags=["p_value"])
node(id="ClP6", type="claim", name="Properties of u",
     statement=span("Thus $u$ is continuous and strictly decreasing", r"exactly when $|X_i|\ge c$."),
     confidence=0.75, assumptions=[],
     conclusions=["$u$ is continuous and strictly decreasing from $1$ to $0$",
                  r"$P_i\le u(c)$ exactly when $|X_i|\ge c$"],
     tags=["monotonicity"])
node(id="DP13", type="definition", name="Two-sided Gaussian tail function Q",
     statement=span(r"For $a\ge0$ and $s>0$, define", r"\end{equation}", after="Thus $u$ is continuous"),
     confidence=0.85, definiendum="$Q(c;a,s)$", tags=["gaussian_tail"])
node(id="ClP7", type="claim", name="Q gives the two-sided tail of a normal",
     statement=span(r"If $Y\sim \mathcal{N}(m,s^2)$, then", r"=Q(c;|m|,s). $"),
     confidence=0.75, assumptions=[r"$Y\sim \mathcal{N}(m,s^2)$"],
     conclusions=[r"$ \mathbb P(|Y|\ge c)=Q(c;|m|,s). $"], tags=["gaussian_tail"])
node(id="DP14", type="definition", name="Conditional block means and standard deviations",
     statement=span("Conditional on $Z=z$, the means and standard deviations", r"\end{align*}"),
     confidence=0.75, definiendum=["$M_0(z)$", "$M_1(z)$", "$M_2(z)$", "$s_0$", "$s_1$", "$s_2$"],
     statement_short="Given $Z=z$, block $g$ has mean $M_g(z)$ (affine in $z$) and standard deviation $s_g$.",
     tags=["factor_model", "conditioning"])
node(id="DP15", type="definition", name="Conditional block p-value CDF",
     statement=span("Let $F_{g,z}$ be the conditional", "in block $g$."),
     confidence=0.85, definiendum="$F_{g,z}$", tags=["conditioning", "p_value"])
node(id="ClP8", type="claim", name="Conditional block p-value CDF via Q",
     statement=span(r"Equation \eqref{eq:Q-def} gives", r"F_{g,z}(u(c))=Q(c;|M_g(z)|,s_g). $$"),
     confidence=0.75, assumptions=[], conclusions=[r"$$ F_{g,z}(u(c))=Q(c;|M_g(z)|,s_g). $$"],
     tags=["conditioning"])
node(id="DP16", type="definition", name="Conditional limiting p-value CDF G_z",
     statement=span("Because the three block proportions", r"\end{equation}"),
     confidence=0.75, definiendum="$G_z$",
     statement_short="$G_z$ is the $0.96/0.01/0.03$ mixture of the three conditional block $p$-value CDFs.",
     tags=["conditioning", "mixture"])
node(id="DP17", type="definition", name="Limiting BH feasibility function h_z",
     statement=span(r"At $\alpha=0.01$, define", r"\end{equation}"),
     confidence=0.85, definiendum="$h_z(c)$", tags=["threshold_bracketing"])
node(id="RP2", type="remark", name="h_z >= 0 is limiting BH feasibility",
     statement=span(r"Thus $h_z(c)\ge0$ is precisely", r"threshold $u(c)$."),
     confidence=0.75, tags=["threshold_bracketing"])
node(id="ClP9", type="claim", name="Almost-sure uniform convergence of the empirical CDFs",
     statement=span("Conditional on $Z=z$, the $p$-values are independent", "strictly positive variances."),
     confidence=0.7,
     assumptions=["Conditional on $Z=z$, the $p$-values are independent and identically distributed within each block"],
     conclusions=[r"these two convergences hold jointly with unconditional probability one, with $z$ replaced by the realized value $Z$",
                  "All the limiting CDFs are continuous"],
     statement_short="By Glivenko--Cantelli within blocks and Fubini, $\\widehat G_N\\to G_Z$ and $\\widehat F_{0,N}\\to F_{0,Z}$ uniformly, almost surely.",
     tags=["glivenko_cantelli", "empirical_cdf", "conditioning"])
node(id="ClP10", type="claim", name="Q is strictly decreasing in c",
     statement=span(r"For $c,a\ge0$ and $s>0$,", r"strictly decreasing in $c$."),
     confidence=0.75, assumptions=[r"$c,a\ge0$", r"$s>0$"],
     conclusions=["$Q$ is strictly decreasing in $c$"], tags=["monotonicity", "gaussian_tail"])
node(id="ClP11", type="claim", name="Q is nondecreasing in the absolute mean",
     statement=span("Also, $$", r"\right\}\ge0. $$", after="strictly decreasing in $c$."),
     confidence=0.75, assumptions=[],
     conclusions=[r"\frac{\partial}{\partial a}Q(c;a,s) =\frac1s\left\{ \phi\left(\frac{c-a}{s}\right) -\phi\left(\frac{c+a}{s}\right) \right\}\ge0"],
     tags=["monotonicity", "gaussian_tail"])
node(id="PP3", type="proof", name="Sign of the derivative of Q in a",
     statement=span(r"Indeed, $|c-a|\le c+a$", r"nondecreasing in $|m|$."),
     confidence=0.75, proves="ClP11", proof_strategy=["direct"],
     statement_short="Since $|c-a|\\le c+a$ and $\\phi$ decreases in $|x|$, the difference of densities is nonnegative.")

# ===================== Section 5 =====================
node(id="DP18", type="definition", name="Critical value c_alpha",
     statement=span("Let $ c_\\alpha=", r"(1-\alpha/2). $"),
     confidence=0.85, definiendum="$c_\\alpha$", tags=["p_value"])
node(id="DP19", type="definition", name="z-bins B_k",
     statement=span(r"Partition $[-5,5]$ into", r"-500\le k\le499. $$"),
     confidence=0.85, definiendum="$B_k$", tags=["discretization"])
node(id="DP20", type="definition", name="Exact extrema of the absolute conditional means",
     statement=span(r"For $g\in\{0,1,2\}$, define the exact extrema", r"\max_{z\in B_k}|M_g(z)|. $$"),
     confidence=0.85, definiendum=["$m_{g,k}^-$", "$m_{g,k}^+$"], tags=["discretization"])
node(id="RP3", type="remark", name="Extrema of affine means are computed exactly",
     statement=span("Because each $M_g$ is affine", "from the value zero."),
     confidence=0.7, tags=["discretization"])
node(id="DP21", type="definition", name="Rational c-grid",
     statement=span("Use the rational $c$-grid", r"2575\le j\le10000. $"),
     confidence=0.85, definiendum="$c_j$", tags=["discretization"])
node(id="ClP12", type="claim", name="The c-grid starts below c_alpha",
     statement=span("We provide below a numerical certificate that", "relevant $c$-domain."),
     confidence=0.75, assumptions=[], conclusions=[r"$u(c_{2575})>0.01$, equivalently $c_{2575}<c_\alpha$"],
     tags=["interval_arithmetic", "certificate"])
node(id="DP22", type="definition", name="Rectangle upper bounds U_{j,k}",
     statement=span(r"For $2575\le j<10000$, define", r"\end{align}"),
     confidence=0.85, definiendum="$U_{j,k}$", tags=["discretization", "bound"])
node(id="PP4", type="proof", name="Monotonicity bound on each rectangle",
     statement=span(r"If $z\in B_k$ and $c\in[c_j,c_{j+1}]$", r"-100u(c)\le-100u(c_{j+1})$."),
     confidence=0.75, proves="ClP13", proof_strategy=["direct"],
     statement_short="Monotonicity of $Q$ in $c$ and in the absolute mean, plus the decrease of $u$, bounds each term.")
node(id="ClP13", type="claim", name="h_z is bounded by U_{j,k} on each rectangle",
     statement=span(r"Therefore \begin{equation}", r"\end{equation}", after=r"If $z\in B_k$ and $c\in[c_j"),
     confidence=0.8, assumptions=[], conclusions=[r"h_z(c)\le U_{j,k} \quad\text{on }B_k\times[c_j,c_{j+1}]."],
     tags=["bound"])
node(id="DP23", type="definition", name="Lower bracket a_k",
     statement=span("Let $j_k$ be the first grid index", r"a_k=c_{j_k}. $"),
     confidence=0.85, definiendum=["$j_k$", "$a_k$"], tags=["threshold_bracketing"])
node(id="ClP14", type="claim", name="Certified u(a_k) < alpha",
     statement=span(r"Our numerical certificate verifies $u(a_k)<\alpha$.", r"In particular, $j_k>2575$."),
     confidence=0.75, assumptions=[], conclusions=[r"$u(a_k)<\alpha$", r"$j_k>2575$"],
     tags=["interval_arithmetic", "certificate"])
node(id="ClP15", type="claim", name="Certified infeasible prefix",
     statement=span("Every preceding rectangle has", r"\end{equation}"),
     confidence=0.8, assumptions=[r"Every preceding rectangle has $U_{j,k}<0$"],
     conclusions=[r"h_z(c)<0 \quad\text{for every }z\in B_k \text{ and every }c\in[c_\alpha,a_k]."],
     tags=["threshold_bracketing", "bound"])
node(id="PP5", type="proof", name="Endpoint a_k is included",
     statement=span("The endpoint $a_k$ is included", "strictly certified rectangle."),
     confidence=0.7, proves="ClP15", proof_strategy=["direct"],
     statement_short="$a_k$ is the right endpoint of the last certified rectangle, so the closed interval is covered.")
node(id="DP24", type="definition", name="Pointwise lower bounds L_{j,k}",
     statement=span(r"For $j\ge j_k$, define the pointwise lower bound", r"\end{align}"),
     confidence=0.85, definiendum="$L_{j,k}$", tags=["discretization", "bound"])
node(id="DP25", type="definition", name="Upper bracket b_k",
     statement=span(r"Let $\ell_k\ge j_k$ be the first index", r"b_k=c_{\ell_k}. $"),
     confidence=0.85, definiendum=["$\\ell_k$", "$b_k$"], tags=["threshold_bracketing"])
node(id="ClP16", type="claim", name="Certified feasible point b_k",
     statement=span(r"For every $z\in B_k$, monotonicity in the absolute mean", r"\end{equation}"),
     confidence=0.8, assumptions=[r"every $z\in B_k$"],
     conclusions=[r"h_z(b_k)\ge L_{\ell_k,k}>0."], tags=["threshold_bracketing", "bound"])
node(id="ClP17", type="claim", name="u(b_k) <= u(a_k) < alpha",
     statement=span(r"Because $b_k\ge a_k$", r"u(a_k)<\alpha$."),
     confidence=0.75, assumptions=[r"$b_k\ge a_k$"], conclusions=[r"$u(b_k)\le u(a_k)<\alpha$"],
     tags=["monotonicity"])
pp6s = "Fix an outcome in the probability-one event"
node(id="PP6", type="proof", name="Conditional FDP lower bound on a z-bin",
     statement=span(pp6s, r"\ge Q(b_k;m_{0,k}^-,s_0). $$"),
     confidence=0.75, proves="ClP18", proof_strategy=["direct"],
     statement_short="Apply Lemma 2 with $v=u(b_k)$, $w=u(a_k)$, $G=G_z$, then Lemma 3 with $\\pi_0=0.96$, and bound $F_{0,z}(u(b_k))$ by monotonicity of $Q$.")
node(id="ClP18", type="claim", name="Pathwise liminf FDP >= d_k on a z-bin",
     statement=span("Consequently, on this probability-one event", r"\end{equation}"),
     confidence=0.8, assumptions=[r"on this probability-one event, whenever $Z\in B_k$"],
     conclusions=[r"\liminf_{N\to\infty}\operatorname{FDP}_N\ge d_k"],
     statement_short="Almost surely, on $\\{Z\\in B_k\\}$, $\\liminf_N\\mathrm{FDP}_N\\ge d_k=0.0096\\,Q(b_k;m_{0,k}^-,s_0)/u(a_k)$.",
     tags=["false_discovery_rate", "bound"])

# ===================== Section 6 =====================
node(id="RP4", type="remark", name="Rigor of the outward-rounded Arb certificate",
     statement=span("Every rational input to the certificate", "not floating-point heuristics."),
     confidence=0.75,
     statement_short="All inputs are exact rationals and all transcendental values Arb balls, so each certified sign test is a rigorous interval statement.",
     tags=["interval_arithmetic", "certificate"])
node(id="ClP19", type="claim", name="Certified lower bound on the bin sum",
     statement=span("The certificate computes the right side of", r"\end{center}", after="not floating-point heuristics."),
     confidence=0.75, assumptions=[],
     conclusions=["The following are certified strict lower bounds"],
     statement_short="Interval arithmetic certifies $\\sum_k d_k\\,\\mathbb P(Z\\in B_k)>0.010416829$, tabulated over ten unit $z$-intervals.",
     tags=["interval_arithmetic", "certificate", "bound"])
pp7s = r"Since $0\le\operatorname{FDP}_N\le1$, Fatou's lemma applies."
node(id="PP7", type="proof", name="Completion of the proof of the main theorem",
     statement=span(pp7s, r"This proves Theorem~\ref{thm:main}."),
     confidence=0.85, proves="TP2", proof_strategy=["direct"],
     statement_short="Fatou's lemma and the bin-wise bounds $d_k$ give $\\liminf\\mathrm{FDR}_N\\ge\\sum_k d_k\\mathbb P(Z\\in B_k)>0.0104$.")

# ===================== Section 7 =====================
ap2s = "Let $K=1000$ and define the equiprobable"
node(id="AP2", type="algorithm", name="Stratified Monte Carlo estimate of the FDR",
     statement=span(ap2s, r"\sum_{k=1}^K D_{b,k,N}. $"),
     confidence=0.75, statement_short="Stratify $Z$ into $K=1000$ equiprobable strata, draw one $Z$ per stratum, simulate the model, run BH and average the FDPs.",
     tags=["monte_carlo", "stratified_sampling"])
steps("AP2", [
    ("Equiprobable strata", "initialize", span(ap2s, "probabilities zero and one."), None),
    ("Draw one factor per stratum", "compute", span("In macro-replication $b$", "one draw from each stratum.", after=ap2s), None),
    ("Simulate and apply BH", "call", span(r"Conditional on each $Z_{b,k}$", r"D_{b,k,N}=\operatorname{FDP}_{b,k,N}$.", after=ap2s),
     "Generate the $100N$ coordinates given $Z_{b,k}$, compute two-sided $p$-values, run BH and record the FDP."),
    ("Average over strata", "return", span("The macro-replication estimate is", r"\sum_{k=1}^K D_{b,k,N}. $", after=ap2s), None),
], "ASP", "algorithm_step", 4, conf=0.75)
node(id="ClP20", type="claim", name="Stratified estimator is unbiased for the FDR",
     statement=span("Because every stratum has probability $1/K$", "but not the estimand."),
     confidence=0.75, assumptions=[r"every stratum has probability $1/K$ and $Z_{b,k}$ has the conditional law of $Z$ given $Z\in I_k$"],
     conclusions=[r"$$ \mathbb E[Y_{b,N}] =\frac1K\sum_{k=1}^K\mathbb E[\operatorname{FDP}_N\mid Z\in I_k] =\mathbb E[\operatorname{FDP}_N] =\operatorname{FDR}_N. $$"],
     tags=["monte_carlo", "stratified_sampling"])
node(id="DP26", type="definition", name="Monte Carlo FDR estimate and standard error",
     statement=span("We used $B=100$ independent", "standard deviation of the $Y_{b,N}$."),
     confidence=0.8, definiendum=["$\\widehat{\\operatorname{FDR}}_N$", "$\\widehat{\\operatorname{MCSE}}$", "$s_Y$"],
     tags=["monte_carlo"])
node(id="DP27", type="definition", name="One-sided Monte Carlo p-value p_+",
     statement=span("Here $p_+$ denotes", r"$\operatorname{FDR}_N\le0.01$."),
     confidence=0.85, definiendum="$p_+$", tags=["monte_carlo"])
node(id="ClP21", type="claim", name="Simulated FDR exceeds alpha at N=200",
     statement=span("At $N=200$, the excess is", "control established asymptotically."),
     confidence=0.75, rigor="numerical", assumptions=["At $N=200$"],
     conclusions=[r"the excess is $\widehat{\operatorname{FDR}}_{200}-\alpha=0.0003589$"],
     statement_short="At $N=200$ the stratified estimate exceeds $\\alpha$ by $3.5$ Monte Carlo standard errors.",
     tags=["monte_carlo", "false_discovery_rate"])
node(id="RP5", type="remark", name="Inconclusive simulations at N=50 and N=100",
     statement=span("At $N=50$ and $N=100$, the intervals", "at those dimensions."),
     confidence=0.75, tags=["monte_carlo"])

# ===================== Section 8 =====================
node(id="OpenP1", type="open_problem", name="Universal bound on BH FDR inflation",
     statement=span("This raises the question of whether a universal bound", "above its nominal level."),
     confidence=0.8, tags=["false_discovery_rate"])
node(id="OpenP2", type="open_problem", name="BH FDR control for small numbers of tests",
     statement=span("It is therefore important to determine whether", "on the number of tests."),
     confidence=0.8, tags=["false_discovery_rate"])

# ===================== Appendix A =====================
node(id="PP8", type="proof", name="Proof of Lemma 2", statement=fact("F19"), confidence=1.0,
     proves="LP1", proof_strategy=["direct"],
     statement_short="Uniform convergence plus compactness: a strict negative margin on $[w,\\alpha]$ rules out feasible grid points, and a positive margin near $v$ gives feasible grid points $s_N\\to v$.")
p8 = r"Set $H(t)=G(t)-t/\alpha$."
psp = steps("PP8", [
    ("Upper bracket", "bound_estimate", span(p8, r"which proves $\limsup_N\tau_N\le w$."),
     "Show $\\limsup\\tau_N\\le w$.", [
        ("Negative margin on [w, alpha]", "introduce_variable", span(p8, r"\text{for all }t\in[w,\alpha]. $"),
         "Set $H=G-t/\\alpha$; compactness gives $H\\le-2\\varepsilon$ on $[w,\\alpha]$."),
        ("Transfer to the empirical CDF", "bound_estimate",
         span(r"For all sufficiently large $N$, uniform convergence gives $\|\widehat G_N-G\|_\infty<\varepsilon$.",
              r"for every $t\in[w,\alpha]$.", after=p8),
         "Uniform convergence gives $\\widehat G_N-t/\\alpha\\le-\\varepsilon$ on $[w,\\alpha]$."),
        ("No feasible grid point", "conclude", span("No BH grid point in that interval", r"\le w$.", after=p8),
         "Hence $\\limsup\\tau_N\\le w$."),
    ]),
    ("Lower bracket", "bound_estimate", span("For the lower bound,", r"$\liminf_N\tau_N\ge v$.", after=p8),
     "Show $\\liminf\\tau_N\\ge v$.", [
        ("Positive margin near v", "bound_estimate", span("For the lower bound,", r"for all $t\in J$.", after=p8),
         "Continuity gives $H\\ge2\\delta$ on an open interval $J\\ni v$."),
        ("Grid points approaching v", "introduce_variable", span(r"The mesh of $\mathcal T_N$", r"with $s_N\to v$.", after=p8),
         "Choose grid points $s_N\\in J$ with $s_N\\to v$."),
        ("s_N is eventually feasible", "bound_estimate",
         span(r"For all sufficiently large $N$, uniform convergence gives $$", r"\ge\delta>0. $$", after=p8),
         "Uniform convergence makes $\\widehat G_N(s_N)-s_N/\\alpha\\ge\\delta$."),
        ("Take lower limits", "conclude", span(r"Thus $s_N$ is feasible", r"$\liminf_N\tau_N\ge v$.", after=p8),
         "$\\tau_N\\ge s_N$, so $\\liminf\\tau_N\\ge v$."),
    ]),
], "PSP", "proof_step", 1)
node(id="PP9", type="proof", name="Proof of Lemma 3", statement=fact("F20"), confidence=1.0,
     proves="LP2", proof_strategy=["direct"],
     statement_short="Write $\\mathrm{FDP}_N=\\alpha\\pi_0\\widehat F_{0,N}(\\tau_N)/\\tau_N$ and bound numerator and denominator using the bracket of Lemma 2.")
p9 = r"Lemma~\ref{lem:threshold} gives $\liminf_N\tau_N\ge v>0$"
psp = steps("PP9", [
    ("Threshold eventually positive", "apply_lemma", span(p9, r"eventually $\tau_N>0$."), "Lemma 2 gives $\\tau_N>0$ eventually."),
    ("FDP as a threshold ratio", "algebraic_manipulation", span("By the definition of the BH threshold", r"\end{equation}", after=p9),
     "Express $R_N$ and $V_N$ through $\\tau_N$ to get $\\mathrm{FDP}_N=\\alpha\\pi_0\\widehat F_{0,N}(\\tau_N)/\\tau_N$."),
    ("Lower limit of the null empirical CDF", "bound_estimate",
     span(r"For every $\varepsilon\in(0,v)$", r"\ge F_0(v). $", after=p9),
     "Monotonicity, uniform convergence and continuity give $\\liminf\\widehat F_{0,N}(\\tau_N)\\ge F_0(v)$."),
    ("Substitute and let epsilon vanish", "conclude", span(r"For any $\varepsilon>0$, these two bounds", "proves the result.", after=p9),
     "Combine with $\\tau_N\\le w+\\varepsilon$ in the identity and let $\\varepsilon\\downarrow0$."),
], "PSP", "proof_step", psp)

# steps of PP6 and PP7
psp = steps("PP6", [
    ("Fix an outcome and choose v, w, G", "introduce_variable", span(pp6s, r"G=G_z. $$"),
     "On the probability-one event with $Z\\in B_k$, set $v=u(b_k)$, $w=u(a_k)$, $G=G_z$ in Lemma 2."),
    ("Verify the sign conditions", "substitute", span("As $u$ is decreasing", r"G_z(u(b_k))>100u(b_k)$.", after=pp6s),
     "The certified prefix and feasible point are exactly the two sign conditions of Lemma 2."),
    ("Apply Lemma 3", "apply_lemma", span(r"Lemma~\ref{lem:fdp}, with $\pi_0=0.96$, yields", r"{u(a_k)}. $$", after=pp6s),
     "Lemma 3 with $\\pi_0=0.96$ bounds $\\liminf\\mathrm{FDP}_N$."),
    ("Bound the null CDF at u(b_k)", "bound_estimate", span("Now $$", r"\ge Q(b_k;m_{0,k}^-,s_0). $$", after=pp6s),
     "Monotonicity of $Q$ in the absolute mean bounds $F_{0,z}(u(b_k))$ below."),
], "PSP", "proof_step", psp)
psp = steps("PP7", [
    ("Fatou applies", "setup", span(pp7s, pp7s), "FDP is bounded, so Fatou's lemma applies."),
    ("Bins cover [-5,5]", "setup", span("The bins cover $[-5,5]$", "Gaussian probability zero.", after=pp7s),
     "Bin endpoints have probability zero."),
    ("Integrate the bin bounds", "conclude", span(r"Equation \eqref{eq:dk} and the", r"This proves Theorem~\ref{thm:main}.", after=pp7s),
     "Fatou and the bin bounds give $\\liminf\\mathrm{FDR}_N\\ge\\sum_k d_k\\mathbb P(Z\\in B_k)>0.0104$."),
], "PSP", "proof_step", psp)

# ===================== Appendix B =====================
ap3s = "The following Python program is the complete numerical certificate"
node(id="AP3", type="algorithm", name="Outward-rounded Arb certificate",
     statement=span(ap3s, r"\end{lstlisting}"), confidence=0.8,
     input=["It requires \\texttt{python-flint 0.8.0}."],
     statement_short="Python/Arb program: per $z$-bin, search the $c$-grid for $a_k$ and $b_k$ with ball-arithmetic sign tests, form $d_k\\,\\mathbb P(Z\\in B_k)$, and certify the sum exceeds $0.0104$.",
     tags=["interval_arithmetic", "certificate"])
cb = "def certify_bin(k: int) -> arb:"
mn = "def main() -> None:"
steps("AP3", [
    ("Exact model parameters and grids", "initialize", span("ctx.dps = 40", "J_STOP = 10000", after=ap3s),
     "Set precision and encode loadings, means, weights and grid bounds as exact rationals."),
    ("Gaussian tail helpers", "compute", span("def normal_upper_tail(x: arb) -> arb:", "return 2 * normal_upper_tail(c)", after=ap3s),
     "Ball-arithmetic $\\overline\\Phi$, $\\Phi$, $Q$ and $u$."),
    ("Range of an absolute affine mean", "compute", span("def abs_range_of_affine(", "return minimum, maximum", after=ap3s),
     "Compute $m^-_{g,k}$ and $m^+_{g,k}$ from the endpoints and a sign change."),
    ("Certify one z-bin", "compute", span(cb, "return fdp_lower * gaussian_mass", after=ap3s),
     "Find $a_k$, $b_k$ and return $d_k\\,\\mathbb P(Z\\in B_k)$.", [
        ("Bin extrema", "compute", span("z_lo = arb(k) / Z_DEN", "m2_lo, m2_hi = abs_range_of_affine(MU2, R2, z_lo, z_hi)", after=cb), None),
        ("Check grid start", "test", span("c_start = arb(J_START) / C_DEN", "assert p_threshold(c_start) > ALPHA", after=cb),
         "Assert $u(c_{2575})>\\alpha$."),
        ("Search for a_k", "loop", span("j_lower = None", 'raise RuntimeError(f"No lower bracket in z-bin {k}")', after=cb),
         "First $j$ where $U_{j,k}<0$ is not certified."),
        ("Check u(a_k) < alpha", "test", span("c_lower = arb(j_lower) / C_DEN", "assert p_threshold(c_lower) < ALPHA", after=cb), None),
        ("Search for b_k", "loop", span("j_upper = None", 'raise RuntimeError(f"No feasible point in z-bin {k}")', after=cb),
         "First $j\\ge j_k$ where $L_{j,k}>0$ is certified."),
        ("Bin contribution", "compute", span("c_upper = arb(j_upper) / C_DEN", "return fdp_lower * gaussian_mass", after=cb),
         "$d_k$ times the Gaussian mass of $B_k$."),
    ]),
    ("Sum and certify", "compute", span(mn, '> alpha = 0.01" )', after=ap3s),
     "Sum bin contributions and assert the total exceeds $0.0104168$.", [
        ("Accumulate contributions", "loop", span("total = arb(0)", 'print(f"certified total over [-5,5]: {total}")', after=mn), None),
        ("Final assertions", "test", span("assert total > arb(", '> alpha = 0.01" )', after=mn),
         "Assert the certified total exceeds $0.0104168\\ldots>\\alpha$."),
    ]),
], "ASP", "algorithm_step", 8, conf=0.7)


# ===================== numbered equations =====================
EQ = [("F1", "Null block X^(0)"), ("F22", "First signal block X^(1)"), ("F23", "Second signal block X^(2)"),
      ("F5", "No feasible threshold on [w, alpha]"), ("F7", "Two-sided tail function Q"),
      ("F9", "Conditional limiting CDF G_z"), ("F10", "Feasibility function h_z"),
      ("F11", "Rectangle upper bound U_{j,k}"), ("F12", "h_z <= U_{j,k} on a rectangle"),
      ("F13", "Certified negative prefix"), ("F14", "Pointwise lower bound L_{j,k}"),
      ("F15", "Certified positive point at b_k"), ("F16", "liminf FDP >= d_k"),
      ("F17", "Certified Gaussian-weighted sum"), ("F21", "FDP threshold identity")]
for k, (fid, nm) in enumerate(EQ, 1):
    node(id=f"EP{k}", type="equation", name=nm, statement=fact(fid), confidence=1.0)

# ===================== edges =====================
E = edge
# Section 1
E("AP1", "TP1", conf=0.9, basis="named"); E("DP4", "TP1", conf=0.75, basis="term")
E("DP1", "DP2", conf=0.8, basis="term")
E("DP2", "AP1", conf=0.8, basis="term")
E("AP1", "DP3", conf=0.8, basis="term"); E("DP1", "DP3", conf=0.75, basis="term")
E("DP3", "DP4", conf=0.85, basis="term"); E("AP1", "DP4", conf=0.8, basis="term")
E("DP4", "CnjP1", conf=0.85, basis="term"); E("AP1", "CnjP1", conf=0.9, basis="named")
E("DP2", "CnjP1", conf=0.75, basis="term")
E("DP5", "DP6", conf=0.85, basis="term")
E("DP6", "TP2", conf=0.85, basis="named"); E("AP1", "TP2", conf=0.9, basis="named")
E("DP4", "TP2", conf=0.85, basis="term")
E("CnjP1", "TP2", "resolves", 0.95, "named")
E("AP3", "PP1", conf=0.9, basis="named")
E("PP7", "TP2", "proves", 0.9, "named")
E("PP7", "PP1", conf=0.75, basis="inferred")  # continuation of the pointer proof
# Section 2
E("DP3", "TP3", conf=0.8, basis="term"); E("DP4", "TP3", conf=0.8, basis="term")
E("AP1", "TP3", conf=0.85, basis="named")
E("TP3", "TP4", conf=0.85, basis="named", mention=True)
E("AP1", "TP5", conf=0.8, basis="named"); E("DP4", "TP5", conf=0.75, basis="term")
E("TP6", "RP1", conf=0.7, basis="inferred", mention=True)
E("DP2", "RP1", conf=0.75, basis="term")
# Section 3
E("DP7", "DP8", conf=0.85, basis="term"); E("AP1", "DP8", conf=0.75, basis="term")
E("DP8", "ClP1", conf=0.85, basis="term"); E("AP1", "ClP1", conf=0.8, basis="term")
E("DP7", "LP1", conf=0.85, basis="term"); E("DP8", "LP1", conf=0.85, basis="term")
E("DP9", "LP2", conf=0.85, basis="term"); E("DP4", "LP2", conf=0.8, basis="term")
E("DP3", "DP9", conf=0.7, basis="term")
E("PP8", "LP1", "proves", 0.95, "named")
E("DP8", "PP8", conf=0.8, basis="term")
E("PP9", "LP2", "proves", 0.95, "named")
E("ClP1", "PP9", conf=0.8, basis="inferred")
E("DP9", "PP9", conf=0.8, basis="term"); E("DP3", "PP9", conf=0.7, basis="term")
# Section 4
E("DP10", "ClP2", conf=0.85, basis="term"); E("DP11", "ClP2", conf=0.85, basis="term")
E("DP6", "ClP2", conf=0.75, basis="inferred")
E("ClP2", "PP2", conf=0.8, basis="term"); E("DP11", "PP2", conf=0.8, basis="term")
E("ClP2", "ClP3", conf=0.8, basis="term")
E("PP2", "ClP3", "proves", 0.75, "inferred")
E("DP6", "ClP4", conf=0.8, basis="term")
E("DP6", "ClP5", conf=0.8, basis="term"); E("DP2", "ClP5", conf=0.75, basis="term")
E("DP2", "DP12", conf=0.75, basis="term")
E("DP12", "ClP6", conf=0.85, basis="term"); E("DP2", "ClP6", conf=0.75, basis="term")
E("DP13", "ClP7", conf=0.85, basis="term")
E("DP5", "DP14", conf=0.8, basis="term"); E("DP6", "DP14", conf=0.8, basis="term")
E("DP6", "DP15", conf=0.7, basis="term")
E("DP15", "ClP8", conf=0.85, basis="term"); E("DP14", "ClP8", conf=0.85, basis="term")
E("DP12", "ClP8", conf=0.8, basis="term"); E("ClP7", "ClP8", conf=0.8, basis="inferred")
E("DP13", "DP16", conf=0.85, basis="term"); E("DP14", "DP16", conf=0.85, basis="term")
E("DP12", "DP16", conf=0.8, basis="term"); E("ClP8", "DP16", conf=0.7, basis="inferred")
E("DP16", "DP17", conf=0.85, basis="term"); E("DP12", "DP17", conf=0.8, basis="term")
E("DP17", "RP2", conf=0.85, basis="term"); E("DP8", "RP2", conf=0.7, basis="term")
E("DP7", "ClP9", conf=0.8, basis="term"); E("DP16", "ClP9", conf=0.8, basis="term")
E("DP9", "ClP9", conf=0.8, basis="term"); E("DP15", "ClP9", conf=0.75, basis="term")
E("DP5", "ClP9", conf=0.75, basis="term")
E("DP13", "ClP10", conf=0.85, basis="term"); E("DP13", "ClP11", conf=0.85, basis="term")
E("PP3", "ClP11", "proves", 0.75, "inferred")
# Section 5
E("DP2", "DP18", conf=0.7, basis="term")
E("DP19", "DP20", conf=0.85, basis="term"); E("DP14", "DP20", conf=0.85, basis="term")
E("DP20", "RP3", conf=0.8, basis="term"); E("DP14", "RP3", conf=0.8, basis="term")
E("DP21", "ClP12", conf=0.85, basis="term"); E("DP12", "ClP12", conf=0.8, basis="term")
E("DP18", "ClP12", conf=0.8, basis="term"); E("AP3", "ClP12", conf=0.85, basis="named")
for s in ("DP13", "DP20", "DP14", "DP12", "DP21"):
    E(s, "DP22", conf=0.8, basis="term")
E("ClP10", "PP4", conf=0.9, basis="named"); E("ClP11", "PP4", conf=0.9, basis="named")
E("ClP6", "PP4", conf=0.85, basis="named")
E("DP20", "PP4", conf=0.8, basis="term"); E("DP19", "PP4", conf=0.8, basis="term")
E("PP4", "ClP13", "proves", 0.75, "inferred")
for s in ("DP17", "DP22", "DP19", "DP21"):
    E(s, "ClP13", conf=0.8, basis="term")
E("DP22", "DP23", conf=0.85, basis="term"); E("DP21", "DP23", conf=0.8, basis="term")
E("DP23", "ClP14", conf=0.85, basis="term"); E("DP12", "ClP14", conf=0.75, basis="term")
E("AP3", "ClP14", conf=0.85, basis="named")
E("ClP13", "ClP15", conf=0.8, basis="inferred"); E("ClP12", "ClP15", conf=0.75, basis="inferred")
E("ClP14", "ClP15", conf=0.7, basis="inferred")
for s in ("DP23", "DP17", "DP18", "DP19", "DP22"):
    E(s, "ClP15", conf=0.8, basis="term")
E("PP5", "ClP15", "proves", 0.7, "inferred"); E("DP23", "PP5", conf=0.8, basis="term")
for s in ("DP13", "DP20", "DP12", "DP21", "DP23"):
    E(s, "DP24", conf=0.8, basis="term")
E("DP24", "DP25", conf=0.85, basis="term"); E("DP23", "DP25", conf=0.8, basis="term")
E("ClP11", "ClP16", conf=0.85, basis="named")
for s in ("DP25", "DP24", "DP17", "DP19"):
    E(s, "ClP16", conf=0.8, basis="term")
E("DP25", "ClP17", conf=0.85, basis="term"); E("DP23", "ClP17", conf=0.8, basis="term")
E("ClP6", "ClP17", conf=0.75, basis="inferred"); E("ClP14", "ClP17", conf=0.8, basis="inferred")
E("ClP9", "PP6", conf=0.9, basis="named"); E("ClP17", "PP6", conf=0.8, basis="inferred")
E("ClP8", "PP6", conf=0.8, basis="inferred"); E("ClP11", "PP6", conf=0.8, basis="inferred")
E("ClP6", "PP6", conf=0.8, basis="named")
for s in ("DP12", "DP16", "DP20", "DP23", "DP25", "DP19", "DP15"):
    E(s, "PP6", conf=0.8, basis="term")
E("PP6", "ClP18", "proves", 0.8, "inferred")
for s in ("DP19", "DP20", "DP23", "DP25", "DP12", "DP4", "DP14"):
    E(s, "ClP18", conf=0.8, basis="term")
E("ClP9", "ClP18", conf=0.85, basis="named")
E("DP2", "DP3", conf=0.8, basis="term"); E("DP2", "DP13", conf=0.75, basis="term")
E("DP7", "PP8", conf=0.85, basis="term"); E("DP8", "PP9", conf=0.85, basis="term")
E("DP12", "PP4", conf=0.8, basis="term"); E("DP21", "PP4", conf=0.8, basis="term")
E("DP14", "PP6", conf=0.8, basis="term"); E("DP14", "DP24", conf=0.8, basis="term")
# step edges
E("PSP2", "PSP3", conf=0.8); E("PSP3", "PSP4", conf=0.8)
E("PSP6", "PSP8", conf=0.8); E("PSP7", "PSP8", conf=0.8); E("PSP8", "PSP9", conf=0.8)
E("PSP10", "PSP12", conf=0.7); E("PSP12", "PSP13", conf=0.75)
E("PSP14", "PSP15", conf=0.8); E("PSP14", "PSP16", conf=0.8); E("PSP15", "PSP16", conf=0.8)
E("PSP14", "PSP17", conf=0.75)
E("PSP18", "PSP20", conf=0.8); E("PSP19", "PSP20", conf=0.8)
E("ASP1", "ASP2", conf=0.8); E("ASP2", "ASP3", conf=0.8)
E("ASP4", "ASP5", conf=0.8); E("ASP5", "ASP6", conf=0.8); E("ASP6", "ASP7", conf=0.8)
# Section 6
E("AP3", "RP4", conf=0.7, basis="named")
for s in ("DP22", "DP24", "DP21", "DP23"):
    E(s, "RP4", conf=0.75, basis="term")
E("AP3", "ClP19", conf=0.9, basis="named"); E("ClP18", "ClP19", conf=0.8, basis="term")
E("DP19", "ClP19", conf=0.75, basis="term"); E("RP4", "ClP19", conf=0.7, basis="inferred")
E("ClP19", "PP7", conf=0.85, basis="inferred")
E("DP4", "PP7", conf=0.8, basis="term"); E("DP19", "PP7", conf=0.8, basis="term")
# Section 7
E("AP1", "AP2", conf=0.9, basis="named"); E("DP4", "AP2", conf=0.8, basis="term")
E("DP5", "AP2", conf=0.75, basis="term")
E("AP2", "ClP20", conf=0.85, basis="term"); E("DP4", "ClP20", conf=0.8, basis="term")
E("AP2", "DP26", conf=0.85, basis="term")
E("DP4", "DP27", conf=0.8, basis="term")
E("DP26", "ClP21", conf=0.8, basis="term"); E("DP27", "ClP21", conf=0.8, basis="term")
E("AP2", "ClP21", conf=0.8, basis="inferred"); E("ClP20", "ClP21", conf=0.7, basis="inferred")
E("TP2", "ClP21", conf=0.75, basis="inferred", mention=True)
E("DP26", "RP5", conf=0.7, basis="term")
# Section 8
E("DP4", "OpenP1", conf=0.8, basis="term")
E("TP2", "OpenP1", conf=0.7, basis="inferred", mention=True)
E("AP1", "OpenP2", conf=0.85, basis="named"); E("DP4", "OpenP2", conf=0.8, basis="term")
# Appendix B certificate
for s in ("DP6", "DP13", "DP12", "DP20", "DP22", "DP24", "DP23", "DP25", "DP19", "DP21"):
    E(s, "AP3", conf=0.75, basis="term")
E("ClP18", "AP3", conf=0.75, basis="term")

# section of each node: the innermost paper heading (facts["sections"], inside=None) before its span
SECS = sorted([x for x in facts["sections"] if x["inside"] is None], key=lambda x: x["start"])
for n in nodes:
    st = n["statement"]
    pos = find(" ".join(st.split()[:40]))[0]
    if n["id"].startswith("ASP") or n["id"].startswith("PSP"):
        pos = find(" ".join(st.split()[:40]), find(" ".join(next(m for m in nodes if m["id"] == n["parent_id"])["statement"].split()[:40]))[0])[0]
    sec = [x for x in SECS if x["start"] <= pos][-1]
    n["section"] = f'{sec["number"]} {sec["title"]}'

graph = {
    "metadata": {
        "title": "The Benjamini--Hochberg Procedure Can Fail to Control the FDR for Correlated Two-Sided Gaussian Tests",
        "arxiv_id": "2607.12208", "authors": ["Edgar Dobriban"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof", "computational"],
        "extraction_notes": [
            {"category": "type_uncertain", "nodes": ["CnjP1"],
             "note": "conjecture or open_problem: the source states a question, but the paper calls its positive answer 'the conjecture' and the main theorem says 'the conjecture is false'; kept as an external conjecture resolved by TP2."},
            {"category": "rule_conflict", "nodes": ["PP1", "PP7"],
             "note": "The \\begin{proof} of Theorem 1 is a two-sentence pointer; the real argument is spread over Sections 3-6 as prose definitions and claims. The closing Fatou paragraph is a second proof node (continuation of PP1); intermediate prose claims carry their own short proofs."},
            {"category": "unexpected_construct", "nodes": ["AP3", "ClP19"],
             "note": "The decisive numerical inequality rests on a Python/Arb program (Appendix B, lstlisting) and a table of certified bin sums; the program is an algorithm node with unmarked steps per code block, the table is inside claim ClP19."},
            {"category": "boundary_uncertain", "nodes": ["ClP9"],
             "note": "The Glivenko--Cantelli paragraph argues and concludes in one go; kept as one claim (it is used later as 'the probability-one event') rather than a remark."},
            {"category": "not_extracted", "nodes": [],
             "note": "Motivation and related-work prose of Sections 1-2 (innovation paragraphs), the AI-usage paragraph, figures and their captions, the Monte Carlo results table and the sentence that only c >= c_alpha is relevant get no nodes."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
if report["errors"]:
    for e in report["errors"]:
        print("ERR", e)
    sys.exit(1)
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
