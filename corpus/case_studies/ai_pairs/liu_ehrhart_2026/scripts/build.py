"""Build the SARANGA v7 extraction of Liu 2026, "The equality case of Ehrhart's
volume conjecture" (arXiv 2608.01040).

Every node, its type and its span were chosen by reading the prepared source;
this script only slices those spans out of the source of latex_facts.py, adds
the edges, and runs finalize()."""
import json, re, subprocess, sys, datetime, os, bisect
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize, node_spans
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/liu_ehrhart_2026"
TEX = f"{CASE}/arxiv_src/Ehrhart_volume_v2.tex"
OUT = f"{CASE}/liu_ehrhart_2026.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_liu_ehrhart_2026")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
HEAD = [s for s in facts["sections"] if s.get("inside") is None]


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def section_at(pos):
    sec = ""
    for s in HEAD:
        if s["start"] <= pos:
            sec = (f"{s['number']} {s['title']}" if s.get("number") else s["title"])
    return sec


def span(start, end, after=0, close=False):
    """Verbatim span from `start` through `end` (first occurrences after `after`).
    close=True extends the span through the display closer that follows `end`."""
    i = SRC.index(start, after)
    j = SRC.index(end, i) + len(end)
    if close:
        m = re.compile(r"\s*(\\\]|\\end\{[a-z*]+\})").match(SRC, j)
        assert m, end
        j = m.end()
    return ws(SRC[i:j]), i


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]])


nodes, edges = [], []
POS = {}


def node(pos=None, **kw):
    kw.setdefault("origin", "paper")
    if pos is None and kw.get("_fact"):
        pos = F[kw["_fact"]]["start"]
    kw.pop("_fact", None)
    kw["section"] = section_at(pos)
    POS[kw["id"]] = pos
    nodes.append(kw)
    return kw


def env(fid, **kw):
    return node(_fact=fid, statement=fact(fid), **kw)


def prose(start, end, after=0, close=False, **kw):
    st, i = span(start, end, after, close)
    return node(pos=i, statement=st, **kw)


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


def mention(s, t, conf=0.95):
    edges.append({"source": s, "target": t, "type": "uses", "confidence": conf, "mention": True})


PSP = [0]
TRAIL = re.compile(r"(\s|\\smallskip|\\noindent|\\medskip)+$")


def steps(parent, lo, hi, specs, conf_default=0.75):
    """specs: (start_phrase, name, subclass, short[, children]); each step runs from its
    start phrase to the next sibling's start (or `hi`)."""
    starts, cur = [], lo
    for sp in specs:
        i = SRC.index(sp[0], cur, hi)
        starts.append(i)
        cur = i + 1
    ids = []
    for k, sp in enumerate(specs):
        a = starts[k]
        b = starts[k + 1] if k + 1 < len(specs) else hi
        text = TRAIL.sub("", SRC[a:b])
        PSP[0] += 1
        sid = f"PSP{PSP[0]}"
        conf = 0.95 if sp[0].startswith("\\textbf{Step") else conf_default
        n = node(pos=a, id=sid, type="proof_step", name=sp[1], statement=ws(text),
                 subclass=sp[2], statement_short=sp[3], parent_id=parent, step_order=k + 1,
                 confidence=conf, origin=OR.get(parent, "paper"))
        ids.append(sid)
        if len(sp) > 4 and sp[4]:
            steps(sid, a, a + len(text), sp[4])
    STEPS[parent] = ids
    return ids


STEPS = {}
OR = {}

def proof(pid, fid, target, name, short, strategy, specs=None, **kw):
    n = env(fid, id=pid, type="proof", name=name, confidence=1.0, proof_strategy=strategy,
            statement_short=short, **kw)
    if specs:
        steps(pid, F[fid]["start"], F[fid]["end"], specs)
    return n


# ===================== 1 Introduction =====================
prose(r"Let $\Delta_n=\mathrm{conv}", r"be the standard simplex.", id="DP1", type="definition",
      name="Standard simplex", confidence=0.85, origin="external",
      origin_citation="standard (uncited)", definiendum="$\\Delta_n$", genus="the standard simplex")

env("F1", id="CnjP1", type="conjecture", name="Ehrhart's volume conjecture", confidence=1.0,
    origin="external", origin_citation="Ehrhart 1964; formulation of Nill & Paffenholz 2014",
    assumptions=["Let $K\\subset\\mathbb R^n$ be an $n$-dimensional convex body whose barycenter is the origin.",
                 "the origin is the only interior lattice point of $K$"],
    conclusions=["\\mathrm{vol}(K)\\leq\\frac{(n+1)^n}{n!},",
                 "equality holds if and only if $K$ is unimodularly equivalent to $(n+1)\\Delta_n$"],
    statement_short="A centered convex body whose only interior lattice point is the origin has volume at most $(n+1)^n/n!$, with equality only for unimodular copies of $(n+1)\\Delta_n$.",
    tags=["lattice_points", "convex_bodies", "volume_bound", "equality_case"])

prose(r"Ehrhart proved the inequality in dimension $2$", r"(see \cite{NP14}).", id="TP1",
      type="theorem", name="Ehrhart's inequality in dimension 2 and for simplices", confidence=0.8,
      origin="external", origin_citation="Ehrhart 1955; Ehrhart 1979",
      statement_short="The inequality of Ehrhart's conjecture holds in dimension 2 and for simplices in every dimension.",
      tags=["volume_bound", "simplices"])
prose(r"For an arbitrary centered body $K$ as in Conjecture", r"exponentially far from the conjectured one.",
      id="RP1", type="remark", name="Known exponential volume bounds", confidence=0.7,
      origin="external",
      origin_citation="Milman & Pajor 2000; Henk, Henze & Hernandez Cifre 2016; Huang et al. 2022; Campos et al. 2024; Klartag & Lehec 2025",
      statement_short="Known general bounds for such bodies are $4^n$, $4^ne^{-c\\sqrt n}$ and $4^ne^{-cn}$, all exponentially far from $(n+1)^n/n!$.",
      tags=["volume_bound", "literature"])
prose(r"Berman and Berndtsson proved the inequality for centered rational polytopes",
      r"is recorded in \cite[Remark~3.2]{BB17}.", id="TP2", type="theorem",
      name="Berman-Berndtsson cases of Ehrhart's inequality", confidence=0.75, origin="external",
      origin_citation="Berman & Berndtsson 2017",
      statement_short="The inequality holds for centered rational polytopes with a primitive facet presentation with facet constants at most 1, and for bodies in the positive orthant with barycenter $(1,\\dots,1)$.",
      tags=["volume_bound", "complex_analytic_methods"])
prose(r"Nill and Paffenholz proved the inequality for convex bodies contained in the polar",
      r"for general convex bodies as \cite[Conjecture~1.1]{NP14}.", id="TP3", type="theorem",
      name="Nill-Paffenholz theorem for bodies in the polar of a lattice polytope", confidence=0.75,
      origin="external", origin_citation="Nill & Paffenholz 2014",
      statement_short="The inequality and its equality case hold for convex bodies contained in the polar of a lattice polytope.",
      tags=["volume_bound", "equality_case"])

env("F2", id="TP4", type="theorem", name="Inequality part of Ehrhart's volume conjecture (OpenAI)",
    confidence=1.0, origin="external", origin_citation="OpenAI 2026, Chapter 8, Theorem 1.1",
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with barycenter $0$.",
                 "$\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$"],
    conclusions=["\\mathrm{vol}(K)\\leq\\frac{(n+1)^n}{n!}."],
    statement_short="A centered full-dimensional convex body whose only interior lattice point is $0$ has volume at most $(n+1)^n/n!$.",
    tags=["volume_bound", "lattice_points"])

prose(r"On the other hand, Fujita \cite[Theorem~1.1]{Fuj18} proved", r"one must have $X\cong\mathbb P^d$.",
      id="TP5", type="theorem", name="Fujita's equality case for Kahler-Einstein Fano manifolds",
      confidence=0.85, origin="external", origin_citation="Fujita 2018, Theorem 1.1",
      assumptions=["a K\\\"ahler--Einstein Fano manifold satisfies $(-K_X)^d=(d+1)^d$"],
      conclusions=["one must have $X\\cong\\mathbb P^d$"],
      statement_short="A Kahler-Einstein Fano manifold of maximal volume $(d+1)^d$ is projective space.",
      tags=["fano_manifolds", "k_stability", "equality_case"])
prose(r"More precisely, if $X$ is an $n$-dimensional K-semistable", r"\cite[Theorems~13(2) and~36]{Liu18}.",
      id="TP6", type="theorem", name="Liu's characterization of P^n among K-semistable Q-Fano varieties",
      confidence=0.85, origin="external", origin_citation="Y. Liu 2018, Theorems 13(2) and 36",
      assumptions=["$X$ is an $n$-dimensional K-semistable $\\mathbb Q$-Fano variety", "$(-K_X)^n=(n+1)^n$"],
      conclusions=["$X\\cong\\mathbb P^n$"],
      statement_short="A K-semistable Q-Fano variety of maximal volume is projective space.",
      tags=["fano_manifolds", "k_stability", "equality_case"])

env("F3", id="TP7", type="theorem", name="Equality case of Ehrhart's volume conjecture", confidence=1.0,
    main=True,
    assumptions=["Let $n$ be a positive integer and let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with barycenter $0$",
                 "$\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$", "\\mathrm{vol}(K)=\\frac{(n+1)^n}{n!}."],
    conclusions=["Then $K=U\\bigl((n+1)\\Delta_n-(1,\\dots,1)\\bigr)$ for some $U\\in\\mathrm{GL}_n(\\mathbb Z)$."],
    statement_short="Every centered body with unique interior lattice point $0$ and volume $(n+1)^n/n!$ is a unimodular image of the centered simplex $(n+1)\\Delta_n-(1,\\dots,1)$.",
    tags=["equality_case", "lattice_points", "convex_bodies", "simplices"])
env("F4", id="RP2", type="remark", name="Theorem 1.3 resolves the equality part of the conjecture",
    confidence=1.0,
    statement_short="Theorem 1.3 is the equality part of Ehrhart's conjecture in the Nill-Paffenholz form (the barycenter fixes the translation); with Theorem 1.2 it completes the conjecture.",
    tags=["equality_case"])

# ---- Sketch of the proof (prose proof sketch filling the unnumbered subsection) ----
sk, ski = span(r"The argument for Theorem~\ref{thm:main} has two halves",
               r"proves $A\in\mathrm{GL}_n(\mathbb Z)$ and hence Theorem~\ref{thm:main}.")
node(pos=ski, id="PP1", type="proof", name="Sketch of the proof of the main theorem", statement=sk,
     confidence=0.85, proves="TP7", proof_strategy=["direct", "other"],
     statement_short="Proof sketch: an analytic half (all-point jet-sum saturation, radial degeneration to toric rays, Prekopa-Leindler rigidity, dense pyramid apices give a simplex) and an arithmetic half (critical-lattice uniqueness via Hajos).",
     tags=["proof_sketch"])
skend = ski + len(SRC[ski:SRC.index(r"and hence Theorem~\ref{thm:main}.", ski)]) + len(r"and hence Theorem~\ref{thm:main}.")
steps("PP1", ski, skend, [
    (r"The argument for Theorem~\ref{thm:main} has two halves", "Frame of the argument from OpenAI's proof", "setup",
     "Use the BB13 potential, the monomial bases of the weighted spaces and Bergman convexity of OAI26 as the frame."),
    (r"First, the volume hypothesis pins", "Saturation of jet filtrations at every point", "bound_estimate",
     "The volume hypothesis forces $L_p(t)=nt$ at every base point by squeezing a jet count against a Schwarz bound."),
    (r"Second, the saturation has discrete consequences", "Hypersurface exclusion and widths", "other",
     "Discrete consequences: no low-degree hypersurface through $S_k$, all lattice widths at least $n+1$."),
    (r"Third, and this is the key new device", "Radial degeneration to pyramids and a simplex", "other",
     "Degenerate the base point radially, pass to translation rays by Prekopa-Leindler rigidity, obtain pyramids with minimizing apices, hence a simplex $K=AS_n$."),
    (r"Fourth, the arithmetic half is a critical-lattice theorem", "Critical-lattice uniqueness", "conclude",
     "$\\mathbb Z^n$ is the only determinant-one lattice avoiding $\\mathrm{int}(S_n)$, so $A\\in\\mathrm{GL}_n(\\mathbb Z)$."),
])

prose(r"We remark that the starting point of this paper is the observation",
      r"in turn have no convex-geometric analogues.", id="RP3", type="remark",
      name="Seshadri constant and lattice width correspondence", confidence=0.65,
      statement_short="Fujita's Seshadri-constant saturation corresponds to the lattice-width saturation of Corollary 4.5; the second half of the proof has no Fano-side counterpart.",
      tags=["k_stability", "lattice_width", "analogy"])
env("F5", id="RP4", type="remark", name="A dictionary between Fano manifolds and convex bodies",
    confidence=1.0,
    statement_short="Heuristic dictionary pairing Fano-side notions (sections, filtrations, Seshadri constants, Berndtsson convexity) with the convex-side ingredients of the proof.",
    tags=["analogy", "k_stability"])

