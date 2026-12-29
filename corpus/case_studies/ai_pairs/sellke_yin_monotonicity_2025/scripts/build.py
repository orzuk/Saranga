"""Build the SARANGA v7 extraction of Sellke & Yin 2025 (arXiv 2512.10220).

Every node, type and span was chosen by reading the paper; this script only
slices those spans out of the prepared source of latex_facts.py, assembles
the graph and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/sellke_yin_monotonicity_2025"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/sellke_yin_monotonicity_2025.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_sellke_yin_monotonicity_2025")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = [s for s in facts["sections"] if s["inside"] is None]


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def raw(a, b, lo=0):
    """Raw (start, end) offsets of the span from `a` through the end of `b`, searching from `lo`."""
    if isinstance(lo, str):
        lo = _find(lo, 0).start()
    m = _find(a, lo)
    n = _find(b, m.start())
    return m.start(), n.end()


def _find(pat, lo):
    """First match of `pat` at or after `lo`, any run of whitespace in `pat` matching any whitespace."""
    rx = r"\s*".join(re.escape(tok) for tok in re.split(r"\s+", pat.strip()))
    m = re.compile(rx).search(SRC, lo)
    if not m:
        raise ValueError(f"anchor not found: {pat!r}")
    return m


def sp(a, b, lo=0):
    i, j = raw(a, b, lo)
    return ws(SRC[i:j])


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


def sec_at(pos):
    best = None
    for s in SECS:
        if s["start"] <= pos:
            best = s
    if best is None:
        return ""
    return f"{best['number']} {best['title']}" if best["number"] else best["title"]


nodes, edges = [], []
POS = {}


def node(pos=None, **kw):
    kw.setdefault("origin", "paper")
    if pos is None:
        # locate the statement in the source to set its section
        key = kw["statement"][:40]
        m = re.search(r"\s+".join(map(re.escape, key.split())), SRC)
        pos = m.start() if m else 0
    kw["section"] = sec_at(pos)
    POS[kw["id"]] = pos
    nodes.append(kw)
    return kw


def fnode(fid, **kw):
    kw["statement"] = fact(fid)
    return node(pos=F[fid]["start"], **kw)


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


def mention(s, t):           # a \ref that only mentions its target (Hard rule 7)
    edges.append({"source": s, "target": t, "type": "uses", "confidence": 0.95, "mention": True})


STD = "standard (uncited)"

# ============================ 1 Introduction ============================
node(id="TP5", type="theorem", name="Non-monotone learning curves for mis-specified models",
     statement=sp("Although it is intuitively natural to expect such behavior", "(see also \\cite{loog2023also})."),
     confidence=0.7, origin="external", origin_citation="Viering, Loog et al. 2019; Loog et al. 2023",
     assumptions=["mis-specified models, where the data generating distribution falls outside of the model class used for prediction"],
     conclusions=["simple examples of non-monotone learning curves"],
     statement_short="Viering and Loog exhibited simple mis-specified models whose learning curves are not monotone.",
     tags=["learning_curves", "counterexample", "misspecification"])
node(id="OpenP1", type="open_problem", name="Monotonicity of well-specified MLE learning curves (Viering-Loog question)",
     statement=sp("We focus in particular on the maximum likelihood estimator under well-specification", "obtained with more data.}\n}\n\\end{center}"),
     confidence=0.85, origin="external", origin_citation="Viering & Loog 2022",
     statement_short="Do maximum likelihood estimators for well-specified models have monotone learning curves?",
     tags=["learning_curves", "maximum_likelihood", "monotonicity"])
node(id="RP1", type="remark", name="Gaussian with known variance and unknown mean is trivially monotone",
     statement=sp("For IID samples from a Gaussian distribution with known unit variance", "monotonicity holds in any reasonable sense."),
     confidence=0.7, origin="external", origin_citation=STD,
     statement_short="For unit-variance Gaussians the sample mean has error $\\mathcal N(0,1/n)$, so monotonicity is immediate.",
     tags=["gaussian", "monotonicity"])
node(id="DP1", type="definition", name="One-dimensional centered Gaussian sample",
     statement=sp("Here we let $z_1,z_2,\\dots$ be IID", "unknown variance $v_\\ast>0$."),
     confidence=0.75, definiendum=["$z_i$", "$v_\\ast$"], tags=["gaussian"])
node(id="DP2", type="definition", name="MLE of the variance in one dimension",
     statement=sp("Then the maximum likelihood estimator for $v_*$ is", "z_i^2$."),
     confidence=0.75, definiendum="$\\hat v_n$", tags=["maximum_likelihood", "gaussian"])
node(id="DP3", type="definition", name="Forward and reverse KL risks (one-dimensional Gaussian)",
     statement=sp("We consider two risk measures for this approximation", "\\mathcal N(0,v_\\ast))\\bigr].\n\\]"),
     confidence=0.75, definiendum=["$\\mathcal E_n$", "$\\widetilde{\\mathcal E}_n$"],
     statement_short="$\\mathcal E_n$ and $\\widetilde{\\mathcal E}_n$: expected forward and reverse KL between $\\mathcal N(0,v_*)$ and $\\mathcal N(0,\\hat v_n)$.",
     tags=["kl_divergence", "learning_curves"])
node(id="OpenP2", type="open_problem", name="Monotonicity of Example II under well-specification (single Gaussian)",
     statement=sp("In Example II therein, \\cite{VieringLoog2019} demonstrated", "if the problem is well-specified?\n}\n}\n\\end{center}"),
     confidence=0.85, origin="external", origin_citation="Viering, Mey & Loog 2019",
     also_stated_at=[sp("A particularly simple and fundamental instantiation of this general question", "fitting a single Gaussian.")],
     statement_short="Is the forward-KL learning curve of the Gaussian variance MLE monotone when the model is well-specified?",
     tags=["learning_curves", "gaussian", "monotonicity"])
node(id="OpenP3", type="open_problem", name="Monotonicity for Gaussians with unknown mean and variance",
     statement=sp("\\cite{loog2019minimizers} similarly remarked", "both the mean and variance are unknown."),
     confidence=0.8, origin="external", origin_citation="Loog, Viering & Mey 2019",
     tags=["learning_curves", "gaussian", "monotonicity"])

# ============================ 1.1 Main Results ============================
node(id="DP4", type="definition", name="Parametric model and true distribution",
     statement=sp("Let $Z_1,Z_2,\\dots$ be IID from a distribution", "(with respect to a fixed base measure)."),
     confidence=0.8, definiendum=["$P_\\ast$", "$\\{P_\\theta:\\theta\\in\\Theta\\}$", "$p_\\theta$"],
     genus="parametric family", tags=["parametric_model"])
node(id="DP5", type="definition", name="Maximum likelihood estimator",
     statement=sp("Given data $Z_{1:n}:=(Z_1,\\dots,Z_n)$, the MLE is any maximizer", "\\log p_\\theta(Z_i).\n\\]"),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["MLE", "$\\widehat\\theta_n$", "$Z_{1:n}$"], genus="maximizer",
     differentia=["\\arg\\max_{\\theta\\in\\Theta}\\ \\sum_{i=1}^n \\log p_\\theta(Z_i)"],
     tags=["maximum_likelihood", "estimation"])
node(id="AssumP1", type="assumption", name="Almost-sure uniqueness of the MLE",
     statement=sp("We consider only settings where the MLE is almost surely unique", "as a function of $n$."),
     confidence=0.7, tags=["maximum_likelihood"])
node(id="DP6", type="definition", name="Kullback-Leibler divergence",
     statement=sp("To measure the estimation error between", "\\log\\frac{dP}{dQ}(X)\\right].\n\\]"),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum="$D_{\\mathrm{KL}}(P\\|Q)$", tags=["kl_divergence"])
node(id="DP7", type="definition", name="Forward and reverse KL learning curves",
     statement=sp("Namely we define the \\emph{forward} and \\emph{reverse} KL learning curves", "over the training sample $Z_{1:n}$."),
     confidence=0.9, definiendum=["$\\mathcal E_n$", "$\\widetilde{\\mathcal E}_n$"],
     statement_short="$\\mathcal E_n=\\mathbb E D_{KL}(P_*\\|P_{\\hat\\theta_n})$ and $\\widetilde{\\mathcal E}_n=\\mathbb E D_{KL}(P_{\\hat\\theta_n}\\|P_*)$ over the sample.",
     tags=["learning_curves", "kl_divergence"])
node(id="DP8", type="definition", name="Monotone learning curve",
     statement=sp("We say the learning curve is monotone for forward KL divergence", "similarly for $\\widetilde{\\mathcal E}_n$."),
     confidence=0.9, origin="external", origin_citation="Viering, Mey & Loog 2019; Loog, Viering & Mey 2019; Viering & Loog 2022",
     definiendum="monotone learning curve", differentia=["$\\mathcal E_{n+1}\\le \\mathcal E_n$ for\nall $n$ where the former is finite"],
     tags=["learning_curves", "monotonicity"])
node(id="RP2", type="remark", name="Forward KL equals excess expected log-loss",
     statement=sp("We note that in any parametric family with densities $p_\\theta$", "[-\\log p_{\\theta_\\ast}(Z)].\n\\]"),
     confidence=0.75, origin="external", origin_citation=STD,
     statement_short="Forward KL of the fitted model is its excess expected log-loss over the true model, up to a constant.",
     tags=["kl_divergence", "log_loss", "sequential_prediction"])
node(id="DP9", type="definition", name="Centered multivariate Gaussian model",
     statement=sp("In the centered multivariate Gaussian model, we observe", "covariance $\\Sigma_\\ast\\in \\mathbb S^d_{++}$."),
     confidence=0.8, definiendum="centered multivariate Gaussian model", tags=["gaussian", "covariance_estimation"])
node(id="DP10", type="definition", name="Covariance MLE (known mean)",
     statement=sp("Given these observations, the MLE for the covariance", "X_iX_i^\\top.\n\\]"),
     confidence=0.8, definiendum="$\\widehat\\Sigma_n$",
     also_stated_at=[sp("Assume $X_1,\\dots,X_n\\sim\\mathcal N(0,\\Sigma_\\ast)$ and the MLE is", "X_iX_i^\\top.\n\\]", "Explicit Reverse KL for Gaussians with Known Mean")],
     tags=["gaussian", "covariance_estimation", "maximum_likelihood"])
node(id="DP11", type="definition", name="Forward-KL learning curve of the centered Gaussian",
     statement=sp("The corresponding forward-KL learning curve is", "\\mathcal N(0,\\widehat\\Sigma_n)\\big)\\right].\n\\]"),
     confidence=0.85, definiendum="$\\mathcal E_{n,d}(\\Sigma_\\ast)$", tags=["learning_curves", "gaussian"])
fnode("F1", id="TP1", type="theorem", name="Forward-KL monotonicity for centered Gaussian covariance estimation",
      confidence=1.0, main=True,
      assumptions=["Fix $d\\ge 1$ and $\\Sigma_* \\in \\mathbb S^d_{++}$.", "$n>d+1$"],
      conclusions=["the forward KL risk is independent of $\\Sigma_*$ and given by",
                   "\\mathcal E_{n+1,d}(\\Sigma_\\ast) \\;<\\; \\mathcal E_{n,d}(\\Sigma_\\ast) \\;<\\;\\infty.",
                   "If $n\\le d+1$, then $\\mathcal E_{n,d}(\\Sigma_\\ast)=+\\infty$."],
      parts=[{"assumptions": ["$n>d+1$"], "conclusions": ["the forward KL risk is independent of $\\Sigma_*$ and given by", "\\mathcal E_{n+1,d}(\\Sigma_\\ast) \\;<\\; \\mathcal E_{n,d}(\\Sigma_\\ast) \\;<\\;\\infty."]},
             {"assumptions": ["$n\\le d+1$"], "conclusions": ["$\\mathcal E_{n,d}(\\Sigma_\\ast)=+\\infty$"]}],
      statement_short="For $n>d+1$ the expected forward KL of the covariance MLE is $\\frac12(f_d(n)-d)$, a digamma expression, and strictly decreases in $n$; it is infinite for $n\\le d+1$.",
      tags=["gaussian", "covariance_estimation", "learning_curves", "monotonicity", "closed_form"])
fnode("F2", id="EP1", type="equation", name="Closed form of the centered Gaussian forward-KL risk", confidence=1.0,
      tags=["closed_form", "digamma"])
node(id="DP12", type="definition", name="Full Gaussian model (unknown mean and covariance)",
     statement=sp("We also consider a full Gaussian model", "both $\\mu_\\ast$ and $\\Sigma_\\ast$ unknown."),
     confidence=0.8, definiendum="full Gaussian model", tags=["gaussian"])
node(id="DP13", type="definition", name="MLE of mean and covariance (full model)",
     statement=sp("The MLE is then given by:", "(X_i-\\bar X)^\\top.\n\\]", "We also consider a full Gaussian model"),
     confidence=0.8, definiendum=["$\\widehat\\mu_n$", "$\\bar X$", "full-model covariance MLE"],
     also_stated_at=[sp("Assume $X_1,\\dots,X_n\\sim\\mathcal N(\\mu_\\ast,\\Sigma_\\ast)$ and use the Gaussian MLEs", "(X_i-\\bar X)^\\top.\n\\]")],
     tags=["gaussian", "maximum_likelihood"])
node(id="DP14", type="definition", name="Forward-KL learning curve of the full Gaussian model",
     statement=sp("We write $\\mathcal E^{\\mathrm{full}}_{n,d}(\\mu_\\ast,\\Sigma_\\ast)$", "(see \\eqref{eq:full_risk_whitened})."),
     confidence=0.85, definiendum="$\\mathcal E^{\\mathrm{full}}_{n,d}(\\mu_\\ast,\\Sigma_\\ast)$", tags=["learning_curves", "gaussian"])
fnode("F3", id="TP2", type="theorem", name="Forward-KL monotonicity for Gaussians with unknown mean and covariance",
      confidence=1.0, main=True,
      assumptions=["Fix $d\\ge 1$, $\\mu_\\ast\\in\\mathbb R^d$, and $\\Sigma_* \\in \\mathbb S^d_{++}$.", "$n>d+2$"],
      conclusions=["the forward KL risk is independent of $(\\mu_*,\\Sigma_*)$ and given by",
                   "$\\mathcal E^{\\mathrm{full}}_{n,d}$ is data-monotone",
                   "If $n\\le d+2$, then $\\mathcal E^{\\mathrm{full}}_{n,d}(\\mu_\\ast,\\Sigma_\\ast)=+\\infty$."],
      parts=[{"assumptions": ["$n>d+2$"], "conclusions": ["the forward KL risk is independent of $(\\mu_*,\\Sigma_*)$ and given by", "$\\mathcal E^{\\mathrm{full}}_{n,d}$ is data-monotone"]},
             {"assumptions": ["$n\\le d+2$"], "conclusions": ["$\\mathcal E^{\\mathrm{full}}_{n,d}(\\mu_\\ast,\\Sigma_\\ast)=+\\infty$"]}],
      statement_short="With unknown mean, the expected forward KL is $\\frac12(g_d(n)-d)$ for $n>d+2$, strictly decreasing in $n$, and infinite for $n\\le d+2$.",
      tags=["gaussian", "covariance_estimation", "learning_curves", "monotonicity", "closed_form"])
fnode("F4", id="EP2", type="equation", name="Closed form of the full Gaussian forward-KL risk", confidence=1.0,
      tags=["closed_form", "digamma"])
node(id="DP15", type="definition", name="Gamma scale estimation model",
     statement=sp("We fix a known shape parameter $\\alpha>0$ and seek to estimate", "X_i\\sim\\mathrm{Gamma}(\\alpha,\\theta_*)$."),
     confidence=0.8, definiendum=["$\\alpha$", "$\\theta_*$"], tags=["gamma_distribution", "scale_estimation"])
fnode("F5", id="TP3", type="theorem", name="Forward-KL monotonicity for Gamma scale estimation",
      confidence=1.0, main=True,
      assumptions=["$n\\alpha>1$"],
      conclusions=["\\mathbb E\\Big[D_{\\mathrm{KL}}(\\mathrm{Gamma}(\\alpha,\\theta_\\ast)\\,\\|\\,\\mathrm{Gamma}(\\alpha,\\widehat\\theta_n))\\Big]\n=h_{\\alpha}(n)=\n\\alpha\\Big(\\psi(n\\alpha)-\\log(n\\alpha)+\\frac{1}{n\\alpha-1}\\Big),",
                   "this quantity is strictly decreasing in $n$",
                   "If $n\\alpha\\le 1$, the expectation is $+\\infty$."],
      parts=[{"assumptions": ["$n\\alpha>1$"], "conclusions": ["\\mathbb E\\Big[D_{\\mathrm{KL}}(\\mathrm{Gamma}(\\alpha,\\theta_\\ast)\\,\\|\\,\\mathrm{Gamma}(\\alpha,\\widehat\\theta_n))\\Big]\n=h_{\\alpha}(n)=\n\\alpha\\Big(\\psi(n\\alpha)-\\log(n\\alpha)+\\frac{1}{n\\alpha-1}\\Big),", "this quantity is strictly decreasing in $n$"]},
             {"assumptions": ["$n\\alpha\\le 1$"], "conclusions": ["the expectation is $+\\infty$"]}],
      statement_short="For known shape $\\alpha$ and $n\\alpha>1$, the expected forward KL of the Gamma scale MLE is $\\alpha(\\psi(n\\alpha)-\\log(n\\alpha)+1/(n\\alpha-1))$, strictly decreasing in $n$.",
      tags=["gamma_distribution", "scale_estimation", "learning_curves", "monotonicity", "closed_form"])
node(id="RP3", type="remark", name="Exponential distribution as the case alpha=1",
     statement=sp("The special case $\\alpha=1$ of Theorem~\\ref{thm:gamma_forward_KL}", "exponential random variables."),
     confidence=0.8, tags=["exponential_distribution", "special_case"])
node(id="RP4", type="remark", name="Isotropic Gaussian scale estimation as the case 2alpha=d",
     statement=sp("Also notably, the case $2\\alpha=d\\in\\mathbb N$", "sufficient statistics for $\\theta_*$."),
     confidence=0.75, rigor="semi_formal",
     statement_short="For $2\\alpha=d$, Theorem 1.3 covers scale estimation of an isotropic Gaussian $\\mathcal N(0,\\theta_*I_d)$ via the sufficient statistics $\\|Z_i\\|^2$.",
     tags=["gaussian", "special_case", "sufficient_statistic"])
node(id="DP16", type="definition", name="Laplace transform representation",
     statement=sp("This approach rewrites the explicit functions above as Laplace transforms of positive kernels", "(for example a non-negative density)."),
     confidence=0.75, definiendum="Laplace transforms of positive kernels",
     statement_short="Write $L(x)=\\int_0^\\infty e^{-xt}d\\mu(t)$ with $\\mu$ a positive finite measure on $[0,\\infty)$.",
     tags=["laplace_transform", "complete_monotonicity"])
fnode("F6", id="EP3", type="equation", name="Laplace transform form", confidence=1.0, tags=["laplace_transform"])
fnode("F7", id="TP4", type="theorem", name="Complete monotonicity of the forward-KL risk functions",
      confidence=1.0, main=True,
      assumptions=[],
      conclusions=["The functions $f_d,g_d,h_{\\alpha}$ each have representations of the form \\eqref{eq:laplace-formula}, such that the integral converges absolutely on the respective half-lines $(d+1,\\infty), (d+2,\\infty),(1/\\alpha,\\infty)$.",
                   "each $L\\in\\{f_d,g_d,h_{\\alpha}\\}$ satisfies the complete monotonicity inequalities"],
      statement_short="$f_d$, $g_d$, $h_\\alpha$ are Laplace transforms of positive measures on their half-lines, hence completely monotone: $(-1)^kL^{(k)}>0$.",
      tags=["complete_monotonicity", "laplace_transform", "learning_curves"])
fnode("F8", id="EP4", type="equation", name="Complete monotonicity inequalities", confidence=1.0, tags=["complete_monotonicity"])
node(id="PP1", type="proof", name="Complete monotonicity from the Laplace form by differentiation",
     statement=sp("The inequalities \\eqref{eq:alternating-derivatives} follow directly", "differentiation under the integral sign."),
     confidence=0.75, proof_strategy=["direct"],
     statement_short="Differentiate the Laplace representation under the integral sign.",
     tags=["complete_monotonicity"])
node(id="TP6", type="theorem", name="Bernstein's theorem on completely monotone functions",
     statement=sp("In fact the representation \\eqref{eq:laplace-formula} famously characterizes", "\\cite[Chapter 14]{lax2014functional}."),
     confidence=0.8, origin="external", origin_citation="Bernstein 1929; Merkle 2014; Lax 2002 (Ch. 14)",
     assumptions=[], conclusions=["the representation \\eqref{eq:laplace-formula} famously characterizes all completely monotone functions"],
     statement_short="Completely monotone functions are exactly Laplace transforms of positive measures.",
     tags=["complete_monotonicity", "laplace_transform"])
node(id="ClP1", type="claim", name="Discrete-difference complete monotonicity of the learning curve",
     statement=sp("For integer $n$, the analogous discrete-difference properties follow by integration", "\\mathcal E_{n+k,d} > 0.\n\\]"),
     confidence=0.75, rigor="semi_formal",
     assumptions=["For integer $n$", "$k\\in\\mathbb N$ with all terms finite"],
     conclusions=["\\binom{k}{0}\\mathcal E_{n,d}\n-\n\\binom{k}{1}\\mathcal E_{n+1,d}\n+\n\\binom{k}{2}\\mathcal E_{n+2,d}\n\\dots\n+ (-1)^k \\binom{k}{k} \\mathcal E_{n+k,d} > 0."],
     statement_short="The $k$-th forward difference of $n\\mapsto\\mathcal E_{n,d}$ alternates in sign: $\\sum_i(-1)^i\\binom ki\\mathcal E_{n+i,d}>0$.",
     tags=["complete_monotonicity", "finite_differences"])
node(id="RP5", type="remark", name="k=1 recovers ordinary monotonicity",
     statement=sp("In particular setting $k=1$ recovers ordinary monotonicity.", "ordinary monotonicity."),
     confidence=0.75, tags=["monotonicity"])
node(id="RP6", type="remark", name="k=2: diminishing marginal value of data",
     statement=sp("The case $k=2$ (i.e. that", "strictly decreasing with $n$."),
     confidence=0.75,
     statement_short="Second differences positive: each extra datapoint helps, but by less as $n$ grows.",
     tags=["complete_monotonicity", "interpretation"])
node(id="TP7", type="theorem", name="Reverse-KL monotonicity of the empirical distribution (discrete case)",
     statement=sp("In fact, monotonicity of the reverse KL divergence for the MLE is known to hold", "Chapter 2, Problem 34(b)]{cover1999elements}.)"),
     confidence=0.8, origin="external", origin_citation="Cover & Thomas, Elements of Information Theory, Ch. 2 Problem 34(b)",
     assumptions=["the case of discrete random variables"],
     conclusions=["monotonicity of the reverse KL divergence for the MLE is known to hold"],
     tags=["kl_divergence", "monotonicity", "empirical_distribution"])
node(id="DP17", type="definition", name="Exponential family",
     statement=sp("Recall that an exponential\nfamily consists of densities", "log-partition function $A$."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["exponential family", "$T$", "$A$"], genus="densities",
     differentia=["p_\\theta(x)=\\exp(\\langle \\theta, T(x)\\rangle - A(\\theta))"],
     tags=["exponential_family"])
node(id="DP18", type="definition", name="Regular exponential family",
     statement=sp("The family is regular if the mean map", "range $\\mathcal M$ is open."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["regular", "$\\mu(\\theta)$", "$\\mathcal M$"], genus="exponential family",
     differentia=["the mean map $\\mu(\\theta)=\\mathbb E_\\theta[T(X)]=\\nabla A(\\theta)$ is one-to-one", "its\nrange $\\mathcal M$ is open"],
     tags=["exponential_family"])
node(id="DP19", type="definition", name="Sample mean of the sufficient statistic",
     statement=sp("The convexity of the reverse KL divergence as a function of $\\bar T_n", "yields the following."),
     confidence=0.7, definiendum="$\\bar T_n$",
     also_stated_at=[sp("Let $X_1,\\dots,X_n\\sim p_{\\theta_\\ast}$ be IID and write", "T(X_i)$.", "Regular exponential families and Bregman form")],
     tags=["exponential_family", "sufficient_statistic"])
fnode("F9", id="PrP1", type="proposition", name="Reverse-KL data monotonicity in exponential families",
      confidence=1.0, main=True,
      assumptions=["Let $X_1,\\dots,X_n\\sim p_{\\theta_\\ast}$ IID in a regular exponential family.",
                   "Assume that for each $n$ in a range of interest the MLE exists, lies in the interior, and hence satisfies\n$\\widehat\\mu_n:=\\nabla A(\\widehat\\theta_n)=\\bar T_n$ almost surely.",
                   "$A^\\ast$ is strictly convex on $\\mathcal M$ (equivalently, the family is minimal)",
                   "$T(X)$ is\nnon-degenerate under $p_{\\theta_\\ast}$"],
      conclusions=["the expected reverse KL risk is nonincreasing", "the inequality is strict"],
      parts=[{"assumptions": [], "conclusions": ["the expected reverse KL risk is nonincreasing"]},
             {"adds_to": 0, "assumptions": ["$A^\\ast$ is strictly convex on $\\mathcal M$ (equivalently, the family is minimal)", "$T(X)$ is\nnon-degenerate under $p_{\\theta_\\ast}$"], "conclusions": ["the inequality is strict"]}],
      statement_short="In a regular exponential family with interior MLE, the expected reverse KL of the MLE is nonincreasing in $n$ (strictly, under minimality and non-degeneracy).",
      tags=["exponential_family", "kl_divergence", "monotonicity", "learning_curves"])
node(id="RP7", type="remark", name="Gaussian settings as exponential-family special cases",
     statement=sp("The Gaussian settings are both special cases of the above", "respectively."),
     confidence=0.75, tags=["gaussian", "exponential_family", "special_case"])
fnode("F10", id="PrP2", type="proposition", name="Reverse-KL risk of centered Gaussian covariance estimation",
      confidence=1.0, main=True,
      assumptions=["Let $X_1,\\dots,X_n\\stackrel{IID}{\\sim}\\mathcal N(0,\\Sigma_\\ast)$ in $\\mathbb R^d$, with MLE $\\widehat\\Sigma_n=\\frac1n\\sum_{i=1}^n X_iX_i^\\top$.", "$n\\ge d$"],
      conclusions=["the reverse KL risk is given by", "the expectation is strictly decreasing in $n$", "If $n<d$, then the expectation is $+\\infty$."],
      parts=[{"assumptions": ["$n\\ge d$"], "conclusions": ["the reverse KL risk is given by", "the expectation is strictly decreasing in $n$"]},
             {"assumptions": ["$n<d$"], "conclusions": ["the expectation is $+\\infty$"]}],
      statement_short="For $n\\ge d$ the expected reverse KL is $\\frac12(d\\log(n/2)-\\sum_j\\psi(\\frac{n-j+1}2))$, strictly decreasing in $n$; infinite for $n<d$.",
      tags=["gaussian", "kl_divergence", "monotonicity", "closed_form"])
fnode("F11", id="PrP3", type="proposition", name="Reverse-KL risk of Gaussian estimation with unknown mean",
      confidence=1.0, main=True,
      assumptions=["Let $X_1,\\dots,X_n\\sim\\mathcal N(\\mu_\\ast,\\Sigma_\\ast)$ in $\\mathbb R^d$, with MLEs", "$n\\ge d+1$"],
      conclusions=["the reverse KL risk is given by", "the expectation is strictly decreasing in $n$", "If $n\\le d$, then the expectation is $+\\infty$."],
      parts=[{"assumptions": ["$n\\ge d+1$"], "conclusions": ["the reverse KL risk is given by", "the expectation is strictly decreasing in $n$"]},
             {"assumptions": ["$n\\le d$"], "conclusions": ["the expectation is $+\\infty$"]}],
      statement_short="With unknown mean the expected reverse KL is $\\frac12(d\\log(n/2)-\\sum_j\\psi(\\frac{n-j}2))$ for $n\\ge d+1$, strictly decreasing; infinite for $n\\le d$.",
      tags=["gaussian", "kl_divergence", "monotonicity", "closed_form"])

# ============================ 1.2 Other Related Work ============================
node(id="TP8", type="theorem", name="Monotone learning curves of Bayes-optimal algorithms",
     statement=sp("Given a well-specified prior for $\\theta_*$, it is true in general", "\\cite[Section 4.6]{viering2022shape})."),
     confidence=0.75, origin="external", origin_citation="Viering & Loog 2022, Section 4.6",
     assumptions=["Given a well-specified prior for $\\theta_*$"],
     conclusions=["suitably defined Bayes-optimal algorithms have monotone learning curves, when averaged over the prior"],
     tags=["bayesian", "learning_curves", "monotonicity"])
node(id="ClP2", type="claim", name="Data monotonicity of Gaussian linear regression log-loss",
     statement=sp("On the other hand, our Gaussian example does include high-dimensional linear regression", "one of the quantities to be estimated."),
     confidence=0.65, rigor="semi_formal",
     assumptions=["high-dimensional linear regression with Gaussian covariates and errors"],
     conclusions=["the log-loss of the maximum likelihood linear model is data monotone, even when the noise level is one of the quantities to be estimated"],
     statement_short="Asserted consequence of Theorem 1.2: Gaussian linear regression fitted by MLE has a monotone log-loss learning curve.",
     tags=["linear_regression", "monotonicity", "log_loss"])
node(id="TP9", type="theorem", name="Existence of monotone universally consistent learners",
     statement=sp("The book \\cite{devroye1997probabilistic} asked whether", "in a black-box way by \\cite{BousquetEtAl2022}."),
     confidence=0.7, origin="external", origin_citation="Devroye, Gyorfi & Lugosi (question); Pestov 2022; Bousquet et al. 2022",
     assumptions=[], conclusions=["this was resolved positively in great generality by \\cite{pestov2022universally}"],
     tags=["consistency", "monotonicity", "learning_curves"])

# ============================ 2 Gamma functions ============================
node(id="DP20", type="definition", name="Gamma function",
     statement=sp("Recall that\n\\[\n\\Gamma(z)", "\\qquad z>0.\n\\]"),
     confidence=0.85, origin="external", origin_citation=STD, definiendum="$\\Gamma(z)$", tags=["special_functions"])
node(id="DP21", type="definition", name="Digamma and trigamma functions",
     statement=sp("The digamma and trigamma functions are defined by logarithmic differentiation:", "\\log\\Gamma(z).\n\\end{equation}"),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum=["digamma function $\\psi$", "trigamma function $\\psi_1$"], tags=["special_functions", "digamma"])
fnode("F12", id="EP5", type="equation", name="Digamma and trigamma functions", confidence=1.0,
      origin="external", origin_citation=STD, tags=["special_functions"])
fnode("F13", id="EP6", type="equation", name="Series for the trigamma function", confidence=1.0,
      origin="external", origin_citation="Bateman (Erdelyi et al.) 1953, Sec. 1.16 Eq. (9)",
      tags=["special_functions", "series", "identity"])
fnode("F14", id="LP1", type="lemma", name="Trigamma upper and lower bounds", confidence=1.0,
      assumptions=["$t>0$ in the first inequality and $t>1$ in the second", "For $t>0$"],
      conclusions=["\\psi_1(t)<\\frac{t+1}{t^2}<\\frac{1}{t-1}.", "\\psi_1(t)>\\frac{1}{t}."],
      parts=[{"assumptions": ["$t>0$ in the first inequality and $t>1$ in the second"], "conclusions": ["\\psi_1(t)<\\frac{t+1}{t^2}<\\frac{1}{t-1}."]},
             {"assumptions": ["For $t>0$"], "conclusions": ["\\psi_1(t)>\\frac{1}{t}."]}],
      statement_short="$1/t<\\psi_1(t)<(t+1)/t^2<1/(t-1)$.",
      tags=["special_functions", "bound"])
fnode("F15", id="EP7", type="equation", name="Trigamma upper bound", confidence=1.0, tags=["bound"])
fnode("F16", id="EP8", type="equation", name="Trigamma lower bound", confidence=1.0, tags=["bound"])
fnode("F17", id="PP2", type="proof", name="Proof of the trigamma bounds", confidence=1.0,
      proof_strategy=["direct"], statement_short="Compare the series for $\\psi_1$ termwise with a telescoping sum (upper) and with an integral (lower).",
      tags=["bound"])
node(id="DP22", type="definition", name="Gamma distribution",
     statement=sp("Next we recall the Gamma distribution:", "\\qquad v>0.\n\\end{equation}"),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="$\\mathrm{Gamma}(\\alpha,\\theta)$", genus="distribution",
     differentia=["$V$ has density"], tags=["gamma_distribution"])
fnode("F18", id="EP9", type="equation", name="Gamma density", confidence=1.0, origin="external", origin_citation=STD,
      tags=["gamma_distribution"])
node(id="DP23", type="definition", name="Chi-squared distribution",
     statement=sp("An important special case is the chi-squared distribution", "for $\\nu>0$."),
     confidence=0.85, origin="external", origin_citation=STD, definiendum="$\\chi^2_\\nu$",
     genus="\\mathrm{Gamma}(\\nu/2,2)", tags=["chi_squared"])
node(id="ClP3", type="claim", name="Chi-squared as a sum of squared Gaussians",
     statement=sp("Recall that $\\chi^2_\\nu$ is the law of", "when $\\nu\\in\\mathbb N$."),
     confidence=0.75, origin="external", origin_citation=STD,
     assumptions=["$\\nu\\in\\mathbb N$"], conclusions=["$\\chi^2_\\nu$ is the law of $Z_1^2+\\dots+Z_{\\nu}^2$ for IID standard Gaussian $Z_i$"],
     tags=["chi_squared", "gaussian"])
fnode("F19", id="LP2", type="lemma", name="Expected logarithm of a Gamma variable", confidence=1.0,
      origin="external", origin_citation="Johnson, Kotz & Balakrishnan 1994, Eq. (17.29)",
      assumptions=["$V\\sim \\mathrm{Gamma}(\\alpha,\\theta)$"],
      conclusions=["\\mathbb E[\\log V] = \\psi(\\alpha) + \\log\\theta."],
      tags=["gamma_distribution", "digamma", "identity"])
fnode("F20", id="LP3", type="lemma", name="Reciprocal moment of a Gamma random variable", confidence=1.0,
      origin="external", origin_citation=STD,
      assumptions=["$V\\sim \\mathrm{Gamma}(\\alpha,\\theta)$"],
      conclusions=["\\mathbb E[V^{-1}] = \\frac{1}{\\theta(\\alpha-1)}.", "If $\\alpha\\le 1$, then $\\mathbb E[V^{-1}]=+\\infty$."],
      parts=[{"assumptions": ["$\\alpha>1$"], "conclusions": ["\\mathbb E[V^{-1}] = \\frac{1}{\\theta(\\alpha-1)}."]},
             {"assumptions": ["$\\alpha\\le 1$"], "conclusions": ["$\\mathbb E[V^{-1}]=+\\infty$"]}],
      statement_short="$\\mathbb E[V^{-1}]=1/(\\theta(\\alpha-1))$ for $\\alpha>1$, infinite otherwise; for $\\chi^2_\\nu$, $1/(\\nu-2)$.",
      tags=["gamma_distribution", "moments"])
fnode("F21", id="PP3", type="proof", name="Proof of the Gamma reciprocal moment", confidence=1.0,
      proof_strategy=["direct"], statement_short="Direct integration against the Gamma density; divergence at $0$ when $\\alpha\\le1$.")

# ============================ 3.1 Coordinate change ============================
fnode("F23", id="LP4", type="lemma", name="Coordinate change for known mean", confidence=1.0,
      assumptions=["Let $Y_i := \\Sigma_\\ast^{-1/2}X_i$, so $Y_i\\sim\\mathcal N(0,I_d)$, and define"],
      conclusions=["$\\widehat\\Sigma_n=\\frac{1}{n}\\sum_{i=1}^n X_i X_i^{\\top}=\\Sigma_\\ast^{1/2}\\widehat S_n\\Sigma_\\ast^{1/2}$"],
      statement_short="Whitening by $\\Sigma_*^{-1/2}$ writes the forward KL as $\\frac12(\\log\\det\\hat S_n+\\mathrm{tr}\\hat S_n^{-1}-d)$ with $\\hat S_n$ the isotropic sample covariance.",
      tags=["gaussian", "whitening", "reduction"])
fnode("F24", id="EP10", type="equation", name="Forward-KL risk in whitened coordinates (known mean)", confidence=1.0)
fnode("F25", id="PP4", type="proof", name="Proof of the coordinate change for known mean", confidence=1.0,
      proof_strategy=["algebraic_manipulation"],
      statement_short="Substitute $X_i=\\Sigma_*^{1/2}Y_i$ into the Gaussian KL formula; log-determinants split and the trace term is cyclic.")
fnode("F26", id="LP5", type="lemma", name="Coordinate change for the full model", confidence=1.0, rigor="semi_formal",
      assumptions=["Let $Y_i := \\Sigma_\\ast^{-1/2}(X_i-\\mu_\\ast)$ and $\\bar Y:=\\frac1n\\sum_{i=1}^n Y_i$."],
      conclusions=["$Y_i\\sim\\mathcal N(0,I_d)$ and the MLE is given by"],
      statement_short="Whitening reduces the full-model forward KL to $\\frac12(\\log\\det\\hat S_n+\\mathrm{tr}\\hat S_n^{-1}+\\bar Y^\\top\\hat S_n^{-1}\\bar Y-d)$.",
      tags=["gaussian", "whitening", "reduction"])
fnode("F27", id="EP11", type="equation", name="Forward-KL risk in whitened coordinates (full model)", confidence=1.0)

# ============================ 3.2 Wishart ============================
node(id="DP24", type="definition", name="Wishart matrix",
     statement=sp("Let $Y_1,\\dots,Y_n\\sim\\mathcal N(0,I_d)$ IID and define the Wishart matrix", "\\widehat S_n = \\frac1n W.\n\\]"),
     confidence=0.85, definiendum=["$W$", "$\\mathrm{Wishart}_d(n,I_d)$"], tags=["wishart", "random_matrices"])
fnode("F28", id="LP6", type="lemma", name="Bartlett decomposition of the Wishart determinant", confidence=1.0,
      origin="external", origin_citation="Anderson 2003, Lemma 7.2.1",
      assumptions=["Let $W\\sim\\mathrm{Wishart}_d(n,I_d)$ with $n\\ge d$."],
      conclusions=["\\det W \\;\\stackrel{d}{=}\\; \\prod_{j=1}^d \\chi^2_{\\,n-j+1},"],
      tags=["wishart", "determinant"])
fnode("F29", id="PrP4", type="proposition", name="Expected log-determinant of a Wishart matrix", confidence=1.0,
      assumptions=["Let $W\\sim\\mathrm{Wishart}_d(n,I_d)$ with $n\\ge d$."],
      conclusions=["\\mathbb E[\\log\\det W]\n= d\\log 2 + \\sum_{j=1}^d \\psi\\Bigl(\\frac{n-j+1}{2}\\Bigr)."],
      tags=["wishart", "determinant", "digamma"])
fnode("F30", id="PP5", type="proof", name="Proof of the Wishart log-determinant formula", confidence=1.0,
      proof_strategy=["direct"], statement_short="Bartlett decomposition, then the Gamma log-moment termwise.")
fnode("F31", id="LP7", type="lemma", name="Diagonal entry of the inverse Wishart", confidence=1.0,
      assumptions=["Let $W\\sim\\mathrm{Wishart}_d(n,I_d)$ with $n\\ge d$."],
      conclusions=["(W^{-1})_{11} \\;\\stackrel{d}{=}\\; \\frac{1}{\\chi^2_{\\,n-d+1}}."],
      tags=["wishart", "inverse", "schur_complement"])
fnode("F32", id="PP6", type="proof", name="Proof via Schur complement and projection", confidence=1.0,
      proof_strategy=["algebraic_manipulation", "probabilistic"],
      statement_short="Block inversion: $1/(W^{-1})_{11}$ is a Schur complement $z_1^\\top Qz_1$ with $Q$ a rank-$(n-d+1)$ projector independent of $z_1$.")
fnode("F33", id="PrP5", type="proposition", name="Expected inverse Wishart", confidence=1.0,
      assumptions=["Let $W\\sim\\mathrm{Wishart}_d(n,I_d)$ with $n\\ge d$."],
      conclusions=["If $n\\leq d+1$ then $\\mathbb E[(W^{-1})_{11}]=\\mathbb E[\\mathrm{tr}(W^{-1})]=\\infty$.",
                   "\\mathbb E[W^{-1}]\n=\n\\frac{I_d}{n-d-1},\\qquad \n\\mathbb E[\\mathrm{tr}(W^{-1})]=\\frac{d}{n-d-1}."],
      parts=[{"assumptions": ["$n\\leq d+1$"], "conclusions": ["$\\mathbb E[(W^{-1})_{11}]=\\mathbb E[\\mathrm{tr}(W^{-1})]=\\infty$"]},
             {"assumptions": ["$n>d+1$"], "conclusions": ["\\mathbb E[W^{-1}]\n=\n\\frac{I_d}{n-d-1},\\qquad \n\\mathbb E[\\mathrm{tr}(W^{-1})]=\\frac{d}{n-d-1}."]}],
      tags=["wishart", "inverse", "moments"])
fnode("F34", id="PP7", type="proof", name="Proof of the inverse Wishart mean", confidence=1.0,
      proof_strategy=["direct"],
      statement_short="Diagonal entries via the inverse-chi-squared law; off-diagonals by positive definiteness; isotropy by orthogonal invariance.")

# ============================ 3.3 / 3.4 ============================
fnode("F35", id="PP8", type="proof", name="Proof of Theorem 1.1", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Combine whitening with the Wishart log-determinant and inverse moments for the closed form; then bound $f_d'$ by the trigamma upper bound to get $f_d'<0$.")
fnode("F37", id="LP8", type="lemma", name="Centered scatter matrix is Wishart with n-1 degrees of freedom", confidence=1.0,
      assumptions=["Let $Y_1,\\dots,Y_n\\sim\\mathcal N(0,I_d)$ be IID and $\\bar Y=\\frac1n\\sum_i Y_i$."],
      conclusions=["$W_c\\sim\\mathrm{Wishart}_d(n-1,I_d)$ and $W_c$ is independent of $\\bar Y$."],
      tags=["wishart", "gaussian", "independence"])
fnode("F38", id="PP9", type="proof", name="Proof by orthogonal rotation of the data matrix", confidence=1.0,
      proof_strategy=["construction", "algebraic_manipulation"],
      statement_short="Rotate the data matrix by an orthogonal $Q$ whose first row is $\\mathbf 1/\\sqrt n$; the remaining $n-1$ rows give $W_c$ and are independent of $\\bar Y$.")
fnode("F39", id="PP10", type="proof", name="Proof of Theorem 1.2", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Whitening plus Lemma 3.7 reduce to Wishart$(n-1)$ moments and an independent mean term; then bound $g_d'$ with the trigamma upper bound.")

# ============================ 3.5 Gamma ============================
node(id="ClP4", type="claim", name="MLE of the Gamma scale parameter",
     statement=sp("Fix $\\alpha>0$ and let $X_i\\sim \\mathrm{Gamma}(\\alpha,\\theta_\\ast)$", "\\end{equation}", "Gamma Distributions under Forward KL"),
     confidence=0.8, origin="external", origin_citation=STD,
     also_stated_at=[sp("The MLE is\n\\[\n\\widehat\\theta_n=\\frac{1}{n\\alpha}\\sum_{i=1}^n X_i.\n\\]", "\\]")],
     assumptions=["Fix $\\alpha>0$ and let $X_i\\sim \\mathrm{Gamma}(\\alpha,\\theta_\\ast)$ with unknown scale $\\theta_\\ast>0$ and known shape $\\alpha$."],
     conclusions=["\\widehat\\theta_n=\\frac{1}{n\\alpha}\\sum_{i=1}^n X_i."],
     tags=["gamma_distribution", "maximum_likelihood"])
fnode("F41", id="EP12", type="equation", name="Gamma scale MLE", confidence=1.0)
node(id="PP11", type="proof", name="Derivation of the Gamma scale MLE",
     statement=sp("Indeed, the log-likelihood as a function of $\\theta$ is", "yields\n\\eqref{eq:gamma-MLE}."),
     confidence=0.85, proof_strategy=["direct"],
     statement_short="Set the derivative of the log-likelihood to zero.")
fnode("F42", id="PP12", type="proof", name="Proof of Theorem 1.3", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Compute the Gamma KL in closed form, take expectations with the Gamma log and reciprocal moments; monotonicity from $h'<0$ via the trigamma upper bound.")

# ============================ 4 Complete monotonicity ============================
node(id="DP25", type="definition", name="Complete monotonicity",
     statement=sp("This representation implies the much stronger property of \\emph{complete monotonicity}", "is the $k$-th derivative."),
     confidence=0.7, origin="external", origin_citation=STD,
     definiendum="complete monotonicity", differentia=["$(-1)^k L^{(k)}(x)\\geq 0$"],
     tags=["complete_monotonicity"])
fnode("F43", id="EP13", type="equation", name="Laplace transform of 1/x", confidence=1.0, origin="external", origin_citation=STD,
      tags=["laplace_transform", "identity"])
fnode("F65", id="EP14", type="equation", name="Laplace transform of 1/(x-w)^2", confidence=1.0, origin="external", origin_citation=STD,
      tags=["laplace_transform", "identity"])
fnode("F44", id="LP9", type="lemma", name="Laplace representation of the trigamma function", confidence=1.0,
      assumptions=["For every $u>0$,"], conclusions=["\\psi_1(u)=\\int_0^\\infty \\frac{t\\,e^{-ut}}{1-e^{-t}}\\,dt."],
      tags=["laplace_transform", "special_functions", "identity"])
fnode("F45", id="EP15", type="equation", name="Trigamma as a Laplace transform", confidence=1.0)
fnode("F46", id="PP13", type="proof", name="Proof of the trigamma Laplace representation", confidence=1.0,
      proof_strategy=["direct"], statement_short="Write each series term as a Laplace integral and sum the geometric series (Tonelli).")
node(id="PP14", type="proof", name="Reduction of Theorem 1.4 to positivity of three kernels",
     statement=sp("We now prove Theorem~\\ref{thm:complete-monotone}, proceeding separately", "(see e.g. \\cite[Chapter 14]{lax2014functional})."),
     confidence=0.75, proof_strategy=["other"],
     statement_short="Show $-f_d',-g_d',-h_\\alpha'$ are Laplace transforms of positive kernels; with non-negativity this gives complete monotonicity, and Bernstein's theorem gives the representation.",
     tags=["complete_monotonicity"])
fnode("F47", id="PP15", type="proof", name="Proof of Theorem 1.4 for f_d", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Write $-f_d'$ as the Laplace transform of a kernel $B_d$. Positivity of $B_d$ follows from $2t/(1-e^{-2t})\\le e^t$ and a derivative check on the lower bound $F_d$.")
fnode("F49", id="EP16", type="equation", name="Laplace representation of -f_d'", confidence=1.0)
fnode("F50", id="EP17", type="equation", name="Kernel B_d", confidence=1.0)
fnode("F51", id="PP16", type="proof", name="Proof of Theorem 1.4 for g_d", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="As for $f_d$: write $-g_d'$ as the Laplace transform of $\\widetilde B_d$, bound it below by $\\widetilde F_d$ and check $\\widetilde F_d'>0$.")
fnode("F52", id="EP18", type="equation", name="Laplace representation of -g_d'", confidence=1.0)
fnode("F53", id="PP17", type="proof", name="Proof of Theorem 1.4 for h_alpha", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Write $-h'$ as the Laplace transform of $\\breve B$; positivity via the substitution $u=e^s$ and a monotone auxiliary function.")
fnode("F54", id="EP19", type="equation", name="Laplace representation of -h'", confidence=1.0)

# ============================ 5 Reverse KL ============================
fnode("F55", id="LP10", type="lemma", name="Convex-order monotonicity of sample means", confidence=1.0,
      origin="external", origin_citation="Marshall & Proschan 1965; Doob 1971",
      assumptions=["Let $Z_1,Z_2,\\dots$ be IID in a finite-dimensional real vector space $V$, and let\n$\\bar Z_n:=\\frac1n\\sum_{i=1}^n Z_i$.",
                   "Let $\\phi:V\\to(-\\infty,+\\infty]$ be convex and assume $\\mathbb E[\\phi(\\bar Z_{n_0})]<\\infty$.",
                   "$\\phi$ is strictly convex on a convex set supporting $\\bar Z_n$ and $Z_1$ is non-degenerate"],
      conclusions=["\\mathbb E[\\phi(\\bar Z_{n+1})]\\le \\mathbb E[\\phi(\\bar Z_n)],\\quad\\forall n\\geq n_0.", "the inequality is strict"],
      parts=[{"assumptions": [], "conclusions": ["\\mathbb E[\\phi(\\bar Z_{n+1})]\\le \\mathbb E[\\phi(\\bar Z_n)],\\quad\\forall n\\geq n_0."]},
             {"adds_to": 0, "assumptions": ["$\\phi$ is strictly convex on a convex set supporting $\\bar Z_n$ and $Z_1$ is non-degenerate"], "conclusions": ["the inequality is strict"]}],
      statement_short="For convex $\\phi$, $\\mathbb E\\phi(\\bar Z_n)$ is nonincreasing in $n$ (sample means decrease in convex order).",
      tags=["convex_order", "majorization", "jensen"])
fnode("F56", id="PP18", type="proof", name="Leave-one-out Jensen argument", confidence=1.0,
      proof_strategy=["probabilistic"],
      statement_short="Write $\\bar Z_{n+1}$ as the conditional mean of a random leave-one-out average and apply conditional Jensen.")
node(id="DP26", type="definition", name="Exponential family with base measure",
     statement=sp("Let $\\nu$ be a measure on $\\mathcal X$ and consider a (minimal, regular) exponential family", "h(x)\\,d\\nu(x).\n\\]"),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["exponential family", "$A(\\theta)$", "$h$", "$\\nu$"], genus="densities",
     tags=["exponential_family"])
node(id="DP27", type="definition", name="Mean map",
     statement=sp("Define the mean map $\\mu(\\theta)", "=\\nabla A(\\theta)$."),
     confidence=0.9, origin="external", origin_citation=STD, definiendum="$\\mu(\\theta)$", tags=["exponential_family"])
node(id="DP28", type="definition", name="Mean-parameter space and Fenchel dual",
     statement=sp("Let $\\mathcal M:=\\nabla A(\\Theta)$ be the mean-parameter space", "which is well known to be convex."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$\\mathcal M$", "$A^\\ast$"], tags=["exponential_family", "convex_duality"])
fnode("F57", id="PrP6", type="proposition", name="Reverse KL as a Bregman divergence of the Fenchel dual", confidence=1.0,
      assumptions=["Let $\\theta,\\theta_\\ast\\in\\Theta$, and set $\\mu=\\nabla A(\\theta)$, $\\mu_\\ast=\\nabla A(\\theta_\\ast)$."],
      conclusions=["D_{\\mathrm{KL}}(p_\\theta\\,\\|\\,p_{\\theta_\\ast})\n=\nA^\\ast(\\mu)-A^\\ast(\\mu_\\ast)-\\langle \\nabla A^\\ast(\\mu_\\ast),\\,\\mu-\\mu_\\ast\\rangle\n=: B_{A^\\ast}(\\mu,\\mu_\\ast),",
                   "$\\mu\\mapsto D_{\\mathrm{KL}}(p_{\\theta(\\mu)}\\|p_{\\theta_\\ast})$ is convex on $\\mathcal M$"],
      statement_short="$D_{KL}(p_\\theta\\|p_{\\theta_*})$ is the Bregman divergence $B_{A^*}(\\mu,\\mu_*)$ in mean parameters, hence convex in $\\mu$.",
      tags=["exponential_family", "bregman_divergence", "kl_divergence", "convexity"])
fnode("F58", id="PP19", type="proof", name="Proof of the Bregman form", confidence=1.0,
      proof_strategy=["algebraic_manipulation"],
      statement_short="Expand the log-density ratio and substitute the Legendre duality identities.")
node(id="ClP5", type="claim", name="Moment-matching equation of the exponential-family MLE",
     statement=sp("Whenever the MLE exists and lies in the interior, it satisfies", "=\\bar T_n.\n\\]", "Regular exponential families and Bregman form"),
     confidence=0.75, origin="external", origin_citation=STD,
     assumptions=["Whenever the MLE exists and lies in the interior"],
     conclusions=["\\nabla A(\\widehat\\theta_n)=\\bar T_n,"],
     tags=["exponential_family", "maximum_likelihood"])
fnode("F59", id="PP20", type="proof", name="Proof of Proposition 1.5", confidence=1.0,
      proof_strategy=["direct"],
      statement_short="Reverse KL is a convex function of $\\bar T_n$ (Bregman form); apply the convex-order lemma to the sample means of $T(X_i)$.")
node(id="DP29", type="definition", name="Reverse-KL learning curve (known mean)",
     statement=sp("We derive explicit formulas for the reverse-KL learning curve", "again deduce monotonicity."),
     confidence=0.85, definiendum="$\\widetilde{\\mathcal E}^{(0)}_{n,d}(\\Sigma_\\ast)$", tags=["learning_curves", "gaussian"])
fnode("F60", id="PP21", type="proof", name="Proof of Proposition 1.6", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Whiten, note the trace term vanishes in expectation, use the Wishart log-determinant; monotonicity of $r_d$ from the trigamma lower bound.")
fnode("F61", id="EP20", type="equation", name="Closed form of the reverse-KL risk via r_d", confidence=1.0)
node(id="DP30", type="definition", name="Reverse-KL learning curve (unknown mean)",
     statement=sp("Define the reverse-KL learning curve\n\\[\n\\widetilde{\\mathcal E}^{\\mathrm{full}}", "\\mathcal N(\\mu_\\ast,\\Sigma_\\ast)\\big)\\Big].\n\\]"),
     confidence=0.85, definiendum="$\\widetilde{\\mathcal E}^{\\mathrm{full}}_{n,d}(\\mu_\\ast,\\Sigma_\\ast)$", tags=["learning_curves", "gaussian"])
fnode("F62", id="PP22", type="proof", name="Proof of Proposition 1.7", confidence=1.0,
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Whiten; the trace and mean terms cancel in expectation; Wishart$(n-1)$ log-determinant gives $r_d(n-1)/2$, decreasing by Proposition 1.6's proof.")

# ============================ proof steps ============================
psp = [0]
def step(parent, a, b, subclass, short, name, conf=0.75, lo=None):
    psp[0] += 1
    sid = f"PSP{psp[0]}"
    plo = F[parent_fact[parent]]["start"] if parent in parent_fact else POS[parent]
    st = sp(a, b, lo if lo is not None else plo)
    order = 1 + sum(1 for n in nodes if n.get("parent_id") == parent)
    nodes.append({"id": sid, "type": "proof_step", "parent_id": parent, "step_order": order,
                  "name": name, "statement": st, "statement_short": short, "subclass": subclass,
                  "confidence": conf, "origin": "paper",
                  "section": next(n["section"] for n in nodes if n["id"] == parent)})
    return sid

parent_fact = {"PP2": "F17", "PP4": "F25", "PP6": "F32", "PP7": "F34", "PP8": "F35", "PP9": "F38",
               "PP10": "F39", "PP12": "F42", "PP15": "F47", "PP16": "F51", "PP17": "F53",
               "PP19": "F58", "PP20": "F59", "PP21": "F60", "PP22": "F62", "PP14": None}
parent_fact = {k: v for k, v in parent_fact.items() if v}

# PP2 (Lemma 2.1)
a = step("PP2", "The latter estimate in", "\\frac{t+1}{t^2}\n.\n\\]", "bound_estimate",
         "Upper bound: compare the series with a telescoping sum.", "Trigamma upper bound")
b = step("PP2", "For \\eqref{eq:trigamma_lower}, we have", "\\qedhere\n\\]", "bound_estimate",
         "Lower bound: compare the series with an integral.", "Trigamma lower bound")
PP2_s = (a, b)
# PP4 (Lemma 3.1)
a = step("PP4", "The covariance identity is immediate", "\\log\\det\\widehat S_n$.", "algebraic_manipulation",
         "Covariance identity and splitting of the log-determinant.", "Log-determinant split")
b = step("PP4", "For the trace term,", "by cyclicity of trace.", "algebraic_manipulation",
         "Trace term reduces to $\\mathrm{tr}(\\hat S_n^{-1})$ by cyclicity.", "Trace term")
c = step("PP4", "Substituting into", "yields \\eqref{eq:En_d_in_terms_of_S}.", "conclude",
         "Substitute and take expectations.", "Conclude")
PP4_s = (a, b, c)
edge(a, c, conf=0.8); edge(b, c, conf=0.8)
# PP6 (Lemma 3.5)
a = step("PP6", "Let $Z$ be the $n\\times d$ data matrix", "contains the remaining columns.", "introduce_variable",
         "Introduce the data matrix and split off its first column.", "Data matrix")
b = step("PP6", "Then\n\\[\nW = Z^\\top Z", "\\end{pmatrix}.\n\\]", "algebraic_manipulation",
         "Block form of $W$.", "Block form")
c = step("PP6", "The formula for the inverse of a block matrix is", "w_{12}}.\n\\]", "invoke_identity",
         "Block inversion: $(W^{-1})_{11}$ is the reciprocal of a Schur complement.", "Block inverse")
d = step("PP6", "It is well-known (see e.g.", "as desired.", "apply_lemma",
         "Cite Muirhead: the Schur complement is chi-squared.", "Cite Muirhead")
e_ = step("PP6", "Explicitly, we may write", "almost surely.", "algebraic_manipulation",
          "Schur complement equals $z_1^\\top Q z_1$ with $Q$ a rank-$(n-d+1)$ projector.", "Projector form")
f_ = step("PP6", "Since $z_1\\sim \\mathcal N(0,I_n)$", "as claimed.", "conclude",
          "Independence of $z_1$ and $Q$ gives the chi-squared law.", "Conclude")
edge(a, b, conf=0.8); edge(b, c, conf=0.8); edge(c, d, conf=0.8); edge(c, e_, conf=0.75); edge(e_, f_, conf=0.8)
# PP7 (Prop 3.6)
a = step("PP7", "Lemma~\\ref{lem:schur} and Lemma~\\ref{lem:gamma_inverse} give", "$+\\infty$ otherwise.", "apply_lemma",
         "Diagonal entries via the inverse-chi-squared law.", "Diagonal entries")
b = step("PP7", "Positive definiteness implies", "when the diagonal entries do.", "bound_estimate",
         "Off-diagonal entries are integrable when the diagonal ones are.", "Off-diagonal entries")
c = step("PP7", "Orthogonal invariance of $W$ implies", "Combining completes the proof.", "conclude",
         "Orthogonal invariance makes $\\mathbb E[W^{-1}]$ a multiple of $I_d$; combine.", "Isotropy and conclusion")
edge(a, c, conf=0.8); edge(b, c, conf=0.8)
# PP8 (Theorem 1.1)
a = step("PP8", "We first show", "n\\mathrm{tr}(W^{-1}).\n\\]", "apply_lemma",
         "Closed form from whitening and the Wishart moments.", "Closed form")
b = step("PP8", "To complete the proof, it suffices", "for all $x>d+1$.", "setup",
         "Reduce monotonicity to $f_d'<0$.", "Reduce to derivative")
c = step("PP8", "Differentiating yields:", "{(x-d-1)^2}.\n\\]", "algebraic_manipulation",
         "Compute $f_d'$.", "Differentiate")
d = step("PP8", "By \\eqref{eq:trigamma_upper_simple}, we have", "\\end{align*}", "bound_estimate",
         "Trigamma upper bound gives $f_d'<0$.", "Bound the derivative")
PP8_s = (a, b, c, d)
edge(c, d, conf=0.85); edge(b, d, conf=0.7)
# PP9 (Lemma 3.7)
a = step("PP9", "Let $Z\\in\\mathbb R^{n\\times d}$ be the data matrix", "rows $q_1^\\top,\\dots,q_n^\\top$.", "introduce_variable",
         "Introduce the data matrix and an orthogonal $Q$ with first row $\\mathbf 1/\\sqrt n$.", "Rotation")
b = step("PP9", "Since $Z$ is Gaussian with IID", "has independent rows.", "other",
         "Rotation invariance of the Gaussian data matrix.", "Rotation invariance")
c = step("PP9", "Writing\n\\[\nQZ", "is independent\nof $\\bar Y$.", "other",
         "The first row of $QZ$ is $\\sqrt n\\bar Y^\\top$; the rest $\\widetilde Z$ is independent of it.", "Split off the mean")
d = step("PP9", "Moreover,\n\\[\nW_c", "is independent of $\\bar Y$.", "conclude",
         "$W_c=\\widetilde Z^\\top\\widetilde Z$ is Wishart$(n-1)$ and independent of $\\bar Y$.", "Conclude")
edge(a, b, conf=0.8); edge(b, c, conf=0.8); edge(c, d, conf=0.85); edge(a, d, conf=0.75)
# PP10 (Theorem 1.2)
a = step("PP10", "We start with", "we may assume $Y_i\\sim\\mathcal N(0,I_d)$.", "setup",
         "Reduce to isotropic data by whitening.", "Whitening")
b = step("PP10", "Let $W_c$ be as in Lemma", "with $n-1$ in place of $n$.", "apply_lemma",
         "Log-determinant term from the Wishart$(n-1)$ formula.", "Log-determinant term")
c = step("PP10", "The inverse-trace term is given by", "with the same substitution.", "apply_lemma",
         "Inverse-trace term from the inverse Wishart mean.", "Inverse-trace term")
d = step("PP10", "For the mean term, independence gives", "=\\frac{d}{n-d-2}.\n\\]", "algebraic_manipulation",
         "Mean term by independence of $\\bar Y$ and $\\hat S_n$.", "Mean term")
e_ = step("PP10", "As in the centered case, it remains to show", "for all $x>d+2$.", "setup",
          "Reduce monotonicity to $g_d'<0$.", "Reduce to derivative")
f_ = step("PP10", "Differentiating:", "{(x-d-2)^2}.\n\\]", "algebraic_manipulation",
          "Compute $g_d'$.", "Differentiate")
g_ = step("PP10", "By \\eqref{eq:trigamma_upper_simple}, $\\frac12", "\\end{align*}", "bound_estimate",
          "Trigamma upper bound gives $g_d'<0$.", "Bound the derivative")
PP10_s = (a,)
edge(a, b, conf=0.75); edge(b, d, conf=0.7); edge(f_, g_, conf=0.85); edge(e_, g_, conf=0.7)
# PP12 (Theorem 1.3)
# (spans of PP12 set explicitly below)
def step_raw(parent, st, subclass, short, name, conf=0.75):
    psp[0] += 1
    sid = f"PSP{psp[0]}"
    order = 1 + sum(1 for n in nodes if n.get("parent_id") == parent)
    nodes.append({"id": sid, "type": "proof_step", "parent_id": parent, "step_order": order,
                  "name": name, "statement": st, "statement_short": short, "subclass": subclass,
                  "confidence": conf, "origin": "paper",
                  "section": next(n["section"] for n in nodes if n["id"] == parent)})
    return sid
lo = F["F42"]["start"]
a = step_raw("PP12", ws(SRC[SRC.index("For fixed shape", lo):SRC.index("Let $S=\\sum_i X_i", lo)]),
             "algebraic_manipulation", "Closed-form KL between Gamma laws with the same shape.", "Gamma KL formula")
b = step_raw("PP12", sp("Let $S=\\sum_i X_i", "-\\log(n\\alpha)$.", lo), "apply_lemma",
             "$\\hat\\theta_n$ is Gamma; its log-moment gives the first term.", "Log term")
c = step_raw("PP12", sp("Lemma~\\ref{lem:gamma_inverse} gives (for $n\\alpha>1$)", "{n\\alpha-1}.\n\\]", lo), "apply_lemma",
             "Reciprocal moment gives the second term.", "Reciprocal term")
d = step_raw("PP12", sp("Monotonicity follows by differentiating", "{(t-1)^2}\\Big).\n\\]", lo), "algebraic_manipulation",
             "Define $h$ and differentiate in $t=n\\alpha$.", "Differentiate")
e_ = step_raw("PP12", sp("By \\eqref{eq:trigamma_upper_simple}, $\\psi_1(t)<", "implying the result.", lo), "conclude",
              "Trigamma upper bound gives $h'<0$.", "Conclude")
edge(a, b, conf=0.8); edge(a, c, conf=0.8); edge(d, e_, conf=0.85)
# PP15 (f_d)
lo = F["F47"]["start"]
a = step_raw("PP15", sp("Fix $x>d+1$.", "\\end{align*}", lo), "algebraic_manipulation",
             "Laplace form of each trigamma term.", "Trigamma terms")
b = step_raw("PP15", sp("Summing over $j=1,\\dots,d$", "\\frac{e^{dt}-1}{e^t-1}\\,dt.\n\\]", lo), "algebraic_manipulation",
             "Sum the geometric series over $j$.", "Sum over j")
c = step_raw("PP15", sp("Substituting these representations into", "\\qquad t>0.\n\\end{equation}", lo), "introduce_variable",
             "Obtain $-f_d'$ as the Laplace transform of the kernel $B_d$.", "Kernel B_d")
d = step_raw("PP15", sp("The integral in \\eqref{eq:laplace_kernel_fd} is absolutely convergent", "since $x>d+1$.", lo), "bound_estimate",
             "Absolute convergence for $x>d+1$.", "Convergence")
e_ = step_raw("PP15", sp("It remains to show $B_d(t)>0$", "\\sum_{k=1}^d e^{kt}.\n\\]", lo), "bound_estimate",
              "Bound $B_d$ below by $F_d$ using $2t/(1-e^{-2t})\\le e^t$.", "Lower bound F_d")
f_ = step_raw("PP15", sp("Now $F_d(0)=0$, and differentiating gives", "for all $t>0$.\n\\end{proof}", lo).replace(" \\end{proof}", ""),
              "conclude", "$F_d(0)=0$ and $F_d'>0$ give $B_d\\ge F_d>0$.", "Positivity")
edge(a, b, conf=0.85); edge(b, c, conf=0.85); edge(c, d, conf=0.8); edge(c, e_, conf=0.85); edge(e_, f_, conf=0.85)
# PP16 (g_d)
lo = F["F51"]["start"]
a = step_raw("PP16", sp("Recall that for $x>d+2$ we have", "{(x-d-2)^2}.\n\\]", lo), "setup",
             "Recall $g_d'$.", "Recall derivative")
b = step_raw("PP16", sp("Fix $x>d+2$.", "{1-e^{-2t}}\\,dt.\n\\]", lo), "algebraic_manipulation",
             "Laplace form of each trigamma term.", "Trigamma terms")
c = step_raw("PP16", sp("Summing over $j=1,\\dots,d$ yields", "{e^t-1}\\,dt.\n\\]", lo), "algebraic_manipulation",
             "Sum over $j$.", "Sum over j")
d = step_raw("PP16", sp("Substituting into\n\\[\n-g_d'(x)", "absolutely convergent for $x>d+2$.", lo), "introduce_variable",
             "Obtain $-g_d'$ as the Laplace transform of $\\widetilde B_d$.", "Kernel tilde B_d")
e_ = step_raw("PP16", sp("We now show $\\widetilde B_d(t)>0$", "for all $t>0$.\n\\end{proof}", lo).replace(" \\end{proof}", ""),
              "bound_estimate", "Lower bound $\\widetilde F_d$ with $\\widetilde F_d(0)=0$ and $\\widetilde F_d'>0$.", "Positivity")
edge(a, d, conf=0.8); edge(b, c, conf=0.85); edge(c, d, conf=0.85); edge(d, e_, conf=0.85)
# PP17 (h_alpha)
lo = F["F53"]["start"]
a = step_raw("PP17", sp("For $t:=n\\alpha$, the expected forward KL risk equals", "for $t\\le 1$).", lo), "setup",
             "Recall the Gamma risk as $\\alpha h(t)$.", "Recall risk")
b = step_raw("PP17", sp("Differentiating,", "{(t-1)^2}.\n\\]", lo), "algebraic_manipulation",
             "Compute $h'$.", "Differentiate")
c = step_raw("PP17", sp("Using \\eqref{eq:laplace-1}, \\eqref{eq:laplace-2}, \\eqref{eq:laplace-3} with $w=1$", "\\end{equation}", lo),
             "introduce_variable", "Laplace form of $-h'$ with kernel $\\breve B$.", "Kernel")
d = step_raw("PP17", sp("To see that $\\breve B(s)>0$", "for all $s>0$ as desired.", lo), "bound_estimate",
             "Positivity of $\\breve B$ via $u=e^s$ and a monotone auxiliary function.", "Positivity")
edge(a, b, conf=0.8); edge(b, c, conf=0.85); edge(c, d, conf=0.85)
# PP14 (reduction of Theorem 1.4)
lo = POS["PP14"]
a = step_raw("PP14", sp("We now prove Theorem~\\ref{thm:complete-monotone}, proceeding", "as in \\eqref{eq:laplace-formula}.", lo), "setup",
             "Plan: show $-f_d',-g_d',-h_\\alpha'$ are Laplace transforms of positive kernels.", "Plan")
b = step_raw("PP14", sp("This implies they are completely monotone", "non-negativity of KL divergence.)", lo), "other",
             "Complete monotonicity of the derivatives plus non-negativity gives complete monotonicity of $f_d,g_d,h_\\alpha$.", "Lift to the functions")
c = step_raw("PP14", sp("This yields Theorem~\\ref{thm:complete-monotone} by again applying", "{lax2014functional}).", lo), "conclude",
             "Bernstein's theorem gives the Laplace representation.", "Conclude by Bernstein")
edge(a, b, conf=0.8); edge(b, c, conf=0.85)
# PP18 (Lemma 5.1)
lo = F["F56"]["start"]
a = step_raw("PP18", sp("Let \n\\[\n\\bar Z_n^{(-i)}", "independent of all $Z_j$.", lo), "introduce_variable",
             "Introduce leave-one-out means and a uniform random index $I$.", "Leave-one-out means")
b = step_raw("PP18", sp("Then $\\mathbb E[\\bar Z_n^{(-I)}", "=\\bar Z_{n+1}$.", lo), "other",
             "The leave-one-out mean averages to $\\bar Z_{n+1}$.", "Conditional mean")
c = step_raw("PP18", sp("Jensen gives", "Z_1,\\dots,Z_{n+1}].\n\\]", lo), "bound_estimate",
             "Conditional Jensen inequality.", "Jensen")
d = step_raw("PP18", sp("Taking outer expectations yields the claim", "for each $j$.", lo), "conclude",
             "Each leave-one-out mean is distributed as $\\bar Z_n$.", "Conclude")
edge(a, b, conf=0.8); edge(b, c, conf=0.85); edge(c, d, conf=0.85)
# PP19 (Prop 5.2)
lo = F["F58"]["start"]
a = step_raw("PP19", sp("We compute directly by expanding the log-density ratio.", "+A(\\theta_\\ast).\n\\]", lo), "algebraic_manipulation",
             "Expand the log-density ratio.", "Expand")
b = step_raw("PP19", sp("By Legendre duality", "which is clearly convex.", lo), "invoke_identity",
             "Substitute the Legendre duality identities.", "Legendre duality")
edge(a, b, conf=0.85)
# PP20 (Prop 1.5)
lo = F["F59"]["start"]
a = step_raw("PP20", sp("By Proposition~\\ref{prop:reverseKL_bregman},", "depend on $\\mu$ only linearly).", lo), "apply_lemma",
             "Reverse KL as a convex function $\\phi$ of $\\bar T_n$.", "Bregman form")
b = step_raw("PP20", sp("Now $\\bar T_n=\\frac1n", "exactly as in Lemma~\\ref{lem:convex_mean_general}.", lo), "apply_lemma",
             "Apply the convex-order lemma to $Z_i=T(X_i)$.", "Convex order")
edge(a, b, conf=0.85)
# PP21 (Prop 1.6)
lo = F["F60"]["start"]
a = step_raw("PP21", sp("As before we reduce to the identity-covariance case", "\\mathcal N(0,I_d)\\big).\n\\]", lo), "setup",
             "Reduce to identity covariance by coordinate change.", "Whitening")
b = step_raw("PP21", sp("The Gaussian KL formula gives", "-\\log\\det(\\widehat S_n)\\Big).\n\\]", lo), "invoke_identity",
             "Gaussian KL formula.", "Gaussian KL")
c = step_raw("PP21", sp("Let $W:=\\sum_{i=1}^n Y_iY_i^\\top$", "-d\\log n\\Big).\n\\]", lo), "algebraic_manipulation",
             "The trace term vanishes in expectation.", "Trace term cancels")
d = step_raw("PP21", sp("Applying Proposition~\\ref{prop:ElogdetW} yields", "the expectation is $+\\infty$.", lo), "apply_lemma",
             "Wishart log-determinant gives $r_d(n)/2$; infinite for $n<d$.", "Closed form")
e_ = step_raw("PP21", sp("For monotonicity, differentiate", "for all integers $n\\ge d$.", lo), "conclude",
              "Trigamma lower bound gives $r_d'<0$.", "Monotonicity")
edge(a, b, conf=0.8); edge(b, c, conf=0.85); edge(c, d, conf=0.85); edge(d, e_, conf=0.8)
# PP22 (Prop 1.7)
lo = F["F62"]["start"]
a = step_raw("PP22", sp("Again we use the coordinate change", "independent of $(\\mu_*,\\Sigma_*)$.", lo), "setup",
             "Whiten and write the reverse KL in isotropic coordinates.", "Whitening")
b = step_raw("PP22", sp("Let \n\\[\nW:=\\sum", "-d\\log n\\Big).\n\\]", lo), "algebraic_manipulation",
             "Centered scatter is Wishart$(n-1)$; trace and mean terms cancel in expectation.", "Cancellation")
c = step_raw("PP22", sp("Applying Proposition~\\ref{prop:ElogdetW} with $n$ replaced by $n-1$", "concluding the proof.", lo), "conclude",
             "Get $r_d(n-1)/2$, decreasing by Proposition 1.6.", "Conclude")
edge(a, b, conf=0.8); edge(b, c, conf=0.85)

# ============================ edges ============================
T, N, I = "term", "named", "inferred"
# intro
edge("DP1", "DP2", conf=0.8, basis=T); edge("DP1", "DP3", conf=0.8, basis=T); edge("DP2", "DP3", conf=0.8, basis=T)
edge("DP3", "OpenP2", conf=0.8, basis=T)
edge("TP5", "OpenP2", conf=0.7, basis=I, mention=True)
edge("OpenP2", "TP1", "resolves", 0.9, N)
edge("OpenP3", "TP2", "resolves", 0.8, I)
for t in ("TP1", "TP2", "TP3", "PrP1"):
    edge("OpenP1", t, "resolves", 0.65, I)
# setting
edge("DP4", "DP5", conf=0.8, basis=T); edge("DP4", "DP7", conf=0.8, basis=T)
edge("DP5", "AssumP1", conf=0.8, basis=T); edge("DP5", "DP7", conf=0.8, basis=T)
edge("DP6", "DP7", conf=0.85, basis=T); edge("DP6", "RP2", conf=0.8, basis=T)
edge("DP7", "DP8", conf=0.85, basis=T); edge("DP7", "DP11", conf=0.75, basis=T); edge("DP7", "DP14", conf=0.75, basis=T)
for t in ("DP11", "DP14", "TP3", "PrP2", "PrP3", "LP4", "LP5", "PrP6", "DP29", "DP30"):
    edge("DP6", t, conf=0.75, basis=T)
edge("DP8", "RP5", conf=0.75, basis=T); edge("DP8", "ClP2", conf=0.7, basis=T); edge("DP8", "TP8", conf=0.7, basis=T)
edge("DP9", "DP10", conf=0.8, basis=T); edge("DP9", "DP11", conf=0.8, basis=T)
edge("DP10", "DP11", conf=0.85, basis=T); edge("DP10", "LP4", conf=0.8, basis=T); edge("DP10", "PrP2", conf=0.75, basis=T)
edge("DP11", "TP1", conf=0.85, basis=T); edge("DP11", "LP4", conf=0.85, basis=T); edge("DP11", "ClP1", conf=0.8, basis=T)
edge("DP11", "RP6", conf=0.75, basis=T)
edge("DP12", "DP13", conf=0.8, basis=T); edge("DP12", "DP14", conf=0.8, basis=T)
edge("DP13", "DP14", conf=0.85, basis=T); edge("DP13", "LP5", conf=0.8, basis=T); edge("DP13", "PrP3", conf=0.7, basis=T)
edge("DP14", "TP2", conf=0.85, basis=T); edge("DP14", "LP5", conf=0.85, basis=T)
edge("DP15", "TP3", conf=0.8, basis=T); edge("ClP4", "TP3", conf=0.75, basis=T)
edge("ClP4", "PP12", conf=0.8, basis=T)
# special functions
edge("DP20", "DP21", conf=0.85, basis=T); edge("DP20", "DP22", conf=0.8, basis=T)
for t in ("TP2", "TP3", "PrP2", "PrP3", "EP6", "LP1", "LP2", "LP9", "PrP4"):
    edge("DP21", t, conf=0.8, basis=T)
for t in ("DP23", "LP2", "LP3", "DP15", "TP3", "ClP4", "PP12"):
    edge("DP22", t, conf=0.8, basis=T)
edge("DP23", "ClP3", conf=0.85, basis=T)
for t in ("LP2", "LP3", "LP6", "LP7"):
    edge("DP23", t, conf=0.8, basis=T)
edge("ClP3", "PP6", conf=0.7, basis=I)
for t in ("LP6", "PrP4", "LP7", "PrP5", "LP8", "PP8", "PP21"):
    edge("DP24", t, conf=0.8, basis=T)
# results built on results (no \ref)
edge("PP8", "PP15", conf=0.7, basis=I)       # -f_d' formula derived in PP8
edge("PP10", "PP16", conf=0.75, basis=N)     # "Recall that ... g_d'(x)"
edge("PP12", "PP17", conf=0.7, basis=I)      # risk alpha*h(t) from the proof of Theorem 1.3
edge("TP1", "TP4", conf=0.85, basis=T); edge("TP2", "TP4", conf=0.85, basis=T); edge("TP3", "TP4", conf=0.85, basis=T)
edge("TP1", "PP15", conf=0.8, basis=T); edge("TP2", "PP16", conf=0.8, basis=T); edge("TP3", "PP17", conf=0.8, basis=T)
edge("DP16", "PP1", conf=0.8, basis=T)
edge("DP16", "PP14", conf=0.8, basis=T); edge("DP25", "PP14", conf=0.85, basis=T)
edge("DP25", "TP6", conf=0.7, basis=T)
edge("TP6", "PP14", conf=0.85, basis=N)
edge("DP6", "PP14", conf=0.7, basis=N)       # "non-negativity of KL divergence"
edge("TP4", "ClP1", conf=0.8, basis=N)
edge("ClP1", "RP5", conf=0.8, basis=I); edge("ClP1", "RP6", conf=0.8, basis=I)
edge("TP3", "RP4", conf=0.8, basis=I)
edge("TP7", "PrP1", "generalizes", 0.8, N)
edge("DP17", "DP18", conf=0.85, basis=T); edge("DP17", "DP19", conf=0.8, basis=T); edge("DP17", "PrP1", conf=0.85, basis=T)
edge("DP18", "PrP1", conf=0.85, basis=T)
edge("DP19", "PrP1", conf=0.85, basis=T); edge("DP19", "ClP5", conf=0.8, basis=T); edge("DP19", "PP20", conf=0.8, basis=T)
edge("DP28", "PrP1", conf=0.75, basis=T)
edge("PrP1", "RP7", conf=0.8, basis="named", mention=True)
edge("DP15", "RP4", conf=0.7, basis=T); edge("DP18", "DP26", conf=0.8, basis=T); edge("DP26", "PP19", conf=0.8, basis=T)
edge("PrP1", "PrP2", "specializes", 0.7, N); edge("PrP1", "PrP3", "specializes", 0.7, N)
edge("TP2", "ClP2", conf=0.75, basis=N)
edge("DP26", "DP27", conf=0.85, basis=T); edge("DP26", "DP28", conf=0.85, basis=T); edge("DP26", "PrP6", conf=0.85, basis=T)
edge("DP27", "DP28", conf=0.8, basis=T); edge("DP28", "PrP6", conf=0.85, basis=T); edge("DP27", "PrP6", conf=0.8, basis=T)
edge("DP26", "ClP5", conf=0.8, basis=T)
edge("ClP5", "PP20", conf=0.8, basis=I)
edge("DP28", "PP20", conf=0.8, basis=T)
edge("DP29", "PP21", conf=0.85, basis=T); edge("DP30", "PP22", conf=0.85, basis=T)
edge("LP4", "PP21", conf=0.75, basis=I)     # "As before we reduce ... by coordinate change"
edge("LP5", "PP22", conf=0.75, basis=I)     # "Again we use the coordinate change"
edge("DP10", "PP21", conf=0.75, basis=T); edge("DP13", "PP22", conf=0.75, basis=T)
edge("DP13", "PP10", conf=0.7, basis=T); edge("DP10", "PP8", conf=0.7, basis=T)
edge("DP4", "RP2", conf=0.75, basis=T)
for t in ("RP2", "PrP1", "ClP5", "ClP4", "TP3"):
    edge("DP5", t, conf=0.75, basis=T)
edge("DP10", "PP4", conf=0.75, basis=T); edge("DP10", "DP29", conf=0.8, basis=T)
# \eqref mentions: the proof that establishes an equation names it
mention("EP11", "DP14")
for s_, t_ in (("EP7", PP2_s[0]), ("EP8", PP2_s[1]), ("EP10", PP4_s[2]), ("EP1", PP8_s[0]), ("EP2", PP10_s[0])):
    mention(s_, t_)
mention("EP1", "PP8"); mention("EP2", "PP10"); mention("EP10", "PP4"); mention("EP12", "PP11")
mention("EP7", "PP2"); mention("EP8", "PP2")
edge("PP11", "ClP4", "proves", 0.85, N)
edge("PP1", "TP4", "proves", 0.75, I)
edge("PP14", "TP4", "proves", 0.75, N)

graph = {
    "metadata": {
        "title": "On Learning-Curve Monotonicity for Maximum Likelihood Estimators",
        "arxiv_id": "2512.10220", "authors": ["Mark Sellke", "Steven Yin"], "year": 2025,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": 0,
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["TP4", "PP1", "PP14", "PP15", "PP16", "PP17"],
             "note": "Theorem 1.4 is proved in pieces: its 'in particular' part by one prose sentence (PP1), the reduction to kernel positivity by a prose paragraph (PP14), and one proof per function (PP15-PP17). No node relies on a single part, so no part claims were made; all five proofs point to TP4."},
            {"category": "not_extracted", "nodes": ["PP15", "PP16", "PP17", "TP1", "TP2", "TP3"],
             "note": "Section 4 says it finishes the proofs of Theorems 1.1-1.3 'in a different way'. No alternative proves edges into TP1-TP3 were drawn: TP4 uses f_d, g_d, h_alpha defined in TP1-TP3, so such edges would close a cycle through TP4."},
            {"category": "type_uncertain", "nodes": ["LP3", "LP10"],
             "note": "Both are proved in the paper. LP3 is a standard uncited Gamma fact and LP10 is attributed to Marshall-Proschan and Doob, so both are external with paper proofs; paper origin was the alternative."},
            {"category": "type_uncertain", "nodes": ["DP19"],
             "note": "The sentence defining the sufficient-statistic mean also announces Proposition 1.5 ('yields the following'). It is kept as a definition, not a proof sketch."},
            {"category": "type_uncertain", "nodes": ["DP16"],
             "note": "The sentence with the numbered Laplace form (3) introduces the representation and the measure mu that Theorem 1.4 refers to. It is a definition with the equation nested, not a result."},
            {"category": "boundary_uncertain", "nodes": ["OpenP1", "OpenP2"],
             "note": "The open questions are quotations typeset in center/parbox blocks. Each node runs from the introducing sentence through the end of the quoted block."},
            {"category": "not_extracted", "nodes": [],
             "note": "Left out: the Statement on AI Assistance (no mathematics), the related-work narrative, 'Fix a dimension d>=1' (re-declared in every theorem) and discussion sentences such as the remark that both Gaussian settings reduce to the isotropic case."},
        ],
        "extraction_comment": "The paper states that all of its results were derived by variants of GPT-5.2 Pro and that the human authors verified and transcribed them.",
    },
    "nodes": nodes, "edges": edges,
}
for n in nodes:                    # the flat lists hold every span of the parts
    for p_ in n.get("parts", []):
        for k in ("assumptions", "conclusions"):
            for x in p_.get(k, []):
                if x not in n.setdefault(k, []):
                    n[k].append(x)
graph["metadata"]["rigor_nonformal_count"] = sum(1 for n in nodes if "rigor" in n)
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
for e in report["errors"]:
    print("ERR", e)
assert not report["errors"], len(report["errors"])
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items() if k not in ("warnings", "errors")})
