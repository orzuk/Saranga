"""Build the SARANGA v7 extraction of OAI-165b, "The crossing number of complete graphs".

Node spans were chosen by reading the prepared source; this script only slices
them out of the latex_facts.py source, assembles the JSON and runs finalize()."""
import json, re, subprocess, sys, os, datetime
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/openai_165_harary_hill"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/openai_165_harary_hill.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_openai_165_harary_hill")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = sorted(facts["sections"], key=lambda s: s["start"])


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def _rx(snip):
    return r"\s*".join(re.escape(t) for t in snip.split())


def sp(start, end, lo=0):
    """Verbatim span from the first occurrence of `start` (at or after offset lo)
    through the end of the next occurrence of `end`. Returns (text, offset)."""
    m = re.compile(_rx(start)).search(SRC, lo)
    assert m, start
    m2 = re.compile(_rx(end)).search(SRC, m.start())
    assert m2, end
    return ws(SRC[m.start():m2.end()]), m.start()


def section_at(pos):
    sec = None
    for s in SECS:
        if s["inside"] is None and s["start"] <= pos:
            sec = s
    return f'{sec["number"]} {sec["title"]}' if sec else ""


nodes, edges = [], []
POS = {}


def node(pos, **kw):
    kw.setdefault("origin", "paper")
    kw["section"] = section_at(pos)
    POS[kw["id"]] = pos
    nodes.append(kw)
    return kw


def fnode(fid, **kw):
    f = F[fid]
    return node(f["start"], statement=ws(SRC[f["start"]:f["end"]]), **kw)


def pnode(start, end, lo=0, **kw):
    text, pos = sp(start, end, lo)
    return node(pos, statement=text, **kw)


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


def steps(parent, lo, items, conf=0.75):
    """items: (id, name, subclass, start, end, short[, children]) in order."""
    for k, it in enumerate(items, 1):
        sid, nm, sub, a, b, short = it[:6]
        st, pos = sp(a, b, lo)
        node(pos, id=sid, type="proof_step", name=nm, statement=st, statement_short=short,
             subclass=sub, parent_id=parent, step_order=k,
             confidence=0.95 if (a.startswith("\\emph{") and nm.startswith("Label")) else conf)
        if len(it) > 6:
            steps(sid, pos, it[6], conf)


def fix_label_conf(*ids):
    for n in nodes:
        if n["id"] in ids:
            n["confidence"] = 0.95


# ============================ Section 1 ============================
pnode("An ordinary plane drawing places", "or triple crossings.", id="DP1", type="definition",
      name="Ordinary plane drawing", confidence=0.85, origin="external",
      origin_citation="standard (uncited)", definiendum="ordinary plane drawing",
      differentia=["whose interiors avoid the vertices",
                   "Edge interiors meet at finitely many proper double crossings, with no tangencies, overlaps, or triple crossings"],
      statement_short="A drawing puts vertices at distinct points and edges as simple arcs avoiding vertices, meeting only in finitely many proper double crossings.",
      tags=["graph_drawing"])
pnode("Write \\(c(D)\\) for the number", "when two edges meet repeatedly.", id="DP2", type="definition",
      name="Crossing count c(D)", confidence=0.9, definiendum="$c(D)$",
      origin="external", origin_citation="standard (uncited)", tags=["crossing_number"])
pnode("The ordinary crossing number is", "\\min_D c(D). \\]", id="DP3", type="definition",
      name="Ordinary crossing number", confidence=0.9, definiendum="$\\operatorname{cr}(G)$",
      origin="external", origin_citation="standard (uncited)",
      statement_short="$\\operatorname{cr}(G)$ is the minimum of $c(D)$ over all drawings $D$ of $G$.",
      tags=["crossing_number"])
pnode("The complete graph $K_n$ has one edge", "of its $n$ vertices.", id="DP4", type="definition",
      name="Complete graph K_n", confidence=0.85, definiendum="$K_n$",
      origin="external", origin_citation="standard (uncited)", tags=["graph_theory"])
pnode("An explicit drawing gives an upper bound", "stated the conjectured complete-graph formula.",
      id="CnjP1", type="conjecture", name="Harary--Hill conjecture", confidence=0.7,
      origin="external", origin_citation="Harary & Hill 1963 (Hill's construction; Guy 1960)",
      assumptions=[], conclusions=["the conjectured complete-graph formula"],
      statement_short="Harary and Hill conjectured that no drawing of $K_n$ beats Hill's construction, i.e. that $\\operatorname{cr}(K_n)$ equals Hill's formula.",
      tags=["crossing_number", "complete_graph"])
pnode("Pan and Richter's computer-assisted proof", "~\\cite{PanRichter2007}.", id="TP2", type="theorem",
      name="cr(K_11)=100 and cr(K_12)=150 (Pan--Richter)", confidence=0.8, origin="external",
      origin_citation="Pan & Richter 2007",
      assumptions=[], conclusions=["$\\operatorname{cr}(K_{11})=100$", "$\\operatorname{cr}(K_{12})=150$"],
      tags=["crossing_number", "computer_assisted"])
pnode("Aichholzer subsequently reported", "~\\cite{Aichholzer2021}.", id="TP3", type="theorem",
      name="cr(K_13)=225 and cr(K_14)=315 (Aichholzer)", confidence=0.75, origin="external",
      origin_citation="Aichholzer 2021",
      assumptions=[], conclusions=["$\\operatorname{cr}(K_{13})=225$", "$\\operatorname{cr}(K_{14})=315$"],
      tags=["crossing_number", "computer_assisted"])
pnode("For general orders, de Klerk, Maharry", "~\\cite{deKlerkEtAl2006}.", id="TP4", type="theorem",
      name="Semidefinite asymptotic ratio 0.83 (de Klerk et al.)", confidence=0.75, origin="external",
      origin_citation="de Klerk, Maharry, Pasechnik, Richter, Salazar 2006",
      assumptions=["For general orders"],
      conclusions=["an asymptotic ratio of at least $0.83$ to the conjectured value"],
      tags=["crossing_number", "semidefinite_programming", "asymptotic"])
pnode("Balogh, Lidick\\'y, and Salazar later proved", "{BaloghLidickySalazar2019}.", id="TP5",
      type="theorem", name="Flag-algebra asymptotic ratio 0.98559895 (Balogh--Lidicky--Salazar)",
      confidence=0.75, origin="external", origin_citation="Balogh, Lidicky, Salazar 2019, Theorem 1",
      assumptions=[], conclusions=["this ratio has limit greater than $0.98559895$"],
      tags=["crossing_number", "flag_algebras", "asymptotic"])
pnode("A two-page drawing places all vertices on a line", "half-planes it bounds.", id="DP5",
      type="definition", name="Two-page drawing", confidence=0.85, origin="external",
      origin_citation="standard (uncited)", definiendum="two-page drawing",
      genus="drawing", differentia=["places all vertices on a line",
                                    "each edge in one of the two half-planes it bounds"],
      tags=["graph_drawing", "book_drawing"])
pnode("Two-page constructions also attain", "~\\cite{AbregoEtAl2013}.", id="TP6", type="theorem",
      name="Two-page crossing number of K_n (Abrego et al.)", confidence=0.7, origin="external",
      origin_citation="Abrego, Aichholzer, Fernandez-Merchant, Ramos, Salazar 2013",
      assumptions=[], conclusions=["their exact optimum was proved"],
      statement_short="Two-page drawings of $K_n$ attain Hill's bound and this is optimal among two-page drawings.",
      tags=["crossing_number", "book_drawing"])
pnode("Their subsequent shellability criterion", "containing the fixed one.", id="DP6",
      type="definition", name="Shellable drawing (shellability criterion)", confidence=0.7,
      origin="external", origin_citation="Abrego et al. 2014 (shellable drawings)",
      definiendum="shellability criterion",
      statement_short="A shelling: an ordered vertex set and fixed region such that each consecutive subsequence's end vertices bound the region containing the fixed one after deletion.",
      tags=["graph_drawing"])
