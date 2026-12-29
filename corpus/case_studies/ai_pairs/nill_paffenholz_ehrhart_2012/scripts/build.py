"""Build the SARANGA v7 extraction of Nill & Paffenholz 2012 (arXiv 1205.1270).

Node choice, types and spans were decided by reading the paper; this script
only slices the chosen spans out of latex_facts.py's prepared source, builds
the JSON and runs finalize()."""
import json, re, subprocess, sys, datetime, os, bisect
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/nill_paffenholz_ehrhart_2012"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/nill_paffenholz_ehrhart_2012.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_nill_paffenholz_ehrhart_2012")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SECS = sorted((s["start"], f'{s["number"]} {s["title"]}'.replace("~", " ")) for s in facts["sections"]
              if s.get("inside") is None)
SEC_TITLE = {s["id"]: f'{s["number"]} {s["title"]}' for s in facts["sections"]}


def ws(s):
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    return re.sub(r"\s+", " ", s).strip()


def section_at(pos):
    starts = [p for p, _ in SECS]
    k = bisect.bisect_right(starts, pos) - 1
    return SEC_TITLE[[s["id"] for s in facts["sections"] if s["start"] == SECS[k][0]][0]] if k >= 0 else ""


def span(start, end, after=0):
    """Verbatim span from the first occurrence of `start` (at or after offset `after`) through `end`."""
    def pat(t):
        return r"\s+".join(re.escape(w) for w in t.split())
    m = re.compile(pat(start)).search(SRC, after)
    if not m:
        raise ValueError(f"start not found: {start!r}")
    i = m.start()
    m2 = re.compile(pat(end)).search(SRC, i)
    if not m2:
        raise ValueError(f"end not found: {end!r}")
    return ws(SRC[i:m2.end()]), i


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]]), f["start"]


nodes, edges = [], []


def node(stmt_pos, **kw):
    st, pos = stmt_pos
    kw["statement"] = st
    kw.setdefault("section", section_at(pos))
    kw.setdefault("origin", "paper")
    nodes.append(kw)
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


STD = "standard (uncited)"
S2 = SRC.index(r"\section{Proof of Theorem")
S3 = SRC.index(r"\section{Generalized Ehrhart")

# ===================== Section 1 =====================
node(span("Minkowski's famous lattice point theorem", r"lattice point~\cite{GW93}."),
     id="TP1", type="theorem", name="Minkowski's lattice point theorem", confidence=0.65,
     origin="external", origin_citation="Minkowski; Gritzmann & Wills 1993",
     assumptions=["a centrally-symmetric convex body containing only the origin as a strictly interior lattice point"],
     conclusions=["a sharp upper bound on the volume"],
     statement_short="A centrally symmetric convex body whose only interior lattice point is the origin has volume at most a sharp bound ($2^n$).",
     tags=["geometry_of_numbers", "bound", "lattice_points"])
node(span(r"A \emph{convex body}", "is a compact convex set."),
     id="DP1", type="definition", name="convex body", confidence=0.9, origin="external",
     origin_citation=STD, definiendum="convex body", genus="compact convex set", tags=["convex_geometry"])
node(span(r"$K$ is" "\n" r"\emph{centrally symmetric}", r"for all $x\in K$."),
     id="DP2", type="definition", name="centrally symmetric", confidence=0.9, origin="external",
     origin_citation=STD, definiendum="centrally symmetric", differentia=[r"$-x\in K$ for all $x\in K$"],
     tags=["convex_geometry"])
node(span(r"Two convex bodies $K,K'$", r"onto $K'$."),
     id="DP3", type="definition", name="unimodular equivalence", confidence=0.9, origin="external",
     origin_citation=STD, definiendum="unimodularly equivalent",
     differentia=[r"there is an affine lattice automorphism of $\mathbb{Z}^n$ mapping $K$ onto $K'$"],
     tags=["lattice_polytopes"])
node(span(r"Let $\Delta_n$ be the {\em", r"standard lattice basis of $\mathbb{Z}^n$."),
     id="DP4", type="definition", name="unimodular simplex", confidence=0.9, origin="external",
     origin_citation=STD, definiendum=[r"$\Delta_n$", r"$\mathbf{0}$", r"$e_1, \ldots, e_n$"],
     genus="$n$-dimensional unimodular simplex",
     differentia=[r"with vertices $\mathbf{0},e_1,\ldots,e_n$"],
     statement_short=r"$\Delta_n=\mathrm{conv}(\mathbf{0},e_1,\dots,e_n)$, with $e_i$ the standard basis of $\mathbb{Z}^n$.",
     tags=["lattice_polytopes", "simplex"])
node(fact("F1"), id="CnjP1", type="conjecture", name="Ehrhart's volume conjecture", confidence=1.0,
     origin="external", origin_citation="Ehrhart 1964",
     assumptions=[r"$K \subseteq \mathbb{R}^n$ be an $n$-dimensional convex body with barycenter $\mathbf{0}$",
                  r"$K$ contains only the origin as an interior lattice point"],
     conclusions=[r"\[{\rm vol}(K) \leq (n+1)^n / n!,\]",
                  r"equality holds if and only if $K$ is unimodularly equivalent to $(n+1) \Delta_n$"],
     statement_short=r"A convex body with barycenter $\mathbf{0}$ and no other interior lattice point has volume $\le (n+1)^n/n!$, with equality only for $(n+1)\Delta_n$.",
     tags=["volume_bound", "lattice_points", "equality_case"])
node(span("Ehrhart proved the upper bound in the conjecture", r"for simplices \cite{Ehr78}."),
     id="TP2", type="theorem", name="Ehrhart's bound in dimension 2 and for simplices", confidence=0.7,
     origin="external", origin_citation="Ehrhart 1955; Ehrhart 1978",
     assumptions=["in dimension $2$", "for simplices"], conclusions=["Ehrhart proved the upper bound in the conjecture"],
     tags=["volume_bound", "special_cases"])
node(span("The uniqueness of the equality case is suggested", r"in dimension $2$ \cite{Ehr55b}."),
     id="TP3", type="theorem", name="Ehrhart's equality case in dimension 2", confidence=0.65,
     origin="external", origin_citation="Ehrhart 1955",
     assumptions=["in dimension $2$"], conclusions=["The uniqueness of the equality case"],
     tags=["equality_case", "special_cases"])
node(span("In Corollary 3(2) of", "with barycenter in the origin."),
     id="TP4", type="theorem", name="Milman-Pajor volume inequality", confidence=0.85,
     origin="external", origin_citation="Milman & Pajor 2000, Cor. 3(2)",
     assumptions=["any compact convex body with barycenter in the origin"],
     conclusions=[r"${\rm vol}(K)\le 2^n{\rm vol}(K\cap" "\n" r"(-K))$".replace("\n", " ")],
     statement_short=r"For a convex body with barycenter at the origin, ${\rm vol}(K)\le 2^n{\rm vol}(K\cap(-K))$.",
     tags=["volume_bound", "convex_geometry"])
