"""Build the SARANGA v7 graph for Liu, Elekes--Ronyai counterexample (arXiv 2606.16738).

Usage: python3 build.py [facts.json]
Node choices and spans were decided by reading the paper; this script only slices them.
"""
import json, re, sys, datetime

sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/liu_elekes_ronyai_2026"
TEX = CASE + "/arxiv_src/ERNQE__5_.tex"
OUT = CASE + "/liu_elekes_ronyai_2026.json"
FACTS = sys.argv[1] if len(sys.argv) > 1 else \
    "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_liu_elekes_ronyai_2026/facts.json"

facts = json.load(open(FACTS))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: (f"{s['number']} {s['title']}" if s["number"] else s["title"]) for s in facts["sections"]}


def ws(t):
    return re.sub(r"\s+", " ", t).strip()


def sl(a, b, after=0):
    """Verbatim span from first occurrence of a (at/after `after`) to the end of the next b."""
    assert a in SRC[after:], ("start not found", a)
    i = SRC.index(a, after)
    assert b in SRC[i:], ("end not found", a, b)
    j = SRC.index(b, i) + len(b)
    return ws(SRC[i:j])


def fx(fid):
    return ws(F[fid]["statement"])


def fsec(fid):
    return SEC[F[fid]["section"]]


S1, S3, S4, S5, S6, S7 = (SEC[k] for k in ("S1", "S3", "S4", "S5", "S6", "S7"))
P = {"origin": "paper"}
nodes, edges = [], []


def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw["id"]


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


def steps(parent, section, items, origin="paper"):
    """items: list of (id, start, end, subclass, name, short[, parent_override]); step_order per parent."""
    order = {}
    for it in items:
        sid, a, b, sub, name, short = it[:6]
        par = it[6] if len(it) > 6 else parent
        order[par] = order.get(par, 0) + 1
        after = SRC.index(a, START[parent])
        node(id=sid, type="proof_step", parent_id=par, step_order=order[par], name=name,
             statement=sl(a, b, after), statement_short=short, subclass=sub,
             section=section, origin=origin, confidence=0.75)


START = {}

# ---------------------------------------------------------------- Section 1
node(id="TP1", type="theorem", name="Elekes--Rónyai theorem", origin="external",
     origin_citation="Elekes & Rónyai 2000, Theorem 2",
     statement=sl("Elekes and R\\'onyai proved that", "\\cite[Theorem 2]{ER00}."),
     statement_short="A real bivariate polynomial expands Cartesian products unless it has additive or multiplicative form.",
     section=S1, confidence=0.85, tags=["expansion", "polynomials"],
     assumptions=["a real polynomial in two variables"],
     conclusions=["expands Cartesian products unless it has an additive or multiplicative form"])
node(id="DP1", type="definition", name="additive / multiplicative polynomial",
     origin="external", origin_citation="Elekes & Rónyai 2000",
     statement=sl("More precisely, the exceptional forms are", "are univariate polynomials."),
     statement_short="$f$ is additive if $f=h(u(x)+v(y))$ and multiplicative if $f=h(u(x)v(y))$ for univariate $h,u,v$.",
     section=S1, confidence=0.8, definiendum=["additive", "multiplicative"],
     genus="real polynomial in two variables",
     differentia=["f(x,y)=h(u(x)+v(y))", "f(x,y)=h(u(x)v(y))"])
node(id="CnjP1", type="conjecture", name="Near-quadratic Elekes--Rónyai expander conjecture",
     origin="external",
     origin_citation="Makhul, Roche-Newton, Warren, de Zeeuw 2020; Elekes 1999; Matoušek 2002",
     statement=fx("F1"), section=fsec("F1"), confidence=1.0, tags=["expansion", "bound"],
     statement_short="Every non-additive, non-multiplicative real $f$ satisfies $|f(A,A)|\\gg_{f,\\epsilon}|A|^{2-\\epsilon}$.",
     assumptions=["Let $f\\in\\mathbb R[x,y]$ be neither additive nor multiplicative."],
     conclusions=[ws("for every $\\epsilon>0$, there exists a constant $C_{f,\\epsilon}>0$ such that \\[ \\lvert f(A,A)\\rvert\\geq C_{f,\\epsilon}\\lvert A\\rvert^{2-\\epsilon} \\] for every finite set $A\\subset\\mathbb R$.")])
