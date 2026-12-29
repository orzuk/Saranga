#!/usr/bin/env python3
"""Build the SARANGA v7 extraction of Raz-Sharir-Solymosi 2014 (arXiv 1401.7419).

Run:  python3 build.py [scratch_dir]
Reads facts.json from the scratch dir (regenerated if missing), writes the JSON
next to the case folder after finalize() reports no errors.
"""
import json, os, subprocess, sys

REPO = "/mnt/c/Code/Github/Saranga"
sys.path.insert(0, REPO + "/src")
from extraction_finalize import finalize          # noqa: E402
from latex_facts import read_tex                  # noqa: E402

CASE = REPO + "/corpus/case_studies/ai_pairs/raz_sharir_solymosi_2014"
TEX = CASE + "/arxiv_src/main.tex"
OUT = CASE + "/raz_sharir_solymosi_2014.json"
SCR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CASE, "scripts", "_work")
os.makedirs(SCR, exist_ok=True)
FACTS = os.path.join(SCR, "facts.json")
if not os.path.exists(FACTS):
    subprocess.check_call([sys.executable, REPO + "/src/latex_facts.py", TEX, "--out", FACTS])
facts = json.load(open(FACTS, encoding="utf-8"))
src = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
secs = [s for s in facts["sections"] if s.get("inside") is None]


def section_at(pos):
    cur = None
    for s in secs:
        if s["start"] <= pos:
            cur = s
    return f"{cur['number']} {cur['title']}" if cur else ""


def seg(a, b, after=None, end_after=None):
    """Verbatim slice of the prepared source from text `a` through text `b`."""
    base = src.index(after) + len(after) if after else 0
    if after is None:
        assert src.count(a) == 1, ("start not unique", a, src.count(a))
    s = src.index(a, base)
    eb = src.index(end_after, s) if end_after else s
    e = src.index(b, eb) + len(b)
    return src[s:e]


def sub(text, a, b):
    s = text.index(a)
    return text[s:text.index(b, s) + len(b)]


nodes, edges = [], []
NID = {}


def node(nid, typ, name, stmt, origin="paper", conf=1.0, _pos=None, **kw):
    pos = src.find(stmt) if _pos is None else _pos
    assert pos >= 0, (nid, stmt[:60])
    n = {"id": nid, "type": typ, "name": name, "statement": stmt,
         "section": section_at(pos), "origin": origin, "confidence": conf}
    n.update(kw)
    nodes.append(n)
    NID[nid] = n
    return n


def env(nid, fid, typ, name, origin="paper", conf=1.0, **kw):
    return node(nid, typ, name, F[fid]["statement"], origin, conf, _pos=F[fid]["start"], **kw)


def ext(nid, fid, typ, name, cit, **kw):
    return env(nid, fid, typ, name, origin="external", origin_citation=cit, **kw)


_order = {}


def step(sid, parent, stmt, short, sub_, name, conf=0.75):
    k = _order.get(parent, 0) + 1
    _order[parent] = k
    p = NID[parent]
    n = node(sid, "proof_step", name, stmt, p["origin"], conf, parent_id=parent,
             step_order=k, statement_short=short, subclass=sub_)
    n["section"] = p["section"]
    return n


def E(s, t, typ="uses", conf=0.85, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf}
    if basis:
        e["basis"] = basis
    e.update(kw)
    edges.append(e)


SPECIAL = "$f(u,v)=h(\\varphi(u)+\\psi(v))$, or $f(u,v)=h(\\varphi(u)\\cdot\\psi(v))$"

# ───────────────────────── 1.1 Background ─────────────────────────
s = seg("Let $A,B$ be two sets, each of $n$ real numbers", "for some univariate polynomials $\\varphi,\\psi,h$ over ${\\mathbb R}$.")
node("TP1", "theorem", "Elekes-Ronyai theorem", s, "external", 0.85, origin_citation="Elekes and Ronyai 2000",
     statement_short="If a constant-degree $f$ takes at most $cn$ values on an $n\\times n$ grid, then $f=h(\\varphi+\\psi)$ or $h(\\varphi\\cdot\\psi)$.",
     assumptions=["Let $A,B$ be two sets, each of $n$ real numbers",
                  "let $f$ be a real bivariate polynomial of some constant degree",
                  sub(s, "$|f(A\\times B)|\\le cn$", "that depends on $c$")],
     conclusions=[sub(s, "$f$ must be of one of the special forms", "$f(u,v)=h(\\varphi(u)\\cdot\\psi(v))$")],
     tags=["polynomials", "expansion", "combinatorial"])
s = seg("In a variant of this setup, we are given", "such that $c=f(a,b)$.")
node("DP1", "definition", "Number M of grid points on the graph of f", s, conf=0.8, definiendum="$M$",
     statement_short="$M$ counts triples $(a,b,c)\\in A\\times B\\times C$ with $c=f(a,b)$.")
s = seg("Elekes and R\\'onyai have shown that if $M=\\Omega(n^2)$", "one of the above special forms.")
node("TP2", "theorem", "Elekes-Ronyai theorem (triple-count version)", s, "external", 0.85,
     origin_citation="Elekes and Ronyai 2000", assumptions=["$M=\\Omega(n^2)$"],
     conclusions=["$f$ must have one of the above special forms"])
s = seg("Elekes and Szab\\'o~\\cite{ESz} were able to extend", "that it is `rather small').")
node("TP3", "theorem", "Elekes-Szabo theorem", s, "external", 0.8, origin_citation="Elekes and Szabo 2012",
     statement_short="Unless $F$ is special, the surface $F(x,y,z)=0$ contains $O(n^{2-\\eta})$ points of an $n\\times n\\times n$ grid.",
     assumptions=["implicit surfaces $F(x, y, z) = 0$"],
     conclusions=[sub(s, "the surface can only contain", "the degree of the polynomial $F$")])
s = seg("Schwartz, Solymosi and de Zeeuw~\\cite{SSdZ} have recently considered", "unless $f$ is of one of the special forms.")
node("TP4", "theorem", "Schwartz-Solymosi-de Zeeuw unbalanced bound", s, "external", 0.8,
     origin_citation="Schwartz, Solymosi and de Zeeuw 2013",
     assumptions=[sub(s, "$|A|=|C|=n$", "for any fixed $\\varepsilon>0$")],
     conclusions=[sub(s, "the graph of $f$ must contain", "unless $f$ is of one of the special forms")])
s = seg("Let $\\ell_1,\\ell_2$ be two lines in the plane", "|P_1|^2,\\;|P_2|^2 \\right\\}\\right).\n$$")
node("TP5", "theorem", "Distinct distances between two lines (Sharir-Sheffer-Solymosi)", s, "external", 0.85,
     origin_citation="Sharir, Sheffer and Solymosi 2013",
     statement_short="Points on two non-parallel, non-orthogonal lines span $\\Omega(\\min\\{|P_1|^{2/3}|P_2|^{2/3},|P_1|^2,|P_2|^2\\})$ distinct distances.",
     assumptions=["Let $\\ell_1,\\ell_2$ be two lines in the plane which are neither parallel nor orthogonal",
                  "let $P_i$ be a finite set of points on $\\ell_i$, for $i=1,2$"],
     conclusions=[sub(s, "the number of distinct distances between pairs", "\\right\\}\\right).")],
     tags=["distinct_distances", "bound"])
s = seg("To see the connection with the Elekes-R\\'onyai setup", "which we omit in this quick discussion.)")
node("PP1", "proof", "Derivation of the two-lines distinct-distance bound from Theorem 2", s, conf=0.75,
     proves="TP5", proof_strategy=["direct"],
     statement_short="Count triples (p,q,d) with d=|p-q|^2; Theorem 2 bounds them, giving the lower bound on |D|.")
step("PSP1", "PP1", seg("To see the connection with the Elekes-R\\'onyai setup", "for which $d=F(p,q)$."),
     "Introduce squared distances $D$, $F(p,q)=\\|p-q\\|^2$ and the triple count $M$.", "introduce_variable", "Set up D, F, M")
step("PSP2", "PP1", seg("By the definition of $D$, we have $M=|P_1||P_2|$.", "would yield a lower bound on $|D|$."),
     "Since $M=|P_1||P_2|$, an upper bound on $M$ gives a lower bound on $|D|$.", "setup", "Reduce to bounding M")
step("PSP3", "PP1", seg("This is essentially the setup in Theorem \\ref{main2}", "quadratic bivariate polynomial over ${\\mathbb R}$."),
     "Identify the lines with $\\mathbb R$ so $F$ is a quadratic polynomial, as in Theorem 2.", "setup", "Match Theorem 2 setup")
step("PSP4", "PP1", seg("Then, by Theorem \\ref{main2}, stated below", "which we omit in this quick discussion.)"),
     "Apply Theorem 2 (special forms excluded, check omitted) to get bound (1).", "apply_lemma", "Apply Theorem 2")
env("EP1", "F1", "equation", "Two-lines distinct distance bound (1)")

# ───────────────────────── 1.2 Our results ─────────────────────────
s1 = F["F2"]["statement"]
env("TP6", "F2", "theorem", "Balanced Elekes-Ronyai bound (Theorem 1)", main=True,
    statement_short="Unless $f=h(\\varphi+\\psi)$ or $h(\\varphi\\psi)$, the graph of $f$ has $O(n^{11/6})$ points on an $n\\times n\\times n$ grid.",
    also_stated_at=[seg("In this paper, we prove that, unless $f$ has one of the aforementioned special forms", "depends on $\\deg f$).")],
    assumptions=["Let $A$, $B$, and $C$ be three finite sets of real numbers, each of cardinality $n$",
                 "Let $f\\in{\\mathbb R}[u,v]$ be a bivariate real polynomial of constant degree $d\\ge 2$",
                 "let $M$ denote the number of intersection points of the surface $w=f(u,v)$ with $A\\times B\\times C$ in ${\\mathbb R}^3$"],
    conclusions=[sub(s1, "either $M= O", "over ${\\mathbb R}$")], tags=["polynomials", "incidences", "bound"])