node(span("If additionally the origin is the", r"${\rm vol}(K)\le 4^n$."),
     id="ClP1", type="claim", name="Weak Ehrhart bound 4^n", confidence=0.75,
     assumptions=["additionally the origin is the only lattice point in the interior of $K$"],
     conclusions=[r"${\rm vol}(K)\le 4^n$"],
     statement_short=r"Milman-Pajor combined with Minkowski's first theorem gives ${\rm vol}(K)\le 4^n$ under Ehrhart's hypotheses.",
     tags=["volume_bound"])
node(span("Let us note that by Stirling's approximation", r"$e^{n+1}/\sqrt{2\pi n}$."),
     id="RP1", type="remark", name="Asymptotics of Ehrhart's bound", confidence=0.7,
     tags=["asymptotics"])
node(span("For rational polytopes (i.e.,", r"\cite{Mab87,NP11}."),
     id="DP5", type="definition", name="rational polytope", confidence=0.7, origin="external",
     origin_citation=STD, definiendum="rational polytope", genus="polytopes",
     differentia=[r"with vertices in $\mathbb{Q}^n$"], tags=["polytopes", "toric_geometry"])
node(span(r"A" "\n" r"polytope $Q$ is a \emph{lattice polytope}", r"are in $\mathbb{Z}^n$."),
     id="DP6", type="definition", name="lattice polytope", confidence=0.9, origin="external",
     origin_citation=STD, definiendum="lattice polytope", genus="polytope",
     differentia=[r"its vertices are in $\mathbb{Z}^n$"], tags=["lattice_polytopes"])
node(span(r"Let the origin $\mathbf{0}$ be an", "simplicity of this note.)"),
     id="DP7", type="definition", name="dual polytope", confidence=0.85, origin="external",
     origin_citation=STD, definiendum=[r"dual polytope $Q^*$", r"$\pro{\cdot}{\cdot}$"],
     statement_short=r"For $\mathbf{0}$ interior to $Q$, $Q^*=\{x:\langle v,x\rangle\ge -1$ for all vertices $v$ of $Q\}$, w.r.t. a chosen inner product.",
     tags=["polytopes", "duality"])
node(span("It follows from $Q$ being a lattice polytope", r"rational polytope $Q^*$."),
     id="ClP2", type="claim", name="Dual of a lattice polytope has origin as only interior lattice point",
     confidence=0.7, origin="external", origin_citation=STD,
     assumptions=["$Q$ being a lattice polytope"],
     conclusions=[r"$\mathbf{0}$ is the only interior lattice point of the rational polytope $Q^*$"],
     tags=["lattice_points", "duality"])
node(span("In general, $Q^*$ is not a lattice polytope.", r"\emph{reflexive polytopes}."),
     id="DP8", type="definition", name="reflexive polytope", confidence=0.85, origin="external",
     origin_citation=STD, definiendum="reflexive polytopes",
     tags=["reflexive_polytopes"])
node(span(r"For the following, let $Q\subseteq \mathbb{R}^n$ be a \emph{Fano polytope}", "non-zero lattice point)."),
     id="DP9", type="definition", name="Fano polytope", confidence=0.85, origin="external",
     origin_citation=STD, definiendum="Fano polytope", genus="$n$-dimensional lattice polytope",
     differentia=["contains the origin in its interior", "whose vertices are primitive"],
     tags=["fano_polytopes", "toric_geometry"])
node(span("Then the associated fan over the faces of $Q$", "details of this\ncorrespondence)."),
     id="DP10", type="definition", name="toric Fano variety", confidence=0.8, origin="external",
     origin_citation="Fulton 1993", definiendum=r"toric Fano variety $X$",
     genus="toric variety", differentia=["the associated fan over the faces of $Q$"],
     tags=["toric_geometry", "fano_varieties"])
node(span(r"In particular, $X\cong \mathbb{P}^n$ if and only if", r"equivalent to $(n+1)\Delta_n$."),
     id="ClP3", type="claim", name="Projective space corresponds to (n+1)Delta_n", confidence=0.75,
     origin="external", origin_citation=STD, assumptions=[],
     conclusions=[r"$X\cong \mathbb{P}^n$ if and only if the dual of the associated polytope $Q$ is unimodularly equivalent to $(n+1)\Delta_n$"],
     equivalent_conditions=[r"$X\cong \mathbb{P}^n$",
                            r"the dual of the associated polytope $Q$ is unimodularly equivalent to $(n+1)\Delta_n$"],
     tags=["toric_geometry", "projective_space"])
node(span("Wang and Zhu~\\cite{WZ04}", r"barycenter of $Q^*$ is $\mathbf{0}$."),
     id="TP5", type="theorem", name="Wang-Zhu / Berman-Berndtsson Kähler-Einstein criterion", confidence=0.85,
     origin="external", origin_citation="Wang & Zhu 2004; Berman & Berndtsson 2012",
     assumptions=["(in the nonsingular case)", "(in the singular case)"],
     conclusions=[r"$X$ admits a K\"ahler--Einstein metric if and only if the barycenter of $Q^*$ is $\mathbf{0}$"],
     equivalent_conditions=[r"$X$ admits a K\"ahler--Einstein metric", r"the barycenter of $Q^*$ is $\mathbf{0}$"],
     statement_short=r"A toric Fano variety is Kähler-Einstein iff the dual polytope $Q^*$ has barycenter $\mathbf{0}$.",
     tags=["kahler_einstein", "toric_geometry", "barycenter"])
node(span("Moreover, it is known that", r"{\rm vol}(Q^*)$."),
     id="ClP4", type="claim", name="Anticanonical degree equals normalized volume of dual polytope",
     confidence=0.75, origin="external", origin_citation=STD, assumptions=[],
     conclusions=[r"the anticanonical degree $c_{1}(X)^{n}$ equals $n!\; {\rm vol}(Q^*)$"],
     tags=["toric_geometry", "volume", "identity"])
node(span("Hence, Ehrhart's conjecture can be", "Fano variety \\cite{NP11}."),
     id="RP2", type="remark", name="Ehrhart's conjecture as maximal degree of KE toric Fano varieties",
     confidence=0.65, tags=["toric_geometry", "kahler_einstein"])