node(id="TP2", type="theorem", name="Counterexample to the near-quadratic Elekes--Rónyai conjecture",
     statement=fx("F2"), section=fsec("F2"), confidence=1.0, main=True,
     tags=["counterexample", "expansion", "bound", "algebraic_integers"],
     statement_short="Some nonspecial $f\\in\\mathbb R[x,y]$ has $|f(A,A)|\\le|A|^{2-c}$ on arbitrarily large finite $A\\subset\\mathbb R$.",
     assumptions=[],
     conclusions=[sl("There exist a polynomial $f\\in\\mathbb R[x,y]$", "finite sets $A\\subset\\mathbb R$ such that"),
                  "\\lvert f(A,A)\\rvert\\leq \\lvert A\\rvert^{2-c}."])
node(id="EP1", type="equation", name="power-saving image bound", statement=fx("F3"),
     section=fsec("F3"), confidence=1.0, tags=["bound"])
# proof sketch in the introduction
START["PP1"] = SRC.index("The proof is arithmetic.")
node(id="PP1", type="proof", name="Proof idea of Theorem 1.2", proves="TP2", rigor="semi_formal",
     statement=sl("The proof is arithmetic.", "power saving in \\eqref{eq:main-bound}."),
     statement_short="Sketch: square-residue sieve at completely split primes in a totally real unramified tower, against box counts of algebraic integers.",
     section=S1, confidence=0.8, proof_strategy=["construction"], tags=["sieve", "geometry_of_numbers"])
node(id="EP2", type="equation", name="test function $f(x,y)=(x-y)^2+Mx$", statement=fx("F4"),
     section=fsec("F4"), confidence=1.0)
steps("PP1", S1, [
    ("PSP1", "The proof is arithmetic.", "split completely in every $L_j$.", "setup",
     "Input: OpenAI tower", "Use the totally real unramified tower of OAI26 with fixed completely split primes."),
    ("PSP2", "For a fixed integer $M$, we take", "exponentially small in $[L_j:\\mathbb Q]$.", "bound_estimate",
     "Choose $f$; square-residue restriction", "Take $f=(x-y)^2+Mx$; its values are squares modulo primes above $M$, an exponentially small proportion."),
    ("PSP3", "On the other hand, boxes of algebraic integers", "matching separation bound.", "bound_estimate",
     "Box counts", "Boxes in the Minkowski embedding have exponentially many points, with a matching separation bound."),
    ("PSP4", "Combining these two estimates", "power saving in \\eqref{eq:main-bound}.", "conclude",
     "Combine", "Combine the two estimates to get the power saving."),
])
edge("PP1", "TP2", "proves", 0.85, "named", alternative=True)
edge("PSP1", "PSP2", conf=0.75); edge("PSP2", "PSP4", conf=0.75); edge("PSP3", "PSP4", conf=0.75)

node(id="RP1", type="remark", name="Use of generative AI", statement=fx("F5"), section=fsec("F5"),
     confidence=1.0, statement_short="The main result was found with ChatGPT 5.5 Pro and the Rethlas system, which chose the test function (1.2).")
# postscript remarks (human-written comments on the AI-written paper)
node(id="RP2", type="remark", name="Box estimates coincide with BSSZ26 Lemma 3.3",
     statement=sl("Lemma~\\ref{lem:box-estimates} and both of its bounds are correct", "where the bounds are used."),
     statement_short="Lemma 2.1 is correct but tersely proved; it is Lemma 3.3 of BSSZ26 and Section 2 could be replaced by that citation.",
     section=S3, confidence=0.7)