s2 = F["F3"]["statement"]
env("TP7", "F3", "theorem", "Unbalanced Elekes-Ronyai bound (Theorem 2)", main=True,
    statement_short="Unless $f$ has a special form, $M=O(\\min\\{|A|^{2/3}|B|^{1/2}|C|^{2/3}+\\dots,(|A|^{2/3}|B|^{2/3}+|A|+|B|)|C|^{1/2}\\})$.",
    assumptions=["Let $A$, $B$, and $C$ be three finite sets of real numbers",
                 "Let $f\\in{\\mathbb R}[u,v]$ be a bivariate real polynomial of constant degree $d\\ge 2$",
                 "let $M$ denote the number of intersection points of the surface $w=f(u,v)$ with $A\\times B\\times C$ in ${\\mathbb R}^3$"],
    conclusions=[sub(s2, "either", "over ${\\mathbb R}$")], tags=["polynomials", "incidences", "bound"])
s = seg("The following is an immediate consequence of the second part of the bound", "putting $C=f(A,B)$ and $M=|A||B|$.")
node("PP2", "proof", "Proof of Corollary 3", s, conf=0.8, proves="CP1", proof_strategy=["direct"],
     statement_short="Put $C=f(A,B)$, $M=|A||B|$ in the second bound of Theorem 2.")
s = seg("(Either of these proofs in itself suffices to obtain Theorem~\\ref{main}", "in the unbalanced case.)")
node("PP3", "proof", "Proof of Theorem 1", s, conf=0.7, proves="TP6", proof_strategy=["direct"],
     statement_short="Specialize either part of the proof of Theorem 2 to $|A|=|B|=|C|$.")
s3 = F["F5"]["statement"]
env("CP1", "F5", "corollary", "Expansion of bivariate polynomials (Corollary 3)", main=True,
    statement_short="Unless $f$ is special, $|f(A,B)|=\\Omega(\\min\\{|A|^{2/3}|B|^{2/3},|A|^2,|B|^2\\})$.",
    assumptions=["Let $A,B\\subset{\\mathbb R}$ be two finite sets", "let $f$ be a bivariate constant-degree real polynomial",
                 "unless $f$ is of one of the special forms specified in the statement of Theorem \\ref{main2}"],
    conclusions=[sub(s3, "|f(A,B)|=", "\\right\\}\\right)")], tags=["expansion", "bound"])

# ───────────────────────── 2 Preliminaries ─────────────────────────
s = seg("Let $K$ be a field, and let $p$ be a bivariate polynomial with coefficients in $K$.", "both with coefficients in $K$.")
node("DP2", "definition", "Decomposable polynomial", s, "external", 0.9, origin_citation="standard (uncited)",
     definiendum="decomposable", genus="bivariate polynomial",
     differentia=["$p(u,v)=r${\\small$\\circ$}$q(u,v)=r(q(u,v))$, where $r$ is a univariate polynomial of degree at least two"],
     statement_short="$p$ is decomposable over $K$ if $p=r\\circ q$ with $r$ univariate of degree $\\ge2$.")
node("DP3", "definition", "Indecomposable polynomial", "Otherwise, $p$ is said to be \\emph{indecomposable} (over $K$).",
     "external", 0.9, origin_citation="standard (uncited)", definiendum="indecomposable")
s = seg("It is easy to see that a decomposable polynomial $p$ over $K$", "the algebraic closure of $K$.")
node("ClP1", "claim", "Decomposable implies reducible over the algebraic closure", s, conf=0.75,
     assumptions=["a decomposable polynomial $p$ over $K$"], conclusions=["is reducible over $\\bar{K}$"])
s = seg("Indeed, if $p=r${\\small$\\circ$}$q$, where $r$ and $q$ are as before", "since $\\deg r\\ge2$).")
node("PP4", "proof", "Proof that decomposable polynomials are reducible over the closure", s, conf=0.8,
     proves="ClP1", proof_strategy=["construction"], statement_short="Factor $r(q)-0=\\prod_i(q-z_i)$ over the roots $z_i$ of $r$.")
s = F["F6"]["statement"]
ext("TP8", "F6", "theorem", "Stein's theorem", "Stein 1989",
    statement_short="An indecomposable $p$ over an algebraically closed field has fewer than $\\deg p$ values $\\lambda$ with $p-\\lambda$ reducible.",
    assumptions=["Let $\\bar K$ be an algebraically closed field", "let $p$ be a bivariate polynomial with coefficients in $\\bar K$",
                 "$p$ is indecomposable over $\\bar K$"], conclusions=[sub(s, "\\left|\\{\\lambda", "<\\deg p.")])
ext("TP9", "F7", "theorem", "Ayad's theorem", "Ayad 2002",
    assumptions=["Let $K$ be a field of characteristic zero", "let $p$ be a bivariate polynomial with coefficients in $K$"],
    conclusions=["$f$ is decomposable over $K$ if and only if it is decomposable over $\\bar K$"],
    equivalent_conditions=["$f$ is decomposable over $K$", "it is decomposable over $\\bar K$"])
s = seg("Combining Theorem \\ref{St} and Theorem \\ref{Aya}, we obtain the following corollary", "in the proof of Theorem \\ref{main}.")
node("PP5", "proof", "Proof of Corollary 6", s, conf=0.8, proves="CP2", proof_strategy=["direct"],
     statement_short="Combine Stein's theorem with Ayad's theorem.")
s = F["F8"]["statement"]
env("CP2", "F8", "corollary", "Stein's theorem over the reals (Corollary 6)",
    statement_short="A real indecomposable $p$ has fewer than $\\deg p$ real $\\lambda$ with $p-\\lambda$ reducible over $\\mathbb R$.",
    assumptions=["Let $p$ be a bivariate polynomial in ${\\mathbb R}[x,y]$", "$p$ is indecomposable over ${\\mathbb R}$"],
    conclusions=[sub(s, "\\left|\\{\\lambda", "<\\deg p.")])
ext("TP10", "F9", "theorem", "Bezout's theorem", "Bezout; Cox, Little and O'Shea 2005",
    assumptions=["Let $f$ and $g$ be two bivariate polynomials over ${\\mathbb R}$, with degrees $d_f$ and $d_g$, respectively",
                 "$f$ and $g$ vanish simultaneously at more than $d_f d_g$ points of ${\\mathbb R}^2$"],
    conclusions=["$f$ and $g$ have a common non-trivial factor"])
ext("LP1", "F10", "lemma", "Schwartz-Zippel Lemma", "Schwartz 1980; Zippel 1989",
    assumptions=["Let $g$ be a real bivariate polynomial of degree $\\delta$",
                 "let $U,V$ be two finite point sets in ${\\mathbb R}^2$, with $|U|=|V|=n$"],
    conclusions=["$g$ has at most $\\delta n$ zeros in $U\\times V$",
                 "In case $|U|\\neq|V|$, this number is $\\min\\{\\delta|U|,\\delta|V|\\}$"])
ext("TP11", "F11", "theorem", "Szemeredi-Trotter theorem", "Szemeredi and Trotter 1983",
    assumptions=["$m$ distinct points and $n$ distinct lines in ${\\mathbb R}^2$"],
    conclusions=["is $O(m^{2/3}n^{2/3} + m + n)$"], tags=["incidences"])
s = F["F12"]["statement"]
ext("TP12", "F12", "theorem", "Pach-Sharir incidence theorem", "Pach and Sharir 1998",
    statement_short="Incidences between $m$ points and $n$ curves with $k$ degrees of freedom: $O(m^{k/(2k-1)}n^{(2k-2)/(2k-1)}+m+n)$.",
    assumptions=["Let $P$ be a collection of $m$ distinct points in ${\\mathbb R}^2$",
                 "$S$ a collection of $n$ distinct curves with $k$ degrees of freedom"],
    conclusions=[sub(s, "the number of incidences between the points of $P$", "depends only on $C_0$ and $k$")], tags=["incidences"])
s = F["F13"]["statement"]
ext("TP13", "F13", "theorem", "Crossing Lemma", "Ajtai, Chvatal, Newborn, Szemeredi; Leighton",
    assumptions=["Let $G=(V,E)$ be a simple graph drawn in the plane"],
    conclusions=[sub(s, "|E|=O", "{\\rm Cr}(G)^{1/3}\\right)")], tags=["graph_drawing"])

# ───────────────────────── 3 Proof of Theorem 2, Part 1 ─────────────────────────
s = seg("The proof is given in two installments, each establishing", "the combination of these bounds yields Theorem \\ref{main2}.")
node("PP6", "proof", "Proof of Theorem 2 (combination of the two parts)", s, conf=0.8, proves="TP7",
     proof_strategy=["direct"], statement_short="Theorem 2 is the minimum of the two bounds of Propositions 12 and 16.")
s = F["F14"]["statement"]
env("PrP1", "F14", "proposition", "First bound of Theorem 2 (Proposition 12)",
    statement_short="Unless $f$ is special, $M=O(|A|^{2/3}|B|^{1/2}|C|^{2/3}+|A|^{1/2}|B|^{2/3}|C|^{2/3}+|A|+|B|)$.",
    assumptions=["Let $A$, $B$, and $C$ be three finite sets of real numbers",
                 "Let $f\\in{\\mathbb R}[u,v]$ be a bivariate real polynomial of constant degree $d\\ge 2$",
                 "let $M$ denote the number of intersection points of the surface $w=f(u,v)$ with $A\\times B\\times C$ in ${\\mathbb R}^3$"],
    conclusions=[sub(s, "either", "univariate polynomials $\\varphi,\\psi,h$")])
s = seg("It suffices to consider only values $a\\in A$ for which $f(a,v)$ is non-constant",
        "This finally concludes the proof of the proposition. $\\square$")
node("PP7", "proof", "Proof of Proposition 12", s, conf=0.9, proves="PrP1", proof_strategy=["case_analysis", "contradiction"],
     statement_short="Point-curve incidences in $A\\times C$ (and $B\\times C$) plus Cauchy-Schwarz bound $M$. "
                     "If both curve families have heavy common components, Proposition 15 twice forces $f$ into a special form.")