pnode("A shelling of at least $n/2$ vertices suffices", "for the conjectured lower bound.", id="TP7",
      type="theorem", name="Shellable drawings satisfy the Harary--Hill bound", confidence=0.7,
      origin="external", origin_citation="Abrego et al. 2014 (shellable drawings)",
      assumptions=["A shelling of at least $n/2$ vertices"],
      conclusions=["suffices for the conjectured lower bound"], tags=["crossing_number"])
pnode("Streltsova and Wagner proved the bound", "{StreltsovaWagner2025}.", id="TP8", type="theorem",
      name="Harary--Hill bound for spherical geodesic drawings (Streltsova--Wagner)", confidence=0.75,
      origin="external", origin_citation="Streltsova & Wagner 2025, Theorem 4",
      assumptions=["vertices in general position on the sphere joined by shortest geodesic arcs"],
      conclusions=["the bound"], tags=["crossing_number", "geometric_drawing"])
pnode("Hebbar and Mangam also claimed", "requires a lower-bound argument.", id="RP1", type="remark",
      name="Hebbar--Mangam claim gives only upper bounds", confidence=0.7,
      statement_short="Hebbar and Mangam claimed the formulas by counting crossings of constructed drawings, which only yields upper bounds.",
      tags=["literature"])

fnode("F1", id="TP1", type="theorem", name="Harary--Hill formula: cr(K_n)=Z(n)", confidence=1.0,
      main=True,
      assumptions=["every integer \\(n\\ge3\\)"],
      conclusions=["\\operatorname{cr}(K_n)=Z(n):= \\frac14\\left\\lfloor\\frac n2\\right\\rfloor \\left\\lfloor\\frac{n-1}2\\right\\rfloor \\left\\lfloor\\frac{n-2}2\\right\\rfloor \\left\\lfloor\\frac{n-3}2\\right\\rfloor."],
      also_stated_at=[sp("for every positive integer $n$,", "\\left\\lfloor\\frac{n-3}{2}\\right\\rfloor. \\]")[0]],
      statement_short="The crossing number of $K_n$ equals $Z(n)=\\frac14\\lfloor\\frac n2\\rfloor\\lfloor\\frac{n-1}2\\rfloor\\lfloor\\frac{n-2}2\\rfloor\\lfloor\\frac{n-3}2\\rfloor$ for all $n\\ge3$.",
      tags=["crossing_number", "complete_graph", "harary_hill"])
pnode("The cases \\(n=1,2\\) have crossing-free drawings", "floor product is zero.", id="ClP1",
      type="claim", name="Trivial cases n=1,2", confidence=0.7, rigor="semi_formal",
      assumptions=["The cases \\(n=1,2\\)"],
      conclusions=["have crossing-free drawings and the same floor product is zero"],
      tags=["crossing_number"])
fnode("F2", id="EP1", type="equation", name="Parity form of Z(n)", confidence=1.0,
      statement_short="$Z(2s+1)=\\binom s2^2$ and $Z(2s)=s(s-1)^2(s-2)/4$.", tags=["identity"])

# ============================ Section 2 ============================
pnode("By Lemma~\\ref{lem:normalization}, a minimum drawing", "drawing \\emph{normalized}.",
      id="DP7", type="definition", name="Normalized drawing", confidence=0.9,
      definiendum="normalized", genus="a minimum drawing",
      differentia=["polygonal", "straight near every vertex and crossing",
                   "without crossings between adjacent edges"],
      statement_short="A normalized drawing: a minimum drawing that is polygonal, straight near vertices and crossings, with no adjacent-edge crossings.",
      tags=["graph_drawing"])
pnode("Fix one orientation of each edge", "negates the edge vector.", id="DP8", type="definition",
      name="Real edge space", confidence=0.75, origin="external", origin_citation="standard (uncited)",
      definiendum="real edge space",
      differentia=["has those oriented edges as a basis"], tags=["chain_complex"])
pnode("For \\(K_n\\) we write \\([ip]\\)", "and \\([ii]=0\\).", id="DP9", type="definition",
      name="Oriented edge notation [ip]", confidence=0.9, definiendum="$[ip]$", tags=["chain_complex"])
pnode("The boundary map is", "with the vertex symbols as a basis.", id="DP10", type="definition",
      name="Boundary map", confidence=0.85, origin="external", origin_citation="standard (uncited)",
      definiendum="$\\partial$", tags=["chain_complex"])
pnode("A \\emph{cycle} is a chain", "in \\(\\ker\\partial\\).", id="DP11", type="definition",
      name="Cycle (chain in ker boundary)", confidence=0.9, origin="external",
      origin_citation="standard (uncited)", definiendum="cycle", genus="chain",
      differentia=["in \\(\\ker\\partial\\)"], tags=["chain_complex"])
pnode("Let \\(I(e,f)\\) be the sum of the signs", "Set \\(I(e,e)=0\\).", id="DP12", type="definition",
      name="Signed intersection count I(e,f)", confidence=0.85, definiendum="$I(e,f)$",
      statement_short="$I(e,f)$ sums the orientation signs of the interior crossings of two oriented edges; $I(e,e)=0$.",
      tags=["crossing_number", "intersection_form"])
pnode("At each vertex \\(w\\), choose a gap", "e\\text{ points into }w. \\end{cases} \\]", id="DP13",
      type="definition", name="Rotation comparison T_w and orientation sign sigma", confidence=0.8,
      definiendum=["$T_w(e,f)$", "$\\sigma_{we}$"],
      statement_short="$T_w(e,f)=\\pm1$ records which of two edges at $w$ comes first counterclockwise from a gap; $\\sigma_{we}=\\pm1$ records whether $e$ leaves or enters $w$.",
      tags=["rotation_system"])
pnode("Define a bilinear form by its values on basis edges:", "\\end{equation}", id="DP14",
      type="definition", name="Corrected intersection form J", confidence=0.9, definiendum="$J$",
      genus="bilinear form",
      statement_short="$J(e,f)$ is the signed crossing count plus half the rotation comparisons at shared endpoints, weighted by orientation signs.",
      tags=["intersection_form"])
fnode("F3", id="EP2", type="equation", name="Definition of J", confidence=1.0, tags=["intersection_form"])
pnode("It is skew-symmetric.", "consistent with reversing either edge.", id="ClP2", type="claim",
      name="J is skew-symmetric and orientation-consistent", confidence=0.7, rigor="semi_formal",
      assumptions=[], conclusions=["It is skew-symmetric.",
                                   "make its bilinear extension consistent with reversing either edge"],
      tags=["intersection_form"])
fnode("F4", id="LP1", type="lemma", name="Cycle pairing", confidence=1.0, origin="external",
      origin_citation="OpenAI bipartite companion paper, Lemma 3.1",
      assumptions=["any two cycles \\(z,z'\\)"], conclusions=["\\(J(z,z')=0\\)"],
      statement_short="The corrected intersection form $J$ vanishes on every pair of cycles.",
      tags=["intersection_form", "identity", "topological"])
fnode("F5", id="PP1", type="proof", name="Proof of the cycle pairing", confidence=1.0,
      proof_strategy=["geometric", "construction"],
      statement_short="Reduce to simple cycles, push them off each other into closed polygonal walks, and average two shifts. Key step: two closed transverse walks have total signed intersection zero (coning to a point).",
      tags=["topological"])
fnode("F6", id="EP3", type="equation", name="Chord intersection formula", confidence=1.0,
      statement_short="Signed intersection of two disk chords as half a sum of endpoint coefficients times boundary-order comparisons.",
      tags=["intersection_form"])
