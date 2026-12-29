"""Build the SARANGA v7 extraction of Balogh, Layman, Lidicky, Pfender et al. 2026
(arXiv 2610.25204), "Crossing numbers of complete bipartite graphs".

Spans were chosen by reading the prepared source; this script only slices them out
of the prepared source of latex_facts.py, assembles the graph and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/balogh_bipartite_crossing_2026"
TEX = f"{CASE}/arxiv_src/paper.tex"
OUT = f"{CASE}/balogh_bipartite_crossing_2026.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_balogh_bipartite_crossing_2026")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}


def clean(s):
    s = re.sub(r"\\label\{[^}]*\}", " ", s)
    return re.sub(r"\s+", " ", s).strip()


WS = clean(SRC)


def span(start, end, after=None):
    """Verbatim (whitespace-collapsed) span from `start` through the end of `end`;
    `after` is a text that precedes the span, to skip earlier copies."""
    start, end = clean(start), clean(end)
    base = WS.index(clean(after)) if after else 0
    i = WS.index(start, base)
    j = WS.index(end, i) + len(end)
    return WS[i:j]


def fact(fid):
    f = F[fid]
    return clean(SRC[f["start"]:f["end"]])


def sub(text, start, end):
    """Sub-span of a node statement (for steps, assumptions, conclusions)."""
    start, end = clean(start), clean(end)
    i = text.index(start)
    j = text.index(end, i) + len(end)
    return text[i:j]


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


STD = "standard (uncited)"
RAZ = "Razborov 2007"

# ====================================================================== Abstract
node(id="ClP1", type="claim", name="Asymptotic Zarankiewicz implies asymptotic Hill",
     statement="By an averaging argument, the asymptotic Zarankiewicz conjecture implies the asymptotic Hill conjecture.",
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["the asymptotic Zarankiewicz conjecture"],
     conclusions=["the asymptotic Hill conjecture"],
     tags=["crossing_number", "averaging"])

# ====================================================================== 1 Introduction
node(id="DP1", type="definition", name="Crossing number",
     statement=span("We recall that the {\\em crossing number}", "in a drawing of $G$ in the plane."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum="crossing number $\\ucr{G}$", genus="the minimum number",
     differentia=["of pairwise crossings of edges in a drawing of $G$ in the plane"],
     also_stated_at=["We denote the crossing number of a graph $G$ by $\\ucr{G}$."],
     tags=["crossing_number", "graph_drawing"])
node(id="DP2", type="definition", name="Zarankiewicz number Z(m,n)",
     statement=span("In any case, Zarankiewicz did exhibit", "see Figure~\\ref{fig:K66} for an example."),
     confidence=0.85, origin="external", origin_citation="Zarankiewicz 1954",
     definiendum="$Z(m,n)$",
     statement_short="$Z(m,n)=\\lfloor m/2\\rfloor\\lfloor (m-1)/2\\rfloor\\lfloor n/2\\rfloor\\lfloor (n-1)/2\\rfloor$, the number of crossings of Zarankiewicz's drawing of $K_{m,n}$.",
     tags=["crossing_number", "complete_bipartite_graph", "construction"])
node(id="CnjP1", type="conjecture", name="Zarankiewicz's Conjecture",
     statement=span("To this day, no drawing of $K_{m,n}$", "{\\em Zarankiewicz's Conjecture}."),
     confidence=0.9, origin="external", origin_citation="Zarankiewicz 1954",
     assumptions=[], conclusions=["cr$(K_{m,n})=Z(m,n)$"],
     tags=["crossing_number", "complete_bipartite_graph"])
node(id="TP1", type="theorem", name="Zarankiewicz's conjecture for min{m,n} <= 6",
     statement=span("Before the recent OpenAI announcement on Oct 6, 2026", "in a few additional small cases~\\cite{Woodall93}."),
     confidence=0.85, origin="external", origin_citation="Kleitman 1970; Woodall 1993",
     assumptions=["$\\min\\{m,n\\}\\le 6$"], conclusions=["this conjecture had been settled"],
     tags=["crossing_number", "small_cases"])
node(id="ClP3", type="claim", name="Antipodal geodesic drawings have Z(2m,2n) crossings",
     statement=span("For example, every geodesic drawing of $K_{2m,2n}$", "has exactly $Z(2m,2n)$ crossings."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["geodesic drawing of $K_{2m,2n}$ on the sphere such that for each vertex there is another vertex in the same class drawn in its antipodal location"],
     conclusions=["has exactly $Z(2m,2n)$ crossings"],
     tags=["crossing_number", "construction", "sphere"])
node(id="CnjP2", type="conjecture", name="Asymptotic Zarankiewicz Conjecture",
     statement=span("The asymptotic version of Zarankiewicz's Conjecture reads", "+ o(m^2 n^2)$."),
     confidence=0.85, origin="external", origin_citation="Zarankiewicz 1954 (asymptotic form)",
     assumptions=[], conclusions=["$\\ucr{K_{m,n}}=m^2n^2/16\\, + o(m^2 n^2)$"],
     tags=["crossing_number", "asymptotic"])
node(id="CnjP3", type="conjecture", name="Asymptotic Zarankiewicz Conjecture (diagonal case)",
     statement=fact("F1"), confidence=1.0, origin="external",
     origin_citation="Zarankiewicz 1954 (asymptotic diagonal form)",
     assumptions=[], conclusions=["$ \\ucr{K_{n,n}}=n^4/16\\, + o(n^4)$"],
     tags=["crossing_number", "asymptotic", "complete_bipartite_graph"])
node(id="DP3", type="definition", name="Asymptotic ratio L",
     statement=span("To compare the asymptotic results, we let", "by saying that $L=1$."),
     confidence=0.9, definiendum="$L$",
     statement_short="$L=\\lim_{n\\to\\infty}\\ucr{K_{n,n}}/Z(n,n)$; Conjecture 1 says $L=1$.",
     tags=["crossing_number", "asymptotic"])
node(id="TP2", type="theorem", name="Kleitman's theorem cr(K_{5,n}) = Z(5,n)",
     statement=span("Kleitman~\\cite{Kleitman70} showed that", "$L \\geq 0.8$."),
     confidence=0.85, origin="external", origin_citation="Kleitman 1970",
     assumptions=[], conclusions=["$\\ucr{K_{5,n}} = Z(5, n)$", "$L \\geq 0.8$"],
     tags=["crossing_number", "lower_bound"])
node(id="TP3", type="theorem", name="De Klerk et al. SDP bound L > 0.83",
     statement=span("De~Klerk, Maharry, Pasechnik, Richter, and Salazar", "implying $L > 0.83$."),
     confidence=0.85, origin="external", origin_citation="de Klerk, Maharry, Pasechnik, Richter, Salazar 2006",
     assumptions=[], conclusions=["$L > 0.83$"],
     tags=["crossing_number", "lower_bound", "semidefinite_programming"])
node(id="TP4", type="theorem", name="De Klerk-Pasechnik-Schrijver bound L > 0.859",
     statement=span("A further improvement to $L > 0.859$", "lower bound on $\\ucr{K_{9,n}}$."),
     confidence=0.85, origin="external", origin_citation="de Klerk, Pasechnik, Schrijver 2007",
     assumptions=[], conclusions=["$L > 0.859$"],
     tags=["crossing_number", "lower_bound", "semidefinite_programming"])
node(id="TP5", type="theorem", name="Zarankiewicz's conjecture for fixed m is a finite problem",
     statement=span("For a fixed $m \\geq 3$, deciding whether", "see~\\cite{deKlerk06}."),
     confidence=0.85, origin="external", origin_citation="de Klerk et al. 2006",
     assumptions=["a fixed $m \\geq 3$"],
     conclusions=["deciding whether or not Zarankiewicz’s conjecture holds for $K_{m,n}$ is a finite problem for every $n \\geq m$"],
     tags=["crossing_number", "decidability"])
node(id="TP6", type="theorem", name="Brosch-Polak bound L >= 0.8878",
     statement=span("Brosch and Polak~\\cite{Brosch2022} used SDP", "giving $L \\geq 0.8878$."),
     confidence=0.85, origin="external", origin_citation="Brosch and Polak 2022",
     assumptions=[], conclusions=["$L \\geq 0.8878$"],
     tags=["crossing_number", "lower_bound", "semidefinite_programming"])
node(id="TP7", type="theorem", name="Brosch-Pikhurko bound L >= 0.935",
     statement=fact("F2"), confidence=1.0, origin="external", origin_citation="Brosch and Pikhurko 2026",
     assumptions=[], conclusions=["$L \\geq 0.935$", "$\\ucr{K_{n,n}} > 0.935 n^4/16+o(n^4)$"],
     tags=["crossing_number", "lower_bound"])
node(id="TP8", type="theorem", name="Norin-Zwols bound L > 0.905",
     statement=fact("F3"), confidence=1.0, origin="external", origin_citation="Norin and Zwols 2014 (announced)",
     assumptions=[], conclusions=["$L > 0.905$", "$\\ucr{K_{n,n}} > 0.905 n^4/16+o(n^4)$"],
     tags=["crossing_number", "lower_bound", "flag_algebras"])
node(id="TP9", type="theorem", name="Lower bound L > 0.96936 for cr(K_{n,n})",
     statement=fact("F4"), confidence=1.0, main=True,
     assumptions=[], conclusions=["$L > 0.96936$", "$\\ucr{K_{n,n}} > 0.96936 n^4/16+o(n^4)$"],
     also_stated_at=["Using flag algebras, we show that $\\ucr{K_{n,n}} \\geq 0.96936 \\cdot Z(n,n) + o(n^4)$."],
     tags=["crossing_number", "lower_bound", "flag_algebras"])
node(id="TP10", type="theorem", name="Conference-version bound 0.9118 Z(n,n)",
     statement=span("In a conference proceedings version of this paper", "0.9118 \\cdot Z(n,n) + o(n^4)$."),
     confidence=0.85, origin="external", origin_citation="Balogh et al. 2023 (LAGOS 2023)",
     assumptions=[], conclusions=["$\\ucr{K_{n,n}} > 0.9118 \\cdot Z(n,n) + o(n^4)$"],
     tags=["crossing_number", "lower_bound", "flag_algebras"])
node(id="DP4", type="definition", name="Rectilinear drawing and rectilinear crossing number",
     statement=span("We recall that in a {\\em rectilinear drawing}", "in a rectilinear drawing of $G$."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum=["rectilinear drawing", "rectilinear crossing number $\\rcr{G}$"],
     tags=["crossing_number", "rectilinear_drawing"])
node(id="ClP4", type="claim", name="Zarankiewicz's drawings are rectilinear",
     statement="Note that Zarankiewicz's original drawings of $K_{m,n}$ are actually rectilinear.",
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["Zarankiewicz's original drawings of $K_{m,n}$ are actually rectilinear"],
     tags=["rectilinear_drawing", "construction"])
node(id="TP11", type="theorem", name="Rectilinear bound 0.987 n^4/16",
     statement=fact("F5"), confidence=1.0, main=True,
     assumptions=[], conclusions=["$\\overline{cr}(K_{n,n}) > 0.987 n^4/16+o(n^4)$"],
     also_stated_at=[span("We also show that the rectilinear crossing number", "0.987\\cdot Z(n,n) + o(n^4)$.")],
     tags=["rectilinear_crossing_number", "lower_bound", "flag_algebras"])
node(id="DP5", type="definition", name="Forbidden drawing F of K_{3,4}",
     statement=span("In our case, let $F$ be a drawing of $K_{3,4}$", "see Figure~\\ref{fig:K34}."),
     confidence=0.9, definiendum="$F$", genus="a drawing of $K_{3,4}$",
     differentia=["with two crossings sharing exactly one vertex"],
     tags=["forbidden_subdrawing", "turan_type"])
node(id="ExP1", type="example", name="Example of the configuration F",
     statement=span("For example, for a vertex set $\\{u_1,u_2,u_3,v_1,v_2,v_3,v_4\\}$", "$(u_1v_4, u_3v_3)$."),
     confidence=0.8, tags=["forbidden_subdrawing"])
node(id="ClP5", type="claim", name="F does not appear in Zarankiewicz's drawing",
     statement="Observe that $F$ does not appear in Zarankiewicz's drawing of $K_{n,n}$.",
     confidence=0.75, rigor="semi_formal",
     assumptions=[], conclusions=["$F$ does not appear in Zarankiewicz's drawing of $K_{n,n}$"],
     tags=["forbidden_subdrawing", "construction"])
node(id="TP12", type="theorem", name="Turan-type restricted bound n^4/16",
     statement=fact("F6"), confidence=1.0, main=True,
     assumptions=["$K^D_{n,n}$ is a drawing of $K_{n,n}$ where no $K_{3,4}$ induces exactly two crossings sharing one vertex"],
     conclusions=["$K^D_{n,n}$ has at least $n^4/16 + o(n^4)$ crossings"],
     also_stated_at=[span("Additionally, we prove the following for complete bipartite graphs:", "at least $Z(n,n)+o(n^4)$ crossings.")],
     statement_short="A drawing of $K_{n,n}$ with no $K_{3,4}$ subdrawing having exactly two crossings that share one vertex has at least $n^4/16+o(n^4)$ crossings.",
     tags=["crossing_number", "forbidden_subdrawing", "turan_type", "asymptotically_tight"])
node(id="CnjP4", type="conjecture", name="Hill's conjecture",
     statement=fact("F7"), confidence=1.0, origin="external", origin_citation="Hill; Harary and Hill 1963",
     assumptions=[], conclusions=[clean(SRC[F["F7"]["start"]:F["F7"]["end"]]).replace("[Hill's conjecture]", "").strip()],
     also_stated_at=[span("A closely related conjecture is Hill's conjecture", "for all $n \\geq 3$.")],
     statement_short="$\\ucr{K_n}=H(n)=\\frac14\\lfloor n/2\\rfloor\\lfloor (n-1)/2\\rfloor\\lfloor (n-2)/2\\rfloor\\lfloor (n-3)/2\\rfloor$.",
     tags=["crossing_number", "complete_graph"])
node(id="TP13", type="theorem", name="Balogh-Lidicky-Salazar bound 0.985 H(n)",
     statement=span("Balogh, Lidick\\'y and Salazar~\\cite{BaloghHill2019} used flag algebras on", "0.985 H(n) + o(n^4)$."),
     confidence=0.85, origin="external", origin_citation="Balogh, Lidicky, Salazar 2019",
     assumptions=[], conclusions=["$\\ucr{K_n} \\geq 0.985 H(n) + o(n^4)$"],
     tags=["crossing_number", "complete_graph", "flag_algebras"])
node(id="TP14", type="theorem", name="Hill bound 0.9899 H(n)",
     statement=fact("F8"), confidence=1.0, main=True,
     assumptions=[], conclusions=["$\\ucr{K_n} \\geq 0.9899 H(n) + o(n^4).$"],
     also_stated_at=[span("We improve  the lower bound on", "to $(0.9899+o(1)) H(n)$.")],
     tags=["crossing_number", "complete_graph", "flag_algebras", "lower_bound"])
# 1.1 Notes on AI
node(id="RP1", type="remark", name="Conjectures claimed by OpenAI",
     statement=span("Both Conjectures~\\ref{conj:Z} and \\ref{conj:h} were claimed", "complete-graphs-September-23-2026}."),
     confidence=0.75, tags=["attribution", "ai_mathematics"])
# 1.2 Notation
node(id="DP6", type="definition", name="Drawing notation G^D",
     statement="We distinguish a graph $G$ from its drawing by denoting a drawing of $G$ by $G^D$.",
     confidence=0.9, definiendum="$G^D$", tags=["notation", "graph_drawing"])
node(id="DP7", type="definition", name="Crossings of a drawing",
     statement="For a drawing $G^D$, $\\ucr{G^D}$ is the number of crossings in $G^D$.",
     confidence=0.9, definiendum="$\\ucr{G^D}$", tags=["notation", "crossing_number"])
node(id="DP8", type="definition", name="Induced subgraph and induced subdrawing",
     statement=span("For a set of vertices $X$, we denote the induced subgraph", "induced by $X$."),
     confidence=0.9, definiendum=["$G[X]$", "$G^D[X]$"], tags=["notation"])

# ====================================================================== 2.1 General bipartite setup
node(id="DP9", type="definition", name="Good drawing",
     statement=span("We call a drawing of a graph \\emph{good} if", "no three edges cross at a single point."),
     confidence=0.85, origin="external", origin_citation=STD,
     definiendum="good drawing", genus="a drawing of a graph",
     differentia=["adjacent edges intersect only at their common endvertex",
                  "any two edges have at most one intersection",
                  "intersections of two nonadjacent edges are crossings, not tangential",
                  "no three edges cross at a single point"],
     tags=["graph_drawing", "good_drawing"])
node(id="ClP6", type="claim", name="Crossing-minimal drawings can be chosen good",
     statement="Crossing-minimal drawings can be chosen to be good.",
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["Crossing-minimal drawings can be chosen to be good"],
     tags=["graph_drawing", "good_drawing"])
node(id="AssumP1", type="assumption", name="All drawings are good",
     statement=span("Since we investigate crossing-minimal drawings", "we assume that all drawings are good."),
     confidence=0.85, tags=["good_drawing"])
node(id="DP10", type="definition", name="Red and blue parts",
     statement=span("To streamline the exposition, we assume that complete bipartite graphs are vertex 2-colored", "the other part is blue."),
     confidence=0.8, definiendum=["red part", "blue part"], tags=["notation", "complete_bipartite_graph"])
node(id="DP11", type="definition", name="Drawing K^D_{r,b}",
     statement=span("Notation $K^{D}_{r,b}$ means a drawing of $K_{r,b}$", "has $b$ vertices."),
     confidence=0.9, definiendum="$K^{D}_{r,b}$", tags=["notation"])
node(id="DP12", type="definition", name="Red and blue vertex sets V_r, V_b",
     statement=span("We use $V_r(K^{D}_{r,b})$ and $V_b(K^{D}_{r,b})$", "red and blue vertices, respectively."),
     confidence=0.9, definiendum=["$V_r(K^{D}_{r,b})$", "$V_b(K^{D}_{r,b})$"], tags=["notation"])
node(id="AssumP2", type="assumption", name="Finitely many non-isomorphic drawings",
     statement=span("For now we require that there are only finitely many", "for each $r,b \\geq 0$."),
     confidence=0.85, tags=["isomorphism", "flag_algebras"])
node(id="DP13", type="definition", name="Induced density P(K1, K2)",
     statement=span("Let $K^{D}_{r_1,b_1}$ and $K^{D}_{r_2,b_2}$ be two drawings", "This is also a density of $K^{D}_{r_1,b_1}$ in $K^{D}_{r_2,b_2}$."),
     confidence=0.85, definiendum="$P(K^{D}_{r_1,b_1}, K^{D}_{r_2,b_2})$",
     statement_short="$P(K_1,K_2)$ is the probability that a uniformly random choice of $r_1$ red and $b_1$ blue vertices of $K_2$ induces a copy of $K_1$.",
     tags=["flag_algebras", "density"])
node(id="DP14", type="definition", name="Family F of all drawings",
     statement="Let $\\mathcal{F}$ denote the collection of all drawings of all complete bipartite graphs up to isomorphism.",
     confidence=0.9, definiendum="$\\mathcal{F}$", tags=["flag_algebras"])
node(id="DP15", type="definition", name="Drawings F_{r,b}",
     statement=span("Let $\\mathcal{F}_{r,b}$ denote those drawings in $\\mathcal{F}$", "of size $r$ and $b$, respectively."),
     confidence=0.9, definiendum="$\\mathcal{F}_{r,b}$", tags=["flag_algebras"])
node(id="DP16", type="definition", name="Formal linear combinations RF",
     statement=span("Let $\\mathbb{R}\\mathcal{F}$ denote the set", "with real coefficients."),
     confidence=0.9, definiendum="$\\mathbb{R}\\mathcal{F}$", tags=["flag_algebras"])
node(id="DP17", type="definition", name="Subspace K of chain relations",
     statement=span("Let $\\mathcal{K}$ be a linear subspace", "where $r' \\geq r$ and $b' \\geq b$."),
     confidence=0.9, origin="external", origin_citation=RAZ, definiendum="$\\mathcal{K}$",
     statement_short="$\\mathcal{K}$ is spanned by each drawing minus its expansion as a density-weighted sum of larger drawings.",
     tags=["flag_algebras"])
node(id="DP18", type="definition", name="Flag algebra A",
     statement="The algebra $\\mathcal{A}$ is the space $\\mathbb{R}\\mathcal{F}$ factorized by $\\mathcal{K}$.",
     confidence=0.9, origin="external", origin_citation=RAZ, definiendum="$\\mathcal{A}$",
     genus="the space $\\mathbb{R}\\mathcal{F}$", differentia=["factorized by $\\mathcal{K}$"],
     tags=["flag_algebras"])
node(id="DP19", type="definition", name="Product density P(K1, K2; K)",
     statement=span("Let $K^{D}_{r_1,b_1}, K^{D}_{r_2,b_2} \\in \\mathcal{F}$.", "$K^{D}[X_{r_2}\\cup X_{b_2}]$ is isomorphic to $K^{D}_{r_2,b_2}$."),
     confidence=0.85, origin="external", origin_citation=RAZ,
     definiendum="$P(K^{D}_{r_1,b_1}, K^{D}_{r_2,b_2}; K^{D})$",
     statement_short="Probability that a random split of $K^D$ into an $(r_1,b_1)$ part and its complement gives copies of $K_1$ and $K_2$.",
     tags=["flag_algebras", "density"])
node(id="DP20", type="definition", name="Product of drawings",
     statement=span("Define \\begin{align}", "\\end{align}", after="Let $X_{r_2} = V_r(K^{D})"),
     confidence=0.85, origin="external", origin_citation=RAZ,
     definiendum="$K^{D}_{r_1,b_1} \\cdot K^{D}_{r_2,b_2}$",
     statement_short="The product of two drawings is the $P(\\cdot,\\cdot;K^D)$-weighted sum of drawings on the combined vertex numbers.",
     tags=["flag_algebras"])
node(id="EP1", type="equation", name="Multiplication of drawings (1)",
     statement=fact("F9"), confidence=1.0, origin="external", origin_citation=RAZ,
     tags=["flag_algebras"])
node(id="TP15", type="theorem", name="Multiplication is well defined in A (Razborov Lemma 2.4)",
     statement=span("This multiplication has a unique linear extension", "\\cite[Lemma 2.4]{Razborov2007}."),
     confidence=0.9, origin="external", origin_citation="Razborov 2007, Lemma 2.4",
     assumptions=[], conclusions=["This multiplication has a unique linear extension to $\\mathbb{R}\\mathcal{F}$ which yields a well-defined multiplication in $\\mathcal{A}$"],
     tags=["flag_algebras"])
node(id="DP21", type="definition", name="Flags F^sigma",
     statement=span("For each $\\sigma$ in $\\mathcal{F}$, define all drawings", "by $\\mathcal{F}^\\sigma$."),
     confidence=0.85, origin="external", origin_citation=RAZ, definiendum="$\\mathcal{F}^\\sigma$",
     tags=["flag_algebras"])
node(id="DP22", type="definition", name="Algebra A^sigma",
     statement=span("It is possible to define an algebra $\\mathcal{A}^\\sigma$", "is built from $\\mathcal{F}$."),
     confidence=0.8, origin="external", origin_citation=RAZ, definiendum="$\\mathcal{A}^\\sigma$",
     tags=["flag_algebras"])
node(id="DP23", type="definition", name="Convergent sequence of drawings",
     statement=span("A sequence of drawings of graphs $(K^{D}_{n,n})_{n \\geq 1}$", "P(K^{D}, K^{D}_{n,n}). \\]"),
     confidence=0.85, origin="external", origin_citation=RAZ, definiendum="convergent",
     genus="sequence of drawings of graphs",
     differentia=["for every drawing $K^{D} \\in \\mathcal{F}$ the following limit exists"],
     tags=["flag_algebras", "limits"])
node(id="ClP7", type="claim", name="Every sequence has a convergent subsequence",
     statement=span("A compactness argument using Tychonoff", "has a convergent subsequence."),
     confidence=0.75, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["every infinite sequence has a convergent subsequence"],
     tags=["compactness", "flag_algebras"])
node(id="DP24", type="definition", name="Limit functional phi",
     statement=span("Let $\\phi(K^{D}) := \\lim_{n\\to\\infty}", "to $\\mathcal{A}$ by linearity."),
     confidence=0.85, origin="external", origin_citation=RAZ, definiendum="$\\phi$",
     tags=["flag_algebras", "limits"])
node(id="DP25", type="definition", name="Limit of a sequence",
     statement=span("The mapping $\\phi$ can be seen as the \\emph{limit of the sequence}", "$(K^{D}_{n,n})_{n \\geq 1}$."),
     confidence=0.8, origin="external", origin_citation=RAZ, definiendum="limit of the sequence",
     tags=["flag_algebras", "limits"])
node(id="ClP8", type="claim", name="Limit functional is a homomorphism",
     statement=span("The resulting mapping $\\phi: \\mathcal{A} \\to \\mathbb{R}$ is actually a homomorphism", "for every $K^{D} \\in \\mathcal{F}$."),
     confidence=0.75, origin="external", origin_citation=RAZ,
     assumptions=[], conclusions=["$\\phi: \\mathcal{A} \\to \\mathbb{R}$ is actually a homomorphism satisfying $\\phi(K^{D}) \\in [0,1]$ for every $K^{D} \\in \\mathcal{F}$"],
     tags=["flag_algebras"])
node(id="DP26", type="definition", name="Positive homomorphisms Hom^+(A, R)",
     statement=span("Let ${\\text{\\rm Hom}^+(\\mathcal{A},\\mathbb{R})}$ be the set", "for every $K^{D} \\in \\mathcal{F}$."),
     confidence=0.85, origin="external", origin_citation=RAZ,
     definiendum="${\\text{\\rm Hom}^+(\\mathcal{A},\\mathbb{R})}$", genus="unital algebra homomorphisms $\\psi$ from the algebra $\\mathcal{A}$ to $\\mathbb{R}$",
     differentia=["$\\psi(K^{D}) \\geq 0$ for every $K^{D} \\in \\mathcal{F}$"],
     tags=["flag_algebras"])
node(id="TP16", type="theorem", name="Positive homomorphisms are exactly limits (Razborov Theorem 3.3)",
     statement=span("This set of homomorphisms is exactly the set of all limits", "\\cite[Theorem 3.3]{Razborov2007}."),
     confidence=0.9, origin="external", origin_citation="Razborov 2007, Theorem 3.3",
     assumptions=[], conclusions=["This set of homomorphisms is exactly the set of all limits of convergent sequences in $\\mathcal{F}$"],
     tags=["flag_algebras", "limits"])
node(id="DP27", type="definition", name="Positive homomorphisms Hom^+(A^sigma, R)",
     statement=span("Similarly to ${\\text{\\rm Hom}^+(\\mathcal{A},\\mathbb{R})}$, it is possible", "fixed labeled subdrawing of $\\sigma$."),
     confidence=0.8, origin="external", origin_citation=RAZ,
     definiendum="$\\text{Hom}^+(\\mathcal{A}^\\sigma,\\mathbb{R})$", tags=["flag_algebras"])
node(id="TP17", type="theorem", name="Unlabeling operator preserves positivity",
     statement=span("Finally, there is a linear \\emph{unlabeling operator}", "for all $\\phi \\in \\text{Hom}^+(\\mathcal{A}, \\mathbb{R})$."),
     confidence=0.8, origin="external", origin_citation=RAZ,
     assumptions=["$A \\in \\mathcal{A}^\\sigma$ satisfies $\\psi(A) \\geq 0$ for all $\\psi \\in \\text{Hom}^+(\\mathcal{A}^\\sigma, \\mathbb{R})$"],
     conclusions=["$\\phi(\\left\\llbracket A \\right\\rrbracket_\\sigma)\\geq 0$ for all $\\phi \\in \\text{Hom}^+(\\mathcal{A}, \\mathbb{R})$"],
     statement_short="There is a linear unlabeling operator $\\llbracket\\cdot\\rrbracket_\\sigma:\\mathcal{A}^\\sigma\\to\\mathcal{A}$ mapping elements nonnegative on all limits to elements nonnegative on all limits.",
     tags=["flag_algebras"])
node(id="ProbP1", type="problem", name="Flag-algebra lower bound for the crossing density",
     statement=span("For fixed $r$ and $b$ we want to find a constant $C$", "\\end{align}"),
     confidence=0.8, statement_short="Find the largest constant $C$ with $\\phi(\\sum_{F\\in\\mathcal{F}_{r,b}}\\ucr{F}F)\\ge C$ for all $\\phi\\in\\text{Hom}^+$.",
     tags=["flag_algebras", "optimization", "lower_bound"])
node(id="EP2", type="equation", name="Target inequality (2)", statement=fact("F10"), confidence=1.0,
     tags=["flag_algebras"])
node(id="DP28", type="definition", name="Set of types T",
     statement="Denote by $T$ a set of types, some labeled drawings from $\\mathcal{F}$.",
     confidence=0.85, definiendum="$T$", tags=["flag_algebras"])
node(id="ClP9", type="claim", name="Sums of squares give nonnegative combinations",
     statement=span("We do the following for each $\\sigma \\in T$.", "depending on $F$, $M_\\sigma$ and $\\sigma$."),
     confidence=0.75, origin="external", origin_citation=RAZ,
     assumptions=["$\\phi \\in {\\text{\\rm Hom}^+(\\mathcal{A},\\mathbb{R})}$", "a positive semidefinite matrix $M_\\sigma \\in \\mathbb{R}^{n_\\sigma \\times n_\\sigma}$"],
     conclusions=[sub(fact("F11"), "0 \\leq", "\\right)")],
     statement_short="For each type $\\sigma$ and PSD $M_\\sigma$, unlabeling $(F^\\sigma)^TM_\\sigma F^\\sigma$ gives a combination of $\\mathcal{F}_{r,b}$ that every $\\phi$ maps to a nonnegative value.",
     tags=["flag_algebras", "sum_of_squares", "semidefinite_programming"])
node(id="EP3", type="equation", name="Sum-of-squares inequality (3)", statement=fact("F11"), confidence=1.0,
     origin="external", origin_citation=RAZ, tags=["flag_algebras", "sum_of_squares"])
node(id="RP2", type="remark", name="Combining (2) and (3) into a bound by min c_F",
     statement=span("Equations \\eqref{eq:C} and \\eqref{eq:M} can be combined", "c_F(M_\\sigma,\\sigma) $."),
     confidence=0.75, origin="external", origin_citation=RAZ,
     statement_short="Subtracting the nonnegative sum-of-squares terms gives $\\phi(\\sum\\ucr{F}F)\\ge\\min_F c_F$ with $c_F=\\ucr{F}-\\sum_\\sigma c_F(M_\\sigma,\\sigma)$.",
     tags=["flag_algebras", "sum_of_squares"])
node(id="ProbP2", type="problem", name="Flag-algebra semidefinite program",
     statement=span("The goal is to obtain the largest possible $C$", "\\end{align}"),
     confidence=0.85, origin="external", origin_citation=RAZ,
     statement_short="Maximize $\\min_F c_F$ over PSD matrices $M_\\sigma$, $\\sigma\\in T$.",
     tags=["semidefinite_programming", "optimization", "flag_algebras"])
node(id="EP4", type="equation", name="SDP objective (4)", statement=fact("F13"), confidence=1.0,
     origin="external", origin_citation=RAZ, tags=["semidefinite_programming"])
node(id="RP3", type="remark", name="Adding known nonnegative elements to the program",
     statement=span("Notice that if one proves for some $A \\in \\mathcal{A}$ that", "can be added to the calculation."),
     confidence=0.75, origin="external", origin_citation=STD, tags=["flag_algebras"])
node(id="RP4", type="remark", name="Rational rounding and certificates",
     statement=span("Finally, in order to obtain a rigorous bound", "in order to verify the solution."),
     confidence=0.7, statement_short="Numerical SDP solutions are rounded to rational ones in SageMath; the PSD certificates are posted online, so verification needs no SDP solver.",
     tags=["computer_assisted_proof", "certificate"])
node(id="RP5", type="remark", name="Transfer from limits to large finite drawings",
     statement=span("The machinery of flag algebras works with limits of convergent sequences.", "at the cost of an $O(1/n)$ error."),
     confidence=0.75, origin="external", origin_citation=STD,
     statement_short="For finite $K^D_{n,n}$ multiplication (1) holds up to $O(1/n)$, so finitely many multiplications transfer limit bounds to large $n$.",
     tags=["flag_algebras", "limits"])
# 2.2 Isomorphism
node(id="DP29", type="definition", name="Crossing information (C1) and (C2)",
     statement=span("Let $G^D$ be a drawing of a graph.", "induces a crossing or not. \\end{itemize}"),
     confidence=0.8, definiendum=["(C1)", "(C2)"],
     statement_short="(C1) records which pairs of edges cross; (C2) records which 4-vertex subdrawings induce a crossing.",
     tags=["isomorphism", "flag_algebras"])
node(id="DP30", type="definition", name="Rectilinear information (C3)-(C5) and rotation",
     statement=span("In case of a rectilinear drawing, the following information", "\\end{itemize}", after="In case of a rectilinear drawing"),
     confidence=0.8, definiendum=["(C3)", "(C4)", "(C5)", "rotation"],
     statement_short="For rectilinear drawings: (C3) line-segment crossings, (C4) orientation of ordered triples, (C5) rotations at vertices.",
     tags=["isomorphism", "rectilinear_drawing"])

# ====================================================================== 3 Generating general drawings
node(id="DP31", type="definition", name="Drawings up to color-preserving homeomorphism of the sphere",
     statement="We first generate the drawings themselves, identifying two drawings when a color-preserving homeomorphism of the sphere maps one to the other.",
     confidence=0.75, definiendum="homeomorphism class",
     tags=["isomorphism", "graph_drawing"])
ap1 = node(id="AP1", type="algorithm", name="Recursive generation of good drawings",
     statement=span("The construction begins with $K_{2,2}$.", "followed by all edges incident with that vertex."),
     confidence=0.75, input=["$K_{2,2}$"],
     output=["Larger drawings are obtained recursively by adding one vertex at a time, followed by all edges incident with that vertex"],
     statement_short="Start from the two good drawings of $K_{2,2}$ and recursively add one vertex and its incident edges.",
     tags=["enumeration", "graph_drawing"])
node(id="ClP10", type="claim", name="Two good drawings of K_{2,2}",
     statement=span("Up to homeomorphism of the sphere there are two good drawings of $K_{2,2}$", "see Figure~\\ref{fig:k22-initial}."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["Up to homeomorphism of the sphere"],
     conclusions=["there are two good drawings of $K_{2,2}$, according to whether or not the drawing contains a crossing"],
     tags=["graph_drawing", "enumeration"])
node(id="ASP1", type="algorithm_step", name="Start from K_{2,2}", subclass="initialize",
     statement="The construction begins with $K_{2,2}$.", parent_id="AP1", step_order=1, confidence=0.75,
     statement_short="Initialize with the good drawings of $K_{2,2}$.")
node(id="ASP2", type="algorithm_step", name="Add one vertex at a time", subclass="loop",
     statement=sub(ap1["statement"], "Larger drawings are obtained recursively", "incident with that vertex."),
     parent_id="AP1", step_order=2, confidence=0.75,
     statement_short="Repeatedly add a vertex and then all its incident edges.")
node(id="DP32", type="definition", name="Planarization P(G^D)",
     statement=span("We work with its \\emph{planarization} $P(G^D)$", "by a vertex of degree four."),
     confidence=0.85, origin="external", origin_citation=STD, definiendum="$P(G^D)$",
     genus="planarization", differentia=["replacing every crossing of $G^D$ by a vertex of degree four"],
     tags=["planarization", "graph_drawing"])
node(id="DP33", type="definition", name="Elementary segments",
     statement=span("Each original edge is then represented by a path in $P(G^D)$.", "\\emph{elementary segments}."),
     confidence=0.85, definiendum="elementary segments",
     genus="the portions of these paths", differentia=["between consecutive vertices of $P(G^D)$"],
     tags=["planarization"])
node(id="DP34", type="definition", name="Face-dual route of a new edge",
     statement=span("To insert a new edge $xy$, we consider the face-dual", "the original edge containing $s_i$."),
     confidence=0.8, definiendum=["face-dual", "route"],
     statement_short="A route for a new edge $xy$ is an alternating sequence of faces and crossed elementary segments $F_0,s_1,F_1,\\ldots,s_k,F_k$ in the face-dual of $P(G^D)$.",
     tags=["planarization", "duality"])
ap2 = node(id="AP2", type="algorithm", name="Edge insertion by route enumeration",
     statement=span("We enumerate all such routes subject to the conditions imposed by goodness.", "represented by an actual planarization."),
     confidence=0.75, input=["a new edge $xy$"], output=["every retained extension is represented by an actual planarization"],
     statement_short="Enumerate face-dual routes allowed by goodness, split faces along each route, and keep every compatible planarization.",
     tags=["enumeration", "planarization"])
a2 = ap2["statement"]
for k, (nm, sc, a, b, short) in enumerate([
        ("Enumerate admissible routes", "select", "We enumerate all such routes", "imposed by goodness.",
         "Enumerate face-dual routes for the new edge."),
        ("Goodness restrictions on routes", "filter", "The new edge may not cross", "later return to it.",
         "Exclude routes crossing adjacent edges or crossing an old edge twice."),
        ("Insert crossing vertices and split faces", "compute", "For each candidate route we therefore insert", "along the new edge.",
         "Subdivide crossed segments and split traversed faces."),
        ("Compatibility of repeated face visits", "test", "When a face is visited more than once", "in that face.",
         "Check that later splits of a revisited face are compatible."),
        ("Discard or retain outcomes", "filter", "We discard the route if no compatible", "retain every compatible outcome otherwise.",
         "Drop incompatible routes and keep every compatible outcome."),
        ], 1):
    node(id=f"ASP{2 + k}", type="algorithm_step", name=nm, subclass=sc, statement=sub(a2, a, b),
         parent_id="AP2", step_order=k, confidence=0.75, statement_short=short)
node(id="ExP2", type="example", name="One branch from K_{2,2} to K_{2,4}",
     statement=span("Figure~\\ref{fig:worked-k24} shows one branch of the recursion", "all admissible choices are considered by the program."),
     confidence=0.85, statement_short="Worked branch: add $b_3$ to crossed $K_{2,2}$ (creating crossing $p$), then $b_4$, whose edge $a_1b_4$ crosses $a_2b_3$ and $a_2b_2$.",
     tags=["enumeration", "worked_example"])
ap3 = node(id="AP3", type="algorithm", name="Vertex extension stage",
     statement=span("To pass from $K^{D}_{r,b}$ to $K^{D}_{r+1,b}$", "before proceeding to the next stage."),
     confidence=0.75, input=["$K^{D}_{r,b}$"], output=["$K^{D}_{r+1,b}$", "$K^{D}_{r,b+1}$"],
     statement_short="Add a new vertex, insert its edges one by one with the edge-insertion procedure, and keep one representative per homeomorphism class.",
     tags=["enumeration", "graph_drawing"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Add a red vertex and its edges", "call", "To pass from", "by the procedure above.",
         "Add a red vertex and insert its $b$ edges with the edge-insertion procedure."),
        ("Symmetric blue extension", "other", "The construction of", "is symmetric.",
         "Blue extensions are handled symmetrically."),
        ("Keep one representative per class", "filter", "After all edges incident", "next stage.",
         "Reduce to one drawing per homeomorphism class of the sphere."),
        ], 1):
    node(id=f"ASP{7 + k}", type="algorithm_step", name=nm, subclass=sc, statement=sub(ap3["statement"], a, b),
         parent_id="AP3", step_order=k, confidence=0.75, statement_short=short)
node(id="ClP11", type="claim", name="The construction is exhaustive",
     statement="The construction is exhaustive.", confidence=0.85,
     assumptions=[], conclusions=["The construction is exhaustive"],
     statement_short="The recursive construction produces every good drawing of the required complete bipartite graphs.",
     tags=["enumeration", "completeness"])
pp1 = node(id="PP1", type="proof", name="Proof that the construction is exhaustive",
     statement=span("Let $D'$ be any good drawing at the next stage", "every good drawing required for our calculations."),
     confidence=0.75, proves="ClP11", proof_strategy=["induction", "direct"],
     statement_short="Reverse the construction: deleting the last vertex's edges one by one shows each deleted edge follows an admissible route, so induction from $K_{2,2}$ gives every drawing.",
     tags=["enumeration"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Delete the last vertex's edges", "introduce_variable", "Let $D'$ be any good drawing", "of the remaining drawing.",
         "Take a drawing at the next stage and delete the new vertex's edges in reverse order."),
        ("The deleted edge follows an admissible route", "other", "Since $D'$ is good", "considered by the algorithm.",
         "Goodness makes the edge's route one of the enumerated routes."),
        ("Compatibility test succeeds", "other", "Moreover, deleting $xy$ reverses", "compatibility test succeeds.",
         "Deletion reverses the subdivisions, so the compatibility test accepts."),
        ("Conclude by induction", "conclude", "Repeating this for all edges", "required for our calculations.",
         "Repeat for all edges and induct from the two drawings of $K_{2,2}$."),
        ], 1):
    node(id=f"PSP{k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp1["statement"], a, b),
         parent_id="PP1", step_order=k, confidence=0.75, statement_short=short)
ap4 = node(id="AP4", type="algorithm", name="Reduction of drawings to flags",
     statement=span("Finally, each generated drawing is converted to the combinatorial structure", "the flags used in the flag algebra calculation."),
     confidence=0.75, input=["each generated drawing"], output=["the flags used in the flag algebra calculation"],
     statement_short="Convert each drawing to its (C1) or (C2) data and reduce up to isomorphism to get the flags.",
     tags=["isomorphism", "flag_algebras"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Convert to combinatorial structure", "compute", "Finally, each generated drawing", "induce a crossing.",
         "Keep only the (C1) or (C2) information."),
        ("Reduce up to isomorphism", "filter", "The resulting colored structures", "up to isomorphism.",
         "Identify isomorphic colored structures."),
        ], 1):
    node(id=f"ASP{10 + k}", type="algorithm_step", name=nm, subclass=sc, statement=sub(ap4["statement"], a, b),
         parent_id="AP4", step_order=k, confidence=0.75, statement_short=short)

# ====================================================================== 4 General drawings
node(id="LP1", type="lemma", name="Crossed K_{2,2} density at least 0.24234",
     statement=fact("F14"), confidence=1.0,
     assumptions=["$n$ be sufficiently large", "$K^D$ be any good drawing of $K_{n,n}$"],
     conclusions=["The proportion of induced $K_{2,2}$ subdrawings of $K^D$ that induce a crossing is at least $0.24234$"],
     tags=["flag_algebras", "crossing_density"])
pp2 = node(id="PP2", type="proof", name="Proof of Lemma 9 (flag algebra on K_{4,4} under (C1))",
     statement=fact("F15"), confidence=1.0, proof_strategy=["other"],
     statement_short="Computer-assisted flag-algebra SDP over all 1,931,529 (C1)-drawings of $K_{4,4}$, with symmetry reduction, giving $\\phi(C)>0.24234$.",
     tags=["flag_algebras", "computer_assisted_proof"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Generate F_{4,4} under (C1)", "setup", "We used isomorphism (C1).", "= 1,931,529$.",
         "Enumerate all (C1)-drawings of $K_{4,4}$ with the Section 3 program."),
        ("Symmetry reduction", "other", "We used symmetry reduction", "to 967,452.",
         "Reduce the SDP size by symmetry."),
        ("Flag-algebra bound on the crossed K_{2,2}", "conclude", "Denote by $C$ the crossed drawing", "0.24234. \\]",
         "The SDP gives $\\phi(C)>0.24234$ for every limit $\\phi$."),
        ], 1):
    node(id=f"PSP{4 + k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp2["statement"], a, b),
         parent_id="PP2", step_order=k, confidence=0.75, statement_short=short)
node(id="PP3", type="proof", name="Proof of Theorem 4", statement=fact("F16"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Each crossed $K_{2,2}$ is a crossing, so $\\ucr{K^D_{n,n}}>0.24234\\binom{n}{2}^2=0.96936\\,n^4/16+o(n^4)$.",
     tags=["counting"])

# ====================================================================== 5 Rectilinear drawings
node(id="LP2", type="lemma", name="Rectilinear K_{4,4} expected crossings above 8.8837",
     statement=fact("F18"), confidence=1.0,
     assumptions=["every sufficiently large $n$", "every rectilinear drawing of $K_{n,n}$"],
     conclusions=["the expected number of crossings in a $K_{4,4}$ chosen uniformly at random is more than 8.8837"],
     tags=["flag_algebras", "rectilinear_drawing"])
pp4 = node(id="PP4", type="proof", name="Proof of Lemma 10 (flag algebra under (C4))",
     statement=fact("F19"), confidence=1.0, proof_strategy=["other"],
     statement_short="Computer-assisted flag-algebra SDP on (C4)-configurations of $K_{4,4}$ obtained by splitting Aichholzer's rectilinear drawings of $K_8$.",
     tags=["flag_algebras", "computer_assisted_proof"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Configurations from rectilinear K_8", "setup", "We used isomorphism (C4).", "all possible splits into $K_{4,4}$.",
         "Use (C4) and split all rectilinear drawings of $K_8$ into $K_{4,4}$."),
        ("Reduced program size", "other", "This lead to a program", "as in Lemma~\\ref{lem:knnflag44}.",
         "After the same symmetry reduction, 112401 configurations remain."),
        ("Flag-algebra bound", "conclude", "Using flag algebras, we obtain", "8.883777481283804. \\]",
         "The SDP gives expected crossings at least $\\approx 8.88378$."),
        ], 1):
    node(id=f"PSP{7 + k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp4["statement"], a, b),
         parent_id="PP4", step_order=k, confidence=0.75, statement_short=short)
node(id="PP5", type="proof", name="Proof of Theorem 5", statement=fact("F20"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Double count crossings and copies of $K_{4,4}$ containing them, using Lemma 10: $\\overline{cr}>8.8837/9\\cdot n^4/16$.",
     tags=["double_counting"])

# ====================================================================== 6 Turan-type restrictions
node(id="LP3", type="lemma", name="F-free K_{3,4} expected crossings at least 4.5",
     statement=fact("F22"), confidence=1.0,
     assumptions=["sufficiently large $n$", "every drawing of $K_{n,n}$ that does not contain an induced $K_{3,4}$ subdrawing with exactly 2 crossings sharing one vertex"],
     conclusions=["the expected number of crossings in a random $K_{3,4}$ is at least $4.5 - o(1)$"],
     tags=["flag_algebras", "forbidden_subdrawing"])
pp6 = node(id="PP6", type="proof", name="Proof of Lemma 11 (flag algebra under (C2))",
     statement=fact("F23"), confidence=1.0, proof_strategy=["other"],
     statement_short="Flag-algebra SDP over the 354 (C2)-configurations of $K_{3,4}$ avoiding $F$, giving expected crossings at least $9/2$.",
     tags=["flag_algebras", "computer_assisted_proof"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Work with F_{3,4} under (C2)", "setup", "We used isomorphism (C2)", "applied (C2) to them.",
         "Take (C1)-drawings of $K_{3,4}$ and reduce them to (C2)."),
        ("Remove the forbidden configuration", "other", "This gave 355 drawings", "slightly different $\\mathcal{A}$.",
         "355 configurations; removing the forbidden one leaves 354."),
        ("Flag-algebra bound 9/2", "conclude", "Using flag algebras, we obtained", "\\geq \\frac{9}{2} . \\]",
         "The SDP gives expected crossings at least $9/2$."),
        ], 1):
    node(id=f"PSP{10 + k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp6["statement"], a, b),
         parent_id="PP6", step_order=k, confidence=0.75, statement_short=short)
pp7 = node(id="PP7", type="proof", name="Proof of Theorem 6", statement=fact("F24"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Double count crossings and copies of $K_{3,4}$: each $K_{2,2}$ lies in $n^3+o(n^3)$ copies, and Lemma 11 gives average 4.5 per copy.",
     tags=["double_counting"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Set up double counting", "setup", "Let $K_{n,n}^D$ be a drawing", "copies of $K_{3,4}$ in $K_{n,n}^D$ containing them.",
         "Fix an $F$-free drawing and double count (crossing, $K_{3,4}$) pairs."),
        ("Copies of K_{3,4} through a K_{2,2}", "bound_estimate", "Each copy of $K_{2,2}$", "different copies of $K_{3,4}$ in $K_{n,n}^D$.",
         "Each $K_{2,2}$ lies in $2(n-2)\\binom{n-2}{2}=n^3+o(n^3)$ copies."),
        ("Apply Lemma 11 and conclude", "conclude", "On the other hand, there are", "\\end{align*}",
         "There are $2\\binom n3\\binom n4$ copies averaging at least 4.5 crossings, giving $n^4/16$."),
        ], 1):
    node(id=f"PSP{13 + k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp7["statement"], a, b),
         parent_id="PP7", step_order=k, confidence=0.75, statement_short=short)

# ====================================================================== 7 Hill's conjecture
node(id="DP35", type="definition", name="Rotation system",
     statement=span("The drawings of $K_n$ are represented by rotation systems.", "to the remaining vertices."),
     confidence=0.8, origin="external", origin_citation=STD, definiendum="rotation system",
     tags=["rotation_system", "complete_graph"])
node(id="DP36", type="definition", name="Realizable rotation system",
     statement=span("If there is a drawing corresponding to a rotation system", "\\emph{realizable}."),
     confidence=0.85, origin="external", origin_citation=STD, definiendum="realizable",
     genus="rotation system", differentia=["there is a drawing corresponding to"],
     tags=["rotation_system"])
node(id="DP37", type="definition", name="Realizable rotation systems E_n",
     statement="Denote the set of all realizable rotations systems for $n$ vertices by $\\mathcal{E}_n$.",
     confidence=0.9, definiendum="$\\mathcal{E}_n$", tags=["rotation_system"])
node(id="LP4", type="lemma", name="Uncrossed K_4 density at most 22.007/35",
     statement=fact("F26"), confidence=1.0,
     assumptions=["sufficiently large $n$", "$K_n^D$ be a drawing of $K_n$"],
     conclusions=["The density of $K_4$ subgraphs that do not induce a crossing is at most $22.007/35$"],
     tags=["flag_algebras", "complete_graph"])
node(id="PP8", type="proof", name="Proof of Lemma 12 (flag algebra on E_8)", statement=fact("F27"),
     confidence=1.0, proof_strategy=["other"],
     statement_short="Computer-assisted flag-algebra SDP over the 5,370,725 realizable rotation systems on 8 vertices, solved with lpsdp.",
     tags=["flag_algebras", "computer_assisted_proof"])
pp9 = node(id="PP9", type="proof", name="Proof of Theorem 8", statement=fact("F28"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Every crossed $K_4$ carries a crossing, so Lemma 12 gives at least $(1-22.007/35)\\binom n4$ crossings, which is $>0.9899H(n)$.",
     tags=["counting"])
for k, (nm, sc, a, b, short) in enumerate([
        ("Apply Lemma 12", "apply_lemma", "Let $K_n^D$ be a drawing of $K_n$.", "\\binom{n}{4}. $",
         "At least $(1-22.007/35)\\binom n4$ crossings by Lemma 12."),
        ("Compare with H(n)", "conclude", "Hence", "\\end{align*}",
         "Since $\\binom n4=\\frac{64}{4!}H(n)+o(n^4)$, the bound exceeds $0.9899H(n)$."),
        ], 1):
    node(id=f"PSP{16 + k}", type="proof_step", name=nm, subclass=sc, statement=sub(pp9["statement"], a, b),
         parent_id="PP9", step_order=k, confidence=0.75, statement_short=short)

# ====================================================================== 8 Conclusion
node(id="ClP12", type="claim", name="Separated rectilinear bound 0.995 Z(n,n)",
     statement=span("For rectilinear drawings where the red and blue vertices are separated by a straight line", "$0.995 \\cdot Z(n,n)$."),
     confidence=0.75, rigor="semi_formal",
     assumptions=["rectilinear drawings where the red and blue vertices are separated by a straight line"],
     conclusions=["the asymptotic lower bound $0.995 \\cdot Z(n,n)$"],
     tags=["rectilinear_drawing", "lower_bound", "flag_algebras"])
node(id="ClP13", type="claim", name="2-page bound 0.976 Z(n,n)",
     statement=span("For 2-page drawings, in which there is a simple closed curve", "$0.976 \\cdot Z(n,n)$."),
     confidence=0.75, rigor="semi_formal",
     assumptions=["2-page drawings, in which there is a simple closed curve containing all the vertices but not crossing any edge"],
     conclusions=["the lower bound $0.976 \\cdot Z(n,n)$"],
     tags=["two_page_drawing", "lower_bound", "flag_algebras"])
node(id="ClP14", type="claim", name="Rectilinear separated 2-page bound 0.99998 Z(n,n)",
     statement=span("Finally, for rectilinear separated 2-page drawings", "$0.99998 \\cdot Z(n,n)$."),
     confidence=0.75, rigor="semi_formal",
     assumptions=["rectilinear separated 2-page drawings"], conclusions=["$0.99998 \\cdot Z(n,n)$"],
     tags=["two_page_drawing", "rectilinear_drawing", "lower_bound"])

# ====================================================================== edges
# conjectures and definitions in the introduction
for t in ["DP2", "CnjP1", "CnjP2", "CnjP3", "DP3", "TP2", "TP7", "TP8", "TP9", "TP10", "CnjP4", "TP13", "TP14", "DP7", "DP4"]:
    edge("DP1", t, conf=0.8, basis="term")
for t in ["CnjP1", "ClP3", "DP3", "TP2", "TP10", "PP3", "PP5", "ClP12", "ClP13", "ClP14", "ClP4"]:
    edge("DP2", t, conf=0.8, basis="term")
edge("CnjP1", "TP1", conf=0.9, basis="named")            # "this conjecture had been settled"
edge("CnjP1", "TP5", conf=0.9, basis="named")            # "Zarankiewicz's conjecture holds for K_{m,n}"
edge("CnjP1", "CnjP2", conf=0.9, basis="named", mention=True)  # asymptotic version of it
edge("CnjP2", "CnjP3", "specializes", 0.9, "named")      # "We focus on the diagonal case"
edge("CnjP3", "DP3", conf=0.95, basis="ref", mention=True)  # paraphrase via \ref
edge("CnjP2", "ClP1", conf=0.85, basis="named", mention=True)
edge("CnjP4", "ClP1", conf=0.85, basis="named", mention=True)
edge("CnjP3", "RP1", conf=0.95, mention=True)
edge("CnjP4", "RP1", conf=0.95, mention=True)
for t in ["TP2", "TP3", "TP4", "TP6", "TP7", "TP8", "TP9"]:
    edge("DP3", t, conf=0.85, basis="term")
edge("TP1", "TP2", "specializes", 0.7, "inferred")         # K_{5,n} is a case of min{m,n} <= 6
for t in ["ClP4", "TP11", "LP2", "PP5", "ClP12", "ClP14"]:
    edge("DP4", t, conf=0.8, basis="term")
edge("DP5", "ExP1", "illustrates", 0.9, "named")
edge("DP5", "ClP5", conf=0.9, basis="named")
edge("DP2", "ClP5", conf=0.7, basis="term")
for t in ["TP12", "LP3"]:
    edge("DP5", t, conf=0.75, basis="term")
edge("CnjP4", "TP13", conf=0.8, basis="term")            # H(n)
edge("CnjP4", "TP14", conf=0.8, basis="term")
edge("CnjP4", "PP9", conf=0.8, basis="term")
# notation
for t in ["DP7", "DP8", "DP11", "TP12", "LP1", "PP3", "PP5", "PP7", "LP4", "PP9", "DP29"]:
    edge("DP6", t, conf=0.75, basis="term")
for t in ["PP3", "PP5", "PP7", "ProbP1", "RP2"]:
    edge("DP7", t, conf=0.75, basis="term")
for t in ["DP13", "DP19"]:
    edge("DP8", t, conf=0.75, basis="term")
# good drawings
edge("DP9", "ClP6", conf=0.85, basis="term")
edge("DP9", "AssumP1", conf=0.85, basis="term")
edge("ClP6", "AssumP1", conf=0.85, basis="inferred")
for t in ["LP1", "AP1", "AP2", "ClP10", "PP1"]:
    edge("DP9", t, conf=0.8, basis="term")
for t in ["LP1", "LP3", "LP2", "LP4"]:
    edge("AssumP1", t, conf=0.6, basis="inferred")
# flag algebra machinery
edge("DP10", "DP11", conf=0.8, basis="term")
edge("DP11", "DP12", conf=0.85, basis="term")
for t in ["DP13", "DP19"]:
    edge("DP11", t, conf=0.8, basis="term")
edge("DP12", "DP13", conf=0.85, basis="term")
edge("DP12", "DP19", conf=0.85, basis="term")
edge("DP12", "ClP9", conf=0.8, basis="term")
edge("AssumP2", "DP14", conf=0.6, basis="inferred")
edge("DP14", "DP15", conf=0.85, basis="term")
edge("DP14", "DP16", conf=0.85, basis="term")
edge("DP13", "DP17", conf=0.85, basis="term")
edge("DP15", "DP17", conf=0.85, basis="term")
edge("DP16", "DP18", conf=0.85, basis="term")
edge("DP17", "DP18", conf=0.85, basis="term")
edge("DP14", "DP19", conf=0.8, basis="term")
edge("DP19", "DP20", conf=0.85, basis="term")
edge("DP15", "DP20", conf=0.8, basis="term")
edge("DP20", "TP15", conf=0.9, basis="named")
edge("DP18", "TP15", conf=0.85, basis="term")
edge("DP14", "DP21", conf=0.85, basis="term")
edge("DP21", "DP22", conf=0.85, basis="term")
edge("DP18", "DP22", conf=0.8, basis="term")
edge("DP13", "DP23", conf=0.85, basis="term")
edge("DP14", "DP23", conf=0.8, basis="term")
edge("DP23", "ClP7", conf=0.85, basis="term")
edge("DP23", "DP24", conf=0.85, basis="term")
edge("DP13", "DP24", conf=0.8, basis="term")
edge("DP18", "DP24", conf=0.8, basis="term")
edge("DP24", "DP25", conf=0.85, basis="term")
edge("DP24", "ClP8", conf=0.85, basis="term")
edge("DP18", "ClP8", conf=0.8, basis="term")
edge("DP18", "DP26", conf=0.85, basis="term")
edge("DP26", "TP16", conf=0.9, basis="named")
edge("DP25", "TP16", conf=0.8, basis="term")
edge("ClP8", "TP16", conf=0.6, basis="inferred")
edge("DP26", "DP27", conf=0.9, basis="named")
edge("DP22", "DP27", conf=0.85, basis="term")
for s in ["DP22", "DP27", "DP26"]:
    edge(s, "TP17", conf=0.85, basis="term")
for s in ["DP26", "DP15"]:
    edge(s, "ProbP1", conf=0.8, basis="term")
edge("DP28", "ClP9", conf=0.85, basis="term")
edge("DP21", "ClP9", conf=0.8, basis="term")
edge("TP17", "ClP9", conf=0.8, basis="inferred")
edge("DP26", "ClP9", conf=0.8, basis="term")
edge("ClP9", "RP2", conf=0.85, basis="inferred")
edge("ProbP1", "RP2", conf=0.8, basis="inferred")
edge("RP2", "ProbP2", conf=0.85, basis="term")         # c_F
edge("DP28", "ProbP2", conf=0.8, basis="term")
edge("ProbP1", "ProbP2", conf=0.85, basis="named")     # "the largest possible C"
edge("DP26", "RP3", conf=0.8, basis="term")
edge("ProbP2", "RP4", conf=0.7, basis="inferred")
# isomorphism, generation
edge("DP29", "AP4", conf=0.85, basis="named")
edge("DP31", "AP3", conf=0.75, basis="term")            # homeomorphism class
edge("DP32", "DP33", conf=0.85, basis="term")
edge("DP32", "DP34", conf=0.85, basis="term")
edge("DP33", "DP34", conf=0.85, basis="term")
for s in ["DP32", "DP33", "DP34"]:
    edge(s, "AP2", conf=0.8, basis="term")
for s in ["DP32", "DP33"]:
    edge(s, "PP1", conf=0.8, basis="term")
edge("AP1", "ExP2", "illustrates", 0.85, "named")
edge("AP2", "ExP2", "illustrates", 0.85, "named")
edge("AP2", "AP3", conf=0.9, basis="named")             # "by the procedure above"
edge("AP2", "ASP8", conf=0.9, basis="named")
edge("AP1", "AP3", conf=0.75, basis="inferred")
edge("AP3", "ClP11", conf=0.85, basis="named")          # "The construction"
edge("AP2", "PP1", conf=0.85, basis="named")            # "the routes considered by the algorithm"
edge("ClP10", "PP1", conf=0.85, basis="named")          # "the two drawings of K_{2,2}"
edge("AP3", "AP4", conf=0.75, basis="inferred")
# lemmas and theorems
for t in ["PP2", "PP4", "PP6"]:
    edge("ProbP2", t, conf=0.75, basis="inferred")
    edge("RP2", t, conf=0.75, basis="inferred")
    edge("RP4", t, conf=0.6, basis="inferred")
for t in ["PP2", "PP4", "PP6", "PP8"]:
    edge("RP5", t, conf=0.7, basis="inferred")
edge("ProbP2", "PP8", conf=0.7, basis="inferred")
edge("DP29", "PP2", conf=0.9, basis="named")            # (C1)
edge("DP29", "PP6", conf=0.9, basis="named")            # (C1), (C2)
edge("DP30", "PP4", conf=0.9, basis="named")            # (C4)
edge("AP4", "PP2", conf=0.8, basis="inferred")
edge("ClP11", "PP2", conf=0.8, basis="inferred")
edge("AP4", "PP6", conf=0.75, basis="inferred")
edge("ClP11", "PP6", conf=0.75, basis="inferred")
for s in ["DP15", "DP26", "DP13"]:
    for t in ["PP2", "PP6"]:
        edge(s, t, conf=0.8, basis="term")
edge("DP15", "PP4", conf=0.8, basis="term")
edge("DP26", "PP4", conf=0.75, basis="term")
edge("DP18", "PP6", conf=0.8, basis="term")              # "a slightly different A"
edge("DP5", "PP6", conf=0.8, basis="term")
edge("DP5", "PP7", conf=0.8, basis="term")
edge("LP1", "PP3", conf=0.85, basis="inferred")          # 0.24234 from Lemma 9, not named
edge("LP1", "PP4", conf=0.95, mention=True)              # "same reduction as in Lemma 9"
edge("LP1", "PSP9", conf=0.95, mention=True)
edge("DP35", "DP36", conf=0.85, basis="term")
edge("DP36", "DP37", conf=0.85, basis="term")
edge("DP37", "PP8", conf=0.85, basis="term")
edge("DP35", "PP8", conf=0.8, basis="term")
edge("DP30", "DP35", conf=0.6, basis="term")             # rotation (C5)
# from finalize warnings
edge("DP4", "DP30", conf=0.8, basis="term")
edge("DP4", "PP4", conf=0.8, basis="term")
for t in ["DP32", "DP33", "DP34"]:
    edge("DP6", t, conf=0.75, basis="term")
edge("DP10", "DP15", conf=0.75, basis="term")
edge("DP11", "DP17", conf=0.8, basis="term")
for t in ["TP16", "DP27", "RP5"]:
    edge("DP23", t, conf=0.8, basis="term")
edge("DP31", "AP4", conf=0.75, basis="term")
edge("DP34", "PP1", conf=0.8, basis="term")
# inside proofs
edge("PSP1", "PSP2", conf=0.75)
edge("PSP2", "PSP4", conf=0.75)
edge("PSP3", "PSP4", conf=0.75)
edge("PSP5", "PSP7", conf=0.75)
edge("PSP6", "PSP7", conf=0.75)
edge("PSP8", "PSP10", conf=0.75)
edge("PSP11", "PSP12", conf=0.75)
edge("PSP12", "PSP13", conf=0.75)
edge("PSP14", "PSP16", conf=0.75)
edge("PSP15", "PSP16", conf=0.75)
edge("PSP17", "PSP18", conf=0.75)
edges = [e for e in edges if e is not None]

# section field: the facts' innermost paper heading at each node's position
heads = [(len(clean(SRC[:h["start"]])), f'{h["number"]} {h["title"]}' if h["number"] else h["title"])
         for h in facts["sections"] if h["inside"] is None]
byid = {n["id"]: n for n in nodes}
for n in nodes:
    if n["type"] in ("proof_step", "algorithm_step"):
        continue
    pos = WS.index(n["statement"])
    sec = "Abstract"
    for hpos, title in heads:
        if hpos <= pos:
            sec = title
    n["section"] = sec
for n in nodes:
    if n["type"] in ("proof_step", "algorithm_step"):
        n["section"] = byid[n["parent_id"]]["section"]

rigor_count = sum(1 for n in nodes if "rigor" in n)
graph = {
    "metadata": {
        "title": "Crossing numbers of complete bipartite graphs",
        "arxiv_id": "2610.25204",
        "authors": ["József Balogh", "Nicholas Layman", "Bernard Lidický", "Florian Pfender",
                    "Gelasio Salazar", "Sam Spiro", "Jan Volec"],
        "year": 2026,
        "annotator": "agent-extraction",
        "model": "claude-opus-5-5",
        "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": rigor_count,
        "paper_style": ["theorem_proof", "computational"],
        "extraction_notes": [
            {"category": "unexpected_construct", "nodes": ["LP1", "LP2", "LP3", "LP4"],
             "note": "The four lemmas are computer-assisted flag-algebra SDP results; their proofs only describe the computation (configuration counts, solver) and the certificates are external. Kept as ordinary lemma/proof pairs."},
            {"category": "not_extracted", "nodes": [],
             "note": "Table 1 (counts of drawings and flags for small K_{m,n}), the computing-resource paragraph and the figures were not extracted; they carry data, not statements."},
            {"category": "type_uncertain", "nodes": ["RP2", "RP5"],
             "note": "Remark or claim: each argues and concludes in one paragraph with no separately stated result, so they are remarks (self-contained asides)."},
            {"category": "type_uncertain", "nodes": ["AP1", "AP2", "AP3", "AP4"],
             "note": "Section 3 describes one drawing generator in prose, interrupted by figures; split into four algorithm nodes (overall recursion, edge insertion, vertex stage, reduction to flags) so that no node spans the TikZ figures."},
            {"category": "boundary_uncertain", "nodes": ["ClP9"],
             "note": "The sum-of-squares claim (3) is taken with its setup sentences (choice of r', b', n_sigma, F^sigma), whose symbols are used only in that paragraph."},
            {"category": "rule_conflict", "nodes": ["DP2"],
             "note": "The sentence defining Z(m,n) also asserts that Zarankiewicz's drawing attains Z(m,n) crossings; kept as one definition node since nodes never split a sentence."},
        ],
        "extraction_comment": "Section 2.1 is an exposition of Razborov's flag algebra method, so its definitions and claims are marked external (Razborov 2007).",
    },
    "nodes": nodes,
    "edges": edges,
}

report = finalize(graph, read_tex(TEX))
json.dump(report, open(f"{WORK}/report.json", "w"), indent=1, default=str)
print("errors:", len(report["errors"]))
for e in report["errors"]:
    print("  E", e)
print("warnings:", len(report["warnings"]))
for w in report["warnings"]:
    print("  W", w)
if not report["errors"]:
    json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("wrote", OUT)