node(fact("F2"), id="TP6", type="theorem", name="Berman-Berndtsson degree bound", confidence=1.0,
     origin="external", origin_citation="Berman & Berndtsson 2012, Thm. 1.2",
     assumptions=[r"$X$ be an $n$-dimensional toric Fano variety which admits a (singular) K\"ahler-Einstein metric"],
     conclusions=[r"c_{1}(X)^{n}\leq(n+1)^{n}"],
     statement_short=r"A Kähler-Einstein toric Fano $n$-fold has anticanonical degree at most $(n+1)^n$.",
     tags=["kahler_einstein", "degree_bound", "toric_geometry"])
node(fact("F3"), id="PrP1", type="proposition", name="Equality case of the Berman-Berndtsson bound",
     confidence=1.0, main=True,
     assumptions=[r"In the situation of Theorem~\ref{thm-bb}"],
     conclusions=[r"$c_{1}(X)^{n}=(n+1)^{n}$ if and only if $X \cong \mathbb{P}^n$"],
     equivalent_conditions=[r"$c_{1}(X)^{n}=(n+1)^{n}$", r"$X \cong \mathbb{P}^n$"],
     statement_short=r"Among KE toric Fano $n$-folds, degree $(n+1)^n$ is attained only by $\mathbb{P}^n$.",
     tags=["equality_case", "kahler_einstein", "projective_space"])
node(span("This is a special case of the following main result.", "main result."),
     id="PP1", type="proof", name="Proof of Proposition 1.3", confidence=0.7, proves="PrP1",
     proof_strategy=["direct"],
     statement_short="Specialize Theorem 1.4 to $K=Q^*$ via the toric dictionary (degree = $n!\\,$vol, KE iff barycenter $\\mathbf{0}$).",
     tags=["equality_case"])
node(fact("F4"), id="TP7", type="theorem", name="Ehrhart's conjecture for bodies in duals of lattice polytopes",
     confidence=1.0, main=True,
     assumptions=[r"any $n$-dimensional convex body $K \subseteq \mathbb{R}^n$ with barycenter $\mathbf{0}$ that is contained in the dual polytope of a lattice polytope"],
     conclusions=[r"The conclusion of Conjecture~\ref{ehrhart} holds"],
     statement_short=r"Ehrhart's bound and its equality case hold for every convex body with barycenter $\mathbf{0}$ lying in the dual of a lattice polytope.",
     tags=["volume_bound", "equality_case", "lattice_polytopes"])
node(span("Note that the condition in the theorem is equivalent", "having the origin in its interior."),
     id="ClP5", type="claim", name="Dual reformulation of the condition of Theorem 1.4", confidence=0.7,
     rigor="semi_formal", assumptions=[],
     conclusions=["the condition in the theorem is equivalent to the condition that the dual of $K$ contains a full-dimensional lattice polytope having the origin in its interior"],
     equivalent_conditions=["the condition in the theorem",
                            "the dual of $K$ contains a full-dimensional lattice polytope having the origin in its interior"],
     tags=["duality"])
node(span("Here is an example of a\nconvex body that does not satisfy", r"are $\mathbf{0}$ and $\pm(1,-2)$."),
     id="ExP1", type="example", name="Convex body not covered by Theorem 1.4", confidence=0.85,
     statement_short=r"$K=\mathrm{conv}(\pm(3/2,1/4),\pm(3/2,5/4))$ has only $\mathbf{0}$ inside, but $K^*$ contains no full-dimensional lattice polytope.",
     tags=["counterexample", "dimension_2"])
node(span(r"Theorem~\ref{main} generalizes Corollary~1.4", r"in \cite{BB12}."),
     id="RP3", type="remark", name="Theorem 1.4 generalizes Berman-Berndtsson Cor. 1.4", confidence=0.7,
     tags=["generalization"])
node(span("In particular, Ehrhart's conjecture\nholds for all reflexive", r"barycenter $\mathbf{0}$."),
     id="ClP6", type="claim", name="Ehrhart's conjecture for reflexive polytopes", confidence=0.75,
     assumptions=[r"reflexive polytopes with barycenter $\mathbf{0}$"],
     conclusions=["Ehrhart's conjecture holds"], tags=["reflexive_polytopes", "volume_bound"])

# ===================== Section 2: proof of Theorem 1.4 =====================
pp2_start = SRC.index(r"We may assume $n\ge 2$.")
node(span(r"We may assume $n\ge 2$.", r"we get equality.  $\hfill\qed$"),
     id="PP2", type="proof", name="Proof of Theorem 1.4", confidence=0.9, proves="TP7",
     proof_strategy=["geometric", "contradiction", "case_analysis"],
     statement_short=("Map $K$ into the orthant by facet functionals through a vertex and apply Grünbaum's inequality to get the bound. "
                      "In equality, $K=P$ is reflexive and normal-vector analysis (via Nill's root symmetry lemma) forces $\\phi(P)=(n+1)\\Delta_n$."),
     tags=["volume_bound", "equality_case", "reflexive_polytopes"])
node(fact("F5"), id="TP8", type="theorem", name="Grünbaum's inequality", confidence=0.9,
     origin="external", origin_citation="Grünbaum 1960",
     assumptions=[r"any convex body $K\subseteq\mathbb{R}^n$",
                  r"any closed half-space $H$ that contains the barycenter of $K$"],
     conclusions=[r"{\rm vol}(K\cap H)\ \ge\ \left(\frac n{n+1}\right)^n{\rm vol}(K)\,."],
     statement_short="A closed half-space containing the barycenter of a convex body captures at least $(n/(n+1))^n$ of its volume.",
     tags=["convex_geometry", "volume_bound", "barycenter"])
node(fact("F7"), id="EP1", type="equation", name="Volume does not decrease under phi", confidence=1.0,
     tags=["volume_bound"])
node(fact("F8"), id="EP2", type="equation", name="Grünbaum chain for phi(K)", confidence=1.0,
     tags=["volume_bound"])
node(fact("F9"), id="LP1", type="lemma", name="Central symmetry of roots of a reflexive polytope with barycenter 0",
     confidence=1.0, origin="external", origin_citation="Nill 2006, Thm. 5.2(2)",
     assumptions=[r"$S$ be a reflexive polytope with barycenter in the origin",
                  r"$m$ is a relatively interior lattice point of a facet of $S$"],
     conclusions=[r"$-m$ is again in the relative interior of a facet of $S$"],
     statement_short="For a reflexive polytope with barycenter $\\mathbf{0}$, lattice points in facet relative interiors come in pairs $\\pm m$.",
     tags=["reflexive_polytopes", "symmetry", "roots"])
node(fact("F10"), id="PP3", type="proof", name="Proof of Lemma 2.1", confidence=1.0, proves="LP1",
     proof_strategy=["direct"],
     statement_short="Citation: it is the implication i. to (a) of Theorem 5.2(2) in Nill 2006, roots being the facet-interior lattice points.",
     tags=["reflexive_polytopes"])