lo = F["F5"]["start"]
steps("PP1", lo, [
    ("PSP1", "Reduction to simple cycles and plan", "setup",
     "The following argument also appears", "as we prove at the end of the argument.",
     "Reduce to two oriented simple cycles and outline the push-off argument.", [
         ("PSP2", "Reduce to simple graph cycles", "setup",
          "The following argument also appears", "to treat two oriented simple graph cycles.",
          "Cycles are spanned by signed simple cycles, so it suffices to treat two simple cycles."),
         ("PSP3", "Plan: replace cycles by closed walks", "setup",
          "We will replace the first cycle", "as we prove at the end of the argument.",
          "Replace the cycles by closed polygonal walks whose averaged intersection count is $J(z,z')$."),
     ]),
    ("PSP4", "Label: The local contribution", "other",
     "\\emph{The local contribution.}", "shared-spoke averaging used below.",
     "Signed intersection of two chords of a disk via boundary-order comparisons.", [
         ("PSP5", "Chord formula", "introduce_variable",
          "\\emph{The local contribution.}", "T(u,v). \\end{equation}",
          "Two oriented chords of a disk; express their signed intersection by Equation (chord)."),
         ("PSP6", "Cut independence", "other",
          "Moving the cut past one endpoint", "which is zero.",
          "Moving the cut changes the sum by a multiple of a zero endpoint total."),
         ("PSP7", "Check against intersection signs", "conclude",
          "Cutting just before the start of", "shared-spoke averaging used below.",
          "With the cut before the start of $C$ the formula gives exactly the crossing sign."),
     ]),
    ("PSP8", "Label: Separating shared tracks", "introduce_variable",
     "\\emph{Separating shared tracks.}", "whose average remains zero.",
     "Build walk $\\gamma$ and shifted walks $\\eta_\\pm$, then compute exterior and vertex contributions.", [
         ("PSP9", "Construct gamma", "introduce_variable",
          "\\emph{Separating shared tracks.}", "obtaining a closed polygonal walk \\(\\gamma\\).",
          "Replace the first cycle's passage through each vertex disk by a chord: walk $\\gamma$."),
         ("PSP10", "Construct eta_plus and eta_minus", "introduce_variable",
          "Construct two versions", "use the other component for a right shift.",
          "Shift the second cycle left or right, handling crossings and bends locally."),
         ("PSP11", "Small shift adds no intersections", "bound_estimate",
          "The distinct truncated stretches", "can be removed.",
          "Compactness gives a small common shift with only transverse, intended intersections."),
         ("PSP12", "Exterior count", "algebraic_manipulation",
          "In either version the signed intersection count", "when both cycles use both edges.",
          "Outside vertex disks the count is $\\sum z_e z'_f I(e,f)$, also for shared tracks."),
         ("PSP13", "Vertex contribution", "algebraic_manipulation",
          "In a common vertex disk the first chord", "whose average remains zero.",
          "By Equation (chord), averaging the two shifts gives the $\\frac12\\sigma\\sigma T_w$ correction."),
     ]),
    ("PSP14", "Label: Total signed intersection", "conclude",
     "\\emph{Total signed intersection.}", "proving the lemma.",
     "Closed walks have zero total signed intersection; combine to get $J(z,z')=0$.", [
         ("PSP15", "Closed walks have zero total intersection", "other",
          "\\emph{Total signed intersection.}", "counted by traversals.",
          "State: two transverse closed polygonal walks have total signed intersection zero."),
         ("PSP16", "Coning argument", "other",
          "To see this without a simplicity assumption", "This proves the assertion.",
          "Cone each segment to a generic point; triangle boundaries have zero intersection and cone sides cancel."),
         ("PSP17", "Conclude J(z,z')=0", "conclude",
          "Apply it to \\((\\gamma,\\eta_+)\\)", "proving the lemma.",
          "Average the two zero counts; they equal $J(z,z')$."),
     ]),
])
fix_label_conf("PSP1", "PSP4", "PSP5", "PSP8", "PSP9", "PSP14", "PSP15")
for n in nodes:
    if n["id"] in ("PSP1", "PSP2", "PSP3", "PSP6", "PSP7", "PSP10", "PSP11", "PSP12", "PSP13", "PSP16", "PSP17"):
        n["confidence"] = 0.75

# ============================ Section 3 ============================
pnode("For nonnegative integers \\(a,b\\), let \\(\\mathcal P_{a,b}\\)", "of degrees at most \\(a,b\\) separately.",
      id="DP15", type="definition", name="Bidegree polynomial space P_{a,b}", confidence=0.9,
      definiendum="$\\mathcal P_{a,b}$", genus="real polynomials in \\(u,v\\)",
      differentia=["of degrees at most \\(a,b\\) separately"], tags=["polynomials"])
fnode("F7", id="LP2", type="lemma", name="Interpolation weights", confidence=1.0, origin="external",
      origin_citation="standard (classical Lagrange interpolation weights; cf. Berrut & Trefethen 2004)",
      assumptions=["distinct real nodes \\(u_1,\\ldots,u_N\\)", "\\(G(t)=\\prod_{p=1}^{N}(t-u_p)\\)",
                   "\\deg A\\le N-2"],
      conclusions=["\\sum_{p=1}^{N}\\frac{A(u_p)}{G'(u_p)}=0"],
      statement_short="The Lagrange weights $1/G'(u_p)$ annihilate every polynomial of degree at most $N-2$.",
      tags=["interpolation", "identity"])
fnode("F8", id="PP2", type="proof", name="Proof of the interpolation weights lemma", confidence=1.0,
      proof_strategy=["algebraic_manipulation"],
      statement_short="Compare the $t^{N-1}$ coefficients in the Lagrange interpolation formula.",
      tags=["interpolation"])
fnode("F9", id="LP3", type="lemma", name="Two-triangle interpolation", confidence=1.0,
      assumptions=["\\(s\\ge2\\)", "\\(u_1,\\ldots,u_{2s}\\) be distinct real numbers"],
      conclusions=["Evaluation at \\((u_p,u_q)\\), \\((p,q)\\in L_s\\), is an isomorphism from each of \\(\\mathcal P_{s-1,s-2}\\) and \\(\\mathcal P_{s-2,s-1}\\) onto \\(\\mathbb R^{L_s}\\)."],
      statement_short="Evaluation on the two-triangle pattern $L_s$ is an isomorphism from both $\\mathcal P_{s-1,s-2}$ and $\\mathcal P_{s-2,s-1}$ onto $\\mathbb R^{L_s}$.",
      tags=["interpolation", "polynomials"])
fnode("F10", id="PP3", type="proof", name="Proof of two-triangle interpolation", confidence=1.0,
      proof_strategy=["induction"],
      statement_short="Induction on $s$, alternating the two degree rectangles: vanishing rows (or columns) give two linear factors, and the quotient lies on $L_{s-1}$.",
      tags=["interpolation"])
lo = F["F10"]["start"]
steps("PP3", lo, [
    ("PSP18", "Reduce to injectivity", "setup", "Both spaces and the target", "simultaneously for the two spaces.",
     "Equal dimensions $s(s-1)$: it suffices to prove injectivity."),
    ("PSP19", "Base case s=2", "induction_step", "For \\(s=2\\), the two points", "in either one variable.",
     "For $s=2$ two points with distinct coordinates determine an affine polynomial."),
    ("PSP20", "Inductive step for P_{s-1,s-2}", "induction_step", "For larger \\(s\\), let", "gives \\(R=0\\).",
     "Rows $s,s+1$ force two factors; the quotient vanishes on $L_{s-1}$, zero by induction.", [
         ("PSP21", "Two rows vanish", "bound_estimate", "For larger \\(s\\), let", "vanish identically.",
          "Each of rows $s,s+1$ has $s-1$ points, so $P$ vanishes on them."),
         ("PSP22", "Factor out the rows", "algebraic_manipulation", "It follows that", "R\\in\\mathcal P_{s-3,s-2}. \\]",
          "$P=(u-u_s)(u-u_{s+1})R$."),
         ("PSP23", "Apply induction hypothesis", "induction_step", "Remove those two indices", "gives \\(R=0\\).",
          "The remaining pattern is $L_{s-1}$; the induction hypothesis gives $R=0$."),
     ]),
    ("PSP24", "Inductive step for P_{s-2,s-1}", "induction_step", "For \\(P\\in\\mathcal P_{s-2,s-1}\\), use instead",
     "This proves both assertions.", "Symmetric argument with columns $q=1,2s$."),
])
fnode("F11", id="EP4", type="equation", name="Order pairing M", confidence=1.0, tags=["bilinear_form"])
pnode("Fix any linear order of the \\(2s\\) nodes", "0,&p=q. \\end{cases} \\]", id="DP16",
      type="definition", name="Order sign S(p,q)", confidence=0.85, definiendum="$S(p,q)$",
      statement_short="$S(p,q)=\\pm\\frac12$ according to which node precedes in a fixed linear order; $0$ on the diagonal.",
      tags=["order"])