node(id="RP3", type="remark", name="The field $K_j$ is unused",
     statement=sl("In Proposition~\\ref{prop:oai-tower} the field $K_j=F_j(i)$", "may be removed."),
     statement_short="$K_j=F_j(i)$ in Proposition 5.1 plays no role; the argument stays in the totally real $F_j$.",
     section=S3, confidence=0.7)

# ---------------------------------------------------------------- Section 2
node(id="DP2", type="definition", name="totally real number field and ring of integers",
     origin="external", origin_citation="standard (uncited)",
     statement=sl("Let $L$ be a totally real number field of degree $d$, and let", "be its ring of integers."),
     section=S4, confidence=0.8, definiendum=["$L$", "$d$", "$\\mathcal O_L$"])
node(id="DP3", type="definition", name="box of algebraic integers $B_L(R)$",
     statement=sl("For $R\\geq 0$, put", "\\to\\mathbb R\\}.\n\\]"),
     statement_short="$B_L(R)$: integers of $L$ all of whose real conjugates have absolute value at most $R$.",
     section=S4, confidence=0.85, definiendum="$B_L(R)$", genus="a\\in\\mathcal O_L",
     differentia=["\\lvert\\sigma(a)\\rvert\\leq R\\text{ for every real embedding }\\sigma\\colon L\\to\\mathbb R"])
node(id="DP4", type="definition", name="absolute discriminant $\\Delta_L$", origin="external",
     origin_citation="standard (uncited)",
     statement=sl("Let $\\Delta_L$ be the absolute discriminant", "of $L$."),
     section=S4, confidence=0.85, definiendum="$\\Delta_L$")
node(id="LP1", type="lemma", name="Box estimates", statement=fx("F6"), section=fsec("F6"), confidence=1.0,
     tags=["geometry_of_numbers", "bound", "counting"],
     statement_short="$R^d/\\sqrt{\\Delta_L}\\le|B_L(R)|\\le(2R+1)^d$ for a totally real field $L$ of degree $d$.",
     assumptions=["Let $L$ be a totally real number field of degree $d$.", "For every $R>0$", "For every $R\\geq 0$"],
     conclusions=[fx("F7"), fx("F8")],
     parts=[{"assumptions": ["For every $R>0$"], "conclusions": [fx("F7")]},
            {"assumptions": ["For every $R\\geq 0$"], "conclusions": [fx("F8")]}])
node(id="EP3", type="equation", name="box lower bound", statement=fx("F7"), section=fsec("F7"), confidence=1.0, tags=["bound"])
node(id="EP4", type="equation", name="box upper bound", statement=fx("F8"), section=fsec("F8"), confidence=1.0, tags=["bound"])
START["PP2"] = F["F9"]["start"]
node(id="PP2", type="proof", name="Proof of Lemma 2.1", proves="LP1", statement=fx("F9"), section=fsec("F9"),
     confidence=1.0, proof_strategy=["geometric", "direct"],
     statement_short="Lower bound by averaging lattice points over translates of a cube; upper bound since the norm of a nonzero difference is at least 1, so unit cubes are disjoint.")
