"""Build the SARANGA v7 extraction of Kane 2012, 'The Correct Exponent for the
Gotsman-Linial Conjecture' (arXiv 1210.1283).

Nodes, types and spans were chosen by reading the prepared source; this script
only slices the chosen spans out of facts.json's `source` and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/kane_gotsman_linial_2012"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/kane_gotsman_linial_2012.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_kane_gotsman_linial_2012")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: (f"{s['number']} {s['title']}" if s["number"] else s["title"]) for s in facts["sections"]}


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


WSRC = ws(SRC)


def span(start, end, after=None):
    """Verbatim span from the first occurrence of `start` (at or after `after`)
    through the end of the next occurrence of `end`."""
    a = SRC.index(after) if after else 0
    i = SRC.index(start, a)
    j = SRC.index(end, i) + len(end)
    return ws(SRC[i:j])


def span2(start, end, end_after, after=None):
    """As span, but `end` is searched only after the text `end_after`."""
    a = SRC.index(after) if after else 0
    i = SRC.index(start, a)
    j = SRC.index(end, SRC.index(end_after, i)) + len(end)
    return ws(SRC[i:j])


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


def V(s):
    """A verbatim sub-span (assumption, conclusion, ...): checked against the source."""
    s = ws(s)
    assert s in WSRC, s
    return s


def sec_of(fid):
    return SEC[F[fid]["section"]]


nodes, edges = [], []
BY = {}


def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    BY[kw["id"]] = kw
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis is not None:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


def mention(s, t):
    """A \\ref that states a mention: added before finalize, no basis."""
    edge(s, t, "uses", 0.95, None, mention=True)


def steps(parent, items, start_seq):
    """items: (name, subclass, statement, short[, children, conf]); returns next seq."""
    seq = start_seq
    for k, it in enumerate(items, 1):
        nm, sub, st, short = it[:4]
        kids = it[4] if len(it) > 4 else None
        sid = f"PSP{seq}"
        seq += 1
        node(id=sid, type="proof_step", name=nm, statement=st, statement_short=short,
             subclass=sub, parent_id=parent, step_order=k, confidence=0.75,
             section=BY[parent]["section"], origin=BY[parent]["origin"])
        if kids:
            seq = steps(sid, kids, seq)
    return seq


S1, S2, S5, S6, S7, S8 = (SEC[x] for x in ("S1", "S2", "S5", "S6", "S7", "S8"))
S10, S11, S13, S14, S15, S16 = (SEC[x] for x in ("S10", "S11", "S13", "S14", "S15", "S16"))

# ======================= Section 1: Introduction =======================
node(id="CnjP1", type="conjecture", name="Gotsman-Linial Conjecture", statement=fact("F1"),
     section=S1, confidence=1.0, origin="external", origin_citation="Gotsman, Linial 1994",
     assumptions=[V(r"$f$ be a degree-$d$ polynomial threshold function in $n>1$ variables")],
     conclusions=[V(r"$$ \mathbb{AS}(f) \leq 2^{-n+1} \sum_{k=0}^{d-1} \binom{n}{\lfloor (n-k)/2 \rfloor}(n-\lfloor (n-k)/2 \rfloor). $$")],
     statement_short="The average sensitivity of a degree-$d$ PTF on $n$ variables is at most that of the PTF cutting the middle $d$ layers of the cube.",
     tags=["sensitivity", "polynomial_threshold_functions", "bound"])
node(id="RP1", type="remark", name="Tightness of the Gotsman-Linial bound",
     statement=span("It should be noted that if Conjecture", "middle $d$ layers of the hypercube."),
     section=S1, confidence=0.7, origin="external", origin_citation="standard (uncited)",
     statement_short="The conjectured bound would be attained by the product of linear forms cutting the middle $d$ layers of the hypercube.",
     tags=["tightness", "polynomial_threshold_functions"])
node(id="RP2", type="remark", name="Asymptotics of the Gotsman-Linial bound",
     statement=span("It is also of interest to note the asymptotics", r"$\Theta(d\sqrt{n})$."),
     section=S1, confidence=0.7, rigor="semi_formal",
     statement_short="For $n\\gg d^2$ the conjectured bound is $\\Theta(d\\sqrt{n})$.",
     tags=["asymptotics", "sensitivity"])
node(id="RP3", type="remark", name="Gotsman-Linial implies bounds on other sensitivity measures",
     statement=span("Furthermore, by results in", "several other measures of sensitivity."),
     section=S1, confidence=0.7, rigor="semi_formal",
     statement_short="Via reductions of Harsha-Klivans-Meka and Kane, the conjecture would give tight bounds on other sensitivity measures.",
     tags=["sensitivity", "reduction"])
node(id="TP1", type="theorem", name="Average sensitivity bound for PTFs (correct exponent)",
     statement=fact("F2"), section=S1, confidence=1.0, main=True,
     assumptions=[V(r"$f$ be a degree-$d$ polynomial threshold function in $n>1$ variables")],
     conclusions=[V(r"$$ \mathbb{AS}(f) \leq \sqrt{n}(\log(n))^{O(d\log(d))}2^{O(d^2\log(d))}. $$")],
     statement_short="A degree-$d$ PTF on $n$ variables has average sensitivity $\\sqrt{n}\\,(\\log n)^{O(d\\log d)}2^{O(d^2\\log d)}$.",
     tags=["sensitivity", "polynomial_threshold_functions", "bound"])
node(id="PP1", type="proof", name="Proof of the noise-sensitivity corollary by reduction",
     statement=span("Again by reductions from", "Gaussian average sensitivity of polynomial threshold functions."),
     section=S1, confidence=0.7, proves="CP1", proof_strategy=["direct"],
     statement_short="Cited reductions (Harsha-Klivans-Meka; Kane) turn the average-sensitivity bound into noise and Gaussian sensitivity bounds.",
     tags=["reduction"])
node(id="CP1", type="corollary", name="Noise sensitivity and Gaussian average sensitivity bounds for PTFs",
     statement=fact("F3"), section=S1, confidence=1.0, main=True, rigor="semi_formal",
     assumptions=[V(r"$f$ a degree-$d$ polynomial threshold function in $n>1$ variables"),
                  V(r"$1/2>\delta>0$")],
     conclusions=[V(r"$$ \mathbb{NS}_\delta(f) = \sqrt{\delta}(\log(\delta^{-1}))^{O(d\log(d))}2^{O(d^2\log(d))}, $$"),
                  V(r"$$ \mathbb{GAS}(f) = \sqrt{n}(\log(n))^{O(d\log(d))}2^{O(d^2\log(d))}. $$")],
     statement_short="Degree-$d$ PTFs have noise sensitivity $\\sqrt{\\delta}$ and Gaussian average sensitivity $\\sqrt{n}$ up to polylog and $2^{O(d^2\\log d)}$ factors.",
     tags=["noise_sensitivity", "polynomial_threshold_functions", "bound"])

# ---- 1.1 Previous work: cited prior results stated in prose ----
node(id="TP2", type="theorem", name="Degree-1 case of the Gotsman-Linial Conjecture",
     statement=span("The degree-$1$ case of Conjecture", "was known to Gotsman and Linial."),
     section=S2, confidence=0.7, origin="external", origin_citation="Gotsman, Linial 1994",
     statement_short="The Gotsman-Linial conjecture holds for linear threshold functions.",
     tags=["sensitivity", "linear_threshold_functions"])
node(id="TP3", type="theorem", name="First non-trivial PTF sensitivity bounds",
     statement=span("The first non-trivial bounds for higher degrees", r"$O_d(\delta^{1/O(d)})$."),
     section=S2, confidence=0.7, origin="external",
     origin_citation="Harsha, Klivans, Meka; Diakonikolas, Raghavendra, Servedio, Tan; combined STOC 2010",
     statement_short="Degree-$d$ PTFs have average sensitivity $O_d(n^{1-1/O(d)})$ and noise sensitivity $O_d(\\delta^{1/O(d)})$.",
     tags=["sensitivity", "bound"])
node(id="TP4", type="theorem", name="Gaussian noise sensitivity bound for PTFs",
     statement=span("For the special case of Gaussian noise sensitivity", r"$O(d\sqrt{\delta})$."),
     section=S2, confidence=0.7, origin="external", origin_citation="Kane 2010 (CCC)",
     statement_short="Degree-$d$ PTFs have Gaussian noise sensitivity $O(d\\sqrt{\\delta})$.",
     tags=["noise_sensitivity", "gaussian", "bound"])
node(id="TP5", type="theorem", name="Average sensitivity bound O(n^{5/6+c})",
     statement=span("More recently, in", "even as $d$ goes to infinity."),
     section=S2, confidence=0.7, origin="external", origin_citation="Kane 2012 (arXiv:1204.0543)",
     statement_short="Degree-$d$ PTFs have average sensitivity $O_{c,d}(n^{5/6+c})$ for every $c>0$.",
     tags=["sensitivity", "bound"])

# ---- 1.2 Overview: proof idea of the main theorem ----
node(id="PP2", type="proof", name="High-level proof idea of the main theorem",
     statement=span("Very roughly, our bound is obtained", "regularity lemma, completing the proof."),
     section=SEC["S3"], confidence=0.7, proves="TP1", proof_strategy=["induction", "probabilistic"],
     statement_short="Recursion on $n$ via splitting coordinates into blocks; strong anticoncentration plus invariance shows few blocks are non-constant.",
     tags=["proof_sketch"])

# ======================= Section 2: Background =======================
node(id="DP1", type="definition", name="Gaussian and Bernoulli random variable notation",
     statement=span("Throughout we will use $X,Y,Z$", "unless otherwise specified."),
     section=S5, confidence=0.85, definiendum=["$X,Y,Z$", "$A,B,C$"],
     tags=["notation", "gaussian", "bernoulli"])
node(id="DP2", type="definition", name="Directional derivative",
     statement=span(r"For a function $f:\mathbb{R}^n\rightarrow \mathbb{R}$, and a vector", r"$D_v f(x) = v \cdot \nabla f(x)$."),
     section=S5, confidence=0.85, origin="external", origin_citation="standard (uncited)",
     definiendum="$D_v f(x)$", genus="the directional derivative of $f$ at $x$",
     differentia=[V(r"in the direction of $v$")],
     tags=["calculus", "notation"])
node(id="DP3", type="definition", name="Polynomial threshold function",
     statement=fact("F4"), section=sec_of("F4"), confidence=1.0,
     origin="external", origin_citation="standard (uncited)",
     also_stated_at=[span("We recall that a (degree-$d$)", "polynomial $p$.")],
     definiendum="polynomial threshold function", genus="function $f:\\mathbb{R}^n\\rightarrow\\mathbb{R}$",
     differentia=[V(r"$$ f(x) = \textrm{sgn}(p(x)) $$ for some (degree-$d$) polynomial $p:\mathbb{R}^n\rightarrow\mathbb{R}$")],
     tags=["polynomial_threshold_functions", "foundational"])
node(id="DP4", type="definition", name="Gaussian and Bernoulli L^t norms",
     statement=fact("F5"), section=sec_of("F5"), confidence=1.0,
     origin="external", origin_citation="standard (uncited)",
     definiendum=["$|f|_t$", "$|f|_{B,t}$"],
     statement_short="$|f|_t$ and $|f|_{B,t}$ are the $L^t$ norms of $f$ under standard Gaussian and Bernoulli input.",
     tags=["norms", "foundational"])
node(id="LP1", type="lemma", name="Equality of Gaussian and Bernoulli L^2 norms",
     statement=fact("F6"), section=sec_of("F6"), confidence=1.0,
     assumptions=[V(r"$p$ is a multilinear polynomial")], conclusions=[V(r"$$ |p|_2 = |p|_{B,2} $$")],
     tags=["norms", "multilinear_polynomials"])
node(id="PP3", type="proof", name="Proof of L^2 norm equality", statement=fact("F7"),
     section=sec_of("F7"), confidence=1.0, proves="LP1", proof_strategy=["direct"],
     statement_short="Monomials $\\prod_{i\\in S}x_i$ are orthonormal for both Gaussian and Bernoulli measures.")
node(id="LP2", type="lemma", name="Hypercontractivity", statement=fact("F8"), section=sec_of("F8"),
     confidence=1.0, origin="external", origin_citation="Bonami 1970; Nelson 1973",
     assumptions=[V(r"$p$ be a polynomial of degree-$d$"), V(r"$t\geq 2$ a real number")],
     conclusions=[V(r"$$ |p|_{t} \leq \sqrt{t-1}^d |p|_{2}, \ \ \ |p|_{B,t} \leq \sqrt{t-1}^d |p|_{B,2}. $$")],
     statement_short="For degree-$d$ $p$, $|p|_t\\le\\sqrt{t-1}^d|p|_2$ under Gaussian and Bernoulli inputs.",
     tags=["hypercontractivity", "moments"])
node(id="CP2", type="corollary", name="Concentration of low-degree polynomials", statement=fact("F9"),
     section=sec_of("F9"), confidence=1.0, origin="external", origin_citation="Kane 2012 (arXiv:1204.0543)",
     assumptions=[V(r"$p:\mathbb{R}^n\rightarrow \mathbb{R}$ a degree-$d$ polynomial $N>0$")],
     conclusions=[V(r"$$ \textrm{Pr}(|p(X)| > N|p|_{2}) = O\left(2^{-(N/2)^{2/d}} \right), \ \ \ \textrm{Pr}(|p(A)| > N|p|_{B,2}) = O\left(2^{-(N/2)^{2/d}} \right). $$")],
     statement_short="A degree-$d$ polynomial exceeds $N$ times its $L^2$ norm with probability $O(2^{-(N/2)^{2/d}})$.",
     tags=["concentration", "tail_bound"])
node(id="DP5", type="definition", name="Anticoncentration results",
     statement=span("In addition to this concentration result, we will also need", "with too large a probability)."),
     section=S6, confidence=0.65, origin="external", origin_citation="standard (uncited)",
     definiendum="anticoncentration results",
     tags=["anticoncentration"])
node(id="PP4", type="proof", name="Weak anticoncentration via Paley-Zygmund",
     statement=span("For starters, applying the Paley-Zygmund inequality", "``weak anticoncentration'':"),
     section=S6, confidence=0.7, proves="CP3", proof_strategy=["probabilistic"],
     statement_short="Apply the Paley-Zygmund inequality to $p^2$.")
node(id="CP3", type="corollary", name="Weak Anticoncentration", statement=fact("F10"),
     section=sec_of("F10"), confidence=1.0,
     assumptions=[V(r"$p$ be a degree-$d$ polynomial in $n$ variables")],
     conclusions=[V(r"$$ \textrm{Pr}\left(|p(X)|\geq |p|_2/2\right) \geq 9^{-d}/2, \ \ \ \textrm{Pr}\left(|p(A)|\geq |p|_{B,2}/2\right) \geq 9^{-d}/2. $$")],
     statement_short="A degree-$d$ polynomial is at least half its $L^2$ norm with probability $\\ge 9^{-d}/2$, Gaussian or Bernoulli.",
     tags=["anticoncentration"])
node(id="RP4", type="remark", name="Weak anticoncentration is essentially optimal on the hypercube",
     statement=span("While the bounds in Corollary", "with probability $1-2^{-d}$."),
     section=S6, confidence=0.75, rigor="semi_formal",
     statement_short="On Bernoulli inputs a nonzero degree-$d$ polynomial can vanish with probability $1-2^{-d}$.",
     tags=["anticoncentration", "bernoulli"])
node(id="LP3", type="lemma", name="Carbery and Wright", statement=fact("F11"), section=sec_of("F11"),
     confidence=1.0, origin="external", origin_citation="Carbery, Wright 2001",
     assumptions=[V(r"$p$ is a degree-$d$ polynomial"), V(r"$\epsilon>0$")],
     conclusions=[V(r"$$ \textrm{Pr}(|p(X)| \leq \epsilon|p|_2) = O(d\epsilon^{1/d}). $$")],
     statement_short="Gaussian anticoncentration: $\\Pr(|p(X)|\\le\\epsilon|p|_2)=O(d\\epsilon^{1/d})$.",
     tags=["anticoncentration", "gaussian"])
node(id="LP4", type="lemma", name="Strong Anticoncentration", statement=fact("F12"), section=sec_of("F12"),
     confidence=1.0, origin="external", origin_citation="Kane 2011 (FOCS, small PRG for PTFs)",
     assumptions=[V(r"$p$ be a non-zero degree-$d$ polynomial"), V(r"$\epsilon>0$")],
     conclusions=[V(r"$$ \textrm{Pr}(|p(X)| \leq \epsilon |D_Y p(X)|) = O(d^2 \epsilon). $$")],
     statement_short="A Gaussian polynomial is rarely much smaller than a random directional derivative: $\\Pr(|p|\\le\\epsilon|D_Yp|)=O(d^2\\epsilon)$.",
     tags=["anticoncentration", "gaussian", "derivative"])
node(id="PP5", type="proof", name="Proof of strong anticoncentration", statement=fact("F13"),
     section=sec_of("F13"), confidence=1.0, proves="LP4", proof_strategy=["probabilistic", "geometric"],
     statement_short="Rotate $(X,Y)$ by a random angle so the derivative becomes $\\partial_\\theta$, then bound the log-derivative of a degree-$2d$ polynomial on the circle. Union bound over its roots.")
p5 = steps("PP5", [
    ("Rotated Gaussian pair", "introduce_variable",
     span("For real number $\\theta$ let", "are independent standard Gaussians.", after="\\label{stronganticoncentrationLem}"),
     "Define $X_\\theta,Y_\\theta$, still independent standard Gaussians."),
    ("Average over a random angle", "algebraic_manipulation",
     span("Taking $\\theta$ to be uniformly distributed", "\\end{align*}", after="\\label{stronganticoncentrationLem}"),
     "Rewrite the probability as an average over a uniform angle $\\theta$ of the event with $\\partial_\\theta$."),
    ("Claim: inner probability is O(d^2 eps)", "conclude",
     span("We claim that for any $X,Y$ that do not leave", "This completes our proof.", after="\\label{stronganticoncentrationLem}"),
     "For each fixed $X,Y$, the angle-probability is $O(d^2\\epsilon)$.",
     [("Laurent polynomial in e^{i theta}", "algebraic_manipulation",
       span("We may write $p(X_\\theta)$ as a degree-$d$", "of degree at most $2d$."),
       "Write $p(X_\\theta)=e^{-id\\theta}q(e^{i\\theta})$ with $\\deg q\\le 2d$."),
      ("Ratio bounded by log-derivative of q", "bound_estimate",
       span("Letting $z=e^{i\\theta}$ we have that", "\\right|.\n$$"),
       "Bound the ratio by $d+|q'(z)/q(z)|$."),
      ("Reduce to the log-derivative event", "setup",
       span("Now if $\\epsilon > 1/(2d)$", "at most $1/(2\\epsilon)$."),
       "Trivial for $\\epsilon>1/(2d)$; else it suffices to bound when $|q'/q|$ is large."),
      ("Factor q over its roots", "bound_estimate",
       span("We may factor $q$ as", "\\end{align*}", after="Now if $\\epsilon > 1/(2d)$"),
       "Factor $q$ and bound $|q'/q|\\le 2d/\\min_i|z-r_i|$."),
      ("Event forces z near a root", "bound_estimate",
       span("Hence we have that $|p(X_\\theta)| \\leq", "for some $i$."),
       "The bad event forces $|z-r_i|<4d\\epsilon$ for some root."),
      ("Union bound over roots", "conclude",
       span("By the union bound over $i$", "This completes our proof."),
       "Union bound over at most $2d$ roots gives $O(d^2\\epsilon)$."),
      ]),
], 1)
node(id="RP5", type="remark", name="Optimal strong anticoncentration bound", statement=fact("F17"),
     section=sec_of("F17"), confidence=1.0, rigor="semi_formal",
     statement_short="A tighter analysis gives the optimal $O(d\\log(d)\\epsilon)$.",
     tags=["anticoncentration"])
node(id="LP5", type="lemma", name="Average size of the derivative", statement=fact("F18"), section=sec_of("F18"),
     confidence=1.0, origin="external", origin_citation="Kane 2012 (arXiv:1204.0543)",
     assumptions=[V(r"$p$ a degree-$d$ polynomial")],
     conclusions=[V(r"$$ \textrm{Var}(p(X)) \leq \mathbb{E}[|D_Y p(X)|^2] = \mathbb{E}[|\nabla p(X)|^2] \leq d \textrm{Var}(p(X)). $$")],
     statement_short="$\\mathrm{Var}(p(X))\\le\\mathbb{E}|D_Yp(X)|^2=\\mathbb{E}|\\nabla p(X)|^2\\le d\\,\\mathrm{Var}(p(X))$.",
     tags=["derivative", "variance", "gaussian"])

# ---- 2.3 Sensitivity and influence ----
node(id="DP6", type="definition", name="Influence", statement=fact("F19"), section=sec_of("F19"),
     confidence=1.0, origin="external", origin_citation="standard (uncited)",
     definiendum="$\\textrm{Inf}_i(f)$",
     statement_short="$\\mathrm{Inf}_i(f)$ is the expected variance of $f$ in coordinate $i$; equivalently $\\frac14\\mathbb{E}|f(A)-f(A^i)|^2$ or $|\\partial_i f|_2^2$.",
     tags=["influence", "boolean_functions", "foundational"])
node(id="PP6", type="proof", name="Total influence from derivative size",
     statement=span("The last definition may be combined with Lemma", "the following Corollary:"),
     section=S7, confidence=0.85, proves="CP4", proof_strategy=["direct"],
     statement_short="Combine $\\mathrm{Inf}_i=|\\partial_i p|_2^2$ with the derivative-size lemma.")
node(id="CP4", type="corollary", name="Total influence bounds", statement=fact("F20"), section=sec_of("F20"),
     confidence=1.0,
     assumptions=[V(r"$p$ is a multilinear, degree-$d$ polynomial in $n$ variables")],
     conclusions=[V(r"$$ \textrm{Var}(p(A)) \leq \sum_{i=1}^n \textrm{Inf}_i(p) \leq d\textrm{Var}(p(A)). $$")],
     statement_short="Total influence of a multilinear degree-$d$ polynomial lies between $\\mathrm{Var}$ and $d\\,\\mathrm{Var}$.",
     tags=["influence", "variance"])
node(id="DP7", type="definition", name="tau-regular polynomial", statement=fact("F21"), section=sec_of("F21"),
     confidence=1.0, origin="external", origin_citation="standard (uncited)",
     definiendum="$\\tau$-regular", genus="polynomial $p$",
     differentia=[V(r"$$ \textrm{Inf}_i(p) \leq \tau \textrm{Var}(p(A)) $$ for all $i$")],
     tags=["regularity", "influence"])
node(id="DP8", type="definition", name="Average sensitivity", statement=fact("F22"), section=sec_of("F22"),
     confidence=1.0, origin="external", origin_citation="standard (uncited)",
     definiendum="$\\mathbb{AS}(f)$", tags=["sensitivity", "influence"])
node(id="DP9", type="definition", name="Maximal average sensitivity MAS and MRAS", statement=fact("F23"),
     section=sec_of("F23"), confidence=1.0, definiendum=["$\\textrm{MAS}(d,n)$", "$\\textrm{MRAS}(d,n,\\tau)$"],
     statement_short="$\\mathrm{MAS}(d,n)$ is the largest average sensitivity of a PTF of degree $\\le d$ in $\\le n$ variables; MRAS restricts to $\\tau$-regular ones.",
     tags=["sensitivity", "extremal"])

# ---- 2.4 Invariance and regularity ----
node(id="TP6", type="theorem", name="The Invariance Principle", statement=fact("F24"), section=sec_of("F24"),
     confidence=1.0, origin="external", origin_citation="Mossel, O'Donnell, Oleszkiewicz 2005",
     assumptions=[V(r"$p$ is a $\tau$-regular, degree-$d$ multilinear polynomial"), V(r"$t\in \mathbb{R}$")],
     conclusions=[V(r"$$ \left| \textrm{Pr}(p(X) \leq t) - \textrm{Pr}(p(A)\leq t)\right| = O(d\tau^{1/(8d)}). $$")],
     statement_short="Gaussian and Bernoulli CDFs of a $\\tau$-regular multilinear degree-$d$ polynomial differ by $O(d\\tau^{1/(8d)})$.",
     tags=["invariance_principle", "regularity"])
node(id="PrP1", type="proposition", name="Invariance for comparing two polynomials", statement=fact("F25"),
     section=sec_of("F25"), confidence=1.0,
     assumptions=[V(r"$p$ and $q$ be degree-$d$, multilinear polynomials in $n$ variables"),
                  V(r"for some $\tau>0$ that $\textrm{Inf}_i(p),\textrm{Inf}_i(q)\leq \tau$ for all $i$"),
                  V(r"$|p+q|_2,|p-q|_2\geq 1.$")],
     conclusions=[V(r"$$ \textrm{Pr}(|p(A)|\leq |q(A)|) = \textrm{Pr}(|p(X)|\leq |q(X)|) + O(d\tau^{1/(8d)}). $$")],
     statement_short="For low-influence multilinear $p,q$ with $|p\\pm q|_2\\ge1$, $\\Pr(|p|\\le|q|)$ is the same for Bernoulli and Gaussian input up to $O(d\\tau^{1/(8d)})$.",
     tags=["invariance_principle"])
node(id="PP7", type="proof", name="Proof of the two-polynomial invariance principle", statement=fact("F26"),
     section=sec_of("F26"), confidence=1.0, proves="PrP1", proof_strategy=["probabilistic", "direct"],
     statement_short="Reduce to $\\Pr(r\\ge0, s\\ge0)$ with $r=q-p$, $s=q+p$; smooth the indicator and apply Mossel's multidimensional invariance. Carbery-Wright controls the smoothing error.")
node(id="EP1", type="equation", name="Reformulated orthant-probability inequality", statement=fact("F27"),
     section=sec_of("F27"), confidence=1.0,
     statement_short="$\\Pr(r(A)\\ge0,s(A)\\ge0)\\le\\Pr(r(X)\\ge0,s(X)\\ge0)+O(d\\tau^{1/(8d)})$.")
A7 = "\\label{absInvProp}"
p7 = steps("PP7", [
    ("One direction suffices", "setup",
     span("We note that it suffices to prove only that", "interchanging $p$ and $q$.", after=A7),
     "Prove only the upper bound; the lower bound follows by swapping $p,q$."),
    ("Split absolute value into two one-sided events", "setup",
     span("Note that\n$$", "+ O(d\\tau^{1/(8d)}).\n$$", after=A7),
     "Split $|p|\\le|q|$ into $|p|\\le q$ and $|p|\\le -q$; suffices to handle one."),
    ("Change variables r=q-p, s=q+p", "setup",
     span("Letting $r=q-p$ and $s=q+p$", "we may assume that $|r|_2=|s|_2=1$.", after=A7),
     "Reformulate as the orthant inequality for $r,s$, normalised to unit norm."),
    ("Smooth cutoff function", "introduce_variable",
     span("Let $\\rho$ be a smooth function", ":= \\rho(r(x))\\rho(s(x)).\n$$", after=A7),
     "Define a smooth cutoff $\\rho$ with derivative bounds and $g=\\rho(r)\\rho(s)$."),
    ("Indicator dominated by g", "bound_estimate",
     span("Since $g(x)=1$ whenever", "\\leq \\mathbb{E}[g(A)].\n$$", after=A7),
     "The Bernoulli orthant probability is at most $\\mathbb{E}[g(A)]$."),
    ("Claim: E[g] invariant", "apply_lemma",
     span("We claim that\n$$", "= O(d\\tau^{1/(8d)})$.", after=A7),
     "$|\\mathbb{E}g(A)-\\mathbb{E}g(X)|\\le 2^{O(d)}\\tau^{1/8}$.",
     [("Apply Mossel's invariance theorem", "apply_lemma",
       span("This follows immediately from Theorem 4.1 of", "$B=O(\\tau^{-3/8})$."),
       "Theorem 4.1 of Mossel (GAFA 2010) with $B=O(\\tau^{-3/8})$."),
      ("Convert to the target error", "bound_estimate",
       span("Notice that if $\\tau > d^{-d}$", "= O(d\\tau^{1/(8d)})$."),
       "Trivial for $\\tau>d^{-d}$; otherwise $2^{O(d)}\\tau^{1/8}=O(d\\tau^{1/(8d)})$."),
      ]),
    ("Bound E[g(X)] by orthant plus thin slabs", "bound_estimate",
     span("We now need to bound the expectation of $g(X)$.", "+ \\textrm{Pr}(|s(X)| \\leq \\tau^{1/8}).\n$$", after=A7),
     "$\\mathbb{E}g(X)$ is at most the Gaussian orthant probability plus two slab probabilities."),
    ("Apply Carbery-Wright to the slabs", "apply_lemma",
     span("By Lemma \\ref{anticoncentrationLem}, this is at most", "+ O(d\\tau^{1/(8d)}).\n$$", after=A7),
     "Carbery-Wright bounds the slabs by $O(d\\tau^{1/(8d)})$."),
    ("Chain the inequalities", "conclude",
     span("Thus,\n\\begin{align*}", "and completes our proof.", after=A7),
     "Chain the three bounds to get the reformulated inequality."),
], p5)

node(id="TP7", type="theorem", name="Regularity lemma for PTFs (Diakonikolas, Servedio, Tan, Wan)",
     statement=fact("F29"), section=sec_of("F29"), confidence=1.0, origin="external",
     origin_citation="Diakonikolas, Servedio, Tan, Wan 2010 (CCC)",
     assumptions=[V(r"$f(x) = sign(p(x))$ be any degree-$d$ PTF"), V(r"Fix any $\tau > 0$.")],
     conclusions=[V(r"$f$ is equivalent to a decision tree $T$ , of depth $$ \textrm{depth}(d,\tau) = \frac{1}{\tau}\cdot (d \log (\tau^{-1}))^{O(d)} $$ with variables at the internal nodes and a degree-$d$ PTF $f_\rho = \textrm{sgn}(p_\rho)$ at each leaf $\rho$"),
                  V(r"with probability at least $1 -\tau$, a random path from the root reaches a leaf $\rho$ such that $f_\rho$ is $\tau$-close to some $\tau$-regular degree-$d$ PTF.")],
     statement_short="Every degree-$d$ PTF is a decision tree of depth $\\tau^{-1}(d\\log\\tau^{-1})^{O(d)}$ whose random leaf is w.p. $1-\\tau$ close to a $\\tau$-regular PTF.",
     tags=["regularity", "decision_tree"])
node(id="PrP2", type="proposition", name="Strong regularity lemma", statement=fact("F30"), section=sec_of("F30"),
     confidence=1.0, rigor="semi_formal",
     assumptions=[V(r"$p$ be a degree-$d$ polynomial on the hypercube"),
                  V(r"$1/4> \tau,\epsilon,\delta >0$ be real numbers")],
     conclusions=[V(r"$p$ can be written as a decision tree of depth at most $$ D = \tau^{-1}\left(d\log(\tau^{-1})\log(\epsilon^{-1})\right)^{O(d)}\log(\delta^{-1}) $$ with variables at the internal nodes and a degree-$d$ polynomial threshold function $f_\rho = \textrm{sgn}(p_\rho)$ at each leaf $\rho$"),
                  V(r"for a random leaf, $\rho$, with probability $1-\delta$ we have that $p_\rho$ is either $\tau$-regular, or constant sign with probability at least $1-\epsilon$.")],
     statement_short="A degree-$d$ polynomial is a shallow decision tree whose random leaf is, w.p. $1-\\delta$, $\\tau$-regular or of sign constant w.p. $1-\\epsilon$.",
     tags=["regularity", "decision_tree"])
node(id="LP6", type="lemma", name="One-step regularity lemma", statement=fact("F31"), section=sec_of("F31"),
     confidence=1.0,
     assumptions=[V(r"$p$ be a degree-$d$ polynomial on the hypercube"), V(r"$1/4 > \tau,\epsilon>0$ be real numbers")],
     conclusions=[V(r"There exists a set $S$ of coordinates with $$ |S| \leq \tau^{-1}\left(d\log(\tau^{-1})\log(\epsilon^{-1})\right)^{O(d)} $$ so that after assigning random values to the coordinates of $S$, with probability at least $2^{-O(d)}$ over the choice of assignments, the restricted polynomial $p_\rho$ is either $\tau$-regular or has constant sign with probability at least $1-\epsilon$.")],
     statement_short="Restricting a small set of high-influence coordinates makes $p$, with probability $2^{-O(d)}$, $\\tau$-regular or nearly constant in sign.",
     tags=["regularity", "random_restriction"])
node(id="PP8", type="proof", name="Proof of the one-step regularity lemma", statement=fact("F32"),
     section=sec_of("F32"), confidence=1.0, proves="LP6", proof_strategy=["probabilistic", "case_analysis"],
     statement_short="Restrict all high-influence coordinates; weak anticoncentration keeps the norm, concentration with a dyadic union bound keeps influences small. Then regular or mean-dominated, hence constant sign.")
node(id="EP2", type="equation", name="Restricted norm stays large", statement=fact("F33"),
     section=sec_of("F33"), confidence=1.0)
node(id="EP3", type="equation", name="Restricted maximal influence is small", statement=fact("F34"),
     section=sec_of("F34"), confidence=1.0)
A8 = "\\label{oneStepRegLem}"
p8 = steps("PP8", [
    ("WLOG multilinear and normalised", "setup",
     span("We assume without loss of generality", "with $|p|_2=1$.", after=A8),
     "Assume $p$ multilinear with $|p|_2=1$."),
    ("Choose S as the high-influence coordinates", "introduce_variable",
     span("We take $S$ to simply be", "for $M$ a sufficiently large constant.", after=A8),
     "Let $S$ be all coordinates of influence above $\\tau(d\\log\\tau^{-1}\\log\\epsilon^{-1})^{-Md}$."),
    ("Size of S from total influence", "bound_estimate",
     span("We have that $|S|$ will be", "is at most $d$.", after=A8),
     "Total influence $\\le d$ bounds $|S|$."),
    ("Claim: both (2) and (3) hold with probability 2^{-O(d)}", "other",
     span("We claim that with probability at least", "which is sufficiently small.", after=A8),
     "With probability $2^{-O(d)}$ the restricted norm stays $\\ge 1/2$ and all influences become small.",
     [("Norm stays large by weak anticoncentration", "apply_lemma",
       span("As for Equation \\eqref{smallResEqn}", "holds with probability $2^{-O(d)}$."),
       "$|p_\\rho|_2^2$ is a degree-$2d$ polynomial of mean 1; weak anticoncentration gives (2)."),
      ("Remaining task for influences", "setup",
       span("We now need to show that Equation \\eqref{maxInfEqn}", "half of this probability."),
       "Show (3) fails with at most half that probability."),
      ("Restricted influence as a degree-2d polynomial", "apply_lemma",
       span("We note that for each $i$ that $\\textrm{Inf}_i(p_\\rho)$", "= 2^{O(d)}\\textrm{Inf}_i(p)$."),
       "Each restricted influence is a degree-$2d$ polynomial with $L^2$ norm $2^{O(d)}\\mathrm{Inf}_i(p)$."),
      ("Tail bound for one coordinate", "bound_estimate",
       span("Now, for each $i\\not\\in S$", "\\end{align*}", after="We note that for each $i$ that $\\textrm{Inf}_i(p_\\rho)$"),
       "Concentration bounds the probability a single influence becomes too large."),
      ("Dyadic union bound over coordinates", "bound_estimate",
       span("Since there are at most $d 2^k m^{-1}$", "which is sufficiently small."),
       "Group coordinates by dyadic influence and sum the tail bounds."),
      ]),
    ("Split on the restricted variance", "case_split",
     span("Now if Equations \\ref{smallResEqn} and", "\\leq (4\\log(\\epsilon^{-1}))^{-d/2}.$", after=A8),
     "Either the variance is large (then $\\tau$-regular) or small."),
    ("Small variance gives a dominant mean", "bound_estimate",
     span("In the latter case, since", "\\leq (4\\log(\\epsilon^{-1}))^{-d/2}.$", after=A8),
     "Then $|\\mu|\\ge1/2$ while $|p_\\rho-\\mu|_2$ is small."),
    ("Concentration gives constant sign", "conclude",
     span("Therefore, by Corollary \\ref{concentrationCor}, we have with probability at least $1-\\epsilon$", "This completes our proof.", after=A8),
     "Concentration keeps $p_\\rho$ within $|\\mu|$ of $\\mu$, so its sign is constant w.p. $1-\\epsilon$."),
], p7)
node(id="PP9", type="proof", name="Proof of the strong regularity lemma by iteration",
     statement=span("Proposition \\ref{regLem2Prop} now follows from applying", "$2^{O(d)}\\log(\\delta^{-1})$ times."),
     section=S8, confidence=0.85, proves="PrP2", proof_strategy=["construction"],
     statement_short="Iterate the one-step regularity lemma on unfinished leaves $2^{O(d)}\\log\\delta^{-1}$ times.")

# ======================= Section 3: Overview =======================
node(id="ClP1", type="claim", name="Weaker bound sqrt(n) exp(O(d loglog n)^2)",
     statement=span("We begin by providing a somewhat detailed sketch", "\\right).\n$$", after="\\label{weakBoundSec}"),
     section=S10, confidence=0.7, rigor="semi_formal",
     assumptions=[], conclusions=[V(r"$$ \textrm{MAS}(d,n) \leq \sqrt{n}\exp\left( O(d \log\log(n))^2 \right). $$")],
     statement_short="$\\mathrm{MAS}(d,n)\\le\\sqrt{n}\\exp(O(d\\log\\log n)^2)$.",
     tags=["sensitivity", "bound"])
node(id="PP10", type="proof", name="Sketch of the weaker bound via good blocks",
     statement=span("Starting with a polynomial threshold function $f=", "which gives the bound required."),
     section=S10, confidence=0.7, proves="ClP1", proof_strategy=["induction", "probabilistic"],
     statement_short="Regularize, split coordinates into $b$ blocks and count 'good' blocks via strong anticoncentration plus invariance. Recursion $\\mathrm{MAS}(d,n)\\lesssim O(\\log n)^d n^{1/(16d)}\\mathrm{MAS}(d,n^{1-1/(8d)})$.")
A10 = "Starting with a polynomial threshold function $f="
p10 = steps("PP10", [
    ("Reduce to the regular case", "apply_lemma",
     span(A10, "in the process."), "Theorem 14 reduces to an $n^{-1/2}$-regular $p$."),
    ("Split into blocks", "introduce_variable",
     span("We then split the coordinates into $b$ blocks", "block of coordinates.", after=A10),
     "Split into $b=n^{1/\\Theta(d)}$ blocks; sensitivity is the sum over random block restrictions."),
    ("Good blocks", "apply_lemma",
     span("We note that by Corollary \\ref{concentrationCor} that if any", "\\emph{good}.", after=A10),
     "By concentration, blocks with mean $\\gg$ standard deviation are constant; the rest are 'good'."),
    ("Sensitivity bounded by good blocks", "bound_estimate",
     span("We thus have that the average sensitivity of $f$ is bounded", "\\textrm{MAS}(d,n/b)$.", after=A10),
     "$\\mathbb{AS}(f)\\le\\mathbb{E}[\\#\\text{good}]\\cdot\\mathrm{MAS}(d,n/b)$."),
    ("Good blocks via derivative ratio", "bound_estimate",
     span2("It is not hard to show that a polynomial $q$", "\\right)^2\\right).\n$$", "Or more tractably", after=A10),
     "Bound the number of good blocks by the expectation of the derivative-to-value ratio."),
    ("Ratio tail from strong anticoncentration and invariance", "apply_lemma",
     span("On the other hand, we can use Lemma", "for each $k$.", after=A10),
     "$\\Pr(|D_Bp|/|p|>\\sqrt{k})\\approx k^{-1/2}$."),
    ("Recursive bound", "conclude",
     span("This lets us bound the expected number of good blocks", "which gives the bound required.", after=A10),
     "Expected good blocks $O(\\log n)^d\\sqrt{b}$; recursion gives the bound."),
], p8)
node(id="RP6", type="remark", name="Loss in the good-block argument and the fix",
     statement=span("Unfortunately, in the above argument, the requirement", "which we do in the next Section."),
     section=S10, confidence=0.7,
     statement_short="Treating blocks as good/bad loses $\\log(n)^d$ per recursion; tracking the value-to-derivative ratio loses only $\\mathrm{poly}(d)$.",
     tags=["proof_technique"])
node(id="DP10", type="definition", name="alpha and beta functions", statement=fact("F37"), section=sec_of("F37"),
     confidence=1.0, definiendum=["$\\alpha(p)$", "$\\beta(p)$"],
     statement_short="$\\alpha(p)=\\mathbb{E}\\min(1,|D_Bp(A)|^2/|p(A)|^2)$ (Bernoulli), $\\beta(p)$ the Gaussian analogue.",
     tags=["derivative", "anticoncentration"])
node(id="DP11", type="definition", name="MASa and MRASa", statement=fact("F38"), section=sec_of("F38"),
     confidence=1.0, definiendum=["$\\textrm{MASa}(d,n,a)$", "$\\textrm{MRASa}(d,n,a,\\tau)$"],
     statement_short="Maximum average sensitivity of PTFs of degree $\\le d$ in $\\le n$ variables with $\\alpha(p)\\le a$ (MRASa: also $\\tau$-regular).",
     tags=["sensitivity", "extremal"])
node(id="PrP3", type="proposition", name="Main proposition: MASa bound", statement=fact("F39"),
     section=sec_of("F39"), confidence=1.0,
     assumptions=[V(r"$p$ is a polynomial of degree at most $d$ in at most $n$ variables with $\alpha(p)\leq a$")],
     conclusions=[V(r"$$ \textrm{MASa}(d,n,a) \leq a\sqrt{n}(\log(n))^{O(d\log(d))}2^{O(d^2\log(d))}. $$")],
     statement_short="PTFs with $\\alpha(p)\\le a$ have average sensitivity $\\le a\\sqrt{n}(\\log n)^{O(d\\log d)}2^{O(d^2\\log d)}$.",
     tags=["sensitivity", "bound"])
node(id="PP11", type="proof", name="Main theorem from the main proposition",
     statement=span("Theorem \\ref{newMainThm} will follow as an immediate Corollary", "Proposition \\ref{newMainProp}."),
     section=S11, confidence=0.85, proves="TP1", proof_strategy=["direct"],
     statement_short="Apply the main proposition with $a=1$, since $\\alpha(p)\\le1$ always.")
node(id="LP7", type="lemma", name="Strong anticoncentration with beta", statement=fact("F40"), section=sec_of("F40"),
     confidence=1.0,
     assumptions=[V(r"$p$ be a degree-$d$ polynomial in any number of variables"), V(r"$1>\epsilon>0$ a real number")],
     conclusions=[V(r"$$ \textrm{Pr}(|p(X)| \leq \epsilon |D_Y p(X)|) = O(d^3\beta(p) \epsilon). $$")],
     statement_short="Strong anticoncentration refined by $\\beta(p)$: $\\Pr(|p|\\le\\epsilon|D_Yp|)=O(d^3\\beta(p)\\epsilon)$.",
     tags=["anticoncentration", "gaussian", "derivative"])
node(id="PP12", type="proof", name="Proof of strong anticoncentration with beta", statement=fact("F41"),
     section=sec_of("F41"), confidence=1.0, proves="LP7", proof_strategy=["case_analysis", "probabilistic"],
     statement_short="Reuse the rotation argument; split on whether the constant Fourier coefficient of $g(\\theta)$ dominates. If not, the log-derivative is large with constant probability, so the event costs a $\\beta(p)$ factor.")
A12 = "\\label{alphaStrongAnticoncentrationLem}"
p12 = steps("PP12", [
    ("Large epsilon is trivial", "case_split",
     span("If $\\epsilon \\geq d^{-3}$", "Thus we may assume that $\\epsilon \\leq d^{-3}$.", after=A12),
     "For $\\epsilon\\ge d^{-3}$ the bound is at most $\\beta(p)$; assume $\\epsilon\\le d^{-3}$."),
    ("Reduce via the rotation argument", "apply_lemma",
     span("For random $X$,$Y$, let $g(\\theta)", "\\right).\n$$", after=A12),
     "By the proof of strong anticoncentration, the probability is $O(d^2\\epsilon)\\Pr(\\exists\\theta: |g'/g|>\\epsilon^{-1})$."),
    ("Dominant constant coefficient excludes large ratio", "bound_estimate",
     span("We note that $g(\\theta) = \\sum_{m=-d}^d", "\\right).\n$$", after=A12),
     "If $|a_0|>2\\sum_{m\\ne0}|a_m|$ then $|g'/g|\\le d<\\epsilon^{-1}$; so only the other case counts."),
    ("Otherwise ratio is large with constant probability", "bound_estimate",
     span("When $|a_0| \\leq 2 \\sum_{m\\neq 0} |a_m|$, we have", "with constant probability.", after=A12),
     "If $a_0$ does not dominate, $|g'/g|\\ge1/(8d)$ with constant probability in $\\theta$."),
    ("Conclude with beta", "conclude",
     span("Hence we have that\n\\begin{align*}", "\\end{align*}", after="with constant probability."),
     "Convert to $\\Pr(|p|\\le 8d|D_Yp|)$ and bound it by $\\beta(p)$."),
], p10)

# ======================= Section 4: Proof of the main theorem =======================
node(id="PrP4", type="proposition", name="Recursive bound in the regular case", statement=fact("F43"),
     section=sec_of("F43"), confidence=1.0,
     assumptions=[V(r"$d,n,\tau,a>0$ be real numbers"), V(r"$b\leq n$ be a positive integer")],
     conclusions=[V(r"$$ \textrm{MRASa}(d,n,a,\tau) \leq b\mathbb{E}_{\aleph}[\textrm{MASa}(d,n/b+1,\aleph)] $$ for some non-negative random variable $\aleph$ with $\mathbb{E}[\aleph]=O(d^3 a b^{-1/2} + d^4 \tau^{1/(8d)}).$")],
     statement_short="For regular PTFs, average sensitivity is at most $b$ times that of PTFs on $n/b+1$ variables whose $\\alpha$ has mean $O(d^3ab^{-1/2}+d^4\\tau^{1/(8d)})$.",
     tags=["sensitivity", "recursion", "regularity"])
node(id="PP13", type="proof", name="Proof of the regular-case recursion", statement=fact("F44"),
     section=sec_of("F44"), confidence=1.0, proves="PrP4", proof_strategy=["probabilistic", "direct"],
     statement_short="Split coordinates into $b$ blocks and bound $\\sum_\\ell\\mathbb{E}\\alpha(p_{A^\\ell})$ by a layer-cake integral. Invariance for $(p, D_Bp)$ moves it to Gaussians, where the $\\beta$ strong anticoncentration gives $O(d^3a\\sqrt b)$.")
node(id="EP4", type="equation", name="Expected alpha of block restrictions", statement=fact("F45"),
     section=sec_of("F45"), confidence=1.0)
node(id="EP5", type="equation", name="Invariance for value versus derivative", statement=fact("F50"),
     section=sec_of("F50"), confidence=1.0)
A13 = "\\label{NewBlockProp}"
p13 = steps("PP13", [
    ("Reduce to a single normalised f", "setup",
     span("Consider $f=\\textrm{sgn}(p(x))$ for $p$ a $\\tau$-regular", "for an appropriate $\\aleph$.", after=A13),
     "Fix a normalised $\\tau$-regular $p$ with $\\alpha(p)\\le a$; suffices to bound its $\\mathbb{AS}$."),
    ("Partition into blocks and restrict", "introduce_variable",
     span("We begin by partitioning the coordinates of $f$", "We define $f_{A^\\ell}$ similarly.", after=A13),
     "Partition into $b$ blocks and define the block restrictions $p_{A^\\ell}, f_{A^\\ell}$."),
    ("Sensitivity is the sum over blocks", "invoke_identity",
     span("It is not hard to see that\n$$", "[\\mathbb{AS}(f_{A^\\ell})].\n$$", after=A13),
     "$\\mathbb{AS}(f)=\\sum_\\ell\\mathbb{E}\\,\\mathbb{AS}(f_{A^\\ell})$."),
    ("Reduce to bounding expected alpha", "setup",
     span("It thus suffices to show that\n\\begin{equation}", "\\end{equation}", after=A13),
     "Suffices to show equation (4)."),
    ("Bound by min(b, derivative ratio)", "bound_estimate",
     span("We have that\n\\begin{align*}", "\\end{align*}", after=A13),
     "Bound $\\sum_\\ell\\mathbb{E}\\alpha(p_{A^\\ell})$ by $O(\\mathbb{E}\\min(b,|D_Bp|^2/|p|^2))$."),
    ("Layer-cake decomposition", "algebraic_manipulation",
     span("We note that\n\\begin{align*}", "\\end{align*}", after="\\left(\\frac{|D_B p(A)|}{|p(A)|}\\right)^2\\right) \\right]\\right).\n\\end{align*}"),
     "Write the expectation as $\\alpha(p)+\\int_1^b\\Pr(|p(A)|\\le t^{-1/2}|D_Bp(A)|)dt$."),
    ("Introduce q = D_B p", "introduce_variable",
     span("To bound the second term above", "$q(A,B) = D_B p(A)$.", after=A13),
     "Use invariance for the pair $p$ and $q(A,B)=D_Bp(A)$."),
    ("Influences of p and q are small", "bound_estimate",
     span("To show that $q$ has small influences", "odd in terms of $B$).", after=A13),
     "All influences of $p$ and $q$ are at most $d\\tau$; $p,q$ are uncorrelated."),
    ("Norm lower bound for p + s q", "bound_estimate",
     span("Thus we have for any real $s$ that", "= 1.\n$$", after=A13),
     "$|p+sq|_2\\ge|p|_2\\ge1$ for all real $s$."),
    ("Apply the two-polynomial invariance", "apply_lemma",
     span("Therefore by Proposition \\ref{absInvProp}", "\\end{align}", after=A13),
     "Proposition 13 gives equation (5)."),
    ("Compare beta and alpha", "apply_lemma",
     span("Applying Equation \\eqref{SAInvEqn}, we find that", "\\end{align*}", after=A13),
     "$\\beta(p)=\\alpha(p)+O(d\\tau^{1/(8d)})$."),
    ("Bound the integral and conclude", "conclude",
     span("By Equation \\eqref{SAInvEqn} and Lemma", "as desired.", after=A13),
     "Lemma 18 bounds the integral by $O(d^3\\sqrt{b}\\alpha(p)+d^4b\\tau^{1/(8d)})$, proving (4)."),
], p12)
node(id="PrP5", type="proposition", name="Reduction to the regular case", statement=fact("F53"),
     section=sec_of("F53"), confidence=1.0,
     assumptions=[V(r"For any $d,n,a,\tau,\epsilon>0$")],
     conclusions=[V(r"$$ \textrm{MASa}(d,n,a) \leq \tau^{-1}(d\log(\tau^{-1})\log(\epsilon^{-1}))^{O(d)} + 3n\epsilon + \mathbb{E}_\aleph[\textrm{MRASa}(d,n,\aleph,\tau)], $$ for some non-negative random variable $\aleph$ with $\mathbb{E}[\aleph]=a.$")],
     statement_short="MASa is bounded by a tree-depth term, $3n\\epsilon$, and an average of MRASa with $\\alpha$ of mean $a$.",
     tags=["sensitivity", "regularity", "reduction"])
node(id="PP14", type="proof", name="Proof of the reduction to the regular case", statement=fact("F54"),
     section=sec_of("F54"), confidence=1.0, proves="PrP5", proof_strategy=["case_analysis", "direct"],
     statement_short="Write $f$ as the decision tree of the strong regularity lemma; sensitivity is at most depth plus average leaf sensitivity. Bad and nearly-constant leaves cost $3n\\epsilon$.")
A14 = "\\label{NewRegReductionProp}"
p14 = steps("PP14", [
    ("Fix p and the target inequality", "setup",
     span("Let $p$ be a degree-$d$ polynomial in $n$ variables with", "(d,n,\\aleph,\\tau)].\n$$", after=A14),
     "Fix $p$ with $\\alpha(p)\\le a$; the goal is the stated bound on $\\mathbb{AS}(f)$."),
    ("Apply the strong regularity lemma", "apply_lemma",
     span("We begin by writing $f$ as a decision tree", "with $\\delta$ set to $\\epsilon$.", after=A14),
     "Write $f$ as the decision tree of Proposition 15 with $\\delta=\\epsilon$."),
    ("Claim: sensitivity at most depth plus leaf average", "other",
     span("We claim that the average sensitivity of $f$ is at most", "This completes the proof of this claim.", after=A14),
     "$\\mathbb{AS}(f)\\le$ tree depth $+$ expected leaf sensitivity.",
     [("Sensitivity as expected number of flips", "setup",
       span("To show this we note that the average sensitivity of $f$ is equal", "flipping the $i^\\textrm{th}$ coordinate.", after=A14),
       "$\\mathbb{AS}(f)$ is the expected number of sign-changing coordinate flips."),
      ("Condition on the tree path", "introduce_variable",
       span("We compute this probability by first conditioning", "leaves us in the same leaf.", after=A14),
       "Condition on the path; flips off the path keep the same leaf."),
      ("Count both kinds of flips", "conclude",
       span("The expected number of such coordinates", "This completes the proof of this claim.", after=A14),
       "Off-path flips cost the leaf sensitivity, path flips at most the depth."),
      ]),
    ("Resulting bound", "bound_estimate",
     span("Thus we have\n$$\n\\mathbb{AS}(f) \\leq \\tau^{-1}", "[\\mathbb{AS}(f_\\rho)].\n$$", after=A14),
     "$\\mathbb{AS}(f)\\le$ depth $+\\mathbb{E}_\\rho\\mathbb{AS}(f_\\rho)$."),
    ("Bad and nearly constant leaves", "case_split",
     span("With probability $1-\\epsilon$, $f_\\rho$ is either", "is at most $2n\\epsilon$.", after=A14),
     "Bad leaves contribute $\\le n\\epsilon$, nearly constant leaves $\\le 2n\\epsilon$."),
    ("Regular leaves and alpha", "conclude",
     span("We thus need to bound the contribution from the leaves", "from the definition of $\\alpha$.", after=A14),
     "Regular leaves give an MRASa average; $\\mathbb{E}\\alpha(p_\\rho)\\le a$ by definition."),
], p13)
node(id="LP8", type="lemma", name="Small alpha implies small sensitivity", statement=fact("F55"),
     section=sec_of("F55"), confidence=1.0,
     assumptions=[V(r"$p$ be a degree-$d$ multilinear polynomial in $n$ variables"),
                  V(r"let $f(x)=\textrm{sgn}(p(x))$"),
                  V(r"if $\alpha(p) < (K\log(n))^{-d}$")],
     conclusions=[V(r"$$ \mathbb{AS}(f) = O(\alpha). $$")],
     statement_short="If $\\alpha(p)<(K\\log n)^{-d}$ then $\\mathbb{AS}(\\mathrm{sgn}\\,p)=O(\\alpha(p))$.",
     tags=["sensitivity", "concentration"])
node(id="PP15", type="proof", name="Proof that small alpha gives small sensitivity", statement=fact("F56"),
     section=sec_of("F56"), confidence=1.0, proves="LP8", proof_strategy=["probabilistic", "direct"],
     statement_short="Weak anticoncentration of $D_Bp$ plus Markov show $\\mathrm{Var}(p)/|p|_2^2\\le2^{O(d)}\\alpha(p)$; concentration then gives constant sign except w.p. $O(\\alpha/n)$.")
A15 = "\\label{smallAlphaLem}"
p15 = steps("PP15", [
    ("Sensitivity at most n times minority probability", "setup",
     span("We note that $\\mathbb{AS}(f)$ is at most $O(n)$", "less common value.", after=A15),
     "$\\mathbb{AS}(f)\\le O(n)\\cdot\\Pr(f$ takes its minority value$)$."),
    ("Derivative is large with probability 2^{-O(d)}", "apply_lemma",
     span("We note that by Corollary \\ref{WeakAnticoncentrationCor}", "\\geq \\textrm{Var}(p)/4.\n$$", after=A15),
     "Weak anticoncentration: $|D_Bp(A)|^2\\ge\\mathrm{Var}(p)/4$ with probability $2^{-O(d)}$."),
    ("Variance controlled by alpha", "bound_estimate",
     span("Therefore, by the Markov inequality", "\\leq 2^{O(d)} \\alpha(p).\n$$", after=A15),
     "With Markov for $|p(A)|$, deduce $\\mathrm{Var}(p)/|p|_2^2\\le2^{O(d)}\\alpha(p)$."),
    ("Mean dominates deviation", "bound_estimate",
     span2("Let $\\mu=\\mathbb{E}[p(A)].$", "\\sqrt{\\alpha(p)}.$$", "Since $|p|_2^2 = \\mu^2", after=A15),
     "$|p-\\mu|_2\\le2^{O(d)}|\\mu|\\sqrt{\\alpha(p)}$."),
    ("Concentration gives constant sign", "conclude",
     span("Hence for $\\alpha(p) < (K\\log(n))^{-d}$ for $K$ sufficiently small", "yielding our desired bound.", after=A15),
     "Concentration: $p(A)$ has the sign of $\\mu$ except w.p. $O(\\alpha/n)$."),
], p14)
node(id="PP16", type="proof", name="Proof of the main proposition by induction on n", statement=fact("F57"),
     section=sec_of("F57"), confidence=1.0, proves="PrP3", proof_strategy=["induction"],
     statement_short="Induction on $n$: combine the regular-case reduction and the block recursion with $\\tau=n^{-1/3}$, $b=n^{1/(16d)}$. The $(1-1/(16d))^{Md\\log d}$ gain in the log factor absorbs the $O(d^3)$ loss.")
node(id="EP6", type="equation", name="One-step recursion for MASa", statement=fact("F58"),
     section=sec_of("F58"), confidence=1.0)
node(id="EP7", type="equation", name="Inductive hypothesis for MASa", statement=fact("F59"),
     section=sec_of("F59"), confidence=1.0)
A16 = "\\begin{proof}[Proof of Proposition \\ref{newMainProp}]"
p16 = steps("PP16", [
    ("Parameters and regular reduction", "apply_lemma",
     span("Let $\\tau=n^{-1/3}$", "\\mathbb{E}[\\aleph]=O(a)$.", after=A16),
     "Set $\\tau=n^{-1/3}$, $\\epsilon=1/n$; Proposition 20 reduces to MRASa plus $O(\\sqrt n)$."),
    ("Block recursion", "apply_lemma",
     span("Let $b = \\left\\lceil", "+ d^4 n^{-1/(24d)}).$", after=A16),
     "With $b=\\lceil n^{1/(16d)}\\rceil$, Proposition 19 gives equation (6)."),
    ("Absorb the invariance error", "case_split",
     span("Notice that either $a\\geq (K\\log(n))^{-d}$", "\\mathbb{E}[\\aleph] = O(d^3 a b^{-1/2})$.", after=A16),
     "For $a\\ge(K\\log n)^{-d}$ the $\\tau$ term is absorbed; else Lemma 21 applies."),
    ("Set up induction", "setup",
     span("We now proceed by induction on $n$.", "\\end{equation}", after=A16),
     "Induct on $n$ to prove equation (7)."),
    ("Base case", "induction_step",
     span("We begin by showing this for $n<2^{M d^2\\log(d)}$.", "the trivial bound of $n$.", after=A16),
     "Small $n$: Lemma 21 and the trivial bound $n$."),
    ("Inductive step", "induction_step",
     span("Next suppose that Equation", "when $M$ is sufficiently large.", after=A16),
     "Apply (7) recursively in (6); the log factor shrinks by $d^{-\\Omega(M)}$."),
    ("Large and small a", "case_split",
     span("Now, if $a> (K\\log(n))^{-d}$", "from Lemma \\ref{smallAlphaLem}.", after=A16),
     "Large $a$ absorbs $O(\\sqrt n)$; small $a$ uses Lemma 21."),
    ("Close the induction", "conclude",
     span("In either case we have", "finishes the proof.", after=A16),
     "Both cases give (7) at $n$."),
], p15)

# ======================= Section 5: Concluding remarks =======================
node(id="CnjP2", type="conjecture", name="Improved bound via diffuse regularity",
     statement=span("We believe that using techniques from", "(\\log(n))^{O(\\log(d))}.\n$$"),
     section=S16, confidence=0.75,
     assumptions=[], conclusions=[V(r"$$ \sqrt{n}O_d(\log(n))^{O(\log(d))}. $$")],
     statement_short="The average sensitivity bound should improve to $\\sqrt{n}\\,O_d(\\log n)^{O(\\log d)}$.",
     tags=["sensitivity", "bound"])
node(id="RP7", type="remark", name="Heuristic for the improved bound",
     statement=span("The basic idea would be to use the diffuse regularity lemma", "a very bad dependence on $d$."),
     section=S16, confidence=0.7, rigor="heuristic",
     statement_short="Using diffuse regularity and invariance allows $b$ polynomial in $n$, cutting recursion rounds by a factor $d$.",
     tags=["proof_technique"])
node(id="RP8", type="remark", name="Poor degree dependence of the main bound",
     statement=span("Although it seems that for fixed $d$", "(since otherwise we can use simpler bounds)."),
     section=S16, confidence=0.7,
     statement_short="The main bound beats the trivial $n$ only for $\\log n\\gg d^2\\log d$, because the induction absorbs the $d\\tau^{1/(8d)}$ term.",
     tags=["degree_dependence"])
node(id="ClP2", type="claim", name="Bound O(d^4) n^{1-1/(24d)}",
     statement=span("On the other hand, using the easily established bound", "$n=2^{O(d\\log(d))}$."),
     section=S16, confidence=0.7, rigor="semi_formal",
     assumptions=[V(r"using the easily established bound $\textrm{MASa}(d,n,a) = O(na)$")],
     conclusions=[V(r"$\mathbb{AS}(f) \leq O(d^4)n^{1-1/(24d)}$, which is non-trivial for $n=2^{O(d\log(d))}$")],
     statement_short="$\\mathbb{AS}(f)\\le O(d^4)n^{1-1/(24d)}$, non-trivial already for $n=2^{O(d\\log d)}$.",
     tags=["sensitivity", "bound"])

# ======================= Edges =======================
# --- mentions stated by a \ref (added before finalize, no basis)
mention("CnjP1", "RP1")
mention("CnjP1", "RP2")
mention("CnjP1", "RP3")
mention("CnjP1", "TP2")
mention("CP3", "RP4")
mention("TP1", "RP8")
edge("TP6", "PrP1", conf=0.85, basis="named", mention=True)  # "proved by nearly identical means to Theorem 12"
edge("TP7", "PrP2", conf=0.85, basis="named", mention=True)  # "a stronger version of this Theorem"
edge("TP4", "TP5", conf=0.85, basis="named")                  # "the author managed to use this result"
# --- mentions in words
edge("CnjP1", "TP1", conf=0.85, basis="named", mention=True)   # exponent of the conjecture is correct
edge("TP5", "TP1", conf=0.8, basis="named", mention=True)      # "we improve this bound further"
edge("LP4", "RP5", conf=0.85, basis="inferred", mention=True)  # tighter analysis of the lemma
edge("PP10", "RP6", conf=0.85, basis="named", mention=True)    # "in the above argument"
edge("TP1", "CnjP2", conf=0.8, basis="named", mention=True)    # "the bound ... can be improved"
edge("RP7", "CnjP2", conf=0.7, basis="inferred")                # heuristic supporting the conjecture
# --- proofs argued in prose
edge("PP1", "CP1", "proves", 0.7, "inferred")
edge("PP2", "TP1", "proves", 0.7, "inferred", alternative=True)
edge("PP4", "CP3", "proves", 0.75, "named")
edge("PP6", "CP4", "proves", 0.85, "named")
edge("PP9", "PrP2", "proves", 0.85, "named")
edge("PP10", "ClP1", "proves", 0.7, "named")
edge("PP11", "TP1", "proves", 0.85, "named")
# --- results built on results (no \ref)
edge("TP1", "PP1", conf=0.85, basis="named")          # "this would also imply"
edge("TP6", "PP2", conf=0.65, basis="named")          # "by way of an invariance principle"
edge("TP7", "PP2", conf=0.65, basis="named")          # "and regularity lemma"
edge("LP2", "CP2", conf=0.85, basis="named")          # "These bounds on higher moments allow us"
edge("LP2", "PP4", conf=0.6, basis="inferred")        # Paley-Zygmund needs the 4th moment
edge("LP1", "PP6", conf=0.65, basis="inferred")       # Gaussian lemma transferred to Bernoulli
edge("CP4", "PP8", conf=0.8, basis="inferred")        # "total influence of p is at most d"
edge("LP1", "PP13", conf=0.6, basis="inferred")       # Lemma 10 applied to Bernoulli inputs
edge("CP4", "PP15", conf=0.7, basis="inferred")       # E|D_B p|^2 >= Var(p)
edge("PrP4", "ClP2", conf=0.6, basis="inferred")
edge("PrP5", "ClP2", conf=0.6, basis="inferred")
# --- defined terms
T = 0.8
for t in ("DP4", "LP4", "DP6", "LP5", "TP6", "PrP1", "DP10", "LP7"):
    edge("DP1", t, conf=0.75, basis="term")
for t in ("LP4", "LP5", "DP10", "LP7", "PP10", "PP13", "PP15"):
    edge("DP2", t, conf=T, basis="term")
for t in ("CnjP1", "TP1", "CP1", "TP2", "TP3", "DP9", "DP11", "TP7", "PrP2", "PP10"):
    edge("DP3", t, conf=T, basis="term")
for t in ("LP1", "LP2", "CP2", "CP3", "LP3", "PrP1", "PP8", "PP13", "PP15", "PP7"):
    edge("DP4", t, conf=T, basis="term")
for t in ("CP3", "LP3", "LP4"):
    edge("DP5", t, conf=0.7, basis="term")
for t in ("CP4", "DP7", "DP8", "PrP1", "PP8", "PP13", "PP6"):
    edge("DP6", t, conf=T, basis="term")
for t in ("DP9", "TP6", "TP7", "PrP2", "LP6", "DP11", "PP13", "PP14", "PP10"):
    edge("DP7", t, conf=T, basis="term")
for t in ("CnjP1", "TP1", "DP9", "DP11", "PP13", "PP14", "LP8", "ClP2", "RP2"):
    edge("DP8", t, conf=T, basis="term")
for t in ("ClP1", "PP10"):
    edge("DP9", t, conf=T, basis="term")
for t in ("DP11", "LP7", "PP13", "PP14", "LP8", "PP11", "PrP4", "PrP5", "PP12", "PP15"):
    edge("DP10", t, conf=T, basis="term")
for t in ("PrP3", "PrP4", "PrP5", "PP16", "ClP2", "RP8"):
    edge("DP11", t, conf=T, basis="term")
# --- inside proofs (step -> step)
def S(parent, k):
    """id of the k-th top-level step (1-based) of a proof, or a dotted path."""
    cur = parent
    for part in str(k).split("."):
        kids = [n for n in nodes if n.get("parent_id") == cur and n["type"] == "proof_step"]
        cur = sorted(kids, key=lambda n: n["step_order"])[int(part) - 1]["id"]
    return cur
for a, b in [(1, 2), (2, 3)]:
    edge(S("PP5", a), S("PP5", b), conf=0.75)
for a, b in [("3.1", "3.2"), ("3.2", "3.5"), ("3.3", "3.5"), ("3.4", "3.5"), ("3.5", "3.6")]:
    edge(S("PP5", a), S("PP5", b), conf=0.75)
for a, b in [(3, 4), (4, 5), (4, 6), (5, 9), (6, 9), (8, 9), (7, 8)]:
    edge(S("PP7", a), S("PP7", b), conf=0.75)
for a, b in [(1, 2), (2, 3), (2, 4), (4, 5), (5, 6), (6, 7)]:
    edge(S("PP8", a), S("PP8", b), conf=0.75)
for a, b in [("4.3", "4.4"), ("4.4", "4.5")]:
    edge(S("PP8", a), S("PP8", b), conf=0.75)
for a, b in [(1, 2), (2, 3), (3, 4), (4, 5), (5, 7), (6, 7)]:
    edge(S("PP10", a), S("PP10", b), conf=0.7)
for a, b in [(2, 3), (3, 5), (4, 5)]:
    edge(S("PP12", a), S("PP12", b), conf=0.75)
for a, b in [(2, 3), (5, 6), (7, 8), (8, 9), (9, 10), (10, 11), (10, 12), (11, 12), (6, 12), (4, 12)]:
    edge(S("PP13", a), S("PP13", b), conf=0.75)
for a, b in [(2, 3), (3, 4), (4, 5), (4, 6), (5, 6)]:
    edge(S("PP14", a), S("PP14", b), conf=0.75)
for a, b in [(2, 3), (3, 4), (4, 5), (1, 5)]:
    edge(S("PP15", a), S("PP15", b), conf=0.75)
for a, b in [(1, 2), (2, 3), (3, 6), (4, 5), (4, 6), (6, 7), (7, 8), (5, 8)]:
    edge(S("PP16", a), S("PP16", b), conf=0.75)

graph = {
    "metadata": {
        "title": "The Correct Exponent for the Gotsman-Linial Conjecture",
        "arxiv_id": "1210.1283", "authors": ["Daniel M. Kane"], "year": 2012,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP2"],
             "note": "The proof-sketch rule asks for rigor semi_formal on a sketch, but the rigor rule forbids rigor on proofs (finalize warns); the sketch carries only alternative: true on its proves edge."},
            {"category": "type_uncertain", "nodes": ["LP4"],
             "note": "Strong anticoncentration is attributed to the author's earlier paper (GPRG) and re-proved here: kept as an external lemma with a paper proof."},
            {"category": "type_uncertain", "nodes": ["TP2", "TP3", "TP4", "TP5"],
             "note": "Prior results summarised in 'Previous Work' are emitted as external theorems; they are stated only loosely (O-notation, 'essentially')."},
            {"category": "boundary_uncertain", "nodes": ["PP9", "PrP2"],
             "note": "The proof of Proposition 15 is one sentence after the lemma's proof; the earlier announcement 'will follow from repeated application of the following Lemma' is left out of any node."},
            {"category": "not_extracted", "nodes": [],
             "note": "NS_delta and GAS (used in Corollary 3) are never defined in the paper; Theorem 4.1 of Mossel's paper is only applied inside a proof and gets no node."},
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
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