# ===================== 2 Preliminaries =====================
prose(r"We work in $\mathbb R^n$ with the standard lattice", r"for the standard Euclidean pairing and norm.",
      id="DP2", type="definition", name="Basic notation: lattice, volume, standard basis, pairing",
      confidence=0.8, origin="external", origin_citation="standard (uncited)",
      definiendum=["$\\mathrm{vol}$", "$e_1,\\dots,e_n$", "$\\langle\\cdot,\\cdot\\rangle$", "$|\\cdot|$"])
prose(r"A \emph{convex body} $K\subset\mathbb R^n$ is a compact convex set", r"if its interior $\mathrm{int}(K)$ is nonempty.",
      id="DP3", type="definition", name="Convex body; full-dimensional", confidence=0.9, origin="external",
      origin_citation="standard (uncited)", definiendum=["convex body", "full-dimensional", "$\\mathrm{int}(K)$"],
      genus="compact convex set")
prose(r"The \emph{barycenter} of a full-dimensional convex body", r"\int_Ky\,dy$.", id="DP4", type="definition",
      name="Barycenter", confidence=0.9, origin="external", origin_citation="standard (uncited)",
      definiendum="barycenter")
prose(r"The \emph{support function} of $K$ is", r"\langle y,x\rangle$.", id="DP5", type="definition",
      name="Support function", confidence=0.9, origin="external", origin_citation="standard (uncited)",
      definiendum="support function")
prose(r"For a nonzero $u\in\mathbb Z^n$, the \emph{lattice width}", r"\min_{x\in K}\langle u,x\rangle.",
      close=True, id="DP6", type="definition", name="Lattice width", confidence=0.9, origin="external",
      origin_citation="standard (uncited)", definiendum="lattice width")
prose(r"Throughout the paper we write", r"suppressing $K$ from the notation when it is clear from the context.",
      id="DP7", type="definition", name="Centered standard simplex S_n and interior lattice points S_k(K)",
      confidence=0.85, definiendum=["$S_n$", "$S_k(K)$", "$d_k$"],
      also_stated_at=["Write $S_n=(n+1)\\Delta_n-(1,\\dots,1)$ for the centered standard simplex."],
      statement_short="$S_n=(n+1)\\Delta_n-(1,\\dots,1)$; $S_k(K)$ is the set of lattice points of $\\mathrm{int}(kK)$ and $d_k$ its size.")
prose(r"No confusion with the simplex $S_n$ will arise", r"we write $S_k(S_n)$.", id="DP27", type="definition",
      name="Notation S_k(S_n) for the simplex", confidence=0.7, definiendum="$S_k(S_n)$")
env("F7", id="LP1", type="lemma", name="Facet description and basic properties of S_n", confidence=1.0,
    conclusions=["S_n=\\{x\\in\\mathbb R^n:x_i\\geq-1\\text{ for every }i\\text{ and }x_1+\\dots+x_n\\leq1\\},",
                 "$S_n$ is full-dimensional with barycenter $0$, $\\mathrm{vol}(S_n)=(n+1)^n/n!$, and $\\mathrm{int}(S_n)\\cap\\mathbb Z^n=\\{0\\}$"],
    assumptions=[],
    statement_short="$S_n$ is cut out by $x_i\\geq-1$, $\\sum x_i\\leq1$; it is centered, has volume $(n+1)^n/n!$ and only $0$ as interior lattice point.",
    tags=["simplices", "lattice_points"])
proof("PP2", "F8", "LP1", "Proof of Lemma 2.1", "Direct computation from the vertices of $S_n$.", ["direct"], [
    (r"The vertices of $S_n$ are", "Vertices and facet description", "introduce_variable", "List the vertices and read off the facet inequalities."),
    (r"The barycenter of a simplex is the arithmetic mean", "Barycenter", "invoke_identity", "The vertex mean is $0$."),
    (r"The volume is", "Volume", "algebraic_manipulation", "Scale $\\mathrm{vol}(\\Delta_n)$."),
    (r"Finally, if $x\in\mathrm{int}(S_n)", "Only interior lattice point", "conclude", "Integrality forces $x=0$."),
])
prose(r"On the complex torus $X=(\mathbb C^*)^n$ we use", r"and we set $d\nu=dx\,d\theta$.", id="DP8",
      type="definition", name="Complex torus, logarithmic coordinates and the measure dnu", confidence=0.85,
      definiendum=["$X$", "$z_i$", "$d\\theta$", "$d\\nu$"],
      statement_short="$X=(\\mathbb C^*)^n$ with $z_i=\\exp(x_i/2+i\\theta_i)$ and $d\\nu=dx\\,d\\theta$.")
prose(r"For a Laurent monomial $z^m=", r"we have $|z^m|^2=e^{\langle m,x\rangle}$.", id="DP9",
      type="definition", name="Laurent monomial z^m", confidence=0.7, definiendum="$z^m$")
prose(r"A function on $X$ is \emph{torus-invariant}", r"without further comment.", id="DP10",
      type="definition", name="Torus-invariant function", confidence=0.9, definiendum="torus-invariant",
      differentia=["it depends only on $x$"])

env("F9", id="TP8", type="theorem", name="Berman-Berndtsson existence of the real Monge-Ampere potential",
    confidence=1.0, origin="external", origin_citation="Berman & Berndtsson 2013, Theorem 1.1",
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with $0\\in\\mathrm{int}(K)$ whose barycenter is $0$."],
    conclusions=["there exists a smooth strictly convex function $\\varphi\\colon\\mathbb R^n\\to\\mathbb R$ such that $\\nabla\\varphi$ is a diffeomorphism from $\\mathbb R^n$ onto $\\mathrm{int}(K)$, $\\det(D^2\\varphi)=e^{-\\varphi}$, and $\\varphi-h_K$ is bounded on $\\mathbb R^n$"],
    statement_short="A centered body has a convex potential $\\varphi$ with $\\nabla\\varphi(\\mathbb R^n)=\\mathrm{int}(K)$, $\\det D^2\\varphi=e^{-\\varphi}$ and $\\varphi-h_K$ bounded.",
    tags=["monge_ampere", "optimal_transport", "existence"])
env("F10", id="LP2", type="lemma", name="Transport identity for the BB13 potential", confidence=1.0,
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body whose barycenter is $0$."],
    conclusions=["$0\\in\\mathrm{int}(K)$",
                 "(\\nabla\\varphi)_*\\bigl(e^{-\\varphi(x)}dx\\bigr)=\\mathbf 1_K(y)\\,dy,\\qquad\\int_{\\mathbb R^n}e^{-\\varphi}\\,dx=\\mathrm{vol}(K)."],
    statement_short="A centered body contains $0$ in its interior, and $\\nabla\\varphi$ pushes $e^{-\\varphi}dx$ to Lebesgue measure on $K$.",
    tags=["monge_ampere", "optimal_transport"])
prose(r"We call $\varphi$ a \emph{BB13 potential} of $K$.", r"potential} of $K$.", after=F["F10"]["start"],
      id="DP11", type="definition", name="BB13 potential", confidence=0.9, definiendum="BB13 potential")
proof("PP3", "F11", "LP2", "Proof of Lemma 2.3",
      "Separation arguments put $0$ in the interior; the Monge-Ampere equation turns the change of variables $y=\\nabla\\varphi(x)$ into the pushforward identity.",
      ["contradiction", "direct"], [
    (r"If $0\notin K$, strict separation", "0 lies in K", "contradiction_setup", "Separation contradicts the barycenter hypothesis."),
    (r"If $0$ were a boundary point of $K$", "0 is interior", "contradiction_setup", "A supporting functional would have positive average."),
    (r"For every bounded measurable function $a$ on $K$", "Change of variables", "substitute", "Change variables using $\\det D^2\\varphi=e^{-\\varphi}$."),
    (r"This is the pushforward identity", "Conclude", "conclude", "Take $a\\equiv1$ for the integral formula."),
])
dp12, p12 = span(r"For every positive integer $k$, let", r"does not depend on the choice of basis.",
                 after=F["F11"]["end"])
node(pos=p12, id="DP12", type="definition", statement=dp12,
     name="Weighted Laurent spaces H_k, Bergman function B_k and measures mu_k, mu", confidence=0.85,
     definiendum=["$H_k$", "$B_k$", "$\\mu_k$", "$\\mu$"],
     statement_short="$H_k$ is the space of holomorphic functions on $X$ square-integrable against $e^{-k\\varphi}$; $B_k$ its Bergman function; $\\mu_k,\\mu$ the normalized Bergman and potential measures.")
env("F12", id="EP1", type="equation", name="Bergman function and the measures mu_k, mu", confidence=1.0)
prose(r"Both $\mu_k$ and $\mu$ are probability measures", r"by Lemma~\ref{lem:potential}.", id="ClP1",
      type="claim", name="mu_k and mu are probability measures", confidence=0.7,
      assumptions=[], conclusions=["Both $\\mu_k$ and $\\mu$ are probability measures"],
      statement_short="By orthonormality, $\\dim H_k=d_k$ and $\\int e^{-\\varphi}=\\mathrm{vol}(K)$, both measures have mass one.")
prose(r"By a \emph{weight} we mean", r"as is every weight used in this paper.", id="DP13",
      type="definition", name="Weight and weighted holomorphic space", confidence=0.9,
      definiendum=["weight", "weighted holomorphic space"])
env("F13", id="LP3", type="lemma", name="Monomial basis of the weighted Laurent spaces", confidence=1.0,
    origin="external", origin_citation="OpenAI 2026, Chapter 8, Lemma 2.1",
    assumptions=["Let $K$ be a full-dimensional compact convex body with barycenter $0$ and let $\\varphi$ be a BB13 potential of $K$."],
    conclusions=["The Laurent monomials $z^m$ with $m\\in S_k(K)$ form an orthogonal basis of $H_k$.",
                 "$H_k$ is finite-dimensional of dimension $d_k=\\#S_k(K)$, and $d_k/k^n\\to\\mathrm{vol}(K)$ as $k\\to\\infty$",
                 "If moreover $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$, then $H_1=\\mathbb C$."],
    statement_short="Monomials $z^m$, $m\\in S_k$, form an orthogonal basis of $H_k$, so $\\dim H_k=d_k\\sim\\mathrm{vol}(K)k^n$; $H_1=\\mathbb C$ when $0$ is the only interior lattice point.",
    tags=["bergman_spaces", "lattice_points"])
env("F14", id="LP4", type="lemma", name="Bergman kernel asymptotics", confidence=1.0, origin="external",
    origin_citation="OpenAI 2026, Chapter 8, Lemma 2.2",
    conclusions=["\\frac1k\\log B_k\\longrightarrow\\varphi\\quad\\text{locally uniformly on }X,\\qquad\\|\\mu_k-\\mu\\|_{\\mathrm{TV}}\\longrightarrow0,"],
    statement_short="$\\frac1k\\log B_k\\to\\varphi$ locally uniformly and $\\mu_k\\to\\mu$ in total variation.",
    tags=["bergman_kernel", "asymptotics"])
env("F15", id="LP5", type="lemma", name="Support-growth basis lemma", confidence=1.0,
    assumptions=["Let $P\\subset\\mathbb R^n$ be a full-dimensional compact convex body and let $w$ be a torus-invariant weight on $X$ with $|w-h_P|$ bounded."],
    conclusions=["the Laurent monomials $z^m$ with $m\\in\\mathbb Z^n\\cap\\mathrm{int}(P)$ form an orthogonal basis of the weighted holomorphic space",
                 "$\\int_Xe^{-w}\\,d\\nu$ is finite and positive whenever $0\\in\\mathrm{int}(P)$",
                 "if $\\mathrm{int}(P)\\cap\\mathbb Z^n=\\{0\\}$, then $H(w)=\\mathbb C$"],
    statement_short="For a torus-invariant weight within bounded distance of $h_P$, the monomials with exponent in $\\mathrm{int}(P)$ form an orthogonal basis of $H(w)$.",
    tags=["bergman_spaces", "support_function"])
proof("PP4", "F16", "LP5", "Proof of Lemma 2.6",
      "Integrability of each monomial is decided by the position of $m$ relative to $P$; angular Parseval then identifies $H(w)$ with the span of the integrable monomials.",
      ["case_analysis", "direct"], [
    (r"Since $|w-h_P|$ is bounded, the squared norm", "Reduce to the integral I(m)", "setup", "Monomial norms are finite iff $I(m)<\\infty$."),
    (r"If $m\in\mathrm{int}(P)$, choose", "Interior exponents", "case_split", "For $m$ interior, $h_P\\geq\\langle m,x\\rangle+\\delta|x|$ gives $I(m)<\\infty$."),
    (r"If $m\notin P$, separation gives", "Exterior exponents", "case_split", "Exponential growth on a cone gives $I(m)=\\infty$."),
    (r"If $m\in\partial P$, choose", "Boundary exponents", "case_split", "A Lipschitz estimate on a spherical cap gives $I(m)=\\infty$."),
    (r"Now let $f$ be holomorphic on $X$", "Parseval and completeness", "invoke_identity", "Angular Parseval reduces $\\|f\\|^2$ to a sum over monomials; integrability of $e^{-w}$ when $0\\in\\mathrm{int}(P)$."),
    (r"The final assertion holds because", "Bounded change of weight", "conclude", "Equivalent norms."),
])
dp14, p14 = span(r"For $m\in S_k$ we write", r"denotes the norm of $H_k$.", after=F["F16"]["end"])
node(pos=p14, id="DP14", type="definition", statement=dp14, name="Monomial norms I_k", confidence=0.85,
     definiendum=["$I_k(u)$", "$\\|\\cdot\\|_k$"],
     statement_short="$\\|z^m\\|_k^2=I_k(m/k)$ with $I_k(u)=\\int e^{k(\\langle u,x\\rangle-\\varphi)}dx$.")