step("PSP5", "PP7", seg("It suffices to consider only values $a\\in A$", "whose value is $c$."),
     "Trim $A$ and $C$ of the $O(1)$ values making $f(a,\\cdot)$ or $f(\\cdot,z_0)$ constant.", "setup", "Trim degenerate values")
step("PSP6", "PP7", seg("We first consider the case where $f$ is indecomposable.", "for suitable univariate polynomials $\\varphi, \\psi$."),
     "Indecomposable case: either the incidence bound holds or $f=\\varphi(u)+\\psi(v)$ or $\\varphi(u)\\psi(v)$ up to a constant.",
     "case_split", "Case f indecomposable")
step("PSP7", "PSP6", seg("We put $d_u=\\deg_u(f)$", "|A|^{1/2}|B|^{2/3}|C|^{2/3}+|A|+|B|\\right).\n$$\n\\end{lem}"),
     "Incidence argument giving Lemma 14 (with Proposition 13 inside).", "setup", "Lemma 14 and its argument")
step("PSP8", "PSP6", seg("Note that this is the bound asserted in Proposition~\\ref{prop:part1}.",
                         "for some real univariate polynomials $p,q,r$.\n\\end{prop}"),
     "Remaining case: both curve families have heavy components; state Proposition 15.", "setup", "Remaining case and Proposition 15")
step("PSP9", "PSP6", seg("The proof of Proposition \\ref{weakstruct} is given in Section", "for suitable real univariate polynomials $\\tilde p, \\tilde q,\\tilde r$."),
     "Apply Proposition 15 and its symmetric version to get forms (4) and (5).", "apply_lemma", "Apply Proposition 15 twice")
step("PSP10", "PSP6", seg("Equating the two expressions", "v\\tilde p(v)(\\tilde q(u)-\\tilde q(0)).\n$$"),
     "Equate (4) and (5) at $u=0$, $v=0$ to get $up(u)(q(v)-q(0))=v\\tilde p(v)(\\tilde q(u)-\\tilde q(0))$.",
     "algebraic_manipulation", "Equate the two forms")
step("PSP11", "PSP6", seg("Assume first that $q(v)-q(0)$ is not identically zero", "r(0)-\\tilde q(0)q(0).\n\\end{align*}"),
     "If $q$ is non-constant, $f=\\tilde q(u)q(v)+$const (multiplicative form).", "case_split", "Case q non-constant")
step("PSP12", "PSP6", seg("In the other case, $q(v)$ is a constant $c_0$", "f(u,v) = c_0up(u) + r(v)$."),
     "If $q$ is constant, $f$ is additive.", "case_split", "Case q constant")
step("PSP13", "PSP6", seg("That is, we have shown that $f$ is of one of the forms", "for suitable univariate polynomials $\\varphi, \\psi$."),
     "Conclude the special form in the indecomposable case.", "conclude", "Special form for indecomposable f")
step("PSP14", "PP7", seg("Finally, consider the case where $f$ is decomposable.", "This finally concludes the proof of the proposition. $\\square$"),
     "Decomposable $f=h(f_0)$: apply the indecomposable case to $f_0$ and $h^{-1}(C)$.", "case_split", "Case f decomposable")
env("EP2", "F15", "equation", "Space curve gamma-bar_{a,c} (2)")
s = seg("We put $d_u=\\deg_u(f)$", "Thus we have proved the following lemma.")
node("PP8", "proof", "Proof of Lemma 14", s, conf=0.85, proves="LP2", proof_strategy=["direct"],
     statement_short="Curves $\\gamma_{a,c}$ on $A\\times C$; Cauchy-Schwarz gives $M=O(I^{1/2}|B|^{1/2}+|B|)$ and Proposition 13 bounds $I$; symmetric for $B\\times C$.")
step("PSP15", "PP8", seg("We put $d_u=\\deg_u(f)$", "cannot be two dimensional."),
     "Define the space curves $\\bar\\gamma_{a,c}$ as intersections of two cylinders; they are one-dimensional.",
     "introduce_variable", "Define curves gamma-bar_{a,c}")
step("PSP16", "PP8", seg("Note that there are at most $d_u$ pairs $(a,c)\\in A\\times C$", "for any $a\\in A$.)"),
     "Each curve comes from at most $d_u$ pairs $(a,c)$.", "bound_estimate", "Curve multiplicity bound")
step("PSP17", "PP8", seg("We let $\\gamma_{a,c}$ denote the projection", "contributes $k$ to the count $I$."),
     "Project to planar curves $\\gamma_{a,c}$, form the multiset $\\Gamma$, points $\\Pi=A\\times C$ and incidence count $I$.",
     "introduce_variable", "Planar curves and incidences")
step("PSP18", "PP8", seg("Recall that $M$, as defined in the theorem", "We clearly have $M=\\sum_{b\\in B}M_b$."),
     "Split $M=\\sum_b M_b$ with $\\Pi_b$ the pairs on level $b$.", "setup", "Decompose M by b")
step("PSP19", "PP8", seg("Fix $b\\in B$, and note that for any pair of pairs", "\\end{align}"),
     "Pairs in $\\Pi_b$ give incidences; Cauchy-Schwarz yields $M=O(I^{1/2}|B|^{1/2}+|B|)$ (3).", "bound_estimate", "Cauchy-Schwarz reduction")
step("PSP20", "PP8", seg("Hence deriving an upper bound on $I$ would yield", "where the constant of proportionality depends on $d$.\n\\end{prop}"),
     "Need bounded multiplicity of common components; state Proposition 13.", "setup", "Incidence bound (Proposition 13)")
step("PSP21", "PP8", seg("Since $|\\Pi| = |\\Gamma| = |A||C|$", "M=O\\left(|A|^{2/3}|B|^{1/2}|C|^{2/3}+|B|\\right)$."),
     "Plug $I=O(|A|^{4/3}|C|^{4/3})$ into (3).", "apply_lemma", "Plug incidence bound")
step("PSP22", "PP8", seg("In the complementary case, namely when there exist $m>m_0$", "=O\\left(|A|^{1/2}|B|^{2/3}|C|^{2/3}+|A|\\right).\n$$"),
     "Otherwise repeat with roles of $u,v$ swapped on $B\\times C$.", "case_split", "Symmetric family on B x C")
step("PSP23", "PP8", "Thus we have proved the following lemma.", "Conclude Lemma 14.", "conclude", "Conclude Lemma 14")
env("EP3", "F16", "equation", "Cauchy-Schwarz bound on M via I (3)")
s = F["F17"]["statement"]
env("PrP2", "F17", "proposition", "Incidence bound with bounded overlap (Proposition 13)",
    assumptions=["Let $\\Gamma$ and $\\Pi$ be as above",
                 "assume that no more than $m_0:=d_ud_v+d_ud(d+d_v-1)$ curves of $\\Gamma$ can share an irreducible component"],
    conclusions=["the number $I$ of incidences between $\\Gamma$ and $\\Pi$ is $O(|\\Gamma|^{2/3}|\\Pi|^{2/3}+|\\Gamma|+|\\Pi|)$"],
    tags=["incidences", "bound"])
s = F["F18"]["statement"]
env("LP2", "F18", "lemma", "Bound when one curve family has bounded overlap (Lemma 14)",
    assumptions=[sub(s, "either (i)", "with $m_0,\\tilde m_0$ as above")],
    conclusions=[sub(s, "M=O\\left(", "+|A|+|B|\\right)")])
s = F["F19"]["statement"]
env("PrP3", "F19", "proposition", "Weak structure from a heavy common component (Proposition 15)",
    statement_short="If more than $m_0$ curves of $\\Gamma$ share an irreducible component, then $f(u,v)=up(u)q(v)+r(v)$.",
    assumptions=[sub(s, "there exists an irreducible algebraic curve", "distinct curves of $\\Gamma$")],
    conclusions=[sub(s, "$f$ is of the form", "univariate polynomials $p,q,r$")])
env("EP4", "F20", "equation", "Weak form f=up(u)q(v)+r(v) (4)")
env("EP5", "F21", "equation", "Symmetric weak form (5)")

# 3.1 Proof of Proposition 13 (the whole subsection)
s = seg("We apply Sz\\'ekely's technique~\\cite{Sz97}", "with the constant of proportionality depending on $d$, as asserted. $\\square$")
node("PP9", "proof", "Proof of Proposition 13", s, conf=0.85, proves="PrP2", proof_strategy=["geometric", "construction"],
     statement_short="Szekely's crossing-lemma argument on the multigraph along the curves. "
                     "Bad (high-multiplicity) edges are stretched past problematic neighbours, keeping multiplicity at most $2m_0$.")
step("PSP24", "PP9", seg("We apply Sz\\'ekely's technique~\\cite{Sz97}", "see the analysis below.}"),
     "Use Szekely's crossing-lemma technique, with care for overlapping curves.", "setup", "Szekely's technique")
step("PSP25", "PP9", seg("We begin by constructing a plane embedding of a multigraph $G$", "at any specific arc is at most $m_0$."),
     "Build the multigraph $G$ of consecutive points along each curve.", "introduce_variable", "Construct multigraph G")
step("PSP26", "PP9", seg("In spite of this control on the number of mutually overlapping", "not all drawings of such an edge can coincide.)"),
     "Edge multiplicity in $G$ may still be unbounded.", "other", "Unbounded edge multiplicity")
step("PSP27", "PP9", seg("To handle this situation, we observe that, by the symmetry", "must overlap in a common irreducible component."),
     "High multiplicity forces two dual curves to share a component (Bezout).", "apply_lemma", "Bezout on dual curves")
step("PSP28", "PP9", seg("Note that, for a given $(\\xi_1,\\eta_1)$, the curve $\\gamma_{\\xi_1,\\eta_1}$", "pass through both points."),
     "Each point has at most $(m_0-1)d$ problematic neighbours.", "bound_estimate", "Count problematic neighbours")