node(fact("F11"), id="LP2", type="lemma", name="Points 1+e_i lie in facet relative interiors of R", confidence=1.0,
     assumptions=["In this situation"],
     conclusions=[r"for any $i=1,\ldots,n$, the point $\mathbf{1}+e_i$ is contained in the relative interior of a facet of $R$."],
     statement_short=r"Under conditions (1)-(3), each $\mathbf{1}+e_i$ lies in the relative interior of a facet of $R$.",
     tags=["reflexive_polytopes", "facets"])
node(fact("F12"), id="PP4", type="proof", name="Proof of Lemma 2.2", confidence=1.0, proves="LP2",
     proof_strategy=["direct"],
     statement_short=r"WLOG $i=1$; $\mathbf{1}-e_1$ is facet-interior since $n\Delta_n\subseteq R$, so Lemma 2.1 applied to $R-\mathbf{1}$ gives $e_1$.",
     tags=["reflexive_polytopes"])
node(fact("F13"), id="EP3", type="equation", name="Facet normal inequalities at m_j", confidence=1.0,
     tags=["facet_normals"])

steps2 = [  # (id, name, subclass, (start, end), short, parent, order)
    ("PSP1", "Reduce to n>=2 and fix notation", "setup",
     (r"We may assume $n\ge 2$.", r"Remark~3.2 in \cite{BB12}."),
     r"Assume $n\ge2$, set $\mathbf{1}=(1,\dots,1)$, and follow Berman-Berndtsson's approach.", "PP2", 1),
    ("PSP2", "Recall Grünbaum's inequality", "setup",
     ("A key ingredient of the proof", r"{\rm vol}(K)\,." "\n" r"\end{align}"),
     "Recall Grünbaum's inequality (1).", "PP2", 2),
    ("PSP3", "Construct the affine map phi from facets at a vertex", "introduce_variable",
     (r"Now let $K \subseteq \mathbb{R}^n$ be an $n$-dimensional convex body with barycenter $\mathbf{0}$ that is contained",
      r"\end{align*}"),
     r"Fix a vertex $v$ of $P=Q^*$ and $n$ facets through it with spanning normals; define $\phi(x)=(\langle l_{F_i},x\rangle+1)_i$.", "PP2", 3),
    ("PSP4", "phi does not shrink volume", "bound_estimate",
     (r"By construction, $\phi$ maps", r"{\rm vol}(\phi(K))\,.\label{det}" "\n" r"\end{equation}"),
     r"$\phi(P)$ lies in the orthant and $|\det\phi|\ge1$ since the $l_{F_i}$ are lattice points, giving (2).", "PP2", 4),
    ("PSP5", "Introduce barycenter b and half-space eta^-", "introduce_variable",
     (r"The barycenter of $\phi(K)$ is the image", "and $b$ on the boundary."),
     r"$b=\phi(\mathbf{0})=\mathbf{1}$ and the half-space $\eta^-=\{\langle\mathbf{1},x\rangle\le n\}$ has $b$ on its boundary.", "PP2", 5),
    ("PSP6", "Volume bound via Grünbaum", "bound_estimate",
     (r"Using" "\n" r"$\phi(K) \subseteq \phi(P)", r"\le (n+1)^n/n!$."),
     r"Grünbaum plus $\phi(K)\cap\eta^-\subseteq n\Delta_n$ gives (3), and with (2) ${\rm vol}(K)\le(n+1)^n/n!$.", "PP2", 6),
    ("PSP7", "Equality forces K=P", "other",
     (r"Now, let us assume that ${\rm vol}(K)=(n+1)^n/n!$.", r"we get $K=P$."),
     r"Equality makes (2),(3) tight, so $\phi(K)\cap\eta^-=n\Delta_n$, every vertex $v\in K$, hence $K=P$.", "PP2", 7),
    ("PSP8", "Equality forces P reflexive", "other",
     (r"Moreover, equality in (\ref{det})", r"is a lattice polytope)."),
     r"$|\det\phi|=1$, so $\phi$ is unimodular, each vertex $v$ is a lattice point and $P$ is reflexive.", "PP2", 8),
    ("PSP9", "Inner block: Lemma 2.1 and its proof", "setup",
     ("We will use the following result on reflexive polytopes", r"\end{proof}"),
     "Quote Nill's lemma on centrally symmetric roots, with its proof.", "PP2", 9),
    ("PSP10", "Reduce to the polytope R with conditions (1)-(3)", "setup",
     ("It remains to consider the following situation:", r"\end{enumerate}"),
     r"Reduce to $R=\phi(P)$: volume of $(n+1)\Delta_n$, barycenter $\mathbf{1}$, $n\Delta_n\subseteq R$ sharing the vertex cone, $R-\mathbf{1}$ reflexive.", "PP2", 10),
    ("PSP11", "Inner block: Lemma 2.2 and its proof", "setup",
     (r"\begin{lemma} In this situation", r"This proves the claim." "\n" r"\end{proof}"),
     r"Lemma 2.2 with its proof: each $\mathbf{1}+e_i$ is facet-interior.", "PP2", 11),
    ("PSP12", "Introduce facets G_i and normals u_i", "introduce_variable",
     (r"We will show that $R=(n+1)\Delta_n$.", r"\text{for $j\ne i$} \label{eq:eq2}" "\n" r"\end{align}"),
     r"Let $G_i$ be the facet containing $m_i=\mathbf{1}+e_i$ with primitive outer normal $u_i$; reflexivity gives (4).", "PP2", 12),
    ("PSP13", "First constraints on u_1", "bound_estimate",
     (r"Let $u_1:=(c_1,\ldots,c_n)$.", r"and thus $G_j=G_1$."),
     r"$c_1=1$, $c_j\le1$, and $c_j=1$ forces $G_j=G_1$.", "PP2", 13),
    ("PSP14", "Coordinates of u_1 are 0 or 1", "bound_estimate",
     (r"By assumption we have $n \Delta_n \subseteq R$, so", r"then $c_k=1$ for all $k$ except $j$."),
     r"From $ne_1\in R$: $c_j\in\{0,1\}$, and at most one $c_j$ vanishes.", "PP2", 14),
    ("PSP15", "Case some c_j = 0 leads to contradiction", "case_split",
     ("Now assume that indeed there is some $j$ with $c_j=0$", r"a contradiction for $n \ge 2$.\\"),
     r"If $c_2=0$ then $u_2=e_2$, so $R\subseteq$ a prism of volume $2n^{n-1}/(n-1)!$, contradicting $(n+1)^n>2n^n$.", "PP2", 15),
    ("PSP19", "All c_j = 1 gives R=(n+1)Delta_n", "conclude",
     (r"Therefore, $c_j=1$ for $j=2,\ldots, n$.", r"we get equality.  $\hfill\qed$"),
     r"Hence $u_1=\mathbf{1}$, $R\subseteq(n+1)\Delta_n$, and equal volumes give equality.", "PP2", 16),
    # children of PSP15
    ("PSP16", "Setup of the case c_2=0", "case_split",
     ("Now assume that indeed there is some $j$ with $c_j=0$", r"\ldots, d_n)$."),
     r"WLOG $c_2=0$: $u_1=\mathbf{1}-e_2$ and $G_1=G_3=\dots=G_n$; write $u_2=(d_i)$.", "PSP15", 1),
    ("PSP17", "Determine u_2 = e_2", "bound_estimate",
     ("Similarly as for $u_1$ we obtain", r"\le 2\}.\]"),
     r"$d_2=1$, other $d_k\in\{0,1\}$, and $G_2\ne G_k$ forces $u_2=e_2$, so $R$ lies in an explicit box-like polytope.", "PSP15", 2),
    ("PSP18", "Volume contradiction", "contradiction_setup",
     ("Here, the right polytope is unimodularly equivalent", r"a contradiction for $n \ge 2$.\\"),
     r"The bounding polytope is $n\Delta_{n-1}\times[0,2]$; comparing volumes gives $(n+1)^n\le 2n^n$, false for $n\ge2$.", "PSP15", 3),
]