steps("PP2", S4, [
    ("PSP5", "The Minkowski embedding sends", "of covolume $\\sqrt{\\Delta_L}$.", "setup",
     "Minkowski lattice", "Embed $\\mathcal O_L$ as a lattice of covolume $\\sqrt{\\Delta_L}$."),
    ("PSP6", "For \\eqref{eq:box-lower}, consider the cube", "gives $R^d/\\sqrt{\\Delta_L}$.", "bound_estimate",
     "Averaging over translates", "The average lattice count of translates of a cube of side $R$ is $R^d/\\sqrt{\\Delta_L}$."),
    ("PSP7", "Thus some translate contains", "lattice points.", "bound_estimate",
     "Pigeonhole", "Some translate has at least the average number of points."),
    ("PSP8", "After subtracting one of these lattice points", "This proves \\eqref{eq:box-lower}.", "conclude",
     "Translate to the origin", "Differences with one fixed point lie in $B_L(R)$, proving the lower bound."),
    ("PSP9", "For \\eqref{eq:box-upper}, let $a,b", "\\geq 1.\n\\]", "bound_estimate",
     "Norm of a difference", "For distinct $a,b$ the norm of $a-b$ is a nonzero integer, so the product of conjugates is at least 1."),
    ("PSP10", "Hence at least one real embedding satisfies $\\lvert\\sigma(a-b)\\rvert\\geq 1$.", "\\geq 1$.", "bound_estimate",
     "Separation", "Some conjugate of $a-b$ has absolute value at least 1."),
    ("PSP11", "The open sup-norm cubes of side length $1$", "gives \\eqref{eq:box-upper}.", "conclude",
     "Volume packing", "Disjoint unit cubes inside a cube of side $2R+1$ give the upper bound."),
])
for a, b in [("PSP5", "PSP6"), ("PSP6", "PSP7"), ("PSP7", "PSP8"), ("PSP9", "PSP10"), ("PSP10", "PSP11")]:
    edge(a, b, conf=0.8)
edge("PSP5", "PSP11", conf=0.65)

# ---------------------------------------------------------------- Section 3
node(id="LP2", type="lemma", name="Non-speciality of $(x-y)^2+Mx$", statement=fx("F10"), section=fsec("F10"),
     confidence=1.0, tags=["polynomials", "nonspecial"],
     statement_short="For real $M\\neq0$, $F_M(x,y)=(x-y)^2+Mx$ is neither additive nor multiplicative.",
     assumptions=["Let $M\\in\\mathbb R^\\times$."],
     conclusions=[ws("\\[\nF_M(x,y)=(x-y)^2+Mx\n\\]\nis neither additive nor multiplicative.")])
START["PP3"] = F["F11"]["start"]
node(id="PP3", type="proof", name="Proof of Lemma 3.1", proves="LP2", statement=fx("F11"), section=fsec("F11"),
     confidence=1.0, proof_strategy=["case_analysis", "contradiction", "algebraic_manipulation"],
     statement_short="Case analysis by contradiction: degree counting forces linear inner maps; comparing coefficients gives $M=0$ (additive) or no $x^2$ term (multiplicative).")
steps("PP3", S5, [
    ("PSP12", "Suppose first that $F_M$ is additive", "Thus $M=0$, a contradiction.", "case_split",
     "Additive case", "Assume $F_M=h(u(x)+v(y))$ and derive $M=0$."),
    ("PSP13", "Suppose first that $F_M$ is additive", "with $u$ and $v$ nonconstant.", "contradiction_setup",
     "Assume additive", "Assume an additive form with nonconstant $u,v$.", "PSP12"),
    ("PSP14", "Let $n=\\deg h$", "so $n\\geq 2$.", "bound_estimate",
     "Degree of $h$", "The nonzero mixed term forces $\\deg h\\ge2$.", "PSP12"),
    ("PSP15", "Since the degrees of $F_M$ in $x$", "Thus $n=2$ and $p=q=1$.", "bound_estimate",
     "Degrees", "Degree 2 in each variable forces $n=2$, $p=q=1$.", "PSP12"),
    ("PSP16", "Write\n\\[\nh(t)=at^2", "It follows that $\\gamma=-\\alpha$.", "algebraic_manipulation",
     "Quadratic coefficients", "Comparing quadratic coefficients gives $\\gamma=-\\alpha$.", "PSP12"),
    ("PSP17", "If $e=\\beta+\\delta$", "Thus $M=0$, a contradiction.", "conclude",
     "Linear coefficients", "The $x$ and $y$ coefficients are negatives of each other, but they are $M$ and $0$.", "PSP12"),
    ("PSP18", "Suppose next that $F_M$ is multiplicative", "This is again a contradiction.", "case_split",
     "Multiplicative case", "Assume $F_M=h(u(x)v(y))$ and reach a contradiction."),
    ("PSP19", "Suppose next that $F_M$ is multiplicative", "with $u$ and $v$ nonconstant.", "contradiction_setup",
     "Assume multiplicative", "Assume a multiplicative form with nonconstant $u,v$.", "PSP18"),
    ("PSP20", "The highest-degree term of $h(u(x)v(y))$", "$\\deg u=\\deg v=1$.", "bound_estimate",
     "Degrees", "Total degree 2 forces $\\deg h=\\deg u=\\deg v=1$.", "PSP18"),
    ("PSP21", "Then $h(u(x)v(y))$ is a constant", "This is again a contradiction.", "conclude",
     "No square terms", "Then $h(u(x)v(y))$ has no $x^2$ or $y^2$ term, unlike $F_M$.", "PSP18"),
])
for a, b in [("PSP13", "PSP14"), ("PSP14", "PSP15"), ("PSP15", "PSP16"), ("PSP16", "PSP17"),
             ("PSP19", "PSP20"), ("PSP20", "PSP21")]:
    edge(a, b, conf=0.8)