step("PSP29", "PP9", seg("Consider a point $(\\xi_1,\\eta_1)$ and one of its bad neighbors", "stretching an original edge from either endpoint)."),
     "Stretch edges past bad neighbours; new multiplicity at most $2m_0$.", "other", "Edge stretching")
step("PSP30", "PP9", seg("Note that this edge stretching does not always succeed", "so $\\lambda=O(m_0d^2)=O(1)$."),
     "At least $I-\\lambda|\\Gamma|$ edges survive.", "bound_estimate", "Count surviving edges")
step("PSP31", "PP9", seg("The final ingredient needed for this technique", "total number of edge crossings in $G$ is $O(|\\Gamma|^2)$."),
     "Crossings are $O(|\\Gamma|^2)$.", "bound_estimate", "Bound crossings")
step("PSP32", "PP9", seg("We can now apply Theorem~\\ref{thm:cross}, and conclude that", "with the constant of proportionality depending on $d$, as asserted. $\\square$"),
     "Apply the Crossing Lemma to conclude.", "conclude", "Apply Crossing Lemma")

# 3.2 Proof of Proposition 15 (the whole subsection)
s = seg("We may assume that $\\gamma'$ does not contain any portion that is contained in a horizontal line",
        "$f(u,v)=c_0(v)+ up(u)q(v)$, as asserted. $\\square$")
node("PP10", "proof", "Proof of Proposition 15", s, conf=0.85, proves="PrP3", proof_strategy=["algebraic_manipulation", "geometric"],
     statement_short="Tangent directions at a regular point of the shared component give a polynomial system; Bezout forces $\\eta-f$ to divide it. "
                     "Comparing coefficients shows all $c_k$, $k\\ge1$, are proportional, so $f=c_0(v)+up(u)q(v)$.")
step("PSP33", "PP10", seg("We may assume that $\\gamma'$ does not contain any portion", "cannot be a horizontal line."),
     "The shared component $\\gamma'$ is not a horizontal line.", "setup", "Exclude horizontal lines")
step("PSP34", "PP10", seg("Let $(\\xi,\\eta)$ be a regular point of $\\gamma'$", "regular points of $\\gamma'$."),
     "Choose a generic regular point $(\\xi,\\eta)$ with $\\eta-f$ irreducible (Corollary 6).", "introduce_variable", "Choose generic point")
step("PSP35", "PP10", seg("By assumption, there are $m>d_ud_v+d_ud(d+d_v-1)$ pairs", "with $m'>d_v+d(d+d_v-1)$."),
     "Many distinct heights $z_i$ lie over $(\\xi,\\eta)$.", "bound_estimate", "Many distinct z_i")
step("PSP36", "PP10", seg("Observe that for at least $m'-d_v$ of the indices", "with $m''>d(d+d_v-1)$."),
     "Most points $p_i$ are regular on both surfaces.", "bound_estimate", "Regular points")
step("PSP37", "PP10", seg("Let $\\pi_{a_i},\\pi_{c_i}^*$ be the tangent planes", "\\beta f_v(\\xi,z_i)+\\alpha f_v(a_i,z_i)f_u(\\xi,z_i)=0.\n$$"),
     "Tangent-plane normals give $\\beta f_v(\\xi,z_i)+\\alpha f_v(a_i,z_i)f_u(\\xi,z_i)=0$.", "algebraic_manipulation", "Tangent condition")
step("PSP38", "PP10", seg("Consider the system of equations", "it follows that $g_2$ divides $g_1$."),
     "Bezout on system (6): irreducible $g_2$ divides $g_1$.", "apply_lemma", "Bezout: g_2 divides g_1")
step("PSP39", "PP10", seg("Note that the variable $a$ has the same degree in both $g_1$ and $g_2$", "for $\\beta_{kl}$ a constant."),
     "Compare coefficients of $a^k$: ratios $c_k/c_l$ are constant.", "algebraic_manipulation", "Coefficient ratios constant")
step("PSP40", "PP10", seg("That is, there exist constants $\\lambda_k\\in {\\mathbb R}$", "$f(u,v)=c_0(v)+ up(u)q(v)$, as asserted. $\\square$"),
     "So $c_k=\\lambda_k q$ and $f=c_0(v)+up(u)q(v)$.", "conclude", "Conclude weak form")
env("EP6", "F25", "equation", "Tangency system g_1=g_2=0 (6)")
env("EP7", "F26", "equation", "g_1 = g_2 h(z) (7)")

# ───────────────────────── 4 Proof of Theorem 2, Part 2 ─────────────────────────
s = F["F27"]["statement"]
env("PrP4", "F27", "proposition", "Second bound of Theorem 2 (Proposition 16)",
    statement_short="Unless $f$ is special, $M=O((|A|^{2/3}|B|^{2/3}+|A|+|B|)|C|^{1/2})$.",
    assumptions=["Let $A$, $B$, and $C$ be three finite sets of real numbers",
                 "Let $f\\in{\\mathbb R}[u,v]$ be a bivariate real polynomial of constant degree $d\\ge 2$",
                 "let $M$ denote the number of intersection points of the surface $w=f(u,v)$ with $A\\times B\\times C$ in ${\\mathbb R}^3$"],
    conclusions=[sub(s, "either", "univariate polynomials $\\varphi,\\psi,h$")])
s = seg("Arguing as in Section~\\ref{sec:part1}, we may assume, without loss of generality", "$\\Box$",
        end_after="of the second part of the proof of Theorem~\\ref{main2}.")
node("PP11", "proof", "Proof of Proposition 16", s, conf=0.9, proves="PrP4", proof_strategy=["case_analysis"],
     statement_short="Curves $f(a,x)=f(b,y)$ on $B^2$; Cauchy-Schwarz and a crossing-lemma bound handle non-popular curves. "
                     "Popular curves give, by Proposition 17 and Bezout, $f=\\alpha h+\\beta$ with $h$ special.")
step("PSP41", "PP11", seg("Arguing as in Section~\\ref{sec:part1}, we may assume, without loss of generality",
                          "Hence the problem is reduced to obtaining an upper bound on $I$."),
     "Assume $f$ indecomposable; curves $\\gamma_{a,b}$, points $B^2$, $M\\le I^{1/2}|C|^{1/2}$.", "setup", "Reduction to incidences")
step("PSP42", "PP11", seg("Again, we are concerned with situations where many curves of $\\Gamma$", "as we detail next."),
     "Plan: heavy common components force a special form, otherwise an incidence bound.", "setup", "Plan of incidence bound")
step("PSP43", "PP11", seg("Note that in the definition of the curves (\\ref{curvpri})", "and put $\\Pi^*:=A^2$."),
     "Introduce the dual curves $\\gamma^*_{\\xi,\\eta}$ on $A^2$.", "introduce_variable", "Dual curves")
step("PSP44", "PP11", seg("Let $\\Gamma_0$ (resp., $\\Gamma_0^*)$ denote the set of irreducible curves",
                          "due to our exclusion of incidences that occur on curves of $\\Gamma_0^*$.)"),
     "Incidences off heavy components are $O(|A|^{4/3}|B|^{4/3}+|A|^2+|B|^2)$ (11).", "bound_estimate", "Incidences on light curves")
step("PSP45", "PP11", seg("If at least half the quadruples in $Q:=", "as \\emph{popular curves}."),
     "Either the bound holds, or a quarter of quadruples lie on popular curves.", "case_split", "Popular-curve case")
step("PSP46", "PP11", seg("Consider then incidences that occur on popular curves.", "we have $h(a,p)=h(b,q)$.\n\\end{prop}"),
     "Define $Q_0$ and state Proposition 17.", "setup", "Proposition 17")
step("PSP47", "PP11", seg("Recall that we are currently assuming that at least a quarter", "for each surviving quadruple $(a,p,b,q)\\in Q_0$."),
     "Discard quadruples with reducible $c-f$ and those violating Proposition 17.", "bound_estimate", "Prune quadruples")
step("PSP48", "PP11", seg("With these reductions, we conclude that there exists a pair $(a,p)\\in A\\times B$", "are fixed once $(a,p)$ is fixed."),
     "Pick a pair $(a,p)$ in at least $t=|Q_0|/(|A||B|)$ quadruples.", "introduce_variable", "Rich pair (a,p)")
step("PSP49", "PP11", seg("Assume first that the polynomial $h(u,v)$ is indecomposable.", "for suitable constants $\\alpha$, $\\beta$."),
     "If $h$ is indecomposable, two irreducible curves share $t$ points, so $f=\\alpha h+\\beta$.", "case_split", "Case h indecomposable")
step("PSP50", "PP11", seg("Next we consider the case where $h$ is decomposable.", "so, as above, $h_0$ has the asserted form."),
     "If $h$ is decomposable it is multiplicative; then $f=\\alpha h_0+\\beta$ with $h_0$ multiplicative.", "case_split", "Case h decomposable")
step("PSP51", "PSP50", seg("Next we consider the case where $h$ is decomposable.", "contradicting the assumption that $\\psi(v)$ is non-constant.\n$\\Box$"),
     "Claim 18 with its proof: additive forms are indecomposable.", "setup", "Claim 18")
step("PSP52", "PSP50", seg("Hence, a decomposable $h$ must be of the form", "satisfy $h_0(a,p)=s_j$."),
     "Write $h=r(h_0)$ and pigeonhole a root $s_j$ of $r(s)=c'$.", "introduce_variable", "Write h=r(h_0)")
step("PSP53", "PSP50", seg("Now fix $(a,p)\\in (A\\times B)_c$ as one of these pairs.", "for suitable constants $\\alpha$, $\\beta$."),
     "Common roots give $f=\\alpha h_0+\\beta$.", "apply_lemma", "f proportional to h_0")
step("PSP54", "PSP50", seg("To complete the analysis we claim that $h_0$ is of the form", "so, as above, $h_0$ has the asserted form."),
     "Show $h_0=\\varphi_1(u)\\psi_1(v)+z$ from the factorization of $r$.", "conclude", "h_0 multiplicative")