env("F17", id="EP2", type="equation", name="Norms of monomials in H_k", confidence=1.0)
prose(r"We write $s_{k,m}=z^m/\sqrt{I_k(m/k)}$", r"for the normalized monomials.", id="DP15",
      type="definition", name="Normalized monomials", confidence=0.9, definiendum="$s_{k,m}$")
prose(r"Throughout this subsection, $\alpha$ denotes", r"instantiated as the dimension $n$.", id="DP16",
      type="definition", name="Convention for alpha", confidence=0.7, definiendum="$\\alpha$")
env("F18", id="LP6", type="lemma", name="Pinching lemma for convex functions", confidence=1.0,
    assumptions=["Let $L\\colon[0,\\infty)\\to\\mathbb R$ be convex with $L(0)=0$.",
                 "$L(t)\\leq\\alpha t$ for every $t\\geq0$, that the right derivative $L'_+(0)$ exists, and that $L'_+(0)\\geq\\alpha$",
                 "$(a_k)_k$ is a real sequence with $\\liminf_ka_k\\geq\\alpha$ and $\\limsup_ka_k\\leq L'_+(0)$"],
    conclusions=["Then $L(t)=\\alpha t$ for every $t\\geq0$ and $L'_+(0)=\\alpha$.",
                 "$a_k\\to\\alpha$"],
    parts=[{"assumptions": ["Let $L\\colon[0,\\infty)\\to\\mathbb R$ be convex with $L(0)=0$.",
                            "$L(t)\\leq\\alpha t$ for every $t\\geq0$, that the right derivative $L'_+(0)$ exists, and that $L'_+(0)\\geq\\alpha$"],
            "conclusions": ["Then $L(t)=\\alpha t$ for every $t\\geq0$ and $L'_+(0)=\\alpha$."]},
           {"adds_to": 0, "assumptions": ["$(a_k)_k$ is a real sequence with $\\liminf_ka_k\\geq\\alpha$ and $\\limsup_ka_k\\leq L'_+(0)$"],
            "conclusions": ["$a_k\\to\\alpha$"]}],
    statement_short="A convex $L$ with $L(0)=0$, $L\\leq\\alpha t$ and $L'_+(0)\\geq\\alpha$ is exactly $\\alpha t$.",
    tags=["convexity"])
proof("PP5", "F19", "LP6", "Proof of Lemma 2.7", "Secant slopes of a convex function dominate its initial slope.", ["direct"], [
    (r"For a convex function on $[0,\infty)$ with $L(0)=0$", "Secant slopes", "bound_estimate", "$L(t)/t\\geq L'_+(0)\\geq\\alpha$."),
    (r"The assumed upper bound", "Pinch", "conclude", "Upper and lower bounds give $L=\\alpha t$."),
    (r"If $\liminf a_k\geq\alpha$", "Sequence", "conclude", "The sequence is squeezed to $\\alpha$."),
])
env("F20", id="LP7", type="lemma", name="Upper semicontinuity of initial slopes", confidence=1.0,
    statement_short="Initial slopes of convex functions $u_k$ converging at $0$ and bounded above by $\\psi$ have $\\limsup g_k$ at most the initial slope of $\\psi$.",
    tags=["convexity"])
proof("PP6", "F21", "LP7", "Proof of Lemma 2.8", "Bound the initial slope by a secant, take upper limits, then let $t\\downarrow0$.", ["direct"], [
    (r"Fix $t>0$. Convexity gives", "Secant bound", "bound_estimate", "$g_k\\leq(u_k(t)-u_k(0))/t$."),
    (r"Taking upper limits in $k$", "Upper limit", "bound_estimate", "Pass to $\\limsup$ in $k$."),
    (r"Letting $t\downarrow0$ proves the lemma.", "Let t go to 0", "conclude", "Take $t\\downarrow0$."),
])
env("F22", id="LP8", type="lemma", name="Initial derivative of a partition function", confidence=1.0,
    statement_short="If $(\\psi_t-\\varphi_0)/t$ is bounded in $[0,c]$ and converges a.e. to $g$, then $L=-\\log\\int e^{-(\\psi_t-\\varphi_0)}d\\mu$ has $L'_+(0)=\\int g\\,d\\mu$.",
    tags=["partition_function", "dominated_convergence"])
proof("PP7", "F23", "LP8", "Proof of Lemma 2.9", "Dominated convergence for the difference quotients of $Z$.", ["direct"], [
    (r"For $t>0$ put $h_t=", "Difference quotients", "introduce_variable", "Set $h_t=(\\psi_t-\\varphi_0)/t\\in[0,c]$."),
    (r"Since $0\leq1-e^{-y}\leq y$", "Domination", "bound_estimate", "Bound $(1-e^{-th_t})/t$ by $c$."),
    (r"Dominated convergence gives", "Dominated convergence", "apply_lemma", "$(1-Z(t))/t\\to\\int g\\,d\\mu$."),
    (r"Since $Z(t)\to Z(0)=1$", "Take logarithm", "conclude", "Differentiate $-\\log$ at $1$."),
])
env("F24", id="LP9", type="lemma", name="Reverse Fatou lemma under total-variation convergence", confidence=1.0,
    conclusions=["\\limsup_{k\\to\\infty}\\int g_k\\,d\\mu_k\\leq\\int g\\,d\\mu."],
    statement_short="With $\\mu_k\\to\\mu$ in total variation and uniformly bounded $g_k$ with $\\limsup g_k\\leq g$, $\\limsup\\int g_kd\\mu_k\\leq\\int g\\,d\\mu$.",
    tags=["measure_theory"])
proof("PP8", "F25", "LP9", "Proof of Lemma 2.10", "Replace $\\mu_k$ by $\\mu$ using total variation, then apply Fatou's lemma to $c-g_k$.", ["direct"])
env("F26", id="PrP1", type="proposition", name="Bridge proposition", confidence=1.0,
    conclusions=["Then $\\limsup_kA_k\\leq\\alpha$.",
                 "If in addition $\\liminf_kA_k\\geq\\alpha$, then $A_k\\to\\alpha$, $L'_+(0)=\\alpha$, and $L(t)=\\alpha t$ for every $t\\geq0$."],
    statement_short="If $L$ is convex, $L\\leq\\alpha t$ and $L'_+(0)=\\int g\\,d\\mu$, then $\\limsup A_k\\leq\\alpha$; a matching lower bound forces $L=\\alpha t$.",
    tags=["convexity", "measure_theory"])
proof("PP9", "F27", "PrP1", "Proof of Proposition 2.11", "Combine the reverse Fatou lemma with convexity, then pinch.", ["direct"], [
    (r"Lemma~\ref{lem:fatou} gives", "Reverse Fatou", "apply_lemma", "$\\limsup A_k\\leq L'_+(0)$."),
    (r"For every $t>0$, convexity gives", "Convexity", "bound_estimate", "$L'_+(0)\\leq L(t)/t\\leq\\alpha$."),
    (r"The remaining assertions follow", "Pinch", "conclude", "Apply Lemma 2.7."),
])

# ===================== 3 The sharp jet-sum theorem =====================
prose(r"Throughout this section, $K\subset\mathbb R^n$ is a full-dimensional", r"are as in Section~\ref{subsec:transport}.",
      id="AssumP1", type="assumption", name="Standing hypotheses of Section 3", confidence=0.85,
      statement_short="In Section 3, $K$ is a centered full-dimensional body with $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$ and $\\varphi$ a BB13 potential.")
prose(r"For $p\in X$ and a holomorphic function $s$ on $X$", r"a decreasing filtration of $H_k$ by linear subspaces.",
      id="DP17", type="definition", name="Vanishing order and the jet filtration F^j_{k,p}", confidence=0.9,
      definiendum=["$\\mathrm{ord}_p(s)$", "$F_{k,p}^j$"],
      statement_short="$F^j_{k,p}$ is the subspace of $H_k$ of functions vanishing to order at least $j$ at $p$.")
prose(r"We put", r"\sum_{j=1}^{N_k}\dim F_{k,p}^j.", after=SRC.index(r"a decreasing filtration of $H_k$ by linear subspaces."),
      close=True, id="DP18", type="definition", name="Normalized jet sum A_{k,p}", confidence=0.9,
      definiendum=["$N_k$", "$A_{k,p}$"],
      statement_short="$N_k=(n+1)k$ and $A_{k,p}$ is the normalized sum of $\\dim F^j_{k,p}$ for $j\\leq N_k$.")
env("F28", id="LP10", type="lemma", name="Jet-interpolation identity", confidence=0.9, origin="external",
    origin_citation="Perkinson 2000, Proposition 1.1 (Laurent-monomial form)",
    conclusions=["\\operatorname{codim}_{H_S}F_p^j=\\dim R_{<j}(S)=\\binom{n+j-1}{n}-\\dim I_{<j}(S).",
                 "the codimension does not depend on $p$",
                 "\\dim F_p^j\\geq\\#S-\\binom{n+j-1}{n},",
                 "with equality if and only if no nonzero polynomial of total degree less than $j$ vanishes on $S$"],
    statement_short="For monomials with exponents in $S$, the codimension of the order-$j$ vanishing subspace at any torus point equals the dimension of degree-$<j$ polynomials restricted to $S$.",
    tags=["interpolation", "jets", "polynomials"])
proof("PP10", "F29", "LP10", "Proof of Lemma 3.1",
      "The jet matrix of monomials at $p$ is the matrix $(m^\\alpha)$ times an invertible diagonal, whose rank is the dimension of restricted polynomials; rank-nullity concludes.",
      ["algebraic_manipulation"], [
    (r"Choose local holomorphic coordinates $w$ near $p$", "Local coordinates", "introduce_variable", "Use $z_i=p_ie^{w_i}$; derivatives of $z^m$ are $p^mm^\\alpha$."),
    (r"The order-less-than-$j$ jet", "Jet matrix", "algebraic_manipulation", "The codimension is the rank of $(m^\\alpha)$."),
    (r"The row span of $(m^\alpha)", "Row span is restricted polynomials", "invoke_identity", "The row span is $R_{<j}(S)$."),
    (r"Rank--nullity for the evaluation map", "Rank-nullity", "conclude", "Rank-nullity gives the formula."),
])
cl2, pc2 = span(r"Applying Lemma~\ref{lem:jet} to $S=S_k$", r"we henceforth write $A_k$ for it.")
node(pos=pc2, id="ClP2", type="claim", statement=cl2, name="Jet count in H_k and point-independence of A_{k,p}",
     confidence=0.7, assumptions=["for every $p\\in X$ and $j\\geq1$"],
     conclusions=["$A_{k,p}$ is independent of $p$"],
     statement_short="$\\dim F^j_{k,p}=d_k-r_{k,j}$ with $r_{k,j}=\\dim R_{<j}(S_k)$, so $A_{k,p}=:A_k$ does not depend on $p$.")
env("F30", id="EP3", type="equation", name="Jet count", confidence=1.0)
prose(r"Recall the integrals $I_k(u)$ from", r"denote the Legendre transform of $\varphi$.", id="DP19",
      type="definition", name="Legendre transform of phi", confidence=0.85, origin="external",
      origin_citation="standard (uncited)", definiendum="$\\varphi^*$")
env("F31", id="PrP2", type="proposition", name="Laplace asymptotic of the monomial norms", confidence=1.0,
    assumptions=["For every compact set $U\\subset\\mathrm{int}(K)$, uniformly for $u\\in U$,"],
    conclusions=["I_k(u)=e^{k\\varphi^*(u)}\\Bigl(\\frac{2\\pi}{k}\\Bigr)^{n/2}\\bigl(\\det D^2\\varphi(x_u)\\bigr)^{-1/2}(1+o(1)),\\qquad k\\to\\infty,",
                 "\\frac1k\\log\\bigl|s_{k,m_k}(x)\\bigr|^2\\longrightarrow\\langle y,x\\rangle-\\varphi^*(y)"],
    statement_short="Laplace's method gives $I_k(u)\\sim e^{k\\varphi^*(u)}(2\\pi/k)^{n/2}(\\det D^2\\varphi(x_u))^{-1/2}$ uniformly on compacts; normalized monomials have log-asymptotics $\\langle y,x\\rangle-\\varphi^*(y)$.",
    tags=["laplace_method", "asymptotics"])