# ---------------------------------------------------------------- Section 4
node(id="LP3", type="lemma", name="Square-residue sieve", statement=fx("F12"), section=fsec("F12"),
     confidence=1.0, tags=["sieve", "bound", "algebraic_integers"],
     statement_short="If odd primes $T$ split completely in $L$, at most $\\theta^d(2X+M)^d$ elements of $B_L(X)$ have the form $(x-y)^2+Mx$.",
     assumptions=["Let $L$ be a totally real number field of degree $d$ with ring of integers $\\mathcal O_L$.",
                  "Let $T$ be a finite nonempty set of odd rational primes that split completely in $L$.",
                  "For $X\\geq 1$"],
     conclusions=[sl("the number of elements $t\\in B_L(X)$ for which", "\\theta^d(2X+M)^d.\n\\]")])
START["PP4"] = F["F13"]["start"]
node(id="PP4", type="proof", name="Proof of Lemma 4.1", proves="LP3", statement=fx("F13"), section=fsec("F13"),
     confidence=1.0, proof_strategy=["direct", "geometric"],
     statement_short="Values of $f$ are squares modulo every prime above $q\\mid M$, leaving $(M\\theta)^d$ classes; each class meets $B_L(X)$ in at most $((2X+M)/M)^d$ points by norm separation.")
steps("PP4", S6, [
    ("PSP22", "For each $q\\in T$, write", "is isomorphic to $\\mathbb F_q$.", "setup",
     "Split primes", "Each $q\\in T$ splits into $d$ primes with residue field $\\mathbb F_q$."),
    ("PSP23", "Let $\\Omega$ be the set of residue classes", "=(M\\theta)^d.\n\\]", "invoke_identity",
     "Allowed classes $\\Omega$", "By the Chinese remainder theorem the square classes number $(M\\theta)^d$."),
    ("PSP24", "If $t=(x-y)^2+Mx$, then for every", "modulo $M\\mathcal O_L$.", "algebraic_manipulation",
     "Values are squares", "Since $q\\mid M$, every value is a square modulo each prime above $q$, so lies in $\\Omega$."),
    ("PSP25", "It remains to count elements in one residue class.", "in one residue class.", "setup",
     "Reduction", "Reduce to counting one residue class."),
    ("PSP26", "Fix a class modulo $M\\mathcal O_L$.", "\\geq M^d.\n\\]", "bound_estimate",
     "Norm of a difference", "Two distinct elements of a class differ by $M\\alpha$, so the product of conjugates is at least $M^d$."),
    ("PSP27", "Therefore at least one real embedding satisfies", "\\geq M$.", "bound_estimate",
     "Separation", "Some conjugate of the difference is at least $M$."),
    ("PSP28", "The open sup-norm cubes of side length $M$", "elements.", "bound_estimate",
     "Volume packing", "Disjoint cubes of side $M$ in a cube of side $2X+M$ bound each class by $((2X+M)/M)^d$."),
    ("PSP29", "Multiplying by $\\lvert\\Omega\\rvert=(M\\theta)^d$", "gives the claimed bound.", "conclude",
     "Multiply", "Multiply by $|\\Omega|$."),
])
for a, b in [("PSP22", "PSP23"), ("PSP22", "PSP24"), ("PSP26", "PSP27"), ("PSP27", "PSP28"),
             ("PSP23", "PSP29"), ("PSP24", "PSP29"), ("PSP28", "PSP29")]:
    edge(a, b, conf=0.8)