pnode("Using the polynomial \\(G\\) from Lemma~\\ref{lem:weights}, define", "\\end{equation}",
      id="DP17", type="definition", name="Order pairing M(A,B)", confidence=0.9, definiendum="$M(A,B)$",
      genus="pairing", statement_short="$M(A,B)$ sums $S(p,q)(u_p-u_q)A B$ over node pairs with Lagrange weights $1/(G'(u_p)G'(u_q))$.",
      tags=["bilinear_form", "interpolation"])
fnode("F12", id="LP4", type="lemma", name="Order detection", confidence=1.0,
      assumptions=["A\\in\\mathcal P_{s-2,s-2},\\quad M(A,B)=0\\ \\text{for every }B\\in\\mathcal P_{s-1,s-1}"],
      conclusions=["The pairing \\(M\\) on \\(\\mathcal P_{s-1,s-2}\\times\\mathcal P_{s-2,s-1}\\) is nonsingular.", "A=0"],
      parts=[{"assumptions": [], "conclusions": ["The pairing \\(M\\) on \\(\\mathcal P_{s-1,s-2}\\times\\mathcal P_{s-2,s-1}\\) is nonsingular."]},
             {"assumptions": ["A\\in\\mathcal P_{s-2,s-2},\\quad M(A,B)=0\\ \\text{for every }B\\in\\mathcal P_{s-1,s-1}"],
              "conclusions": ["A=0"]}],
      statement_short="The order pairing $M$ is nonsingular; hence an $A\\in\\mathcal P_{s-2,s-2}$ pairing to zero with all of $\\mathcal P_{s-1,s-1}$ is zero.",
      tags=["interpolation", "nondegeneracy"])
fnode("F13", id="EP5", type="equation", name="Detector implication", confidence=1.0, tags=["nondegeneracy"])
fnode("F14", id="PP4", type="proof", name="Proof of order detection", confidence=1.0,
      proof_strategy=["algebraic_manipulation"],
      statement_short="Row/column changes of $S$ do not affect $M$ (interpolation weights), so $S$ may be replaced by a kernel supported on $L_s$; two-triangle interpolation then diagonalizes $M$.",
      tags=["interpolation"])
lo = F["F14"]["start"]
steps("PP4", lo, [
    ("PSP25", "Row and column terms do not matter", "apply_lemma", "Let \\(A\\in\\mathcal P_{s-1,s-2}\\)",
     "because \\(u_p-u_q=0\\) there.", "Degree count plus interpolation weights: adding row/column terms to $S$ leaves $M$ unchanged."),
    ("PSP26", "Replace S by K on L_s", "algebraic_manipulation", "Relabel the nodes in their prescribed order",
     "A(u_p,u_q)B(u_p,u_q). \\]", "Relabel by the order and replace $S$ by $K$, supported on $L_s$."),
    ("PSP27", "Diagonal in evaluation coordinates", "apply_lemma", "Every displayed weight is nonzero.",
     "so it is nonsingular.", "By two-triangle interpolation $M$ is diagonal with nonzero entries, hence nonsingular."),
    ("PSP28", "Consequence for P_{s-2,s-2}", "conclude", "For the consequence, the smaller space",
     "Nonsingularity forces \\(A=0\\).", "Restrict to the smaller space and larger test space."),
])

# ============================ Section 4 ============================
pnode("Assume first that \\(n=2s+1\\ge5\\).", "Assume first that \\(n=2s+1\\ge5\\).", id="AssumP1",
      type="assumption", name="Odd order n=2s+1>=5", confidence=0.8, tags=["parity"])
pnode("Fix a normalized minimum drawing, label its vertices", "as in Equation~\\eqref{eq:J}.", id="DP18",
      type="definition", name="Fixed normalized minimum drawing with its form J", confidence=0.7,
      definiendum="a normalized minimum drawing", tags=["graph_drawing"])
pnode("Choose distinct real labels \\(t_1,\\ldots,t_n\\)", "w_i=\\frac1{F'(t_i)}. \\]", id="DP19",
      type="definition", name="Node labels t_i and weights w_i", confidence=0.85,
      definiendum=["$t_i$", "$F(t)$", "$w_i$"],
      statement_short="Distinct real labels $t_i$ for the vertices, $F(t)=\\prod(t-t_i)$ and Lagrange weights $w_i=1/F'(t_i)$.",
      tags=["interpolation"])
fnode("F15", id="LP5", type="lemma", name="Polynomial cycle tests", confidence=1.0,
      assumptions=["every polynomial \\(H(x,u,y,v)\\) of degree at most \\(n-2\\) separately in each variable"],
      conclusions=["\\sum_{i,p,k,q} J([ip],[kq])w_iw_pw_kw_q H(t_i,t_p,t_k,t_q)=0."],
      statement_short="Weighted by Lagrange weights, $J$ on pairs of edges annihilates every test polynomial of degree at most $n-2$ in each variable.",
      tags=["intersection_form", "interpolation", "identity"])
fnode("F16", id="EP6", type="equation", name="Polynomial cycle test identity", confidence=1.0, tags=["identity"])
fnode("F17", id="PP5", type="proof", name="Proof of polynomial cycle tests", confidence=1.0,
      proof_strategy=["direct"],
      statement_short="Weighted monomial chains are cycles by the interpolation weights lemma; apply the cycle pairing and linearity.",
      tags=["intersection_form"])
lo = F["F17"]["start"]
steps("PP5", lo, [
    ("PSP29", "Weighted monomial chains are cycles", "apply_lemma", "For exponents \\(a,b\\le n-2\\), the chain",
     "by Lemma~\\ref{lem:weights}.", "$z_{a,b}=\\sum w_iw_pt_i^at_p^b[ip]$ has zero boundary."),
    ("PSP30", "Monomial case via cycle pairing", "apply_lemma", "For a monomial", "by Lemma~\\ref{lem:cycles}.",
     "For a monomial $H$ the identity is $J(z_{a,b},z_{c,h})=0$."),
    ("PSP31", "Linearity", "conclude", "Linearity gives the result.", "Linearity gives the result.",
     "Extend from monomials by linearity."),
])
pnode("Let \\(\\mathcal T\\) be the set of", "nonzero signed crossing count \\(J\\).", id="DP20",
      type="definition", name="Support set T of independent edge pairs", confidence=0.9,
      definiendum="$\\mathcal T$", genus="\\emph{ordered pairs of undirected edges}",
      differentia=["that have no common endpoint", "have nonzero signed crossing count \\(J\\)"],
      tags=["crossing_number"])
fnode("F18", id="EP7", type="equation", name="Support lower bound c(D) >= |T|/2", confidence=1.0,
      tags=["bound"])
pnode("Let \\(\\mathcal S\\) be the space of polynomials", "is \\emph{not} imposed.", id="DP21",
      type="definition", name="Doubly symmetric polynomial space S", confidence=0.9,
      definiendum="$\\mathcal S$", genus="the space of polynomials \\(P(x,u,y,v)\\)",
      differentia=["degree at most \\(s-2\\) separately in each variable",
                   "symmetric within \\((x,u)\\) and within \\((y,v)\\)"],
      statement_short="$\\mathcal S$: polynomials in $x,u,y,v$ of degree at most $s-2$ in each, symmetric in $(x,u)$ and in $(y,v)$ separately.",
      tags=["polynomials", "symmetric_polynomials"])
pnode("A symmetric polynomial in one pair has a basis", "\\end{equation}", id="ClP3", type="claim",
      name="Dimension of S", confidence=0.75,
      assumptions=[], conclusions=["\\dim\\mathcal S=\\binom{s}{2}^{\\!2}."],
      tags=["dimension", "symmetric_polynomials"])