proof("PP11", "F32", "PrP2", "Proof of Proposition 3.2",
      "Laplace's method: rewrite $I_k$ through the Bregman divergence, Gaussian scaling near $x_u$, and uniform exponential bounds away from it.",
      ["direct"], [
    (r"Write $H_u=D^2\varphi(x_u)$", "Bregman divergence", "introduce_variable", "Factor $I_k(u)=e^{k\\varphi^*(u)}\\int e^{-kD_u}$."),
    (r"The points $x_u$, $u\in U$, lie in a compact set", "Local quadratic bounds", "bound_estimate", "Two-sided quadratic bounds on $D_u$ and Taylor scaling near $x_u$."),
    (r"It remains to bound the complementary region uniformly.", "Reduction to the tail", "setup", "Remains to bound the region away from $x_u$."),
    (r"Since $U$ has positive distance $\delta$ from", "Tail bounds", "bound_estimate", "Linear growth from $h_K$ gives exponentially small tails."),
    (r"After the change of variables $v=x_u+r/\sqrt k$", "Gaussian limit", "other", "Dominated convergence gives the Gaussian integral."),
    (r"For the second, $|s_{k,m_k}(x)|^2", "Normalized monomials", "conclude", "Take $\\frac1k\\log$ of $e^{\\langle m_k,x\\rangle}/I_k(m_k/k)$."),
])
prose(r"For each $k$, choose an orthonormal basis $(s_{k,a})_a$ of $H_k$ adapted", r"over $j\geq0$.", id="DP20",
      type="definition", name="Orthonormal basis adapted to the filtration", confidence=0.8,
      definiendum="adapted", genus="orthonormal basis",
      differentia=["every $F_{k,p}^j$ is the span of a subset of the basis"])
dp21, p21 = span(r"Write $j_{k,a}=\mathrm{ord}_p(s_{k,a})$", r"so that $u_{k,p,0}=\frac1k\log B_k$.")
node(pos=p21, id="DP21", type="definition", statement=dp21, name="Finite filtered rays u_{k,p,t}",
     confidence=0.85, definiendum=["$j_{k,a}$", "$q_{k,a}$", "$u_{k,p,t}$"],
     statement_short="$u_{k,p,t}=\\frac1k\\log\\sum_a|s_{k,a}|^2e^{tq_{k,a}}$ with truncated vanishing orders $q_{k,a}$.")
env("F33", id="EP4", type="equation", name="Finite filtered ray", confidence=1.0)
prose(r"For an adapted basis, $\#\{a:j_{k,a}\geq j\}", r"does not depend on the choice of adapted basis.",
      id="ClP3", type="claim", name="The finite ray does not depend on the adapted basis", confidence=0.7,
      conclusions=["\\eqref{eq:finiteray} does not depend on the choice of adapted basis"],
      statement_short="Telescoping writes the ray through the reproducing kernels of the $F^j_{k,p}$, so it is basis-independent.")
dp22, p22 = span(r"The initial slope", r"takes values in $[0,n+1]$.", after=SRC.index(r"does not depend on the choice of adapted basis."))
node(pos=p22, id="DP22", type="definition", statement=dp22, name="Initial slope g_{k,p}", confidence=0.85,
     definiendum="$g_{k,p}$")
env("F34", id="EP5", type="equation", name="Initial slope of the finite ray", confidence=1.0)
env("F35", id="LP11", type="lemma", name="Envelope rays and their convexity", confidence=1.0,
    conclusions=["$\\Psi$ is plurisubharmonic on $X\\times\\mathbb C^*$ and invariant under rotations of $\\tau$",
                 "\\psi_{p,0}=\\varphi,\\qquad0\\leq\\psi_{p,t}-\\varphi\\leq(n+1)t\\quad(t\\geq0).",
                 "the function $t\\mapsto\\psi_{p,t}(z)$ is convex",
                 "$\\limsup_kg_{k,p}(z)\\leq g_p(z)$ for every $z$"],
    statement_short="The regularized limsup envelope $\\Psi$ of the finite rays is psh and rotation-invariant; its slices start at $\\varphi$, grow at most $(n+1)t$, are convex in $t$, and their initial velocity dominates $\\limsup g_{k,p}$.",
    tags=["plurisubharmonic", "envelopes", "geodesic_rays"])
proof("PP12", "F36", "LP11", "Proof of Lemma 3.3",
      "Upper-semicontinuous regularization of locally bounded psh families; Lipschitz bounds in $\\log|\\tau|^2$ pin the slice at $\\tau=1$, and Lemma 2.8 controls slopes.",
      ["direct"], [
    (r"Each $U_k$ is $\frac1k$ times the logarithm", "U_k are psh", "other", "Log of sums of squares of holomorphic functions is psh."),
    (r"Since $0\leq q_{k,a}\leq N_k=(n+1)k$", "Two-sided bound", "bound_estimate", "Truncated orders give $u_{k,p,0}\\leq u_{k,p,t}\\leq u_{k,p,0}+(n+1)t$, hence local upper bounds."),
    (r"The upper-semicontinuous regularization of a locally upper-bounded", "Psi is psh and rotation-invariant", "other", "Regularized suprema stay psh; $\\Psi$ depends only on $|\\tau|$."),
    (r"At $\tau=1$, local uniform convergence", "Slice at t=0 and slice bounds", "bound_estimate", "The Lipschitz bound shows the regularization adds nothing at $\\tau=1$."),
    (r"The restriction of the plurisubharmonic, rotation-invariant", "Convexity in t", "other", "Radial subharmonic functions are convex in $\\log|\\tau|^2$."),
    (r"Finally, for fixed $z$ the functions", "Slope comparison", "conclude", "Apply Lemma 2.8."),
])
env("F37", id="EP6", type="equation", name="Lipschitz bound for the finite rays", confidence=1.0)
env("F38", id="LP12", type="lemma", name="Berndtsson convexity of the partition function", confidence=1.0,
    conclusions=["Then $L$ is finite and convex on $[0,\\infty)$ with $L(0)=0$ and $0\\leq L(t)\\leq ct$.",
                 "$L'_+(0)=\\int_Xg\\,d\\mu_0$"],
    statement_short="For a rotation-invariant psh family of weights over a one-dimensional base space, $L(t)=-\\log$ of the normalized partition function is convex with $L'_+(0)=\\int g\\,d\\mu_0$.",
    tags=["bergman_kernel", "convexity", "partition_function"])
proof("PP13", "F39", "LP12", "Proof of Lemma 3.4",
      "Berndtsson's plurisubharmonic variation of Bergman kernels: each slice space is $\\mathbb C$, so the log Bergman kernel is $L(t)-\\log V_0$, which is convex.",
      ["direct"], [
    (r"The slice bounds give", "Bounds on Z and L", "bound_estimate", "$Z(t)\\in[e^{-ct},1]$, so $0\\leq L\\leq ct$."),
    (r"Since $\psi_t-w_0$ is bounded for each fixed $t$", "Slice spaces are C", "other", "Bounded weight change keeps the slice spaces equal to $\\mathbb C$."),
    (r"Write $d\nu=\pi^{-n}", "Change to Lebesgue measure", "introduce_variable", "Absorb the pluriharmonic density into the weight."),
    (r"By \cite[Theorem~1.1]{Ber06}", "Berndtsson's theorem", "apply_lemma", "The log Bergman kernel of slices is psh."),
    (r"Because each slice space is $\mathbb C$", "Identify the kernel", "other", "The slice Bergman kernel is $1/\\int e^{-\\psi_t}$."),
    (r"A finite rotation-invariant subharmonic function", "Convexity", "conclude", "Radial subharmonicity gives convexity of $L$."),
    (r"The final assertion is Lemma~\ref{lem:derivative}", "Initial derivative", "apply_lemma", "Apply Lemma 2.9."),
])
env("F40", id="LP13", type="lemma", name="Ball bound", confidence=1.0,
    statement_short="Near $p$, the filtered sums $\\frac1k\\log\\sum|s_{k,a}\\tau^{q_{k,a}}|^2$ are bounded by $\\sup_{B_{2r}}\\varphi+o(1)$ on the shrinking ball $|\\zeta|<r|\\tau|^{-1}$.",
    tags=["schwarz_lemma", "bounds"])
proof("PP14", "F41", "LP13", "Proof of Lemma 3.5",
      "Submean inequality, improved by the one-variable Schwarz lemma for functions vanishing to order $j$.",
      ["direct"], [
    (r"The measure identity follows from", "Measure identity", "other", "Express $d\\nu$ in the coordinates $\\zeta$."),
    (r"If $s\in H_k$ has norm one", "Submean bound", "bound_estimate", "Unit vectors are bounded by $C_re^{kM_r/2}$ on $B_r$."),
    (r"If $s$ vanishes to order $j$ at $p$", "Schwarz lemma", "bound_estimate", "Vanishing order $j$ gives the factor $(|\\zeta|/r)^j$."),
    (r"For $|\zeta||\tau|<r$", "Sum over basis", "conclude", "Sum $d_k$ terms and take $\\frac1k\\log$."),
])
env("F42", id="LP14", type="lemma", name="Schwarz bound L_p(t) <= nt", confidence=1.0,
    assumptions=["Assume $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$, fix $p\\in X$"],
    conclusions=["L_p(t)\\leq nt\\qquad\\text{for every }t\\geq0."],
    statement_short="The envelope partition function at any base point grows at most like $nt$.",
    tags=["schwarz_lemma", "partition_function", "bound"])
proof("PP15", "F43", "LP14", "Proof of Lemma 3.6",
      "The ball bound keeps $\\psi_{p,t}$ bounded on a ball of volume $\\asymp e^{-nt}$, giving $L_p\\leq nt+D$; convexity removes $D$.",
      ["direct"], [
    (r"Fix $r>0$ and the coordinates of Lemma~\ref{lem:ballbound}.", "Error term vanishes", "setup", "The error $\\frac1k\\log(C_r^2d_k)\\to0$."),
    (r"The bound of Lemma~\ref{lem:ballbound} holds on the open subset", "Envelope bound on a ball", "bound_estimate", "The bound survives regularization: $\\psi_{p,t}\\leq M_r$ on a ball."),
    (r"The $d\nu$-volume of this coordinate ball", "Partition function bound", "bound_estimate", "Ball volume $\\asymp e^{-nt}$ gives $L_p\\leq nt+D_r$."),
    (r"Finally, $L_p$ is convex with $L_p(0)=0$", "Remove the constant", "conclude", "Monotone $L_p(t)/t$ removes $D_r$."),
])
env("F44", id="LP15", type="lemma", name="Layer-cake identity for the initial slopes", confidence=1.0,
    conclusions=["\\int_Xg_{k,p}\\,d\\mu_k=\\frac{1}{kd_k}\\sum_{j=1}^{N_k}\\dim F_{k,p}^j=A_k."],
    statement_short="The $\\mu_k$-average of the initial slope equals the normalized jet sum $A_k$.",
    tags=["identity"])
proof("PP16", "F45", "LP15", "Proof of Lemma 3.7", "Orthonormality and a layer-cake count of truncated orders.", ["algebraic_manipulation"], [
    (r"By \eqref{eq:slope} and the definition", "Cancel B_k", "algebraic_manipulation", "The integral is $\\frac1{kd_k}\\sum_aq_{k,a}$."),
    (r"For every $a$ we have", "Layer cake", "algebraic_manipulation", "Count $q_{k,a}$ as a sum of indicators."),
    (r"The second equality is", "Jet count", "conclude", "Use (3.1)."),
])
env("F46", id="TP9", type="theorem", name="Sharp jet-sum theorem", confidence=1.0,
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with barycenter $0$, $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$, and $\\mathrm{vol}(K)=(n+1)^n/n!$."],
    conclusions=["$A_k\\to n$ as $k\\to\\infty$",
                 "for every $p\\in X$, the envelope partition function satisfies $L_p(t)=nt$ for every $t\\geq0$, and $\\int_Xg_p\\,d\\mu=n$"],
    statement_short="For an equality body, the normalized jet sums tend to $n$, and at every base point the envelope partition function is exactly $nt$.",
    tags=["saturation", "jets", "partition_function"])
proof("PP17", "F47", "TP9", "Proof of Theorem 3.8",
      "Squeeze argument: Fatou and Schwarz give $\\limsup A_k\\leq n$, while the jet-count lower bound with the volume hypothesis gives $\\liminf A_k\\geq n$. Proposition 2.11 then pinches $L_p(t)=nt$.",
      ["direct"], [
    (r"Fix $p\in X$. Lemma~\ref{lem:envelope} constructs", "Envelope", "setup", "Take the envelope ray at $p$."),
    (r"The slice convexity in $t$ of the envelope", "Partition function convex", "apply_lemma", "Lemma 3.4 gives convex $L_p$ with $L'_{p,+}(0)=\\int g_pd\\mu$."),
    (r"Lemma~\ref{lem:schwarz} gives $L_p(t)\leq nt$.", "Schwarz bound", "bound_estimate", "$L_p\\leq nt$."),
    (r"We now apply Proposition~\ref{prop:bridge}", "Upper bound", "apply_lemma", "Proposition 2.11 gives $\\limsup A_k\\leq n$."),
    (r"For the lower bound, Lemma~\ref{lem:jet} gives", "Lower bound from the volume", "bound_estimate", "Jet count and hockey-stick give $\\liminf A_k\\geq n$, using the volume hypothesis."),
    (r"The second conclusion of Proposition~\ref{prop:bridge} now yields", "Pinch", "conclude", "Proposition 2.11 pinches $A_k\\to n$ and $L_p=nt$."),
])
env("F48", id="RP5", type="remark", name="The centered simplex satisfies the hypotheses", confidence=1.0)

# ===================== 4 Hypersurface exclusion =====================
prose(r"For a finite set $S\subset\mathbb R^n$, we write $\delta(S)$", r"vanishing at every point of $S$.",
      id="DP23", type="definition", name="Least vanishing degree delta(S)", confidence=0.9, definiendum="$\\delta(S)$")
