"""Build the SARANGA v7 extraction of Bondarenko 2013 (arXiv 1305.2584).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/bondarenko_borsuk_2013"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/bondarenko_borsuk_2013.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_bondarenko_borsuk_2013")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: f'{s["number"]} {s["title"]}' for s in facts["sections"]}
S1, S2, S3 = SEC["S1"], SEC["S2"], SEC["S3"]


def ws(s):
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    return re.sub(r"\s+", " ", s).strip()


def span(start, end, after=None):
    """Verbatim span from the first occurrence of `start` (after `after`) through `end`."""
    i0 = SRC.index(after) if after else 0
    i = SRC.index(start, i0)
    j = SRC.index(end, i) + len(end)
    return ws(SRC[i:j])


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


nodes, edges = [], []


def node(**kw):
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


STD = "standard (uncited)"

# ================= Section 1: Introduction =================
node(id="DP1", type="definition", name="Borsuk number", section=S1,
     statement=span("For each $n\\in{\\mathbb N}$ the Borsuk number", "parts of smaller diameter."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="Borsuk number $b(n)$", genus="the minimal number",
     differentia=["any bounded set in $\\mathbb{R}^{n}$ consisting of at least 2 points can be partitioned into $b(n)$ parts of smaller diameter"],
     tags=["borsuk_problem", "discrete_geometry"])
node(id="CnjP1", type="conjecture", name="Borsuk's conjecture", section=S1,
     statement=span("In 1933 Karol Borsuk", "conjectured that $b(n)=n+1$."),
     confidence=0.9, origin="external", origin_citation="Borsuk 1933",
     assumptions=[], conclusions=["$b(n)=n+1$"],
     tags=["borsuk_problem", "discrete_geometry"])
node(id="TP3", type="theorem", name="Kahn-Kalai counterexample to Borsuk's conjecture", section=S1,
     statement=span("The conjecture was disproved by Kahn and Kalai", "for large $n$."),
     confidence=0.85, origin="external", origin_citation="Kahn & Kalai 1993",
     assumptions=["large $n$"], conclusions=["$b(n)>1.2^{\\sqrt{n}}$"],
     tags=["borsuk_problem", "counterexample", "bound"])
node(id="TP4", type="theorem", name="Kahn-Kalai construction in dimensions 1325 and above 2014", section=S1,
     statement=span("In particular, their construction implies", "for all\n$n>2014$."),
     confidence=0.85, origin="external", origin_citation="Kahn & Kalai 1993",
     assumptions=["$n=1325$ and for all $n>2014$"], conclusions=["$b(n)>n+1$"],
     tags=["borsuk_problem", "counterexample"])
node(id="RP1", type="remark", name="Record dimensions for counterexamples to Borsuk's conjecture", section=S1,
     statement=span("Improvements on the smallest dimension", "($n = 321$)."),
     confidence=0.75, origin="external",
     origin_citation="Nilli 1994; Raigorodskii 1997; Weissbach 2000; Hinrichs 2002; Pikhurko 2002",
     statement_short="Successive records for the smallest dimension with $b(n)>n+1$: 946, 561, 560, 323, 321.",
     tags=["borsuk_problem", "history"])
node(id="TP5", type="theorem", name="Hinrichs-Richter: Borsuk's conjecture fails for n >= 298", section=S1,
     statement=span("Currently the best known result is that Borsuk's conjecture is false", "see~\\cite{HR}."),
     confidence=0.85, origin="external", origin_citation="Hinrichs & Richter 2003",
     assumptions=["$n\\ge 298$"], conclusions=["Borsuk's conjecture is false"],
     tags=["borsuk_problem", "counterexample"])
node(id="OpenP1", type="open_problem", name="Borsuk's conjecture in dimension 4", section=S1,
     statement=span("On the other hand, many related problems are still unsolved.", "even in dimension $4$."),
     confidence=0.75, origin="external", origin_citation=STD,
     tags=["borsuk_problem"])
node(id="TP6", type="theorem", name="Lassak's bound b(4) <= 9", section=S1,
     statement=span("Only the estimate $b(4)\\le 9$ is known;", "see~\\cite{La}."),
     confidence=0.85, origin="external", origin_citation="Lassak 1982",
     assumptions=[], conclusions=["$b(4)\\le 9$"], tags=["borsuk_problem", "bound"])
node(id="OpenP2", type="open_problem", name="Larman's question on Borsuk's conjecture for two-distance sets", section=S1,
     statement=span("In the 1970s Larman asked", "see also~\\cite{K} and~\\cite{R}."),
     confidence=0.9, origin="external", origin_citation="Larman (1970s); Kalai; Raigorodskii 2008",
     tags=["borsuk_problem", "two_distance_sets"])
node(id="DP2", type="definition", name="Borsuk number for two-distance sets", section=S1,
     statement=span("Denote by $b_2(n)$ the Borsuk number for two-distance sets", "parts of smaller diameter.", after="In the 1970s Larman"),
     confidence=0.9, definiendum="$b_2(n)$", genus="the minimal number",
     differentia=["any two-distance set in $\\mathbb{R}^{n}$ can be partitioned into $b_2(n)$ parts of smaller diameter"],
     tags=["borsuk_problem", "two_distance_sets"])

node(id="TP1", type="theorem", name="Two-distance set of 416 points on S^64 with Borsuk number 84", section=S1,
     statement=fact("F1"), confidence=1.0, main=True,
     assumptions=[],
     conclusions=["There is a two-distance subset $\\{x_1,\\ldots,x_{416}\\}$ of the unit sphere $S^{64}\\subset\\mathbb{R}^{65}$",
                  "$\\langle x_i,x_j \\rangle=1/5$ or $-1/15$ for $i\\neq j$",
                  "which cannot be partitioned into $83$ parts of smaller diameter"],
     statement_short="A 416-point two-distance set on $S^{64}$ (from $G_2(4)$) needs at least 84 parts of smaller diameter.",
     tags=["borsuk_problem", "two_distance_sets", "counterexample", "strongly_regular_graphs"])
node(id="ClP1", type="claim", name="Borsuk's conjecture fails in dimension 65", section=S1,
     statement=span("Hence $b(65)\\ge b_2(65)\\ge 84$.", "Hence $b(65)\\ge b_2(65)\\ge 84$."),
     confidence=0.8, main=True, assumptions=[], conclusions=["$b(65)\\ge b_2(65)\\ge 84$"],
     statement_short="Theorem 1 gives $b(65)\\ge b_2(65)\\ge 84>66$, so Borsuk's conjecture fails in dimension 65, also for two-distance sets.",
     tags=["borsuk_problem", "counterexample", "bound"])
node(id="TP2", type="theorem", name="Two-distance set of 31671 points on S^781 with Borsuk number 1377", section=S1,
     statement=fact("F2"), confidence=1.0, main=True,
     assumptions=[],
     conclusions=["There is a two-distance subset $\\{x_1,\\ldots,x_{31671}\\}$ of the unit sphere $S^{781}$",
                  "$\\langle x_i,x_j\\rangle =1/10$ or $-1/80$ for $i\\neq j$",
                  "which cannot be partitioned into $1376$ parts of smaller diameter"],
     statement_short="A 31671-point two-distance set on $S^{781}$ (from the $Fi_{23}$ graph) needs at least 1377 parts of smaller diameter.",
     tags=["borsuk_problem", "two_distance_sets", "strongly_regular_graphs"])
node(id="CP1", type="corollary", name="Lower bounds on b_2 in all dimensions", section=S1,
     statement=fact("F3"), confidence=1.0, main=True,
     assumptions=["integers $n\\ge 1$ and $k\\ge 0$"],
     conclusions=["b_2(66n+k)\\ge 84n+k+1,", "b_2(783n+k)\\ge 1377n+k+1."],
     statement_short="Blocks of the Theorem 1 and Theorem 2 sets plus apex points give $b_2(66n+k)\\ge 84n+k+1$ and $b_2(783n+k)\\ge 1377n+k+1$.",
     tags=["borsuk_problem", "two_distance_sets", "bound"])
node(id="EP1", type="equation", name="b_2(66n+k) >= 84n+k+1", section=S1,
     statement=fact("F4"), confidence=1.0, tags=["bound"])
node(id="EP2", type="equation", name="b_2(783n+k) >= 1377n+k+1", section=S1,
     statement=fact("F5"), confidence=1.0, tags=["bound"])
node(id="CP2", type="corollary", name="Lower bounds on b_2(781), b_2(780), b_2(779)", section=S1,
     statement=fact("F6"), confidence=1.0, main=True,
     assumptions=[],
     conclusions=["b_2(781)\\ge 1225", "b_2(780)\\ge 1102", "b_2(779)\\ge 1002"],
     tags=["borsuk_problem", "two_distance_sets", "bound"])

# ================= Section 2: Euclidean representations =================
node(id="DP3", type="definition", name="Strongly regular graph", section=S2,
     statement=span("A strongly regular graph $\\Gamma$ with parameters", "has $\\mu$ common neighbors."),
     confidence=0.9, origin="external", origin_citation=STD,
     definiendum="strongly regular graph $\\Gamma$ with parameters $(v,k,\\lambda,\\mu)$",
     genus="undirected regular graph on $v$ vertices of valency $k$",
     differentia=["each pair of adjacent vertices has $\\lambda$ common neighbors",
                  "each pair of nonadjacent vertices has $\\mu$ common neighbors"],
     tags=["strongly_regular_graphs"])
node(id="ClP2", type="claim", name="Matrix identities of a strongly regular graph", section=S2,
     statement=span("The adjacency matrix $A$ of", "of appropriate sizes."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["The adjacency matrix $A$ of $\\Gamma$"],
     conclusions=["AJ = kJ", "A^2 + (\\mu - \\lambda)A + (\\mu - k)I = \\mu J,"],
     statement_short="The adjacency matrix satisfies $AJ=kJ$ and $A^2+(\\mu-\\lambda)A+(\\mu-k)I=\\mu J$.",
     tags=["strongly_regular_graphs", "identity"])
node(id="ClP3", type="claim", name="Parameter relation (v-k-1)mu = k(k-lambda-1)", section=S2,
     statement=span("These conditions imply\nthat", "\\end{equation}", after="of appropriate sizes."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["These conditions"], conclusions=["(v - k - 1)\\mu = k(k - \\lambda - 1)."],
     tags=["strongly_regular_graphs", "identity"])
node(id="EP3", type="equation", name="Parameter relation of a strongly regular graph", section=S2,
     statement=fact("F7"), confidence=1.0, origin="external", origin_citation=STD,
     tags=["strongly_regular_graphs"])
node(id="ClP4", type="claim", name="Spectrum of a strongly regular graph", section=S2,
     statement=span("Moreover, the matrix $A$ has only 3 eigenvalues", "\\end{equation*}"),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["the matrix $A$"],
     conclusions=["has only 3 eigenvalues: $k$ of multiplicity $1$, one positive eigenvalue",
                  "one negative eigenvalue"],
     statement_short="$A$ has eigenvalues $k$ (simple), $r>0$ with multiplicity $f$ and $s<0$ with multiplicity $g$, given by explicit formulas in the parameters.",
     tags=["strongly_regular_graphs", "spectral_graph_theory"])
node(id="EP4", type="equation", name="Multiplicity f of the positive eigenvalue", section=S2,
     statement=fact("F8"), confidence=1.0, origin="external", origin_citation=STD,
     tags=["strongly_regular_graphs", "spectral_graph_theory"])
node(id="EP5", type="equation", name="Multiplicity g of the negative eigenvalue", section=S2,
     statement=fact("F9"), confidence=1.0, origin="external", origin_citation=STD,
     tags=["strongly_regular_graphs", "spectral_graph_theory"])
node(id="ClP5", type="claim", name="Integrality of eigenvalue multiplicities", section=S2,
     statement=span("Clearly, both $f$ and $g$ must be integers.", "must be integers."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=[], conclusions=["both $f$ and $g$ must be integers"],
     tags=["strongly_regular_graphs", "feasibility"])
node(id="RP2", type="remark", name="Feasible parameters of strongly regular graphs", section=S2,
     statement=span("This together\nwith~\\eqref{par}", "for strongly regular graphs."),
     confidence=0.7, origin="external", origin_citation=STD,
     tags=["strongly_regular_graphs", "feasibility"])
node(id="DP4", type="definition", name="Vertex set V", section=S2,
     statement=span("Let $V$ be the set of vertices $\\Gamma$.", "vertices $\\Gamma$."),
     confidence=0.8, origin="external", origin_citation=STD, definiendum="$V$",
     tags=["strongly_regular_graphs"])
node(id="DP5", type="definition", name="Normalized centred columns of A - sI", section=S2,
     statement=span("Consider the columns $\\{y_i:", "i\\in V.\n$$"),
     confidence=0.8, origin="external", origin_citation=STD,
     definiendum=["$y_i$", "$x_i$", "$z_i$"],
     statement_short="$x_i$ is the normalized centred $i$-th column of $A-sI$.",
     tags=["strongly_regular_graphs", "euclidean_representation"])
node(id="ClP6", type="claim", name="The representation spans an f-dimensional space", section=S2,
     statement=span("Note that while the vectors $x_i$ lie in", "$f$-dimensional vector space."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["the vectors $x_i$ lie in $\\mathbb{R}^v$"],
     conclusions=["they span at most an $f$-dimensional vector space"],
     tags=["euclidean_representation"])
node(id="ClP7", type="claim", name="Inner products of the Euclidean representation of a strongly regular graph", section=S2,
     statement=span("By easy calculations", "\\end{equation}", after="$f$-dimensional vector space."),
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=[],
     conclusions=["\\langle x_i,x_j\\rangle= \\begin{cases}1, & \\mbox{if }i=j, \\\\ p, & \\mbox{if }i\\mbox{ and }j\\mbox{ are adjacent},\\\\ q, & \\mbox{otherwise}, \\end{cases}"],
     statement_short="The unit vectors $x_i$ have inner product $p$ for adjacent and $q$ for nonadjacent vertices, with $p,q$ explicit in $(v,k,\\lambda,\\mu)$ and $s$.",
     tags=["euclidean_representation", "two_distance_sets", "identity"])
node(id="EP6", type="equation", name="Inner product values p and q", section=S2,
     statement=fact("F10"), confidence=1.0, origin="external", origin_citation=STD,
     tags=["euclidean_representation"])
node(id="DP6", type="definition", name="Configuration Gamma_f", section=S2,
     statement=span("Denote by $\\Gamma_f$ the configuration", "$i\\in V$."),
     confidence=0.85, origin="external", origin_citation="Cameron 2004", definiendum="$\\Gamma_f$",
     tags=["euclidean_representation", "two_distance_sets"])
node(id="DP7", type="definition", name="Configuration Gamma_g", section=S2,
     statement=span("Similarly, we can define the configuration $\\Gamma_g$", "in $\\mathbb{R}^g$."),
     confidence=0.8, origin="external", origin_citation="Cameron 2004", definiendum="$\\Gamma_g$",
     tags=["euclidean_representation"])
node(id="RP3", type="remark", name="Gamma_f and Gamma_g are spherical 2-designs", section=S2,
     statement=span("The configurations $\\Gamma_f$ and $\\Gamma_g$ were also considered", "spherical $2$-designs."),
     confidence=0.75, origin="external", origin_citation="Cameron 2004",
     tags=["spherical_designs", "euclidean_representation"])

# ================= Section 3: Proofs =================
node(id="DP8", type="definition", name="Neighbours N(v) and non-neighbours N'(v)", section=S3,
     statement=span("For any vertex $v\\in V$ of a strongly regular graph", "N(v))$."),
     confidence=0.85, definiendum=["$N(v)$", "$N'(v)$"],
     tags=["strongly_regular_graphs"])

# ---- Proof of Theorem 1 ----
node(id="PP1", type="proof", name="Proof of Theorem 1", section=S3,
     statement=fact("F11"), confidence=0.9, proves="TP1",
     proof_strategy=["construction", "algebraic_manipulation"],
     statement_short="Take the spherical representation of $G_2(4)$; parts of smaller diameter are cliques, so it suffices to bound cliques by 5. The common neighbourhood of a triangle is the triangle-free co-Heawood graph (Theorem A).",
     tags=["strongly_regular_graphs", "clique_bound"])
node(id="TP7", type="theorem", name="Theorem A (subconstituents of G_2(4))", section=S3,
     statement=span("{\\bf Theorem A}", "\\end{itemize}\n}"),
     confidence=0.9, origin="external", origin_citation="Brouwer (graph descriptions)",
     assumptions=["$u\\in V$"],
     conclusions=["the subgraph of $\\Gamma$ induced on $N(u)$ is a strongly regular graph with parameters $(100,36,14,12)$ (the Hall-Janko graph)",
                  "The first subconstituent of the Hall-Janko graph is the $U_3(3)$ strongly regular graph with parameters $(36,14,4,6)$",
                  "The first subconstituent of $U_3(3)$ is a graph on $14$ vertices of regularity $4$ (the co-Heawood graph)",
                  "The co-Heawood graph has no triangles"],
     statement_short="Iterated first subconstituents of $G_2(4)$: Hall-Janko, then $U_3(3)$, then the triangle-free co-Heawood graph.",
     tags=["strongly_regular_graphs", "subconstituents"])
node(id="ClP8", type="claim", name="Hall-Janko graph is the first subconstituent of G_2(4)", section=S3,
     statement=span("For each $u\\in V$ the subgraph of $\\Gamma$", "first subconstituent of $\\Gamma$."),
     confidence=0.85, origin="external", origin_citation="Brouwer; Higman (folklore)",
     assumptions=["$u\\in V$"],
     conclusions=["the subgraph of $\\Gamma$ induced on $N(u)$ is a strongly regular graph with parameters $(100,36,14,12)$ (the Hall-Janko graph)"],
     tags=["strongly_regular_graphs", "subconstituents"])
node(id="ClP9", type="claim", name="U_3(3) graph is the first subconstituent of the Hall-Janko graph", section=S3,
     statement=span("The first subconstituent of the Hall-Janko graph", "$(36,14,4,6)$."),
     confidence=0.85, origin="external", origin_citation="Brouwer; Higman (folklore)",
     assumptions=[], conclusions=["The first subconstituent of the Hall-Janko graph is the $U_3(3)$ strongly regular graph with parameters $(36,14,4,6)$"],
     tags=["strongly_regular_graphs", "subconstituents"])
node(id="ClP10", type="claim", name="Co-Heawood graph is the first subconstituent of U_3(3)", section=S3,
     statement=span("The first subconstituent of $U_3(3)$", "(the co-Heawood graph)."),
     confidence=0.85, origin="external", origin_citation="Brouwer; Higman (folklore)",
     assumptions=[], conclusions=["The first subconstituent of $U_3(3)$ is a graph on $14$ vertices of regularity $4$ (the co-Heawood graph)"],
     tags=["strongly_regular_graphs", "subconstituents"])
node(id="ClP11", type="claim", name="The co-Heawood graph is triangle-free", section=S3,
     statement=span("The co-Heawood graph has no triangles.", "has no triangles."),
     confidence=0.85, origin="external", origin_citation="Brouwer; Bamberg, de Clerck & Durante 2011",
     assumptions=[], conclusions=["The co-Heawood graph has no triangles"],
     tags=["triangle_free"])
node(id="PP5", type="proof", name="Justification of Theorem A (i)-(iii)", section=S3,
     statement=span("Parts (i)-(iii) are folklore.", "and~\\cite{L})."),
     confidence=0.85, proves="ClP8", proof_strategy=["other"],
     statement_short="Cited: follows from Higman's theory of rank 3 permutation groups.",
     tags=["rank_3_groups"])
node(id="PP6", type="proof", name="Justification of Theorem A (iv)", section=S3,
     statement=span("Part (iv) follows from the fact", "see also~\\cite{BCD}."),
     confidence=0.85, proves="ClP11", proof_strategy=["direct"],
     statement_short="The co-Heawood graph sits inside the triangle-free Gewirtz graph $(56,10,0,2)$.",
     tags=["triangle_free"])
pp1_steps = [
    ("Spherical representation of G_2(4)", "substitute",
     span("We consider the configuration $\\Gamma_f$ of the well-known", "$q=-1/15$."),
     "Represent $G_2(4)$ on $S^{64}$: $f=65$, $p=1/5$, $q=-1/15$."),
    ("Parts of smaller diameter are cliques", "bound_estimate",
     span("Therefore the diameter of $\\Gamma_f$ is the distance between $x_i$", "largest clique in $\\Gamma$."),
     "The diameter is attained at nonadjacent pairs, so at least $v/m$ parts are needed."),
    ("Reduce to excluding 6-cliques", "setup",
     span("To prove Theorem 1 it is enough", "no $6$-clique."),
     "It suffices to show $G_2(4)$ has no 6-clique."),
    ("Quote Theorem A and its sources", "setup",
     span("We will use the following theorem consisting", "see also~\\cite{BCD}."),
     "Recall the subconstituent chain of $G_2(4)$ (Theorem A)."),
    ("Common neighbourhood of a triangle", "apply_lemma",
     span("Now, for vertices $u,v,w\\in V$ forming a triangle", "is the co-Heawood graph."),
     "By (i)-(iii), a triangle's common neighbourhood is the 14-vertex co-Heawood graph."),
    ("Cliques have size at most 5", "conclude",
     span("Therefore by (iv) the maximal cliques", "\\qed", after="is the co-Heawood graph."),
     "Triangle-freeness of co-Heawood bounds cliques by 5."),
]
for k, (nm, sub, st, short) in enumerate(pp1_steps, 1):
    node(id=f"PSP{k}", type="proof_step", name=nm, statement=st, statement_short=short,
         subclass=sub, parent_id="PP1", step_order=k, section=S3, confidence=0.75)

# ---- Proof of Theorem 2 ----
node(id="PP2", type="proof", name="Proof of Theorem 2", section=S3,
     statement=fact("F12"), confidence=0.9, proves="TP2",
     proof_strategy=["construction", "algebraic_manipulation"],
     statement_short="Spherical representation of the $Fi_{23}$ graph; bound its cliques by 23. A clique in the 693-vertex local graph $G$ has at most 21 vertices, since otherwise a sum of vectors of $\\bar G_f$ has negative norm.",
     tags=["strongly_regular_graphs", "clique_bound"])
node(id="TP8", type="theorem", name="Subconstituents of the Fi_23 graph", section=S3,
     statement=span("We will use the well-known fact (see~\\cite{P})", "$(693,180,51,45)$."),
     confidence=0.8, origin="external", origin_citation="Pasechnik 1994",
     assumptions=[],
     conclusions=["the first subconstituent of $\\Gamma$ is the strongly regular graph with parameters $(3510,693,180,126)$",
                  "the second subconstituent of $\\Gamma$ is the strongly regular graph $G$ with parameters $(693,180,51,45)$"],
     tags=["strongly_regular_graphs", "subconstituents"])
pp2_steps = [
    ("Spherical representation of Fi_23 graph", "substitute",
     span("Consider the configuration $\\Gamma_f$ of the $Fi_{23}$ graph", "$q=-1/80$."),
     "Represent the $Fi_{23}$ graph on $S^{781}$: $f=782$, $p=1/10$, $q=-1/80$."),
    ("Parts of smaller diameter are cliques", "bound_estimate",
     span("Hence, the diameter of $\\Gamma_f$ is the distance between nonadjacent vertices.", "largest clique in $\\Gamma$.", after="$q=-1/80$."),
     "At least $v/m$ parts are needed, $m$ the clique number."),
    ("Quote the subconstituents of Fi_23", "setup",
     span("We will use the well-known fact (see~\\cite{P})", "size of a clique in $G$."),
     "Recall the subconstituents of the $Fi_{23}$ graph and reduce to bounding cliques of $G$."),
    ("Representation of the complement of G", "substitute",
     span("To this end consider the complement graph", "$q=-1/20$."),
     "Pass to $\\bar G$ $(693,512,376,384)$: $f=440$, $p=1/64$, $q=-1/20$."),
    ("Cliques of G have size at most 21", "bound_estimate",
     span("Therefore, the size of a clique $K$ in $G$", "is of negative norm."),
     "A clique of 22 in $G$ would give a vector of negative norm in $\\bar G_f$."),
    ("Conclude the 1377 bound", "conclude",
     span("Thus, the size of a clique in $\\Gamma$ is not larger than $23$", "\\qed", after="is of negative norm."),
     "Cliques of $\\Gamma$ have size at most 23, so at least $31671/23=1377$ parts."),
]
base = len(pp1_steps)
for k, (nm, sub, st, short) in enumerate(pp2_steps, 1):
    node(id=f"PSP{base+k}", type="proof_step", name=nm, statement=st, statement_short=short,
         subclass=sub, parent_id="PP2", step_order=k, section=S3, confidence=0.75)

# ---- Proof of Corollary 1 ----
node(id="PP3", type="proof", name="Proof of Corollary 1", section=S3,
     statement=fact("F13"), confidence=0.9, proves="CP1",
     proof_strategy=["construction", "induction"],
     statement_short="Place $n$ rescaled copies of the Theorem 1 set in orthogonal blocks, add an apex at distance $\\sqrt2$, then repeatedly add a point at diameter distance in one more dimension. The key step is that all points lie on a common sphere of radius $R<1$.",
     tags=["two_distance_sets", "bound"])
pp3_steps = [
    ("Reduce to k = 0", "setup",
     span("Let us first prove~\\eqref{car1} for $k=0$.", "for $k=0$."),
     "First treat the case $k=0$."),
    ("Block coordinates of R^{66n}", "introduce_variable",
     span("Fix $n\\in\\mathbb{N}$ and put $m=66n$.", "$k=1,\\ldots, n$.", after="for $k=0$."),
     "Split $\\mathbb{R}^{66n}$ into $n$ blocks $\\mathbb{R}^{65}$ and $n$ extra coordinates."),
    ("Blocks of rescaled Theorem 1 vectors", "introduce_variable",
     span("Now we take the following set of unit vectors", "is a two-distance set consisting of $416n$ vectors."),
     "Define $v_{ik}$ from $x_i$; inner products are 1, 1/4 or 0, so $Y$ is a two-distance set of $416n$ vectors."),
    ("Apply Theorem 1 blockwise", "apply_lemma",
     span("Now, by Theorem~1, this set cannot be partitioned", "parts of smaller diameter.", after="consisting of $416n$ vectors."),
     "Each block needs 84 parts, so $Y$ needs $84n$."),
    ("Add an apex vector", "introduce_variable",
     span("Adding the vector\n$v$ which is at distance", "$b_2(m)\\ge 84n+1$."),
     "An apex at distance $\\sqrt2$ from all of $Y$ forces one more part: $b_2(66n)\\ge 84n+1$."),
    ("All points on a common small sphere", "algebraic_manipulation",
     span("Finally we note that all these $416n+1$ vectors", "=n(\\alpha-\\gamma)^2$)."),
     "The $416n+1$ points lie on a sphere of radius $R<1$ about $(0|\\gamma,\\ldots,\\gamma)$."),
    ("Add a point in one more dimension", "other",
     span("Hence we can add a new vector at the diameter distance", "on the sphere $S^{m}$."),
     "Lift to $\\mathbb{R}^{m+1}$ and add a point at distance $\\sqrt2$ from all, giving $b_2(m+1)\\ge 84n+2$."),
    ("Induct on k", "induction_step",
     span("Now inductive application of this procedure", "Lemma 9]{HR}."),
     "Repeating the step gives (1) for all $k$."),
    ("Same argument for (2)", "conclude",
     span("Similarly, Theorem 2 implies~\\eqref{car2}.", "\\qed", after="Lemma 9]{HR}."),
     "Same construction from Theorem 2 gives (2)."),
]
base += len(pp2_steps)
for k, (nm, sub, st, short) in enumerate(pp3_steps, 1):
    node(id=f"PSP{base+k}", type="proof_step", name=nm, statement=st, statement_short=short,
         subclass=sub, parent_id="PP3", step_order=k, section=S3, confidence=0.75)

# ---- Proof of Corollary 2 ----
node(id="PP4", type="proof", name="Proof of Corollary 2", section=S3,
     statement=fact("F14"), confidence=0.9, proves="CP2",
     proof_strategy=["construction", "direct"],
     statement_short="Restrict the $Fi_{23}$ configuration to common non-neighbourhoods of a vertex, an edge and a triangle, which lie in affine subspaces of codimension 1, 2, 3; divide their sizes by the clique bound 23.",
     tags=["two_distance_sets", "bound"])
pp4_steps = [
    ("Non-neighbours of a vertex", "bound_estimate",
     span("Let $\\Gamma$ be the $Fi_{23}$ graph.", "=1224$."),
     "28160 non-neighbours of $u$ lie in a hyperplane, giving $b_2(781)\\ge 1225$."),
    ("Common non-neighbours of an edge", "bound_estimate",
     span("Similarly, for adjacent vertices $u$ and $v$", "=1101$."),
     "25344 common non-neighbours of an edge lie in codimension 2, giving $b_2(780)\\ge 1102$."),
    ("Common non-neighbours of a triangle", "conclude",
     span("Finally, consider a subset $\\left", "\\qed", after="=1101$."),
     "23040 common non-neighbours of a triangle give $b_2(779)\\ge 1002$."),
]
base += len(pp3_steps)
for k, (nm, sub, st, short) in enumerate(pp4_steps, 1):
    node(id=f"PSP{base+k}", type="proof_step", name=nm, statement=st, statement_short=short,
         subclass=sub, parent_id="PP4", step_order=k, section=S3, confidence=0.75)

# ================= Edges =================
# Introduction
edge("DP1", "CnjP1", conf=0.85, basis="term")
edge("DP1", "TP3", conf=0.85, basis="term")
edge("DP1", "TP4", conf=0.85, basis="term")
edge("DP1", "RP1", conf=0.8, basis="term")
edge("DP1", "TP6", conf=0.85, basis="term")
edge("DP1", "DP2", conf=0.85, basis="term")         # "the Borsuk number for two-distance sets"
edge("DP1", "ClP1", conf=0.85, basis="term")        # b(65)
edge("CnjP1", "TP3", "resolves", 0.9, "named")      # "The conjecture was disproved by Kahn and Kalai"
edge("TP3", "TP4", conf=0.8, basis="named")         # "their construction implies"
edge("CnjP1", "RP1", conf=0.8, basis="inferred", mention=True)
edge("CnjP1", "TP5", conf=0.85, basis="named", mention=True)   # "Borsuk's conjecture is false"
edge("CnjP1", "OpenP1", conf=0.85, basis="named")   # "Borsuk's conjecture can be wrong even in dimension 4"
edge("CnjP1", "OpenP2", conf=0.85, basis="named")   # "if the Borsuk's conjecture is true for two-distance sets"
edge("OpenP2", "TP1", "resolves", 0.8, "inferred")  # abstract: "we answer Larman's question"
edge("CnjP1", "ClP1", "resolves", 0.65, "inferred") # dimension 65 counterexample
edge("TP1", "ClP1", conf=0.8, basis="inferred")     # "Hence" right after Theorem 1
edge("DP2", "ClP1", conf=0.85, basis="term")
edge("DP2", "CP1", conf=0.85, basis="term")
edge("DP2", "CP2", conf=0.85, basis="term")
edge("DP2", "PP3", conf=0.8, basis="term")
edge("DP2", "PP4", conf=0.8, basis="term")
# Section 2
edge("DP3", "ClP2", conf=0.85, basis="term")
edge("ClP2", "ClP3", conf=0.9, basis="named")       # "These conditions imply"
edge("DP3", "ClP4", conf=0.8, basis="term")
edge("ClP2", "ClP4", conf=0.7, basis="inferred")    # spectrum follows from the matrix identity
edge("ClP4", "ClP5", conf=0.85, basis="term")       # f and g
edge("DP3", "RP2", conf=0.85, basis="term")
edge("DP3", "DP4", conf=0.8, basis="term")
edge("ClP4", "DP5", conf=0.85, basis="term")        # s in A - sI
edge("ClP2", "DP5", conf=0.8, basis="term")         # A
edge("DP4", "DP5", conf=0.85, basis="term")         # V
edge("DP5", "ClP6", conf=0.85, basis="term")        # x_i
edge("ClP4", "ClP6", conf=0.8, basis="term")        # f
edge("DP5", "ClP7", conf=0.85, basis="term")
edge("ClP4", "ClP7", conf=0.8, basis="term")        # s in (5)
edge("DP5", "DP6", conf=0.85, basis="term")
edge("DP4", "DP6", conf=0.8, basis="term")
edge("ClP6", "DP6", conf=0.7, basis="inferred")     # Gamma_f lives in R^f
edge("ClP4", "DP7", conf=0.75, basis="term")        # R^g
edge("DP6", "RP3", conf=0.85, basis="term")
edge("DP7", "RP3", conf=0.85, basis="term")
# Section 3 definitions
edge("DP3", "DP8", conf=0.85, basis="term")
edge("DP4", "DP8", conf=0.85, basis="term")
edge("DP8", "TP7", conf=0.85, basis="term")         # N(u)
edge("DP8", "ClP8", conf=0.85, basis="term")
edge("DP4", "TP7", conf=0.8, basis="term")
edge("DP4", "ClP8", conf=0.8, basis="term")
edge("DP3", "TP7", conf=0.8, basis="term")
edge("DP3", "TP8", conf=0.8, basis="term")
# Theorem statements use the two-distance / Borsuk vocabulary of DP2 only via the term "parts of smaller diameter"
# Proof of Theorem 1
edge("DP6", "PP1", conf=0.85, basis="term")
edge("DP3", "PP1", conf=0.8, basis="term")
edge("ClP7", "PP1", conf=0.8, basis="term")         # p, q as inner products
edge("DP4", "PP1", conf=0.8, basis="term")
edge("DP8", "PP1", conf=0.85, basis="term")
edge("ClP8", "PSP5", conf=0.9, basis="named")       # "(i)-(iii) imply"
edge("ClP9", "PSP5", conf=0.9, basis="named")
edge("ClP10", "PSP5", conf=0.9, basis="named")
edge("ClP11", "PSP6", conf=0.9, basis="named")      # "by (iv)"
edge("PP5", "ClP8", "proves", 0.85, "named")
edge("PP5", "ClP9", "proves", 0.85, "named")
edge("PP5", "ClP10", "proves", 0.85, "named")
edge("PSP1", "PSP2", conf=0.75, basis="inferred")
edge("PSP2", "PSP3", conf=0.75, basis="inferred")
edge("PSP5", "PSP6", conf=0.75, basis="inferred")
edge("PSP3", "PSP6", conf=0.7, basis="inferred")
# Proof of Theorem 2
edge("DP6", "PP2", conf=0.85, basis="term")
edge("EP4", "PP2", conf=0.8, basis="inferred")      # f = 782, f = 440 computed by (4)
edge("EP6", "PP2", conf=0.8, basis="inferred")      # p, q computed by (5)
edge("ClP7", "PP2", conf=0.8, basis="term")
edge("DP3", "PP2", conf=0.8, basis="term")
edge("TP8", "PSP11", conf=0.85, basis="inferred")   # G defined by the fact
edge("TP8", "PSP12", conf=0.8, basis="inferred")    # clique of Gamma <= 2 + clique of G
edge("PSP7", "PSP8", conf=0.75, basis="inferred")
edge("PSP10", "PSP11", conf=0.8, basis="inferred")
edge("PSP11", "PSP12", conf=0.8, basis="inferred")
edge("PSP8", "PSP12", conf=0.75, basis="inferred")
# Proof of Corollary 1
edge("TP1", "PP3", conf=0.9, basis="named")         # "by Theorem 1", "such as in Theorem 1"
edge("TP2", "PP3", conf=0.9, basis="named")         # "Similarly, Theorem 2 implies"
edge("TP1", "PSP16", conf=0.9, basis="named")
edge("TP2", "PSP21", conf=0.9, basis="named")
edge("PSP15", "PSP16", conf=0.75, basis="inferred")
edge("PSP16", "PSP17", conf=0.75, basis="inferred")
edge("PSP17", "PSP18", conf=0.75, basis="inferred")
edge("PSP18", "PSP19", conf=0.75, basis="inferred")
edge("PSP19", "PSP20", conf=0.75, basis="inferred")
# Proof of Corollary 2
edge("TP2", "PP4", conf=0.8, basis="inferred")      # "using again the configuration from Theorem 2"
edge("PP2", "PP4", conf=0.7, basis="inferred")      # clique bound 23 established in the proof of Theorem 2
edge("DP6", "PP4", conf=0.85, basis="term")
edge("DP8", "PP4", conf=0.85, basis="term")
edge("DP4", "PP4", conf=0.8, basis="term")
edge("ClP7", "PP4", conf=0.75, basis="inferred")    # hyperplane <x_u,x> = -1/80 = q
edge("TP8", "PP4", conf=0.7, basis="inferred")      # lambda = 180 of the first subconstituent

graph = {
    "metadata": {
        "title": "On Borsuk's conjecture for two-distance sets",
        "arxiv_id": "1305.2584",
        "authors": ["Andriy V. Bondarenko"],
        "year": 2013,
        "annotator": "agent-extraction",
        "model": "claude-opus-5-5",
        "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "type_uncertain", "nodes": ["ClP4", "ClP7"],
             "note": "Both sentences assert standard facts and also introduce symbols ($r,s,f,g$; $p,q,\\beta$) used later; typed claim (content asserts a fact), with term edges to the nodes that use the symbols."},
            {"category": "type_uncertain", "nodes": ["TP7", "ClP8", "ClP9", "ClP10", "ClP11"],
             "note": "Theorem A is an external theorem stated inside the proof of Theorem 1; its four items are justified and used separately, so each is a nested claim, with the two justifying sentences as proof nodes."},
            {"category": "boundary_uncertain", "nodes": ["TP8", "PSP9"],
             "note": "The cited Fi_23 subconstituent fact is a Level-1 external theorem; the setup step around it also takes the next meta sentence so the step and the theorem do not share a span."},
            {"category": "not_extracted", "nodes": [],
             "note": "'Two-distance set' is used throughout but never defined in the paper, so it has no definition node. The convention sentence 'Thus for convenience we consider them to lie in R^f' and the motivation sentences of the introduction are left in no node."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes,
    "edges": edges,
}

report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
print("ERRORS", report["errors"])
summ = {k: v for k, v in report.items() if k not in ("warnings", "errors")}
print(json.dumps(summ, indent=1, default=str)[:3000])
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, len(graph["nodes"]), "nodes", len(graph["edges"]), "edges")
