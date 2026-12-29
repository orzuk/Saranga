"""Build the SARANGA v7 extraction of Ghosh & Sarkar, arXiv 2511.19960.

Nodes, types and spans were chosen by reading the prepared source; this
script only slices the chosen spans, builds the JSON and runs finalize().
"""
import json, re, sys, datetime
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/ghosh_sarkar_fdr_2025"
TEX = CASE + "/arxiv_src/arxiv_5.tex"
OUT = CASE + "/ghosh_sarkar_fdr_2025.json"
FACTS = sys.argv[1] if len(sys.argv) > 1 else \
    "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_ghosh_sarkar_fdr_2025/facts.json"

facts = json.load(open(FACTS))
SRC = facts["source"]
FACT = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: f'{s["number"]} {s["title"]}' for s in facts["sections"]}


def ws(t):
    return re.sub(r"\s+", " ", t).strip()


def span(a, b, after=None):
    """Exact source slice from the unique occurrence of a (after `after`) through b."""
    lo = SRC.find(after) if after else 0
    assert lo >= 0, after
    i = SRC.find(a, lo)
    assert i >= 0, a
    if after is None:
        assert SRC.find(a, i + 1) < 0, ("anchor not unique", a)
    j = SRC.find(b, i)
    assert j >= 0, b
    return ws(SRC[i:j + len(b)])


def section_of(text):
    pos = SRC.find(text[:40]) if False else None
    return None


def sec_at(pos):
    best = None
    for s in facts["sections"]:
        if s["inside"] is None and s["start"] <= pos:
            best = s
    return f'{best["number"]} {best["title"]}'


def pos_of(stmt):
    # locate a collapsed statement in the source (first 30 chars, collapsed)
    flat = ws(SRC)
    k = flat.find(stmt)
    assert k >= 0, stmt[:80]
    # map back roughly: find first 25 raw chars
    head = stmt.split(" ")[0]
    return k


nodes, edges = [], []
N = {}


def node(nid, typ, name, statement, sec, origin="paper", conf=1.0, **kw):
    d = dict(id=nid, type=typ, name=name, statement=statement, section=sec,
             origin=origin, confidence=conf)
    d.update(kw)
    for part in d.get("parts", []):
        for key in ("assumptions", "conclusions"):
            for x in part[key]:
                if x not in d.setdefault(key, []):
                    d[key].append(x)
    nodes.append(d)
    N[nid] = d
    return d


def env(nid, fid, typ, name, conf=1.0, **kw):
    f = FACT[fid]
    return node(nid, typ, name, f["statement"], SEC[f["section"]], conf=conf, **kw)