step("PSP55", "PSP54", seg("Indeed, we can factor $r$ over ${\\mathbb R}$", "implying the claim."),
     "A linear factor of $r$ gives the form directly.", "case_split", "Linear factor case")
step("PSP56", "PSP54", seg("Otherwise, consider an irreducible factor of the form $(h_0-w)^2+z^2$", "so, as above, $h_0$ has the asserted form."),
     "A quadratic factor: differentiate in $u$ to get the form.", "case_split", "Quadratic factor case")
step("PSP57", "PP11", seg("In summary, we have covered all subcases", "$\\Box$", end_after="of the second part of the proof of Theorem~\\ref{main2}."),
     "All subcases give a special form; decomposable $f$ as in Section 3.", "conclude", "Conclude Proposition 16")
env("EP8", "F28", "equation", "Primal curves gamma_{a,b} (8)")
env("EP9", "F29", "equation", "Cauchy-Schwarz bound M <= I^{1/2}|C|^{1/2} (9)")
env("EP10", "F30", "equation", "Dual curves (10)")
env("EP11", "F31", "equation", "Incidence bound on non-popular curves (11)")
s = F["F32"]["statement"]
env("PrP5", "F32", "proposition", "Special polynomial h on popular curves (Proposition 17)",
    statement_short="Some special-form $h$ of degree $\\le 2d^2$ satisfies $h(a,p)=h(b,q)$ on all but $O(|A||B|)$ popular quadruples.",
    assumptions=[], conclusions=[sub(s, "There exists a bivariate polynomial $h$", "such that $\\deg h\\le 2d^2$"),
                                 "For at least $|Q_0|-O(|A||B|)$ quadruples $(a,p,b,q)$ of $Q_0$, we have $h(a,p)=h(b,q)$"])
env("ClP2", "F34", "claim", "Additive polynomials are indecomposable (Claim 18)",
    assumptions=["Let $h$ be any polynomial of the form $h(u,v)=\\varphi(u)+\\psi(v)$, for some non-constant univariate real polynomials $\\varphi,\\psi$"],
    conclusions=["$h$ is indecomposable"])
s = seg("Suppose to the contrary that $h$ is decomposable", "contradicting the assumption that $\\psi(v)$ is non-constant.\n$\\Box$")
node("PP12", "proof", "Proof of Claim 18", s, conf=0.9, proves="ClP2", proof_strategy=["contradiction"],
     statement_short="Differentiate $\\varphi(u)+\\psi(v)=r(h_0)$ in $u$: $r'(h_0)$ divides $\\varphi'$, forcing $h_0$ independent of $v$.")
step("PSP58", "PP12", seg("Suppose to the contrary that $h$ is decomposable", "\\varphi(u)+\\psi(v)=r(h_0(u,v)).\n$$"),
     "Assume $h=r(h_0)$ with $r$ nonlinear.", "contradiction_setup", "Assume decomposable")
step("PSP59", "PP12", seg("Taking derivatives of both sides with respect to the variable $u$ yields", "(h_0)_u(u,v).\n$$"),
     "Differentiate in $u$.", "algebraic_manipulation", "Differentiate")
step("PSP60", "PP12", seg("Since by assumption $\\varphi'(u)\\neq 0$", "contradicting the assumption that $\\psi(v)$ is non-constant.\n$\\Box$"),
     "Unique factorization: $h_0$ independent of $v$, contradiction.", "conclude", "Contradiction")

# 4.1 Proof of Proposition 17 (the whole subsection)
s = seg("We begin the analysis with the following lemma, which derives a useful property",
        "yields $h(a,p)=h(b,q)$, as asserted.\n$\\Box$")
node("PP13", "proof", "Proof of Proposition 17", s, conf=0.85, proves="PrP5", proof_strategy=["case_analysis", "algebraic_manipulation"],
     statement_short="Three generic points on a popular component give, via Bezout and Lemma 19, relation (15) between leading coefficients. "
                     "Case $k<d_u$ yields an additive $h$, case $k=d_u$ a multiplicative $h$.")
step("PSP61", "PP13", seg("We begin the analysis with the following lemma, which derives", "as asserted. $\\Box$"),
     "Introduce LT-polynomials $u^*$; Lemma 19 on common factors of $p(x)-q(y)$ forms, with its proof.", "setup", "LT-polynomials and Lemma 19")
step("PSP62", "PP13", seg("Let us return to the setup under consideration", "the set of all the pairs $(a,b)\\in A^2$ that define these curves."),
     "Fix a popular component $\\gamma'$ and its defining pairs $S(\\gamma')$.", "introduce_variable", "Popular component and S")
step("PSP63", "PP13", seg("Fix three generic, regular points", "\\end{equation}"),
     "Fix three generic points of $\\gamma'$; system (13).", "introduce_variable", "Three generic points")
step("PSP64", "PP13", seg("Write $f(u,v) = \\sum_{i=0}^{d_u} c_i(v) u^i$, and let $0\\le k\\le d_u$", "satisfies the property asserted in the proposition."),
     "Define $k$; if $k$ is absent or 0, $f$ itself is special.", "case_split", "Trivial cases k absent or 0")
step("PSP65", "PP13", seg("Assume then that $k\\ge 1$ and that the points", "the $v$-independent leading $u$-terms of $f$."),
     "For $k\\ge1$, choose generic points and derive system (14).", "case_split", "Case k >= 1")
step("PSP66", "PP13", seg("Since the first equation in (\\ref{sysp2}) has degree $k$", "apply Lemma~\\ref{common} to these two polynomials."),
     "Bezout gives a common factor of the two polynomials in (14).", "apply_lemma", "Bezout on (14)")
step("PSP67", "PP13", seg("We have", "depending on whether (\\ref{eqco}) holds for $k<d_u$ or $k=d_u$.",
                          after="apply Lemma~\\ref{common} to these two polynomials."),
     "Lemma 19 on leading terms yields (15).", "apply_lemma", "Lemma 19 gives (15)")
step("PSP68", "PP13", seg("Recall our assumption that $k\\ge 1$, so we have $1\\le k<d_u$.", "satisfies the property assumed in the proposition."),
     "Case $k<d_u$: $c_k(\\eta)-c_k(\\xi)$ is constant on $\\gamma'$, giving additive $h$.", "case_split", "Case k < d_u")
step("PSP69", "PSP68", seg("Recall our assumption that $k\\ge 1$, so we have $1\\le k<d_u$.", "for some fixed parameter $\\lambda$, which depends on $\\gamma'$."),
     "RHS of (15) is 1, so $c_k(\\eta)-c_k(\\xi)=\\lambda$ on $\\gamma'$ (16).", "algebraic_manipulation", "Derive (16)")
step("PSP70", "PSP68", seg("In other words, all points on $\\gamma'$ satisfy the system", "a common factor."),
     "Bezout: $f(a,x)-f(b,y)$ and $c_k(x)-c_k(y)-\\lambda$ share a factor.", "apply_lemma", "Common factor")
step("PSP71", "PSP68", seg("By Claim~\\ref{clm:sum}, $q(x,y):= c_k(x)-c_k(y)$ is indecomposable.", "for a suitable polynomial $g$ that depends on $a$ and $b$."),
     "Claim 18 and Corollary 6: generically irreducible, so it divides; identity (17).", "apply_lemma", "Divisibility (17)")
step("PSP72", "PSP68", seg("Consider now the symmetric representation", "is independent of $a$ and $b$."),
     "Substituting $y=x$ gives (18) and $\\ell<d_v$.", "substitute", "Substitute y=x")
step("PSP73", "PSP68", seg("By (\\ref{eq:idxy}), we have", "becomes $\\frac{d_v}ex^{d_v-e}\\neq 0$."),
     "Leading terms of $g$ computed in (19)-(20).", "algebraic_manipulation", "Leading terms of g")
step("PSP74", "PSP68", seg("Comparing the leading terms on both sides of (\\ref{eq:idg1})", "satisfies the property assumed in the proposition."),
     "Obtain (21) and the additive $h=\\tilde c_\\ell(u)+(d_v/e)c_k(v)$.", "conclude", "Additive h")
step("PSP75", "PP13", seg("First note that, arguing as in the previous case", "satisfies the property assumed in the proposition.",
                          end_after="Then Lemma~\\ref{common} implies that"),
     "Case $k=d_u$: multiplicative relation (22) gives multiplicative $h$.", "case_split", "Case k = d_u")
step("PSP76", "PSP75", seg("First note that, arguing as in the previous case", "depends only on $f$ and not on $\\gamma'$.)"),
     "Also $\\ell=d_v$; (15) gives $c_{d_u}(\\eta)=\\mu c_{d_u}(\\xi)$ (22).", "algebraic_manipulation", "Derive (22)")
step("PSP77", "PSP75", seg("Consider now the system\n", "and we remove all of them from $Q_0$."),
     "Common factor; discard pairs with vanishing leading coefficients.", "bound_estimate", "Common factor and pruning")
step("PSP78", "PSP75", seg("Then Lemma~\\ref{common} implies that", "satisfies the property assumed in the proposition."),
     "Lemma 19 gives (23) and multiplicative $h$.", "conclude", "Multiplicative h")
step("PSP79", "PP13", seg("In either of the two cases, substituting $(x,y)=(p,q)$", "as asserted.\n$\\Box$", after="The case $k=d_u$."),
     "Substitute $(p,q)$ to get $h(a,p)=h(b,q)$.", "conclude", "Conclude Proposition 17")
s = F["F36"]["statement"]
env("LP3", "F36", "lemma", "Leading-coefficient relation for common factors (Lemma 19)",
    statement_short="If $p_1(x)-q_1(y)$ and $p_2(x)-q_2(y)$ share a factor, their leading coefficients satisfy $(a_1/b_1)^{d_2}=(a_2/b_2)^{d_1}$.",
    assumptions=["Let $f,g\\in{\\mathbb R}[x,y]$ be two polynomials of the special form",
                 "assume that they have a nontrivial common factor",
                 "Assume also that, for $i=1,2$, $\\deg p_i = \\deg q_i$, and denote this common value by $d_i$"],
    conclusions=[F["F39"]["statement"]])