prose(r"By Lemma~\ref{lem:jet} and \cite[Proposition~1.1]{Per00}, $\delta(S_k)-1$", r"of the dense torus.",
      id="ClP4", type="claim", name="delta(S_k)-1 is the order of jets generated by H_k", confidence=0.65,
      conclusions=["$\\delta(S_k)-1$ is the largest integer $q$ for which $H_k$ generates $q$-jets at a point, and in fact at every point, of the dense torus"],
      statement_short="$\\delta(S_k)-1$ is the largest $q$ such that $H_k$ generates $q$-jets at every torus point.")
env("F49", id="LP16", type="lemma", name="Multiplication lemma", confidence=1.0,
    assumptions=["Let $S\\subset\\mathbb R^n$ be a finite set with $d$ elements.",
                 "Suppose that a nonzero polynomial $P$ of total degree $D$ vanishes at every point of $S$."],
    conclusions=["f_j\\geq d-\\binom{n+j-1}{n}+\\binom{n+j-D-1}{n},",
                 "\\sum_{j=1}^Nf_j\\geq Nd-\\binom{n+N}{n+1}+\\binom{n+N-D}{n+1},"],
    statement_short="A degree-$D$ polynomial vanishing on $S$ raises each evaluation defect $f_j$ by $\\binom{n+j-D-1}{n}$.",
    tags=["polynomials", "interpolation"])
proof("PP18", "F50", "LP16", "Proof of Lemma 4.1", "Rank-nullity plus injectivity of multiplication by $P$ into the evaluation kernel.", ["algebraic_manipulation"], [
    (r"Let $q_j$ be the dimension of the kernel", "Rank-nullity", "invoke_identity", "$f_j=d-\\binom{n+j-1}{n}+q_j$."),
    (r"Fix $j>D$.", "Multiplication by P", "bound_estimate", "Multiplication by $P$ embeds degree $<j-D$ into $\\ker\\mathrm{ev}_j$."),
    (r"Summing \eqref{eq:additive}", "Sum over j", "conclude", "Hockey-stick sums give the second inequality."),
])
env("F51", id="EP7", type="equation", name="Defect formula", confidence=1.0)
env("F52", id="TP10", type="theorem", name="Hypersurface exclusion", confidence=1.0,
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with barycenter $0$, $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$, and $\\mathrm{vol}(K)=(n+1)^n/n!$."],
    conclusions=["for every $\\varepsilon>0$ and all sufficiently large $k$, no nonzero real polynomial of total degree at most $(n+1-\\varepsilon)k$ vanishes at every point of $S_k$",
                 "\\liminf_{k\\to\\infty}\\frac{\\delta(S_k)}{k}\\geq n+1."],
    statement_short="For an equality body no nonzero polynomial of degree at most $(n+1-\\varepsilon)k$ vanishes on all lattice points of $\\mathrm{int}(kK)$, for large $k$.",
    tags=["polynomials", "lattice_points", "saturation"])
proof("PP19", "F53", "TP10", "Proof of Theorem 4.2",
      "By contradiction: a low-degree vanishing polynomial adds $\\gtrsim k^n$ to each defect in a window of $\\gtrsim k$ indices (Lemma 4.1), pushing the normalized jet sum above its limit $n$.",
      ["contradiction"], [
    (r"Write $V=(n+1)^n/n!$ and", "Jet-sum limit", "setup", "Theorem 3.8(1) gives the normalized defect sum tends to $n$."),
    (r"We first record the generic part of the sum.", "Generic part", "bound_estimate", "The generic defects $g_{k,j}$ already sum to $n$ in the limit."),
    (r"Now fix $\varepsilon>0$. It suffices to treat", "Reduce the range of epsilon", "setup", "Only $0<\\varepsilon<n+1$ needs treatment."),
    (r"Suppose, for contradiction, that along an infinite set", "Suppose a vanishing polynomial", "contradiction_setup", "Assume polynomials $P_k$ of degree $\\leq(n+1-\\varepsilon)k$ vanish on $S_k$."),
    (r"Let $J_k$ be the set of integers", "Window of indices", "introduce_variable", "On a window $J_k$ the generic defects are of order $k^n$."),
    (r"Also $j-D_k\geq\varepsilon k/4$ on $J_k$", "Excess defect", "apply_lemma", "Lemma 4.1 adds $bk^n$ to each defect in $J_k$."),
    (r"The set $J_k$ contains at least", "Contradiction", "conclude", "The total excess makes the limit exceed $n$."),
])
env("F54", id="EP8", type="equation", name="Normalized defect sum limit", confidence=1.0)
env("F55", id="EP9", type="equation", name="Generic part of the defect sum", confidence=1.0)
env("F56", id="LP17", type="lemma", name="Unisolvence of principal lattice sets", confidence=1.0,
    assumptions=["Let $j$ be a positive integer and $b\\in\\mathbb Z^n$."],
    conclusions=["has $\\binom{n+j-1}{n}$ elements and is unisolvent for real polynomials of total degree less than $j$"],
    statement_short="A translated simplex grid of $\\binom{n+j-1}{n}$ lattice points is unisolvent for polynomials of degree $<j$.",
    tags=["interpolation", "polynomials"])
proof("PP20", "F57", "LP17", "Proof of Lemma 4.3", "Binomial basis $C_\\alpha(x)=\\prod\\binom{x_i}{\\alpha_i}$ gives a unitriangular evaluation matrix.", ["algebraic_manipulation"], [
    (r"Translation by $-b$ preserves", "Translate to b=0", "setup", "WLOG $b=0$; count the grid."),
    (r"For a multi-index $\alpha$ with", "Binomial basis", "introduce_variable", "Introduce $C_\\alpha$."),
    (r"At a node $\beta\in G$", "Evaluation pattern", "algebraic_manipulation", "$C_\\alpha(\\beta)=0$ unless $\\alpha\\leq\\beta$, and $1$ at $\\alpha=\\beta$."),
    (r"Ordering both the basis and the nodes", "Unitriangular matrix", "conclude", "Triangular with unit diagonal, hence invertible."),
])
env("F58", id="PrP3", type="proposition", name="Least vanishing degree for the simplex", confidence=1.0,
    conclusions=["\\delta\\bigl(S_k(S_n)\\bigr)=(n+1)k-n."],
    assumptions=["For the centered standard simplex $S_n$ and every positive integer $k$,"],
    statement_short="For $S_n$ the least degree of a polynomial vanishing on $S_k(S_n)$ is $(n+1)k-n$.",
    tags=["simplices", "polynomials", "sharpness"])
proof("PP21", "F59", "PrP3", "Proof of Proposition 4.4", "Translate $S_k(S_n)$ to a simplex grid; Lemma 4.3 gives the lower bound and a product of hyperplanes the upper bound.", ["construction", "direct"], [
    (r"By Lemma~\ref{lem:model}, an integer point $m$", "Translate to a simplex grid", "substitute", "$S_k(S_n)$ translates to the grid $B_q$, $q=(n+1)(k-1)$."),
    (r"Translation preserves total degree", "Reduce to B_q", "setup", "Compute $\\delta(B_q)$."),
    (r"By that lemma, no nonzero polynomial", "Lower bound", "apply_lemma", "Unisolvence gives $\\delta\\geq q+1$."),
    (r"On the other hand, $\prod_{r=0}^{q}", "Upper bound", "other", "A product of $q+1$ parallel hyperplanes vanishes on $B_q$."),
    (r"Therefore $\delta(B_q)=q+1", "Conclude", "conclude", "$\\delta=q+1=(n+1)k-n$."),
])
env("F60", id="CP1", type="corollary", name="Lattice-width saturation", confidence=1.0,
    assumptions=["Let $K$ be as in Theorem~\\ref{thm:hypersurface}."],
    conclusions=["Then $w_u(K)\\geq n+1$ for every primitive $u\\in\\mathbb Z^n$.",
                 "for the centered standard simplex, $w_u(S_n)\\geq n+1$ for every primitive $u$, with equality for $u=e_i$ and for $u=(1,\\dots,1)$"],
    statement_short="Every lattice width of an equality body is at least $n+1$; the simplex attains $n+1$.",
    tags=["lattice_width", "saturation"])
proof("PP22", "F61", "CP1", "Proof of Corollary 4.5", "Products of parallel hyperplanes give $\\delta(S_k)\\leq kw_u(K)+1$; compare with Theorem 4.2.", ["construction", "direct"], [
    (r"Fix a nonzero $u\in\mathbb Z^n$", "Hyperplane product", "bound_estimate", "$\\delta(S_k)\\leq\\#T_k$."),
    (r"Every element of $T_k$ lies between", "Count levels", "bound_estimate", "$\\#T_k\\leq kw_u(K)+1$."),
    (r"Combining with Theorem~\ref{thm:hypersurface}", "Compare", "apply_lemma", "$n+1\\leq w_u(K)$."),
    (r"For the simplex, we have", "Simplex widths", "conclude", "Compute $w_u(\\Delta_n)\\geq1$."),
])

# ===================== 5 Toric limit rays and the pyramid structure =====================
prose(r"Throughout, $K$ satisfies the hypotheses of Theorem~\ref{thm:main}", r"are as in Sections~\ref{subsec:transport} and~\ref{sec:gateway}.",
      id="AssumP2", type="assumption", name="Standing hypotheses of Section 5", confidence=0.85,
      statement_short="In Section 5, $K$ satisfies the hypotheses of Theorem 1.3 and the notation of Sections 2.2 and 3 is in force.")
env("F62", id="LP18", type="lemma", name="Radial degeneration of nested subspaces (Plucker weight-polytope lemma)",
    confidence=1.0,
    statement_short="Along a direction with unique maximizers on the Plucker weight polytopes, torus translates of a flag converge to a coordinate flag, and $\\sum_jP^j_t$ converges to a diagonal operator with integer weights of the same trace.",
    tags=["grassmannian", "plucker_coordinates", "degeneration"])
prose(r"Call $v\in\mathbb R^n$ \emph{admissible}", r"differences of vertices of the finitely many weight polytopes.",
      after=F["F62"]["start"], id="DP24", type="definition", name="Admissible direction", confidence=0.85,
      definiendum="admissible")
proof("PP23", "F63", "LP18", "Proof of Lemma 5.1",
      "Act on the Plucker vector of each $F^j$: the maximal-weight part dominates as $t\\to\\infty$, and the limit is torus-invariant, hence a coordinate subspace; nestedness and traces pass to the limit.",
      ["algebraic_manipulation", "direct"], [
    (r"The polytope $P(F)$ is well defined", "Well-definedness", "other", "$\\xi_F$ is unique up to scalar."),
    (r"For the hyperplane description of inadmissibility", "Inadmissible directions", "other", "Non-unique maximizers confine $v$ to finitely many hyperplanes."),
    (r"Fix $j$ with $r=\dim F^j>0$", "Action on the Plucker vector", "algebraic_manipulation", "$D_t$ scales $c_I$ by $e^{t\\langle v,\\sum_Im\\rangle}$."),
    (r"Let $a_j$ be the unique maximizer", "Leading part", "other", "The projective class converges to the maximal-weight part."),
    (r"The Pl\"ucker embedding has closed image", "Limit subspace is invariant", "other", "The limit is decomposable and torus-invariant."),
    (r"Choose $b\in(\mathbb C^*)^n$ such that", "Coordinate subspace", "introduce_variable", "A simple-spectrum torus element shows the limit is a coordinate subspace."),
    (r"Operator-norm convergence of the orthogonal projections", "Projections and nestedness", "other", "Projections converge; nestedness is closed."),
    (r"Summing the finitely many operator-norm limits", "Trace identity", "algebraic_manipulation", "Sum the limits and take traces."),
    (r"For the point-jet application", "Point-jet filtrations", "conclude", "Torus translation moves the base point: $F^j_{p_t}=D_tF^j_1$."),
])
prose(r"For $p\in X$ and $1\leq j\leq N_k$, we write $P_{k,p}^j$", r"Q_{k,p}=\sum_{j=1}^{N_k}P_{k,p}^j$.",
      id="DP25", type="definition", name="Filtration projections P^j_{k,p} and Q_{k,p}", confidence=0.9,
      definiendum=["$P_{k,p}^j$", "$Q_{k,p}$"])
env("F64", id="PrP4", type="proposition", name="Integer weights from a generic radial degeneration", confidence=1.0,
    statement_short="Off a countable union $E$ of hyperplanes, a single direction $v$ degenerates the jet filtrations at all $k$ to monomial filtrations with integer weights $q_{k,m}$ whose normalized sums tend to $n$, and the rays converge to toric monomial rays.",
    tags=["degeneration", "toric_rays", "genericity"])