fnode("F19", id="EP8", type="equation", name="dim S = binom(s,2)^2", confidence=1.0, tags=["dimension"])
pnode("The evaluation map \\[ E:", "by the two within-pair symmetries.", id="DP22", type="definition",
      name="Evaluation map E", confidence=0.85, definiendum="$E$", genus="evaluation map",
      statement_short="$E$ evaluates $P\\in\\mathcal S$ at the labels of the endpoints of each supported edge pair.",
      tags=["evaluation"])
fnode("F20", id="LP6", type="lemma", name="Injectivity", confidence=1.0,
      assumptions=[], conclusions=["The map \\(E\\) is injective."], tags=["injectivity", "polynomials"])
fnode("F21", id="PP6", type="proof", name="Proof of injectivity", confidence=1.0,
      proof_strategy=["minimal_counterexample", "contradiction"],
      statement_short="Localize the cycle test at a shared endpoint to make $P(x,u,x,v)$ vanish via the order detector, then divide out the four collision factors and descend in degree. Key step: choosing $H$ so only same-start edge pairs survive.",
      tags=["polynomials", "interpolation"])
fnode("F22", id="EP9", type="equation", name="Localizing test polynomial", confidence=1.0, tags=["interpolation"])
fnode("F23", id="EP10", type="equation", name="Localized vertex identity", confidence=1.0, tags=["identity"])
fnode("F24", id="EP11", type="equation", name="Collision product C", confidence=1.0, tags=["polynomials"])
lo = F["F21"]["start"]
steps("PP6", lo, [
    ("PSP32", "Suppose E(P)=0", "setup", "Suppose \\(E(P)=0\\).", "to descend in degree.",
     "Assume $E(P)=0$; plan: vanish at shared endpoints, then factor and descend."),
    ("PSP33", "Label: Localizing at a shared endpoint", "apply_lemma", "\\emph{Localizing at a shared endpoint.}",
     "\\quad\\text{for every }i. \\]", "Use a special test polynomial so that only edge pairs sharing a start survive; the order detector gives $P(t_i,u,t_i,v)=0$.", [
         ("PSP34", "Choose the test polynomial H", "introduce_variable", "\\emph{Localizing at a shared endpoint.}",
          "therefore at most \\(2s-1=n-2\\).", "Take $H$ as in (localtest); degrees stay at most $n-2$."),
         ("PSP35", "Only i=k terms survive", "algebraic_manipulation", "Independent-edge terms vanish",
          "\\end{equation}", "Coincidences are killed by the weight; adjacent pairs give $S_i$, reducing (test) to (local)."),
         ("PSP36", "Separate the vertices", "other", "For each fixed \\(B\\), products",
          "zero at all other nodes.", "Products $UV$ interpolate arbitrary values, so each inner sum vanishes."),
         ("PSP37", "Apply the order detector", "apply_lemma", "For each \\(i\\), the inner sum is the order pairing",
          "\\quad\\text{for every }i. \\]", "Each inner sum is the order pairing; Lemma (detector) gives $P(t_i,u,t_i,v)=0$."),
     ]),
    ("PSP38", "Label: Dividing the collision factors", "conclude", "\\emph{Dividing the collision factors.}",
     "This contradicts the minimal choice of \\(P\\).", "Divisibility by $C$ and a minimal-degree descent give a contradiction.", [
         ("PSP39", "x-y divides P", "bound_estimate", "\\emph{Dividing the collision factors.}",
          "Hence \\(x-y\\) divides \\(P\\).", "$P(x,u,x,v)$ has degree $<n$ in $x$ and $n$ roots, so it vanishes."),
         ("PSP40", "C divides P", "algebraic_manipulation", "The two within-pair symmetries imply",
          "\\end{equation}", "Symmetry gives the other three factors; distinct primes give divisibility by $C$."),
         ("PSP41", "Degrees at least two", "other", "We have proved that \\(C\\) divides every",
          "to be at least two.", "Every kernel element is divisible by $C$."),
         ("PSP42", "Minimal-degree contradiction", "contradiction_setup", "If the kernel contains a nonzero polynomial",
          "This contradicts the minimal choice of \\(P\\).", "$P=CR$ with $R\\in\\mathcal S$ in the kernel of smaller degree: contradiction."),
     ]),
])
fix_label_conf("PSP33", "PSP34", "PSP38", "PSP39")
fnode("F25", id="PrP1", type="proposition", name="Odd lower bound", confidence=1.0, main=True,
      assumptions=["Every normalized minimum drawing of \\(K_{2s+1}\\)", "\\(s\\ge2\\)"],
      conclusions=["has at least \\(\\binom{s}{2}^{2}\\) crossings"],
      statement_short="A normalized minimum drawing of $K_{2s+1}$ has at least $\\binom s2^2$ crossings.",
      tags=["crossing_number", "lower_bound", "bound"])
fnode("F26", id="PP7", type="proof", name="Proof of the odd lower bound", confidence=1.0,
      proof_strategy=["algebraic_manipulation", "direct"],
      statement_short="Apply the cycle tests to $PQ\\Delta$: the evaluation image is totally isotropic for a nondegenerate diagonal form. Key step: isotropy plus injectivity give $|\\mathcal T|\\ge 2\\dim\\mathcal S$.",
      tags=["linear_algebra", "isotropic_subspace"])
lo = F["F26"]["start"]
steps("PP7", lo, [
    ("PSP43", "Apply cycle tests to PQ Delta", "apply_lemma", "Define the full difference product",
     "every common endpoint kills \\(\\Delta\\).", "With $\\Delta$ the six-difference product, Lemma (tests) applies to $PQ\\Delta$, supported on $\\mathcal T$."),
    ("PSP44", "Diagonal form on R^T", "algebraic_manipulation", "Fix representative orientations",
     "this does not destroy nondegeneracy.", "Orientation choices contribute equally; get a nondegenerate symmetric diagonal form with $E(\\mathcal S)$ isotropic."),
    ("PSP45", "Isotropic dimension bound", "bound_estimate", "The image \\(W=E(\\mathcal S)\\) is contained",
     "\\(2\\dim W\\le|\\mathcal T|\\).", "Orthogonal-complement dimension formula: $2\\dim W\\le|\\mathcal T|$."),
    ("PSP46", "Conclude the crossing bound", "conclude", "By Lemma~\\ref{lem:injectivity} and Equations",
     "cannot invalidate this inequality.", "Injectivity, (support) and (dim) give $c(D)\\ge\\binom s2^2$."),
])
fnode("F27", id="CP1", type="corollary", name="Lower bound cr(K_n) >= Z(n)", confidence=1.0, main=True,
      assumptions=["every \\(n\\ge3\\)"], conclusions=["\\(\\operatorname{cr}(K_n)\\ge Z(n)\\)"],
      tags=["crossing_number", "lower_bound"])
fnode("F28", id="PP8", type="proof", name="Proof of the general lower bound", confidence=1.0,
      proof_strategy=["case_analysis"],
      statement_short="Odd $n$ from the odd lower bound; even $n$ by deleting each vertex and double counting crossings.",
      tags=["double_counting"])
lo = F["F28"]["start"]
steps("PP8", lo, [
    ("PSP47", "Odd case", "case_split", "Proposition~\\ref{prop:odd} proves", "the odd cases \\(n\\ge5\\).",
     "Odd $n\\ge5$ is Proposition (odd)."),
    ("PSP48", "Even case by vertex deletion", "case_split", "For \\(n=2s>4\\), delete each vertex",
     "c(D)\\ge\\frac{s(s-1)^2(s-2)}4. \\]", "Delete each vertex of a drawing of $K_{2s}$ and average.", [
         ("PSP49", "Each crossing survives n-4 deletions", "other", "For \\(n=2s>4\\), delete each vertex",
          "so survives exactly \\(n-4\\) deletions.", "Crossings involve four distinct vertices."),
         ("PSP50", "Bound each deleted drawing", "apply_lemma", "Each remaining drawing of",
          "\\(\\binom{s-1}{2}^{2}\\) crossings.", "Each $K_{n-1}$ subdrawing has at least $\\binom{s-1}2^2$ crossings."),
         ("PSP51", "Double count", "conclude", "Thus \\[ (n-4)c(D)", "c(D)\\ge\\frac{s(s-1)^2(s-2)}4. \\]",
          "$(n-4)c(D)\\ge n\\binom{s-1}2^2$."),
     ]),
    ("PSP52", "Small cases n=3,4", "case_split", "For \\(n=3,4\\), nonnegativity", "the claimed zero lower bound.",
     "$Z(3)=Z(4)=0$."),
])