# ---------------------------------------------------------------- Section 5
node(id="PrP1", type="proposition", name="OpenAI totally real unramified tower", origin="external",
     origin_citation="OpenAI 2026, Proposition 3.8", statement=fx("F14"), section=fsec("F14"), confidence=1.0,
     tags=["class_field_tower", "number_fields", "existence"],
     statement_short="For large $\\ell$, a totally real cyclic cubic $F$ with $\\log\\mathrm{rd}(F)=O(\\ell\\log\\ell)$ has an infinite unramified totally real 3-tower in which $\\approx\\ell^2/100$ fixed primes $\\equiv1\\bmod4$ split completely.",
     assumptions=["For all sufficiently large integers $\\ell$"],
     conclusions=[sl("Then there are a number field $F$", "satisfying the following properties."),
                  sl("The base field $F$ is totally real, cyclic cubic", "=O(\\ell\\log\\ell).\n\\]"),
                  sl("The fields form an infinite tower", "Moreover $f_j\\to\\infty$."),
                  sl("Every $F_j$ is totally real, and the root discriminant", "=\\mathrm{rd}(F).\n\\]"),
                  sl("Each $q_b$, for $1\\leq b\\leq t$", "splits completely in every $F_j$.")])
START["PP5"] = F["F15"]["start"]
node(id="PP5", type="proof", name="Proof of Theorem 1.2", proves="TP2", statement=fx("F15"), section=fsec("F15"),
     confidence=1.0, proof_strategy=["construction"], tags=["sieve", "geometry_of_numbers"],
     statement_short="Construction: take $A_j$ = a real embedding of the box $B_{L_j}(R)$ in the OpenAI tower and $f=(x-y)^2+Mx$ with $M$ the product of the split primes. The sieve gives $|f(A_j,A_j)|\\le(11D\\theta)^{d_j}|A_j|^2$ with $11D\\theta<1$, a power saving since $|A_j|\\le(2R+1)^{d_j}$.")
EQ5 = {"F16": ("EP5", "choice of $\\ell$"), "F17": ("EP6", "$11D\\theta<1$"),
       "F18": ("EP7", "lower bound for $|A_j|$"), "F19": ("EP8", "upper bound for $|A_j|$")}
for fid, (eid, nm) in EQ5.items():
    node(id=eid, type="equation", name=nm, statement=fx(fid), section=fsec(fid), confidence=1.0)