# Lemma 2.2 proof steps
steps_pp4 = [
    ("PSP20", "Reduce to i=1", "setup", (r"We may assume $i=1$.", r"We may assume $i=1$."),
     "WLOG $i=1$.", "PP4", 1),
    ("PSP21", "1-e_1 is in a facet relative interior", "other",
     (r"Since $n \Delta_n \subseteq R$, we see that", r"\pro{e_1}{x}=0\}$."),
     r"$\mathbf{1}-e_1$ lies in the relative interior of the facet $\{x_1=0\}$.", "PP4", 2),
    ("PSP22", "Apply Lemma 2.1 to R-1", "apply_lemma",
     ("Hence, we can apply", "This proves the claim."),
     r"Lemma 2.1 with $m=-e_1$ gives $e_1$ in a facet relative interior of $R-\mathbf{1}$.", "PP4", 3),
]

def add_steps(lst, after=0):
    for sid, nm, sub, (a, b), short, par, order in lst:
        node(span(a, b, after), id=sid, type="proof_step", name=nm, subclass=sub,
             statement_short=short, parent_id=par, step_order=order, confidence=0.75)

add_steps(steps2, pp2_start)
add_steps(steps_pp4, F["F12"]["start"])

# Remark 2.3 and the Szarek characterization inside it
node(fact("F15"), id="RP4", type="remark", name="Szarek's simplification via the Grünbaum equality case",
     confidence=1.0,
     statement_short="Using the equality case of Grünbaum's inequality, $R$ is a pyramid with apex $\\mathbf{0}$, hence a simplex $\\lambda\\Delta_n$ with $\\lambda=n+1$.",
     tags=["equality_case", "alternative_proof"])
node(span("In the notation of the proof: {\\em inequality", r"bounding the half-space $H$}."),
     id="TP9", type="theorem", name="Equality case of Grünbaum's inequality", confidence=0.75,
     origin="external", origin_citation="Szarek 2013 (equality case of Grünbaum 1960)",
     assumptions=[r"$h$ is the affine hyperplane bounding the half-space $H$"],
     conclusions=[r"inequality~\eqref{eq:1} holds with equality if and only if $K$ is a pyramid over a base spanning an affine hyperplane parallel to $h$"],
     equivalent_conditions=[r"inequality~\eqref{eq:1} holds with equality",
                            r"$K$ is a pyramid over a base spanning an affine hyperplane parallel to $h$"],
     tags=["equality_case", "convex_geometry"])
node(span("Here is how one applies this result in the equality case.", r"$\lambda=n+1$, as desired."),
     id="PP5", type="proof", name="Szarek's alternative proof of the equality case", confidence=0.7, proves="TP7",
     proof_strategy=["geometric"],
     statement_short=r"Grünbaum equality makes $R=\phi(P)$ a pyramid with apex $\mathbf{0}$; the coordinate facets force $R=\lambda\Delta_n$, and volume gives $\lambda=n+1$.",
     tags=["equality_case"])

# ===================== Section 3 =====================
node(span(r"For a general Fano manifold $X$ one can define", "lower bound on the Ricci curvature''."),
     id="DP11", type="definition", name="greatest lower bound on the Ricci curvature", confidence=0.85,
     origin="external", origin_citation="Székelyhidi 2011; Li 2011", definiendum="$R(X)$",
     statement_short=r"$R(X)=\sup\{t\in[0,1]:\mathrm{Ric}\,\omega\ge t\omega$ for some Kähler $\omega\in c_1(X)\}$.",
     tags=["ricci_curvature", "fano_manifolds"])
node(fact("F17"), id="TP10", type="theorem", name="Berman-Berndtsson degree bound with Ricci lower bound",
     confidence=1.0, origin="external", origin_citation="Berman & Berndtsson 2012, Thm. 2.9",
     assumptions=["$X$ be a toric Fano manifold"],
     conclusions=[r"c_{1}(X)^{n}\leq\left(\frac{n+1}{R(X)}\right)^{n}"],
     statement_short=r"For a toric Fano manifold, $c_1(X)^n\le((n+1)/R(X))^n$.",
     tags=["degree_bound", "ricci_curvature", "toric_geometry"])
node(fact("F18"), id="DP12", type="definition", name="Li's invariant R(K) of a convex body", confidence=1.0,
     origin="external", origin_citation="Li 2011", definiendum="$R(K)$",
     statement_short=r"$R(K)=1$ if $b_K=\mathbf{0}$; else $|x_K|/|x_K-b_K|$ where $x_K$ is where the ray from $b_K$ through $\mathbf{0}$ exits $K$.",
     tags=["convex_geometry", "barycenter"])
node(span(r"Let $Q$ be an $n$-dimensional Fano polytope with associated toric variety $X_Q$.", r"$R(X)=R(Q^*)$."),
     id="TP11", type="theorem", name="Li's identity R(X)=R(Q*)", confidence=0.85,
     origin="external", origin_citation="Li 2011",
     assumptions=[r"$Q$ be an $n$-dimensional Fano polytope with associated toric variety $X_Q$", "for smooth $X_Q$"],
     conclusions=[r"the two definitions of $R$ coincide, i.e.\ $R(X)=R(Q^*)$"],
     tags=["ricci_curvature", "toric_geometry", "identity"])