def E(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = dict(source=s, target=t, type=typ, confidence=conf, basis=basis)
    e.update(kw)
    edges.append(e)


def step(nid, parent, order, name, statement, sub, short, conf=0.75):
    p = N[parent]
    typ = "algorithm_step" if p["type"] in ("algorithm", "algorithm_step") else "proof_step"
    node(nid, typ, name, statement, p["section"], origin=p["origin"], conf=conf,
         parent_id=parent, step_order=order, subclass=sub, statement_short=short)


S1, S2, S3, S4, S12 = (SEC[x] for x in ("S1", "S2", "S3", "S4", "S12"))
EXT_SZ = "Sarkar & Zhang 2025 (sz2025)"
EXT_ST = "Sarkar & Tang 2022 (st2022)"

# ---------------------------------------------------------------- Section 1
node("CnjP1", "conjecture", "BH controls FDR for correlated two-sided z-tests (Benjamini's conjecture)",
     span("As \\cite{benjamini2010fdr} noted", "complete proof."), S1,
     origin="external", origin_citation="Benjamini 2010", conf=0.8,
     statement_short="The BH procedure controls the FDR for two-sided z-tests under any correlation structure; proof missing.",
     assumptions=[], conclusions=["the same holds for two-sided $z$-tests with any correlation structure"],
     tags=["false_discovery_rate", "two_sided_testing"])

# ---------------------------------------------------------------- Section 2
node("DP1", "definition", "Null hypotheses and test statistics",
     span("Consider $d$ null hypotheses", "${P}_1, \\ldots, {P}_d$."), S2, conf=0.85,
     definiendum=["$H_1, \\ldots, H_d$", "${P}_1, \\ldots, {P}_d$"])
node("AP1", "algorithm", "Step-up procedure",
     span("A general step-up procedure with critical constants", "otherwise, reject none."), S2,
     origin="external", origin_citation="standard (uncited)", conf=0.9,
     statement_short="Step-up test: sort the statistics, take the largest $i$ with $P_{(i)}\\le\\alpha_i$, reject all hypotheses up to it.",
     input=["${\\alpha}_1 \\le \\ldots \\le {\\alpha}_d$"], output=["reject $H_i$ for all $i$ such that ${P}_i \\le {P}_{(R)}$"],
     tags=["multiple_testing"])
step("ASP1", "AP1", 1, "Order the statistics", span("Order the $\\tilde{P}_i$’s as", "\\le {P}_{(d)}$"),
     "select", "Sort the statistics.", conf=0.75)
step("ASP2", "AP1", 2, "Find the step-up index R",
     span("set $R = \\max_{1 \\le i \\le d}", "\\le {\\alpha}_i \\}$"), "compute",
     "Largest $i$ whose ordered statistic is below $\\alpha_i$.", conf=0.75)
step("ASP3", "AP1", 3, "Reject",
     span("reject $H_i$ for all $i$ such that ${P}_i \\le {P}_{(R)}$", "otherwise, reject none."), "return",
     "Reject every hypothesis with statistic at most $P_{(R)}$, or none if $R$ does not exist.", conf=0.75)
node("DP2", "definition", "False discovery rate (FDR)",
     span("For this step-up test, the FDR, defined in", "can be expressed as follows."), S2,
     origin="external", origin_citation="Benjamini & Hochberg 1995", conf=0.85,
     definiendum="FDR", genus="expectation", differentia=["$E(V/\\max(R,1))$, where $V$ is the number of false rejections"])
env("LP1", "F1", "lemma", "Exact FDR formula for step-up procedures",
    origin="external", origin_citation="Sarkar 2002, 2008; also Benjamini & Yekutieli 2001",
    statement_short="Two exact expressions for the FDR of a step-up test through conditional rejection probabilities of each null given the rest.",
    assumptions=["Let $I_0 = \\{j: H_j\\; \\mbox{is true} \\}$."],
    conclusions=[FACT["F1"]["statement"][FACT["F1"]["statement"].find("\\begin{eqnarray*}"):FACT["F1"]["statement"].find("\\end{eqnarray*}") + len("\\end{eqnarray*}")]],
    tags=["false_discovery_rate", "identity"])
env("AssumP1", "F3", "assumption", "Condition 1 (left-tail positive dependence condition)",
    statement_short="For each null, $\\Pr(P_i\\le u\\mid \\cdot)/u$ is decreasing on $(0,c)$, conditioning on $P_{-i}$ (a) or on lower sets of an increasing function of $P_{-i}$ (b).",
    tags=["positive_dependence"])
node("RP1", "remark", "Condition 1 as weak concavity / left-tail stochastic dominance",
     span("The above condition is a weaker form of the concavity", "or on a set of smaller values of ${\\boldsymbol{P}}_{-i}$."), S2,
     conf=0.75, rigor="semi_formal",
     statement_short="Condition 1 is weaker than concavity of the conditional CDF; (b) is weaker than (a); it makes $P_i$ left-tail dominate $U(0,1)$.")
node("DP3", "definition", "Positive left-tail dependence under the null (PLTDN)",
     span("We refer to this property as positive left-tail dependence", "if $c=1$."), S2, conf=0.9,
     definiendum="positive left-tail dependence under the null (PLTDN)", genus="property",
     differentia=["over $(0,c)$"], tags=["positive_dependence"])
node("PP1", "proof", "Justification of the PLTDN step-up bound",
     span("These observations lead directly to the following result:", "the following result:"), S2, conf=0.65,
     statement_short="Direct: follows from Condition 1 applied to the FDR formula of Lemma 1.",
     proof_strategy=["direct"])
cl1 = span("{\\it For a stepup test based on ${P}_i$'s", "\\in (\\tilde{\\alpha}, 1]$.}")
node("ClP1", "claim", "FDR bound for BH-type step-up under PLTDN", cl1, S2, conf=0.75,
     statement_short="Under PLTDN, a step-up test with constants $i\\tilde\\alpha/d$ has FDR at most $\\sum_{i\\in I_0}\\Pr(P_i\\le\\tilde\\alpha/d)$.",
     assumptions=["critical constants ${\\alpha_i} = i \\tilde{\\alpha}/d$, $i=1,\\ldots,d$, for some fixed $\\tilde{\\alpha} \\in (0,1)$",
                  "if ${P}_i$ is PLTDN on ${\\boldsymbol{P}}_{-i}$ over $(0,c)$, for any fixed $c \\in (\\tilde{\\alpha}, 1]$"],
     conclusions=["FDR $\\le \\sum_{i \\in I_0} \\textrm{Pr} ({P}_i \\le \\tilde{\\alpha}/d)$"],
     tags=["false_discovery_rate", "bound"])
f4 = FACT["F4"]["statement"]
env("ClP2", "F4", "claim", "FDR split with stochastically smaller statistics", conf=0.9, rigor="semi_formal",
    statement_short="Replacing non-PLTDN statistics by stochastically smaller increasing functions bounds the FDR by the sum of two FDR-type expressions.",
    assumptions=["Let $\\hat{P}_i$ be stochastically smaller, increasing function of ${P}_i$, conditionally given ${\\boldsymbol{P}}_{-i}$, for some $i$."],
    conclusions=["$\\textrm{FDR} \\le \\textrm{FDR}_{\\mathcal{S}} + \\textrm{FDR}_{\\mathcal{S}^c}$"],
    tags=["false_discovery_rate", "bound"])
env("TP1", "F6", "theorem", "FDR bound for step-up tests under PLTDN with minorants", main=True,
    statement_short="If each null statistic, or a stochastically smaller increasing minorant of it, is PLTDN, the BH-type step-up FDR is at most the sum of their null probabilities at $\\tilde\\alpha/d$.",
    assumptions=["Consider a stepup test based on ${P}_i$'s and critical constants ${\\alpha_i} = i \\tilde{\\alpha}/d$, $i=1,\\ldots,d$, for some fixed $\\tilde{\\alpha} \\in (0,1)$.",
                 "Let, for each $i \\in I_0$, either ${P}_i$ is LTPDN on ${\\boldsymbol{P}}_{-i}$ over $(0,c)$, or if not, there is a stochastically smaller and increasing function of ${P}_i$, conditionally given ${\\boldsymbol{P}}_{-i}$, say $\\hat{P}_i$, which is LTPDN on ${\\boldsymbol{P}}_{-i}$ over $(0,c)$, for some $c \\in (\\tilde{\\alpha}, 1]$."],
    conclusions=["the FDR of this step-up test is bounded above by $\\sum_{i \\in I_0 \\bigcap \\mathcal{S}^{c}} \\textrm{Pr} ({P}_i \\le \\tilde{\\alpha}/d) + \\sum_{i \\in I_0 \\bigcap \\mathcal{S}} \\textrm{Pr} (\\hat{P}_i \\le \\tilde{\\alpha}/d)$"],
    tags=["false_discovery_rate", "bound"])
pp2 = span("Proof. Let us first suppose that Condition", "Thus, the theorem is proved.")
node("PP2", "proof", "Proof of Theorem 1", pp2, S2, conf=0.9, proves="TP1",
     statement_short="Direct telescoping: PLTDN makes $(r+1)^{-1}\\Pr(\\cdot\\le\\alpha_{r+1}\\mid R_{-i}\\ge r)\\le r^{-1}\\Pr(\\cdot\\le\\alpha_r\\mid R_{-i}\\ge r)$ in the second FDR expression.",
     proof_strategy=["direct", "algebraic_manipulation"])
step("PSP1", "PP2", 1, "Assume Condition 1b",
     span("Proof. Let us first suppose", "for $\\hat{P}_i$."), "setup", "Work under the weaker Condition 1b first.")
step("PSP2", "PP2", 2, "Monotone ratio given R_{-i} >= r",
     span("Since $R({\\boldsymbol{P}}_{-i})$ is decreasing", "and $r =1, \\dots, d-1$."), "bound_estimate",
     "Conditioning on the lower set $R_{-i}\\ge r$ gives the ratio inequality between consecutive critical values.")
step("PSP3", "PP2", 3, "Telescope the FDR_S expression",
     span("Using this in the second expression for FDR$_{\\mathcal{S}}$", "desired upper bound on FDR in the theorem."),
     "apply_lemma", "Insert into the second FDR$_\\mathcal S$ expression of Remark 1 to get the second term.")
step("PSP4", "PP2", 4, "First term from Lemma 1",
     span("The first  term in this upper bound", "FDR formula in Lemma \\ref{Lemma1}."),
     "apply_lemma", "Same argument on Lemma 1's second expression gives the first term.")
step("PSP5", "PP2", 5, "Condition 1a case and conclusion",
     span("The bound follows under Condition \\ref{Cond1}a as well", "Thus, the theorem is proved."),
     "conclude", "Condition 1a implies 1b, so the bound holds in both cases.")

# ---------------------------------------------------------------- Section 3
node("ProbP1", "problem", "Two-sided multiple testing of Gaussian means with FDR control",
     span("Given a $d$-dimensional random vector", "under the following two different scenarios:"), S3, conf=0.85,
     statement_short="Test $H_i:\\mu_i=0$ vs $\\mu_i\\ne0$ for $X\\sim N_d(\\mu,\\eta^2\\Sigma)$ with known $\\Sigma$, controlling the FDR.",
     tags=["multiple_testing", "two_sided_testing"])
node("DP4", "definition", "Setting 1 (known variance, two-sided z-tests)",
     span("\\textbf{\\hypertarget{Setting1}{Setting 1} (Known $\\eta^2$).}", "of the $\\chi_1^2$ distribution."), S3, conf=0.85,
     definiendum=["Setting 1", "$P_i$", "$\\Psi_1$", "$\\bar{\\Psi}_1$"],
     statement_short="Known $\\eta^2$: standardise, $P_i=\\bar\\Psi_1(X_i^2)$ with $\\Psi_1$ the $\\chi^2_1$ CDF.")
node("DP5", "definition", "Setting 2 (unknown variance, two-sided t-tests)",
     span("\\textbf{\\hypertarget{Setting2}{Setting 2} (Unknown $\\eta^2$).}", "of the $F_{1, \\nu}/\\nu$ distribution."), S3, conf=0.85,
     definiendum=["Setting 2", "$V$", "$T_i$", "$\\Psi_{1,\\nu}$"],
     statement_short="Unknown $\\eta^2$ with independent $V\\sim\\eta^2\\chi^2_\\nu$: $T_i=X_i/\\sqrt V$, $P_i=\\bar\\Psi_{1,\\nu}(T_i^2)$.")
node("AP2", "algorithm", "Shifted BH procedures (SBH1, SBH2)",
     span("Their approach shifts each $p$-value to the left", "subject to controlling the FDR at $\\alpha$."), S3,
     origin="external", origin_citation=EXT_SZ, conf=0.75,
     statement_short="Shift each two-sided p-value left by rescaling its chi-square statistic by $1/\\delta_i$, then run BH-type step-up with $\\tilde\\alpha$ chosen from the correlation matrix.",
     input=["the correlation matrix"], tags=["multiple_testing", "shifted_pvalues"])
step("ASP4", "AP2", 1, "Shift p-values", "shifts each $p$-value to the left", "compute", "Shift each p-value leftwards.", conf=0.7)
step("ASP5", "AP2", 2, "Step-up on shifted values",
     span("then applies a step-up test to the shifted values", "$i = 1, \\ldots, d$"), "call",
     "Run the step-up test with constants $i\\tilde\\alpha/d$.", conf=0.7)
node("DP6", "definition", "SBH1 shift: one minus squared multiple correlation",
     span("In SBH1, $\\delta_i$ is set to $\\tau_i := 1 - R_i^2$", "(X_1, \\ldots, X_d)\\setminus\\{X_i\\}$."), S3,
     origin="external", origin_citation=EXT_SZ, conf=0.85,
     definiendum=["$\\tau_i$", "$R_i^2$"],
     statement_short="$\\tau_i=1-R_i^2$, with $R_i^2$ the squared multiple correlation of $X_i$ on $X_{-i}$.")
node("DP7", "definition", "SBH2 shift: common tau below the smallest eigenvalue",
     span("In SBH2, $\\delta_i = \\tau$ is used for all $i$", "of the correlation matrix $\\boldsymbol{\\Sigma}$."), S3,
     origin="external", origin_citation=EXT_SZ, conf=0.85,
     definiendum=["SBH2", "$\\lambda_{\\min}(\\boldsymbol{\\Sigma})$"])
node("DP8", "definition", "Generalized shifted p-values",
     span("Specifically, we extend their work by considering the following general form", "suitable increasing stochastic minorants of these statistics."), S3,
     conf=0.85, definiendum="$\\tilde{P}_i$",
     statement_short="$\\tilde P_i$ rescales the chi-square (or $F$) statistic of $P_i$ by a common $1/\\tau$.")
env("EP1", "F8", "equation", "GSBH shifted p-values (1)")
node("ClP3", "claim", "Conditional distribution of X_i^2 given X_{-i}",
     span("For each $i \\in I_0$\n$$X_i^2", "the non-centrality parameter $\\lambda$."),
     S3, origin="external", origin_citation="standard (uncited)", conf=0.75,
     statement_short="Given the other coordinates, $X_i^2$ is $\\tau_i$ times a noncentral $\\chi^2_1$ with noncentrality from the regression of $X_i$ on $X_{-i}$.",
     assumptions=["For each $i \\in I_0$"],
     conclusions=["$$X_i^2~\\mid \\boldsymbol{X}_{-i} \\sim \\tau_i{\\chi^{\\prime}}_{1}^{2}(\\lambda_i(\\boldsymbol{X}_{-i})), \\mbox{where} \\; \\lambda_i \\left (\\boldsymbol{X}_{-i} \\right ) = [\\boldsymbol{\\sigma}_{-i,i}^{\\prime}\\boldsymbol{\\Sigma}_{-i,i}^{-1}(\\boldsymbol{X}_{-i}- \\boldsymbol{\\mu}_{-i})]^2/\\tau_i,$$"],
     tags=["gaussian", "noncentral_chi_squared"])
env("LP2", "F9", "lemma", "PLTDN of the SBH1-shifted p-values",
    statement_short="Shifting by $\\tau_i$ makes each $\\ddot P_i$ PLTDN: Condition 1a in Setting 1 and 1b in Setting 2.",
    assumptions=[FACT["F9"]["statement"].split("The $\\ddot{P}_i$'s")[0].strip()],
    conclusions=["The $\\ddot{P}_i$'s are LTPDN, with Condition \\ref{Cond1}a satisfied in Setting 1 and Condition \\ref{Cond1}b satisfied in Setting 2."],
    tags=["positive_dependence"])
node("DP9", "definition", "Unified notation Psi",
     span("Let us use, for notational convenience, $\\Psi$", "$\\Psi_{1,\\nu}$ in Setting 2."), S3, conf=0.85,
     definiendum="$\\Psi$")
node("DP10", "definition", "Transformation phi_i from ddot P_i to tilde P_i",
     span("We note that $$\\tilde{P}_i = \\varphi_i(\\ddot{P})", ":(0,1) \\to(0,1).$$"), S3, conf=0.8,
     definiendum="$\\varphi_i$")
node("ClP4", "claim", "Shape of phi_i (monotone, convex/concave)",
     span("The function $\\varphi_i$ is increasing, satisfies", "concave when $\\tau_i < \\tau$."), S3, conf=0.75,
     assumptions=[], conclusions=["The function $\\varphi_i$ is increasing, satisfies $\\varphi_i(0)=0$ and $\\varphi_i(1)=1$",
                                  "is convex when $\\tau_i\\ge \\tau$ and concave when $\\tau_i < \\tau$"],
     parts=[{"assumptions": ["$\\tau_i\\ge \\tau$"], "conclusions": ["is convex"]},
            {"assumptions": ["$\\tau_i < \\tau$"], "conclusions": ["concave"]}])
node("PP3", "proof", "Case 1 argument (tau_i >= tau)",
     span("\\noindent {\\bf Case 1: $\\tau_i \\ge \\tau$}.", "The same conclusion holds under Condition~\\ref{Cond1}b."), S3, conf=0.75,
     statement_short="Factor $\\Pr(\\tilde P_i\\le u\\mid\\cdot)/u$ as the PLTDN ratio of $\\ddot P_i$ at $\\varphi_i^{-1}(u)$ times the decreasing $\\varphi_i^{-1}(u)/u$.",
     proof_strategy=["direct", "algebraic_manipulation"])
node("ClP5", "claim", "PLTDN of tilde P_i when tau_i >= tau",
     span("Hence, $\\tilde{P}_i$ has the PLTDN property", "when $\\tau_i \\ge \\tau$."), S3, conf=0.8,
     assumptions=["when $\\tau_i \\ge \\tau$"],
     conclusions=["$\\tilde{P}_i$ has the PLTDN property on $\\boldsymbol{P}_{-i}$ for all $i \\in I_0$"])
node("PP4", "proof", "Case 2 argument (tau_i < tau)",
     span("\\noindent {\\bf Case 2: $\\tau_i < \\tau$}.", "due to the PLTDN property of $\\ddot{P}_i$ on $\\boldsymbol{P}_{-i}$."), S3, conf=0.75,
     statement_short="Convexity of $\\varphi_i^{-1}$ bounds it by the chord through $\\tilde\\alpha$, giving a linear minorant that inherits PLTDN from $\\ddot P_i$.",
     proof_strategy=["direct"])
node("ClP6", "claim", "PLTDN minorant hat P_i when tau_i < tau",
     span("Thus, we have $\\hat{P}_i = \\tilde{\\alpha}\\ddot{P}_i/\\varphi_i^{-1}(\\tilde{\\alpha})$", "which possesses the PLTDN property."), S3, conf=0.8,
     assumptions=[], conclusions=["$\\hat{P}_i = \\tilde{\\alpha}\\ddot{P}_i/\\varphi_i^{-1}(\\tilde{\\alpha})$, a minorant of $\\tilde{P}_i$, which possesses the PLTDN property"])
node("PP5", "proof", "Derivation of the null probabilities (2)",
     span("Now, since  $$\\tilde{P}_i = \\bar{\\Psi}", "we have the following results:"), S3, conf=0.7,
     statement_short="Direct computation from the marginal null law $\\Pr(\\ddot P_i\\le u)=\\bar\\Psi(\\tau_i\\bar\\Psi^{-1}(u))$.",
     proof_strategy=["direct", "algebraic_manipulation"])
node("ClP7", "claim", "Null distributions of tilde P_i and hat P_i",
     span("For each $i \\in I_0$,\n\\begin{eqnarray}\n\\label{GSBH probabilities}", "\\end{eqnarray}").replace("\\label{GSBH probabilities} ", "") if False else
     ws("For each $i \\in I_0$,\n" + SRC[FACT["F13"]["outer_start"]:FACT["F13"]["outer_end"]]).replace("\\label{GSBH probabilities} ", ""),
     S3, conf=0.75,
     statement_short="Closed-form null CDFs: $\\bar\\Psi(\\tau\\bar\\Psi^{-1}(u))$ for $\\tilde P_i$ when $\\tau_i\\ge\\tau$, and a rescaled form for $\\hat P_i$ when $\\tau_i<\\tau$.",
     assumptions=["For each $i \\in I_0$,"], conclusions=[FACT["F13"]["statement"]], tags=["identity"])
env("EP2", "F13", "equation", "GSBH null probabilities (2)")
env("DP11", "F14", "definition", "Generalized Shifted BH (GSBH)",
    definiendum="Generalized Shifted BH (GSBH)", genus="A step-up test",
    differentia=["based on the $\\tilde{P}_i$'s in \\ref{GSBH pvalues}", "critical constants ${\\alpha_i} = i H^{-1}(\\alpha/d)$, $i=1,\\ldots, d$"],
    statement_short="Step-up on the $\\tau$-shifted p-values with constants $iH^{-1}(\\alpha/d)$, $H$ the average null CDF of the shifted statistics or their minorants.")
env("TP2", "F16", "theorem", "GSBH controls the FDR", main=True,
    assumptions=[], conclusions=["The GSBH controls the FDR at $\\alpha$."], tags=["false_discovery_rate"])
node("PP6", "proof", "Proof of Theorem 2",
     span("The theorem follows upon using the results in \\ref{GSBH probabilities}", "noting that FDR $\\le dH(\\tilde{\\alpha}/d)$."), S3, conf=0.8,
     proves="TP2", statement_short="Plug (2) with $\\tilde\\alpha=dH^{-1}(\\alpha/d)$ into Theorem 1; the bound equals $dH(\\tilde\\alpha/d)=\\alpha$.",
     proof_strategy=["direct"])
env("RP2", "F17", "remark", "GSBH family, SBH1/SBH2 as special cases, GSBH1-GSBH6",
    statement_short="SBH1 is a modified GSBH and SBH2 a special case; new SBH2 takes $\\tau=\\lambda_{\\min}$; GSBH1-6 use min, max, median, mean, geometric and harmonic mean of the $\\tau_i$.")

# ---------------------------------------------------------------- Section 4
node("DP12", "definition", "Gaussian linear model",
     span("Consider the linear model: $\\boldsymbol{Y}", "with some unknown variance $\\eta^2$."), S4, conf=0.85,
     origin="external", origin_citation="standard (uncited)",
     definiendum=["$\\boldsymbol{Y}$", "$\\boldsymbol{X}$", "$\\boldsymbol{\\beta}$", "$\\boldsymbol{\\epsilon}$", "$\\eta^2$"])
node("ProbP2", "problem", "FDR-controlled variable selection as multiple testing",
     span("We formulate variable selection as a multiple hypothesis testing problem.", "are selected as relevant predictors."), S4, conf=0.8,
     statement_short="Select predictors by testing $H_i:\\beta_i=0$ two-sided for all $i$, rejecting with FDR control.",
     tags=["variable_selection", "multiple_testing"])
node("DP13", "definition", "OLS estimator",
     span("The ordinary least squares (OLS) estimator of", "$\\boldsymbol{A} = \\boldsymbol{X}^{\\prime}\\boldsymbol{X}$."), S4, conf=0.85,
     origin="external", origin_citation="standard (uncited)", definiendum=["$\\hat{\\boldsymbol{\\beta}}$", "$\\boldsymbol{A}$"])
node("ClP8", "claim", "Distribution of the OLS estimator",
     span("Under the model assumptions, $\\hat{\\boldsymbol{\\beta}} \\sim", "\\boldsymbol{A}^{-1})$."), S4, conf=0.75,
     origin="external", origin_citation="standard (uncited)",
     assumptions=["Under the model assumptions"], conclusions=["$\\hat{\\boldsymbol{\\beta}} \\sim N_d(\\boldsymbol{\\beta}, \\eta^2 \\boldsymbol{A}^{-1})$"])
node("ClP9", "claim", "Residual variance estimator: independence and scaled chi-square law",
     span("Furthermore, the estimator of $\\eta^2$", "$\\nu = n-d$."), S4, conf=0.75,
     origin="external", origin_citation="standard (uncited)",
     assumptions=[], conclusions=["is independent of $\\hat{\\boldsymbol{\\beta}}$", "follows a scaled chi-squared distribution: $\\hat{\\eta}^2 \\sim \\eta^2 \\chi^2_{\\nu} / \\nu$, $\\nu = n-d$"])
node("DP14", "definition", "Regression p-values",
     span("When $\\eta^2$ is known (e.g., set to 1), one may use the $p$-values", "(\\boldsymbol{A}^{-1})_{ii}\\nu\\hat{\\eta}^2)$."), S4, conf=0.75,
     definiendum="regression $p$-values")
node("DP15", "definition", "Knockoff decomposition of the OLS estimator",
     span("More specifically, \\cite{st2022} decomposed the OLS estimator", "is positive definite."), S4, conf=0.8,
     origin="external", origin_citation=EXT_ST + "; knockoffs Barber & Candes 2015",
     definiendum=["$\\hat{\\bs{\\beta}}_1$", "$\\hat{\\bs{\\beta}}_2$", "$\\tilde{\\boldsymbol{X}}$", "$\\bs{D}$"],
     statement_short="Split $\\hat\\beta$ into two independent estimators built from $X\\pm\\tilde X$, with $\\tilde X$ the fixed-design knockoff matrix.")
node("ClP10", "claim", "Distributions of the two independent parts",
     span("These two independent parts of $\\hat{\\boldsymbol{\\beta}}$ are distributed as follows:", "2\\eta^2{\\bs{D}}^{-1})$."), S4, conf=0.75,
     origin="external", origin_citation=EXT_ST,
     assumptions=[], conclusions=["$\\hat{\\bs{\\beta}}_1 \\sim N_{d}({\\bs{\\beta}}, 2\\eta^2(2{\\bs{A}} - {\\bs{D}})^{-1})$", "$\\hat{\\bs{\\beta}}_2 \\sim N_{d}({\\bs{\\beta}}, 2\\eta^2{\\bs{D}}^{-1})$"])
node("DP16", "definition", "Paired p-values P^(1), P^(2)",
     span("From $\\hat{\\bs{\\beta}}_1$ and $\\hat{\\bs{\\beta}}_2$, two sets of $p$-values are constructed", "if $\\eta^2$ is unknown."), S4, conf=0.85,
     origin="external", origin_citation=EXT_ST, definiendum=["$\\bs{P}^{(1)}$", "$\\bs{P}^{(2)}$"],
     statement_short="Two-sided p-values from each of the two independent estimators, z-based for $\\eta^2=1$ and $F$-based otherwise.")
node("ClP11", "claim", "BH valid on the internally independent p-values",
     span("With $\\hat{\\bs{\\beta}}^{(2)}$ being internally independent", "with valid FDR control."), S4, conf=0.7,
     origin="external", origin_citation="Benjamini & Hochberg 1995",
     assumptions=["With $\\hat{\\bs{\\beta}}^{(2)}$ being internally independent"],
     conclusions=["the original BH method can be directly applied to $\\bs{P}^{(2)}$ with valid FDR control"])
node("AP3", "algorithm", "Bonferroni-BH (BBH) procedure",
     span("So, \\cite{st2022} proposed a two-step procedure:", "This defines the BBH procedure."), S4, conf=0.8,
     origin="external", origin_citation=EXT_ST,
     statement_short="Screen variables by Bonferroni on $P^{(1)}$ at $\\sqrt\\alpha$, then BH at $\\sqrt\\alpha$ on the matching $P^{(2)}$.",
     input=["$\\bs{P}^{(1)}$", "$\\bs{P}^{(2)}$"], tags=["variable_selection"])
step("ASP6", "AP3", 1, "Bonferroni screening",
     "first, use $\\bs{P}^{(1)}$ with a Bonferroni threshold to screen potentially important variables",
     "filter", "Screen with a Bonferroni threshold on $P^{(1)}$.", conf=0.7)
step("ASP7", "AP3", 2, "BH on screened P^(2)",
     "then apply BH to the corresponding $p$-values in $\\bs{P}^{(2)}$", "call", "Apply BH to the screened $P^{(2)}$.", conf=0.7)
node("AP4", "algorithm", "Adaptive BBH (Adapt-BBH)",
     span("\\cite{st2022} also proposed an adaptive version of BBH", "obtained from $\\boldsymbol{P}^{(2)}$."), S4, conf=0.8,
     origin="external", origin_citation=EXT_ST,
     statement_short="BBH with $P^{(2)}_i$ multiplied by an estimate $\\hat\\pi_0$ of the null proportion.")
node("ClP12", "claim", "FDR control of BBH and Adapt-BBH",
     span("The BBH and Adapt-BBH control the FDR non-asymptotically", "making $\\hat{\\eta}^2 \\approx \\eta^2$."), S4, conf=0.75,
     origin="external", origin_citation=EXT_ST,
     assumptions=[], conclusions=["control the FDR non-asymptotically when $\\eta^2 = 1$, but asymptotically when $\\nu$ is large making $\\hat{\\eta}^2 \\approx \\eta^2$"],
     parts=[{"assumptions": ["when $\\eta^2 = 1$"], "conclusions": ["control the FDR non-asymptotically"]},
            {"assumptions": ["when $\\nu$ is large making $\\hat{\\eta}^2 \\approx \\eta^2$"], "conclusions": ["asymptotically"]}])
env("DP17", "F21", "definition", "Shifted BBH (SBBH)",
    definiendum="Shifted BBH", genus="A step-up procedure",
    statement_short="Screen by $P^{(2)}\\le\\sqrt\\alpha$, then step-up on $\\tau$-shifted $P^{(1)}$ with constants $iH^{-1}(\\sqrt\\alpha/d)$.")
node("PP7", "proof", "Theorem 3 as a consequence of Theorem 2",
     span("The following result, which is a consequence of Theorem~\\ref{Theorem2}", "the FDR control property of Shifted BBH."), S4,
     conf=0.65, statement_short="Asserted as a consequence of Theorem 2 (GSBH at $\\sqrt\\alpha$ on $P^{(1)}$, independent screening at $\\sqrt\\alpha$); no argument given.",
     proof_strategy=["direct"])
env("TP3", "F22", "theorem", "FDR control of Shifted BBH", rigor="semi_formal",
    assumptions=[], conclusions=["Shifted BBH controls the FDR at level $\\alpha$ non-asymptotically when $\\eta^2=1$, and asymptotically when $\\eta^2$ is unknown and $\\nu$ is large, so that $\\hat{\\eta}^2 \\approx \\eta^2$."],
    parts=[{"assumptions": ["when $\\eta^2=1$"], "conclusions": ["Shifted BBH controls the FDR at level $\\alpha$ non-asymptotically"]},
           {"assumptions": ["when $\\eta^2$ is unknown and $\\nu$ is large, so that $\\hat{\\eta}^2 \\approx \\eta^2$"], "conclusions": ["asymptotically"]}],
    tags=["false_discovery_rate", "variable_selection"])

# ---------------------------------------------------------------- Appendix A: proof of Lemma 2
pl2_start = "The following result on chi-squared and $F$-distributions"
pl2_end = "the desired decreasing property of $\\textrm{Pr}(P_i \\le u, g(\\boldsymbol{P}_{-i}) \\ge t)/u$ in $u \\in (0,1)$."
node("PP8", "proof", "Proof of Lemma 2", span(pl2_start, pl2_end), S12, conf=0.85, proves="LP2",
     statement_short="Poisson mixture of central chi-squares plus concavity (Result 1) gives Condition 1a; in Setting 2, Kimball's inequality and TP2 ratios give Condition 1b.",
     proof_strategy=["direct", "probabilistic"])
step("PSP6", "PP8", 1, "Auxiliary Result 1 with its proofs",
     span(pl2_start, "Now, we are ready to prove Lemma \\ref{Lemma2}."), "setup",
     "State and prove the chi-square/F concavity and TP2 facts (Result 1).")
env("LP3", "F23", "lemma", "Result 1: concavity and TP2 properties of chi-squared and F survival functions", conf=0.9,
    statement_short="Compositions $\\bar\\Psi_{m+h}(\\theta\\bar\\Psi_m^{-1}(u))$ are concave/convex by $\\theta$, for chi-square and $F$; and a TP2 monotone-ratio property.",
    tags=["chi_squared", "total_positivity"])
f23 = FACT["F23"]["statement"]
r_i = span("For any fixed $\\theta > 0$ and $h \\ge  0$", "$h = 0$).")
r_ii = span("For any fixed $\\theta \\in (0,1)$ and $h \\ge 0$", "$h=0$).")
r_iii = span("For any fixed $0<u<u^{\\prime}< \\infty$", "\\uparrow x > 0$.")
node("ClP13", "claim", "Result 1(i): concavity/convexity for chi-squared", r_i, S12, conf=0.9,
     assumptions=["For any fixed $\\theta > 0$ and $h \\ge  0$"],
     conclusions=["$\\bar{\\Psi}_{m+h}(\\theta\\bar{\\Psi}_{m}^{-1}(u))$ is concave (or convex) in $u \\in (0,1)$ when $\\theta \\le 1$ (or $\\theta >  1$, $h = 0$)"],
     parts=[{"assumptions": ["$\\theta \\le 1$"], "conclusions": ["concave"]}, {"assumptions": ["$\\theta >  1$, $h = 0$"], "conclusions": ["convex"]}])
node("ClP14", "claim", "Result 1(ii): concavity/convexity for F", r_ii, S12, conf=0.9,
     assumptions=["For any fixed $\\theta \\in (0,1)$ and $h \\ge 0$"],
     conclusions=["$\\bar{\\Psi}_{m+h,n}(\\theta\\bar{\\Psi}_{m,n}^{-1} (u))$ is concave (or convex) in $u \\in (0,1)$ when $\\theta \\le 1$ (or  $\\theta > 1$ and $h=0$)"],
     parts=[{"assumptions": ["$\\theta \\le 1$"], "conclusions": ["concave"]}, {"assumptions": ["$\\theta > 1$ and $h=0$"], "conclusions": ["convex"]}])
node("ClP15", "claim", "Result 1(iii): monotone ratio of chi-squared tails", r_iii, S12, conf=0.9,
     assumptions=["For any fixed $0<u<u^{\\prime}< \\infty$"],
     conclusions=["$\\frac{\\bar{\\Psi}_{m}(x \\bar{\\Psi}_{m}^{-1}(u))}{\\bar{\\Psi}_{m}(x\\bar{\\Psi}_{m}^{-1}(u^{\\prime}))}\\; \\uparrow x > 0$"])
node("PP9", "proof", "Proof of Result 1(i)", span("Proof of (i). Letting", "proving the desired result.", after="\\end{result*}"), S12,
     conf=0.9, proves="ClP13", statement_short="Differentiate: the derivative is a monotone function of $\\bar\\Psi_m^{-1}(u)$.",
     proof_strategy=["direct"])
node("PP10", "proof", "Proof of Result 1(ii)", span("Proof of (ii).", "proving the desired result.", after="\\end{result*}"), S12,
     conf=0.9, proves="ClP14", statement_short="As in (i): compute the derivative and check its monotonicity.",
     proof_strategy=["direct"])
step("PSP7", "PP10", 1, "Reduction to part (i)",
     "Proof of (ii). The proof is very similar to that of part (i).", "setup", "Same method as part (i).")
step("PSP8", "PP10", 2, "Derivative computation",
     span("Let $h(u) = \\bar{\\Psi}_{m+h,n}", "proving the desired result.", after="Proof of (ii)."), "algebraic_manipulation",
     "Differentiate $h$ and read off monotonicity of the derivative.")
node("PP11", "proof", "Proof of Result 1(iii)", span("Proof of (iii).", "from which the desired result follows."), S12,
     conf=0.9, proves="ClP15", statement_short="Total positivity: the scaled chi-square density is TP2, hence so is its survival function (Karlin).",
     proof_strategy=["direct"])
step("PSP9", "PP11", 1, "TP2 of the scaled chi-square family",
     span("Proof of (iii). Let $\\psi_{m}(x)$", "(see, e.g., \\cite{Karlin1968})."), "apply_lemma",
     "Density of $\\theta^{-1}\\chi^2_m$ is TP2, so its survival function is TP2 (Karlin).")
step("PSP10", "PP11", 2, "Monotone ratio",
     span("In other words, for any fixed $0 < \\theta < \\theta^{\\prime} < \\infty$", "from which the desired result follows."),
     "conclude", "Restate TP2 as a monotone ratio of tails.")
step("PSP11", "PP8", 2, "Poisson-mixture representation (Setting 1)",
     span("Proof of Lemma \\ref{Lemma2}:", "\\end{eqnarray}", after="Now, we are ready to prove"), "invoke_identity",
     "Write the conditional law of $X_i^2/\\tau_i$ as a Poisson mixture of central chi-squares.")
step("PSP12", "PP8", 3, "Concavity gives Condition 1a",
     span("This is decreasing in $u \\in (0,1)$, since", "in Setting \\hyperlink{Setting1}{1} is proved."), "apply_lemma",
     "Result 1(i) makes each mixture component's ratio decreasing, so Condition 1a holds.")
step("PSP13", "PP8", 4, "Setting 2 announced",
     span("The fact that the $\\ddot{P}_i$'s defined in Setting", "is given below."), "setup",
     "Turn to Setting 2 and Condition 1b.")
step("PSP14", "PP8", 5, "Joint probability as an expectation",
     span("For any $0<u < u^{\\prime} < 1$, we have the following", "with the expectation taken with respect to $(V, J_i, \\bs{X}_i)$."),
     "algebraic_manipulation", "Express $\\Pr(\\ddot P_i\\le u', g\\ge t)$ via the Poisson mixture and $V$.")
step("PSP15", "PP8", 6, "Conditional bound over V",
     span("This expectation, when taken with respect to $V$", "\\end{eqnarray}", after="(V, J_i, \\bs{X}_i)$."),
     "bound_estimate", "Bound the $V$-expectation by a ratio of $F$-tails times the $u$-version.")
step("PSP16", "PP8", 7, "First inequality via Kimball",
     span("The first inequality in \\ref{proof for Cond1b}", "applying Kimball's inequality."), "apply_lemma",
     "Kimball's inequality with the TP2 ratio from Result 1(iii).")
step("PSP17", "PP8", 8, "Last inequality via concavity",
     span("The last inequality follows from Result \\ref{Result1} (ii)", "is concave in $(0,1)$."), "apply_lemma",
     "Result 1(ii) concavity bounds the $F$-tail ratio by $u'/u$.")
step("PSP18", "PP8", 9, "Integrate out and conclude",
     span("Taking expectation with respect to $(J_i, \\boldsymbol{X}_{-i})$", pl2_end), "conclude",
     "Average over $(J_i,X_{-i})$ to obtain Condition 1b.")
env("EP3", "F24", "equation", "Conditional ratio as Poisson mixture (3)")
env("EP4", "F25", "equation", "Joint probability expansion (4)")
env("EP5", "F26", "equation", "Kimball-type bound (5)")

# ---------------------------------------------------------------- edges
# Section 2
E("DP1", "AP1", conf=0.8, basis="term")
E("DP1", "LP1", conf=0.8, basis="term")
E("AP1", "DP2", conf=0.8, basis="term")
E("AP1", "LP1", conf=0.85, basis="term")
E("DP2", "LP1", conf=0.85, basis="term")
E("LP1", "AssumP1", conf=0.7, basis="term")      # I_0
E("DP1", "AssumP1", conf=0.75, basis="term")
E("AssumP1", "DP3", conf=0.9, basis="inferred")
E("RP1", "DP3", conf=0.75, basis="inferred")
E("RP1", "PP1", conf=0.7, basis="named")          # "These observations"
E("LP1", "PP1", conf=0.7, basis="inferred")
E("PP1", "ClP1", "proves", conf=0.65, basis="inferred")
E("DP3", "ClP1", conf=0.85, basis="term")
E("AP1", "ClP1", conf=0.8, basis="term")
E("DP2", "ClP1", conf=0.8, basis="term")
E("LP1", "ClP2", conf=0.9, basis="named")         # "the original expressions for the FDR in the lemma"
E("DP2", "ClP2", conf=0.8, basis="term")
E("ClP2", "TP1", conf=0.85, basis="named")        # "Based on this remark"; S
E("DP3", "TP1", conf=0.85, basis="term")
E("AP1", "TP1", conf=0.8, basis="term")
E("DP2", "TP1", conf=0.8, basis="term")
E("TP1", "ClP1", "specializes", conf=0.85, basis="named")
E("DP3", "PP2", conf=0.8, basis="term")
E("PP2", "TP1", "proves", conf=0.9, basis="named")
E("PSP2", "PSP3", conf=0.8, basis="inferred")
E("PSP2", "PSP4", conf=0.7, basis="inferred")
# Section 3
E("DP2", "ProbP1", conf=0.8, basis="term")
E("ProbP1", "DP4", conf=0.8, basis="inferred")
E("ProbP1", "DP5", conf=0.8, basis="inferred")
E("DP4", "AP2", conf=0.85, basis="named")
E("DP5", "AP2", conf=0.85, basis="named")
E("ProbP1", "AP2", "resolves", conf=0.85, basis="named")
E("AP1", "AP2", conf=0.8, basis="term")
E("AP2", "DP6", conf=0.85, basis="term")
E("ProbP1", "DP6", conf=0.8, basis="term")
E("AP2", "DP7", conf=0.85, basis="term")
E("AP2", "DP8", conf=0.8, basis="named")
E("DP4", "DP8", conf=0.85, basis="term")
E("DP5", "DP8", conf=0.85, basis="term")
E("DP3", "DP8", conf=0.8, basis="term")
E("DP6", "ClP3", conf=0.85, basis="term")
E("ProbP1", "ClP3", conf=0.8, basis="term")
E("ClP3", "PP8", conf=0.8, basis="named")
E("DP4", "LP2", conf=0.85, basis="term")
E("DP5", "LP2", conf=0.85, basis="term")
E("DP6", "LP2", conf=0.85, basis="term")
E("DP3", "LP2", conf=0.85, basis="term")
E("DP4", "DP9", conf=0.8, basis="term")
E("DP5", "DP9", conf=0.8, basis="term")
E("DP8", "DP10", conf=0.85, basis="term")
E("LP2", "DP10", conf=0.8, basis="term")
E("DP9", "DP10", conf=0.8, basis="term")
E("DP6", "DP10", conf=0.8, basis="term")
E("DP10", "ClP4", conf=0.9, basis="term")
E("ClP13", "ClP4", conf=0.8, basis="named")       # "as shown in the Appendix"
E("ClP14", "ClP4", conf=0.7, basis="named")
E("DP10", "PP3", conf=0.85, basis="term")
E("ClP4", "PP3", conf=0.85, basis="inferred")
E("LP2", "PP3", conf=0.85, basis="inferred")
E("DP3", "PP3", conf=0.8, basis="term")
E("PP3", "ClP5", "proves", conf=0.8, basis="inferred")
E("DP8", "ClP5", conf=0.8, basis="term")
E("DP3", "ClP5", conf=0.85, basis="term")
E("DP10", "PP4", conf=0.85, basis="term")
E("ClP4", "PP4", conf=0.85, basis="inferred")
E("LP2", "PP4", conf=0.85, basis="named")         # "due to the PLTDN property of ddot P_i"
E("PP4", "ClP6", "proves", conf=0.8, basis="inferred")
E("DP3", "ClP6", conf=0.85, basis="term")
E("DP10", "ClP6", conf=0.8, basis="term")
E("DP10", "PP5", conf=0.8, basis="term")
E("ClP6", "PP5", conf=0.8, basis="term")
E("DP9", "PP5", conf=0.75, basis="term")
E("ClP3", "PP5", conf=0.6, basis="inferred")
E("PP5", "ClP7", "proves", conf=0.75, basis="inferred")
E("DP8", "ClP7", conf=0.8, basis="term")
E("ClP6", "ClP7", conf=0.8, basis="term")         # hat P_i
E("ClP7", "DP11", conf=0.85, basis="named")       # "These results lead us to the following definition"
E("DP6", "DP11", conf=0.85, basis="term")
E("DP9", "DP11", conf=0.8, basis="term")
E("AP1", "DP11", conf=0.8, basis="term")
E("DP11", "TP2", conf=0.9, basis="term")
E("DP2", "TP2", conf=0.8, basis="term")
E("PP6", "TP2", "proves", conf=0.8, basis="named")
E("ClP7", "PP6", conf=0.9, basis="named")
E("ClP5", "PP6", conf=0.75, basis="inferred")
E("ClP6", "PP6", conf=0.75, basis="inferred")
E("DP11", "PP6", conf=0.85, basis="term")
E("ProbP1", "TP2", "resolves", conf=0.8, basis="inferred")
E("DP11", "RP2", conf=0.85, basis="term")
E("AP2", "RP2", conf=0.85, basis="named")
E("DP7", "RP2", conf=0.8, basis="term")
E("DP6", "RP2", conf=0.8, basis="term")
E("DP11", "DP7", "specializes", conf=0.8, basis="named")   # SBH2 is a special case of GSBH
# Section 4
E("DP12", "ProbP2", conf=0.85, basis="term")
E("DP12", "DP13", conf=0.85, basis="term")
E("DP12", "ClP8", conf=0.8, basis="term")
E("DP13", "ClP8", conf=0.85, basis="term")
E("DP13", "ClP9", conf=0.85, basis="term")
E("DP13", "DP14", conf=0.85, basis="term")
E("ClP9", "DP14", conf=0.8, basis="term")
E("DP4", "DP14", conf=0.75, basis="term")
E("DP5", "DP14", conf=0.75, basis="term")
E("DP13", "DP15", conf=0.85, basis="term")
E("DP15", "ClP10", conf=0.85, basis="term")
E("ClP8", "ClP10", conf=0.6, basis="inferred")
E("DP15", "DP16", conf=0.9, basis="term")
E("ClP9", "DP16", conf=0.8, basis="term")
E("DP4", "DP16", conf=0.75, basis="term")
E("DP5", "DP16", conf=0.75, basis="term")
E("ClP10", "ClP11", conf=0.75, basis="inferred")
E("DP16", "ClP11", conf=0.85, basis="term")
E("DP16", "AP3", conf=0.9, basis="term")
E("ClP11", "AP3", conf=0.7, basis="inferred")
E("AP1", "AP3", conf=0.7, basis="inferred")
E("AP3", "AP4", conf=0.9, basis="named")
E("DP16", "AP4", conf=0.85, basis="term")
E("AP3", "ClP12", conf=0.9, basis="named")
E("AP4", "ClP12", conf=0.9, basis="named")
E("ClP9", "ClP12", conf=0.75, basis="term")
E("ProbP2", "AP3", "resolves", conf=0.7, basis="inferred")
E("DP16", "DP17", conf=0.9, basis="term")
E("DP6", "DP17", conf=0.85, basis="term")
E("DP9", "DP17", conf=0.75, basis="term")
E("DP15", "DP17", conf=0.75, basis="term")        # D in (2A-D)^{-1}
E("AP3", "DP17", conf=0.8, basis="inferred")      # modification of BBH's two-step framework
E("DP8", "DP17", conf=0.8, basis="term")
E("DP17", "TP3", conf=0.9, basis="term")
E("ClP9", "TP3", conf=0.8, basis="term")
E("DP2", "TP3", conf=0.8, basis="term")
E("PP7", "TP3", "proves", conf=0.65, basis="named")
E("ClP10", "PP7", conf=0.6, basis="inferred")     # independence of the two parts
E("ProbP2", "TP3", "resolves", conf=0.75, basis="inferred")
E("DP4", "DP11", conf=0.85, basis="term")
E("DP5", "DP11", conf=0.85, basis="term")
for t in ("PP3", "PP4", "PP5", "ClP7"):
    E("DP6", t, conf=0.8, basis="term")
E("DP8", "PP3", conf=0.85, basis="term")
E("DP8", "PP4", conf=0.85, basis="term")
E("DP12", "ClP10", conf=0.8, basis="term")
E("DP17", "PP7", conf=0.85, basis="term")
# Appendix
E("PP8", "LP2", "proves", conf=0.95, basis="named")
E("PP9", "PP10", conf=0.8, basis="named", mention=True)   # "very similar to that of part (i)"
E("ClP13", "PSP12", conf=0.9, basis="named")
E("ClP15", "PSP16", conf=0.9, basis="named")
E("ClP14", "PSP17", conf=0.9, basis="named")
E("DP4", "PP8", conf=0.85, basis="term")
E("DP5", "PP8", conf=0.85, basis="term")
E("DP6", "PP8", conf=0.8, basis="term")
E("DP4", "LP3", conf=0.7, basis="term")
E("DP5", "LP3", conf=0.7, basis="term")
E("PSP11", "PSP12", conf=0.85, basis="inferred")
E("PSP14", "PSP15", conf=0.85, basis="inferred")
E("PSP15", "PSP18", conf=0.85, basis="inferred")
E("PSP15", "PSP16", conf=0.8, basis="inferred")
E("PSP15", "PSP17", conf=0.8, basis="inferred")

# ---------------------------------------------------------------- metadata
rigor_n = sum(1 for n in nodes if "rigor" in n)
graph = {
    "metadata": {
        "title": "Dependence-aware false discovery rate control in two-sided Gaussian mean testing",
        "arxiv_id": "2511.19960",
        "authors": ["Deepra Ghosh", "Sanat K. Sarkar"],
        "year": 2025,
        "annotator": "agent-extraction",
        "model": "claude-opus-5-5",
        "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": rigor_n,
        "paper_style": ["theorem_proof", "computational"],
        "extraction_notes": [
            {"category": "type_uncertain", "nodes": ["ClP2"],
             "note": "Remark 1 asserts an FDR inequality with no proof and is used in the proof of Theorem 1; retyped remark -> claim (rigor semi_formal)."},
            {"category": "type_uncertain", "nodes": ["LP3"],
             "note": "\\begin{result} environment is an auxiliary lemma used inside the proof of Lemma 2; typed lemma rather than theorem. Its parts are proved and cited separately, so each is a nested claim (ClP13-15)."},
            {"category": "boundary_uncertain", "nodes": ["PP3", "PP4", "ClP5", "ClP6", "PP5", "ClP7"],
             "note": "The derivation after Lemma 2 (Cases 1 and 2, then (2)) is running text; split into two case arguments with their concluding PLTDN claims, and a one-sentence derivation proving the claim that contains equation (2)."},
            {"category": "boundary_uncertain", "nodes": ["PP8"],
             "note": "Subsection 7.1 'Proof of Lemma 2' is taken as one proof node (whole-section rule); Result 1 and its three proofs form its setup step."},
            {"category": "rule_conflict", "nodes": ["ClP1", "ClP3"],
             "note": "Both results start after a colon inside a sentence ('lead directly to the following result:', 'we first observe the following result:'); the lead-in became a proof (PP1) or was left out, and the result starts after the colon."},
            {"category": "not_extracted", "nodes": [],
             "note": "Section 5 (simulations, real data) and Appendix B (figures) give only empirical comparisons; no nodes. The hybrid baselines (Rev-BBH, BBY) and SBBH1-SBBH5 labels used only in figures were left out."},
            {"category": "source_problem", "nodes": ["TP1", "LP2", "DP6", "DP10", "LP3"],
             "note": "Notation slips in the source: 'LTPDN' for PLTDN, $R_i^2$ written without the inverse of $\\Sigma_{-i,-i}$, $\\varphi_i$ written with $\\Psi$ where the later display uses $\\bar\\Psi$, and Result 1(ii) restricted to $\\theta\\in(0,1)$ while also covering $\\theta>1$."},
        ],
        "extraction_comment": "CnjP1 (Benjamini's conjecture that plain BH controls the FDR for correlated two-sided z-tests) is left without edges: the paper motivates its work by it but proves FDR control only for shifted BH variants, not for BH itself.",
    },
    "nodes": nodes,
    "edges": edges,
}

report = finalize(graph, read_tex(TEX))
for k in ("errors", "warnings"):
    print(k.upper(), len(report.get(k, [])))
    for x in report.get(k, []):
        print("  ", x)
print({k: v for k, v in report.items() if k not in ("errors", "warnings")})
if report["errors"]:
    sys.exit(1)
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT)