proof("PP24", "F65", "PrP4", "Proof of Proposition 5.2",
      "Apply Lemma 5.1 at each $k$ and take the union of the bad hyperplanes; write the rays as $\\langle e^{tQ}\\kappa_z,\\kappa_z\\rangle$ and pass to the operator-norm limit.",
      ["direct"], [
    (r"For each $k$, Lemma~\ref{lem:grassmann} confines", "Bad directions", "introduce_variable", "$E$ is the countable union of the inadmissible hyperplanes."),
    (r"Fix $v\notin E$. Assertion (1)", "Assertion (1)", "apply_lemma", "Lemma 5.1, (3.1) and Theorem 3.8(1)."),
    (r"For (2), the projections", "Q acts by truncated orders", "other", "$Q_{k,p}$ acts by $\\min(\\mathrm{ord},N_k)$ on an adapted basis."),
    (r"If $\kappa_z\in H_k$ denotes", "Evaluation vectors", "invoke_identity", "Write the ray sum as $\\langle e^{tQ}\\kappa_z,\\kappa_z\\rangle$."),
    (r"Operator-norm convergence $Q_{k,p_R}", "Pass to the limit", "other", "Operator-norm convergence gives local uniform convergence."),
    (r"Since $Q_{k,p}$ is positive semidefinite", "Take logarithms", "conclude", "$B_k$ bounded below keeps $\\frac1k\\log$ uniform."),
])
env("F66", id="LP19", type="lemma", name="Finite-level bound for toric rays", confidence=1.0,
    conclusions=["the integrals $\\int_Xe^{-u_{k,t}}\\,d\\nu$ are finite and positive", "is convex and satisfies $L_k(t)\\leq nt$"],
    statement_short="At each finite level the relative partition function of the toric monomial ray is convex and at most $nt$.",
    tags=["partition_function", "toric_rays"])
proof("PP25", "F67", "LP19", "Proof of Lemma 5.3",
      "Lemma 2.6 makes the base weight one-dimensional, Lemma 3.4 gives convexity, and the ball bound at the escaping points $p_R$ gives $\\leq nt$ in the limit $R\\to\\infty$.",
      ["direct"], [
    (r"The initial weight $u_{k,0}=\frac1k\log B_k$ differs", "Base weight near h_{P_k}", "bound_estimate", "$u_{k,0}-h_{P_k}$ is bounded."),
    (r"Moreover $P_k\subseteq K$", "Constants only", "apply_lemma", "Lemma 2.6 gives constant weighted spaces and finite integrals for all rays."),
    (r"Each total-space function", "Convexity", "apply_lemma", "Lemma 3.4 gives convex relative partition functions."),
    (r"For the upper bound, we use the finite rays", "Escaping base points", "setup", "Use the finite rays at $p_R$."),
    (r"Lemma~\ref{lem:ballbound}, applied at the base point $p_R$", "Ball bound", "bound_estimate", "Ball bound gives $L^w\\leq nt+D$."),
    (r"Since $L^w$ is convex with $L^w(0)=0$", "Remove the constant", "bound_estimate", "Convexity gives $L^w\\leq nt$."),
    (r"By Proposition~\ref{prop:weights}(2), $u_{k,t}$", "Limit R to infinity", "conclude", "Dominated convergence passes the bound to $u_{k,t}$."),
])
env("F68", id="TP11", type="theorem", name="Toric limit rays with linear partition function", confidence=1.0,
    assumptions=["Let $v\\in\\mathbb R^n\\setminus E$ with $E$ as in Proposition~\\ref{prop:weights}."],
    conclusions=["$\\psi_0=\\varphi$; $0\\leq\\psi_t-\\varphi\\leq(n+1)t$; the function $(x,t)\\mapsto\\psi_t(x)$ is convex on $\\mathbb R^n\\times[0,\\infty)$",
                 "satisfies $L(t)=nt$ for every $t\\geq0$"],
    statement_short="Toric monomial rays subconverge to a jointly convex ray $\\psi_t$ starting at $\\varphi$ whose partition function is exactly $nt$.",
    tags=["toric_rays", "compactness", "partition_function"])
proof("PP26", "F69", "TP11", "Proof of Theorem 5.4",
      "Arzela-Ascoli compactness of the equi-Lipschitz convex rays, uniform exponential tails for the integrals, the finite-level bound $\\leq nt$, and a Fatou lower bound on the initial slope; Lemma 2.7 pinches.",
      ["compactness", "direct"], [
    (r"In the logarithmic coordinates $x$, each $u_{k,t}$", "Equi-Lipschitz convex rays", "other", "The rays are convex log-sum-exps with bounded gradients."),
    (r"By the Arzel\`a--Ascoli theorem", "Subsequential limit", "other", "Extract a locally uniform limit $\\psi_t$."),
    (r"We next check convergence of the exponential integrals", "Uniform linear growth", "bound_estimate", "Uniform bound $u_{k,t}\\geq\\delta|x|-C_1$."),
    (r"Fix a compact interval of $t$'s.", "Convergence of integrals", "other", "Split into a compact part and a tail."),
    (r"For all large $k$, the scaled polytope", "Upper bound", "apply_lemma", "Lemma 5.3 and the limit give convex $L\\leq nt$."),
    (r"For the lower bound on the initial slope", "Finite initial slopes", "introduce_variable", "The $\\mu_k$-averages of $g_k$ tend to $n$."),
    (r"For fixed $z$, the functions $t\mapsto u_{k,t}(z)$", "Slope lower bound", "apply_lemma", "Lemmas 2.8, 2.10, 2.9 give $L'_+(0)\\geq n$."),
    (r"Convexity, $L(0)=0$, $L'_+(0)\geq n$", "Pinch", "conclude", "Lemma 2.7 gives $L=nt$."),
])
env("F70", id="LP20", type="lemma", name="Affine consistency of translation vectors", confidence=1.0,
    conclusions=["there is a single vector $c\\in\\mathbb R^n$ with $c_t=tc$ and $V(x,t)=V(x-tc,0)+bt$ for every $x$ and $t$"],
    statement_short="If every slice of a jointly convex $V$ is a translate of the initial slice up to the linear normalization, then the translations are linear in $t$.",
    tags=["convexity", "log_concavity"])
proof("PP27", "F71", "LP20", "Proof of Lemma 5.5",
      "Uniqueness of the translation vector from integrability, then joint convexity plus coercivity forces $t\\mapsto c_t$ to be affine.",
      ["contradiction", "direct"], [
    (r"Taking logarithms and using the affine formula", "Slice representation", "algebraic_manipulation", "$V(x,t)=W(x-c_t)+bt$."),
    (r"The vector $c_t$ is unique", "Uniqueness of c_t", "other", "Translation-invariance contradicts integrability."),
    (r"Fix $0\leq s<t$ and $\lambda\in[0,1]$", "Convexity comparison", "bound_estimate", "Joint convexity gives $W(x+d)\\leq W(x)$."),
    (r"Hence $W(x+d)\leq W(x)$", "Iterate", "bound_estimate", "Iterating contradicts coercivity unless $d=0$."),
    (r"Coercivity holds because", "Coercivity", "other", "Integrable finite convex functions are coercive."),
    (r"Thus $c_r=(1-\lambda)c_s+\lambda c_t$", "Affine", "conclude", "$c_t=tc_1$."),
])
env("F72", id="PrP5", type="proposition", name="Affine Prekopa rays are translation rays", confidence=1.0,
    assumptions=["Let $V\\colon\\mathbb R^n\\times[0,\\infty)\\to\\mathbb R$ be a finite convex function such that $Z(t)=\\int_{\\mathbb R^n}e^{-V(x,t)}\\,dx$ is finite and positive for every $t\\geq0$ and $-\\log Z(t)=-\\log Z(0)+bt$ for a constant $b$."],
    conclusions=["V(x,t)=V(x-tc,0)+bt\\qquad\\text{for every }x\\in\\mathbb R^n,\\ t\\geq0."],
    statement_short="A jointly convex family whose partition function is exactly log-linear in $t$ is a translation ray $V(x-tc,0)+bt$.",
    tags=["prekopa_leindler", "rigidity", "log_concavity"])
proof("PP28", "F73", "PrP5", "Proof of Proposition 5.6",
      "Midpoint convexity gives the Prekopa-Leindler hypothesis with equality; Dubuc's equality case makes the slices translates, and Lemma 5.5 makes the translation linear.",
      ["direct"], [
    (r"Fix $t>0$ and put $f_0=", "Prekopa-Leindler equality", "bound_estimate", "Joint convexity gives the Prekopa-Leindler hypothesis, and log-linearity gives equality."),
    (r"We invoke the equality characterization", "Dubuc's equality case", "setup", "Dubuc: equality forces translates of a common log-concave density."),
    (r"Lemma~\ref{lem:affineconsistency} now produces", "Affine consistency", "conclude", "Apply Lemma 5.5."),
])
prose(r"We invoke the equality characterization of the Pr\'ekopa--Leindler inequality", r"for almost every $x$.",
      after=F["F73"]["start"], id="TP12", type="theorem",
      name="Dubuc's equality case of the Prekopa-Leindler inequality", confidence=0.85, origin="external",
      origin_citation="Dubuc 1977, Theoreme 12; Kolesnikov & Werner 2022",
      assumptions=["if equality holds"],
      conclusions=["there are translation vectors and a log-concave probability density $e^{-\\psi}$ such that, after modification on null sets, the normalized densities $f_0/\\!\\int f_0$ and $f_t/\\!\\int f_t$ are translates of $e^{-\\psi}$"],
      statement_short="Equality in the two-function Prekopa-Leindler inequality forces the normalized densities to be translates of one log-concave density.",
      tags=["prekopa_leindler", "equality_case"])
env("F74", id="TP13", type="theorem", name="Pyramid structure", confidence=1.0,
    assumptions=["Let $v\\in\\mathbb R^n\\setminus E$, and let $\\psi_t$ be a subsequential toric limit ray as in Theorem~\\ref{thm:limitray}, taken along a subsequence of $k$'s that we fix.",
                 "Assume that $\\psi_t(x)=\\varphi(x-tc)+nt$ for a vector $c\\in\\mathbb R^n$ and all $x,t$."],
    conclusions=["Then $c\\neq0$.",
                 "\\mathrm{vol}(C_s)=\\frac{s^n}{n!}.",
                 "Moreover $C_0$ consists of a single point $p$",
                 "the body $K$ is the pyramid $K=\\mathrm{conv}(\\{p\\}\\cup B)$ with apex $p$ and base $B$; finally $h_K(c)=n$ and $h_K(-c)=1$"],
    statement_short="A translation limit ray forces $K$ to be a pyramid with apex $p$ whose caps $\\{\\ell\\leq s\\}$ are homothetic copies of $K$ of volume $s^n/n!$.",
    tags=["pyramid", "rigidity", "empirical_measures"])
proof("PP29", "F75", "TP13", "Proof of Theorem 5.7",
      "Empirical measures of exponent-weight pairs: Laplace asymptotics force weights below the roof $\\ell$, the barycenter forces equality, and the hypersurface exclusion fixes the cap volumes $s^n/n!$. Equal-volume nested convex bodies then give the homothety and the pyramid.",
      ["direct", "geometric"], [
    (r"Along the fixed subsequence, define finite measures", "Empirical measures", "setup",
     "Define $\\Gamma_k$ on $K\\times[0,n+1]$ and pass to a weak limit $\\Gamma$ with Lebesgue first marginal and $\\int r\\,d\\Gamma=n\\mathrm{vol}(K)$."),
    (r"\textbf{Step 1.}", "Step 1: weights lie below the roof", "bound_estimate",
     "Laplace asymptotics and Legendre duality give $r\\leq\\ell(y)$ on the support.", [
        (r"\textbf{Step 1.}", "Reduce to interior points", "setup", "Only interior points of the support matter."),
        (r"Choose atoms $(m_k/k", "Choose approximating atoms", "introduce_variable", "Pick atoms converging to $(y,r)$."),
        (r"By Proposition~\ref{prop:laplace}, for every", "Lower bound on the ray", "bound_estimate", "One summand bounds $\\psi_t\\geq\\langle y,x\\rangle-\\varphi^*(y)+tr$."),
        (r"Taking Legendre transforms in $x$", "Legendre comparison", "conclude", "Compare $\\psi_t^*$ with the translation formula."),
     ]),
    (r"\textbf{Step 2.}", "Step 2: weights equal the roof", "bound_estimate",
     "The barycenter hypothesis makes the averages agree, forcing $r=\\ell(y)$ a.e."),
    (r"\textbf{Step 3.}", "Step 3: cap volumes", "bound_estimate",
     "Hypersurface exclusion gives the sublevel counts $s^n/n!$, which forces $c\\neq0$ and $\\mathrm{vol}(C_s)=s^n/n!$.", [
        (r"\textbf{Step 3.}", "Sublevel counts", "apply_lemma", "Proposition 5.2(1) identifies sublevel counts with codimensions."),
        (r"Fix $0<s<n+1$ and integers $j_k$", "Counts from hypersurface exclusion", "apply_lemma", "Theorem 4.2 and Lemma 3.1 give counts $\\sim k^ns^n/n!$."),
        (r"We record how the moving threshold", "Portmanteau sandwich", "bound_estimate", "Sandwich the moving window by fixed ones."),
        (r"If $c$ were zero, then", "c is nonzero; cap volume formula", "contradiction_setup", "$c=0$ would contradict the counts; get $\\mathrm{vol}(\\{\\ell<s\\})=s^n/n!$."),
        (r"The bounds $0\leq q_{k,m}/k\leq n+1$", "Range of the roof", "conclude", "$0\\leq\\ell\\leq n+1$ with $\\min\\ell=0$, $\\max\\ell=n+1$."),
     ]),
    (r"\textbf{Step 4.}", "Step 4: homothety and pyramid", "conclude",
     "Nested convex bodies of equal volume coincide: $C_s=p+\\frac sT(K-p)$, so $K$ is a pyramid over the top level set.", [
        (r"\textbf{Step 4.}", "Inclusion of homothets", "introduce_variable", "Choose $p\\in C_0$; homothets of $K$ lie in the caps."),
        (r"The left side has volume", "Equal volumes give the homothety", "bound_estimate", "Equal volumes force $C_s=p+\\frac sT(K-p)$ and $C_0=\\{p\\}$."),
        (r"For $y\in K$ with $a=\ell(y)>0$", "Pyramid", "conclude", "Every point lies on a segment from $p$ to $B$."),
     ]),
])
env("F76", id="EP10", type="equation", name="First moment of the empirical measures", confidence=1.0)
env("F77", id="EP11", type="equation", name="Sublevel counts as codimensions", confidence=1.0)
env("F78", id="EP12", type="equation", name="Cap count asymptotic", confidence=1.0)
env("F79", id="EP13", type="equation", name="Cap homothety", confidence=1.0)