env("EP12", "F39", "equation", "Leading coefficient relation (12)")
s = seg("By dividing $p_1$ and $q_1$ by $b_1$", "as asserted. $\\Box$")
node("PP14", "proof", "Proof of Lemma 19", s, conf=0.9, proves="LP3", proof_strategy=["algebraic_manipulation"],
     statement_short="The LT-polynomials share a factor, so $c_1x^{d_1}-y^{d_1}$, $c_2x^{d_2}-y^{d_2}$ have a common root with $x_0\\neq0$.")
step("PSP80", "PP14", seg("By dividing $p_1$ and $q_1$ by $b_1$", "c_2=a_2/b_2\\ne 0$."),
     "Normalize the leading terms.", "setup", "Normalize")
step("PSP81", "PP14", seg("As noted above, the fact that $f$ and $g$ share a common factor", "(x,y)\\in {\\mathbb C}\\times {\\mathbb C}$."),
     "Common factor of LT-polynomials: infinitely many common complex roots.", "apply_lemma", "Common roots")
step("PSP82", "PP14", seg("In particular, there exists $(x_0,y_0)\\in {\\mathbb C}\\times {\\mathbb C}$", "as asserted. $\\Box$"),
     "A root with $x_0\\ne0$ gives $c_1^{d_2}=c_2^{d_1}$.", "conclude", "Conclude (12)")
for nid, fid, nm in [("EP13", "F42", "System (13) on S(gamma')"), ("EP14", "F43", "Reduced system (14)"),
                     ("EP15", "F45", "Leading coefficient identity (15)"), ("EP16", "F46", "Additive relation on gamma' (16)"),
                     ("EP17", "F48", "Factorization f(a,x)-f(b,y)=(c_k(x)-c_k(y)-lambda)g (17)"),
                     ("EP18", "F49", "Diagonal identity (18)"), ("EP19", "F50", "LT of g (19)"),
                     ("EP20", "F51", "LT of g explicitly (20)"), ("EP21", "F52", "Additive invariant (21)"),
                     ("EP22", "F53", "Multiplicative relation on gamma' (22)"), ("EP23", "F56", "Multiplicative invariant (23)")]:
    env(nid, fid, "equation", nm)

# ───────────────────────── 5.1 Directions ─────────────────────────
s = seg("For a finite point set $P\\subset{\\mathbb R}^2$ we denote by $S(P)$", "determined by pairs of points of $P$.")
node("DP4", "definition", "Number of directions S(P)", s, "external", 0.9, origin_citation="standard (uncited)", definiendum="$S(P)$")
node("CnjP1", "conjecture", "Scott's conjecture on directions",
     "He conjectured that $S(P) \\ge|P|-1$ for any non-collinear planar point set.", "external", 0.85,
     origin_citation="Scott 1970", assumptions=["for any non-collinear planar point set"], conclusions=["$S(P) \\ge|P|-1$"])
node("TP14", "theorem", "Ungar's theorem", "This was settled in the affirmative by Ungar~\\cite{Ung}.", "external", 0.7,
     origin_citation="Ungar 1982")
s = seg("Sets for which equality holds are called {\\em critical}", "are called {\\em near-critical}.")
node("DP5", "definition", "Critical and near-critical point sets", s, "external", 0.85, origin_citation="Jamison 1984",
     definiendum=["critical", "near-critical"], genus="planar point set")
s = seg("One result in this direction, due to Elekes~\\cite{El3}", "(see \\cite{El3} for the exact statement).")
node("TP15", "theorem", "Elekes' theorem on few directions with many collinear points", s, "external", 0.7, origin_citation="Elekes 1999")
ext("TP16", "F57", "theorem", "Elekes' theorem on directions on a polynomial curve", "Elekes 1999",
    assumptions=["Let $\\gamma\\subset{\\mathbb R}^2$ be a curve of the form $y = f(x)$, where $f$ is some constant-degree polynomial, and $\\deg f\\ge 3$",
                 "for any finite point set $P\\subset \\gamma$"], conclusions=["$S(P)=\\omega(|P|)$"])
env("TP17", "F58", "theorem", "Directions on a polynomial curve (Theorem 21)",
    assumptions=["Let $\\gamma\\subset{\\mathbb R}^2$ be a curve of the form $y = f(x)$, where $f$ is a constant-degree polynomial, and $\\deg f\\ge 3$",
                 "for any finite point set $P\\subset \\gamma$"], conclusions=["$S(P)=\\Omega(|P|^{4/3})$"], tags=["directions", "bound"])
env("PP15", "F80", "proof", "Proof of Theorem 21", proves="TP17", proof_strategy=["direct"],
    statement_short="Apply Corollary 3 to the slope function $g(x,y)=(f(x)-f(y))/(x-y)$, non-special by Elekes.")
ext("TP18", "F59", "theorem", "Elekes-Szabo theorem on directions on algebraic curves", "Elekes and Szabo 2013",
    assumptions=["Let $\\gamma\\subset{\\mathbb R}^2$ be an irreducible constant-degree algebraic curve"],
    conclusions=["either $\\gamma$ is a conic section, or, for any finite point set $P\\subset \\gamma$, we have $S(P)=\\omega(|P|)$"])
s = seg("It is easy to construct examples of a finite set $P$ that lies on a conic section", "distinct directions.")
node("RP1", "remark", "Conic sections determine few directions", s, conf=0.8, rigor="semi_formal")
s = seg("For the proof, Elekes and Szab\\'o use their earlier result", "given by Theorem~\\ref{thm:ESz2}.")
node("RP2", "remark", "Extending Theorem 1 to implicit surfaces would sharpen Theorem 22", s, conf=0.75,
     statement_short="Extending Theorem 1 to trivariate implicit surfaces would sharpen the Elekes-Szabo direction gap.")

# ───────────────────────── 5.2 Distinct distances ─────────────────────────
s = seg("For a finite point set $P$ (lying in some Euclidean space), we denote by $D(P)$", "determined by pairs of points of $P$.")
node("DP6", "definition", "Number of distinct distances D(P)", s, "external", 0.9, origin_citation="standard (uncited)", definiendum="$D(P)$")
ext("TP19", "F60", "theorem", "Charalambides' theorem", "Charalambides 2013",
    assumptions=["Let $\\gamma\\subset{\\mathbb R}^d$ be a constant-degree irreducible algebraic curve, which is not an algebraic helix",
                 "for any finite point set $P\\subset\\gamma$"], conclusions=["$D(P)=\\Omega(|P|^{5/4})$"])
s = seg("(Here an {\\it algebraic helix} is either a line", "for some parameter $k\\le d/2$.)")
node("DP7", "definition", "Algebraic helix", s, "external", 0.85, origin_citation="Charalambides 2013",
     definiendum="algebraic helix", genus="curve",
     statement_short="A line, or a curve rigidly equivalent to $(\\alpha_j\\cos u_j,\\alpha_j\\sin u_j)_{j\\le k}$.")
ext("TP20", "F61", "theorem", "Pach-de Zeeuw theorem", "Pach and de Zeeuw 2013",
    assumptions=["Let $\\gamma\\subset{\\mathbb R}^2$ be a constant-degree irreducible algebraic curve which is not a line or a circle",
                 "for any finite point set $P\\subset\\gamma$"], conclusions=["$D(P)=\\Omega(|P|^{4/3})$"])
env("TP21", "F62", "theorem", "Distinct distances on polynomial curves (Theorem 25)", main=True,
    assumptions=[sub(F["F62"]["statement"], "Let $\\gamma\\subset{\\mathbb R}^d$", "are some constant-degree polynomials")],
    conclusions=["either $\\gamma$ is a line, or, for any finite point set $P\\subset\\gamma$, $D(P)=\\Omega(|P|^{4/3})$"],
    tags=["distinct_distances", "bound"])
env("PP16", "F81", "proof", "Proof of Theorem 25", proves="TP21", proof_strategy=["contradiction", "case_analysis"],
    statement_short="If $\\|\\gamma(t)-\\gamma(s)\\|^2$ had a special form, comparing derivatives and leading terms forces $\\gamma$ to be a line; else apply Corollary 3.")
step("PSP83", "PP16", seg("Consider the bivariate polynomial function \n$$\nf(t,s)", "for some univariate polynomials $h,\\varphi,\\psi$.",
                          end_after="Suppose that $f$ is of one of the forms $h(\\varphi(t)+\\psi(s))$"),
     "Set $f(t,s)=\\|\\gamma(t)-\\gamma(s)\\|^2$, normalize $x_i(0)=0$, suppose $f$ special.", "introduce_variable", "Distance polynomial")
step("PSP84", "PP16", seg("We claim that in this case $\\gamma$ must be a line", "as claimed."),
     "Claim: a special form forces $\\gamma$ to be a line.", "contradiction_setup", "Claim gamma is a line")
step("PSP85", "PSP84", seg("Consider first the multiplicative special form.", "this yields a contradiction."),
     "Multiplicative form forces constant distances, impossible.", "case_split", "Multiplicative form")
step("PSP86", "PSP84", seg("Next consider the additive special form.", "as claimed."),
     "Additive form forces $\\|\\gamma(t)-\\gamma(s)\\|=|\\varphi(t)-\\varphi(s)|$, so $\\gamma$ is a line.", "case_split", "Additive form")
step("PSP87", "PSP86", seg("Next consider the additive special form.", "of the polynomial on the left-hand side of this identity)."),
     "Substituting $t=s$ gives (24) with $x_0$ a multiple root of $h$.", "substitute", "Substitute t=s")
step("PSP88", "PSP86", seg("Taking derivatives on both sides of (\\ref{eq:hx0}) twice", "=(\\varphi(t)-\\varphi(s))^2.\n\\end{equation}"),
     "Mixed derivative and leading terms force $\\deg h=2$, giving (26).", "algebraic_manipulation", "h is quadratic")