node(fact("F19"), id="CnjP2", type="conjecture", name="Generalized Ehrhart conjecture", confidence=1.0,
     origin="external", origin_citation="Xiaodong Wang (suggested, unpublished)",
     assumptions=[r"$K \subseteq \mathbb{R}^n$ be an $n$-dimensional convex body",
                  r"$K$ contains only the origin as an interior lattice point"],
     conclusions=[r"\[{\rm vol}(K) \leq \frac{(n+1)^n}{n!\, R(K)^n},\]",
                  r"equality holds if and only if $K$ is unimodularly equivalent to $(n+1) \Delta_n$"],
     statement_short=r"Ehrhart's bound with arbitrary barycenter: ${\rm vol}(K)\le(n+1)^n/(n!R(K)^n)$, equality only for $(n+1)\Delta_n$.",
     tags=["volume_bound", "ricci_curvature"])
node(fact("F20"), id="PrP2", type="proposition", name="Generalized Ehrhart conjecture is equivalent to Ehrhart's conjecture",
     confidence=1.0, assumptions=[],
     conclusions=[r"Conjecture~\ref{ehrhart-general} is equivalent to Conjecture~\ref{ehrhart}."],
     equivalent_conditions=[r"Conjecture~\ref{ehrhart-general}", r"Conjecture~\ref{ehrhart}"],
     also_stated_at=["We would like to remark that this apparent generalization is actually equivalent to Ehrhart's conjecture."],
     tags=["equivalence", "volume_bound"])
node(fact("F21"), id="PP6", type="proof", name="Proof of Proposition 3.4", confidence=1.0, proves="PrP2",
     proof_strategy=["construction", "direct"],
     statement_short=r"Shrink-and-recenter: $K'=r(K-b_K)$ lies in $K$, has barycenter $\mathbf{0}$ and volume $r^n{\rm vol}(K)$, reducing to Ehrhart's conjecture.",
     tags=["volume_bound"])
pp6 = F["F21"]["start"]
steps_pp6 = [
    ("PSP23", "Introduce K, r and b_K", "introduce_variable",
     (r"Let $K \subseteq \mathbb{R}^n$ be an $n$-dimensional convex body such that", r"the barycenter of $K$."),
     r"Fix $K$ with $\mathbf{0}$ the only interior lattice point, $r=R(K)<1$, barycenter $b_K$.", "PP6", 1),
    ("PSP24", "Define K' and claim K' is inside K", "introduce_variable",
     (r"We define $K' := r(K-b_K)$.", r"b_K = x_K \in K$."),
     r"Define $K'=r(K-b_K)$ and show $K'\subseteq K$ by checking every supporting half-space.", "PP6", 2),
    ("PSP25", "Transform a supporting inequality", "introduce_variable",
     ("For this, let $u", r"\le r(c-\pro{u}{b_K})$."),
     r"For a valid inequality $\langle u,x\rangle\le c$ on $K$, $\langle u,r(x-b_K)\rangle\le r(c-\langle u,b_K\rangle)$.", "PSP24", 1),
    ("PSP26", "Reduce to x_K in K", "algebraic_manipulation",
     ("It\n  suffices to show that", r"b_K = x_K \in K$."),
     r"Suffices $r(c-\langle u,b_K\rangle)\le c$, equivalent to $\langle u,x_K\rangle\le c$, true since $x_K\in K$.", "PSP24", 2),
    ("PSP27", "K' satisfies Ehrhart's hypotheses", "other",
     (r"Therefore, $K'$ is an $n$-dimensional convex body", "interior lattice points."),
     r"$K'$ has barycenter $\mathbf{0}$ and no interior lattice point besides $\mathbf{0}$.", "PP6", 3),
    ("PSP28", "Volume scaling links the two bounds", "algebraic_manipulation",
     (r"Since ${\rm vol}(K') = r^n {\rm vol}(K)$", r"(n+1)^n/(n! r^n)$."),
     r"${\rm vol}(K')=r^n{\rm vol}(K)$, so the two volume bounds are equivalent.", "PP6", 4),
    ("PSP29", "Equality case", "conclude",
     ("It remains to consider the equality case.", "we have $K=K'$."),
     r"If $K'=(n+1)\Delta_n$, its facet-interior lattice points prevent $K\supsetneq K'$, so $K=K'$.", "PP6", 5),
]
add_steps(steps_pp6, pp6)

node(span("From the proof we get the following generalization of", r"Theorem~\ref{main}."),
     id="PP7", type="proof", name="Proof of Corollary 3.5", confidence=0.7, proves="CP1",
     proof_strategy=["direct"],
     statement_short="Apply the reduction $K\\mapsto K'=r(K-b_K)\\subseteq K$ from the proof of Proposition 3.4 and then Theorem 1.4.",
     tags=["volume_bound"])
node(fact("F22"), id="CP1", type="corollary", name="Generalized Ehrhart conjecture for bodies in duals of lattice polytopes",
     confidence=1.0,
     assumptions=[r"any $n$-dimensional convex body $K \subseteq \mathbb{R}^n$ that is contained in the dual polytope of a lattice polytope"],
     conclusions=[r"The conclusion of Conjecture~\ref{ehrhart-general} holds"],
     statement_short="The generalized Ehrhart bound and equality case hold for every convex body inside the dual of a lattice polytope.",
     tags=["volume_bound", "equality_case"])
node(span(r"In particular, this implies a convex-geometric proof of Theorem~\ref{thm-bb-ricci}.",
          r"Theorem~\ref{thm-bb-ricci}."),
     id="PP8", type="proof", name="Convex-geometric proof of Theorem 3.1", confidence=0.7, proves="TP10",
     proof_strategy=["direct"],
     statement_short="Apply Corollary 3.5 to $K=Q^*$ using $c_1(X)^n=n!\\,{\\rm vol}(Q^*)$ and Li's $R(X)=R(Q^*)$.",
     tags=["toric_geometry"])
node(fact("F23"), id="CP2", type="corollary", name="Equality case of the Ricci-curvature degree bound", confidence=1.0,
     assumptions=[r"In the situation of Theorem~\ref{thm-bb-ricci}"],
     conclusions=[r"$c_{1}(X)^{n}=\left(\frac{n+1}{R(X)}\right)^{n}$ if and only if $X \cong \mathbb{P}^n$"],
     equivalent_conditions=[r"$c_{1}(X)^{n}=\left(\frac{n+1}{R(X)}\right)^{n}$", r"$X \cong \mathbb{P}^n$"],
     statement_short=r"For toric Fano manifolds, $c_1(X)^n=((n+1)/R(X))^n$ holds only for $\mathbb{P}^n$.",
     tags=["equality_case", "ricci_curvature", "projective_space"])
