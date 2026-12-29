"""Build the SARANGA v7 extraction of OAI-127, "Average sensitivity of polynomial
threshold functions" (OpenAI, 2026).

Nodes, types and spans were chosen by reading the prepared source; this script only
slices those spans out of the latex_facts.py source and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/openai_127_ptf_sensitivity"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/openai_127_ptf_sensitivity.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_openai_127_ptf_sensitivity")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: f'{s["number"]} {s["title"]}' for s in facts["sections"]}


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def span(start, end, after=None):
    """Verbatim span from `start` (searched after anchor `after`) through the end of `end`."""
    a = SRC.index(after) if after else 0
    m = re.compile(_pat(start)).search(SRC, a)
    if not m:
        raise ValueError(f"start not found: {start!r}")
    e = re.compile(_pat(end)).search(SRC, m.start())
    if not e:
        raise ValueError(f"end not found: {end!r}")
    return ws(SRC[m.start():e.end()])


def _pat(t):
    """Whitespace-insensitive literal pattern."""
    return r"\s+".join(re.escape(w) for w in t.split())


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


def sec(fid):
    return SEC[F[fid]["section"]]


S1, S2, S3, S4, S5 = (SEC[k] for k in ("S1", "S2", "S3", "S4", "S5"))
S61, S62 = SEC["S7"], SEC["S8"]

nodes, edges = [], []
STD = "standard (uncited)"


def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


def steps(parent, section, items, origin="paper"):
    """items: (id, name, subclass, start, end, short[, parent_override, conf])."""
    order = {}
    for it in items:
        sid, name, sub, a, b, short = it[:6]
        par = it[6] if len(it) > 6 and it[6] else parent
        conf = it[7] if len(it) > 7 else 0.75
        order[par] = order.get(par, 0) + 1
        node(id=sid, type="proof_step", name=name, subclass=sub, parent_id=par,
             step_order=order[par], statement=span(a, b, after=anchors[parent]),
             statement_short=short, section=section, origin=origin, confidence=conf)


anchors = {}

# ============================ 1 Introduction ============================
node(id="DP1", type="definition", name="Coordinate reversal $x^{\\oplus i}$",
     statement=span("For $x\\in\\{-1,1\\}^n$, let $x^{\\oplus i}$", "reversing\ncoordinate $i$."),
     section=S1, confidence=0.85, definiendum="$x^{\\oplus i}$")
node(id="DP2", type="definition", name="Average sensitivity",
     statement=span("For $f:\\{-1,1\\}^n\\to\\{-1,1\\}$, define\n\\begin{equation}", "\\end{equation}"),
     section=S1, confidence=0.9, definiendum="$I(f)$",
     statement_short="$I(f)$ sums over coordinates the probability that flipping that coordinate of a uniform point changes $f$.")
node(id="EP1", type="equation", name="Average sensitivity formula", statement=fact("F1"),
     section=sec("F1"), confidence=1.0)
node(id="DP3", type="definition", name="Total influence",
     statement=span("This quantity is also called the total influence of $f$.", "of $f$."),
     section=S1, confidence=0.85, definiendum="total influence")
node(id="DP4", type="definition", name="Sign function with sgn(0)=1",
     statement=span("Throughout,\n\\[\n \\operatorname{sgn}(t)", "\\]"),
     section=S1, confidence=0.85, definiendum="$\\operatorname{sgn}$")
node(id="TP1", type="theorem", name="Average sensitivity of polynomial threshold functions",
     statement=fact("F2"), section=sec("F2"), confidence=1.0, main=True,
     assumptions=["$n\\ge1$ and $1\\le d\\le n$ be integers",
                  "$p$ be a real multilinear\npolynomial of degree at most $d$",
                  "define\n$f:\\{-1,1\\}^n\\to\\{-1,1\\}$ by $f(x)=\\operatorname{sgn}(p(x))$, with $\\operatorname{sgn}(0)=1$"],
     conclusions=["for average sensitivity under the uniform law,\n\\[\n I(f)\\le 8d\\sqrt n.\n\\]"],
     statement_short="Every degree-$d$ polynomial threshold function on $\\{-1,1\\}^n$ has average sensitivity at most $8d\\sqrt n$ (asymptotic Gotsman-Linial).",
     tags=["boolean_functions", "polynomial_threshold_functions", "total_influence", "bound"])
node(id="CnjP1", type="conjecture", name="Gotsman-Linial conjecture",
     statement=span("Gotsman and Linial proposed an exact extremal bound", "polynomial threshold functions in $n$ variables."),
     section=S1, confidence=0.75, origin="external", origin_citation="Gotsman & Linial 1994",
     assumptions=[],
     conclusions=["this function maximizes influence among\nall degree-$d$ polynomial threshold functions in $n$ variables"],
     statement_short="The symmetric sign of a degree-$d$ polynomial in $x_1+\\cdots+x_n$ with roots at the central levels maximizes influence among degree-$d$ PTFs.",
     tags=["polynomial_threshold_functions", "total_influence", "extremal"])
node(id="TP2", type="theorem", name="Chapman's counterexamples to the Gotsman-Linial conjecture",
     statement=span("Chapman constructed counterexamples to this exact assertion", "{Chapman2018}."),
     section=S1, confidence=0.7, origin="external", origin_citation="Chapman 2018",
     assumptions=[], conclusions=["Chapman constructed counterexamples to this exact assertion"],
     statement_short="The exact Gotsman-Linial conjecture is false; Chapman separates it from the asymptotic bound $I(f)=O(d\\sqrt n)$.",
     tags=["counterexample", "polynomial_threshold_functions"])
node(id="TP3", type="theorem", name="Kim-Maldonado-Wellens quadratic counterexamples",
     statement=span("Kim, Maldonado, and Wellens independently constructed", "{KimMaldonadoWellens2017}."),
     section=S1, confidence=0.65, origin="external", origin_citation="Kim, Maldonado, Wellens 2017",
     assumptions=["odd $n\\ge5$"],
     conclusions=["independently constructed quadratic\ncounterexamples", "proved influence bounds for\nquadratic polynomials with restricted support\ngraphs"],
     tags=["counterexample", "quadratic_threshold_functions"])
node(id="RP1", type="remark", name="Main theorem settles only the asymptotic bound",
     statement=span("Theorem~\\ref{thm:main} establishes the asymptotic bound", "about exact maximizers."),
     section=S1, confidence=0.75)
node(id="ExP1", type="example", name="Symmetric Gotsman-Linial examples are sharp",
     statement=span("Let $1\\le d\\le\\sqrt n$, let $J$ consist", "discussion following Theorem~1.1]{KimMaldonadoWellens2017}."),
     section=S1, confidence=0.75, origin="external",
     origin_citation="classical (Gotsman & Linial 1994); see Kim, Maldonado, Wellens 2017",
     statement_short="The sign of $\\prod_{j\\in J}(t(x)-j-1/2)$ with $J$ the $d$ central levels has influence $\\asymp d\\sqrt n$, so the order $d\\sqrt n$ is sharp for $d\\le\\sqrt n$.",
     tags=["sharpness", "symmetric_functions"])
node(id="ClP1", type="claim", name="Trivial bound $I(f)\\le n$",
     statement=span("For every Boolean function, the additional bound", "holds."),
     section=S1, confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["every Boolean function"], conclusions=["$I(f)\\le n$"], tags=["bound"])
node(id="TP4", type="theorem", name="Harsha-Klivans-Meka and Diakonikolas-Raghavendra-Servedio-Tan sublinear influence bounds",
     statement=span("For $n>1$, Harsha, Klivans, and Meka proved", "\\cite[Theorem~1.1]{DRST2014}."),
     section=S1, confidence=0.75, origin="external",
     origin_citation="Harsha, Klivans, Meka 2014; Diakonikolas, Raghavendra, Servedio, Tan 2014",
     assumptions=["$n>1$"],
     conclusions=["$I(f)\\le2^{O(d)}n^{1-1/(4d+6)}$", "$I(f)\\le2^{O(d)}(\\log n)n^{1-1/(4d+2)}$"],
     tags=["total_influence", "bound"])
node(id="TP5", type="theorem", name="Kane's square-root influence bound",
     statement=fact("F3"), section=sec("F3"), confidence=0.9, origin="external",
     origin_citation="Kane 2014, Theorem 2",
     assumptions=["$n>1$"],
     conclusions=["I(f)\\le\\sqrt n\\,(\\log n)^{O(d\\log d)}2^{O(d^2\\log d)}"],
     statement_short="Kane: degree-$d$ PTFs have influence $\\sqrt n$ times a polylog factor depending on $d$.",
     tags=["total_influence", "bound"])
node(id="TP6", type="theorem", name="Chang-Slote-Volberg-Zhang Boolean surface area bound",
     statement=span("Chang, Slote, Volberg, and Zhang bounded the\nBoolean surface area", "{ChangSloteVolbergZhang2026}."),
     section=S1, confidence=0.7, origin="external", origin_citation="Chang, Slote, Volberg, Zhang 2026",
     assumptions=["for each fixed degree"],
     conclusions=["bounded the\nBoolean surface area $\\mathbb E\\sqrt{s_f(X)}$ by a polynomial in $\\log(en)$"],
     tags=["boolean_surface_area", "sensitivity_moments"])
node(id="TP7", type="theorem", name="Tseng-Volberg first-moment sensitivity bound",
     statement=span("At moment order one, the\nestimate in", "logarithmic factor for $d\\ge2$."),
     section=S1, confidence=0.7, origin="external", origin_citation="Tseng & Volberg 2026",
     assumptions=["$n>1$"], conclusions=["$C(d)\\sqrt n(\\log n)^{Cd\\log d}$"],
     tags=["sensitivity_moments", "bound"])
anchors["PP1"] = "\\paragraph{Proof strategy.}"
node(id="PP1", type="proof", name="Proof strategy for the main theorem (sketch)",
     statement=span("The proof separates a probability estimate", "keeping track of ordered edges.", after=anchors["PP1"]),
     section=S1, confidence=0.7, rigor="semi_formal", proves="TP1",
     statement_short="Sketch: one-sided coupling estimate, weighted Fourier grading with fixed spectrum, edge recovery from the anticommutator, then parity and the binomial coupling.",
     proof_strategy=["other"])
steps("PP1", S1, [
    ("PSP1", "Probability estimate", "setup", "The proof separates a probability estimate", "proves this estimate directly.",
     "Isolate the one-sided coupling estimate $\\mathbb E(U-V)^2\\le8a\\sigma$."),
    ("PSP2", "Weighted grading operator", "introduce_variable", "For the operator construction, begin", "(Section~\\ref{sec:grading}).",
     "Build the weighted degree grading $M$ with fixed spectrum and coordinate locality."),
    ("PSP3", "Edges from the anticommutator", "bound_estimate", "When $w\\equiv1$, $M$ is minus one-half", "even for an arbitrary positive weight.",
     "Far-off entries are bounded by diagonal mass, so $\\|MH+HM\\|^2$ counts equal-sign edges."),
    ("PSP4", "Parity and binomial coupling", "conclude", "Finally, multiply $f$ by full parity", "keeping track of ordered edges.",
     "Use $h=\\chi f$, $w=|p|$; degree gives $V-U\\le d$ for a binomial coupling, and the two estimates combine."),
])

# ============================ 2 Coupling ============================
node(id="LP1", type="lemma", name="One-sided coupling estimate", statement=fact("F4"),
     section=sec("F4"), confidence=1.0,
     also_stated_at=[span("equal-law\nrandom variables of variance $\\sigma^2$", "almost surely.")],
     assumptions=["$U,V$ be real random variables with the same distribution, finite mean\n$m$, and finite variance $\\sigma^2$",
                  "$V-U\\le a$ almost surely, where\n$a\\ge0$"],
     conclusions=["\\mathbb E(U-V)^2\\le 8a\\sigma."],
     statement_short="Equal-law variables with variance $\\sigma^2$ and $V-U\\le a$ a.s. satisfy $\\mathbb E(U-V)^2\\le8a\\sigma$.",
     tags=["coupling", "probability", "bound"])
anchors["PP2"] = "\\begin{lemma}\\label{lem:coupling}"
node(id="PP2", type="proof", name="Proof of the one-sided coupling estimate", statement=fact("F5"),
     section=sec("F5"), confidence=1.0, proof_strategy=["direct"],
     statement_short="Use the increasing primitive $g$ of $|t-m|$: equal laws give $\\mathbb E[g(V)-g(U)]=0$, so $\\mathbb E|g(U)-g(V)|\\le2a\\sigma$, and $(U-V)^2\\le4|g(U)-g(V)|$.")
node(id="EP2", type="equation", name="Increment bounds for g", statement=fact("F6"),
     section=sec("F6"), confidence=1.0)
steps("PP2", S2, [
    ("PSP5", "Primitive g", "introduce_variable", "The function $|t-m|$ grows", "\\tfrac12(t-m)\\abs{t-m}.\n\\]",
     "Define $g$ as the primitive of $|z-m|$."),
    ("PSP6", "Increment bounds", "bound_estimate", "For $u<v$, we have", "whose integral is the displayed upper bound.",
     "Two-sided increment bounds for $g$ (lower by cases, upper by convexity)."),
    ("PSP7", "Cancellation from equal laws", "invoke_identity", "The second-moment assumption makes", "$\\mathbb E|Y|=2\\mathbb E Y_+$.",
     "Equal laws give $\\mathbb E Y=0$, hence $\\mathbb E|Y|=2\\mathbb E Y_+$."),
    ("PSP8", "Bound on the positive part", "bound_estimate", "Since $g$ is strictly increasing, $Y>0$", "the last is Cauchy--Schwarz.",
     "Upper increment bound with $V-U\\le a$ and Cauchy-Schwarz give $\\mathbb E|g(U)-g(V)|\\le2a\\sigma$."),
    ("PSP9", "Conclude", "conclude", "The lower bound in \\eqref{eq:g-increments}, with", "Taking\nexpectations proves the lemma.",
     "Lower increment bound gives $(U-V)^2\\le4|g(U)-g(V)|$; take expectations."),
])
node(id="RP2", type="remark", name="Cancellation uses only equal marginals",
     statement=span("The cancellation $\\mathbb E[g(V)-g(U)]=0$", "from the elementary\nincrement bounds above."),
     section=S2, confidence=0.7,
     statement_short="The cancellation step needs only equal marginal laws; similar primitive differences appear in Rollin's Stein's-method formulation.")

# ============================ 3 Grading ============================
node(id="RP3", type="remark", name="Grading as the cube degree filtration",
     statement=span("The construction is the cube instance of the usual degree", "compare\nXu~\\cite[Section~3]{Xu2004}."),
     section=S3, confidence=0.65, origin="external", origin_citation="Xu 2004")
node(id="DP5", type="definition", name="Cube and its size", statement=span("Write $\\Omega=\\{-1,1\\}^n$ and $N=2^n$.", "$N=2^n$."),
     section=S3, confidence=0.85, definiendum=["$\\Omega$", "$N$"])
node(id="DP6", type="definition", name="Counting inner product",
     statement=span("We work in\n$\\mathcal H=\\mathbb C^\\Omega$", "\\overline{a(x)}b(x).\n\\]"),
     section=S3, confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$\\mathcal H$", "counting inner product"])
node(id="DP7", type="definition", name="Matrix entries, Hilbert-Schmidt and operator norms",
     statement=span("For an operator\n$B$, write $B_{xy}", "denotes its operator\nnorm."),
     section=S3, confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$B_{xy}$", "Hilbert--Schmidt norm", "$\\norm B_{\\mathrm{op}}$"],
     statement_short="Point-basis entries $B_{xy}$, squared Hilbert-Schmidt norm as the sum of $|B_{xy}|^2$, and the operator norm.")
node(id="ClP2", type="claim", name="Basis independence of the Hilbert-Schmidt norm",
     statement=span("The Hilbert--Schmidt norm is independent of the orthonormal basis.", "basis."),
     section=S3, confidence=0.7, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["The Hilbert--Schmidt norm is independent of the orthonormal basis."])
node(id="DP8", type="definition", name="Characters", statement=span("For $S\\subseteq[n]=\\{1,\\ldots,n\\}$, set", "\\prod_{j\\in S}x_j$."),
     section=S3, confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["$[n]$", "$\\chi_S$"])
node(id="ClP3", type="claim", name="Character orthogonality and product rule",
     statement=span("These real characters satisfy", "\\chi_{S\\mathbin\\triangle T}.\n\\]"),
     section=S3, confidence=0.75, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["\\ip{\\chi_S}{\\chi_T}=N\\mathbf1_{\\{S=T\\}},\\qquad\n \\chi_S\\chi_T=\\chi_{S\\mathbin\\triangle T}."],
     tags=["fourier_analysis"])
node(id="PP3", type="proof", name="Proof of character orthogonality",
     statement=span("Indeed, a nonconstant character sums to zero", "$N$-dimensional space $\\mathcal H$."),
     section=S3, confidence=0.75, proves="ClP3", proof_strategy=["direct"],
     statement_short="Pair vertices differing in one coordinate of the character; the product rule then gives orthogonality.")
node(id="DP9", type="definition", name="Polynomial spaces $V_k$",
     statement=span("Let\n\\[\n V_k=\\operatorname{span}", "for $k\\ge n$."),
     section=S3, confidence=0.85, definiendum="$V_k$")
node(id="DP10", type="definition", name="Fourier degree",
     statement=span("Membership in $V_k$ means that a\nfunction has Fourier degree", "at most $k$."),
     section=S3, confidence=0.8, origin="external", origin_citation=STD, definiendum="Fourier degree")
node(id="ClP4", type="claim", name="Degree of a product",
     statement=span("The character\nmultiplication rule\nshows", "\\in V_{r+s}$."),
     section=S3, confidence=0.75, assumptions=["$a\\in V_r$ and $b\\in V_s$"],
     conclusions=["$\\overline b a\\in V_{r+s}$"])
node(id="DP11", type="definition", name="Weight and its multiplication operator",
     statement=span("Fix any function $w:\\Omega\\to(0,\\infty)$", "by $\\sqrt w$."),
     section=S3, confidence=0.85, definiendum=["$w$", "$D$"])
node(id="ClP5", type="claim", name="Weighted inner product through D",
     statement=span("The\nidentity\n\\[\n \\ip{Da}{Db}", "after applying $D$."),
     section=S3, confidence=0.7, assumptions=[],
     conclusions=["\\ip{Da}{Db}=\\sum_{x\\in\\Omega}w(x)\\overline{a(x)}b(x)"])
node(id="DP12", type="definition", name="Weighted graded subspaces $K_k$, $E_k$",
     statement=span("Form the nested subspaces", "\\quad(0\\le k\\le n).\n\\]"),
     section=S3, confidence=0.85, definiendum=["$K_k$", "$E_k$"],
     statement_short="$K_k=DV_k$ and $E_k$ is the orthogonal increment of $K_k$ over $K_{k-1}$.")
node(id="DP13", type="definition", name="Grade projections", statement=span("Let $\\Pi_k$ be the orthogonal projection onto $E_k$.", "onto $E_k$."),
     section=S3, confidence=0.85, definiendum="$\\Pi_k$")
node(id="PP4", type="proof", name="Proof of the graded decomposition",
     statement=span("The spaces $K_k$\nare nested", "and $K_n=\\mathcal H$."),
     section=S3, confidence=0.7, proves="ClP6", proof_strategy=["direct"],
     statement_short="$D$ is invertible, so $\\dim K_k=\\dim V_k$; subtract consecutive dimensions.")
node(id="ClP6", type="claim", name="Graded decomposition with binomial dimensions",
     statement=span("Subtracting consecutive dimensions gives", "\\dim E_k=\\binom nk.\n\\]"),
     section=S3, confidence=0.75, assumptions=[],
     conclusions=["\\mathcal H=\\bigoplus_{k=0}^n E_k,\\qquad\n \\dim E_k=\\binom nk."],
     statement_short="$\\mathcal H$ is the orthogonal sum of the $E_k$, and $\\dim E_k=\\binom nk$ whatever the weight.")
node(id="EP3", type="equation", name="Block Parseval identity", statement=fact("F8"), section=sec("F8"), confidence=1.0)
node(id="DP14", type="definition", name="Grading operator and centered grading operator",
     statement=span("Define the grading operator and its centered version by", "\\end{equation}", after="eq:block-parseval"),
     section=S3, confidence=0.9, definiendum=["$L$", "$M$"],
     statement_short="$L=\\sum_k k\\Pi_k$ and $M=L-(n/2)\\mathrm{Id}$.")
node(id="EP4", type="equation", name="Grading operator formulas", statement=fact("F9"), section=sec("F9"), confidence=1.0)
node(id="EP5", type="equation", name="Total energy of M", statement=fact("F10"), section=sec("F10"), confidence=1.0)
node(id="DP15", type="definition", name="Hamming distance", statement=span("Let $\\rho(x,y)$ denote Hamming distance.", "distance."),
     section=S3, confidence=0.85, origin="external", origin_citation=STD, definiendum="$\\rho(x,y)$")
node(id="ClP7", type="claim", name="Unweighted grading is minus half the adjacency matrix",
     statement=span("When $w\\equiv1$, the identity", "cube adjacency matrix.", after="Let $\\rho(x,y)$"),
     section=S3, confidence=0.75,
     also_stated_at=[span("When $w\\equiv1$, $M$ is minus one-half of the cube adjacency matrix.", "matrix.")],
     assumptions=["$w\\equiv1$"], conclusions=["$M$ is\nminus one-half of the cube adjacency matrix"])
node(id="DP16", type="definition", name="Coordinate multiplication operator",
     statement=span("For each $i\\in[n]$, let $Z_i$ be multiplication by $x_i$.", "by $x_i$."),
     section=S3, confidence=0.85, definiendum="$Z_i$")
node(id="ClP8", type="claim", name="Locality of coordinate multiplication",
     statement=span("The key local property is that multiplying by a coordinate", "equal or adjacent grades."),
     section=S3, confidence=0.8, assumptions=[],
     conclusions=["multiplying by a coordinate connects\nonly equal or adjacent grades"],
     statement_short="Multiplication by a coordinate maps grade $r$ only into grades $r-1,r,r+1$.")
node(id="PP5", type="proof", name="Proof of tridiagonality",
     statement=span("It is a\nself-adjoint unitary and commutes with $D$.", "\\end{equation}", after="eq:total-energy"),
     section=S3, confidence=0.75, proves="ClP8", proof_strategy=["direct"],
     statement_short="Multiplication by $x_i$ raises Fourier degree by at most one, so $Z_iK_r\\subseteq K_{r+1}$; orthogonality and adjoints give the vanishing.")
node(id="EP6", type="equation", name="Tridiagonality of coordinate multiplication", statement=fact("F11"),
     section=sec("F11"), confidence=1.0)

# ============================ 4 Edges ============================
node(id="LP2", type="lemma", name="Recovering edges from the grading", statement=fact("F12"),
     section=sec("F12"), confidence=1.0,
     assumptions=["$n\\ge1$, $\\Omega=\\{-1,1\\}^n$, and $w:\\Omega\\to(0,\\infty)$",
                  "$M$ be the centered grading operator \\eqref{eq:grading} constructed\nfrom $w$",
                  "$h:\\Omega\\to\\{-1,1\\}$, let $H$ be multiplication by $h$"],
     conclusions=["\\abs{\\mathcal E_h}\\le 2\\norm{MH+HM}_{\\mathrm{HS}}^2."],
     statement_short="For any positive weight and sign function $h$, the number of ordered equal-sign edges is at most $2\\|MH+HM\\|_{HS}^2$.",
     tags=["operator_theory", "boolean_cube", "bound"])
node(id="EP7", type="equation", name="Edge recovery inequality", statement=fact("F13"), section=sec("F13"), confidence=1.0)
anchors["PP6"] = "\\label{lem:edges}"
node(id="PP6", type="proof", name="Proof of edge recovery", statement=fact("F14"), section=sec("F14"),
     confidence=1.0, proof_strategy=["algebraic_manipulation"],
     statement_short="Commutators $[M,Z_i]$ have operator norm at most 1, so each $|M_{xy}|\\le1/2$; locality bounds far-off energy by diagonal energy, and the anticommutator sees diagonal and equal-sign edges.")
steps("PP6", S4, [
    ("PSP10", "Plan", "setup", "We compare $M$ with the unweighted grading", "for every choice of signs.", "Compare with the unweighted edge value $1/4$."),
    ("PSP11", "A bound for each off-diagonal entry", "bound_estimate", "\\emph{A bound for each off-diagonal entry.}",
     "is nonnegative.", "Show $|M_{xy}|\\le1/2$ for $x\\ne y$ via $\\|[M,Z_i]\\|_{op}\\le1$.", None, 0.95),
    ("PSP12", "Commutator blocks", "introduce_variable", "Write $C_i=[L,Z_i]", "(s-r)\\Pi_sZ_i\\Pi_r.\n\\]",
     "Define $C_i=[M,Z_i]$ and compute its grade blocks.", "PSP11"),
    ("PSP13", "Plan for the operator norm", "setup", "We will prove $\\norm{C_i}_{\\mathrm{op}}\\le1$.", "by unitary\nconjugation.",
     "Plan: average away equal-grade blocks, then fix signs by conjugation.", "PSP11"),
    ("PSP14", "Averaged operator", "introduce_variable", "Introduce the unitaries", "(\\norm{Z_i}_{\\mathrm{op}}+\\norm{JZ_iJ}_{\\mathrm{op}})/2=1$.",
     "Introduce $J$, $W$ and $O_i=(Z_i-JZ_iJ)/2$ with $\\|O_i\\|_{op}\\le1$.", "PSP11"),
    ("PSP15", "Conjugation gives the commutator", "bound_estimate", "In the $(s,r)$ block, the factor defining", "\\norm{C_i}_{\\mathrm{op}}\\le1.\n\\]",
     "By tridiagonality, $WO_iW^*=\\mathrm iC_i$, so $\\|C_i\\|_{op}\\le1$.", "PSP11"),
    ("PSP16", "Entry bound", "conclude", "In the point basis, $(C_i)_{xy}", "is nonnegative.",
     "$(C_i)_{xy}=(y_i-x_i)M_{xy}$ gives $|M_{xy}|\\le1/2$.", "PSP11"),
    ("PSP17", "The total neighbor deficit", "bound_estimate", "\\emph{The total neighbor deficit.}",
     "unweighted edge value $1/4$.", "Bound the total deficit from $1/4$ over neighbor pairs by $2A_0$.", None, 0.95),
    ("PSP18", "Hilbert-Schmidt bound on commutators", "bound_estimate", "The same grade blocks also give an aggregate bound.",
     "\\le\\norm{Z_i}_{\\mathrm{HS}}^2=N.\n\\]", "$\\|C_i\\|_{HS}^2\\le N$.", "PSP17"),
    ("PSP19", "Distance-weighted energy", "bound_estimate", "Summing the squared point-basis entries", "where the last equality is \\eqref{eq:total-energy}.",
     "Sum over coordinates: distance-weighted energy is at most the total energy.", "PSP17"),
    ("PSP20", "Far energy bounded by diagonal", "bound_estimate", "Set\n\\[\n A_0=", "\\le A_0.\n\\end{equation}",
     "Energy at distance at least two is at most diagonal energy $A_0$.", "PSP17"),
    ("PSP21", "Total deficit", "conclude", "There are $nN$ ordered neighbor pairs", "unweighted edge value $1/4$.",
     "Total neighbor deficit equals $A_0+F\\le2A_0$.", "PSP17"),
    ("PSP22", "Recovering the equal-sign edges", "conclude", "\\emph{Recovering the equal-sign edges.}",
     "this proves\n\\eqref{eq:edge-recovery}.", "Count equal-sign edges and compare with the anticommutator.", None, 0.95),
    ("PSP23", "Deficit over equal-sign edges", "bound_estimate", "Let $A_h=\\sum_{(x,y)\\in\\mathcal E_h}", "\\le2(A_h+A_0).\n\\end{equation}",
     "Nonnegative deficits give $|\\mathcal E_h|/4\\le2(A_h+A_0)$.", "PSP22"),
    ("PSP24", "Anticommutator sees them", "conclude", "For $T=MH+HM$ we have", "this proves\n\\eqref{eq:edge-recovery}.",
     "$T_{xy}=(h(x)+h(y))M_{xy}$, so $4(A_0+A_h)\\le\\|T\\|_{HS}^2$.", "PSP22"),
])
node(id="EP8", type="equation", name="Distance-weighted energy bound", statement=fact("F15"), section=sec("F15"), confidence=1.0)
node(id="EP9", type="equation", name="Far energy bound", statement=fact("F16"), section=sec("F16"), confidence=1.0)
node(id="EP10", type="equation", name="Total neighbor deficit", statement=fact("F17"), section=sec("F17"), confidence=1.0)
node(id="EP11", type="equation", name="Equal-sign edge count", statement=fact("F18"), section=sec("F18"), confidence=1.0)

# ============================ 5 Parity ============================
anchors["PP7"] = "\\begin{proof}[Proof of Theorem~\\ref{thm:main}]"
node(id="PP7", type="proof", name="Proof of the main theorem", statement=fact("F19"), section=sec("F19"),
     confidence=1.0, proof_strategy=["probabilistic", "algebraic_manipulation"],
     statement_short="Weight $w=|p|$, multiply $f$ by parity; low degree kills grade blocks with $r+s<n-d$, giving a binomial coupling with $V-U\\le d$. The coupling lemma bounds $\\|MH+HM\\|^2$ and edge recovery gives $I(f)\\le8d\\sqrt n$.")
node(id="EP12", type="equation", name="Influence as equal-sign edge count", statement=fact("F20"), section=sec("F20"), confidence=1.0)
node(id="EP13", type="equation", name="Vanishing of low grade blocks", statement=fact("F21"), section=sec("F21"), confidence=1.0)
node(id="EP14", type="equation", name="Anticommutator grade blocks", statement=fact("F22"), section=sec("F22"), confidence=1.0)
node(id="EP15", type="equation", name="Grade-block coupling", statement=fact("F23"), section=sec("F23"), confidence=1.0)
node(id="EP16", type="equation", name="Anticommutator energy bound", statement=fact("F24"), section=sec("F24"), confidence=1.0)
steps("PP7", S5, [
    ("PSP25", "Remove zeros of p", "setup", "We may assume that $p(x)\\ne0$", "for the perturbed polynomial.",
     "WLOG $p$ has no zeros on the cube: add a small positive constant."),
    ("PSP26", "Parity twist", "introduce_variable", "Let $\\chi=\\chi_{[n]}$ be full parity", "q=\\chi p.\n\\]",
     "Set $w=|p|$, $h=\\chi f$, $q=\\chi p$."),
    ("PSP27", "Sensitive edges are equal-sign edges", "substitute", "Full parity changes sign across every edge", "in both directions.",
     "Parity turns sensitive edges of $f$ into equal-sign edges of $h$: $I(f)=|\\mathcal E_h|/N$."),
    ("PSP28", "High Fourier support of q", "setup", "We have $w>0$ and $hw=q$.", "degrees at least $n-d$.",
     "Build the grading from $w$; $q$ has Fourier support in degrees $\\ge n-d$."),
    ("PSP29", "Low grade blocks of H vanish", "conclude", "We claim that\n\\begin{equation}", "$r+s<n-d$.",
     "Claim: $\\Pi_sH\\Pi_r=0$ when $r+s<n-d$."),
    ("PSP30", "Write block elements", "introduce_variable", "To see this, write elements", "$b\\in V_s$.",
     "Represent elements of $E_r,E_s$ as $Da,Db$.", "PSP29"),
    ("PSP31", "Orthogonality computation", "invoke_identity", "Then\n\\[\n \\ip{Db}{HDa}", "$r+s<n-d$.",
     "The pairing equals $\\sum\\bar b a q=0$ by character orthogonality.", "PSP29"),
    ("PSP32", "Anticommutator energy as second moment", "algebraic_manipulation", "Set $T=MH+HM$.",
     "\\frac{\\norm{\\Pi_sH\\Pi_r}_{\\mathrm{HS}}^2}{N}.\n\\]", "Blocks of $T$ are $(s+r-n)\\Pi_sH\\Pi_r$."),
    ("PSP33", "Block masses form a probability law", "invoke_identity", "The coefficients on the right define",
     "=\\norm{H^*\\Pi_s}_{\\mathrm{HS}}^2=\\binom ns.\n\\]", "Row and column sums of block masses are binomial coefficients."),
    ("PSP34", "Binomial coupling", "introduce_variable", "Since $\\sum_r\\binom nr=N$", "=\\mathbb E(R+S-n)^2.\n\\]",
     "Define $(R,S)$ with Bin$(n,1/2)$ marginals; $\\|T\\|^2/N=\\mathbb E(R+S-n)^2$."),
    ("PSP35", "Reflect to a one-sided coupling", "substitute", "To use Lemma~\\ref{lem:coupling}, reflect", "one-sided support constraint.",
     "$U=S$, $V=n-R$ are equal in law and $V-U\\le d$."),
    ("PSP36", "Apply the coupling lemma", "apply_lemma", "Apply Lemma~\\ref{lem:coupling} with $a=d$", "\\end{equation}",
     "Lemma 2 with $a=d$, $\\sigma=\\sqrt n/2$ gives $\\|T\\|^2/N\\le4d\\sqrt n$."),
    ("PSP37", "Conclude", "conclude", "Finally, \\eqref{eq:sensitivity-count} and", "This completes the proof.",
     "Combine with edge recovery: $I(f)\\le8d\\sqrt n$."),
])

# ============================ 6 Consequences ============================
node(id="DP17", type="definition", name="Noise sensitivity",
     statement=span("For $0\\le\\eta\\le1/2$, define the noise sensitivity", "independently with probability $\\eta$."),
     section=S61, confidence=0.9, origin="external", origin_citation=STD, definiendum="$\\operatorname{NS}_{\\eta}(f)$")
node(id="CP1", type="corollary", name="Boolean noise sensitivity", statement=fact("F25"), section=sec("F25"),
     confidence=1.0, main=True,
     assumptions=["$n\\ge1$ and $d\\ge0$ be integers",
                  "$f=\\operatorname{sgn}(p)$ on\n$\\{-1,1\\}^n$ for a real polynomial $p$ of degree at most $d$, with\n$\\operatorname{sgn}(0)=1$"],
     conclusions=["\\operatorname{NS}_{\\eta}(f)\\le C d\\sqrt\\eta\n \\qquad(0<\\eta\\le1/2),\n\\]\nwhere $C$ is an absolute constant."],
     statement_short="Degree-$d$ PTFs on the cube have noise sensitivity $O(d\\sqrt\\eta)$, dimension-free.",
     tags=["noise_sensitivity", "polynomial_threshold_functions", "bound"])
anchors["PP8"] = "\\label{cor:noise-sensitivity}"
node(id="PP8", type="proof", name="Proof of the noise sensitivity bound", statement=fact("F26"), section=sec("F26"),
     confidence=1.0, proof_strategy=["probabilistic", "construction"],
     statement_short="Random bucketing into $q$ variables (DRST): noise at rate $1/q$ equals one random bit flip of $g$, so $\\operatorname{NS}_{1/q}\\le I(g)/q\\le8d/\\sqrt q$; monotonicity in $\\eta$ finishes.")
steps("PP8", S61, [
    ("PSP38", "Random bucketing", "introduce_variable", "Constants have zero noise sensitivity.", "z\\in\\{-1,1\\}^q.\n\\]",
     "Constants are trivial; define the bucketed function $g$ on $q$ bits."),
    ("PSP39", "Influence of g", "apply_lemma", "Multilinearizing the substituted polynomial", "a constant\nsubstitution contributes zero.",
     "$g$ is a PTF of degree $\\le\\min(d,q)$, so $I(g)\\le8d\\sqrt q$ by Theorem 1."),
    ("PSP40", "Coupled noisy pair", "introduce_variable", "Independently choose uniform", "Y_i=X_i(-1)^{\\mathbf1_{\\{b(i)=J\\}}}$.",
     "Build $(X,Y)$ from $z$, a random bucket $J$, signs and buckets."),
    ("PSP41", "Exact noise law", "other", "Conditional on $J$, the flip indicators", "noise law at rate $1/q$.",
     "$(X,Y)$ has the rate-$1/q$ noise law."),
    ("PSP42", "Noise sensitivity at rate 1/q", "bound_estimate", "Since replacing $z$ by $z^{\\oplus J}$", "\\le\\frac{8d}{\\sqrt q}.\n\\]",
     "$\\operatorname{NS}_{1/q}(f)=\\mathbb E I(g)/q\\le8d/\\sqrt q$."),
    ("PSP43", "Fourier formula and monotonicity", "invoke_identity", "For the rest of this section, Fourier coefficients", "nondecreasing for $0\\le\\eta\\le1/2$.",
     "Fourier formula shows $\\operatorname{NS}_\\eta$ is nondecreasing in $\\eta$."),
    ("PSP44", "Choose q", "conclude", "Taking $q=\\lfloor1/\\eta\\rfloor$", "$C=8\\sqrt2$.",
     "With $q=\\lfloor1/\\eta\\rfloor$, conclude with $C=8\\sqrt2$."),
])
node(id="TP8", type="theorem", name="Kane's Gaussian noise sensitivity bound",
     statement=span("For comparison, Kane proved an absolute", "independent standard Gaussian vectors."),
     section=S61, confidence=0.75, origin="external", origin_citation="Kane 2011, Theorem 1",
     assumptions=["$0<\\varepsilon\\le1$"],
     conclusions=["an absolute $O(d\\sqrt\\varepsilon)$ noise\nsensitivity bound for degree-$d$ polynomial threshold functions under\nstandard Gaussian noise"],
     tags=["noise_sensitivity", "gaussian"])
node(id="RP4", type="remark", name="Boolean analogue of Kane's Gaussian bound",
     statement=span("Corollary~\\ref{cor:noise-sensitivity} gives the same dependence", "on the Boolean cube."),
     section=S61, confidence=0.75)
node(id="DP18", type="definition", name="Agnostic learning",
     statement=span("In agnostic learning the labels may be arbitrary", "in a specified class."),
     section=S62, confidence=0.8, origin="external", origin_citation=STD, definiendum="agnostic learning")
node(id="CP2", type="corollary", name="Uniform-marginal agnostic learning", statement=fact("F27"), section=sec("F27"),
     confidence=1.0, main=True,
     assumptions=["$n,d\\ge1$ be integers, and let $\\mathcal C_{n,d}$ be the class of\nfunctions $\\operatorname{sgn}(p)$ on $\\{-1,1\\}^n$ with $\\deg p\\le d$",
                  "$D$ be any distribution on $\\{-1,1\\}^n\\times\\{-1,1\\}$ whose first\nmarginal is uniform",
                  "$0<\\alpha,\\delta<1$"],
     conclusions=["a learner using independent labeled samples from $D$ returns, with\nprobability at least $1-\\delta$, a Boolean hypothesis $h$ satisfying",
                  "Its running time and sample size are polynomial in\n$(n+1)^k$, $1/\\alpha$, and $\\log(1/\\delta)$"],
     statement_short="Degree-$d$ PTFs are agnostically learnable under uniform marginals in time $n^{O(d^2\\alpha^{-2}\\log(1/\\alpha))}$.",
     tags=["agnostic_learning", "polynomial_regression", "polynomial_threshold_functions"])
anchors["PP9"] = "\\label{cor:agnostic-learning}"
node(id="PP9", type="proof", name="Proof of agnostic learning", statement=fact("F28"), section=sec("F28"),
     confidence=1.0, proof_strategy=["construction", "probabilistic"],
     statement_short="Noise smoothing plus Fourier truncation gives an $L_1$ approximant of degree $k$; $L_1$ polynomial regression (KKMS) with VC generalization, Markov, repetition and validation.")
steps("PP9", S62, [
    ("PSP45", "Noise operator", "introduce_variable", "We first construct an $L_1$ approximant", "noise of rate $\\eta$ is applied to $x$.",
     "Introduce the noise operator $T_\\rho$."),
    ("PSP46", "Smoothing error", "apply_lemma", "Since $f$ is Boolean and", "\\le2Cd\\sqrt\\eta.\n\\]",
     "Corollary 4 gives $\\|f-T_\\rho f\\|_1\\le2Cd\\sqrt\\eta$."),
    ("PSP47", "Parameters and truncation", "introduce_variable", "Take $\\eta=(\\alpha/(8Cd))^2$", "$\\min(K,n)$.",
     "Choose $\\eta$, $K$ and the truncation $q$."),
    ("PSP48", "Approximation error", "bound_estimate", "If $K<n$, Parseval's identity gives", "$\\min(K,n)=k$ in the statement.",
     "Truncation error $\\le\\alpha/4$, so $\\|f-q\\|_1\\le\\alpha/2$ with degree $k$."),
    ("PSP49", "Regression argument", "setup", "For completeness, we explain", "{KKMS2008}.",
     "Pointer to the KKMS regression argument."),
    ("PSP50", "L1 polynomial regression", "introduce_variable", "Use the $M=\\sum_{j=0}^k", "for empirical means and errors.",
     "Fit $P$ by empirical $L_1$ regression on degree-$\\le k$ characters and threshold it."),
    ("PSP51", "Threshold error", "bound_estimate", "A uniformly random threshold has error", "|Y-q(X)|.\n\\]",
     "Best threshold's error is at most half the empirical absolute loss of $q$."),
    ("PSP52", "Expected training error", "bound_estimate", "Choose an optimal $f\\in\\mathcal C_{n,d}$", "\\le\\mathrm{OPT}+\\alpha/4$.",
     "Expected training error $\\le\\mathrm{OPT}+\\alpha/4$."),
    ("PSP53", "Generalization", "apply_lemma", "These hypotheses are halfspaces", "for $m$ polynomial in $M$ and $1/\\alpha$.",
     "VC bound gives expected true error $\\le\\mathrm{OPT}+3\\alpha/8$."),
    ("PSP54", "Markov's inequality", "bound_estimate", "Apply Markov's inequality", "probability at least $\\alpha/12$.",
     "One trial succeeds with probability $\\ge\\alpha/12$."),
    ("PSP55", "Repetition", "bound_estimate", "Repeat independently", "one candidate has this error.",
     "Repeat $r$ times so some candidate succeeds w.p. $\\ge1-\\delta/2$."),
    ("PSP56", "Validation", "conclude", "On an independent validation sample", "have the stated polynomial\nbounds.",
     "Hoeffding and a union bound select a hypothesis with error $\\le\\mathrm{OPT}+\\alpha$."),
])

# ============================ edges ============================
T = lambda s, t, c=0.8: edge(s, t, "uses", c, "term")
I = lambda s, t, c=0.75: edge(s, t, "uses", c, "inferred")
N = lambda s, t, c=0.9: edge(s, t, "uses", c, "named")

# pass 2: defined terms
for t in ("DP2", "PP8"):
    T("DP1", t, 0.8)
for t in ("TP1", "TP2", "TP4", "TP5", "TP7", "ClP1", "PP7", "PP8"):
    T("DP2", t, 0.8)
T("DP2", "CnjP1", 0.75)
T("DP3", "CnjP1", 0.7); T("DP3", "TP3", 0.7)
for t in ("TP1", "CP1", "CP2", "PP7", "ExP1"):
    T("DP4", t, 0.8)
for t in ("DP6", "DP7", "DP11", "ClP3", "PP3", "PP7", "PP6", "EP5"):
    T("DP5", t, 0.8)
for t in ("DP7", "DP9", "ClP3", "DP12", "ClP5", "ClP6", "PP4", "PP7"):
    T("DP6", t, 0.8)
for t in ("EP3", "EP5", "LP2", "PP6", "PP7", "ClP2"):
    T("DP7", t, 0.8)
for t in ("ClP3", "DP9", "ClP7", "PP7", "PP8", "PP9", "DP16"):
    T("DP8", t, 0.8)
for t in ("DP10", "ClP4", "DP12", "PP4", "PP7"):
    T("DP9", t, 0.85)
T("DP10", "PP5", 0.75); T("DP10", "PP7", 0.75)
for t in ("ClP5", "DP12", "PP4", "PP5", "ClP7", "PP7"):
    T("DP11", t, 0.8)
for t in ("DP13", "PP4", "ClP6", "PP5", "PP7"):
    T("DP12", t, 0.85)
for t in ("EP3", "DP14", "EP6", "PP6", "PP7"):
    T("DP13", t, 0.85)
for t in ("EP5", "ClP7", "PP6"):
    T("DP14", t, 0.85)
for t in ("ClP7", "LP2", "PP6"):
    T("DP15", t, 0.8)
for t in ("EP6", "PP5", "PP6"):
    T("DP16", t, 0.85)
T("DP17", "CP1", 0.85); T("DP17", "PP8", 0.85); T("DP17", "PP9", 0.8)
T("DP18", "CP2", 0.75)

# pass 1 & 3: results built on results
edge("PP1", "TP1", "proves", 0.7, "inferred", alternative=True)
edge("PP3", "ClP3", "proves", 0.75, "inferred")
edge("PP4", "ClP6", "proves", 0.7, "inferred")
edge("PP5", "ClP8", "proves", 0.75, "inferred")
edge("CnjP1", "TP2", "resolves", 0.85, "named")
edge("CnjP1", "TP3", "resolves", 0.7, "inferred")
edge("TP1", "ExP1", "illustrates", 0.75, "inferred")
edge("CnjP1", "ExP1", "illustrates", 0.75, "inferred")
edge("TP1", "RP1", "uses", 0.95, None, mention=True)
edge("CP1", "RP4", "uses", 0.95, None, mention=True)
edge("TP8", "RP4", "uses", 0.85, "named", mention=True)
edge("PP2", "RP2", "uses", 0.7, "inferred", mention=True)
edge("DP12", "RP3", "uses", 0.65, "inferred", mention=True)
I("LP1", "PP1", 0.7); I("LP2", "PP1", 0.7)
I("ClP2", "EP3", 0.7)
N("ClP3", "ClP4", 0.85)            # "The character multiplication rule shows"
I("ClP3", "PP4", 0.7)              # dim V_k from the character basis
N("ClP3", "PP7", 0.85)             # "follows from character orthogonality"
I("ClP4", "PP7", 0.8)              # \bar b a has Fourier degree at most r+s
I("ClP5", "PP7", 0.65)
I("ClP6", "EP3", 0.8); I("ClP6", "EP5", 0.8)   # "prescribed eigenvalue multiplicities"
I("ClP6", "PP7", 0.8)              # ||H Pi_r||^2 = binom(n,r)
I("EP3", "PP7", 0.7)               # block decomposition of ||T||^2
I("ClP7", "PP6", 0.75)             # unweighted edge entries 1/4
I("PP8", "PP9", 0.65)              # Fourier normalization fixed "for the rest of this section"

# pass 4: inside proofs
for s, t in [("PSP5", "PSP6"), ("PSP6", "PSP8"), ("PSP7", "PSP8"), ("PSP6", "PSP9"), ("PSP8", "PSP9"),
             ("PSP12", "PSP15"), ("PSP14", "PSP15"), ("PSP15", "PSP16"),
             ("PSP18", "PSP19"), ("PSP19", "PSP20"), ("PSP20", "PSP21"), ("PSP16", "PSP23"), ("PSP21", "PSP23"),
             ("PSP23", "PSP24"),
             ("PSP25", "PSP26"), ("PSP26", "PSP27"), ("PSP26", "PSP28"), ("PSP28", "PSP31"), ("PSP30", "PSP31"),
             ("PSP32", "PSP34"), ("PSP33", "PSP34"), ("PSP34", "PSP35"), ("PSP29", "PSP35"), ("PSP35", "PSP36"),
             ("PSP36", "PSP37"), ("PSP27", "PSP37"),
             ("PSP38", "PSP39"), ("PSP38", "PSP40"), ("PSP40", "PSP41"), ("PSP41", "PSP42"), ("PSP39", "PSP42"),
             ("PSP42", "PSP44"), ("PSP43", "PSP44"),
             ("PSP45", "PSP46"), ("PSP46", "PSP48"), ("PSP47", "PSP48"), ("PSP50", "PSP51"), ("PSP48", "PSP52"),
             ("PSP51", "PSP52"), ("PSP52", "PSP53"), ("PSP53", "PSP54"), ("PSP54", "PSP55"), ("PSP55", "PSP56")]:
    I(s, t, 0.75)

graph = {
    "metadata": {
        "title": "Average sensitivity of polynomial threshold functions",
        "arxiv_id": "OAI-127", "authors": ["OpenAI"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP1"],
             "note": "The 'Proof strategy' paragraphs are a proof sketch; the sketch rule asks for rigor semi_formal although rigor is otherwise not set on proofs. Followed the sketch rule; proves edge marked alternative."},
            {"category": "unexpected_construct", "nodes": ["ClP6", "PP4"],
             "note": "Sentences in Section 3 argue and conclude at once ('Subtracting consecutive dimensions gives'); the concluding sentence is the claim node and the preceding sentences a prose proof of it."},
            {"category": "rule_conflict", "nodes": ["PSP29", "EP13"],
             "note": "'We claim that (14)' is cited later via \\eqref, but the citation is to the numbered equation, which is already its own node; the claim was kept as a proof step with children rather than a Level-1 claim."},
            {"category": "type_uncertain", "nodes": ["TP2", "TP3"],
             "note": "theorem or remark: literature sentences reporting counterexamples to the exact Gotsman-Linial conjecture; typed as external theorems resolving CnjP1."},
            {"category": "not_extracted", "nodes": [],
             "note": "The asymptotic Gotsman-Linial bound $I(f)=O(d\\sqrt n)$ is named only inside Chapman's sentence and the abstract, so it has no conjecture node of its own; also left out: local sensitivity $s_f$ (used only in its paragraph), the Tseng-Volberg pointer and the $s_f\\le\\sqrt n\\sqrt{s_f}$ conversion, section-opening motivation and the figure."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
for n in nodes:
    for k in ("assumptions", "conclusions", "also_stated_at"):
        if k in n:
            n[k] = [ws(x) for x in n[k]]
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
for e in report["errors"]:
    print("ERR", e)
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items() if k not in ("warnings", "errors")})
