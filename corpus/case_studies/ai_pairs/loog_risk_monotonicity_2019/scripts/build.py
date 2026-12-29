"""Build the SARANGA v7 extraction of Loog, Viering, Mey 2019 (arXiv 1907.05476).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/loog_risk_monotonicity_2019"
TEX = f"{CASE}/arxiv_src/arXiv.tex"
OUT = f"{CASE}/loog_risk_monotonicity_2019.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_loog_risk_monotonicity_2019")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = sorted(facts["sections"], key=lambda s: s["start"])


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def span(start, end, after=None):
    """Verbatim span from the first occurrence of `start` (after `after`) through `end`."""
    i0 = SRC.index(after) if after else 0
    i = SRC.index(start, i0)
    j = SRC.index(end, i) + len(end)
    return ws(SRC[i:j])


def pos_of(start, after=None):
    i0 = SRC.index(after) if after else 0
    return SRC.index(start, i0)


def sec_at(pos):
    cur = None
    for s in SECS:
        if s["inside"] is None and s["start"] <= pos:
            cur = s
    if cur is None:
        return ""
    return f'{cur["number"]} {cur["title"]}' if cur["number"] else cur["title"]


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


def fsec(fid):
    return sec_at(F[fid]["start"])


nodes, edges = [], []
NODE = {}


def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    NODE[kw["id"]] = kw
    return kw


def prose(start, end, after=None, **kw):
    kw["statement"] = span(start, end, after)
    kw["section"] = sec_at(pos_of(start, after))
    return node(**kw)


def env(fid, **kw):
    kw["statement"] = fact(fid)
    kw["section"] = fsec(fid)
    kw.setdefault("confidence", 1.0)
    return node(**kw)


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


def mention(s, t):  # a \ref that states a mention; finalize adds basis "ref"
    edges.append({"source": s, "target": t, "type": "uses", "confidence": 0.95, "mention": True})


EXT = "standard (uncited)"

# ======================= 1 Introduction =======================
prose("As we will typically express a learner's efficiency", r"\emph{risk monotonicity}.",
      id="DP1", type="definition", name="Risk monotonicity", confidence=0.85,
      definiendum="risk monotonicity",
      statement_short="Expected improvement of a learner's risk with more training data is called risk monotonicity.",
      tags=["learning_curves", "monotonicity"])

# ======================= 2.2 Early noted nonmonotonic behaviour =======================
prose("The classifier reaching a maximum error rate", r"\cite{duin2000classifiers})." ,
      id="DP2", type="definition", name="Peaking", confidence=0.85, origin="external",
      origin_citation="Duin 1995; Duin 2000", definiendum="peaking",
      genus="The classifier reaching a maximum error rate",
      differentia=["when the sample size transits from an underspecified to an overspecified setting"],
      tags=["learning_curves", "nonmonotonicity"])
prose("They show that there are learning problems for which specific classifiers",
      "compared to some finite training set sizes.",
      id="TP1", type="theorem", name="Dipping: optimal expected 0-1 loss at a finite sample size",
      confidence=0.75, origin="external", origin_citation="Loog & Duin 2012",
      assumptions=[], conclusions=["there are learning problems for which specific classifiers attain their optimal expected 0-1 loss at a finite sample size"],
      statement_short="Some classifiers on some problems reach their best expected 0-1 loss at a finite training size, doing worse with infinite data.",
      tags=["learning_curves", "nonmonotonicity", "zero_one_loss"])
prose("The behavior is referred to as dipping", "the error rate's learning curve.",
      id="DP3", type="definition", name="Dipping", confidence=0.85, origin="external",
      origin_citation="Loog & Duin 2012", definiendum="dipping",
      tags=["learning_curves", "nonmonotonicity"])
prose("Note, however, that Devroye et al.", "(so-called smart rules) do not exist.",
      id="CnjP1", type="conjecture", name="Nonexistence of smart rules", confidence=0.85,
      origin="external", origin_citation="Devroye, Gyorfi & Lugosi 1996",
      assumptions=[], conclusions=["consistent rules that are expected to perform better with increasing training sizes (so-called smart rules) do not exist"],
      statement_short="Devroye et al. conjecture that no consistent classification rule improves in expectation with every increase of the training size.",
      tags=["smart_rules", "consistency", "monotonicity"])

# ======================= 3.1 Preliminaries =======================
prose("We let $S_n = ", r"over a general domain $\mathcal{Z}$.",
      id="DP4", type="definition", name="Training set S_n drawn i.i.d. from D on domain Z",
      confidence=0.85, origin="external", origin_citation=EXT,
      definiendum=["$S_n$", "$D$", "$\\mathcal{Z}$"], genus="a training set of size $n$",
      differentia=["sampled i.i.d.\\ from a distribution $D$ over a general domain $\\mathcal{Z}$"],
      tags=["statistical_learning", "setup"])
prose("Also given is a hypothesis class", r"of a hypothesis $h \in \mathcal{H}$ is measured.",
      id="DP5", type="definition", name="Hypothesis class and loss function", confidence=0.85,
      origin="external", origin_citation=EXT,
      definiendum=["$\\mathcal{H}$", "$\\ell$"],
      tags=["statistical_learning", "setup"])
prose("The objective is to minimize the expected loss", r"\end{equation}",
      id="DP6", type="definition", name="Risk (expected loss)", confidence=0.85,
      origin="external", origin_citation=EXT, definiendum="$R_{D}(h)$",
      statement_short="The risk of $h$ under $D$ is its expected loss $R_D(h)=\\mathbb{E}_{z\\sim D}\\ell(z,h)$.",
      tags=["risk", "setup"])
env("F1", id="EP1", type="equation", name="Risk R_D(h)", origin="external", origin_citation=EXT, tags=["risk"])
prose("A learner $A$ is a particular mapping", r"That is, $A:\mathcal{S} \rightarrow \mathcal{H}$.",
      id="DP7", type="definition", name="Learner", confidence=0.85, origin="external",
      origin_citation=EXT, definiendum=["learner $A$", "$\\mathcal{S}$"],
      genus="a particular mapping",
      differentia=["from the set of all samples $\\mathcal{S} := \\mathcal{Z} \\cup \\mathcal{Z}^2 \\cup \\mathcal{Z}^3 \\cup \\ldots$ to elements from the prespecified hypothesis class $\\mathcal{H}$"],
      tags=["statistical_learning", "setup"])
prose("We are particularly interested in learners $A_{\\mathrm{erm}}$", r"\end{equation}",
      after="That is, $A:\\mathcal{S}",
      id="DP8", type="definition", name="Empirical risk minimizer", confidence=0.8,
      origin="external", origin_citation=EXT,
      definiendum=["$A_{\\mathrm{erm}}$", "$R_{S_n}$"],
      genus="learners",
      differentia=["that provide a solution which minimizes the empirical risk $R_{S_n}$ over the training set"],
      statement_short="$A_{\\mathrm{erm}}(S_n)$ returns a minimizer over $\\mathcal{H}$ of the empirical risk, the average training loss.",
      tags=["empirical_risk_minimization", "optimization"])
# the sentence ends after "with" eq:er; take the whole sentence through eq (3)
NODE["DP8"]["statement"] = span("We are particularly interested in learners $A_{\\mathrm{erm}}$",
                                r"\ell(z_i,h)." + "\n" + r"\end{equation}")
env("F2", id="EP2", type="equation", name="ERM learner as argmin of empirical risk", origin="external", origin_citation=EXT, tags=["empirical_risk_minimization"])
env("F3", id="EP3", type="equation", name="Empirical risk R_{S_n}(h)", origin="external", origin_citation=EXT, tags=["empirical_risk_minimization"])

# ======================= 3.2 Degrees of monotonicity =======================
env("F4", id="DP9", type="definition", name="Local monotonicity ((D,l,n)-monotonic learner)",
    definiendum="$(D,\\ell,n)$-monotonic", genus="A learner $A$",
    differentia=["\\mathbb{E}_{S_{n+1}\\sim D^{n+1}} [ R_{D}(A(S_{n+1})) - R_{D}(A(S_n)) ] \\le 0."],
    statement_short="A learner is $(D,\\ell,n)$-monotonic if one extra training sample does not increase its expected risk.",
    tags=["monotonicity", "learning_curves"])
env("F5", id="EP4", type="equation", name="Local monotonicity inequality", tags=["monotonicity"])
env("F6", id="DP10", type="definition", name="Local Z-monotonicity",
    definiendum="$(\\mathcal{Z},\\ell,n)$-monotonic",
    differentia=["for all distributions $D$ on $\\mathcal{Z}$, it is $(D,\\ell,n)$-monotonic"],
    tags=["monotonicity"])
env("F7", id="DP11", type="definition", name="Weak Z-monotonicity",
    definiendum="weakly $(\\mathcal{Z},\\ell,N)$-monotonic",
    differentia=["there is an integer $N \\in \\mathbb{N}$ such that for all $n \\ge N$, the learner is locally $(\\mathcal{Z},\\ell,n)$-monotonic"],
    tags=["monotonicity"])
env("F8", id="DP12", type="definition", name="Global Z-monotonicity",
    definiendum="globally $(\\mathcal{Z},\\ell)$-monotonic",
    differentia=["for every integer $n \\in \\mathbb{N}$, the learner is locally $(\\mathcal{Z},\\ell,n)$-monotonic"],
    also_stated_at=[span("If it does turn out that $N$ can be set to $1$", r"globally $\mathcal{Z}$-monotonic.")],
    tags=["monotonicity"])

# ======================= 4.1 Learners that do behave monotonically =======================
prose(r"Let $\Sigma$ be a $d \times d$ invertible covariance matrix",
      "take the loss to equal the negative log-likelihood.",
      id="DP13", type="definition", name="Normal model with fixed covariance and unknown mean",
      confidence=0.8, definiendum="$\\mathcal{H}$",
      differentia=["\\mu \\in {\\mathbb{R}}^d", "$\\mathcal{Z} \\subset \\mathbb{R}^d$",
                   "take the loss to equal the negative log-likelihood"],
      statement_short="Hypotheses are $d$-dimensional normal densities with fixed invertible covariance $\\Sigma$ and free mean; the loss is the negative log-likelihood.",
      tags=["density_estimation", "gaussian", "maximum_likelihood"])
env("F9", id="EP5", type="equation", name="Normal location family hypothesis class", tags=["gaussian"])
env("F10", id="TP2", type="theorem", name="Monotonicity of normal mean estimation",
    assumptions=["$\\mathcal{Z}$ is bounded"],
    conclusions=["the learner $A_{\\mathrm{erm}}$ is globally $(\\mathcal{Z},\\ell)$-monotonic"],
    statement_short="Maximum-likelihood estimation of a normal mean with known covariance is risk monotonic at every sample size on a bounded domain.",
    tags=["monotonicity", "density_estimation", "gaussian"])
env("F11", id="RP1", type="remark", name="Monotonicity under the Mahalanobis loss", rigor="semi_formal",
    statement_short="By the same argument, ERM over $\\mathbb{R}^d$ under a Mahalanobis loss is globally monotonic on bounded domains.",
    tags=["monotonicity", "mahalanobis_loss"])
prose("When evaluated on a test input object that is also present in the training set",
      "a default label is returned.",
      id="AP1", type="algorithm", name="Memorize algorithm", confidence=0.8,
      origin="external", origin_citation="Ben-David, Srebro & Urner 2011",
      input=["the training set", "a test input object"],
      output=["the label of said training object", "the majority voted label", "a default label"],
      statement_short="Return the (majority) training label of a test input seen in training, else a default label.",
      tags=["classification", "memorization"])
prose("This learner is monotonic for any distribution under the zero-one loss.",
      "under the zero-one loss.",
      id="TP3", type="theorem", name="Monotonicity of the memorize algorithm", confidence=0.75,
      origin="external", origin_citation="Ben-David, Srebro & Urner 2011",
      assumptions=["any distribution", "the zero-one loss"],
      conclusions=["This learner is monotonic"],
      tags=["monotonicity", "classification"])
prose("Similairly, any histogram rule with fixed partitions is monotone",
      r"\cite{devroye1996probabilistic}.", after="This learner is monotonic for any distribution",
      id="TP4", type="theorem", name="Monotonicity of histogram rules with fixed partitions",
      confidence=0.75, origin="external", origin_citation="Devroye, Gyorfi & Lugosi 1996",
      assumptions=["any histogram rule with fixed partitions"], conclusions=["is monotone"],
      tags=["monotonicity", "histogram_rule"])

# ======================= 4.2 Learners that don't behave =======================
env("F12", id="LP1", type="lemma", name="Core lemma: a sufficient condition for local nonmonotonicity",
    assumptions=["$\\mathcal{Z} := \\{a,b\\}$ be a domain with two elements from $\\mathbb{R}$",
                 "$h_{n-k}^k:= A_{\\mathrm{erm}}(S_{n-k}^k)$",
                 "- \\ell(b,h_{n+1}^0) + (n+1) \\ell(b,h_n^1) - n \\ell(b,h_{n-1}^1) > 0,"],
    conclusions=["$A_{\\mathrm{erm}}$ is not locally $(\\mathcal{Z},\\ell,n)$-monotonic"],
    statement_short="On a two-point domain $\\{a,b\\}$, if $-\\ell(b,h^0_{n+1})+(n+1)\\ell(b,h^1_n)-n\\ell(b,h^1_{n-1})>0$, ERM is not locally monotonic at $n$.",
    main=True, tags=["nonmonotonicity", "empirical_risk_minimization", "counterexample"])
env("F13", id="EP6", type="equation", name="Training set S^k_{n-k} with k copies of a", tags=["setup"])
env("F14", id="EP7", type="equation", name="Core nonmonotonicity condition", tags=["nonmonotonicity"])
env("F15", id="RP2", type="remark", name="Simplification when the loss on b vanishes", rigor="semi_formal",
    statement_short="If ERM fits $b$ exactly from $b$-only samples, the condition reduces to $(n+1)\\ell(b,h^1_n)-n\\ell(b,h^1_{n-1})>0$.",
    tags=["nonmonotonicity"])
prose("In a way, the above lemma and remark show", "local monotonicity cannot be guaranteed.",
      id="RP3", type="remark", name="Slow learning of a single point breaks monotonicity",
      confidence=0.7, tags=["nonmonotonicity", "learning_rate"])
prose("We consider linear models without bias in $d$ dimensions",
      r"and $\mathcal{H} = \mathbb{R}^d$.",
      id="DP14", type="definition", name="Linear models without bias", confidence=0.8,
      definiendum=["$\\mathcal{X}$", "$\\mathcal{Y}$"],
      statement_short="Domain $\\mathcal{Z}=\\mathcal{X}\\times\\mathcal{Y}\\subset\\mathbb{R}^d\\times\\mathbb{R}$ with linear hypotheses $\\mathcal{H}=\\mathbb{R}^d$ and no intercept.",
      tags=["linear_models", "setup"])
prose("Though not crucial to our argument, we select the minimum-norm solution",
      "in the underdetermined case.",
      id="AssumP1", type="assumption", name="Minimum-norm tie-breaking", confidence=0.75,
      tags=["minimum_norm", "linear_models"])
prose("For the squared loss, we have", r"for any $z=(x,y) \in \mathcal{Z}$.",
      id="DP15", type="definition", name="Squared loss", confidence=0.85, origin="external",
      origin_citation=EXT, definiendum="squared loss", tags=["squared_loss", "loss_function"])
prose("The absolute loss is given by", r"$\ell(z,h)=\max(0,1 - y x^T h)$.",
      id="DP16", type="definition", name="Absolute loss and hinge loss", confidence=0.85,
      origin="external", origin_citation=EXT, definiendum=["absolute loss", "hinge loss"],
      tags=["absolute_loss", "hinge_loss", "loss_function"])
prose("Therefore, though the rest of the setup remains the same, outputs are limited",
      "for the hinge loss.",
      id="AssumP2", type="assumption", name="Binary outputs for the hinge loss", confidence=0.7,
      tags=["classification", "hinge_loss"])
env("F16", id="TP5", type="theorem", name="Nonmonotonicity of linear ERM under squared, absolute and hinge loss",
    assumptions=["Consider a linear $A_{\\mathrm{erm}}$ without intercept and assume it either optimizes the squared, the absolute, or the hinge loss",
                 "Assume $\\mathcal{Y}$ contains at least one nonzero element",
                 "there exists an open ball $B_0$ that contains the origin, such that $B_0 \\subset \\mathcal{X}$"],
    conclusions=["this risk minimizer is \\emph{not} weakly $(\\mathcal{Z},\\ell,N)$-monotonic for any $N \\in \\mathbb{N}$"],
    statement_short="Linear ERM without intercept under squared, absolute or hinge loss is not weakly monotonic for any $N$ when $\\mathcal{X}$ contains a ball around 0.",
    main=True, tags=["nonmonotonicity", "linear_models", "squared_loss", "absolute_loss", "hinge_loss"])
prose(r"Specifically, let $\mathcal{H} := \{ z \mapsto \frac{1}{\sqrt{2 \pi \sigma^2}}",
      "take the loss to equal the negative log-likelihood.",
      after="now take the variance to be the unknown",
      id="DP17", type="definition", name="Centered one-dimensional normal model with unknown variance",
      confidence=0.8, definiendum="$\\mathcal{H}$",
      differentia=["\\sigma > 0", "$\\mathcal{Z} \\subset \\mathbb{R}$",
                   "take the loss to equal the negative log-likelihood"],
      statement_short="Hypotheses are centered 1-D normal densities with unknown $\\sigma>0$; the loss is the negative log-likelihood.",
      tags=["density_estimation", "gaussian", "variance_estimation"])
env("F17", id="TP6", type="theorem", name="Nonmonotonicity of normal variance estimation",
    assumptions=["there exists an open ball $B_0$ that contains the origin, such that $B_0 \\subset \\mathcal{Z}$"],
    conclusions=["estimating the variance of a one-dimensional normal density is \\emph{not} weakly $(\\mathcal{Z},\\ell,N)$-monotonic for any $N \\in \\mathbb{N}$"],
    statement_short="Maximum-likelihood variance estimation of a centered 1-D normal is not weakly monotonic for any $N$ when $\\mathcal{Z}$ contains a ball around 0.",
    main=True, tags=["nonmonotonicity", "density_estimation", "variance_estimation"])

# ======================= 5 Experimental evidence =======================
prose("The input space considered for all our examples is one-dimensional.",
      r"Subfigure \ref{fig_1c} takes $P(a)=0.01$.",
      id="ExP1", type="example", name="Two-point distributions for exact learning curves",
      confidence=0.75,
      statement_short="One-dimensional two-point distributions $a=(1,1)$, $b=(1/10,1)$ with $P(a)\\in\\{10^{-5},0.1,0.01\\}$ under squared or absolute loss.",
      tags=["learning_curves", "experiment"])
prose("For Subfigure \\ref{fig_1c}, we also studied the effect", r"the regularized solution $A_{\text{reg}}$.",
      id="DP18", type="definition", name="Regularized learner A_reg", confidence=0.8,
      definiendum="$A_{\\text{reg}}$",
      genus="the regularized solution",
      differentia=["standard $L_2$-regularization decreasing with training size ($\\lambda = \\tfrac{0.01}{n}$)"],
      tags=["regularization"])
prose("The distribution for Subfigure \\ref{fig_1d} is slightly different",
      "a setting we have not been able to analyze theoretically up to this point.",
      id="ExP2", type="example", name="Three-point distribution for least squares with intercept",
      confidence=0.75,
      statement_short="Three-point distribution ($P(c)=0.98$) used for least squares regression with a bias term.",
      tags=["learning_curves", "experiment", "intercept"])
prose("Most salient is probably the serrated", r"in Figure \ref{fig_1b}.",
      id="ClP1", type="claim", name="Serrated nonmonotonic learning curve for the absolute loss",
      confidence=0.7, rigor="numerical", assumptions=[],
      conclusions=["the serrated and completely nonmonotonic behavior of the learning curve for the absolute loss"],
      tags=["nonmonotonicity", "absolute_loss", "experiment"])
prose("Of interest as well is that regularization does not necessarily solve the problem.",
      r"(cf.~\cite{grunwald2011bounds}).",
      id="ClP2", type="claim", name="Regularization can create nonmonotonicity", confidence=0.7,
      rigor="numerical", assumptions=[],
      conclusions=["regularization does not necessarily solve the problem",
                   "$A_{\\text{reg}}$ gives nonmonotonic behavior, while $A_{\\text{erm}}$ is monotonic under the same distribution"],
      statement_short="With $\\lambda=0.01/n$, the regularized learner is nonmonotonic where plain ERM is monotonic.",
      tags=["nonmonotonicity", "regularization", "experiment"])
prose("But as can be observed here, adding an intercept", "does not make risk nonmonotonicity go away.",
      id="ClP3", type="claim", name="Nonmonotonicity persists with an intercept", confidence=0.7,
      rigor="numerical", assumptions=[],
      conclusions=["adding an intercept, and therefore taking away the possibly special status of the origin does not make risk nonmonotonicity go away"],
      tags=["nonmonotonicity", "intercept", "experiment"])

# ======================= 6 Discussion and conclusion =======================
prose("Learning theory dictates that if the hypothesis class has finite VC-dimension",
      r"\cite{vapnik1998statistical,shalev2014understanding}.",
      id="TP7", type="theorem", name="PAC excess-risk rates for finite VC-dimension",
      confidence=0.75, origin="external", origin_citation="Vapnik 1998; Shalev-Shwartz & Ben-David 2014",
      assumptions=["the hypothesis class has finite VC-dimension"],
      conclusions=["the excess risk $\\epsilon$ of ERM will drop as $\\epsilon = O(\\tfrac{1}{n})$ in the realizable case and as $\\epsilon = O(\\tfrac{1}{\\sqrt{n}})$ in the agnostic case"],
      tags=["pac_learning", "vc_dimension", "bound"])
prose("In fact, learning problems of all four possible combinations exist",
      "PAC-learnable and not monotonic, etc.",
      id="ClP4", type="claim", name="Monotonicity and PAC-learnability are independent",
      confidence=0.7, rigor="semi_formal", assumptions=[],
      conclusions=["learning problems of all four possible combinations exist"],
      statement_short="Every combination of (not) PAC-learnable and (not) risk monotonic occurs.",
      tags=["pac_learning", "monotonicity"])
prose("For instance, the memorize algorithm", "and so is not PAC-learnable.",
      id="PP1", type="proof", name="Memorize algorithm: monotone but not PAC-learnable",
      confidence=0.65, proves="ClP4", proof_strategy=["construction"],
      statement_short="Exhibits one combination: the memorize algorithm is monotone yet has infinite VC-dimension.",
      tags=["pac_learning"])
prose("In light of the learning rates mentioned above, we wonder whether",
      r"(see also Remark \ref{rem:core}).",
      id="OpenP1", type="open_problem", name="Link between learning rates and the core lemma",
      confidence=0.75, tags=["learning_rate", "nonmonotonicity"])
prose("Rewrite Equation \\eqref{eq:core} to find", r"\end{equation}", after="we wonder whether there are deeper links",
      id="ClP5", type="claim", name="Rate form of the nonmonotonicity condition", confidence=0.75,
      assumptions=[], conclusions=["we do not have local monotonicity at $n$ in case"],
      statement_short="The core-lemma condition rewritten as a ratio of losses on $b$ exceeding $n/(n+1)$.",
      tags=["nonmonotonicity", "learning_rate"])
env("F18", id="EP8", type="equation", name="Loss-ratio condition for nonmonotonicity", tags=["nonmonotonicity"])
prose("With $n$ large enough, we can ignore the first term in the numerator.",
      "it will display nonmonotonic behavior.",
      id="ClP6", type="claim", name="Learning a point slower than n/(n+1) gives nonmonotonicity",
      confidence=0.7, rigor="heuristic",
      assumptions=["With $n$ large enough", "a learner, in this particular setting, does not learn an instance $b$ at least at a rate of $\\tfrac{n}{n+1}$ in terms of the loss"],
      conclusions=["it will display nonmonotonic behavior"],
      tags=["nonmonotonicity", "learning_rate"])
prose("According to learning theory, for agnostic learners", "Our normal mean estimation problem shows it cannot.",
      id="RP4", type="remark", name="Agnostic rates do not force nonmonotonicity", confidence=0.7,
      rigor="heuristic",
      statement_short="Agnostic rates give loss ratios near $\\sqrt{n/(n+1)}>n/(n+1)$, yet normal mean estimation is monotonic, so nonmonotonicity is not generic.",
      tags=["agnostic_learning", "learning_rate"])
prose("In the end, their estimation procedures is really rather different",
      "risk monotonic procedures in the supervised case.",
      id="OpenP2", type="open_problem", name="Safe semi-supervised constructs for supervised monotonicity",
      confidence=0.7, tags=["semi_supervised_learning", "monotonicity"])
prose("Another question, related to the last remark above, seems of interest",
      "leads to monotonic behavior at test time?",
      id="OpenP3", type="open_problem", name="Training losses that give monotonic test behavior",
      confidence=0.75, tags=["loss_function", "monotonicity"])
prose("Or can regularization still lead to more monotonic behavior", r"by explicitly limiting $\mathcal{H}$?",
      id="OpenP4", type="open_problem", name="Regularization and monotonicity", confidence=0.7,
      tags=["regularization", "monotonicity"])
prose("Maybe particular (upper-bounding) convex losses", "in terms of specific nonconvex losses?",
      id="OpenP5", type="open_problem", name="Convex surrogate losses monotonic in nonconvex losses",
      confidence=0.7, tags=["surrogate_loss", "monotonicity"])
prose("Can nonconvex losses bring us monotonicity guarantees for convex ones?",
      "monotonicity guarantees for convex ones?",
      id="OpenP6", type="open_problem", name="Nonconvex losses giving monotonicity for convex ones",
      confidence=0.7, tags=["nonconvex_loss", "monotonicity"])
prose("An ultimate goal would of course be to fully characterize", "risk monotonic behavior and when not.",
      id="OpenP7", type="open_problem", name="Characterization of risk monotonicity", confidence=0.75,
      tags=["monotonicity", "characterization"])
prose("We were, for instance, not able to analyze some standard", "the mean and the variance of a normal model.",
      id="OpenP8", type="open_problem", name="Monotonicity of joint normal mean and variance estimation",
      confidence=0.75, tags=["gaussian", "density_estimation", "monotonicity"])
prose("Only knowledge about the domain may turn out to be insufficient",
      r"weakly $\mathcal{D}$-monotonicity?).",
      id="OpenP9", type="open_problem", name="Monotonicity relative to a class of distributions",
      confidence=0.65, tags=["monotonicity"])
prose("One can also wonder whether it is possible to find salient distributional properties",
      r"\cite{haussler1996rigorous}).", after="One can also wonder whether",
      id="OpenP10", type="open_problem", name="Distributional properties determining learning-curve shape",
      confidence=0.7, tags=["learning_curves"])

# ======================= Proofs (appendix) =======================
# ---- Theorem 1 ----
P2_START = "The minimizing hypothesis of the empirical risk $A_{\\mathrm{erm}}(S_n)$"
prose(P2_START, r"is globally monotonic.\hfill$\square$",
      id="PP2", type="proof", name="Proof of Theorem 1 (normal mean)", confidence=0.85, proves="TP2",
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Bias-variance decomposition of the expected negative log-likelihood. The only $n$-dependent term is $\\tfrac1n\\mathbb{E}[(z-\\mu)^T\\Sigma^{-1}(z-\\mu)]$, which decreases in $n$.",
      tags=["gaussian", "bias_variance"])
for f, i in (("F19", 9), ("F20", 10), ("F21", 11)):
    env(f, id=f"EP{i}", type="equation", name={9: "Expected negative log-likelihood of mu_n",
                                               10: "Decomposition around the true mean",
                                               11: "Variance of the sample mean term"}[i],
        tags=["gaussian"])
steps = {"PP2": [
    ("ERM is the sample mean", "setup", (P2_START, r"\sum_{i=1}^n z_i$."), "The ERM hypothesis is the normal with the sample mean $\\mu_n$."),
    ("Expected negative log-likelihood", "algebraic_manipulation",
     (r"Let $\mathbb{E}$ denote the expectation both", r"\end{split}" + "\n" + r"\end{equation}"),
     "Write the expected NLL of $\\mu_n$ as a constant plus a quadratic term."),
    ("Reduce to the quadratic term", "setup", ("Only the last term differs for different training set sizes", "the monotonicity of the learning curve."),
     "Only the quadratic term depends on $n$."),
    ("Decompose around the true mean", "algebraic_manipulation", (r"Taking $\mu$ to be the true first moment", r"\end{split}" + "\n" + r"\end{equation}"),
     "Split the quadratic term into a fixed part and the estimation error of $\\mu_n$."),
    ("Reduce to the estimation error", "setup", ("Again, it is only the last term that matters", "for different training set sizes."),
     "Only the estimation-error term depends on $n$."),
    ("Compute the estimation error", "algebraic_manipulation", ("For this term, we have that", r"\end{split}" + "\n" + r"\end{equation}"),
     "The estimation-error term equals $\\tfrac1n$ times the expected Mahalanobis spread."),
    ("Conclude global monotonicity", "conclude", ("As the domain is bounded,", r"is globally monotonic.\hfill$\square$"),
     "Boundedness makes the spread finite, so the risk decreases in $n$."),
]}

# ---- Lemma 1 ----
P3_START = "Let $P(a)=q$ and $P(b)=1-q$."
prose(P3_START, r"locally $(\mathcal{Z},\ell,n)$-monotonic.\hfill$\square$", after="subsection*{Lemma",
      id="PP3", type="proof", name="Proof of Lemma 1", confidence=0.85, proves="LP1",
      proof_strategy=["direct", "algebraic_manipulation"],
      statement_short="Differentiate the expected risk in $q=P(a)$ at $q=0$. The derivative of the risk difference is the lemma's expression, so a positive value gives a nonmonotone $q>0$ by continuity.",
      tags=["perturbation", "derivative"])
env("F22", id="EP12", type="equation", name="Expected risk as a function of q", tags=["risk"])
env("F23", id="EP13", type="equation", name="q-derivative of the expected risk", tags=["derivative"])
steps["PP3"] = [
    ("Expected risk of the two-point distribution", "introduce_variable", (P3_START, r"\end{equation}"),
     "Set $P(a)=q$ and write the expected risk $R(q)$ as a binomial sum."),
    ("Differentiate in q", "algebraic_manipulation", ("The derivative to $q$ of the above equals", r"\end{split}" + "\n" + r"\end{equation}"),
     "Differentiate $R(q)$ term by term."),
    ("Evaluate at q = 0", "substitute", (r"Taking the limit $q \rightarrow 0$", "as the expression for the derivative is essentially the same."),
     "At $q=0$ only the $k\\in\\{0,1\\}$ terms survive, for both $n$ and $n+1$."),
    ("Derivative of the risk difference", "algebraic_manipulation", ("It shows that the $q$-derivative evaluated in $0$", r"\ell(b,h_n^0) = \ell(b,h_{n+1}^0)$."),
     "Subtract to get the derivative of the risk difference, simplifying to the lemma's expression."),
    ("Conclude by continuity", "conclude", ("If this derivative is strictly larger than $0$", r"monotonic.\hfill$\square$"),
     "A positive derivative gives some $q>0$ with positive risk difference."),
]

# ---- Theorem 2 ----
P4_START = "Let us first consider the squared loss."
P4_END = r"limited to $\{-1,+1\}$. \hfill$\square$"
prose(P4_START, P4_END, id="PP4", type="proof", name="Proof of Theorem 2 (linear ERM)",
      confidence=0.85, proves="TP5", proof_strategy=["case_analysis", "construction"],
      statement_short="Case analysis over the three losses, each with a two-point distribution on the first axis. Closed-form minimizers and the limit $b_1\\to0$ make the Lemma 1 / Remark 2 expression positive at every $n$.",
      tags=["linear_models", "counterexample"])
env("F24", id="EP14", type="equation", name="Absolute-loss ERM for one a and n b's", tags=["absolute_loss"])
env("F25", id="EP15", type="equation", name="Rewriting of the absolute-loss objective", tags=["absolute_loss"])
SQ_END = r"weakly $(\mathcal{Z},\ell,N)$-monotonic for any $N \in \mathbb{N}$."
AB_START = "For the absolute loss, we consider the same setting"
HI_START = "Finally, the hinge loss."
steps["PP4"] = [
    ("Squared loss", "case_split", (P4_START, SQ_END), "Case of the squared loss.", [
        ("Two-point construction on the first axis", "introduce_variable", (P4_START, "All other input coordinates do equal 0."),
         "Place $a$ and $b$ on the first input axis inside $B_0$ with nonzero first coordinates."),
        ("Reduce to Remark 2 and Lemma 1", "apply_lemma", ("In this case, all (minimum-norm) hypotheses are finite", r"to invoke Lemma \ref{lemma:core}."),
         "Remark 2 applies, so it suffices to show $(n+1)\\ell(b,h_n^1)-n\\ell(b,h_{n-1}^1)>0$."),
        ("Closed-form losses", "invoke_identity", ("To do so, we exploit that we can determine $h_n^1$ in closed-form.", r"(n-1)b_1^2} - b_{d+1} \right)^2 $."),
         "Compute $h_n^1$ and the losses on $b$ in closed form."),
        ("Limit b_1 to 0", "bound_estimate", ("Now take the limit of $b_1$ to $0$", r"such that $(n+1) \ell(b,h_n^1) - n \ell(b,h_{n-1}^1) > 0$."),
         "As $b_1\\to0$ the difference tends to $b_{d+1}^2>0$."),
        ("Conclude for the squared loss", "conclude", ("This shows in turn that there exists a $b_1$", SQ_END),
         "Lemma 1 gives local nonmonotonicity at every $n$, hence no weak monotonicity."),
    ]),
    ("Absolute loss", "case_split", (AB_START, SQ_END, AB_START), "Case of the absolute loss.", [
        ("Same setting, reduce to the first coordinate", "setup", (AB_START, "elements of the minimum-norm solutions we consider will be 0."),
         "Reuse the squared-loss construction; only the first coordinate matters."),
        ("ERM objective for one a and n b's", "introduce_variable", (r"As $h_n^1$ is the empirical risk minimizer for one $a$", "where $h_1$ is the first element of $h$."),
         "Write $h_n^1$ as a weighted absolute-deviation minimizer."),
        ("Rewrite as weighted median problem", "algebraic_manipulation", ("We can rewrite the main part of the objective function as", r"\end{equation}", AB_START),
         "Factor out $|a_1|$ and $|b_1|$ to get a weighted median problem."),
        ("Solve for the minimizer", "bound_estimate", ("From this, one readily sees that the first coordinate", r"hold for $h_{n-1}^1$."),
         "The minimizer is $a_{d+1}/a_1$ or $b_{d+1}/b_1$ depending on $|a_1|$ vs $n|b_1|$."),
        ("Positive difference for small b_1", "bound_estimate", (r"If we take $|b_1| < \tfrac{|a_1|}{n+1}$", r"if $a_1 b_{d+1} \neq b_1 a_{d+1}$."),
         "For $|b_1|<|a_1|/(n+1)$ the difference equals $|\\tfrac{a_{d+1}}{a_1}b_1-b_{d+1}|>0$."),
        ("Conclude for the absolute loss", "conclude", ("Again along the same lines as for the squared loss", SQ_END, AB_START),
         "Lemma 1 gives nonmonotonicity at every $n$."),
    ]),
    ("Hinge loss", "case_split", (HI_START, P4_END), "Case of the hinge loss.", [
        ("Classification construction", "introduce_variable", (HI_START, r"$b_{d+1} = -1$."),
         "Take $a_1,b_1>0$ with labels $+1$ and $-1$."),
        ("Restrict to an interval", "bound_estimate", ("Any choice of $h$ can only classify either $a$ or $b$ correctly", "while the loss remains the same for the other values."),
         "Only $h$ in $[-1/b_1,1/a_1]$ need be considered."),
        ("Hinge equals absolute loss on the interval", "conclude", ("Being limited to the interval", P4_END),
         "On that interval the hinge losses are absolute losses, so the absolute-loss case applies."),
    ]),
]

# ---- Theorem 3 ----
P5_START = r"Take $a$ and $b$ to be in $B_0 \subset \mathcal{Z}$."
P5_END = r"for any $N \in \mathbb{N}$. \hfill$\square$"
prose(P5_START, P5_END, id="PP5", type="proof", name="Proof of Theorem 3 (normal variance)",
      confidence=0.85, proves="TP6", proof_strategy=["construction", "direct"],
      statement_short="Apply Lemma 1 in full on a two-point domain. As $b\\to0$ the term $-\\ell(b,h^0_{n+1})=-\\log|b|+c$ blows up while the other two stay finite.",
      tags=["variance_estimation", "counterexample"])
env("F26", id="EP16", type="equation", name="NLL of b under h^0_{n+1}", tags=["gaussian"])
env("F27", id="EP17", type="equation", name="NLL of b under h^1_n", tags=["gaussian"])
env("F28", id="EP18", type="equation", name="NLL of b under h^1_{n-1}", tags=["gaussian"])
steps["PP5"] = [
    ("Two points in the ball; use the full Lemma 1", "setup", (P5_START, r"- n \ell(b,h_{n-1}^1)$."),
     "Remark 2 does not apply, so use Lemma 1's full expression."),
    ("ERM standard deviations", "substitute", ("The sigma that belongs to the empirical risk minimizing hypothesis", r"{n+1}}$."),
     "Compute the ML standard deviations for the three samples."),
    ("Negative log-likelihoods", "algebraic_manipulation", ("Therefore, we come to the following", r"\end{align}"),
     "Write the three negative log-likelihoods of $b$."),
    ("Limit b to 0", "bound_estimate", ("Now, consider the limit of $b$ going to 0.", r"(because of the term $ -\ell(b,h_{n+1}^0)$)."),
     "As $b\\to0$, $\\ell(b,h^0_{n+1})\\to-\\infty$ while the others stay finite."),
    ("Conclude", "conclude", ("In conclusion, our density estimator", P5_END),
     "Lemma 1 gives nonmonotonicity at every $n$."),
]

# ---- emit steps ----
seq = [0]


def emit(parent, lst):
    par = NODE[parent]
    for k, item in enumerate(lst, 1):
        nm, sub, rng, short = item[:4]
        kids = item[4] if len(item) > 4 else None
        st = span(*rng)
        seq[0] += 1
        sid = f"PSP{seq[0]}"
        node(id=sid, type="proof_step", name=nm, statement=st, statement_short=short,
             subclass=sub, parent_id=parent, step_order=k, section=par["section"],
             origin=par["origin"], confidence=0.75)
        if kids:
            emit(sid, kids)


for p in ("PP2", "PP3", "PP4", "PP5"):
    emit(p, steps[p])

# ---- memorize algorithm: unmarked steps ----
for k, (st, sub, short) in enumerate([
        (span("When evaluated on a test input object that is also present", "returns the label of said training object."),
         "select", "If the test input is in the training set, return its label."),
        (span("In case multiple training examples share the same input", "the majority voted label is returned."),
         "select", "Break ties among duplicates by majority vote."),
        (span("In case the test object is not present in the training set", "a default label is returned."),
         "return", "Otherwise return a default label."),
], 1):
    node(id=f"ASP{k}", type="algorithm_step", name=["Look up the training label", "Majority vote over duplicates", "Default label"][k - 1],
         statement=st, statement_short=short, subclass=sub, parent_id="AP1", step_order=k,
         section=NODE["AP1"]["section"], origin="external", confidence=0.7)


def sid(name):
    for n in nodes:
        if n["type"] == "proof_step" and n["name"] == name:
            return n["id"]
    raise KeyError(name)


# ======================= edges =======================
# definitions -> definitions
edge("DP1", "DP9", conf=0.7, basis="inferred")       # Def 1 formalizes risk monotonicity
edge("TP1", "DP3", conf=0.85, basis="named")         # "The behavior is referred to as dipping"
for t in ("DP6", "DP7", "DP8", "DP9", "DP10", "DP13", "DP14", "DP17", "LP1"):
    edge("DP4", t, conf=0.8, basis="term")
for t in ("DP6", "DP7", "DP8", "DP9", "DP13", "DP14"):
    edge("DP5", t, conf=0.8, basis="term")
edge("DP6", "DP9", conf=0.85, basis="term")          # R_D
edge("DP6", "DP8", conf=0.7, basis="term")           # empirical risk vs risk
edge("DP7", "DP8", conf=0.8, basis="term")
edge("DP7", "DP9", conf=0.85, basis="term")          # learner A
edge("DP9", "DP10", conf=0.9, basis="term")
edge("DP10", "DP11", conf=0.9, basis="term")
edge("DP10", "DP12", conf=0.9, basis="term")
edge("DP14", "DP15", conf=0.8, basis="term")
edge("DP14", "DP16", conf=0.8, basis="term")
edge("DP16", "AssumP2", conf=0.8, basis="term")
edge("DP14", "AssumP2", conf=0.75, basis="term")
edge("DP8", "DP18", conf=0.6, basis="inferred")      # regularized variant of ERM
# results
edge("DP13", "TP2", conf=0.85, basis="inferred")     # setting of Theorem 1
edge("DP8", "TP2", conf=0.85, basis="term")
edge("DP12", "TP2", conf=0.85, basis="term")
edge("DP12", "RP1", conf=0.8, basis="term")
edge("DP5", "RP1", conf=0.7, basis="term")
edge("PP2", "RP1", conf=0.7, basis="named")          # "Using similar arguments"
edge("AP1", "TP3", conf=0.9, basis="named")          # "This learner"
edge("DP8", "LP1", conf=0.85, basis="term")
edge("DP10", "LP1", conf=0.85, basis="term")
edge("DP5", "LP1", conf=0.75, basis="term")
edge("LP1", "RP2", conf=0.8, basis="term")           # h_n^0 notation, difference of interest
edge("LP1", "RP3", conf=0.9, basis="named")          # "the above lemma and remark"
edge("RP2", "RP3", conf=0.9, basis="named")
for t in ("DP8", "DP14", "DP15", "DP16", "DP11"):
    edge(t, "TP5", conf=0.8, basis="term")
edge("AssumP2", "TP5", conf=0.65, basis="inferred")
edge("DP17", "TP6", conf=0.85, basis="inferred")
edge("DP11", "TP6", conf=0.85, basis="term")
# proofs
edge("PP2", "TP2", "proves", 0.9, "named")           # heading "Proofs / Theorem 1"
edge("PP3", "LP1", "proves", 0.9, "named")
edge("PP4", "TP5", "proves", 0.9, "named")
edge("PP5", "TP6", "proves", 0.9, "named")
edge("PP1", "ClP4", "proves", 0.65, "inferred")
edge("DP8", "PP2", conf=0.8, basis="term")
edge("DP4", "PP2", conf=0.8, basis="term")
edge("DP15", "PP4", conf=0.85, basis="term")
edge("DP16", "PP4", conf=0.85, basis="term")
edge("DP16", "ClP1", conf=0.8, basis="term")
edge("DP6", "PP3", conf=0.75, basis="term")
edge("DP10", "PP3", conf=0.8, basis="term")
edge("AssumP1", "PP4", conf=0.85, basis="term")      # minimum-norm solution
edge("DP10", "PP4", conf=0.8, basis="term")
edge("DP10", "PP5", conf=0.8, basis="term")
mention("TP5", "PP5")                                # "As opposed to the proof for Theorem 2"
mention("RP2", "PP5")                                # "we now cannot use the suggestion from Remark 2"
edge("AP1", "PP1", conf=0.9, basis="named")
edge("TP3", "PP1", conf=0.85, basis="named")         # "is monotone"
edge("TP7", "ClP4", conf=0.7, basis="inferred")      # PAC-learnable
# examples and experimental claims
edge("DP9", "ExP1", "illustrates", 0.75, "inferred")
edge("TP5", "ExP1", "illustrates", 0.7, "inferred")
edge("DP15", "ExP1", "illustrates", 0.7, "term")
edge("DP16", "ExP1", "illustrates", 0.7, "term")
edge("DP9", "ExP2", "illustrates", 0.75, "inferred")
edge("DP15", "ExP2", "illustrates", 0.7, "term")
edge("ExP1", "ClP1", conf=0.8, basis="inferred")
edge("ExP1", "ClP2", conf=0.8, basis="inferred")
edge("DP18", "ClP2", conf=0.85, basis="term")
edge("DP8", "ClP2", conf=0.8, basis="term")
edge("ExP2", "ClP3", conf=0.8, basis="inferred")
edge("DP1", "ClP3", conf=0.7, basis="term")
# discussion
mention("LP1", "OpenP1")
mention("RP2", "OpenP1")
edge("TP7", "OpenP1", conf=0.7, basis="named", mention=True)  # "the learning rates mentioned above"
edge("DP9", "ClP5", conf=0.8, basis="term")
edge("ClP5", "ClP6", conf=0.8, basis="inferred")
edge("ClP6", "RP4", conf=0.75, basis="inferred")
edge("TP7", "RP4", conf=0.75, basis="named")          # "According to learning theory"
edge("TP2", "RP4", conf=0.85, basis="named")          # "Our normal mean estimation problem"
for t in ("OpenP2", "OpenP5", "OpenP7"):
    edge("DP1", t, conf=0.7, basis="term")
edge("DP11", "OpenP9", conf=0.7, basis="term", mention=True)  # by analogy: weakly D-monotonicity
edge("DP5", "OpenP4", conf=0.7, basis="term")         # limiting H
# inside proofs
S = sid
mention("TP5", S("Two points in the ball; use the full Lemma 1"))
mention("RP2", S("Two points in the ball; use the full Lemma 1"))
edge(S("ERM is the sample mean"), S("Expected negative log-likelihood"), conf=0.8)
edge(S("Expected negative log-likelihood"), S("Decompose around the true mean"), conf=0.8)
edge(S("Decompose around the true mean"), S("Compute the estimation error"), conf=0.8)
edge(S("Compute the estimation error"), S("Conclude global monotonicity"), conf=0.8)
edge(S("Expected risk of the two-point distribution"), S("Differentiate in q"), conf=0.8)
edge(S("Differentiate in q"), S("Evaluate at q = 0"), conf=0.8)
edge(S("Evaluate at q = 0"), S("Derivative of the risk difference"), conf=0.8)
edge(S("Derivative of the risk difference"), S("Conclude by continuity"), conf=0.8)
edge(S("Closed-form losses"), S("Limit b_1 to 0"), conf=0.8)
edge(S("Limit b_1 to 0"), S("Conclude for the squared loss"), conf=0.8)
edge(S("Squared loss"), S("Absolute loss"), conf=0.8, basis="named")   # "the same setting as for the squared loss"
edge(S("Absolute loss"), S("Hinge loss"), conf=0.8, basis="named")     # "the same solutions as we found for the absolute loss"
edge(S("Rewrite as weighted median problem"), S("Solve for the minimizer"), conf=0.8)
edge(S("Solve for the minimizer"), S("Positive difference for small b_1"), conf=0.8)
edge(S("Restrict to an interval"), S("Hinge equals absolute loss on the interval"), conf=0.8)
edge(S("ERM standard deviations"), S("Negative log-likelihoods"), conf=0.8)
edge(S("Negative log-likelihoods"), S("Limit b to 0"), conf=0.8)
edge(S("Limit b to 0"), S("Conclude"), conf=0.8)

graph = {
    "metadata": {
        "title": "Minimizers of the Empirical Risk and Risk Monotonicity",
        "arxiv_id": "1907.05476", "authors": ["Marco Loog", "Tom Viering", "Alexander Mey"], "year": 2019,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof", "computational"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP2", "PP3", "PP4", "PP5"],
             "note": "The proofs have no proof environment: each fills an unnumbered appendix subsection headed 'Theorem \\ref{...}'. They are prose proof nodes with named proves edges (0.9), and their section field is the subsection title the facts give ('Theorem 1', 'Lemma 1', ...)."},
            {"category": "type_uncertain", "nodes": ["DP8"],
             "note": "definition or problem: the sentence defines the ERM learner through an argmin; kept as definition because it introduces the learner $A_{\\mathrm{erm}}$ used by every result rather than posing an optimization problem the paper solves."},
            {"category": "type_uncertain", "nodes": ["RP1", "RP2"],
             "note": "remark or claim: both assert results without proof ('Using similar arguments, one can show', 'For many losses'); kept as remarks with rigor semi_formal."},
            {"category": "boundary_uncertain", "nodes": ["AP1", "TP3", "TP4"],
             "note": "The memorize paragraph is split into the procedure (three sentences, external algorithm), its cited monotonicity and the histogram-rule sentence; both monotonicity statements are treated as cited theorems."},
            {"category": "not_extracted", "nodes": [],
             "note": "Figure 1 (the numerically exact learning curves) is content only in images; the experimental observations are kept as numerical claims ClP1-ClP3. Related-work narrative (double descent, jamming, Shalev-Shwartz's VC quote) gets no nodes."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
for e in report["errors"]:
    print("ERR", e)
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