# ============================ Section 5 ============================
pnode("The vertices lie on a line, called the \\emph{spine}", "in one of its two half-planes.", id="DP23",
      type="definition", name="Spine", confidence=0.85, definiendum="spine", genus="a line",
      differentia=["The vertices lie on"], tags=["book_drawing"])
pnode("Place the vertices with labels", "with their endpoints as the diameter endpoints.", id="DP24",
      type="definition", name="Endpoint-sum two-page drawing", confidence=0.8, origin="external",
      origin_citation="de Klerk, Pasechnik, Salazar (book preprint, Section 5.1); Blazek & Koman 1964; Damiani, D'Antona, Salemi 1994",
      definiendum="the endpoint-sum two-page drawing",
      statement_short="Vertices $0,\\dots,n-1$ on a line; edge $ij$ is a semicircle above the spine if $i+j \\bmod n<\\lfloor n/2\\rfloor$, below otherwise.",
      tags=["book_drawing", "construction"])
pnode("Put \\(m=\\lfloor n/2\\rfloor\\).", "Put \\(m=\\lfloor n/2\\rfloor\\).", id="DP25", type="definition",
      name="m = floor(n/2)", confidence=0.85, definiendum="$m$", origin="external",
      origin_citation="de Klerk, Pasechnik, Salazar (book preprint, Section 5.1)")
pnode("Two edges in different half-planes have disjoint interiors.", "and then they cross once.", id="ClP4",
      type="claim", name="Semicircles cross iff endpoints alternate", confidence=0.8,
      assumptions=["two semicircles", "In one half-plane"],
      conclusions=["Two edges in different half-planes have disjoint interiors.",
                   "cross exactly when their four endpoints alternate along the spine, and then they cross once"],
      tags=["geometric"])
pnode("Indeed, the semicircle with endpoints", "only at a point of the spine.", id="PP9", type="proof",
      name="Proof that semicircles cross iff endpoints alternate", confidence=0.75,
      proof_strategy=["algebraic_manipulation"],
      statement_short="Subtract the circle equations: the difference is affine in $x$, so sign changes at the ends of the overlap decide crossing.",
      tags=["semicircles"])
lo = POS["PP9"]
steps("PP9", lo, [
    ("PSP53", "Affine difference", "algebraic_manipulation", "Indeed, the semicircle with endpoints",
     "is affine in \\(x\\).", "Semicircle equations differ by an affine function of $x$."),
    ("PSP54", "Sign at the overlap ends", "case_split", "For four distinct endpoints, at the ends",
     "disjoint intervals have no overlap.", "Opposite signs for alternating, equal for nested, no overlap for disjoint."),
    ("PSP55", "Shared endpoints and transversality", "conclude", "This also shows that arcs",
     "only at a point of the spine.", "Arcs with a shared endpoint meet only there; crossings are transverse."),
])
pnode("Choose the positions generically to exclude", "finitely many choices to exclude.", id="PP10",
      type="proof", name="Generic positions exclude triple crossings", confidence=0.7,
      proof_strategy=["construction"],
      statement_short="Place endpoints left to right; a triple crossing would force the last endpoint to one excluded value.",
      tags=["genericity"])
lo = POS["PP10"]
steps("PP10", lo, [
    ("PSP56", "Choose positions successively", "introduce_variable", "Choose the positions generically",
     "ordered from left to right.", "Choose the $a_i$ one at a time in disjoint ordered intervals."),
    ("PSP57", "Six endpoints in a triple crossing", "other", "A triple interior crossing would involve",
     "have no other intersection.", "Edges sharing an endpoint do not meet elsewhere."),
    ("PSP58", "Exclude one position per bad configuration", "bound_estimate", "When the last of these endpoints",
     "finitely many choices to exclude.", "The last endpoint must avoid $b=x+y^2/(x-a)$; finitely many exclusions."),
])
pnode("Thus the resulting drawing is admissible", "pairs with alternating endpoints.", id="ClP5", type="claim",
      name="Crossings of the construction are same-color alternating pairs", confidence=0.8,
      assumptions=[], conclusions=["the resulting drawing is admissible",
                                   "its crossings are precisely the same-color pairs with alternating endpoints"],
      tags=["book_drawing"])
pnode("This alternation depends only on the cyclic order", "which we use in the count below.", id="ClP6",
      type="claim", name="Alternation depends only on cyclic order", confidence=0.65, rigor="semi_formal",
      assumptions=[], conclusions=["This alternation depends only on the cyclic order of the labels \\(0,\\ldots,n-1\\)"],
      tags=["combinatorial"])
fnode("F29", id="PrP2", type="proposition", name="Upper bound: the two-page drawing has Z(n) crossings",
      confidence=1.0, main=True, assumptions=["every \\(n\\ge3\\)"],
      conclusions=["This drawing has exactly \\(Z(n)\\) crossings"],
      tags=["crossing_number", "upper_bound", "construction"])
fnode("F30", id="PP11", type="proof", name="Crossing count of the two-page drawing", confidence=1.0,
      proof_strategy=["direct", "case_analysis"],
      statement_short="Count same-color diagonal pairs via cyclic gap tuples and the residue sets $R_k$, then telescope. Key step: the parity check for even $n$ in Equation (gapcount).",
      tags=["combinatorial", "counting"])
fnode("F31", id="EP12", type="equation", name="Same-color tuple count", confidence=1.0, tags=["counting"])
lo = F["F30"]["start"]
steps("PP11", lo, [
    ("PSP59", "Cyclic gap tuples", "introduce_variable", "Each four-set of vertices has one alternating",
     "once for each starting vertex.", "Each 4-set contributes via its diagonals; parametrize by start $a$ and gaps."),
    ("PSP60", "Residues and R_k", "algebraic_manipulation", "The diagonal endpoint-sum residues are",
     "|R_k|=n-2\\ell. \\]", "Diagonal sums are $r$ and $r+k$; same-color residues number $n-2\\ell$."),
    ("PSP61", "Gap choices", "other", "For each \\(k\\) there are", "the other gaps are determined.",
     "$(k-1)(n-k-1)$ gap choices for each $k$."),
    ("PSP62", "Claim: same-color tuple count", "case_split", "We claim that, including all \\(a\\)",
     "in this case too.", "Show the count is $(k-1)(n-k-1)|R_k|$, with a parity check for even $n$.", [
         ("PSP63", "Odd n", "case_split", "For odd \\(n\\), multiplication by two", "already contributes \\(|R_k|\\).",
          "Doubling permutes residues."),
         ("PSP64", "Even n: parity classes", "case_split", "For even \\(n=2m\\), as \\(a\\) varies",
          "in this case too.", "$r$ visits one parity class twice; three cases.", [
              ("PSP65", "Even n setup", "setup", "For even \\(n=2m\\), as \\(a\\) varies", "There are three cases.",
               "Need equal parity counts after summing gaps."),
              ("PSP66", "m odd", "case_split", "If \\(m\\) is odd", "its parity classes have equal sizes.",
               "$R_k$ is invariant under $+m$, which switches parity."),
              ("PSP67", "m,k even", "case_split", "If \\(m,k\\) are both even", "has equal parity counts.",
               "$R_k$ is two even-length intervals."),
              ("PSP68", "m even, k odd", "case_split", "Finally, if \\(m\\) is even and \\(k\\) odd",
               "in this case too.", "Gap choices give both parities equally often."),
          ]),
     ]),
    ("PSP69", "Sum and telescope", "conclude", "Dividing the total by four",
     "including the zero values at \\(n=3,4\\).", "Sum over $k$, telescope with $B_k$, get $B_m/4=Z(n)$.", [
         ("PSP70", "Sum over k", "algebraic_manipulation", "Dividing the total by four", "central term \\(k=n/2\\).",
          "Pair $k$ with $n-k$."),
         ("PSP71", "Telescoping B_k", "algebraic_manipulation", "Set \\[ B_k=", "(n-2k). \\]",
          "$B_k-B_{k-1}=2(k-1)(n-k-1)(n-2k)$."),
         ("PSP72", "Evaluate B_m/4", "conclude", "Since \\(B_0=0\\)", "including the zero values at \\(n=3,4\\).",
          "$c(D)=B_m/4=Z(n)$."),
     ]),
])
pnode("Corollary~\\ref{cor:lower} and Proposition~\\ref{prop:upper} complete", "proof of Theorem~\\ref{thm:main}.",
      id="PP12", type="proof", name="Proof of the main theorem", confidence=0.85, proves="TP1",
      proof_strategy=["direct"], statement_short="Combine the lower bound corollary with the matching two-page construction.")