node(fact("F24"), id="PP9", type="proof", name="Proof of Corollary 3.6", confidence=1.0, proves="CP2",
     proof_strategy=["direct"],
     statement_short="Translate via $c_1^n=n!\\,{\\rm vol}(Q^*)$ and $R(X)=R(Q^*)$, apply Corollary 3.5; the converse is a direct check on $\\mathbb{P}^n$.",
     tags=["toric_geometry"])
pp9 = F["F24"]["start"]
steps_pp9 = [
    ("PSP30", "Recall the toric dictionary", "setup",
     ("Recall that $c_1(X)^n", r"$R(X)=R(Q^*)$."), r"Recall $c_1(X)^n=n!\,{\rm vol}(Q^*)$ and $R(X)=R(Q^*)$.", "PP9", 1),
    ("PSP31", "Equality forces projective space", "apply_lemma",
     ("Hence, if equality in", r"thus $X \cong \mathbb{P}^n$."),
     r"Equality plus Corollary 3.5 makes $Q^*\cong(n+1)\Delta_n$, so $X\cong\mathbb{P}^n$.", "PP9", 2),
    ("PSP32", "Converse for projective space", "conclude",
     ("On the other hand, if $X", r"$R(X)=1$."), r"$\mathbb{P}^n$ has $c_1^n=(n+1)^n$ and $R=1$.", "PP9", 3),
]
add_steps(steps_pp9, pp9)

node(span("Finally, let us remark that Debarre showed", r"on $\sqrt[n]{c_{1}(X)^{n}}$."),
     id="TP12", type="theorem", name="Debarre: no polynomial bound on the degree of toric Fano n-folds",
     confidence=0.8, origin="external", origin_citation="Debarre 2001, p.139",
     assumptions=[r"a general toric Fano $n$-fold $X$"],
     conclusions=[r"there is no polynomial bound on $\sqrt[n]{c_{1}(X)^{n}}$"],
     tags=["degree_bound", "toric_geometry"])
node(span("In particular, there are\nexamples of toric Fano", r"for $n \to \infty$."),
     id="ClP7", type="claim", name="Ricci lower bound tends to zero for some toric Fano n-folds",
     confidence=0.7, rigor="semi_formal", assumptions=[],
     conclusions=[r"there are examples of toric Fano $n$-folds $X_n$ such that $R(X_n) \to 0$ for $n \to \infty$"],
     tags=["ricci_curvature", "asymptotics"])

# ===================== edges =====================
# Section 1
edge("TP1", "CnjP1", "generalizes", 0.85, "named")        # "generalization of Minkowski's theorem"
edge("DP2", "TP1", "uses", 0.8, "term")
edge("DP1", "TP1", "uses", 0.75, "term")
edge("DP1", "DP2", "uses", 0.75, "term")
edge("DP1", "DP3", "uses", 0.8, "term")
edge("DP1", "CnjP1", "uses", 0.8, "term")
edge("DP3", "CnjP1", "uses", 0.85, "term")
edge("DP4", "CnjP1", "uses", 0.85, "term")
edge("CnjP1", "TP2", "uses", 0.85, "named", mention=True)
edge("CnjP1", "TP3", "uses", 0.8, "named", mention=True)
edge("DP1", "TP4", "uses", 0.75, "term")
edge("TP4", "ClP1", "uses", 0.9, "named")                 # "combine this result"
edge("TP1", "ClP1", "uses", 0.85, "named")                # "Minkowski's first theorem"
edge("CnjP1", "RP1", "uses", 0.8, "named", mention=True)  # "the conjectural upper bound"
edge("DP6", "DP7", "uses", 0.8, "term")
edge("DP6", "ClP2", "uses", 0.85, "term")
edge("DP7", "ClP2", "uses", 0.85, "term")
edge("DP5", "ClP2", "uses", 0.75, "term")
edge("DP7", "DP8", "uses", 0.85, "term")
edge("DP6", "DP8", "uses", 0.85, "term")
edge("DP6", "DP9", "uses", 0.85, "term")
edge("DP9", "DP10", "uses", 0.85, "term")
edge("DP10", "ClP3", "uses", 0.85, "term")
edge("DP7", "ClP3", "uses", 0.8, "term")
edge("DP3", "ClP3", "uses", 0.8, "term")
edge("DP4", "ClP3", "uses", 0.8, "term")
edge("DP10", "TP5", "uses", 0.85, "term")
edge("DP7", "TP5", "uses", 0.8, "term")
edge("DP10", "ClP4", "uses", 0.85, "term")
edge("DP7", "ClP4", "uses", 0.8, "term")
edge("TP5", "RP2", "uses", 0.8, "inferred")
edge("ClP4", "RP2", "uses", 0.8, "inferred")
edge("CnjP1", "RP2", "uses", 0.85, "named", mention=True)
edge("DP10", "TP6", "uses", 0.85, "term")
edge("ClP3", "PrP1", "uses", 0.75, "inferred")            # statement refers to X = P^n
# proof of Prop 1.3
edge("TP7", "PP1", "uses", 0.9, "named")                  # "the following main result"
edge("ClP4", "PP1", "uses", 0.75, "inferred")
edge("TP5", "PP1", "uses", 0.75, "inferred")
edge("ClP3", "PP1", "uses", 0.75, "inferred")
edge("DP7", "TP7", "uses", 0.85, "term")
edge("DP6", "TP7", "uses", 0.85, "term")
edge("DP1", "TP7", "uses", 0.8, "term")
edge("TP7", "ClP5", "uses", 0.9, "named", mention=True)   # "the condition in the theorem"
edge("DP6", "ClP5", "uses", 0.8, "term")
edge("ClP5", "ExP1", "illustrates", 0.85, "named")        # "does not satisfy this condition"
edge("TP7", "ExP1", "illustrates", 0.75, "inferred")
edge("DP1", "ExP1", "uses", 0.75, "term")
edge("DP7", "ExP1", "uses", 0.75, "term")
edge("TP7", "ClP6", "specializes", 0.85, "named")         # "In particular"
edge("DP8", "ClP6", "uses", 0.85, "term")
edge("CnjP1", "ClP6", "uses", 0.85, "named")
edge("TP6", "PrP1", "uses", 0.9, "named")                 # situation of Theorem (ref) also auto
edge("CnjP1", "TP6", "uses", 0.6, "named", mention=True)  # TP6 is the solved toric form