steps("PP5", S7, [
    ("PSP30", "By Proposition~\\ref{prop:oai-tower}(P1), there exist", "is applied.", "apply_lemma",
     "Make (P1) explicit", "Fix absolute constants $C_0,\\ell_0$ with $\\log\\mathrm{rd}(F)\\le C_0\\ell\\log\\ell$."),
    ("PSP31", "Choose $\\ell$ large enough", "grows quadratically in $\\ell$.", "introduce_variable",
     "Choose $\\ell$", "Choose $\\ell$ so that (5.1) holds, possible since $t\\sim\\ell^2/100$."),
    ("PSP32", "Let $F_j$ and $q_1,\\ldots,q_t$ be supplied", "{2q}.\n\\]", "introduce_variable",
     "Set $D,T,M,\\theta$", "Take the tower and primes; set $D$, $T$, $M$, $\\theta$."),
    ("PSP33", "Since every $q\\in T$ is odd", "11D\\theta<1.\n\\end{equation}", "bound_estimate",
     "$11D\\theta<1$", "Each factor of $\\theta$ is at most $2/3$, so (5.1) gives $11D\\theta<1$."),
    ("PSP34", "Define\n\\[\nf(x,y)=(x-y)^2+Mx.", "is neither additive nor multiplicative.", "apply_lemma",
     "Define $f$; non-special", "Define $f=(x-y)^2+Mx$; Lemma 3.1 shows it is nonspecial."),
    ("PSP35", "Choose a real number $R$ such that", "A_j=\\tau_j(P_j)\\subset\\mathbb R.\n\\]", "introduce_variable",
     "Define $R$, $P_j$, $A_j$", "Fix $R$, the boxes $P_j=B_{L_j}(R)$ and their real images $A_j$."),
    ("PSP36", "Since $\\tau_j$ is injective, $\\lvert A_j\\rvert=\\lvert P_j\\rvert$.", "\\right)^{d_j}.\n\\end{equation}", "apply_lemma",
     "Lower bound for $|A_j|$", "Constant root discriminant and Lemma 2.1 give $|A_j|\\ge(R/\\sqrt D)^{d_j}$."),
    ("PSP37", "Since $R>\\sqrt D$ and $d_j\\to\\infty$", "have arbitrarily large cardinality.", "bound_estimate",
     "Sets grow", "The sets $A_j$ are arbitrarily large."),
    ("PSP38", "The upper estimate in Lemma~\\ref{lem:box-estimates} gives", "(2R+1)^{d_j}.\n\\end{equation}", "apply_lemma",
     "Upper bound for $|A_j|$", "Lemma 2.1 gives $|A_j|\\le(2R+1)^{d_j}$."),
    ("PSP39", "For $x,y\\in P_j$ and every real embedding", "\\subset B_{L_j}(5R^2).\n\\]", "bound_estimate",
     "Values lie in a box", "The values of $f$ on $P_j$ lie in $B_{L_j}(5R^2)$."),
    ("PSP40", "By Proposition~\\ref{prop:oai-tower}(P4), every prime", "\\leq \\theta^{d_j}(11R^2)^{d_j}.\n\\]", "apply_lemma",
     "Apply the sieve", "Lemma 4.1 with $X=5R^2$ bounds $|f(P_j,P_j)|$ by $\\theta^{d_j}(11R^2)^{d_j}$."),
    ("PSP41", "The polynomial $f$ has rational integer coefficients", "holds for $\\lvert f(A_j,A_j)\\rvert$.", "substitute",
     "Transfer to $A_j$", "Since $f$ has integer coefficients, $f(A_j,A_j)=\\tau_j(f(P_j,P_j))$."),
    ("PSP42", "On the other hand, \\eqref{eq:Aj-lower} gives", "\\lvert A_j\\rvert^2.\n\\]", "bound_estimate",
     "Compare with $|A_j|^2$", "Combine with (5.3): $|f(A_j,A_j)|\\le(11D\\theta)^{d_j}|A_j|^2$."),
    ("PSP43", "Let\n\\[\n\\eta=-\\log(11D\\theta)>0.", "\\lvert A_j\\rvert^{-c}.\n\\]", "algebraic_manipulation",
     "Convert to a power saving", "With $\\eta=-\\log(11D\\theta)$ and $c=\\eta/\\log(2R+1)$, (5.4) gives $e^{-\\eta d_j}\\le|A_j|^{-c}$."),
    ("PSP44", "Thus\n\\[\n\\lvert f(A_j,A_j)\\rvert\\leq \\lvert A_j\\rvert^{2-c}", "the theorem follows.", "conclude",
     "Conclude", "Hence $|f(A_j,A_j)|\\le|A_j|^{2-c}$ for arbitrarily large $A_j$."),
])
for a, b in [("PSP30", "PSP31"), ("PSP31", "PSP33"), ("PSP32", "PSP33"), ("PSP32", "PSP34"),
             ("PSP32", "PSP35"), ("PSP35", "PSP36"), ("PSP36", "PSP37"), ("PSP35", "PSP38"),
             ("PSP35", "PSP39"), ("PSP34", "PSP39"), ("PSP39", "PSP40"), ("PSP32", "PSP40"),
             ("PSP40", "PSP41"), ("PSP41", "PSP42"), ("PSP33", "PSP43"), ("PSP42", "PSP43"),
             ("PSP43", "PSP44"), ("PSP37", "PSP44")]:
    edge(a, b, conf=0.8)