# ============================ Appendix A ============================
fnode("F33", id="LP7", type="lemma", name="Normalization of minimum drawings", confidence=1.0,
      origin="external", origin_citation="standard reduction (Fulek et al. 2012); OpenAI bipartite companion paper, Appendix A",
      assumptions=["every finite simple graph"],
      conclusions=["a minimum ordinary drawing can be chosen polygonal, straight near every vertex and crossing, and without crossings between edges having a common endpoint"],
      tags=["graph_drawing", "normalization"])
fnode("F34", id="PP13", type="proof", name="Proof of normalization", confidence=1.0,
      proof_strategy=["construction", "contradiction"],
      statement_short="Shrink disks around marks, replace exterior pieces by polygonal paths and disk passages by chords. Key step: an adjacent crossing is removed by exchanging prefixes, contradicting minimality.",
      tags=["topological"])
lo = F["F34"]["start"]
steps("PP13", lo, [
    ("PSP73", "Minimum drawing and marks", "setup", "Drawings with finitely many crossings exist",
     "one-sided at its endpoints.", "Take a minimum drawing; mark vertices and crossings; choose parameter neighbourhoods."),
    ("PSP74", "Small disks at marks", "introduce_variable", "Choose pairwise disjoint small closed round disks",
     "There are finitely many such conditions.", "Choose small disjoint disks met only within the parameter neighbourhoods."),
    ("PSP75", "Cut out disk passages", "other", "For an interior mark, remove the edge passage",
     "does not require finitely many visits to a circle.", "Remove passages through disks, leaving disjoint middle pieces."),
    ("PSP76", "Radial spurs", "other", "Choose pairwise disjoint open neighborhoods",
     "between the selected interior points.", "Attach short radial spurs joined to the middle pieces."),
    ("PSP77", "Polygonal replacement", "other", "A compact path in an open subset",
     "different exterior pieces do not meet.", "Replace exterior pieces by simple polygonal paths."),
    ("PSP78", "Chords and spokes in disks", "other", "In each crossing disk join",
     "hence it is minimum.", "Straight chords and spokes give a polygonal minimum drawing."),
    ("PSP79", "Swap prefixes at an adjacent crossing", "contradiction_setup", "Suppose two edges \\(vu,vw\\) cross.",
     "used exactly once in total.", "Exchanging prefixes removes an adjacent-edge crossing."),
    ("PSP80", "Loop erasure and contradiction", "conclude", "Subdivide at bends and remaining intersections",
     "no adjacent-edge crossings.", "Loop erasure keeps the drawing admissible with fewer crossings: contradiction."),
])

# ============================ edges ============================
# Section 1 terms and mentions
edge("DP1", "DP2", conf=0.8, basis="term")
edge("DP2", "DP3", conf=0.85, basis="term")
edge("DP3", "TP1", conf=0.85, basis="term")
edge("DP4", "TP1", conf=0.85, basis="term")
for t in ("TP2", "TP3"):
    edge("DP3", t, conf=0.8, basis="term")
    edge("DP4", t, conf=0.75, basis="term")