step("PSP89", "PSP86", seg("We have assumed that neither of the polynomials $x_i$ has a constant term", "as claimed."),
     "Equality in Cauchy-Schwarz: $\\gamma(t)$ parallel to $\\gamma(s)$, so $\\gamma$ is a line.", "conclude", "gamma is a line")
step("PSP90", "PP16", seg("Hence, if $\\gamma$ is not a line, $f$ cannot have one of the special forms", "as asserted.\n$\\Box$"),
     "Apply Corollary 3.", "conclude", "Apply Corollary 3")
for nid, fid, nm in [("EP24", "F63", "Additive form after t=s (24)"), ("EP25", "F64", "Mixed derivative identity (25)"),
                     ("EP26", "F65", "Distance equals |phi(t)-phi(s)| (26)")]:
    env(nid, fid, "equation", nm)
s = seg("Recently, Bronner et al.~\\cite{BSS} considered a bipartite version", "for more results of this kind).")
node("TP22", "theorem", "Bronner-Sharir-Sheffer line-versus-space distances", s, "external", 0.8, origin_citation="Bronner, Sharir and Sheffer 2014",
     assumptions=[sub(s, "we are given two finite point sets", "contained in a line $\\ell$")],
     conclusions=[sub(s, "the number of distinct distances spanned", "orthogonal to $\\ell$")])

# ───────────────────────── 5.3 Sum-product ─────────────────────────
s = seg("Variants of the sum-product problem have been studied intensively", "and $A\\cdot A=\\{uv\\mid u,v\\in A\\}$.")
node("TP23", "theorem", "Erdos-Szemeredi sum-product theorem", s, "external", 0.85, origin_citation="Erdos and Szemeredi 1983",
     assumptions=["for any finite set $A\\subset{\\mathbb Z}$"], conclusions=[sub(s, "there exists $c> 0$", "|A|^{1+c},")],
     tags=["sum_product"])
s = seg("The currently best known lower bound is due to Solymosi", "{2\\lceil\\log|A|\\rceil^{1/3}}.\n$$")
node("TP24", "theorem", "Solymosi's sum-product bound", s, "external", 0.85, origin_citation="Solymosi 2009",
     assumptions=["for any finite set $A\\subset{\\mathbb R}$"], conclusions=[sub(s, "|A + A|+|A \\cdot  A|\\ge \\frac", "^{1/3}}.")],
     tags=["sum_product"])
s = seg("One of the significant generalizations of this problem is the work by Elekes et al.", "\\end{equation}")
node("TP25", "theorem", "Elekes-Nathanson-Ruzsa convexity bound", s, "external", 0.85, origin_citation="Elekes, Nathanson and Ruzsa 2000",
     assumptions=[sub(s, "for any given finite set $A\\subset {\\mathbb R}$", "containing $A$")],
     conclusions=[F["F66"]["statement"]], tags=["sum_product", "convexity"])
env("EP27", "F66", "equation", "Convex sumset bound (27)", origin="external", origin_citation="Elekes, Nathanson and Ruzsa 2000")
ext("TP26", "F67", "theorem", "Li-Roche-Newton theorem (sums)", "Li and Roche-Newton 2012",
    assumptions=["Let $f$ be a continuous strictly convex or concave function on the reals",
                 "Let $A,C\\subset{\\mathbb R}$ be finite sets, such that $|A|=|C|=N$"], conclusions=[F["F68"]["statement"]])
env("EP28", "F68", "equation", "Li-Roche-Newton bound (28)", origin="external", origin_citation="Li and Roche-Newton 2012")
env("LP4", "F69", "lemma", "Piecewise convex Li-Roche-Newton bound (Lemma 27)",
    assumptions=["Let $A,C\\subset{\\mathbb R}$ be finite sets, such that $|A|=|C|=N$",
                 "let $f:{\\mathbb R}\\to{\\mathbb R}$ be a continuous function",
                 sub(F["F69"]["statement"], "Suppose that there exist", "on each open interval $(x_i,x_{i+1})$")],
    conclusions=[F["F70"]["statement"]])
env("EP29", "F70", "equation", "Piecewise convex bound (29)")
env("PP17", "F82", "proof", "Proof of Lemma 27", proves="LP4", proof_strategy=["direct"],
    statement_short="Restrict to the largest pieces $A'$, $C'$ inside one convexity interval and apply Li-Roche-Newton.")
s = F["F71"]["statement"]
ext("TP27", "F71", "theorem", "Shen's theorem", "Shen 2012",
    assumptions=["Let $f$ be a bivariate constant-degree real polynomial"],
    conclusions=[sub(s, "either $f$ is of the form", "\\Omega(|A|^{5/4}).")], tags=["sum_product"])
s = seg("In view of Corollary~\\ref{cor:main},", "we always have $|f(A,A)|=\\Omega(|A|^{4/3})$.")
node("RP3", "remark", "Shen's theorem matters only for special forms", s, conf=0.8)
NOT = "$f$ is not of one of the forms $f(x,y)=h(\\varphi(x)+\\psi(y))$, or $f(x,y)=h(\\varphi(x)\\cdot\\psi(y))$, for some univariate polynomials $h,\\varphi,\\psi$"


def shen_variant(nid, fid, name, **kw):
    s = F[fid]["statement"]
    c1 = sub(s, "for any finite set $A\\subset{\\mathbb R}$, one has", "\\Omega(|A|^{4/3}).")
    c2 = s[s.index("either $f$ is of the form $f(x,y)=h(ax+by)$"):].rstrip()
    env(nid, fid, "corollary", name,
        assumptions=["Let $f$ be a bivariate constant-degree real polynomial", NOT, "Otherwise"],
        conclusions=[c1, c2],
        parts=[{"assumptions": [NOT], "conclusions": [c1]}, {"assumptions": ["Otherwise"], "conclusions": [c2]}],
        tags=["sum_product", "bound"], **kw)


shen_variant("CP3", "F72", "Improved Shen-type sum-product bound (Corollary 29)",
             statement_short="Non-special $f$: $|A+A|+|f(A,A)|=\\Omega(|A|^{4/3})$; special but not $h(ax+by)$: $\\Omega(|A|^{24/19}/\\log^{2/19}|A|)$.")
env("PP18", "F83", "proof", "Proof of Corollary 29", proves="CP3", proof_strategy=["case_analysis"],
    statement_short="Non-special case by Corollary 3; special forms by Lemma 27 applied to $\\varphi$ (or $\\ln\\circ\\varphi$) and $C=\\psi(A)$.")
step("PSP91", "PP18", seg("If $f$ is not of one of the forms $f(x,y)=h(\\varphi(x)+\\psi(y))$, or $f(x,y)=h(\\varphi(x)\\cdot\\psi(y))$, Corollary", "=\\Omega\\left(|A|^{4/3}\\right).\n$$"),
     "Non-special $f$: Corollary 3.", "case_split", "Non-special case")
step("PSP92", "PP18", seg("To treat the complementary case, assume that $f$ has one of the above forms", "it also suffices to assume that $h$ is non-constant."),
     "Special case: reduce to $\\varphi$ nonlinear, $\\psi$, $h$ non-constant.", "case_split", "Special case setup")
step("PSP93", "PP18", seg("If $f$ has the form $f(x,y)=h(\\varphi(x)+\\psi(y))$, we apply Lemma", "the conditions of the lemma are satisfied."),
     "Additive form: apply Lemma 27 to $\\varphi$, $C=\\psi(A)$.", "apply_lemma", "Additive form: Lemma 27")
step("PSP94", "PP18", seg("If $f$ is of the multiplicative special form", "the sets $A$ and $C:=\\ln(\\psi(A))$."),
     "Multiplicative form: Lemma 27 to $\\ln\\circ\\varphi$.", "apply_lemma", "Multiplicative form: Lemma 27")
step("PSP95", "PP18", seg("In the former case we obtain", "and the asserted bound follows."),
     "Constant-degree $h$ preserves the bound.", "bound_estimate", "Additive conclusion")
step("PSP96", "PP18", seg("In the latter case a similar argument shows that", "as asserted.\n$\\Box$", after="In the former case we obtain"),
     "Same for the multiplicative form.", "conclude", "Multiplicative conclusion")
ext("TP28", "F73", "theorem", "Li-Roche-Newton theorem (differences)", "Li and Roche-Newton 2012",
    assumptions=["Let $f$ be a continuous strictly convex or concave function on the reals",
                 "Let $A,C\\subset{\\mathbb R}$ be finite sets, such that $|A|=|C|=N$"], conclusions=[F["F74"]["statement"]])
env("EP30", "F74", "equation", "Li-Roche-Newton difference bound (30)", origin="external", origin_citation="Li and Roche-Newton 2012")
node("PP19", "proof", "Proof of Corollary 31", "The proof is similar to the one of Corollary~\\ref{cor:impshen}.", conf=0.75,
     proves="CP4", proof_strategy=["direct"], statement_short="As for Corollary 29, using the difference version of Li-Roche-Newton.")
shen_variant("CP4", "F75", "Shen-type bound with differences (Corollary 31)", rigor="semi_formal",
             statement_short="As Corollary 29 with $A-A$; special non-$h(ax+by)$ case gives $\\Omega(|A|^{14/11}/\\log^{2/11}|A|)$.")
s = seg("In the special case where $f(x,y) = h(ax + by)$", "for some results of this kind for finite fields).")
node("RP4", "remark", "Sharpness of the h(ax+by) exception", s, conf=0.9,
     statement_short="For $f=h(ax+by)$ with e.g. rational $b/a$ there are sets with $|A\\pm A|+|f(A,A)|=\\Theta(|A|)$.")

# ───────────────────────── 6 Conclusion ─────────────────────────
node("OpenP1", "open_problem", "Extension to trivariate polynomials (Elekes-Szabo setup)",
     seg("An obvious direction for further research is to extend the machinery", "on a three-dimensional grid $A\\times B\\times C$."), conf=0.8)
node("OpenP2", "open_problem", "Extension to the complex field",
     seg("We believe that our analysis can also be applied over the complex field", "open problem."), conf=0.85)