node(id="RP4", type="remark", name="Comparison with the sum-product counterexample", statement=fx("F20"),
     section=fsec("F20"), confidence=1.0,
     statement_short="BSSZ26 disprove real sum-product with algebraic-integer sets; here one fixed nonspecial polynomial is handled by square-residue restrictions.")

# ---------------------------------------------------------------- Level-1 edges
edge("DP1", "TP1", conf=0.8, basis="term")
for t, c in [("CnjP1", 0.85), ("TP2", 0.85), ("LP2", 0.85), ("PP3", 0.8), ("PP5", 0.75)]:
    edge("DP1", t, conf=c, basis="term")
edge("CnjP1", "TP2", "resolves", 0.95, "named")
edge("TP1", "CnjP1", conf=0.6, basis="inferred", mention=True)
for t in ["DP3", "LP1", "PP2", "LP3", "PP4"]:
    edge("DP2", t, conf=0.75, basis="term")
for t, c in [("LP1", 0.85), ("PP2", 0.85), ("LP3", 0.85), ("PP4", 0.85), ("PP5", 0.85)]:
    edge("DP3", t, conf=c, basis="term")
edge("DP4", "LP1", conf=0.85, basis="term"); edge("DP4", "PP2", conf=0.8, basis="term")
# mentions stated by \ref / \eqref (target is about the source, does not use it)
edge("EP2", "RP1", conf=0.95, mention=True)
edge("LP1", "RP2", conf=0.95, mention=True)
edge("EP3", "RP2", conf=0.95, mention=True)
edge("PrP1", "RP3", conf=0.95, mention=True)
edge("PP5", "RP4", conf=0.7, basis="named", mention=True)

graph = {
    "metadata": {
        "title": "A counterexample to the near-quadratic Elekes--Rónyai expander conjecture over R",
        "arxiv_id": "2606.16738", "authors": ["Jihao Liu"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": 0,
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP1"],
             "note": "The proof-sketch rule asks for rigor semi_formal on the sketch, but rigor is not allowed on proof nodes; kept semi_formal per the sketch rule (finalize warns)."},
            {"category": "type_uncertain", "nodes": ["RP1"],
             "note": "Remark 1.3 is about AI provenance, not mathematics; kept as a remark because it is numbered and cites (1.2)."},
            {"category": "type_uncertain", "nodes": ["RP2", "RP3"],
             "note": "Items of the human-written postscript that comment on Lemma 2.1 and Proposition 5.1; emitted as remarks with mention edges. RP2 says Lemma 2.1 is BSSZ26 Lemma 3.3, but the paper's body does not attribute it, so LP1 stays origin paper."},
            {"category": "not_extracted", "nodes": [],
             "note": "The Raz--Sharir--Solymosi 4/3 bound and the Makhul et al. question are only mentioned, not stated; the rest of the postscript (priority, Pohoata's blog) is discursive."},
        ],
        "extraction_comment": "The body of the paper is declared AI-written (ChatGPT 5.5 Pro + Rethlas); the postscript is human-written commentary.",
    },
    "nodes": nodes, "edges": edges,
}
graph["metadata"]["rigor_nonformal_count"] = sum("rigor" in n for n in nodes)

report = finalize(graph, read_tex(TEX))
for k in ("errors", "warnings"):
    print(k.upper(), len(report.get(k, [])))
    for m in report.get(k, []):
        print("  ", m)
print({k: v for k, v in report.items() if k not in ("errors", "warnings")})
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, len(graph["nodes"]), "nodes", len(graph["edges"]), "edges")