# ===================== 6 Equality bodies are simplices =====================
env("F80", id="TP14", type="theorem", name="Apex selection", confidence=1.0,
    assumptions=["In the situation of Theorem~\\ref{thm:pyramid}"],
    conclusions=["\\langle v,p\\rangle=\\min_{y\\in K}\\langle v,y\\rangle."],
    statement_short="The apex of the pyramid produced by direction $v$ minimizes $\\langle v,\\cdot\\rangle$ on $K$.",
    tags=["pyramid", "interpolation"])
proof("PP30", "F81", "TP14", "Proof of Theorem 6.1",
      "Low-weight index sets minimize $\\langle v,\\cdot\\rangle$ among interpolation sets (Plucker argument); their averages tend to the cap barycenter $(1-s/T)\\langle v,p\\rangle$, while principal lattice sets near a minimizer bound them above.",
      ["direct", "geometric"], [
    (r"Put $T=n+1$ and $\ell(y)=", "Notation", "setup", "Set $T=n+1$ and the roof $\\ell$."),
    (r"\textbf{Step 1.}", "Step 1: low-weight sets minimize the v-weight", "other",
     "The complement of the limit index set minimizes the $v$-weight among unisolvent subsets.", [
        (r"\textbf{Step 1.}", "Taylor matrix of full rank", "introduce_variable", "The Taylor matrix $A_{k,j_k}$ has full row rank $B_{k,j_k}$."),
        (r"Let $I_{k,j}\subseteq S_k$ be", "Low-weight index sets", "apply_lemma", "$J_{k,j}=\\{q_{k,m}<j\\}$ has $B_{k,j_k}$ elements."),
        (r"Here and below we use the notation", "Notation of Lemma 5.1", "setup", "Use $e_m=s_{k,m}$ and $D_R$."),
        (r"We claim that $J_{k,j_k}$ minimizes", "Claim: J minimizes the v-weight", "other",
         "The low-weight set minimizes $\\sum_{m\\in J}\\langle v,m\\rangle$ among unisolvent sets.", [
            (r"We claim that $J_{k,j_k}$ minimizes", "Minors and Plucker coordinates", "invoke_identity", "Nonzero minors on $J$ correspond to nonzero Plucker coordinates on $S_k\\setminus J$."),
            (r"In the radial degeneration of Lemma~\ref{lem:grassmann}, the limit", "Limit subspace", "other", "The radial limit is the coordinate subspace on $I_{k,j_k}$."),
            (r"Applying $D_R$ to a Pl\"ucker vector", "Maximal weight coordinate", "other", "The limit Plucker class is the maximal-weight part, a single coordinate."),
            (r"Consequently the Pl\"ucker coordinate", "Weight domination", "bound_estimate", "$I_{k,j_k}$ has the largest weight among nonzero coordinates."),
            (r"Since $\sum_{m\in S_k}\langle v,m\rangle$ does not depend", "Complement minimizes", "conclude", "Pass to complements."),
         ]),
     ]),
    (r"\textbf{Step 2.}", "Step 2: limit of normalized weights", "bound_estimate",
     "The empirical measures converge to the push-forward of Lebesgue measure under $\\mathrm{id}\\times\\ell$, so averages over $J_{k,j_k}$ tend to the cap barycenter.", [
        (r"\textbf{Step 2.}", "Rerun the measure argument", "setup", "Repeat Steps 1-2 of Theorem 5.7: $r=\\ell(y)$ $\\Gamma$-a.e."),
        (r"Since $c\neq0$ by Theorem~\ref{thm:pyramid}", "Identify the limit measure", "other", "$\\Gamma=(\\mathrm{id}\\times\\ell)_*\\mathrm{Leb}_K$ for the whole subsequence."),
        (r"Since $J_{k,j_k}=\{m:q_{k,m}<j_k\}$", "Window integrals", "bound_estimate", "Portmanteau with a moving window gives the limit integral over $C_s$."),
        (r"Since $\#J_{k,j_k}/k^n\to s^n/n!", "Averages", "algebraic_manipulation", "Divide by the count."),
        (r"By the homothety identity", "Cap barycenter", "conclude", "The cap barycenter is $(1-s/T)p$."),
     ]),
    (r"\textbf{Step 3.}", "Step 3: comparison with principal lattice sets", "conclude",
     "Principal lattice sets near a near-minimizer give an upper bound; let $s\\downarrow0$ and $\\delta\\downarrow0$.", [
        (r"\textbf{Step 3.}", "Principal lattice sets near a minimizer", "introduce_variable", "Place a unisolvent principal lattice set $G_k$ near $ky_0$."),
        (r"The minimizing property of $J_{k,j_k}$ from Step~1", "Compare weights", "bound_estimate", "Step 1 bounds the $J$-average by the $G_k$-average."),
        (r"Combining with Step~2 and letting $k\to\infty$", "Let s and delta go to 0", "conclude", "Obtain $\\langle v,p\\rangle\\leq\\min_K\\langle v,\\cdot\\rangle$."),
     ]),
])
env("F82", id="EP14", type="equation", name="Average weight over low-weight sets", confidence=1.0)
env("F83", id="TP15", type="theorem", name="Dense pyramid apices force a simplex", confidence=1.0,
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body and let $G\\subseteq\\mathbb R^n$ be a dense set.",
                 "Suppose that for every $v\\in G$ there exist a point $p_v\\in K$, an affine hyperplane $H_v$ not containing $p_v$, and a compact convex set $B_v\\subseteq H_v$ such that"],
    conclusions=["Then $K$ is an $n$-dimensional simplex."],
    statement_short="A convex body that is a pyramid with $v$-minimizing apex for a dense set of directions $v$ is a simplex.",
    tags=["simplices", "convex_geometry", "extreme_points"])
proof("PP31", "F84", "TP15", "Proof of Theorem 6.2",
      "Apices are exposed points whose closed hull is $K$; every pyramid base must contain all other apices, so $n+1$ affinely independent apices exhaust the apex set.",
      ["contradiction", "geometric"], [
    (r"Let $P=\{p_v:v\in G\}$.", "Apices are extreme", "other", "Each apex is exposed, hence extreme."),
    (r"We claim $K=\overline{\mathrm{conv}}(P)$.", "Claim: K is the closed hull of the apices", "other",
     "Support functions agree, so $K=\\overline{\\mathrm{conv}}(P)$.", [
        (r"We claim $K=\overline{\mathrm{conv}}(P)$.", "Approximate support values", "bound_estimate", "Apices for $v_j\\to-w$ approach $h_K(w)$."),
        (r"Thus $\sup_{p\in P}", "Equal support functions", "conclude", "Equal support functions give equality."),
     ]),
    (r"Since $K$ is full-dimensional, $P$ affinely spans", "Affinely independent apices", "introduce_variable", "Pick $n+1$ affinely independent apices with pyramid representations."),
    (r"Every extreme point $q$ of $K$ with $q\neq p_i$", "Bases are facets", "other", "All other extreme points lie in $B_i$, so $H_i=\\mathrm{aff}\\{p_j:j\\neq i\\}$."),
    (r"Suppose some $q\in P$ differs", "No further apex", "contradiction_setup", "An extra apex would lie on all $n+1$ facet hyperplanes."),
    (r"Hence $P=\{p_0,\dots,p_n\}$", "Simplex", "conclude", "$K=\\mathrm{conv}\\{p_0,\\dots,p_n\\}$."),
])
env("F85", id="TP16", type="theorem", name="Equality bodies are simplices", confidence=1.0,
    assumptions=["Let $K\\subset\\mathbb R^n$ be a full-dimensional compact convex body with barycenter $0$, $\\mathrm{int}(K)\\cap\\mathbb Z^n=\\{0\\}$, and $\\mathrm{vol}(K)=(n+1)^n/n!$."],
    conclusions=["Then $K$ is an $n$-dimensional simplex."],
    statement_short="Every equality body of Ehrhart's inequality is a simplex.",
    tags=["simplices", "equality_case"])
proof("PP32", "F86", "TP16", "Proof of Theorem 6.3",
      "For each generic direction, chain Proposition 5.2, Theorem 5.4, Proposition 5.6, Theorem 5.7 and Theorem 6.1 to get a pyramid with minimizing apex; Theorem 6.2 concludes.",
      ["direct"], [
    (r"Fix a BB13 potential $\varphi$ of $K$", "Set up the constructions", "setup", "Fix a BB13 potential."),
    (r"Let $E$ be the countable union", "Good directions are dense", "introduce_variable", "$G=\\mathbb R^n\\setminus E$ is dense."),
    (r"Fix $v\in G$. Proposition~\ref{prop:weights} produces", "Limit ray", "apply_lemma", "Proposition 5.2 and Theorem 5.4 give a limit ray with $L=nt$."),
    (r"In the logarithmic coordinates, $V(x,t)=\psi_t(x)$", "Translation ray", "apply_lemma", "Proposition 5.6 gives $\\psi_t=\\varphi(x-tc_v)+nt$."),
    (r"Theorem~\ref{thm:pyramid} then makes", "Pyramid with minimizing apex", "apply_lemma", "Theorems 5.7 and 6.1."),
    (r"Thus the hypotheses of Theorem~\ref{thm:densapex}", "Simplex", "conclude", "Apply Theorem 6.2."),
])
env("F87", id="PrP6", type="proposition", name="Reduction to a critical-lattice statement", confidence=1.0,
    assumptions=["Let $K$ be as in Theorem~\\ref{thm:simplex}."],
    conclusions=["there is an invertible linear map $A\\colon\\mathbb R^n\\to\\mathbb R^n$ with $|\\det A|=1$ and $K=AS_n$",
                 "if every full-rank lattice $\\Lambda\\subset\\mathbb R^n$ of determinant one",
                 "then Theorem~\\ref{thm:main} holds"],
    statement_short="An equality body is $AS_n$ with $|\\det A|=1$; so the main theorem follows if $\\mathbb Z^n$ is the only determinant-one lattice avoiding $\\mathrm{int}(S_n)$.",
    tags=["reduction", "lattices", "simplices"])
proof("PP33", "F88", "PrP6", "Proof of Proposition 6.4",
      "Match the vertices of the centered simplices by a linear map; volumes give $|\\det A|=1$, and $\\Lambda=A^{-1}\\mathbb Z^n$ reduces to the critical-lattice statement.",
      ["construction", "direct"], [
    (r"By Theorem~\ref{thm:simplex}, $K$ is a simplex", "K is a simplex", "apply_lemma", "Theorem 6.3."),
    (r"The barycenter of a simplex is the arithmetic mean", "Centered vertices", "invoke_identity", "Vertex sums vanish for $K$ and $S_n$."),
    (r"Define the linear map $A$ by", "Linear map", "introduce_variable", "Define $A$ matching vertices; $As_i=p_i$."),
    (r"Volumes give", "Determinant", "algebraic_manipulation", "$|\\det A|=1$."),
    (r"For the consequence, put $\Lambda=A^{-1}\mathbb Z^n$", "Pull back the lattice", "introduce_variable", "$\\Lambda$ avoids $\\mathrm{int}(S_n)$."),
    (r"The assumed critical-lattice statement gives", "Conclude", "conclude", "$\\Lambda=\\mathbb Z^n$ forces $A\\in\\mathrm{GL}_n(\\mathbb Z)$."),
])

# ===================== 7 The critical lattice =====================
prose(r"We recall the standard notions from the geometry of numbers", r"is a \emph{critical lattice} of $S_n$.",
      id="DP26", type="definition", name="Lattice determinant, avoiding lattices and critical lattices",
      confidence=0.85, origin="external", origin_citation="Gruber & Lekkerkerker 1987",
      definiendum=["determinant", "avoids", "critical lattice"])
env("F89", id="LP21", type="lemma", name="Lattices avoiding the simplex avoid the open cube", confidence=1.0,
    assumptions=["Let $\\Lambda\\subset\\mathbb R^n$ be a full-rank lattice with $\\mathrm{int}(S_n)\\cap\\Lambda=\\{0\\}$."],
    conclusions=["Then $\\Lambda$ contains no nonzero point of the open cube $(-1,1)^n$."],
    statement_short="A lattice avoiding $\\mathrm{int}(S_n)$ has no nonzero point in $(-1,1)^n$.",
    tags=["lattices", "cube"])
