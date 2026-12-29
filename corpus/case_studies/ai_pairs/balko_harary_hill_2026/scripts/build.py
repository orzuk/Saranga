"""Build the SARANGA v7 extraction of Balko 2026, "Proof of the Harary--Hill
conjecture: an exposition" (arXiv 2610.34444).

Node choices and spans were decided by reading the prepared source; this script
only slices those spans out of latex_facts.py's `source`, builds the JSON and
runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/balko_harary_hill_2026"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/balko_harary_hill_2026.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_balko_harary_hill_2026")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}

LABEL = re.compile(r"\\label\{[^{}]*\}")
def ws(s):
    return re.sub(r"\s+", " ", LABEL.sub("", s)).strip()
NS = ws(SRC)

# section headings of the paper, located in the normalized source
SECS = []
for s in facts["sections"]:
    if s.get("inside") is None:
        SECS.append((len(ws(SRC[:s["start"]])), f'{s["number"]} {s["title"]}'))

def section_at(pos):
    sec = ""
    for p, name in SECS:
        if p <= pos:
            sec = name
    return sec

def sp(start, end=None):
    """Verbatim span of the normalized source: first `start` through the end of `end`."""
    i = NS.index(start)
    if end is None:
        end = start
    j = NS.index(end, i) + len(end)
    return NS[i:j]

def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])

def sub(parent, start, end=None):
    """Span inside a parent statement (end=None: to the end of the parent)."""
    i = parent.index(start)
    j = len(parent) if end is None else parent.index(end, i) + len(end)
    return parent[i:j].strip()

nodes, edges = [], []
BY = {}
def node(**kw):
    kw.setdefault("origin", "paper")
    if "section" not in kw:
        kw["section"] = section_at(NS.index(kw["statement"]))
    for fld in ("assumptions", "conclusions"):
        for a in kw.get(fld, []):
            assert a in kw["statement"], (kw["id"], fld, a)
    for a in kw.get("also_stated_at", []):
        assert a in NS, (kw["id"], a)
    nodes.append(kw); BY[kw["id"]] = kw
    return kw

def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    assert s in BY and t in BY, (s, t)
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw); edges.append(e)

def disp(st):
    """The displayed formula(s) at the end of a result statement."""
    return st[st.index("\\["):]

def steps(parent, specs, start_seq=[0]):
    """specs: (name, subclass, start, end, short[, children]) ; returns ids."""
    ids = []
    for k, sp_ in enumerate(specs, 1):
        nm, sc, a, b, short = sp_[:5]
        kids = sp_[5] if len(sp_) > 5 else None
        start_seq[0] += 1
        sid = f"PSP{start_seq[0]}"
        par = BY[parent]
        st = sub(par["statement"], a, b)
        node(id=sid, type="proof_step", name=nm, statement=st, statement_short=short,
             subclass=sc, parent_id=parent, step_order=k, section=par["section"],
             origin=par["origin"], confidence=0.75)
        ids.append(sid)
        if kids:
            steps(sid, kids)
    return ids

STD = "standard (uncited)"

# ============================ 1 Introduction ============================
node(id="DP1", type="definition", name="Drawing of a graph",
     statement=sp(r"In a \emph{drawing} $D$", r"avoiding all other vertices."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="drawing",
     differentia=["vertices of $G$ are represented by distinct points of the plane",
                  "edges of $G$ are simple arcs joining their endpoints and avoiding all other vertices"],
     tags=["topological_graph_theory", "graph_drawing"])
node(id="AssumP1", type="assumption", name="Edges pass through no other vertices",
     statement=sp(r"We require that the edges pass through", r"other than their endpoints."),
     confidence=0.8, tags=["graph_drawing"])
node(id="AssumP2", type="assumption", name="General position of drawings",
     statement=sp(r"We also assume for simplicity", r"meet at a common interior point."),
     confidence=0.85,
     statement_short="Edges meet in finitely many points, never touch tangentially, and no three pass through one interior point.",
     tags=["graph_drawing", "general_position"])
node(id="DP2", type="definition", name="Crossing",
     statement=sp(r"A \emph{crossing} is a point", r"at least two edges."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="crossing", genus="point",
     differentia=["lies in the interior of at least two edges"], tags=["graph_drawing"])
node(id="DP3", type="definition", name="Number of crossings cr(D)",
     statement=sp(r"We write ${\rm cr}(D)$ for", r"in a drawing $D$."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="${\\rm cr}(D)$", tags=["crossing_number"])
node(id="DP4", type="definition", name="Crossing number",
     statement=sp(r"For a graph $G$ the \emph{crossing number", r"over all drawings $D$ of $G$."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="crossing number of $G$", genus="minimum value of ${\\rm cr}(D)$",
     differentia=["taken over all drawings $D$ of $G$"], tags=["crossing_number"])
cnj = sp(r"According to one of the most famous problems", r"\left\lfloor\frac{n-3}{2}\right\rfloor. \]")
node(id="CnjP1", type="conjecture", name="Harary--Hill conjecture",
     statement=cnj, confidence=0.9, origin="external",
     origin_citation="Guy 1960; Harary & Hill 1963 (Guy's conjecture)",
     assumptions=["for every positive integer $n$"],
     conclusions=[r"the crossing number of the complete graph $K_n$ on $n$ vertices satisfies \[{\rm cr}(K_n) = Z(n)\]"],
     also_stated_at=[sp(r"The Harary--Hill conjecture states that", r"\right\rfloor$.")],
     statement_short="Conjecture: ${\\rm cr}(K_n)=Z(n)=\\frac14\\lfloor\\frac n2\\rfloor\\lfloor\\frac{n-1}2\\rfloor\\lfloor\\frac{n-2}2\\rfloor\\lfloor\\frac{n-3}2\\rfloor$ for all $n$.",
     tags=["crossing_number", "complete_graph"])
node(id="TP1", type="theorem", name="Hill's drawings of K_n with Z(n) crossings",
     statement=sp(r"This conjecture dates back to the late 1950s", r"see~\cite{BeinekeWilson2010}."),
     confidence=0.7, origin="external", origin_citation="Anthony Hill (late 1950s); Beineke & Wilson 2010",
     conclusions=["Anthony Hill constructed drawings of $K_n$ with exactly $Z(n)$ crossings"],
     statement_short="Hill's construction: drawings of $K_n$ with exactly $Z(n)$ crossings exist, so ${\\rm cr}(K_n)\\le Z(n)$.",
     tags=["crossing_number", "upper_bound", "construction"])
node(id="TP2", type="theorem", name="Harary--Hill conjecture for 2-page drawings",
     statement=sp(r"The conjecture was first proved for \emph{2-page drawings}", r"~\cite{AbregoEtAl2013}."),
     confidence=0.75, origin="external", origin_citation="Ábrego et al. 2013",
     tags=["crossing_number", "book_drawings"])
node(id="TP3", type="theorem", name="Harary--Hill lower bound for shellable drawings",
     statement=sp(r"Subsequently, \'Abrego et al.", r"cylindrical and $x$-bounded drawings."),
     confidence=0.75, origin="external", origin_citation="Ábrego et al. 2014",
     tags=["crossing_number", "shellable_drawings"])
node(id="TP4", type="theorem", name="Harary--Hill conjecture for x-monotone drawings",
     statement=sp(r"Independently, Balko, Fulek, and Kyn\v{c}l", r"more general notions of the crossing number."),
     confidence=0.75, origin="external", origin_citation="Balko, Fulek, Kynčl 2015",
     tags=["crossing_number", "monotone_drawings"])
node(id="TP5", type="theorem", name="Harary--Hill conjecture for bishellable and seq-shellable drawings",
     statement=sp(r"The classes of drawings for which the Harary--Hill conjecture was known", r"~\cite{MutzelOettershagen2018}."),
     confidence=0.7, origin="external", origin_citation="Ábrego et al. 2018; Mutzel & Oettershagen 2018",
     tags=["crossing_number", "shellable_drawings"])
node(id="TP6", type="theorem", name="Harary--Hill lower bound for spherical geodesic drawings",
     statement=sp(r"More recently, Streltsova and Wagner", r"unique shortest geodesic arcs."),
     confidence=0.75, origin="external", origin_citation="Streltsova & Wagner 2025",
     tags=["crossing_number", "geodesic_drawings"])
node(id="TP7", type="theorem", name="Harary--Hill conjecture verified for n <= 14",
     statement=sp(r"By 2021, it had been verified for", r"~\cite{Aichholzer2021}."),
     confidence=0.75, origin="external", origin_citation="Aichholzer 2021",
     conclusions=["it had been verified for $n\\leq14$"],
     tags=["crossing_number", "computer_assisted"])
node(id="TP8", type="theorem", name="Flag-algebra lower bound cr(K_n) >= (0.985+o(1))Z(n)",
     statement=sp(r"Using flag algebras, Balogh", r"(0.985+o(1))Z(n)$."),
     confidence=0.8, origin="external", origin_citation="Balogh, Lidický, Salazar 2019",
     conclusions=["${\\rm cr}(K_n)\\geq(0.985+o(1))Z(n)$"],
     tags=["crossing_number", "lower_bound", "flag_algebras"])
node(id="TP9", type="theorem", name="Improved lower bound (0.9899+o(1))Z(n)",
     statement=sp(r"This was later improved to", r"~\cite{BaloghEtAl2026}."),
     confidence=0.75, origin="external", origin_citation="Balogh et al. 2026",
     conclusions=["$(0.9899+o(1))Z(n)$"],
     tags=["crossing_number", "lower_bound"])

# ============================ 2 Our contributions ============================
thm = fact("F1")
node(id="TP10", type="theorem", name="Harary--Hill theorem (crossing number of K_n)",
     statement=thm, confidence=1.0, origin="external", origin_citation="OpenAI 2026",
     main=True,
     assumptions=["For every positive integer $n$"],
     conclusions=["the crossing number of $K_n$ equals $Z(n)$"],
     tags=["crossing_number", "complete_graph", "polynomial_method"])
node(id="DP5", type="definition", name="Semisimple drawing",
     statement=sp(r"A drawing $D$ of a graph $G$ is called \emph{semisimple}", r"at their common endpoint."),
     confidence=0.9, origin="external", origin_citation="Fulek, Pelsmajer, Schaefer, Štefankovič 2012",
     definiendum="semisimple", genus="drawing $D$ of a graph $G$",
     differentia=["any two adjacent edges intersect only at their common endpoint"],
     tags=["graph_drawing"])
node(id="DP6", type="definition", name="Crossing count c_D(e,f)",
     statement=sp(r"For two distinct edges $e,f\in E(G)$", r"between $e$ and $f$ in $D$."),
     confidence=0.9, definiendum="$c_D(e,f)$", tags=["graph_drawing"])
node(id="DP7", type="definition", name="Pair-crossing number with Rule +",
     statement=sp(r"The \emph{pair-crossing number with Rule $+$}", r"over all semisimple drawings of $G$."),
     confidence=0.9, origin="external", origin_citation="Fulek, Pelsmajer, Schaefer, Štefankovič 2012",
     definiendum="pair-crossing number with Rule $+$",
     genus="minimum number of unordered pairs of crossing edges",
     differentia=["over all semisimple drawings of $G$"], tags=["crossing_number_variants"])
node(id="DP8", type="definition", name="Odd-crossing number with Rule +",
     statement=sp(r"Similarly, the \emph{odd-crossing number", r"semisimple drawings of $G$."),
     confidence=0.9, origin="external", origin_citation="Fulek, Pelsmajer, Schaefer, Štefankovič 2012",
     definiendum="odd-crossing number with Rule $+$",
     genus="minimum number of unordered pairs of edges crossing an odd number of times",
     differentia=["over all semisimple drawings of $G$"], tags=["crossing_number_variants"])
node(id="RP1", type="remark", name="Set formulas for pcr_+ and ocr_+",
     statement=sp(r"Equivalently, \[ {\rm pcr}_+(G)", r"all semisimple drawings $D$ of $G$."),
     confidence=0.75,
     statement_short="${\\rm pcr}_+$ and ${\\rm ocr}_+$ are the minima over semisimple drawings of the number of edge pairs with $c_D(e,f)>0$, resp. odd.",
     tags=["crossing_number_variants"])
sec2_copy = sp(r"In Subsection~\ref{subsec-variants}, we show", r"for every positive integer $n$.")

# ============================ 3 Proof of Theorem 1 ============================
ov = sp(r"The proof combines Tutte's algebraic approach", r"standard double counting from the odd cases.")
node(id="PP1", type="proof", name="Proof overview of the Harary--Hill theorem",
     statement=ov, confidence=0.85, proves="TP10",
     proof_strategy=["contradiction", "algebraic_manipulation"],
     statement_short="Sketch: polynomial-method dimension count plus Tutte's cycle identity. Squared polynomials weighted by signed coefficients vanish on crossing pairs; a minimal-degree vanishing $P$ is divisible by $C$, a contradiction.",
     tags=["polynomial_method", "crossing_number"])
steps("PP1", [
    ("Polynomial-method dimension principle", "setup", "The proof combines",
     r"\cite{Green2026Siegel,OpenAI2026Siegel}.", "Recall the dimension-counting principle: fewer points than $\\dim\\mathcal S$ forces a nonzero vanishing polynomial."),
    ("Choice of X and S", "introduce_variable", r"For us, $\mathcal{X}$ will be", r"=Z(2s+1)$.",
     "$\\mathcal X$: crossing pairs of a simple drawing of $K_{2s+1}$; $\\mathcal S$: bisymmetric polynomials, $\\dim\\mathcal S=Z(2s+1)$."),
    ("Edges as basis of the edge space", "introduce_variable", "The connection between",
     r"real vector space $C_1(\vec{K}_n;\mathbb{R})$.", "Edges of the oriented $K_n$ form a basis of $C_1$ (Tutte's approach)."),
    ("Tutte cycles from Lagrange weights", "introduce_variable", r"\emph{Cycles} are then",
     r"for all $0\le a,b\le n-2$.", "Lagrange weights $w_i$ make $\\sum w_iw_jt_i^at_j^b[v_iv_j]$ cycles."),
    ("Signed identity on crossing pairs", "apply_lemma", r"Let $\mathcal{X}_{\pm}$ be the set of all ordered pairs",
     r"has size ${\rm cr}(D)$.", "The cycle identity gives $\\sum a_\\alpha P^2=0$; antisymmetry makes $|\\mathcal X|={\\rm cr}(D)$."),
    ("Assume few crossings; pick minimal P", "contradiction_setup", r"Thus, if ${\rm cr}(D)$ is smaller",
     r"minimum degree in the first variable.", "If ${\\rm cr}(D)<\\dim\\mathcal S$, a nonzero $P$ vanishes on $\\mathcal X$; take one of minimal $u$-degree."),
    ("Divisibility by C contradicts minimality", "apply_lemma", "However, a second application",
     r"contradicting the choice of $P$.", "A second cycle-identity application gives $P(u,v,u,y)\\equiv0$, so $C\\mid P$ and $P/C$ is a smaller solution."),
    ("Conclude and reduce even n", "conclude", r"Thus, ${\rm cr}(D) \geq Z(2s+1)$.", None,
     "Hence ${\\rm cr}(D)\\ge Z(2s+1)$; even $n$ by double counting."),
])

# ---- 3.1 Algebraic preliminaries ----
node(id="LP1", type="lemma", name="Lagrange interpolation weighted-sum identity",
     statement=fact("F2"), confidence=1.0,
     assumptions=[r"For a positive integer $n$ and distinct real numbers $t_1,\dots,t_n$, let $F(x) = \prod_{i=1}^n (x-t_i)$.",
                  "every real polynomial $P(x)$ of degree at most $n-2$"],
     conclusions=[r"\[ \sum_{i=1}^n \frac{P(t_i)}{F'(t_i)} = 0. \]"],
     statement_short="For distinct nodes $t_i$ and $F=\\prod(x-t_i)$, $\\sum_i P(t_i)/F'(t_i)=0$ whenever $\\deg P\\le n-2$.",
     tags=["interpolation", "identity"])
node(id="PP2", type="proof", name="Proof of Lemma 2", statement=fact("F3"), confidence=1.0,
     proof_strategy=["algebraic_manipulation", "direct"],
     statement_short="Write $P$ by Lagrange interpolation and compare the coefficients of $x^{n-1}$ on both sides.",
     tags=["interpolation"])
steps("PP2", [
    ("Lagrange interpolation formula", "apply_lemma", "Using Lagrange interpolation",
     r"F'(t_i)=\prod_{j\neq i}(t_i-t_j)$.", "Expand $P$ by Lagrange interpolation with weights $1/F'(t_i)$."),
    ("Compare top coefficients", "algebraic_manipulation", r"The coefficient of $x^{n-1}$ is zero",
     r"\frac{P(t_i)}{F'(t_i)}$.", "The $x^{n-1}$ coefficient is $0$ on the left and $\\sum P(t_i)/F'(t_i)$ on the right."),
    ("Conclude the identity", "conclude", "Thus, we obtain", None, "Hence the weighted sum is zero."),
])
node(id="DP9", type="definition", name="Polynomial space P_{a,b}",
     statement=sp(r"For non-negative integers $a$ and $b$, we let", r"in $y$, respectively."),
     confidence=0.9, definiendum="$\\mathcal{P}_{a,b}$", genus="vector space of real polynomials in $x$ and $y$",
     differentia=["degrees at most $a$ in $x$ and $b$ in $y$"], tags=["polynomials"])
node(id="LP2", type="lemma", name="Unique interpolation on two triangular grids",
     statement=fact("F4"), confidence=1.0,
     assumptions=[r"For an integer $s\ge2$, let $t_1,\dots,t_{2s}$ be distinct real numbers.",
                  r"For either choice $(a,b)\in\{(s-1,s-2),(s-2,s-1)\}$",
                  r"any prescribed real numbers $c_{i,j}$ with $(i,j)\in L_s$"],
     conclusions=[r"there exists a unique polynomial $P\in\mathcal P_{a,b}$ satisfying $P(t_i,t_j)=c_{i,j}$ for all $(i,j)\in L_s$",
                  r"every nonzero polynomial in either space is nonzero at some point $(t_i,t_j)$ with $(i,j)\in L_s$"],
     statement_short="Values on the two triangular index sets $L_s$ (size $s(s-1)$) determine a unique polynomial in $\\mathcal P_{s-1,s-2}$ or $\\mathcal P_{s-2,s-1}$.",
     tags=["interpolation", "uniqueness", "existence"])
node(id="PP3", type="proof", name="Proof of Lemma 3", statement=fact("F5"), confidence=1.0,
     proof_strategy=["induction", "algebraic_manipulation"],
     statement_short="Reduce to injectivity of the evaluation map; induction on $s$, factoring out $(x-t_s)(x-t_{s+1})$ and passing to the other space.",
     tags=["interpolation"])
p3 = steps("PP3", [
    ("Reduce to the homogeneous system", "setup", "Consider the system",
     r"for any prescribed values $c_{i,j}$.", "Square linear system: suffices that only the zero polynomial vanishes on $L_s$."),
    ("Symmetry reduces to one space", "setup", "We prove this simultaneously",
     r"consider $P\in\mathcal P_{s-1,s-2}$.", "Induction on $s$ for both spaces; swapping variables and blocks reduces to $\\mathcal P_{s-1,s-2}$."),
    ("Base case s=2", "induction_step", r"For $s=2$,", r"so $P=0$.", "For $s=2$, a linear polynomial in $x$ with two roots is zero."),
    ("Factor out two linear factors", "induction_step", r"Now suppose $s\ge3$.",
     r"for some $R\in\mathcal P_{s-3,s-2}$.", "Rows $t_s$ and $t_{s+1}$ vanish, so $P=(x-t_s)(x-t_{s+1})R$."),
    ("Restrict to L_{s-1}", "other", "Delete the numbers", r"Thus, $R$ vanishes at all these points.",
     "After deleting $t_s,t_{s+1}$, $R$ vanishes on $L_{s-1}$."),
    ("Apply the induction hypothesis", "conclude", r"Since $ R\in", None,
     "$R$ lies in the other space for $s-1$, so $R=0$ and $P=0$."),
])
edge(p3[0], p3[1], conf=0.7); edge(p3[1], p3[3], conf=0.75); edge(p3[3], p3[4], conf=0.8)
edge(p3[4], p3[5], conf=0.8); edge(p3[2], p3[5], conf=0.7)
node(id="DP10", type="definition", name="Nodes t_1..t_{2s} and F(x)",
     statement=sp(r"Let $s\ge2$, let $t_1,\dots,t_{2s}$ be distinct real numbers, and set", r"(x-t_i)$."),
     confidence=0.85, definiendum=["$t_1,\\dots,t_{2s}$", "$F(x)$"], tags=["interpolation"])
node(id="DP11", type="definition", name="Linear ordering of the nodes",
     statement=sp(r"Let $\prec$ be a linear ordering", r"t_{2s}\}$."),
     confidence=0.85, definiendum="$\\prec$", tags=["order"])
node(id="DP12", type="definition", name="Sign function S(i,j)",
     statement=sp(r"We define \[ S(i,j)=", r"with $1 \leq i,j \leq 2s$."),
     confidence=0.9, definiendum="$S(i,j)$",
     statement_short="$S(i,j)=\\pm\\frac12$ according to whether $t_i\\prec t_j$ or $t_j\\prec t_i$, and $0$ on the diagonal.",
     tags=["order"])
node(id="DP13", type="definition", name="Pairing M(P,Q)",
     statement=sp(r"For any two real polynomials $P(x,y)$ and $Q(x,y)$, we also set", r"\end{equation}"),
     confidence=0.9, definiendum="$M(P,Q)$",
     statement_short="$M(P,Q)=\\sum_{i,j}S(i,j)\\frac{t_i-t_j}{F'(t_i)F'(t_j)}P(t_i,t_j)Q(t_i,t_j)$, a bilinear pairing.",
     tags=["bilinear_form"])
node(id="EP1", type="equation", name="Definition of the pairing M", statement=fact("F6"),
     confidence=1.0, tags=["bilinear_form"])
node(id="LP3", type="lemma", name="Nondegeneracy of M on P_{s-2,s-2}",
     statement=fact("F7"), confidence=1.0,
     assumptions=[r"Let $s\ge 2$ be an integer.",
                  r"$P\in\mathcal P_{s-2,s-2}$ satisfies $M(P,Q)=0$ for every $Q\in\mathcal P_{s-1,s-1}$"],
     conclusions=["$P=0$"],
     statement_short="If $M(P,Q)=0$ for all $Q\\in\\mathcal P_{s-1,s-1}$, then $P\\in\\mathcal P_{s-2,s-2}$ is zero, for any order $\\prec$.",
     tags=["bilinear_form", "nondegeneracy"])
node(id="PP4", type="proof", name="Proof of Lemma 4", statement=fact("F8"), confidence=1.0,
     proof_strategy=["contradiction", "algebraic_manipulation"],
     statement_short="Lemma 2 lets one shift $S(i,j)$ row by row, reducing $M$ to signed sums over $L_s$; a Lemma 3 delta polynomial $Q$ isolates one nonzero term.",
     tags=["bilinear_form"])
p4 = steps("PP4", [
    ("Relabel by the order; restrict Q", "setup", "We relabel", r"\subseteq\mathcal P_{s-1,s-1}$.",
     "Relabel nodes in $\\prec$-order and take $Q\\in\\mathcal P_{s-2,s-1}$."),
    ("Row sums vanish by Lemma 2", "apply_lemma", r"For each fixed $i$", r"Q(t_i,t_j)=0. \]",
     "Each row sum $\\sum_j\\frac{t_i-t_j}{F'(t_i)F'(t_j)}PQ$ vanishes by Lemma 2 (degree $\\le2s-2$)."),
    ("Shift S(i,j) by constants per row", "algebraic_manipulation", "Consequently, subtracting",
     r"zero sum above.", "Adding $\\mp\\frac12$ to each row of $S$ leaves $M(P,Q)$ unchanged."),
    ("M as signed sums over L_s", "algebraic_manipulation", r"Since the terms with $i=j$ vanish",
     r"the nodes are pairwise distinct.", "$M(P,Q)$ becomes a sum over $L_s$ with nonzero coefficients."),
    ("Assume P nonzero", "contradiction_setup", r"Suppose for contradiction that $P\neq0$.",
     r"P(t_{i_0},t_{j_0})\neq0$.", "If $P\\ne0$, Lemma 3 gives a point of $L_s$ where $P\\ne0$."),
    ("Delta test polynomial", "apply_lemma", "The same lemma provides", r"indexed by $L_s$.",
     "Lemma 3 gives $Q$ equal to $1$ at that point and $0$ elsewhere on $L_s$."),
    ("Contradiction", "conclude", "The resulting sum", None, "Only one term survives, contradicting $M(P,Q)=0$."),
])
edge(p4[0], p4[1], conf=0.7); edge(p4[1], p4[2], conf=0.85, basis="named")
edge(p4[2], p4[3], conf=0.85); edge(p4[3], p4[6], conf=0.8); edge(p4[4], p4[6], conf=0.8)
edge(p4[5], p4[6], conf=0.85)

# ---- 3.2 Treating crossings algebraically ----
node(id="DP14", type="definition", name="Simple drawing",
     statement=sp(r"A drawing $D$ of a graph $G$ is \emph{simple}", r"a crossing or a common endpoint."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="simple", genus="drawing $D$ of a graph $G$",
     differentia=["any two edges intersect at most once"], tags=["graph_drawing"])
node(id="DP15", type="definition", name="Polygonal drawing",
     statement=sp(r"We say that a drawing $D$ is \emph{polygonal}", r"near every vertex and crossing."),
     confidence=0.9, definiendum="polygonal", genus="drawing",
     differentia=["all edges are represented by polygonal curves that are straight near every vertex and crossing"],
     tags=["graph_drawing"])
node(id="TP11", type="theorem", name="Optimal drawings of K_n can be made simple",
     statement=sp(r"It is a well-known fact that every drawing", r"~\cite{Guy1972}."),
     confidence=0.85, origin="external", origin_citation="Guy 1972",
     assumptions=["every drawing of $K_n$ with the minimum number of crossings"],
     conclusions=["can be redrawn without increasing the number of crossings so that the resulting drawing is simple"],
     tags=["graph_drawing", "crossing_number"])
node(id="ClP1", type="claim", name="Optimal drawings can be made polygonal",
     statement=sp(r"By local modifications near vertices", r"without changing the number of crossings."),
     confidence=0.7, origin="external", origin_citation=STD,
     conclusions=["it can also be made polygonal without changing the number of crossings"],
     tags=["graph_drawing"])
node(id="DP16", type="definition", name="Polygonal drawing D of oriented graph G",
     statement=sp(r"Let $D$ be a polygonal drawing of an oriented graph $\vec{G}=(V,E)$."),
     confidence=0.7, definiendum=["$D$", "$\\vec{G}=(V,E)$"], tags=["graph_drawing"])
node(id="DP17", type="definition", name="Real edge space C_1",
     statement=sp(r"The \emph{real edge space}", r"as a basis."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="real edge space $C_1(\\vec{G};\\mathbb R)$", genus="vector space",
     differentia=["having these oriented edges as a basis"], tags=["chain_complex"])
node(id="DP18", type="definition", name="Chains",
     statement=sp(r"Its elements, called \emph{chains}", r"with its reference orientation."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="chains", genus="formal linear combinations $z=\\sum_{e\\in E}z_e e$",
     differentia=["with real coefficients"], tags=["chain_complex"])
node(id="DP19", type="definition", name="Directed edge notation [uv]",
     statement=sp(r"For adjacent vertices $u,v$, we write", r"$[uv]=-[vu]$."),
     confidence=0.9, definiendum="$[uv]$", tags=["chain_complex"])
node(id="DP20", type="definition", name="Convention [vv]=0",
     statement=sp(r"We also set $[vv]=0$."), confidence=0.8, definiendum="$[vv]$", tags=["chain_complex"])
node(id="DP21", type="definition", name="Vertex space C_0",
     statement=sp(r"The \emph{vertex space}", r"as a basis."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="vertex space $C_0(\\vec{G};\\mathbb R)$", tags=["chain_complex"])
node(id="DP22", type="definition", name="Boundary map",
     statement=sp(r"The \emph{boundary map}", r"for a chain $z=\sum_{[uv]\in E}z_{[uv]} [uv]$."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="boundary map $\\partial$", genus="linear map",
     differentia=["$\\partial([uv])=e_v-e_u$"], tags=["chain_complex"])
node(id="DP23", type="definition", name="Cycle (in the edge space)",
     statement=sp(r"A chain $z$ is a \emph{cycle}", r"equals the sum on outgoing edges."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="cycle", genus="chain $z$", differentia=["$\\partial(z)=0$"], tags=["chain_complex"])
node(id="ExP1", type="example", name="Cycle in an oriented triangle", statement=fact("F9"),
     confidence=1.0,
     statement_short="In an oriented triangle, $\\alpha[ab]+\\beta[ca]+\\gamma[bc]$ with $\\alpha=\\beta=\\gamma$ has zero boundary, so it is a cycle.",
     tags=["chain_complex"])
node(id="DP24", type="definition", name="Crossing pair c_{e,f}",
     statement=sp(r"For distinct edges $e$ and $f$ of $\vec{G}$ that share a crossing", r"the pair $(c,(e,f))$."),
     confidence=0.9, definiendum="$c_{e,f}$", tags=["graph_drawing"])
node(id="DP25", type="definition", name="Sign of a crossing",
     statement=sp(r"The \emph{sign of} $c_{e,f}$", r"to the left side of $e$."),
     confidence=0.9, definiendum="sign of $c_{e,f}$", genus="sign of the determinant $\\det(t_e,t_f)$",
     tags=["graph_drawing", "orientation"])
node(id="ClP2", type="claim", name="Crossing sign is antisymmetric",
     statement=sp(r"Note that the sign of $c_{e,f}$ is opposite", r"sign of $c_{f,e}$."),
     confidence=0.7, rigor="semi_formal",
     conclusions=["the sign of $c_{e,f}$ is opposite to the sign of $c_{f,e}$"], tags=["orientation"])
node(id="DP26", type="definition", name="Algebraic crossing number I_D(e,f)",
     statement=sp(r"For distinct edges $e$ and $f$ of $\vec{G}$, let $I_D(e,f)$", r"of $e$ and $f$ in $D$."),
     confidence=0.9, definiendum="$I_D(e,f)$", genus="sum of the signs of pairs $c_{e,f}$",
     differentia=["over all crossings $c$ of $e$ and $f$ in $D$"], tags=["algebraic_crossing_number"])
node(id="DP27", type="definition", name="Convention I_D(e,e)=0",
     statement=sp(r"We set $I_D(e,e) = 0$", r"cross at $c$."),
     confidence=0.75, definiendum="$I_D(e,e)$", tags=["algebraic_crossing_number"])
node(id="DP28", type="definition", name="Rotation order at a vertex",
     statement=sp(r"For every vertex $v$ of $\vec{G}$, we fix a linear order", r"radial counterclockwise order."),
     confidence=0.85, definiendum="$\\prec_v$",
     statement_short="$\\prec_v$ is the counterclockwise rotation of edges at $v$, cut at an arbitrary gap into a linear order.",
     tags=["rotation_system"])
node(id="DP29", type="definition", name="Rotation sign T_D^v and orientation sign sigma_D",
     statement=sp(r"For edges $e$ and $f$ incident to a vertex $v$, we set", r"points into } v. \end{cases} \]"),
     confidence=0.9, definiendum=["$T_D^v(e,f)$", "$\\sigma_D(v,e)$"],
     statement_short="$T_D^v(e,f)=\\pm1$ by the order $\\prec_v$ (0 if $e=f$); $\\sigma_D(v,e)=\\pm1$ as $e$ points out of or into $v$.",
     tags=["rotation_system", "orientation"])
node(id="DP30", type="definition", name="Reverse orientation of an edge",
     statement=sp(r"Observe that $\sigma_D(v, \bar e)", r"orientation $\bar e$ of $e$."),
     confidence=0.7, definiendum="$\\bar e$", tags=["orientation"])
node(id="DP31", type="definition", name="Bilinear form J_D",
     statement=sp(r"Finally, for two not necessarily distinct edges", r"\end{equation}"),
     confidence=0.9, definiendum="$J_D(e,f)$",
     statement_short="$J_D(e,f)$ is the algebraic crossing number $I_D(e,f)$ plus half the signed rotation terms at shared endpoints.",
     tags=["algebraic_crossing_number", "bilinear_form"])
node(id="EP2", type="equation", name="Definition of J_D", statement=fact("F10"), confidence=1.0,
     tags=["bilinear_form"])
node(id="ClP3", type="claim", name="J_D is alternating",
     statement=sp(r"Note that $J_D(e,e) = 0$ for every edge", r"for all edges $e$ and $f$ of $\vec{G}$."),
     confidence=0.7, rigor="semi_formal",
     conclusions=[r"$J_D(e,e) = 0$ for every edge $e$ of $\vec{G}$", r"$J_D(e,f) = -J_D(f,e)$ for all edges $e$ and $f$ of $\vec{G}$"],
     tags=["bilinear_form"])
node(id="ClP4", type="claim", name="J_D changes sign under edge reversal",
     statement=sp(r"The choice of $\sigma_D(v,e)$ guarantees", r"of $e$ and $f$, respectively."),
     confidence=0.7, rigor="semi_formal",
     conclusions=[r"$J_D(\bar e,f) = - J_D(e,f)$ and $J_D(e,\bar f) = -J_D(e,f)$"],
     tags=["bilinear_form", "orientation"])
node(id="RP2", type="remark", name="Vertex term mimics a crossing",
     statement=sp(r"Moreover, the second term in $J_D(e,f)$ is chosen", r"portions of $e$ and $f$."),
     confidence=0.75,
     statement_short="The rotation term is calibrated so that a crossing turned into a vertex contributes, via its four spokes, exactly the crossing's sign.",
     tags=["bilinear_form"])
node(id="DP32", type="definition", name="Bilinear extension of J_D to chains",
     statement=sp(r"We extend $J_D$ to arbitrary pairs", r"bilinear extension of~\eqref{eq-J}."),
     confidence=0.9, definiendum="$J_D(z,z')$", tags=["bilinear_form"])
node(id="DP33", type="definition", name="Bilinear extension of I_D",
     statement=sp(r"We extend $I_D$ bilinearly in the same way."), confidence=0.85,
     definiendum="$I_D(z,z')$", tags=["algebraic_crossing_number"])
node(id="LP4", type="lemma", name="Cycle identity: J_D vanishes on pairs of cycles",
     statement=fact("F11"), confidence=1.0,
     assumptions=[r"Let $\vec{G}$ be an oriented graph and $D$ be a polygonal drawing of $\vec{G}$."],
     conclusions=[r"Any two cycles $z$ and $z'$ from $C_1(\vec{G};\mathbb{R})$ satisfy $J_D(z,z')=0$."],
     tags=["algebraic_crossing_number", "cycle_space", "identity"])
node(id="PP5", type="proof", name="Proof of Lemma 5 (cycle identity)", statement=fact("F12"), confidence=1.0,
     proof_strategy=["geometric", "algebraic_manipulation"],
     statement_short="Planarize the drawing and lift cycles; crossings become vertices with equal contribution. Facial boundaries span the cycle space, and each face's corner contributions cancel edge by edge.",
     tags=["planarization", "cycle_space"])
p5 = steps("PP5", [
    ("Planarize and lift the cycles", "introduce_variable", r"Let $\widehat D$ be the plane drawing",
     r"lifting it to $\widehat z' \in C_1(\widehat{G};\mathbb{R})$.", "Replace crossings by vertices and lift $z,z'$ to chains of the planarization."),
    ("Lifts are cycles", "other", "The boundary equations remain unchanged", r"are cycles of $\widehat{G}$.",
     "Boundary balance is preserved, so the lifts are cycles."),
    ("Cut choice at new vertices is irrelevant", "other", r"We apply the definition of $J_D$ also",
     r"because $\widehat z$ and $\widehat z'$ are cycles.", "Moving the cut at a vertex changes its contribution by a multiple of the cycle condition, i.e. by zero."),
    ("Planarization preserves J", "other", r"We now show that $ J_D(z,z')", r"it suffices to show $J_{\widehat D}(\widehat z,\widehat z') = 0$.",
     "Show $J_D(z,z')=J_{\\widehat D}(\\widehat z,\\widehat z')$.", [
        ("Only vertex terms remain", "other", r"Since $\widehat D$ has no crossings",
         r"agree with those in $J_D(z,z')$.", "$\\widehat D$ is plane; at original vertices the contributions agree."),
        ("Contribution at a former crossing", "other", r"At a crossing $c$ of edges $e,f$",
         r"to $J_{\widehat D}(\widehat z,\widehat z')$.", "A former crossing contributes $\\varepsilon(z_ez'_f-z_fz'_e)$."),
        ("Spoke computation", "algebraic_manipulation", r"Indeed, when $\varepsilon_{c_{e,f}}=1$",
         r"Both signs reverse when $\varepsilon_{c_{e,f}}=-1$.", "Order the four spokes and evaluate the mixed terms of the $J$ formula."),
        ("Match with I_D", "conclude", r"The expression $\varepsilon_{c_{e,f}}", None,
         "This equals the crossing's contribution to $I_D$, so the two forms agree."),
     ]),
    ("Face boundary chains", "introduce_variable", r"For each bounded face $F$ of $\widehat D$",
     r"if $e$ is not an edge of $\vec{C}$.", "Introduce facial boundary chains $c_F$ and a counterclockwise simple cycle $\\vec C$."),
    ("Simple cycle is a sum of faces", "invoke_identity", r"Then, $ \vec{C}=", r"changes the sign of this sum.",
     "$\\vec C$ is the sum of the face boundaries inside it."),
    ("Faces span the cycle space", "other", "Since every cycle is a real linear combination",
     r"the cycle space ${\rm Ker}\, \partial$.", "Hence facial boundaries span ${\\rm Ker}\\,\\partial$."),
    ("Reduce to a single facial boundary", "setup", "We may therefore write",
     r"oriented with the face $F$ on its left.", "By bilinearity, it suffices to treat $\\widehat z=c_F$."),
    ("Vertex weights b_v", "introduce_variable", r"Writing $\widehat z' =", r"at every vertex $v$.",
     "Set $b_v(e)=\\sigma(v,e)\\widehat z'_e$; they sum to zero at each vertex."),
    ("Corner identity for T", "introduce_variable", r"Consider a corner $\kappa$",
     r"holds and $0$ otherwise.", "For a corner $\\kappa$ between $e,g$: $T(e,f)-T(g,f)=\\mathbf1_{f=e}+\\mathbf1_{f=g}+c$."),
    ("Verify the corner identity", "other", r"Indeed, when $e\ne g$ and the cut lies outside",
     r"reduces to $0=1+1-2$.", "Check the identity for the cut outside or inside $\\kappa$, and for degree one."),
    ("Vertex contribution as corner sum", "algebraic_manipulation", r"By the definition of $J_{\widehat D}(c_F,\widehat z')$",
     r"all corners of $F$ at $v$.", "Write the vertex contribution and decompose $\\sigma\\widehat z_h$ over the corners of $F$ at $v$."),
    ("Corner coefficients", "other", "The boundary traversal",
     r"including zero when $e=g$.", "Each corner contributes $\\mathbf1_{h=e}-\\mathbf1_{h=g}$."),
    ("Corner contributes half b_v sum", "algebraic_manipulation", r"Thus, the corner $\kappa$ contributes",
     r"which holds as $\widehat z'$ is a cycle.", "A corner contributes $\\frac12(b_v(e)+b_v(g))$."),
    ("Telescoping over boundary edges", "algebraic_manipulation", "Summing over all corners",
     r"repeats vertices or edges.", "Each boundary edge contributes $\\frac12b_v(e)+\\frac12b_w(e)=0$."),
    ("Conclude J vanishes", "conclude", r"Hence $J_{\widehat D}(\widehat z,\widehat z')=0$ for every facial boundary", None,
     "$J$ vanishes on facial boundaries, hence on all cycles, so $J_D(z,z')=0$."),
])
k4 = [n["id"] for n in nodes if n.get("parent_id") == p5[3]]
edge(p5[0], p5[1], conf=0.8); edge(p5[2], k4[2], conf=0.75, basis="named")
edge(k4[0], k4[3], conf=0.75); edge(k4[1], k4[3], conf=0.8); edge(k4[2], k4[1], conf=0.75, basis="named")
edge(p5[4], p5[5], conf=0.8); edge(p5[5], p5[6], conf=0.85); edge(p5[6], p5[7], conf=0.85, basis="named")
edge(p5[1], p5[7], conf=0.7); edge(p5[8], p5[13], conf=0.8, basis="named")
edge(p5[9], p5[13], conf=0.85); edge(p5[11], p5[12], conf=0.75); edge(p5[12], p5[13], conf=0.8, basis="named")
edge(p5[13], p5[14], conf=0.85); edge(p5[14], p5[15], conf=0.85, basis="named")
edge(p5[7], p5[15], conf=0.85); edge(p5[3], p5[15], conf=0.85)

# ---- 3.3 Lower bound on the number of crossings ----
node(id="DP34", type="definition", name="Vertex labels t_i",
     statement=sp(r"We associate each vertex $v_i$ of $\vec{K}_n$ with a real number $t_i$ so that the numbers $t_1,\dots,t_n$ are pairwise distinct."),
     confidence=0.8, definiendum="$t_i$", tags=["interpolation"])
node(id="DP35", type="definition", name="Lagrange weights w_i",
     statement=sp(r"To define the weights, we set", r"is the derivative of $F$."),
     confidence=0.9, definiendum=["$F(x)$", "$w_i$"], tags=["interpolation"])
node(id="ClP5", type="claim", name="Weights annihilate low-degree monomials",
     statement=sp(r"The weights $w_i$ are chosen so that", r"$0 \leq a \leq n-2$."),
     confidence=0.75,
     conclusions=[r"$\sum_{i=1}^n w_it_i^a = 0$ for every integer $a$ with $0 \leq a \leq n-2$"],
     tags=["interpolation", "identity"])
node(id="DP36", type="definition", name="Notation [n]",
     statement=sp(r"For a positive integer $n$, we write $[n]$", r"\{1,\dots,n\}$."),
     confidence=0.9, origin="external", origin_citation=STD, definiendum="$[n]$", tags=["notation"])
node(id="LP5", type="lemma", name="Weighted J_D sum vanishes for low-degree polynomials",
     statement=fact("F13"), confidence=1.0,
     assumptions=[r"Let $n \geq 2$ be an integer and let $D$ be a polygonal drawing of an oriented $\vec{K}_n$.",
                  r"every polynomial $H(u,v,x,y)$ of degree at most $n-2$ separately in each variable"],
     conclusions=[fact("F14")],
     statement_short="For any $H$ of degree $\\le n-2$ in each variable, $\\sum w_iw_jw_kw_l J_D([v_iv_j],[v_kv_l])H(t_i,t_j,t_k,t_l)=0$.",
     tags=["identity", "polynomial_method"])
node(id="EP3", type="equation", name="Weighted J_D identity", statement=fact("F14"), confidence=1.0,
     tags=["identity"])
node(id="PP6", type="proof", name="Proof of Lemma 6", statement=fact("F15"), confidence=1.0,
     proof_strategy=["algebraic_manipulation", "direct"],
     statement_short="The chains $z_{a,b}=\\sum w_iw_jt_i^at_j^b[v_iv_j]$ are cycles by Lemma 2; Lemma 5 kills monomials, then linearity.",
     tags=["cycle_space"])
p6 = steps("PP6", [
    ("Define the chains z_{a,b}", "introduce_variable", r"For integers $0\leq a,b\leq n-2$, we define the chain",
     r"contains all edges.", "Define $z_{a,b}=\\sum_{i,j}w_iw_jt_i^at_j^b[v_iv_j]$."),
    ("Compute the boundary", "algebraic_manipulation", r"The boundary of $z_{a,b}$ is", r"e_{v_k}. \]",
     "Expand $\\partial(z_{a,b})$ vertex by vertex."),
    ("Boundary vanishes by Lemma 2", "apply_lemma", r"The coefficient $w_k", r"every $z_{a,b}$ is a cycle.",
     "Each coefficient vanishes since $\\sum_i w_it_i^c=0$, so $z_{a,b}$ is a cycle."),
    ("Monomials via Lemma 5", "apply_lemma", r"If $H$ is a monomial", r"as $z_{a,b}$ and $z_{c,d}$ are cycles.",
     "For a monomial the sum is $J_D(z_{a,b},z_{c,d})=0$ by Lemma 5."),
    ("Extend by linearity", "conclude", r"In general, the polynomial $H$", None, "Every admissible $H$ is a combination of monomials."),
])
for a, b in zip(p6, p6[1:]):
    edge(a, b, conf=0.8)

thmpf = fact("F16")
node(id="PP7", type="proof", name="Proof of Theorem 1 (Harary--Hill)", statement=thmpf, confidence=1.0,
     proof_strategy=["contradiction", "minimal_counterexample", "algebraic_manipulation"],
     statement_short="Polynomial method with Tutte's cycle identity, by contradiction on $n=2s+1$. If ${\\rm cr}(D)<\\dim\\mathcal S$, a minimal-degree $P$ vanishes on all crossing pairs; Lemma 4 at each vertex forces $C\\mid P$, contradicting minimality.",
     tags=["polynomial_method", "crossing_number"])
p7 = steps("PP7", [
    ("Reduce to the lower bound", "setup", "Since there are known constructions",
     r"it suffices to prove the tight lower bound.", "Known drawings give ${\\rm cr}(K_n)\\le Z(n)$; only the lower bound remains."),
    ("Optimal simple polygonal drawing; small n", "setup", r"Let $D$ be a drawing of $K_n$ with a minimum",
     r"so we assume that $n \geq 5$.", "Take an optimal drawing, WLOG simple and polygonal; $n\\le4$ is trivial."),
    ("Reduce even n to odd n", "setup", "It also suffices to prove the conjecture for odd",
     r"for an integer $s\ge2$.", "Double counting crossing-vertex pairs reduces $n=2s+2$ to $n=2s+1$."),
    ("Orientation, labels and weights", "introduce_variable", r"Let the vertices of $K_n$ be",
     r"$w_i = 1/F'(t_i)$.", "Orient $K_n$, label vertices by distinct reals, set Lagrange weights."),
    ("Crossing pairs X_pm", "introduce_variable", r"Let $\mathcal{X}_{\pm}$ be the set of ordered pairs",
     r"|\mathcal{X}_{\pm}|/2$.", "$\\mathcal X_\\pm$: ordered crossing pairs, exactly the disjoint pairs with $J_D\\ne0$; ${\\rm cr}(D)=|\\mathcal X_\\pm|/2$."),
    ("Bisymmetric polynomial space S", "introduce_variable", r"Let $\mathcal{S}$ be the vector space",
     r"= P(v,u,y,x)$.", "$\\mathcal S$: polynomials of degree $\\le s-2$ per variable, symmetric in $(u,v)$ and in $(x,y)$."),
    ("Dimension of S", "algebraic_manipulation", r"The polynomials $u^av^b+u^bv^a$",
     r"\dim\mathcal S = \binom{s}{2}^2$.", "A product basis gives $\\dim\\mathcal S=\\binom s2^2$."),
    ("Evaluation P_alpha", "introduce_variable", r"For $P\in\mathcal S$ and $\alpha=",
     r"the endpoints of either edge.", "Define $P_\\alpha$, well defined by symmetry."),
    ("Vandermonde-type factor Delta", "introduce_variable", r"We define the polynomial \[ \Delta",
     r"separately in each coordinate.", "$\\Delta$ vanishes on adjacent pairs and flips sign under edge reversal."),
    ("Apply Lemma 6 to P^2 Delta", "apply_lemma", r"For any $P\in\mathcal S$, the polynomial $H = P^2\Delta$",
     r"with no common endpoint.", "Lemma 6 for $H=P^2\\Delta$; only crossing pairs contribute."),
    ("Signed coefficient identity", "algebraic_manipulation", r"For each ordered pair in $\mathcal{X}_{\pm}$, its four",
     r"every $a_\alpha$ is nonzero.", "Orientation-invariance gives $\\sum_{\\alpha}a_\\alpha P_\\alpha^2=0$ with all $a_\\alpha\\ne0$."),
    ("Positive half X has cr(D) pairs", "other", r"For $\alpha=(\{v_i,v_j\},\{v_k,v_l\})$, exchanging",
     r"={\rm cr}(D)$.", "$a_\\alpha=-a_{\\alpha'}$, so $\\mathcal X=\\{a_\\alpha>0\\}$ has ${\\rm cr}(D)$ elements."),
    ("Assume cr(D) < dim S; choose minimal P", "contradiction_setup", r"Suppose for contradiction that ${\rm cr}(D)<\dim\mathcal S$.",
     r"of minimum degree in $u$.", "Fewer equations than unknowns: a nonzero $P\\in\\mathcal S$ vanishes on $\\mathcal X$; take minimal $u$-degree."),
    ("P vanishes on all crossing pairs", "bound_estimate", r"The terms with $a_\alpha>0$",
     r"for every $\alpha\in\mathcal{X}_{\pm}$.", "The remaining terms are $\\le0$ and sum to $0$, so $P_\\alpha=0$ on all of $\\mathcal X_\\pm$."),
    ("Split F_r = UV", "introduce_variable", r"We fix a vertex $v_r$", r"is $n-1=2s$.",
     "Fix $v_r$ and factor $F_r=\\prod_{j\\ne r}(x-t_j)$ as $UV$ with degrees $s$."),
    ("Recall w_r", "setup", r"Recall that $w_r = 1/F'(t_r)", r"= 1/F_r(t_r)$.", "Note $w_r=1/F_r(t_r)$."),
    ("Apply Lemma 6 to H-bar", "apply_lemma", r"For any $Q\in\mathcal P_{s-1,s-1}$, we define",
     r"\end{equation}", "Lemma 6 for $\\bar H=P(v-y)(v-x)(y-u)U(u)V(x)Q(v,y)$."),
    ("Only pairs sharing v_r survive", "other", r"The terms with $i=j$ or $k=l$ vanish",
     r"so only $u=x=t_r$ remains.", "Disjoint pairs vanish; the factors leave only pairs of edges sharing $v_r$."),
    ("Substitute u=x=t_r", "substitute", "So after substituting", r"Q(t_j,t_l)=0. \]",
     "Write the surviving sum at $u=x=t_r$."),
    ("Rewrite as the pairing M", "algebraic_manipulation", r"Since adjacent edges do not cross in $D$",
     r"P(t_r,t_j,t_r,t_l)Q(t_j,t_l)=0. \]", "With $J_D=\\frac12T$ and $(t_j-t_r)w_j=1/F_r'(t_j)$ the sum takes the form of $M$."),
    ("Apply Lemma 4 at each vertex", "apply_lemma", "The left-hand side is the expression from Lemma",
     r"for every $r$.", "Lemma 4 on the $2s$ nodes ordered by the rotation at $v_r$ gives $P(t_r,v,t_r,y)\\equiv0$."),
    ("u - x divides P", "other", r"The polynomial $P(u,v,u,y)$ has degree",
     r"so $u-x$ divides $P$.", "Vanishing at $n$ labels with low degree gives $P(u,v,u,y)\\equiv0$."),
    ("C divides P", "other", "The two within-pair symmetries", r"divides $P$.",
     "By symmetry all four factors, hence $C$, divide $P$."),
    ("P/C contradicts minimality", "other", r"Since $C$ has the same two symmetries",
     r"contradicting the choice of $P$.", "$P/C\\in\\mathcal S$ still vanishes on $\\mathcal X$ with smaller $u$-degree."),
    ("Conclude cr(D) >= Z(2s+1)", "conclude", "This contradiction gives", None, "Hence ${\\rm cr}(D)\\ge\\binom s2^2=Z(2s+1)$."),
])
for a, b in [(1, 2), (3, 9), (4, 9), (8, 9), (9, 10), (7, 10), (10, 11), (11, 12), (12, 13), (10, 13),
             (13, 17), (14, 16), (16, 17), (17, 18), (15, 19), (18, 19), (19, 20), (20, 21), (21, 22),
             (22, 23), (12, 23), (5, 6), (6, 24), (23, 24)]:
    edge(p7[a], p7[b], conf=0.8)
node(id="EP4", type="equation", name="Lemma 6 applied to P^2 Delta", statement=fact("F17"), confidence=1.0)
node(id="EP5", type="equation", name="Lemma 6 applied to H-bar", statement=fact("F18"), confidence=1.0)
node(id="RP3", type="remark", name="Comparison with the original OpenAI proof",
     statement=sp(r"Our proof simplifies several steps", r"orthogonal complements."),
     confidence=0.85,
     statement_short="The exposition proves the cycle identity by planarization, uses a weaker Lemma 4 with $F_r=UV$, and replaces a nondegenerate-form argument by a sign argument on $P^2\\Delta$.",
     tags=["exposition"])

# ---- 3.4 Other crossing number variants ----
node(id="ClP6", type="claim", name="ocr_+(K_n) = pcr_+(K_n) = Z(n)",
     statement=sp(r"The proof of Theorem~\ref{thm-HararyHill} also establishes", r"=Z(n)$."),
     confidence=0.85, main=True, also_stated_at=[sec2_copy],
     assumptions=[], conclusions=[r"${\rm ocr}_+(K_n)={\rm pcr}_+(K_n)=Z(n)$"],
     tags=["crossing_number_variants", "complete_graph"])
node(id="PP8", type="proof", name="Proof for ocr_+ and pcr_+",
     statement=sp(r"Indeed, let $D$ be an arbitrary semisimple", r"both variants attain the claimed value."),
     confidence=0.75, proof_strategy=["geometric", "direct"],
     statement_short="In a semisimple drawing, crossings of independent edges alternate in sign, so $I_D\\ne0$ iff they cross oddly; rerun the main proof and use ${\\rm ocr}_+\\le{\\rm pcr}_+\\le{\\rm cr}$.",
     tags=["crossing_number_variants"])
p8 = steps("PP8", [
    ("Two independent edges and a triangle", "introduce_variable", r"Indeed, let $D$ be an arbitrary semisimple",
     r"crossings with~$e$.", "The triangle $abc$ is a simple closed curve met by $f$ only at $c$ and at crossings with $e$."),
    ("Signs alternate", "other", r"As $f$ is traversed", r"if $c_D(e,f)$ is odd.",
     "Crossings alternate in and out, so $I_D(e,f)\\in\\{-1,0,1\\}$, nonzero iff $c_D(e,f)$ is odd."),
    ("Rerun the main proof for odd n", "setup", "We can therefore repeat the proof", r"for odd $n$.",
     "Redefine $\\mathcal X_\\pm$ by $I_D\\ne0$; the identities still hold, giving ${\\rm ocr}_+(K_n)\\ge Z(n)$ for odd $n$."),
    ("Even n", "other", r"For even $n$, the same double-counting", r"$n-4$ vertex deletions.",
     "Double counting over vertex deletions handles even $n$."),
    ("Sandwich", "conclude", r"Since \[ {\rm ocr}_+(K_n)\le", None, "${\\rm ocr}_+\\le{\\rm pcr}_+\\le{\\rm cr}=Z(n)$ gives equality."),
])
for a, b in [(0, 1), (1, 2), (2, 3), (2, 4), (3, 4)]:
    edge(p8[a], p8[b], conf=0.8)

# ============================ 4 Immediate applications ============================
node(id="CP1", type="corollary", name="Crossing number of K_{2k} minus a perfect matching",
     statement=fact("F19"), confidence=1.0, main=True,
     assumptions=[r"For every integer $k\geq2$ and every perfect matching $M$ of $K_{2k}$"],
     conclusions=[disp(fact("F19"))], tags=["crossing_number", "complete_graph"])
node(id="PP9", type="proof", name="Proof of Corollary 7", statement=fact("F20"), confidence=1.0,
     proof_strategy=["construction", "direct"],
     statement_short="Reroute each matching edge through a deleted vertex $v$, adding at most $\\binom{k-1}2$ crossings, to get a drawing of $K_{2k-1}$; apply Theorem 1.",
     tags=["crossing_number"])
p9 = steps("PP9", [
    ("Upper bound by construction", "setup", "The upper bound is given by the construction",
     r"\cite[Section~3]{Felsner2026}.", "Upper bound from Felsner's construction."),
    ("Reroute matching edges through v", "introduce_variable", r"For the lower bound, let $D$",
     r"and then delete $v$.", "Join each $xy\\in M$ along $xvy$ and delete $v$."),
    ("No new crossings outside the disk", "bound_estimate", "Outside a small disk",
     r"does not increase there.", "Outside a disk at $v$ no crossings are added."),
    ("At most binom(k-1,2) new crossings", "bound_estimate", "Inside the disk",
     r"at most $\binom{k-1}{2}$ crossings.", "The $k-1$ chords in the disk add at most $\\binom{k-1}2$ crossings."),
    ("Apply Theorem 1 to K_{2k-1}", "conclude", r"The resulting drawing $D'$", None,
     "$D'$ draws $K_{2k-1}$, so ${\\rm cr}(D)\\ge Z(2k-1)-\\binom{k-1}2=6\\binom k4$."),
])
edge(p9[1], p9[2], conf=0.8); edge(p9[1], p9[3], conf=0.8); edge(p9[2], p9[4], conf=0.8); edge(p9[3], p9[4], conf=0.8)
node(id="CP2", type="corollary", name="Crossing number of K_{2k} minus an edge",
     statement=fact("F21"), confidence=1.0, main=True,
     assumptions=[r"For every integer $k\geq2$ and every edge $e$ of $K_{2k}$"],
     conclusions=[disp(fact("F21"))], tags=["crossing_number", "complete_graph"])
node(id="PP10", type="proof", name="Proof of Corollary 8", statement=fact("F22"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Combine the Ouyang--Wang--Huang lower bound $\\frac{2k+2}{2k-2}{\\rm cr}(K_{2k-1})$ with Theorem 1; their Lemma 2.3 gives the upper bound.",
     tags=["crossing_number"])
p10 = steps("PP10", [
    ("Recall the Ouyang--Wang--Huang bound", "setup", "Ouyang, Wang, and Huang",
     r"for every integer $k \geq 2$.", "Cite ${\\rm cr}(K_{2k}-e)\\ge\\frac{2k+2}{2k-2}{\\rm cr}(K_{2k-1})$."),
    ("Insert Theorem 1", "apply_lemma", "Together with Theorem", r"=\frac{(k^2-1)(k-2)^2}{4}. \]",
     "With ${\\rm cr}(K_{2k-1})=Z(2k-1)$ the bound becomes $(k^2-1)(k-2)^2/4$."),
    ("Matching upper bound", "conclude", "The matching upper bound", None, "Upper bound from the cited lemma."),
])
edge(p10[0], p10[1], conf=0.85, basis="named")
node(id="DP37", type="definition", name="Path P_t",
     statement=sp(r"Let $P_t$ denote the path", r"on $t$ vertices."),
     confidence=0.9, origin="external", origin_citation=STD, definiendum="$P_t$", tags=["graph_families"])
node(id="DP38", type="definition", name="Cartesian product of graphs",
     statement=sp(r"The \emph{Cartesian product}", r"and $uu'\in E(G)$."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="Cartesian product $G \\square H$",
     tags=["graph_products"])
node(id="CP3", type="corollary", name="Crossing number of K_{2k} x P_t",
     statement=fact("F23"), confidence=1.0, main=True,
     assumptions=[r"For all integers $k\geq2$ and $t\geq2$"],
     conclusions=[disp(fact("F23"))], tags=["crossing_number", "graph_products"])
node(id="PP11", type="proof", name="Proof of Corollary 9", statement=fact("F24"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Use the Ouyang--Wang--Huang decomposition ${\\rm cr}(K_{2k}\\square P_t)=(t-2){\\rm cr}(K_{2k+2}-e)+2{\\rm cr}(K_{2k+1})$ with Corollary 8 and Theorem 1.",
     tags=["crossing_number"])
p11 = steps("PP11", [
    ("Translate path notation", "setup", r"In~\cite{OuyangWangHuang2014}, $P_n$ denotes",
     r"with $n=t-1$.", "Their $P_n$ has $n+1$ vertices; use $n=t-1$."),
    ("Cited decomposition", "setup", "The decomposition proved by", r"any edge of $K_{2k+2}$.",
     "Cite ${\\rm cr}(K_{2k}\\square P_t)=(t-2){\\rm cr}(K_{2k+2}-e)+2{\\rm cr}(K_{2k+1})$."),
    ("Evaluate", "conclude", "By Corollary", None, "Insert Corollary 8 and Theorem 1 and simplify."),
])
edge(p11[0], p11[1], conf=0.75); edge(p11[1], p11[2], conf=0.85)
node(id="CP4", type="corollary", name="Crossing number of K_m x C_n for even n",
     statement=fact("F25"), confidence=1.0, main=True,
     assumptions=[r"For all integers $m\geq5$ and all even integers $n\geq4$"],
     conclusions=[disp(fact("F25"))], tags=["crossing_number", "graph_products"])
node(id="PP12", type="proof", name="Proof of Corollary 10", statement=fact("F26"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="The Zheng--Lin--Yang--Deng bounds $n\\,{\\rm cr}(K_{m+2})\\le{\\rm cr}(K_m\\square C_n)\\le nZ(m+2)$ meet by Theorem 1.",
     tags=["crossing_number"])
node(id="DP39", type="definition", name="Sierpinski graph S(n,k)",
     statement=sp(r"For integers $n\geq1$ and $k\geq2$, the \emph{Sierpi\'nski graph}", r"for $i>h$."),
     confidence=0.9, origin="external", origin_citation="Klavžar & Mohar 2005",
     definiendum="Sierpi\\'nski graph $S(n,k)$",
     statement_short="$S(n,k)$ on $[k]^n$: $u\\sim v$ if they agree before some $h$, differ at $h$, and after $h$ have $u_i=v_h$, $v_i=u_h$.",
     tags=["graph_families", "sierpinski"])
node(id="DP40", type="definition", name="Extreme vertices",
     statement=sp(r"The $k$ vertices $(i,\dots,i)$", r"\emph{extreme vertices}."),
     confidence=0.9, origin="external", origin_citation="Klavžar & Mohar 2005",
     definiendum="extreme vertices", tags=["sierpinski"])
node(id="DP41", type="definition", name="Graph S^+(n,k)",
     statement=sp(r"The graph $S^+(n,k)$ is obtained", r"extreme vertices."),
     confidence=0.9, origin="external", origin_citation="Klavžar & Mohar 2005",
     definiendum="$S^+(n,k)$", tags=["sierpinski"])
node(id="DP42", type="definition", name="Graph S^{++}(n,k)",
     statement=sp(r"For $n=1$, we set $S^{++}(1,k)=K_{k+1}$.", r"sets of extreme vertices."),
     confidence=0.85, origin="external", origin_citation="Klavžar & Mohar 2005",
     definiendum="$S^{++}(n,k)$",
     statement_short="$S^{++}(1,k)=K_{k+1}$; for $n\\ge2$, join $S(n,k)$ and $S(n-1,k)$ by a perfect matching of their extreme vertices.",
     tags=["sierpinski"])
node(id="ClP7", type="claim", name="Extended Sierpinski graphs are k-regular",
     statement=sp(r"Note that the graphs $S^{+}(n,k)$", r"are $k$-regular."),
     confidence=0.7, rigor="semi_formal",
     conclusions=[r"the graphs $S^{+}(n,k)$ and $S^{++}(n,k)$ are $k$-regular"], tags=["sierpinski"])
node(id="CP5", type="corollary", name="Crossing numbers of extended Sierpinski graphs",
     statement=fact("F27"), confidence=1.0, main=True,
     assumptions=[r"For all integers $k\geq2$ and $n\geq1$"],
     conclusions=[sub(fact("F27"), r"\[ {\rm cr}(S^+(n,k))", r"Z(k+1) \]"),
                  sub(fact("F27"), r"\[ {\rm cr}(S^{++}(n,k))", None)],
     statement_short="${\\rm cr}(S^+(n,k))=\\frac{k^n-1}{k-1}Z(k+1)$ and ${\\rm cr}(S^{++}(n,k))=\\frac{(k+1)k^{n-1}-2}{k-1}Z(k+1)$.",
     tags=["crossing_number", "sierpinski"])
node(id="PP13", type="proof", name="Proof of Corollary 11", statement=fact("F28"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Klavžar--Mohar express both crossing numbers through ${\\rm cr}(K_{k+1})$; substitute Theorem 1.",
     tags=["crossing_number"])

# ============================ edges ============================
T = "term"
def terms(src, targets, conf=0.8):
    for t in targets:
        edge(src, t, conf=conf, basis=T)

terms("DP1", ["DP2", "DP3", "DP4", "DP5", "DP14", "DP15", "TP1"])
terms("DP2", ["DP3", "DP24"])
terms("DP3", ["DP4", "PP7", "PP9", "PP1"])
terms("DP4", ["CnjP1", "TP10", "CP1", "CP2", "CP3", "CP4", "CP5", "TP4", "TP7", "TP8", "TP9",
              "PP8", "PP10", "PP11", "PP12", "PP13"])
edge("CnjP1", "TP10", "resolves", 0.95, "named")
for t in ["TP2", "TP3", "TP4", "TP5", "TP6", "TP7"]:
    edge("CnjP1", t, "specializes", 0.8, "named")
terms("CnjP1", ["TP1", "TP8", "TP9", "CP2", "CP4", "CP5", "ClP6", "PP1", "PP7", "PP8", "PP9",
                "PP10", "PP12", "PP13"], conf=0.75)
edge("TP8", "TP9", conf=0.85, basis="named", mention=True)
terms("DP5", ["DP7", "DP8", "RP1", "PP8"])
terms("DP6", ["RP1", "PP8"])
terms("DP7", ["RP1", "ClP6", "PP8"])
terms("DP8", ["RP1", "ClP6", "PP8"])
terms("DP9", ["LP2", "LP3", "PP3", "PP4", "PP7"])
terms("DP10", ["DP11", "DP12", "DP13", "PP4"])
edge("DP10", "LP3", conf=0.7, basis=T)
terms("DP11", ["DP12", "PP4"])
terms("DP12", ["DP13", "PP4"])
terms("DP13", ["LP3", "PP4"])
terms("DP14", ["TP11", "DP27", "PP7", "PP9"])
edge("DP14", "PP8", conf=0.7, basis=T)
terms("DP15", ["ClP1", "DP16", "LP4", "LP5", "PP7", "PP9"])
edge("TP11", "PP7", conf=0.9, basis="named")
edge("TP11", "ClP1", conf=0.7)
edge("TP11", "PP9", conf=0.65)
edge("ClP1", "PP7", conf=0.8)
edge("ClP1", "PP9", conf=0.65)
terms("DP16", ["DP17", "DP24", "DP26", "DP28", "DP31"], conf=0.75)
terms("DP17", ["DP18", "DP22", "DP32", "LP4", "ExP1", "PP5", "PP7"])
terms("DP18", ["DP22", "DP23", "DP32", "PP6"])
edge("DP18", "ExP1", "illustrates", 0.8, T)
terms("DP19", ["DP20", "DP22", "ExP1", "LP5", "PP6", "PP7"])
edge("DP20", "PP7", conf=0.85, basis=T)
terms("DP21", ["DP22", "ExP1", "PP6"])
terms("DP22", ["DP23", "ExP1", "PP5", "PP6"])
terms("DP23", ["LP4", "PP5", "PP6"])
edge("DP23", "ExP1", "illustrates", 0.9, T)
terms("DP24", ["DP25", "DP26", "PP5"])
terms("DP25", ["ClP2", "DP26", "PP5", "PP8"])
terms("DP26", ["DP27", "DP31", "DP33", "PP5", "PP8"])
edge("DP27", "DP31", conf=0.75, basis=T)
terms("DP28", ["DP29", "PP5", "PP7"])
terms("DP29", ["DP30", "DP31", "PP5", "PP7", "RP2"])
terms("DP30", ["ClP4"])
terms("DP31", ["ClP3", "ClP4", "RP2", "DP32", "LP4", "LP5", "PP5", "PP7", "PP8"])
edge("ClP2", "ClP3", conf=0.7)
edge("ClP3", "PP7", conf=0.75)
edge("ClP4", "PP7", conf=0.8)
terms("DP32", ["LP4", "LP5", "PP5", "PP6", "PP7"])
terms("DP33", ["PP5"])
terms("DP34", ["DP35", "LP5"])
terms("DP35", ["ClP5", "LP5", "PP6", "PP7"])
edge("LP1", "ClP5", conf=0.8)
edge("ClP5", "PP6", conf=0.75)
terms("DP36", ["LP5", "PP7", "DP39"], conf=0.75)
edge("LP4", "PP1", conf=0.75, basis="named")
edge("LP1", "PP1", conf=0.65)
edge("PP1", "TP10", "proves", 0.85, "named", alternative=True)
edge("PP7", "PP8", conf=0.85, basis="named")
edge("PP8", "ClP6", "proves", 0.75, "inferred")
edge("LP3", "RP3", conf=0.95, basis=None, mention=True)
edge("LP4", "RP3", conf=0.95, basis=None, mention=True)
edge("PP7", "RP3", conf=0.8, basis="named", mention=True)
edge("TP1", "PP7", conf=0.65)
edge("AssumP2", "DP3", conf=0.6)
terms("DP37", ["CP3", "PP11"])
terms("DP1", ["TP2", "TP3", "TP4", "TP5", "TP6", "DP7", "DP8", "RP1", "PP1", "TP11", "DP16", "LP4",
              "PP5", "LP5", "PP7", "PP8", "PP9"], conf=0.75)
terms("DP2", ["DP6", "DP7", "DP8", "DP14", "DP15", "TP1", "TP11", "ClP1", "DP26", "RP2", "PP1",
              "PP5", "PP7", "PP8", "PP9"], conf=0.75)
terms("DP18", ["PP5"])
edge("DP23", "RP3", conf=0.7, basis=T)
terms("DP34", ["PP7"])
terms("DP38", ["CP3", "CP4"])
terms("DP39", ["DP40", "DP41", "DP42"])
terms("DP40", ["DP41", "DP42"])
terms("DP41", ["CP5", "ClP7"])
terms("DP42", ["CP5", "ClP7"])

graph = {
    "metadata": {
        "title": "Proof of the Harary--Hill conjecture: an exposition",
        "arxiv_id": "2610.34444", "authors": ["Martin Balko"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof", "expository"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP1"],
             "note": "The proof-sketch rule asks for rigor semi_formal on a sketch, while the rigor rule forbids rigor on proof nodes; the overview PP1 carries no rigor field and its proves edge is alternative."},
            {"category": "not_extracted", "nodes": ["PP10", "PP11", "PP12", "PP13"],
             "note": "The cited reductions (Ouyang-Wang-Huang Thm 3.2 and Cor 5.1, Zheng-Lin-Yang-Deng Thms 2.2/3.1, Klavzar-Mohar Thm 4.1) are stated only inside the corollary proofs as applied steps, so they are proof steps, not external theorem nodes."},
            {"category": "type_uncertain", "nodes": ["TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7"],
             "note": "Introduction sentences reporting prior results (Hill's drawings, special drawing classes, n<=14) are kept as external theorems; the drawing classes they define are left inside them since nothing later uses them."},
            {"category": "boundary_uncertain", "nodes": ["CnjP1"],
             "note": "The definition of Z(n) is a 'where' clause of the conjecture's sentence, so it stays in CnjP1; later uses of Z(n) get term edges from CnjP1."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
print("ERRORS", report["errors"])
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings", "errors")})