# proof of Theorem 1.4
edge("DP7", "PP2", "uses", 0.8, "term")
edge("DP6", "PP2", "uses", 0.8, "term")
edge("DP8", "PP2", "uses", 0.85, "term")
edge("DP3", "PP2", "uses", 0.8, "term")
edge("DP4", "PP2", "uses", 0.8, "term")
edge("DP1", "TP8", "uses", 0.8, "term")
edge("DP8", "LP1", "uses", 0.85, "term")
edge("DP8", "LP2", "uses", 0.8, "term")
edge("PSP10", "LP2", "uses", 0.9, "named")                # "In this situation"
edge("LP1", "PSP22", "uses", 0.9, "named")
edge("PSP3", "PSP4", "uses", 0.8, "inferred")
edge("PSP4", "PSP6", "uses", 0.8, "inferred")
edge("PSP5", "PSP6", "uses", 0.8, "inferred")
edge("PSP2", "PSP6", "uses", 0.8, "inferred")
edge("PSP6", "PSP7", "uses", 0.8, "inferred")
edge("PSP7", "PSP8", "uses", 0.75, "inferred")
edge("PSP8", "PSP10", "uses", 0.8, "inferred")
edge("PSP7", "PSP10", "uses", 0.8, "inferred")
edge("PSP11", "PSP12", "uses", 0.8, "inferred")           # m_i := 1+e_i in a unique facet
edge("PSP12", "PSP13", "uses", 0.8, "inferred")
edge("PSP13", "PSP14", "uses", 0.8, "inferred")
edge("PSP14", "PSP15", "uses", 0.8, "inferred")
edge("PSP13", "PSP15", "uses", 0.8, "named")              # "observed above"
edge("PSP15", "PSP19", "uses", 0.8, "inferred")
edge("PSP14", "PSP19", "uses", 0.8, "inferred")
edge("PSP16", "PSP17", "uses", 0.75, "inferred")
edge("PSP17", "PSP18", "uses", 0.8, "inferred")
edge("PSP21", "PSP22", "uses", 0.8, "inferred")
# Remark 2.3
edge("TP8", "TP9", "uses", 0.85, "named", mention=True)   # characterizes equality in (1)
edge("TP9", "PP5", "uses", 0.9, "named")
edge("PP5", "TP7", "proves", 0.7, "named", alternative=True)  # "the proof can be substantially simplified"                  # "applies this result"
edge("PP2", "PP5", "uses", 0.75, "named")                 # R=phi(P) "again", notation of the proof
edge("DP4", "PP5", "uses", 0.75, "term")
# Section 3
edge("DP10", "DP11", "uses", 0.7, "term")
edge("TP6", "TP10", "generalizes", 0.9, "named")          # "generalization of Theorem ref"
edge("DP11", "TP10", "uses", 0.85, "term")
edge("DP1", "DP12", "uses", 0.8, "term")
edge("DP9", "TP11", "uses", 0.85, "term")
edge("DP11", "TP11", "uses", 0.85, "term")
edge("DP12", "TP11", "uses", 0.85, "term")
edge("DP7", "TP11", "uses", 0.8, "term")
edge("DP12", "CnjP2", "uses", 0.9, "term")
edge("DP3", "CnjP2", "uses", 0.8, "term")
edge("DP4", "CnjP2", "uses", 0.8, "term")
edge("CnjP1", "CnjP2", "generalizes", 0.8, "named")       # "natural generalization of Ehrhart's conjecture"
edge("DP12", "PP6", "uses", 0.85, "term")
edge("DP1", "PP6", "uses", 0.8, "term")
edge("DP1", "CnjP2", "uses", 0.8, "term")
edge("DP1", "CP1", "uses", 0.8, "term")
edge("DP1", "PP2", "uses", 0.8, "term")
edge("DP3", "PP9", "uses", 0.8, "term")
edge("DP4", "PP6", "uses", 0.75, "term")
edge("PSP23", "PSP24", "uses", 0.75, "inferred")
edge("PSP25", "PSP26", "uses", 0.8, "inferred")
edge("PSP24", "PSP27", "uses", 0.8, "inferred")
edge("PSP27", "PSP28", "uses", 0.75, "inferred")
edge("PSP24", "PSP29", "uses", 0.8, "inferred")
edge("PP6", "PP7", "uses", 0.9, "named")                  # "From the proof"
edge("TP7", "CP1", "generalizes", 0.9, "named")           # "generalization of Theorem ref"
edge("DP6", "CP1", "uses", 0.8, "term")
edge("DP7", "CP1", "uses", 0.8, "term")
edge("TP10", "PP8", "uses", 0.95, "ref", mention=True)     # the \ref names what is proved
edge("CP1", "PP8", "uses", 0.85, "named")                 # "this implies"
edge("ClP4", "PP8", "uses", 0.7, "inferred")
edge("TP11", "PP8", "uses", 0.7, "inferred")
edge("CP1", "PP9", "uses", 0.9, "named")                  # "the previous corollary"
edge("ClP4", "PP9", "uses", 0.85, "named")                # "Recall that"
edge("TP11", "PP9", "uses", 0.85, "named")
edge("ClP3", "PP9", "uses", 0.8, "inferred")
edge("ClP3", "CP2", "uses", 0.7, "inferred")
edge("DP11", "CP2", "uses", 0.8, "term")
edge("PSP30", "PSP31", "uses", 0.8, "inferred")
edge("CP1", "PSP31", "uses", 0.9, "named")
edge("DP10", "TP12", "uses", 0.8, "term")
edge("TP12", "ClP7", "uses", 0.85, "named")               # "In particular"
edge("TP10", "ClP7", "uses", 0.7, "inferred")             # degree bound forces R -> 0
edge("DP11", "ClP7", "uses", 0.8, "term")

graph = {
    "metadata": {
        "title": "On the equality case in Ehrhart's volume conjecture",
        "arxiv_id": "1205.1270", "authors": ["Benjamin Nill", "Andreas Paffenholz"], "year": 2012,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP2"],
             "note": "Section 2 is the proof of Theorem 1.4 without a proof environment; PP2 spans it from its first sentence to the \\qed, leaving out Remark 2.3 that follows the \\qed in the same section."},
            {"category": "type_uncertain", "nodes": ["TP8"],
             "note": "Numbered equation (1) is named Grünbaum's inequality, so it is retyped as an external theorem; its hypotheses are in the preceding sentence and quoted in assumptions."},
            {"category": "type_uncertain", "nodes": ["PP5", "RP4"],
             "note": "Remark 2.3 contains a second proof of the equality case of Theorem 1.4; kept the remark and nested a proof node PP5 with an alternative proves edge to TP7."},
            {"category": "type_uncertain", "nodes": ["PP8"],
             "note": "The sentence 'this implies a convex-geometric proof of Theorem 3.1' is taken as a one-sentence proof of the external Theorem 3.1; its \\ref is marked as a mention to avoid a proof-result loop."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
for w in report.get("warnings", []):
    print("WARN", w)
assert not report["errors"], report["errors"]
json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in report.items() if k not in ("warnings",)})