proof("PP34", "F90", "LP21", "Proof of Lemma 7.1", "Sign flip: one of $\\pm z$ has nonpositive coordinate sum and lies in $\\mathrm{int}(S_n)$.", ["contradiction"], [
    (r"Suppose $z\in\Lambda$ is nonzero", "Suppose a cube point", "contradiction_setup", "Take a nonzero lattice point in the cube."),
    (r"Replacing $z$ by $-z$ if necessary", "Sign flip", "setup", "WLOG $\\sum z_j\\leq0$."),
    (r"Then $z_j>-1$ for every $j$", "Contradiction", "conclude", "Then $z\\in\\mathrm{int}(S_n)$."),
])
env("F91", id="TP18", type="theorem", name="Critical-lattice uniqueness for the centered simplex", confidence=1.0,
    main=True,
    assumptions=["Let $n$ be a positive integer and let $\\Lambda\\subset\\mathbb R^n$ be a full-rank lattice of determinant one with $\\mathrm{int}(S_n)\\cap\\Lambda=\\{0\\}$."],
    conclusions=["Then $\\Lambda=\\mathbb Z^n$."],
    statement_short="$\\mathbb Z^n$ is the only determinant-one lattice whose nonzero points avoid $\\mathrm{int}(S_n)$.",
    tags=["lattices", "critical_lattice", "uniqueness"])
proof("PP35", "F92", "TP18", "Proof of Theorem 7.2",
      "Hajos's theorem makes the lattice upper unitriangular after permuting coordinates; induction on columns with an explicit shear point in $\\mathrm{int}(S_n)$ kills every off-diagonal entry.",
      ["induction", "contradiction", "construction"], [
    (r"By Lemma~\ref{lem:cubeavoid}, $\Lambda$ contains", "Cube avoidance", "apply_lemma", "Lemma 7.1."),
    (r"We now invoke Haj\'os's theorem", "Hajos's theorem", "setup", "Hajos: a covolume-one lattice avoiding the cube is unitriangular up to permutation."),
    (r"A permutation of coordinates preserves", "Reduce to unitriangular", "setup", "WLOG $\\Lambda=U\\mathbb Z^n$ with $U$ upper unitriangular."),
    (r"Let $b_k$ denote the $k$-th column of $U$.", "Induction on columns", "induction_step",
     "Show $e_1,\\dots,e_k\\in\\Lambda$ by induction.", [
        (r"Let $b_k$ denote the $k$-th column of $U$.", "Set up the induction", "setup", "Induct on $k$."),
        (r"For $k=1$, upper unitriangularity", "Base case", "induction_step", "$b_1=e_1$."),
        (r"Assume $e_1,\dots,e_{k-1}\in\Lambda$", "Reduce the column", "induction_step", "Reduce $b_k$ to $e_k+\\sum\\alpha_je_j$ with $0\\leq\\alpha_j<1$."),
        (r"Suppose some $\alpha_j$ is positive.", "Shear point", "contradiction_setup", "Subtract $m=\\lfloor\\sigma\\rfloor+1$ unit vectors to land in $\\mathrm{int}(S_n)$."),
        (r"Hence every $\alpha_j$ vanishes", "Close the induction", "conclude", "$e_k\\in\\Lambda$."),
     ]),
    (r"Therefore $\mathbb Z^n\subseteq\Lambda$", "Index one", "conclude", "Equal determinants give $\\Lambda=\\mathbb Z^n$."),
])
prose(r"We now invoke Haj\'os's theorem", r"all of whose diagonal entries equal one.", after=F["F92"]["start"],
      id="TP17", type="theorem", name="Hajos's theorem", confidence=0.85, origin="external",
      origin_citation="Hajos 1941, Satz 32; in the form of Beresnevich et al. 2022, Theorem 4.2",
      assumptions=["if $\\Gamma\\subset\\mathbb R^n$ is a lattice of covolume one avoiding the open unit cube $(-1,1)^n$"],
      conclusions=["after a permutation of the coordinate axes, $\\Gamma=U\\mathbb Z^n$ for an upper triangular real matrix $U$ all of whose diagonal entries equal one"],
      statement_short="A covolume-one lattice avoiding the open unit cube is, after permuting coordinates, generated by an upper unitriangular matrix.",
      tags=["lattices", "cube_tilings", "minkowski_conjecture"])
env("F93", id="RP6", type="remark", name="Z^n is the unique critical lattice of S_n", confidence=1.0,
    statement_short="Since $\\mathbb Z^n$ avoids $\\mathrm{int}(S_n)$, Theorem 7.2 says it is the unique determinant-one critical lattice; the critical determinant itself is Ehrhart's classical simplex case.")

# ===================== 8 Proof of the main theorem =====================
proof("PP36", "F94", "TP7", "Proof of Theorem 1.3",
      "Combine Theorem 6.3 (simplex), Proposition 6.4 (reduction to $AS_n$) and Theorem 7.2 (critical lattice); check sharpness for $US_n$.",
      ["direct"], [
    (r"Let $K$ be as in the statement", "Simplex and reduction", "apply_lemma", "Theorem 6.3 and Proposition 6.4 reduce to Theorem 7.2."),
    (r"This gives $A\in\mathrm{GL}_n(\mathbb Z)$", "Unimodular map", "apply_lemma", "$A\\in\\mathrm{GL}_n(\\mathbb Z)$ and $K=AS_n$."),
    (r"Finally, the classification is sharp", "Sharpness", "conclude", "Every $US_n$ is an equality body."),
])

for n in nodes:
    OR[n["id"]] = n["origin"]
for n in nodes:                      # steps inherit the origin of their proof
    if n["type"] == "proof_step":
        p = n["parent_id"]
        while p.startswith("PSP"):
            p = next(m for m in nodes if m["id"] == p)["parent_id"]
        n["origin"] = OR[p]

# ===================== edges =====================
# conjecture and literature
edge("CnjP1", "TP7", "resolves", 0.9, "named")      # "Theorem main resolves ... the equality part"
edge("CnjP1", "TP4", "resolves", 0.85, "named")     # "the inequality part of Ehrhart's volume conjecture"
for t in ("TP1", "TP2", "TP3"):                     # "proved the inequality" for special classes
    edge("CnjP1", t, "specializes", 0.75, "inferred")
mention("CnjP1", "RP1")                              # "as in Conjecture~\ref{conj:ehrhart}"
edge("TP5", "TP6", "generalizes", 0.85, "named")     # "was subsequently extended to singular Q-Fano varieties"
edge("TP5", "TP7", "uses", 0.7, "named", mention=True)  # "whether Fujita's equality analysis can be translated"
edge("TP5", "RP3", "uses", 0.7, "inferred", mention=True)
edge("TP1", "RP6", "uses", 0.85, "named")            # "the simplex case of Ehrhart's conjecture, proved in [Ehr79]"
edge("PP1", "TP7", "proves", 0.85, "named", alternative=True)
# mentions stated by \ref in discursive remarks
for s in ("CP1", "TP9", "TP7"):
    mention(s, "RP3")
for s in ("LP3", "LP12", "LP14", "TP9", "TP13", "TP10", "PrP3", "CP1", "PrP5", "TP18"):
    mention(s, "RP4")
mention("TP7", "AssumP2")
# Proposition 6.4 states that its hypothesis implies Theorem main: a reference, not a use
mention("TP7", "PrP6")
mention("TP7", "PP33")
mention("TP7", STEPS["PP33"][-1])
edge("DP13", "PP4", "uses", 0.8, "term")             # "a bounded change of weight"                            # "K satisfies the hypotheses of Theorem main"
# standing assumptions
for t in ("DP17", "DP18", "ClP2", "PrP2", "DP20", "DP21", "DP22", "LP11", "LP13", "LP14", "LP15"):
    edge("AssumP1", t, "uses", 0.75, "inferred")
for t in ("DP25", "PrP4", "LP19", "TP11", "TP13"):
    edge("AssumP2", t, "uses", 0.75, "inferred")
for t in ("LP6", "PrP1"):
    edge("DP16", t, "uses", 0.8, "term")
# step-to-step dependencies inside the main proofs
S = STEPS
def chain(pid, pairs):
    for a, b in pairs:
        edge(S[pid][a], S[pid][b], "uses", 0.75, "inferred")
chain("PP17", [(1, 3), (2, 3), (3, 5), (4, 5)])
chain("PP19", [(0, 6), (1, 6), (4, 5), (5, 6), (3, 4)])
chain("PP29", [(1, 2), (2, 3), (3, 4)])
chain("PP30", [(1, 3), (2, 3)])
chain("PP31", [(2, 3), (3, 4), (1, 5), (4, 5)])
chain("PP35", [(1, 2), (2, 3), (3, 4)])
chain("PP36", [(0, 1)])

# ---- edge pass 2: defined terms. The symbol list of each definition was chosen by
#      reading; every later Level-1 node whose statement contains it gets an edge. ----
TERMS = {
    "DP1": [r"\Delta_n"], "DP2": [r"\mathrm{vol}", r"e_1"], "DP27": [r"S_k(S_n)"],
    "DP3": ["convex body", "full-dimensional"], "DP4": ["barycenter"],
    "DP5": [r"h_K", r"h_P", r"h_{P"], "DP6": [r"w_u(", "lattice width"],
    "DP7": [r"S_n", r"S_k", r"d_k"], "DP8": [r"d\nu", "logarithmic coordinates"],
    "DP9": [r"z^m"], "DP10": ["torus-invariant"], "DP11": ["BB13 potential"],
    "DP12": [r"H_k", r"B_k", r"\mu_k"], "DP13": ["weighted holomorphic space"],
    "DP14": [r"I_k(", r"\|_k"], "DP15": [r"s_{k,m}", "normalized monomials"],
    "DP17": [r"F_{k,p}^j", r"\mathrm{ord}_p", r"F_{k,1}^j", r"F_{k,1}^{j"], "DP18": [r"N_k", r"A_{k,p}"],
    "ClP2": [r"r_{k,j}", r"A_k"], "DP19": [r"\varphi^*"], "DP20": ["adapted"],
    "DP21": [r"u_{k,p,t}", r"q_{k,a}"], "DP22": [r"g_{k,p}"], "DP23": [r"\delta(S"],
    "DP24": ["admissible"], "DP25": [r"P_{k,p}^j", r"Q_{k,p}", r"P^j_{k,p}"],
    "DP26": ["critical lattice", "avoid", r"determinant one"],
}
TYPES = {n["id"]: n["type"] for n in nodes}
spans0 = node_spans({"nodes": nodes, "edges": []}, SRC)
for n in nodes:
    if n["id"].startswith("EP") or n["type"] == "proof_step":
        continue
for fid in F:
    pass
# environment nodes sit at their fact span
FACT_OF = {}
for n in nodes:
    for f in facts["facts"]:
        if ws(SRC[f["start"]:f["end"]]) == n["statement"] and n["type"] != "proof_step":
            spans0[n["id"]] = (f["start"], f["end"])


def contains(a, b):
    return spans0[a][0] <= spans0[b][0] and spans0[b][1] <= spans0[a][1]


have = {(e["source"], e["target"]) for e in edges} | {(e["target"], e["source"]) for e in edges}
term_added = []
for d, pats in TERMS.items():
    for n in nodes:
        t = n["id"]
        if t == d or TYPES[t] in ("proof_step", "equation") or (d, t) in have:
            continue
        if spans0[t][0] <= spans0[d][0] or contains(t, d) or contains(d, t):
            continue
        if any(p in n["statement"] for p in pats):
            edge(d, t, "uses", 0.8, "term")
            have |= {(d, t), (t, d)}
            term_added.append((d, t))

graph = {
    "metadata": {
        "title": "The equality case of Ehrhart's volume conjecture",
        "arxiv_id": "2608.01040", "authors": ["Jihao Liu"], "year": 2026,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "rule_conflict", "nodes": ["PP1"],
             "note": "The unnumbered subsection 'Sketch of the proof' is a proof sketch of Theorem 1.3: kept as a proof node with an alternative proves edge. The sketch rule asks for rigor semi_formal, but rigor is never put on proof nodes (and finalize warns on it), so no rigor field was set."},
            {"category": "not_extracted", "nodes": [],
             "note": "Remark 1.6 (how generative AI produced the proof), the acknowledgements and the 'Structure of the paper' paragraph have no mathematical content and get no node."},
            {"category": "type_uncertain", "nodes": ["LP10"],
             "note": "Lemma 3.1 is introduced as 'the Laurent-monomial form of [Per00, Proposition 1.1]': kept as lemma with origin external (Perkinson), its proof as paper."},
            {"category": "type_uncertain", "nodes": ["ClP2", "ClP1", "ClP3", "ClP4"],
             "note": "Each of these sentences both introduces notation and asserts a fact justified within the same sentence; typed claim (not definition) because the assertion is the content, and used as the source of term edges for the symbols they introduce (r_{k,j}, A_k)."},
            {"category": "boundary_uncertain", "nodes": ["TP12", "TP17"],
             "note": "Dubuc's and Hajos's theorems are stated inside proofs in a sentence that also announces their use; each sentence is kept as an external theorem nested in the proof, and the step spanning it is a setup step."},
            {"category": "unexpected_construct", "nodes": ["RP4"],
             "note": "Remark 1.5 is a two-column table (Fano side vs convex side); kept whole as one remark, and its \\ref's to later results are marked as mentions."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}
report = finalize(graph, read_tex(TEX))
json.dump(report, open(f"{WORK}/report.json", "w"), indent=1, default=str)
print("errors", len(report["errors"]))
for e in report["errors"]:
    print("E", e)
print("warnings", len(report["warnings"]))
for w in report["warnings"]:
    print("W", w)
print("term edges", len(term_added))
if not report["errors"]:
    json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("written", OUT)