node("OpenP3", "open_problem", "Extension to higher-dimensional grids",
     seg("Another interesting challenge is to extend the result to higher-dimensional grids", "for four-dimensional grids."), conf=0.8)
node("OpenP4", "open_problem", "Grids of higher-dimensional sets",
     seg("An even more challenging direction would be to extend the analysis to cases where", "are not one-dimensional."), conf=0.75)
node("OpenP5", "open_problem", "Degree dependence of the bounds",
     seg("Another interesting project is to obtain a sharp calibration", "interpolate between the two extreme situations noted above?"), conf=0.75,
     statement_short="Find bounds depending on $\\deg f$ that interpolate between constant degree and $d=\\Theta(\\sqrt n)$.")
node("OpenP6", "open_problem", "Improving the bound on M",
     seg("Another open problem is to improve the bound on $M$", "and suspect it to be much smaller."), conf=0.9)

# ───────────────────────── edges ─────────────────────────
# proofs argued in prose / with hand-written "Proof." whose span we corrected
for p, r, c, b in [("PP1", "TP5", 0.75, "inferred"), ("PP2", "CP1", 0.85, "named"), ("PP3", "TP6", 0.75, "named"),
                   ("PP4", "ClP1", 0.8, "inferred"), ("PP5", "CP2", 0.85, "named"), ("PP6", "TP7", 0.85, "named"),
                   ("PP7", "PrP1", 0.9, "named"), ("PP8", "LP2", 0.85, "named"), ("PP9", "PrP2", 0.9, "named"),
                   ("PP10", "PrP3", 0.9, "named"), ("PP11", "PrP4", 0.9, "named"), ("PP12", "ClP2", 0.9, "named"),
                   ("PP13", "PrP5", 0.9, "named"), ("PP14", "LP3", 0.9, "named"), ("PP19", "CP4", 0.75, "inferred")]:
    E(p, r, "proves", c, b)
# results built on results
E("PrP1", "PP3", conf=0.85, basis="named"); E("PrP4", "PP3", conf=0.85, basis="named")
E("PrP1", "PP6", conf=0.9, basis="named"); E("PrP4", "PP6", conf=0.9, basis="named")
E("TP7", "TP6", "specializes", 0.9, "named")
E("TP11", "TP12", "generalizes", 0.85, "named")
E("TP5", "TP20", "generalizes", 0.9, "named")
E("TP25", "TP27", "generalizes", 0.9, "named")
E("CnjP1", "TP14", "resolves", 0.9, "named")
E("PrP2", "PSP21", conf=0.9, basis="named")
E("TP12", "PSP24", conf=0.95, basis=None, mention=True)
E("TP6", "PP5", conf=0.95, basis=None, mention=True)
E("TP6", "RP2", conf=0.95, basis=None, mention=True)
E("TP18", "RP2", conf=0.95, basis=None, mention=True)
E("TP6", "OpenP6", conf=0.95, basis=None, mention=True)
E("TP7", "OpenP6", conf=0.95, basis=None, mention=True)
E("TP27", "RP3", conf=0.9, basis="named", mention=True)
E("TP7", "PSP57", conf=0.95, basis=None, mention=True)
E("TP7", "PP11", conf=0.95, basis=None, mention=True)   # "the second part of the proof of Theorem 2"
E("TP3", "OpenP1", conf=0.8, basis="named", mention=True)
E("TP7", "OpenP1", conf=0.7, basis="inferred", mention=True)
E("TP16", "TP17", conf=0.9, basis="named", mention=True)       # "sharpening of this result"
E("TP19", "TP21", conf=0.9, basis="named", mention=True)       # "improving the bound given in Theorem 23"
E("TP25", "TP26", conf=0.9, basis="named", mention=True)       # "was recently improved by"
E("TP10", "PSP49", conf=0.7, basis="inferred")                 # common roots -> common factor
E("TP10", "PSP53", conf=0.7, basis="inferred")
E("ClP2", "PSP52", conf=0.85, basis="named")                   # "Hence, a decomposable h must be ..."
E("TP28", "PP19", conf=0.85, basis="named")                    # "This allows us to prove"
E("PP18", "PP19", conf=0.8, basis="named")
E("CP4", "RP4", conf=0.8, basis="named")
E("CP3", "RP4", conf=0.7, basis="inferred")
E("TP17", "RP1", conf=0.6, basis="inferred", mention=True)
# steps within proofs
E("PSP6", "PSP14", conf=0.85, basis="named")      # "By the above analysis, applied to f_0"
E("PSP37", "PSP38", conf=0.8, basis="inferred")
E("PSP34", "PSP38", conf=0.75, basis="inferred")  # irreducibility of g_2 by choice of eta
E("PSP34", "PSP39", conf=0.75, basis="inferred")
E("PSP52", "PSP54", conf=0.8, basis="inferred")
E("PSP53", "PSP54", conf=0.75, basis="inferred")
E("PSP85", "PSP90", conf=0.75, basis="inferred")
E("PSP86", "PSP90", conf=0.75, basis="inferred")
E("PSP93", "PSP95", conf=0.8, basis="named")
E("PSP94", "PSP96", conf=0.8, basis="named")
E("PSP48", "PSP49", conf=0.8, basis="inferred")
E("PSP48", "PSP52", conf=0.75, basis="inferred")
E("PSP47", "PSP48", conf=0.8, basis="named")
E("PSP15", "PSP17", conf=0.8, basis="inferred")
E("PSP17", "PSP19", conf=0.8, basis="inferred")
E("PSP18", "PSP19", conf=0.8, basis="inferred")
E("PSP41", "PSP44", conf=0.75, basis="inferred")
E("PSP62", "PSP63", conf=0.8, basis="inferred")
E("PSP64", "PSP65", conf=0.8, basis="inferred")
E("PSP67", "PSP69", conf=0.85, basis="named")
E("PSP67", "PSP76", conf=0.85, basis="named")
E("PSP81", "PSP82", conf=0.85, basis="inferred")
E("PSP25", "PSP29", conf=0.8, basis="inferred")
E("PSP28", "PSP29", conf=0.8, basis="inferred")
E("PSP29", "PSP31", conf=0.75, basis="inferred")
E("PSP30", "PSP32", conf=0.8, basis="inferred")
E("PSP31", "PSP32", conf=0.85, basis="inferred")
# defined terms
for t in ["DP3", "ClP1", "TP9", "PP7", "PP11", "PP12", "ClP2"]:
    E("DP2", t, conf=0.8, basis="term")
for t in ["TP8", "CP2", "PP7", "PP10", "PP11", "PP13", "ClP2"]:
    E("DP3", t, conf=0.8, basis="term")
E("DP1", "TP2", conf=0.8, basis="term")
for t in ["CnjP1", "DP5", "TP15", "TP16", "TP17", "TP18", "PP15"]:
    E("DP4", t, conf=0.8, basis="term")
E("DP5", "TP15", conf=0.7, basis="term")
for t in ["TP19", "TP20", "TP21", "PP16"]:
    E("DP6", t, conf=0.8, basis="term")
E("DP7", "TP19", conf=0.85, basis="term")

rigor_n = sum("rigor" in n for n in nodes)
graph = {
    "metadata": {
        "title": "Polynomials vanishing on grids: The Elekes-R\u00f3nyai problem revisited",
        "arxiv_id": "1401.7419", "authors": ["Orit E. Raz", "Micha Sharir", "J\u00f3zsef Solymosi"], "year": 2014,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe", "extraction_date": "2026-11-16",
        "rigor_nonformal_count": rigor_n, "paper_style": ["theorem_proof"],
        "extraction_notes": [
            {"category": "source_problem", "nodes": ["PP7", "PP11", "PP12", "PP14"],
             "note": "latex_facts ended four hand-written proofs at the wrong place (Prop. 12 and 16 proofs cut at the next inner environment; "
                     "Claim 18 and Lemma 19 proofs run on to a later \\Box). Spans were corrected to the author's \\square/\\Box, so these are prose-matched proof nodes."},
            {"category": "boundary_uncertain", "nodes": ["PP9", "PP10", "PP13"],
             "note": "Subsections 3.1, 3.2 and 4.1 are titled 'Proof of Proposition ...' and have no proof environment; each is one section-filling proof node. "
                     "In 4.1 the LT-polynomial notation and Lemma 19 with its proof sit inside the proof, so the notation is a step, not a definition node."},
            {"category": "boundary_uncertain", "nodes": ["PP8", "LP2"],
             "note": "Lemma 14 is stated after its argument ('Thus we have proved the following lemma'); its proof node is the argument from 'We put d_u' inside the proof of Proposition 12."},
            {"category": "type_uncertain", "nodes": ["TP14", "TP15"],
             "note": "Ungar's and Elekes' results are only alluded to in one sentence; kept as external theorems at low confidence rather than dropped."},
            {"category": "source_problem", "nodes": ["EP28", "EP30"],
             "note": "The source uses \\label{eq:LR} twice (Theorems 26 and 30); a \\ref to it is ambiguous."},
            {"category": "not_extracted", "nodes": [],
             "note": "The intro 'Extensions' paragraph (results of Sharir-Solymosi and Raz et al. given only parenthetically) and the Conclusion's comparison (i)-(iv) with Elekes-Ronyai and the remark on Tao's work are discussion, not extracted."},
        ],
        "extraction_comment": "",
    },
    "nodes": nodes, "edges": edges,
}

report = finalize(graph, read_tex(TEX))
print("matched", report["matched_to_environment"], "labels", report["labels_filled"],
      "proves_added", len(report["proves_added"]), "ref_uses", len(report["ref_uses_added"]),
      "ref_backward", len(report["ref_backward"]))
print("orphans", report.get("orphans"))
for x in report["ref_uses_added"]: print("REF", x)
print("BACK", report["ref_backward"])
for e in report["errors"]:
    print("ERROR", e)
for w in report["warnings"]:
    print("warn", w)
if report["errors"]:
    sys.exit(1)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(graph, f, ensure_ascii=False, indent=1)
print("wrote", OUT)