edge("CnjP1", "TP4", conf=0.8, basis="named", mention=True)       # "the conjectured value"
edge("TP4", "TP5", conf=0.8, basis="named", mention=True)         # "this ratio"
edge("DP5", "TP6", conf=0.8, basis="term")
edge("DP6", "TP7", conf=0.8, basis="term")
edge("CnjP1", "TP7", conf=0.75, basis="named", mention=True)      # "the conjectured lower bound"
edge("CnjP1", "TP8", conf=0.7, basis="inferred", mention=True)    # "the bound"
edge("CnjP1", "RP1", conf=0.7, basis="inferred", mention=True)    # claimed the complete-graph formula
edge("CnjP1", "TP1", "resolves", 0.9, "named")                    # "resolves the Harary--Hill conjecture"
edge("TP1", "EP1", conf=0.8, basis="term", mention=True)          # Z(n) notation only
edge("TP1", "ClP1", conf=0.75, basis="term", mention=True)
edge("DP1", "DP7", conf=0.75, basis="term")
edge("DP3", "DP7", conf=0.75, basis="term")                        # minimum drawing
edge("DP1", "LP7", conf=0.75, basis="term")
edge("DP3", "LP7", conf=0.75, basis="term")
# Section 2
edge("DP7", "DP8", conf=0.75, basis="term")                        # "drawn in this way"
edge("DP8", "DP9", conf=0.8, basis="term")
edge("DP4", "DP9", conf=0.8, basis="term")
edge("DP8", "DP10", conf=0.8, basis="term")
edge("DP9", "DP10", conf=0.8, basis="term")
edge("DP10", "DP11", conf=0.85, basis="term")
edge("DP8", "DP12", conf=0.75, basis="term")
edge("DP12", "DP14", conf=0.85, basis="term")
edge("DP13", "DP14", conf=0.85, basis="term")
edge("DP14", "ClP2", conf=0.85, basis="term")
edge("DP14", "LP1", conf=0.85, basis="term")
edge("DP11", "LP1", conf=0.85, basis="term")
edge("DP12", "PP1", conf=0.8, basis="term")
edge("DP13", "PP1", conf=0.8, basis="term")
edge("DP10", "PP1", conf=0.75, basis="term")
edge("DP7", "PP1", conf=0.75, basis="term")                        # straight spokes of a normalized drawing
# steps in PP1
edge("PSP2", "PSP3", conf=0.7)
edge("PSP6", "PSP7", conf=0.75)
edge("PSP9", "PSP12", conf=0.75)
edge("PSP10", "PSP12", conf=0.75)
edge("PSP11", "PSP12", conf=0.7)
edge("PSP10", "PSP13", conf=0.75)
edge("PSP4", "PSP13", conf=0.75)
edge("PSP16", "PSP17", conf=0.8)
edge("PSP12", "PSP17", conf=0.8, basis="named")                   # "The exterior and vertex contributions just computed"
edge("PSP13", "PSP17", conf=0.8, basis="named")
edge("PSP2", "PSP17", conf=0.7)
# Section 3
edge("DP15", "LP3", conf=0.85, basis="term")
edge("DP15", "LP4", conf=0.85, basis="term")
edge("DP16", "DP17", conf=0.85, basis="term")
edge("DP17", "LP4", conf=0.85, basis="term")
edge("DP16", "PP4", conf=0.8, basis="term")
edge("PSP19", "PSP23", conf=0.7)
edge("PSP21", "PSP22", conf=0.8)
edge("PSP22", "PSP23", conf=0.8)
edge("PSP19", "PSP24", conf=0.7)
edge("PSP25", "PSP26", conf=0.8, basis="named")                    # "an allowed change"
edge("PSP26", "PSP27", conf=0.8)
edge("PSP27", "PSP28", conf=0.8)
# Section 4
edge("AssumP1", "DP18", conf=0.75)
edge("AssumP1", "DP21", conf=0.75, basis="term")                  # s
edge("AssumP1", "LP6", conf=0.7)
edge("DP7", "DP18", conf=0.85, basis="term")
edge("DP18", "DP19", conf=0.7, basis="term")                       # vertices labelled 1..n
edge("DP19", "LP5", conf=0.85, basis="term")
edge("DP9", "LP5", conf=0.8, basis="term")
edge("DP18", "LP5", conf=0.8, basis="term")                        # J of the fixed drawing
edge("DP19", "PP5", conf=0.8, basis="term")
edge("DP11", "PP5", conf=0.75, basis="term")
edge("PSP29", "PSP30", conf=0.85)
edge("PSP30", "PSP31", conf=0.85)
edge("DP18", "DP20", conf=0.8, basis="term")
edge("DP20", "EP7", conf=0.85, basis="term")
edge("DP2", "EP7", conf=0.8, basis="term")
edge("DP21", "ClP3", conf=0.85, basis="term")
edge("DP21", "DP22", conf=0.85, basis="term")
edge("DP20", "DP22", conf=0.85, basis="term")
edge("DP19", "DP22", conf=0.8, basis="term")
edge("DP22", "LP6", conf=0.85, basis="term")
edge("DP15", "PP6", conf=0.8, basis="term")
edge("DP21", "PP6", conf=0.8, basis="term")
edge("DP19", "PP6", conf=0.8, basis="term")
edge("DP13", "PP6", conf=0.75, basis="term")                       # T_i
edge("DP7", "PP6", conf=0.75, basis="inferred")                    # "adjacent edges do not cross"
edge("PSP34", "PSP35", conf=0.8)
edge("PSP35", "PSP36", conf=0.8)
edge("PSP36", "PSP37", conf=0.8)
edge("PSP37", "PSP39", conf=0.85, basis="named")                   # P(t_i,u,t_i,v)=0
edge("PSP39", "PSP40", conf=0.85)
edge("PSP40", "PSP41", conf=0.85, basis="named")
edge("PSP41", "PSP42", conf=0.85)
edge("DP7", "PrP1", conf=0.85, basis="term")
edge("DP4", "PrP1", conf=0.8, basis="term")
edge("DP21", "PP7", conf=0.8, basis="term")
edge("DP20", "PP7", conf=0.8, basis="term")
edge("DP22", "PP7", conf=0.8, basis="term")
edge("DP19", "PP7", conf=0.8, basis="term")
edge("ClP2", "PP7", conf=0.7)                                      # reversing an edge negates J
edge("PSP43", "PSP44", conf=0.85)
edge("PSP44", "PSP45", conf=0.85, basis="named")                   # "its orthogonal complement"
edge("PSP45", "PSP46", conf=0.85)
edge("DP3", "CP1", conf=0.85, basis="term")
edge("DP4", "CP1", conf=0.8, basis="term")
edge("TP1", "CP1", conf=0.8, basis="term", mention=True)           # uses only the notation Z(n)
edge("DP7", "PP8", conf=0.8, basis="term")
edge("LP7", "PP8", conf=0.65)                                      # normalized minimum drawings exist
edge("EP1", "PP8", conf=0.7)
edge("PSP49", "PSP51", conf=0.85)
edge("PSP50", "PSP51", conf=0.85)
# Section 5
edge("DP5", "DP23", conf=0.75, basis="term")
edge("DP23", "DP24", conf=0.85, basis="term")
edge("DP24", "ClP4", conf=0.8, basis="term")
edge("DP23", "ClP4", conf=0.8, basis="term")
edge("PP9", "ClP4", "proves", 0.8, "named")                        # "Indeed, ..."
edge("PP10", "ClP5", "proves", 0.75, "named")                      # "Thus the resulting drawing ..."
edge("ClP4", "ClP5", conf=0.8)
edge("PP9", "PP10", conf=0.65)                                     # arcs sharing an endpoint meet only there
edge("DP24", "PP10", conf=0.8, basis="term")
edge("DP24", "ClP5", conf=0.8, basis="term")
edge("DP24", "ClP6", conf=0.75, basis="term")
edge("PSP53", "PSP54", conf=0.8)
edge("PSP56", "PSP58", conf=0.8)
edge("PSP57", "PSP58", conf=0.75)
edge("DP24", "PrP2", conf=0.85, basis="term")
edge("TP1", "PrP2", conf=0.8, basis="term", mention=True)          # uses only the notation Z(n)
edge("DP24", "PP11", conf=0.85, basis="term")
edge("DP25", "PP11", conf=0.85, basis="term")
edge("ClP5", "PP11", conf=0.8)
edge("ClP6", "PP11", conf=0.8, basis="named")                      # "which we use in the count below"
edge("EP1", "PP11", conf=0.7)
edge("PSP59", "PSP60", conf=0.8)
edge("PSP60", "PSP62", conf=0.8)
edge("PSP61", "PSP62", conf=0.8)
edge("PSP62", "PSP69", conf=0.85)
edge("PSP70", "PSP72", conf=0.8)
edge("PSP71", "PSP72", conf=0.85)
edge("PP12", "TP1", "proves", 0.85, "named")
edge("DP2", "PP7", conf=0.8, basis="term")
edge("DP2", "PP8", conf=0.8, basis="term")
edge("DP2", "PP11", conf=0.8, basis="term")
edge("DP4", "PP8", conf=0.8, basis="term")
edge("DP11", "PP1", conf=0.85, basis="term")
edge("DP17", "PP4", conf=0.85, basis="term")
edge("DP23", "PP9", conf=0.8, basis="term")
# Appendix
edge("PSP73", "PSP74", conf=0.8)
edge("PSP74", "PSP75", conf=0.8)
edge("PSP75", "PSP76", conf=0.8)
edge("PSP76", "PSP77", conf=0.8)
edge("PSP77", "PSP78", conf=0.8)
edge("PSP78", "PSP79", conf=0.75)
edge("PSP79", "PSP80", conf=0.85)

rigor_n = sum(1 for n in nodes if "rigor" in n)
graph = {
    "metadata": {
        "title": "The crossing number of complete graphs",
        "arxiv_id": "OAI-165b",
        "authors": "OpenAI (internal model; OpenAI math release, github.com/openai/math)",
        "year": 2026,
        "annotator": "agent-extraction",
        "model": "claude-opus-5-5",
        "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": rigor_n,
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "type_uncertain", "nodes": ["LP1", "LP7"],
             "note": "Marked external: the paper says the cycle-pairing argument also appears in its bipartite companion paper (Lemma 3.1) and calls normalization a standard reduction also used there; both are re-proved in full here."},
            {"category": "type_uncertain", "nodes": ["LP2"],
             "note": "Interpolation-weights lemma is the classical Lagrange-weight identity (uncited at its statement, credited to the classical weights in the introduction); marked external, its proof paper."},
            {"category": "type_uncertain", "nodes": ["CnjP1"],
             "note": "conjecture or open_problem: the intro states the problem as a question and says Harary and Hill stated the conjectured formula without writing it; taken as the Harary--Hill conjecture, resolved by TP1."},
            {"category": "not_extracted", "nodes": [],
             "note": "The method overview in the introduction (polynomial space dimension, detector, isotropy) restates later results informally and was not made into nodes; cylindrical and x-bounded drawings and rotation systems are defined in passing and never used again."},
            {"category": "rule_conflict", "nodes": ["TP1", "CP1", "PrP2", "EP1"],
             "note": "Z(n) is defined inside the statement of Theorem 1.1, which is itself proved from CP1 and PrP2; the notation edges TP1->CP1/PrP2/EP1/ClP1 are marked mention to avoid a spurious result cycle."},
            {"category": "boundary_uncertain", "nodes": ["DP24", "DP25"],
             "note": "The construction paragraph introduces several symbols; kept as one definition with the sentence introducing m nested in it."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes,
    "edges": edges,
}

report = finalize(graph, read_tex(TEX))
print(json.dumps({k: v for k, v in report.items() if k not in ("errors", "warnings")}, default=str)[:3000])
print("ERRORS:", len(report["errors"]))
for e in report["errors"]:
    print("  E", e)
print("WARNINGS:", len(report.get("warnings", [])))
for w in report.get("warnings", []):
    print("  W", w)
assert not report["errors"], report["errors"]
with open(OUT, "w") as fh:
    json.dump(graph, fh, indent=1, ensure_ascii=False)
print("wrote", OUT, len(nodes), "nodes", len(graph["edges"]), "edges")
