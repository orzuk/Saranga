"""Build the SARANGA v7 extraction of Ford & Konyagin 2019 (arXiv 1909.03903).

Spans are chosen by reading; this script only slices them from the prepared
source of latex_facts.py, assembles nodes/edges and runs finalize()."""
import json, re, subprocess, sys, datetime, os
sys.path.insert(0, "/mnt/c/Code/Github/Saranga/src")
from extraction_finalize import finalize
from latex_facts import read_tex

CASE = "/mnt/c/Code/Github/Saranga/corpus/case_studies/ai_pairs/ford_konyagin_2019"
TEX = f"{CASE}/arxiv_src/main.tex"
OUT = f"{CASE}/ford_konyagin_2019.json"
WORK = os.environ.get("WORK", "/tmp/claude-1000/-mnt-c-Code-Github-Saranga/900aa43c-9f70-4954-99d8-7461d4796bc0/scratchpad/aipairs/work_ford_konyagin_2019")
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, "/mnt/c/Code/Github/Saranga/src/latex_facts.py", TEX,
                "--out", f"{WORK}/facts.json"], check=True, capture_output=True)
facts = json.load(open(f"{WORK}/facts.json"))
SRC = facts["source"]
F = {f["id"]: f for f in facts["facts"]}
SEC = {s["id"]: f'{s["number"]} {s["title"]}' for s in facts["sections"]}


class Span(str):
    """A verbatim span that remembers where it starts in the prepared source."""
    start = None


def ws(s, start=None):
    out = Span(re.sub(r"\s+", " ", s).strip())
    out.start = start
    return out


def pos(anchor, after=0):
    i = SRC.find(anchor, after)
    assert i >= 0, ("anchor not found", anchor[:60])
    return i


def span(start, end, after=0):
    """Verbatim span from the first occurrence of `start` (at/after `after`) through `end`."""
    if isinstance(after, str):
        after = pos(after)
    i = pos(start, after)
    j = pos(end, i) + len(end)
    return ws(SRC[i:j], i)


def fact(fid):
    f = F[fid]
    return ws(SRC[f["start"]:f["end"]], f["start"])


def sec_of_fact(fid):
    return SEC[F[fid]["section"]]


def sec_at(offset):
    cur = ""
    for s in facts["sections"]:
        if s.get("inside") is None and s["start"] <= offset:
            cur = f'{s["number"]} {s["title"]}'
    return cur


nodes, edges = [], []
NODE = {}


def node(**kw):
    kw.setdefault("origin", "paper")
    if "section" not in kw:
        st = kw["statement"]
        k = getattr(st, "start", None)
        if k is None:
            k = pos(st[:30])
        kw["section"] = sec_at(k)
    nodes.append(kw)
    NODE[kw["id"]] = kw
    return kw


def edge(s, t, typ="uses", conf=0.8, basis="inferred", **kw):
    e = {"source": s, "target": t, "type": typ, "confidence": conf, "basis": basis}
    e.update(kw)
    edges.append(e)


def steps(parent, items, conf=0.75):
    """items: list of (id, name, subclass, statement, short[, children])."""
    for k, it in enumerate(items, 1):
        sid, nm, sub, st, short = it[:5]
        p = NODE[parent]
        node(id=sid, type="proof_step", name=nm, subclass=sub, statement=st,
             statement_short=short, parent_id=parent, step_order=k, confidence=conf,
             section=p["section"], origin=p["origin"])
        if len(it) > 5:
            steps(sid, it[5], conf)


EXT_STD = "standard (uncited)"

# =====================================================================
# 1 Introduction
# =====================================================================
node(id="ClP1", type="claim", name="(n+1) divides binom(2n,n) (Catalan numbers)",
     statement=span("That $(n+1)|\\binom{2n}{n}$ for every positive integer $n$", "integrality of  the Catalan numbers."),
     confidence=0.7, origin="external", origin_citation=EXT_STD,
     assumptions=["for every positive integer $n$"], conclusions=["$(n+1)|\\binom{2n}{n}$"],
     tags=["central_binomial_coefficient", "divisibility"])
node(id="TP4", type="theorem", name="Pomerance: n+k | binom(2n,n) for almost all n (k>0)",
     statement=span("Pomerance showed with a simple argument that when $k$ is positive", "some $a_k>0$."),
     confidence=0.85, origin="external", origin_citation="Pomerance 2015",
     assumptions=["when $k$ is positive"],
     conclusions=["almost all $n$ have the property  $n+k|\\binom{2n}{n}$",
                  "the exceptional set up to $x$ is $O(x^{1-a_k})$ for some $a_k>0$"],
     statement_short="For fixed $k>0$, $n+k\\mid\\binom{2n}{n}$ for all $n\\le x$ outside a set of size $O(x^{1-a_k})$.",
     tags=["central_binomial_coefficient", "divisibility", "density"])
node(id="TP5", type="theorem", name="Pomerance: the case k<=0 reduces to k=0",
     statement=span("When $k\\leqslant 0$, he proved that the set of such $n$ is", "+ O(x^{1-a_k}).\n\\]"),
     confidence=0.85, origin="external", origin_citation="Pomerance 2015",
     assumptions=["When $k\\leqslant 0$"],
     conclusions=["the set of such $n$ is governed by the set of such $n$ corresponding to $k=0$"],
     statement_short="For $k\\le 0$ the count of $n\\le x$ with $(n+k)\\mid\\binom{2n}{n}$ equals the $k=0$ count up to $O(x^{1-a_k})$.",
     tags=["central_binomial_coefficient", "divisibility"])
node(id="CnjP1", type="conjecture", name="Pomerance's conjecture: n | binom(2n,n) on a set of positive lower density",
     statement=span("Pomerance conjectured \nthat $n|", "then  $n\\nmid \\ensuremath{\\binom{2n}{n}}$."),
     confidence=0.8, origin="external", origin_citation="Pomerance 2015",
     assumptions=[], conclusions=["$n|\\ensuremath{\\binom{2n}{n}}$ on a set of positive lower density"],
     statement_short="Pomerance conjectured that $n\\mid\\binom{2n}{n}$ on a set of positive lower density; he showed upper density at most $1-\\log 2$.",
     tags=["central_binomial_coefficient", "divisibility", "density"])
node(id="TP6", type="theorem", name="Sanna: upper density of n | binom(2n,n) at most 1 - log 2 - 0.0551",
     statement=span("The upper asymptotic  density was later improved by Sanna", "$ \\leqslant 1-\\log 2 -0.0551$."),
     confidence=0.85, origin="external", origin_citation="Sanna 2018",
     assumptions=[], conclusions=["$ \\leqslant 1-\\log 2 -0.0551$"],
     tags=["central_binomial_coefficient", "density"])

node(id="TP1", type="theorem", name="Positive density of n with n^l | binom(2n,n)",
     statement=fact("F1"), confidence=1.0, main=True,
     assumptions=["Fix $\\ell\\in{\\mathbb N}$.",
                  "Let $U_1,U_2,\\ldots$ be independent uniform-$[0,1]$ random variables"],
     conclusions=["The set of $n$ with $n^\\ell|\\binom{2n}{n}$ has a positive asymptotic density $c_\\ell$."],
     statement_short="For each fixed $\\ell$, $n^\\ell\\mid\\binom{2n}{n}$ on a set of positive density $c_\\ell=\\mathbb{E}\\prod_j(1-2^{-g_j}\\sum_{h<\\ell}\\binom{g_j}{h})$ with $g_j$ from uniform stick-breaking.",
     tags=["central_binomial_coefficient", "divisibility", "density", "anatomy_of_integers"])
node(id="TP2", type="theorem", name="Asymptotic formula for c_l via the Dickman function",
     statement=fact("F3"), confidence=1.0, main=True,
     assumptions=["as $\\ell\\to\\infty$", "$\\rho$ is the Dickman function"],
     conclusions=["c_\\ell \\sim \\rho\\( 2\\ell + 1 - \\log(2\\ell \\log (2\\ell)) - \\frac{\\log\\log (2\\ell)}{\\log 2\\ell}\\),"],
     statement_short="As $\\ell\\to\\infty$, $c_\\ell\\sim\\rho(2\\ell+1-\\log(2\\ell\\log 2\\ell)-\\log\\log 2\\ell/\\log 2\\ell)$.",
     tags=["dickman_function", "asymptotics", "density"])
node(id="DP1", type="definition", name="Dickman function",
     statement=span("The Dickman function $\\rho$ is the unique continuous", "\\quad (u>1).\n\\end{equation}"),
     confidence=0.85, origin="external", origin_citation=EXT_STD,
     definiendum="Dickman function $\\rho$", genus="the unique continuous solution of the differential-delay equation",
     tags=["dickman_function", "foundational"])
node(id="ClP2", type="claim", name="Decay of the Dickman function",
     statement=span("Roughly, $\\rho(u)$ decays like $1/\\Gamma(u)$", "+ O(1))}.\n\\end{equation}"),
     confidence=0.7, origin="external", origin_citation=EXT_STD,
     assumptions=[], conclusions=["$\\rho$ is strictly decreasing for $u>1$"],
     statement_short="$\\rho(u)$ decays roughly like $1/\\Gamma(u)$: it is strictly decreasing for $u>1$ and $\\rho(u)=e^{-u(\\log u+\\log\\log u+O(1))}$.",
     tags=["dickman_function", "asymptotics"])
node(id="PP20", type="proof", name="Heuristic for Theorem 2",
     statement=span("Given Theorem \\ref{main_theorem}, a rought heuristic", "which equals $\\rho(2\\ell)$."),
     confidence=0.7, rigor="semi_formal", proof_strategy=["other"],
     statement_short="Heuristic: each factor of the product is near 1 for $g_j\\gg 2\\ell$ and near 0 for $g_j\\ll 2\\ell$, so $c_\\ell\\approx P(g_j\\ge 2\\ell\\ \\forall j)=\\rho(2\\ell)$.",
     tags=["heuristic", "dickman_function"])
node(id="DP2", type="definition", name="Set B of n coprime to binom(2n,n)",
     statement=span("A related problem is the study of the set $\\ensuremath{\\mathcal{B}}$", "A082916 of the OEIS \\cite{OEIS}."),
     confidence=0.8, definiendum="$\\ensuremath{\\mathcal{B}}$", genus="positive integers $n$",
     differentia=["$n$ and $\\binom{2n}{n}$ are coprime"],
     tags=["central_binomial_coefficient", "coprimality"])
node(id="TP7", type="theorem", name="Sanna: #(B up to x) << x/sqrt(log x)",
     statement=span("In \\cite{sanna}, Sanna showed that", "for all $x>1$."),
     confidence=0.85, origin="external", origin_citation="Sanna 2018",
     assumptions=["for all $x>1$"], conclusions=["$\\# (\\ensuremath{\\mathcal{B}} \\cap [1,x]) \\ll x/\\sqrt{\\log x}$"],
     tags=["coprimality", "upper_bound"])
node(id="ClP3", type="claim", name="B contains all odd primes",
     statement=span("On the other hand, $\\ensuremath{\\mathcal{B}}$ contains all odd primes", "for all $x\\geqslant2$."),
     confidence=0.7, origin="external", origin_citation=EXT_STD,
     assumptions=["for all $x\\geqslant2$"],
     conclusions=["$\\ensuremath{\\mathcal{B}}$ contains all odd primes", "$\\# (\\ensuremath{\\mathcal{B}} \\cap [1,x]) \\geqslant (1+o(1))x/\\log x$"],
     tags=["coprimality", "lower_bound", "primes"])
node(id="TP3", type="theorem", name="Asymptotic count of n coprime to binom(2n,n)",
     statement=fact("F6"), confidence=1.0, main=True,
     assumptions=["as $x\\to\\infty$"],
     conclusions=["$\\# \\{n\\leqslant x : (n,\\ensuremath{\\binom{2n}{n}})=1 \\} \\sim c x/\\log x$"],
     statement_short="The number of $n\\le x$ with $(n,\\binom{2n}{n})=1$ is $\\sim c\\,x/\\log x$, $c$ an explicit series of simplex integrals of $h(x)=x^{-1}2^{1-\\lfloor 1/x\\rfloor}$.",
     tags=["coprimality", "asymptotics", "central_binomial_coefficient"])
node(id="RP1", type="remark", name="Rapid convergence of the series for c",
     statement="As $h$ is bounded, the series for $c$ converges rapidly.", confidence=0.65,
     tags=["series", "convergence"])
node(id="ClP5", type="claim", name="Numerical value c = 1.526453...",
     statement=span("Numerically, $c=1.526453\\ldots$", "(See section \\ref{sec:c})."),
     confidence=0.75, rigor="numerical",
     assumptions=[], conclusions=["$c=1.526453\\ldots$"], tags=["numerics", "constant"])

# --- 1.1 Heuristics
node(id="TP8", type="theorem", name="Kummer's criterion",
     statement=span("By Kummer's criterion \\cite{K},", "has at least $\\ell$ carries."),
     confidence=0.9, origin="external", origin_citation="Kummer 1852",
     assumptions=["$p$ is prime"],
     conclusions=["$p^{\\ell}|\\binom{2n}{n}$ if and only if the addition of $n$ and $n$ in base-$p$ has at least $\\ell$ carries"],
     equivalent_conditions=["$p^{\\ell}|\\binom{2n}{n}$", "the addition of $n$ and $n$ in base-$p$ has at least $\\ell$ carries"],
     statement_short="$p^\\ell\\mid\\binom{2n}{n}$ iff adding $n+n$ in base $p$ produces at least $\\ell$ carries.",
     tags=["binomial_coefficients", "p_adic", "carries"])
node(id="ClP4", type="claim", name="Carries as fractional parts {n/p^s} > 1/2",
     statement=span("This is equivalent to $\\{n/p^s\\}>\\frac12$", "values of $s\\in {\\mathbb N}$."),
     confidence=0.7, origin="external", origin_citation=EXT_STD,
     assumptions=[], conclusions=["$\\{n/p^s\\}>\\frac12$ for at least $\\ell$ values of $s\\in {\\mathbb N}$"],
     tags=["carries", "fractional_parts"])
node(id="RP2", type="remark", name="Heuristic probability that p^l divides binom(2n,n)",
     statement=span("If $p$ is large, then this means (essentially) that", "\\binom{k-1}{h}.\n\\]"),
     confidence=0.7, rigor="heuristic",
     statement_short="For large $p\\|n$, about $k=\\lfloor\\log n/\\log p\\rfloor-1$ base-$p$ digits are free; if random, $p^\\ell\\mid\\binom{2n}{n}$ with a binomial-tail probability.",
     tags=["heuristic", "carries", "probability"])
node(id="TP10", type="theorem", name="Donnelly-Grimmett: large prime factors are Poisson-Dirichlet",
     statement=span("The paper \\cite{DG} gives a simple, transparent proof", "drawn at random from $[1,x]$)."),
     confidence=0.85, origin="external", origin_citation="Donnelly & Grimmett 1993",
     also_stated_at=[span("Donelly and Grimmett \\cite{DG}", "the Poisson-Dirichlet distribution.")],
     assumptions=["where $n$ is drawn at random from $[1,x]$"],
     conclusions=["$(X_1,\\ldots,X_k)$ and \\[ \\(\\frac{\\log p_1(n)}{\\log n}, \\ldots, \\frac{\\log p_k(n)}{\\log n}\\) \\] have identical distributions"],
     statement_short="The normalized log-sizes of the $k$ largest prime factors of a random $n\\le x$ converge in law to the first $k$ Poisson-Dirichlet coordinates.",
     tags=["anatomy_of_integers", "poisson_dirichlet", "prime_factors"])
node(id="DP3", type="definition", name="Stick-breaking realization of the Poisson-Dirichlet distribution",
     statement=span("Let $(X_1,X_2,\\ldots)$ be the infinite", "\\ldots. \\end{equation}"),
     confidence=0.8, origin="external", origin_citation=EXT_STD,
     definiendum=["$(X_1,X_2,\\ldots)$", "$Y_j$"],
     statement_short="$Y_1=U_1$, $Y_2=(1-U_1)U_2,\\ldots$ (uniform stick-breaking); $(X_j)$ is their decreasing rearrangement.",
     tags=["poisson_dirichlet", "stick_breaking"])
node(id="TP9", type="theorem", name="Stick-breaking gives the Poisson-Dirichlet distribution",
     statement="Then $(X_1,X_2,\\ldots)$ has the Poisson-Dirichlet distribution.",
     confidence=0.7, origin="external", origin_citation=EXT_STD,
     assumptions=[], conclusions=["$(X_1,X_2,\\ldots)$ has the Poisson-Dirichlet distribution"],
     tags=["poisson_dirichlet"])
node(id="PP21", type="proof", name="Heuristic for Theorem 1",
     statement=span("Combining this with our heuristic above about divisibility", "we arrive at \nTheorem \\ref{main_theorem}."),
     confidence=0.7, rigor="semi_formal", proof_strategy=["probabilistic"],
     statement_short="Heuristic: combine the random-digit carry heuristic for each large prime with the Poisson-Dirichlet law of the large prime factors.",
     tags=["heuristic"])
node(id="PP22", type="proof", name="Heuristic for Theorem 3",
     statement=span("The heuristic for Theorem \\ref{thm:coprime} is simpler.", "yields the result in Theorem \\ref{thm:coprime}."),
     confidence=0.7, rigor="semi_formal", proof_strategy=["probabilistic"],
     statement_short="Heuristic: $n=p_1\\cdots p_k$ with $p_i=x^{u_i}$ is coprime to $\\binom{2n}{n}$ with probability $\\prod 2^{1-\\lfloor 1/u_i\\rfloor}$; sum with the prime number theorem.",
     tags=["heuristic"])

# =====================================================================
# 2 small prime factors
# =====================================================================
node(id="LP1", type="lemma", name="Few n with p^v | n but p^{lv} not dividing binom(2n,n)",
     statement=fact("F9"), confidence=1.0,
     assumptions=["Let $p$ be prime, $v\\in {\\mathbb N}$, $\\ell\\in {\\mathbb N}$ and $p^{\\ell v} \\leqslant x^{1/100}$."],
     conclusions=["\\# \\Big\\{n\\leqslant x : p^v|n, \\, p^{\\ell v}\\nmid \\ensuremath{\\binom{2n}{n}} \\Big\\} \\ll \\frac{x^{1-\\frac{1}{3\\log p}}}{p^v} e^{v/3}."],
     statement_short="For $p^{\\ell v}\\le x^{1/100}$, few $n\\le x$ with $p^v\\mid n$ fail $p^{\\ell v}\\mid\\binom{2n}{n}$: $\\ll x^{1-1/(3\\log p)}e^{v/3}/p^v$.",
     tags=["small_primes", "upper_bound", "carries"])
node(id="PP1", type="proof", name="Proof of Lemma 2.1", statement=fact("F10"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Count base-$p$ digit strings: by Kummer at most $\\ell v-1$ of the free digits are $\\ge p/2$; bound the binomial sum by Stirling.",
     tags=["counting", "carries"])
b = F["F10"]["start"]
steps("PP1", [
    ("PSP1", "Write n in base p", "introduce_variable",
     span("Suppose that $n\\leqslant x$ and $p^v|n$.", "so that $b_0=\\cdots=b_{v-1}=0$.", b),
     "Write $n$ in base $p$ with $D=\\lfloor\\log x/\\log p\\rfloor$; the last $v$ digits vanish."),
    ("PSP2", "Digit count is large", "bound_estimate",
     span("Also observe that the hypotheses imply", "\\leqslant \\frac{D-v}{98}.\n\\]", b),
     "The hypotheses give $D\\ge 100v$ and $\\ell v\\le (D-v)/98$."),
    ("PSP3", "Choices of the leading digit", "bound_estimate",
     span("The number\nof choices for $b_{D}$", "at most $x/p^D$.", b),
     "At most $x/p^D$ choices for the leading digit."),
    ("PSP4", "Kummer's criterion limits large digits", "apply_lemma",
     span("By Kummer's criterion,\nif $p^{\\ell v}", "when $p=2$.", b),
     "By Kummer, at most $\\ell v-1$ free digits are $\\ge p/2$; count such strings."),
    ("PSP5", "Stirling bound and conclusion", "conclude",
     span("Recalling that $\\ell v \\leqslant (D-v)/98$", "and the claimed inequality follows.", b),
     "Stirling gives $\\binom{D-v}{\\ell v}\\ll e^{0.057(D-v)}$, yielding $\\ll x p^{-v}e^{-(D-v)/3}$."),
])

node(id="PrP1", type="proposition", name="Small prime factors of n almost always divide binom(2n,n) to order l",
     statement=fact("F11"), confidence=1.0,
     assumptions=["For large $x$, let $\\ensuremath{\\delta}$ satisfy $0 < \\ensuremath{\\delta} \\leqslant 1$.",
                  "write $n=A_nB_n$, where $P^+(A_n)\\leqslant x^{\\ensuremath{\\delta}} <P^{-}(B_n)$.", "Fix $\\ell\\in{\\mathbb N}$."],
     conclusions=["\\# \\Big\\{n\\leqslant x : A_n^\\ell \\nmid \\binom{2n}{n} \\Big\\} \\ll_\\ell x \\ensuremath{\\mathrm{e}}^{-1/(300\\ell \\ensuremath{\\delta})}."],
     statement_short="Writing $n=A_nB_n$ with $A_n$ the $x^\\delta$-smooth part, $A_n^\\ell\\nmid\\binom{2n}{n}$ for only $\\ll_\\ell xe^{-1/(300\\ell\\delta)}$ of $n\\le x$.",
     tags=["small_primes", "upper_bound", "smooth_part"])
node(id="PP2", type="proof", name="Proof of Proposition 1", statement=fact("F12"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Sum Lemma 2.1 over primes $p\\le x^\\delta$ and small $v$, bounding large $v$ trivially by $x/p^v$.",
     tags=["summation"])
node(id="PrP2", type="proposition", name="Few n coprime to binom(2n,n) with a small prime factor",
     statement=fact("F13"), confidence=1.0,
     assumptions=[], conclusions=["is $O(\\frac{x}{\\log x} e^{-1/(3\\delta)})$"],
     statement_short="Integers $n\\le x$ coprime to $\\binom{2n}{n}$ with a prime factor below $n^\\delta$ number $O(e^{-1/(3\\delta)}x/\\log x)$.",
     tags=["small_primes", "coprimality", "sieve"])
node(id="PP3", type="proof", name="Proof of Proposition 2", statement=fact("F14"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Repeat the digit count of Lemma 2.1 with $\\ell=1$, using a sieve bound for the digit $b_1$ so the number has no prime factor below $p$.",
     tags=["sieve", "carries"])
b = F["F14"]["start"]
steps("PP3", [
    ("PSP6", "Digit count with a sieve", "apply_lemma",
     span("Fix $p$ and consider those $n$", "\\# b_1 \\ll \\frac{p}{\\log p}.\n\\]", b),
     "Fix the smallest prime $p$; argue as for Lemma 2.1, sieving the digit $b_1$."),
    ("PSP7", "Bound and summation over p", "conclude",
     span("It follows that\n\\[", "completes the proof.", b),
     "Hence $\\ll x^{1-1/(3\\log p)}/(p\\log p)$ for each $p$; sum over $p\\le x^\\delta$."),
])

# =====================================================================
# 3 Exponential sum estimates
# =====================================================================
node(id="LP2", type="lemma", name="Weyl-van der Corput inequality", statement=fact("F15"), confidence=1.0,
     origin="external", origin_citation="Graham & Kolesnik 1991, Theorems 2.2, 2.8",
     assumptions=["Let $j\\geqslant 2$ be an integer, let $I$ be an interval and suppose that $f\\in C^{j}(I)$ and that"],
     conclusions=["\\sum_{n\\in I} e(f(n)) \\ll |I|(\\ensuremath{\\alpha}^2\\ensuremath{\\lambda})^{\\frac{1}{4J-2}}+|I|^{1-\\frac{1}{2J}} \\ensuremath{\\alpha}^{\\frac{1}{2J}}  +|I|^{1-\\frac{2}{J}+\\frac{1}{J^2}}\\ensuremath{\\lambda}^{-\\frac{1}{2J}},"],
     statement_short="If $\\lambda\\le|f^{(j)}|\\le\\alpha\\lambda$ on $I$, then $\\sum_{n\\in I}e(f(n))$ is bounded by three terms in $|I|,\\alpha,\\lambda$ with $J=2^{j-2}$.",
     tags=["exponential_sums", "van_der_corput"])
node(id="LP3", type="lemma", name="Exponential sums of alpha u + sum beta_r u^{-r}", statement=fact("F16"), confidence=1.0,
     assumptions=["Let $N\\in {\\mathbb N}$", "where $\\ensuremath{\\alpha}\\in {\\mathbb R}$, $1\\leqslant r_1\\leqslant r_2$, and for some $A\\in[1,N^{1/2}]$ we have"],
     conclusions=["\\max_{I \\subset (N,2N]} \\sum_{n\\in I} e(f(n)) \\ll_{r_2} N \\( N^{-1/2^{j}} + A^{-1/4} \\),"],
     statement_short="For $f(u)=\\alpha u+\\sum\\beta_r u^{-r}$ with a dominant large $\\beta_{r_1}$, sums of $e(f(n))$ over $(N,2N]$ save $N^{-1/2^j}+A^{-1/4}$.",
     tags=["exponential_sums"])
node(id="PP4", type="proof", name="Proof of Lemma 3.2", statement=fact("F20"), confidence=1.0,
     proof_strategy=["case_analysis", "direct"],
     statement_short="Compute $f^{(j)}$, show it is dominated by the $\\beta_{r_1}$ term, then apply the Weyl-van der Corput inequality, separating $j=3$ from $j\\ge 4$.",
     tags=["exponential_sums"])
b = F["F20"]["start"]
steps("PP4", [
    ("PSP8", "Reductions", "setup", span("We apply Lemma \\ref{Weyl}.", "Also note that $j\\geqslant 3$.", b),
     "Apply Lemma 3.1; WLOG $N$ large and $j\\le\\log\\log N/\\log 2$."),
    ("PSP9", "Size of the j-th derivative", "bound_estimate",
     span("Denoting by $r^{(j)}$ the rising factorial", "\\ensuremath{\\alpha}= 2^{r_1+j+2}.\n\\]", b),
     "The $\\beta_{r_1}$ term dominates $f^{(j)}$, so $\\lambda\\le|f^{(j)}|\\le\\alpha\\lambda$ with explicit $\\lambda,\\alpha$."),
    ("PSP10", "Apply Weyl-van der Corput", "apply_lemma",
     span("Inserting this bound into\n Lemma \\ref{Weyl}", "where $J=2^{j-2}$.", pos("Inserting this bound into", b)),
     "Lemma 3.1 gives (3.5)."),
    ("PSP11", "Range of lambda", "bound_estimate",
     span("We note that from \\eqref{betar} and\nthe definition of $j$", "\\leqslant r_1^{(j)} N^{-3/2}.\n\\]", b),
     "The definition of $j$ pins $\\lambda$ between $A/(2^{r_1+j+1}N^3)$ and $r_1^{(j)}N^{-3/2}$."),
    ("PSP12", "Case j = 3", "case_split",
     span("When $j=3$, therefore, the right side", "\\ll N^{-1/4}+A^{-1/4}.\n \\]", b),
     "For $j=3$ the bound is $N^{-1/4}+A^{-1/4}$."),
    ("PSP13", "Case j >= 4 and conclusion", "case_split",
     span("Now assume that $j\\geqslant 4$ so that $J\\geqslant 4$.", "this concludes the proof.", b),
     "For $j\\ge4$ the bound is $N^{-1/(4J)}=N^{-1/2^j}$; combine the cases."),
])
edge("PSP9", "PSP10", conf=0.8); edge("PSP10", "PSP12", conf=0.8); edge("PSP10", "PSP13", conf=0.8)
edge("PSP11", "PSP12", conf=0.8); edge("PSP11", "PSP13", conf=0.8)

node(id="LP4", type="lemma", name="Exponential sums over primes", statement=fact("F23"), confidence=1.0,
     assumptions=["Assume $f$ satisfies \\eqref{fu}, where the coefficients satisfy \\eqref{betar} for some $A\\in [1,N^{1/6}]$."],
     conclusions=["\\max_{I\\subset (N,2N]} \\sum_{p\\in I} e(f(p)) \\ll_{r_2} N (\\log N)^4 \\big( N^{-\\frac{1}{3\\cdot 2^j}} + A^{-1/10} \\big),"],
     statement_short="The prime analogue of Lemma 3.2: $\\sum_{p\\in I}e(f(p))\\ll N(\\log N)^4(N^{-1/(3\\cdot2^j)}+A^{-1/10})$ for $A\\le N^{1/6}$.",
     tags=["exponential_sums", "primes", "vaughan_identity"])
node(id="PP5", type="proof", name="Proof of Lemma 3.3", statement=fact("F24"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Vaughan's identity splits the prime sum into Type I sums ($S_2,S_3$, by Lemma 3.2) and a Type II sum $S_4$. $S_4$ is handled by Cauchy-Schwarz and Lemma 3.2 on the differenced phase $f(bc_1)-f(bc_2)$.",
     tags=["exponential_sums", "vaughan_identity", "cauchy_schwarz"])
b = F["F24"]["start"]
steps("PP5", [
    ("PSP14", "Conventions", "setup", span("Our technique is standard.", "may depend on $r_1,r_2$.", b),
     "Standard technique; constants may depend on $r_1,r_2$."),
    ("PSP15", "Vaughan's identity", "apply_lemma",
     span("We begin by applying Vaughan's identity", "d>N^{1/3}} \\mu(d).\n\\]", b),
     "Vaughan's identity with $U=V=N^{1/3}$ splits the sum into $S_2,S_3,S_4$."),
    ("PSP16", "Type I sum S_2: setup", "apply_lemma",
     span("We may apply Lemma \\ref{expsumf} directly to $S_2$", "replaced by \n$\\beta_r/(ab)^r$.", b),
     "Apply Lemma 3.2 to $S_2$ for fixed $a,b$ with rescaled $N$ and $\\beta_r$."),
    ("PSP17", "Type I sum S_2: bound", "bound_estimate",
     span("We check that\n\\[\nA \\leqslant N^{1/6}", "+A^{-1/4} \\big).\n\\end{equation}", b),
     "The hypotheses of Lemma 3.2 hold, giving (3.7)."),
    ("PSP18", "Type I sum S_3", "bound_estimate",
     span("Bounding the inner sum over $c$ in  $S_2$", "+A^{-1/4} \\big).\n\\end{equation}", pos("Bounding the inner sum", b)),
     "The same argument with partial summation gives (3.8)."),
    ("PSP19", "Type II sum S_4: Cauchy-Schwarz", "bound_estimate",
     span("For $S_4$, we break up the range", "\\Big|^2  \\Big)^{1/2}.\n}", b),
     "Dyadic split in $b$, Cauchy-Schwarz and $|h(b)|\\le\\tau(b)$."),
    ("PSP20", "Expand the square", "algebraic_manipulation",
     span("Next, we expand the square", "is a subinterval of $(B,2B]$.", b),
     "Expanding the square gives (3.9), a sum over pairs $c_1,c_2$."),
    ("PSP21", "Near-diagonal pairs", "case_split",
     span("Let $R$ be a large constant", "to the right side of \\eqref{sumbc1c2}.", b),
     "Pairs with $|c_1-c_2|$ small contribute $O(N^2(\\log N)^2/(A^{1/5}B))$."),
    ("PSP22", "Far pairs via Lemma 3.2", "case_split",
     span("Now suppose that $|c_1-c_2| > \\frac{RN}{BA^{1/5}}$.", "+ A^{-1/5}   \\big).\n\\]", b),
     "For distant pairs the differenced phase satisfies Lemma 3.2's hypotheses with $A'\\ge A^{4/5}$."),
    ("PSP23", "Bound S_4 and conclude", "conclude",
     span("Summing over all pairs $c_1,c_2$", "this completes the proof.", b),
     "Summing over pairs gives (3.10); insert (3.7), (3.8), (3.10) into (3.6)."),
])
edge("PSP15", "PSP16", conf=0.75); edge("PSP16", "PSP17", conf=0.8)
edge("PSP17", "PSP18", conf=0.7); edge("PSP19", "PSP20", conf=0.8)
edge("PSP20", "PSP21", conf=0.75); edge("PSP20", "PSP22", conf=0.75)
edge("PSP21", "PSP23", conf=0.8); edge("PSP22", "PSP23", conf=0.8); edge("PSP19", "PSP23", conf=0.75)

# =====================================================================
# 4 Detecting fractional parts
# =====================================================================
node(id="DP4", type="definition", name="Fractional part",
     statement="Denote by  $\\{x\\}$ the fractional part of $x$.", confidence=0.85,
     origin="external", origin_citation=EXT_STD, definiendum="$\\{x\\}$",
     tags=["fractional_parts", "notation"])
node(id="LP5", type="lemma", name="Selberg's majorant and minorant trigonometric polynomials",
     statement=fact("F32"), confidence=1.0, origin="external", origin_citation="Selberg; Montgomery 1994, Ch. 1",
     assumptions=["For any $K\\in {\\mathbb N}$ and any non-empty interval $I\\subset {\\mathbb R}/{\\mathbb Z}$"],
     conclusions=["there is a trigonometric polynomial $S_{K,I}^+(x)=\\sum_{|n|\\leqslant K} a_n e(nx)$ which majorizes the indicator function of $I$"],
     statement_short="Trigonometric polynomials of degree $K$ majorize/minorize $1_I$ with coefficients $\\le 4/(|n|+1)$ and integrals $|I|\\pm 1/(K+1)$.",
     tags=["harmonic_analysis", "beurling_selberg"])
node(id="PP6", type="proof", name="Reference for Lemma 4.1", statement=fact("F33"), confidence=1.0,
     origin="external", origin_citation="Montgomery 1994, Ch. 1",
     statement_short="Pointer to the explicit construction in Montgomery's Ten Lectures, Chapter 1.",
     tags=["reference"])
node(id="DP5", type="definition", name="t-simple set",
     statement=span("A subset $\\ensuremath{\\mathcal{R}}$ of ${\\mathbb R}^k$ is said to be", "consists of at most $t$ disjoint intervals."),
     confidence=0.9, definiendum="$t$-simple", genus="A subset $\\ensuremath{\\mathcal{R}}$ of ${\\mathbb R}^k$",
     differentia=["the 1-dimensional projection  $\\{ z_j : (z_1,\\ldots,z_k)\\in \\ensuremath{\\mathcal{R}} \\}$ consists of at most $t$ disjoint intervals"],
     statement_short="$\\mathcal R\\subset\\mathbb R^k$ is $t$-simple if each one-dimensional section is a union of at most $t$ intervals.",
     tags=["geometry", "foundational"])
node(id="PrP3", type="proposition", name="Simultaneous fractional parts of quotients of primes",
     statement=fact("F34"), confidence=1.0,
     assumptions=["Fix $\\ensuremath{\\varepsilon}$, $\\rho$ such that $0<\\rho<\\ensuremath{\\varepsilon}$ and let $k\\in {\\mathbb N}$ with $\\ensuremath{\\varepsilon} \\leqslant 1/k^2$.",
                  "$M_i \\geqslant x^{\\ensuremath{\\varepsilon}}$ for all i;", "$x/2^k < M_1\\cdots M_k m \\leqslant 2x$;",
                  "for all $i$, $M_i \\not\\in \\bigcup_{s\\leqslant 1/\\ensuremath{\\varepsilon}+1} (x^{(1-\\rho)/s},4x^{1/s}]$."],
     conclusions=["for some $\\xi>0$, which depends only on $\\ensuremath{\\varepsilon}$,$\\rho$ and $k$"],
     statement_short="For prime $k$-tuples in dyadic boxes in a $t$-simple region, the events $q_j^\\ell\\mid\\binom{2n}{n}$ (or $q_j\\nmid$) occur with the independent random-digit probabilities, up to $O(tx^{1-\\xi}/m)$.",
     tags=["fractional_parts", "equidistribution", "primes", "harmonic_analysis"])
node(id="PP7", type="proof", name="Proof of Proposition 3", statement=fact("F36"), confidence=1.0,
     proof_strategy=["direct", "case_analysis"],
     statement_short="Reduce divisibility to fractional parts $\\{n/q_j^{s+1}\\}$ via base-$q_j$ digits, detect them with Selberg polynomials, and bound the nonzero frequencies by Lemma 3.3. The key step is the exponential sum over $q_h$ with phase $\\alpha q_h+\\sum\\lambda P/q_h^s$.",
     tags=["harmonic_analysis", "exponential_sums"])
b = F["F36"]["start"]
steps("PP7", [
    ("PSP24", "Preliminary observations", "setup", span("First, we make some preliminary observations", "the quantities $M_j$ and $q_j$.", b),
     "Preliminary bounds on $M_j$ and $q_j$."),
    ("PSP25", "Bounds on M_j", "bound_estimate",
     span("Let $1\\leqslant j\\leqslant k$.\nBy (ii) and (iii)", "very rare in the next section.", b),
     "From (i)-(iii), $4x^{1/(s_j+2)}\\le M_j\\le x^{(1-\\rho)/(s_j+1)}$, i.e. (4.3)."),
    ("PSP26", "Case some s_j = 0", "case_split",
     span("If $s_j=0$ for some $j$", "follow trivially in this case.", b),
     "If some $s_j=0$, then $q_j^2>8n$ and $q_j\\nmid\\binom{2n}{n}$: trivial case."),
    ("PSP27", "Case all s_j >= 1: digits and carries", "case_split",
     span("Now assume that $s_j\\geqslant 1$ for every $j$.", "for every $s$ in the range  $1\\leqslant s\\leqslant  s_j$.", b),
     "$n$ has $s_j+2$ base-$q_j$ digits with small leading digit, so divisibility is a condition on $s_j$ fractional parts."),
    ("PSP28", "Discard q_i dividing m", "bound_estimate",
     span("Now we return to the proof of  the Proposition.", "if $\\xi<\\ensuremath{\\varepsilon}$.", b),
     "Tuples with some $q_i\\mid m$ are negligible."),
    ("PSP29", "Partition by digit patterns", "introduce_variable",
     span("For each $1\\leqslant j\\leqslant k$ and $1\\leqslant s\\leqslant s_j$, let $\\sigma_{j,s}", "1\\leqslant s\\leqslant s_j)  \\Bigg\\}.\n\\]", b),
     "Define $\\mathcal Q_\\Sigma$ by prescribing which half each fractional part lies in."),
    ("PSP30", "Reduction to (4.4)", "setup",
     span("Our main task is to prove that", "follow from \\eqref{Qsigma}.", b),
     "It suffices to show each $|\\mathcal Q_\\Sigma|$ has the expected size (4.4)."),
    ("PSP31", "Smooth approximation by Selberg polynomials", "apply_lemma",
     span("In order to prove \\eqref{Qsigma}, fix", "\\end{equation}", pos("In order to prove \\eqref{Qsigma}", b)),
     "Apply Lemma 4.1 to $[0,1/2]$, $[1/2,1]$ with $K=\\lfloor k\\varepsilon^{-2}\\rfloor$ and sandwich $|\\mathcal Q_\\Sigma|$ (4.5)."),
    ("PSP32", "Fourier expansion", "algebraic_manipulation",
     span("Denote by $\\ensuremath{\\boldsymbol{\\lambda}}$ an integral vector", "\\end{equation}", pos("Denote by $\\ensuremath{\\boldsymbol", b)),
     "Expand the product into frequencies $\\boldsymbol\\lambda$, giving (4.6)."),
    ("PSP33", "Main term and error term E", "bound_estimate",
     span("Using Lemma \\ref{Selberg}, we find that the main term", "\\bigg) \\Bigg|.\n\\]", b),
     "The zero frequency gives the main term; the rest is $E$, controlled by the largest nonzero-frequency sum (4.7)."),
    ("PSP34", "Isolate the variable q_h", "introduce_variable",
     span("Fixing $\\ensuremath{\\boldsymbol{\\lambda}}\\ne \\mathbf{0}$,", "and $P=(q_1\\cdots q_k m )/q_h$.", b),
     "Choose $h,r$; by $t$-simplicity $q_h$ runs over $\\le t$ intervals, with phase $f(q_h)=\\alpha q_h+\\sum\\lambda_{h,s}P/q_h^s$."),
    ("PSP35", "Size of P and of the frequencies", "bound_estimate",
     span("By (ii) and (iii),\n\\begin{equation}\\label{Plwr}", "\\ll M_h^{1/10}$ for large $x$.", b),
     "$P\\ge x^\\rho 2^{-k}M_h^{s_h}$ (4.8) and $|\\lambda_{h,s}|\\ll M_h^{1/10}$."),
    ("PSP36", "Apply Lemma 3.3", "apply_lemma",
     span("Therefore, for each interval $I$ we may apply", "\\ll x^{-\\xi} M_h.\n\\]", b),
     "Lemma 3.3 with $N=M_h$, $A=2^{-k}x^\\rho$ gives a power saving $x^{-\\xi}M_h$."),
    ("PSP37", "Conclude (4.4)", "conclude",
     span("Summing over all $q_i \\; (i\\ne h)$", "the proof of \\eqref{Qsigma}.", b),
     "Summing over the other $q_i$ gives $E\\ll tx^{1-\\xi}$, proving (4.4)."),
])
edge("PSP25", "PSP26", conf=0.8); edge("PSP25", "PSP27", conf=0.8); edge("PSP27", "PSP30", conf=0.8)
edge("PSP29", "PSP30", conf=0.8); edge("PSP31", "PSP32", conf=0.8); edge("PSP32", "PSP33", conf=0.8)
edge("PSP34", "PSP36", conf=0.8); edge("PSP35", "PSP36", conf=0.8); edge("PSP33", "PSP37", conf=0.8)
edge("PSP36", "PSP37", conf=0.8)

# =====================================================================
# 5 Proof of Theorem 1 (whole-section prose proof)
# =====================================================================
node(id="PP8", type="proof", name="Proof of Theorem 1",
     statement=span("Throughout this section, we will assume that $k$", "F(g_j).\n\\hfill \\hfill\n\\]"),
     confidence=0.9, proves="TP1", proof_strategy=["probabilistic", "direct"],
     statement_short="Sample $k$ large prime factors of a random $n$ in the Donnelly-Grimmett size-biased way, discard small primes and atypical tuples, and apply Proposition 3 in dyadic boxes. Lemma 5.1 then turns the resulting expectation into $\\mathbb E\\prod F(g_j)=c_\\ell$.",
     tags=["anatomy_of_integers", "probabilistic_model"])
S5 = pos("Throughout this section, we will assume that $k$")
node(id="LP6", type="lemma", name="Size-biased prime factor ratios are asymptotically uniform",
     statement=fact("F45"), confidence=1.0, origin="external",
     origin_citation="Donnelly & Grimmett 1993, Theorem 1 (modified)",
     assumptions=["Fix $k\\in {\\mathbb N}$.", "As $x\\to \\infty$"],
     conclusions=["the random vector $(X_1(n),\\ldots,X_k(n))$ converges weakly to the uniform distribution (that is, Lebesgue measure) on $[0,1]^k$."],
     statement_short="The size-biased ratios $X_i(n)$ of a random $n\\in(x,2x]$ converge in law to i.i.d. uniform variables on $[0,1]$.",
     tags=["anatomy_of_integers", "poisson_dirichlet", "weak_convergence"])
node(id="DP6", type="definition", name="Set Y_k(x) of typical k-tuples",
     statement=span("With $x$ fixed, let $\\ensuremath{\\mathcal{Y}}_k(x)$", "$y_i \\not\\in [x^{(1-\\ensuremath{\\varepsilon}^2)/s},8x^{1/s}]$.\n\\end{enumerate}"),
     confidence=0.9, definiendum="$\\ensuremath{\\mathcal{Y}}_k(x)$",
     genus="the set of $k$-tuples $\\mathbf{y}=(y_1,\\ldots,y_k)\\in [1,x]^k$",
     differentia=["$y_i \\geqslant  x^{\\ensuremath{\\varepsilon}}$ for all $i$;",
                  "$x^{1-\\ensuremath{\\delta}} \\leqslant y_1\\cdots y_k \\leqslant x^{1-\\ensuremath{\\delta}^2}$;"],
     statement_short="$k$-tuples with each $y_i\\ge x^\\varepsilon$, product in $[x^{1-\\delta},x^{1-\\delta^2}]$, and no $y_i$ near $x^{1/s}$.",
     tags=["anatomy_of_integers"])
node(id="LP7", type="lemma", name="Y_k(x) is (1/eps+2)-simple", statement=fact("F46"), confidence=1.0,
     assumptions=[], conclusions=["The set $\\ensuremath{\\mathcal{Y}}_k(x)$ is $(1/\\ensuremath{\\varepsilon}+2)$-simple."],
     tags=["geometry"])
node(id="PP9", type="proof", name="Proof of Lemma 5.2", statement=fact("F47"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="(a),(b) confine $y_j$ to one interval, from which (c) removes at most $1/\\varepsilon+1$ intervals.",
     tags=["geometry"])
node(id="LP8", type="lemma", name="Sampled tuple is typical with probability 1 - o(1)", statement=fact("F48"), confidence=1.0,
     assumptions=[], conclusions=["$\\mathbb{P}_x(\\mathbf{q}(n) \\not\\in \\ensuremath{\\mathcal{Y}}_k(x) \\text{ or some } q_i \\text{ not prime}) = \\overline{o}(1)$"],
     statement_short="With probability $1-\\bar o(1)$ the sampled $\\mathbf q(n)$ consists of primes and lies in $\\mathcal Y_k(x)$.",
     tags=["anatomy_of_integers", "probability"])
node(id="PP10", type="proof", name="Proof of Lemma 5.3", statement=fact("F49"), confidence=1.0,
     proof_strategy=["probabilistic", "case_analysis"],
     statement_short="Check conditions (a),(b),(c) of $\\mathcal Y_k(x)$ in turn using Lemma 5.1, the law of large numbers and Mertens' theorem; discard prime powers.",
     tags=["probability", "law_of_large_numbers"])
b = F["F49"]["start"]
steps("PP10", [
    ("PSP38", "Condition (a)", "bound_estimate",
     span("First, note that $\\mathbb{P}_x(n \\text{ has fewer", "upon recalling \\eqref{delepsrho}.", b),
     "Via (5.2) and Lemma 5.1, some $q_i<x^\\varepsilon$ has probability $\\le 2k\\varepsilon^{1/k}+o(1)=\\bar o(1)$."),
    ("PSP39", "Condition (b)", "bound_estimate",
     span("From \\eqref{qiX}, we have", "= \\overline{o}(1).\n\\]", b),
     "By Lemma 5.1 and the law of large numbers (5.3), $q_1\\cdots q_k\\in[x^{1-\\delta},x^{1-\\delta^2}]$ with probability $1-\\bar o(1)$."),
    ("PSP40", "Condition (c)", "bound_estimate",
     span("The probability that (c) fails", "=\\ensuremath{\\varepsilon}  = \\overline{o}(1).\n\\]", b),
     "Mertens' theorem bounds the chance of a prime power near $x^{1/s}$ by $O(\\varepsilon)$."),
    ("PSP41", "Non-prime q_i", "conclude",
     span("Finally, if every $q_i \\geqslant x^{\\ensuremath{\\varepsilon}}$", "This completes the proof.", b),
     "A non-prime $q_i\\ge x^\\varepsilon$ forces a large square-full divisor: $O(x^{1-\\varepsilon/2})$ such $n$."),
])
st_5_1 = span("Take a large integer $x$, and select a random integer", "This completes the proof.\n\\end{proof}", pos("\\subsection{Sampling large prime factors}"))
st_5_2 = span("From now on, the variables $q_i$ will denote primes.", "F(g_j).\n\\hfill \\hfill\n\\]")
steps("PP8", [
    ("PSP42", "Parameters and o-notation", "setup",
     span("Throughout this section, we will assume that $k$", "$e^k x^{1-1/k} = o(x)$."),
     "Fix $\\delta=e^{-2k/3}$, $\\varepsilon=k^{-2k}$ and the notations $o$ ($x\\to\\infty$) and $\\bar o$ ($k\\to\\infty$ after $x$)."),
    ("PSP43", "5.1 Sampling large prime factors", "introduce_variable", st_5_1,
     "Define the size-biased random tuple $\\mathbf q(n)$ and ratios $X_i(n)$, and the typical set $\\mathcal Y_k(x)$; Lemmas 5.1-5.3.", [
        ("PSP44", "Size-biased sampling of prime power divisors", "introduce_variable",
         span("Take a large integer $x$, and select a random integer", "(1\\leqslant i\\leqslant k)\n\\]"),
         "Pick $q_1\\mid n$ with probability $\\Lambda(q_1)/\\log n$, then $q_i$ from $n/(q_1\\cdots q_{i-1})$; set $X_i(n)$."),
        ("PSP45", "Relation q_i = n^{...}", "algebraic_manipulation",
         span("We observe the relation", "\\end{equation}", pos("We observe the relation")),
         "$q_i=n^{(1-X_1)\\cdots(1-X_{i-1})X_i}$ (5.2)."),
        ("PSP46", "Donnelly-Grimmett lemma", "setup",
         span("The following is essentially Theorem 1 of \\cite{DG}", "on $[0,1]^k$.\n\\end{lem}"),
         "State Lemma 5.1 (Donnelly-Grimmett), proved in the Appendix."),
        ("PSP47", "Notation P_x, E_x", "introduce_variable",
         span("We denote $\\mathbb{P}_x$, $\\mathbb{E}_x$", "uniform-$[0,1]$ random variables $U_1,\\ldots,U_k$."),
         "$\\mathbb P_x,\\mathbb E_x$ for the random $n$ model; $\\mathbb P,\\mathbb E$ for uniform $U_i$."),
        ("PSP48", "Typical tuples and Lemmas 5.2, 5.3", "setup",
         span("\\textbf{Definition.}\nWith $x$ fixed", "This completes the proof.\n\\end{proof}", pos("\\subsection{Sampling large prime factors}")),
         "Define $\\mathcal Y_k(x)$, show it is simple (Lemma 5.2) and typical (Lemma 5.3)."),
    ]),
    ("PSP49", "5.2 Completing the proof", "conclude", st_5_2,
     "Reduce to large primes in $\\mathcal Y_k(x)$, apply Proposition 3 in dyadic boxes, and pass to the uniform model.", [
        ("PSP50", "Goal (5.4)", "setup",
         span("From now on, the variables $q_i$ will denote primes.", "and then letting $k\\to \\infty$."),
         "It suffices to prove $\\mathbb P_x(n^\\ell\\mid\\binom{2n}{n})=c_\\ell+\\bar o(1)$."),
        ("PSP51", "Discard small primes and atypical tuples", "apply_lemma",
         span("We first show, using Proposition \\ref{smallprfact}", "\\end{equation}", pos("We first show, using Proposition")),
         "Proposition 1 and Lemma 5.3 reduce to $B_n^\\ell\\mid\\binom{2n}{n}$ with $\\mathbf q(n)\\in\\mathcal Y_k(x)$ (5.5)."),
        ("PSP52", "Large primes are the q_j", "bound_estimate",
         span("If $\\mathbf{q}(n) \\in \\ensuremath{\\mathcal{Y}}_k(x)$, then", "+\\overline{o}(1).\n\\]", pos("If $\\mathbf{q}(n) \\in \\ensuremath{\\mathcal{Y}}_k(x)$, then")),
         "In $\\mathcal Y_k(x)$, $B_n\\mid q_1\\cdots q_k$, so only $q_j^\\ell\\mid\\binom{2n}{n}$ matters."),
        ("PSP53", "Explicit probability of a tuple", "algebraic_manipulation",
         span("Combined with \\eqref{Px1}, this gives", "\\cdots \\log n/(q_1\\cdots q_{k-1})}.\n}"),
         "Write (5.6) and compute $\\mathbb P_x(\\mathbf q(n)=\\mathbf q\\wedge\\ldots)$ explicitly."),
        ("PSP54", "Dyadic decomposition", "substitute",
         span("It is convenient to place each $q_i$ into", "x < mz_1\\cdots z_k \\leqslant 2x \\}.\n\\]"),
         "Put each $q_i$ in a dyadic box $(M_i,2M_i]$; the weights become (5.7) and the sum (5.8)."),
        ("PSP55", "Apply Proposition 3 in each box", "apply_lemma",
         span("Now fix $\\mathbf{M}$ and $m$.", "\\ll_k (\\log x)^k$."),
         "$\\mathcal R(\\mathbf M,m)$ is simple; Proposition 3 with $\\rho=\\varepsilon^2$ gives the factor $\\prod F(s_j)$."),
        ("PSP56", "Resum over boxes", "substitute",
         span("Now sum over all $m$ and $\\mathbf{M}$", "\\end{equation}", pos("Now sum over all $m$ and")),
         "Resumming gives (5.9) with $s_j=\\lfloor\\log x/\\log q_j\\rfloor-1$ (5.10)."),
        ("PSP57", "Check of (5.10)", "bound_estimate",
         span("Indeed, clearly,", "as required\nfor \\eqref{sjM}."),
         "Condition (c) makes the floors for $q_j$ and $M_j$ agree."),
        ("PSP58", "Pass to the uniform model", "conclude",
         span("Using Lemma \\ref{R} again, followed by Lemma \\ref{DG}", "F(g_j).\n\\hfill \\hfill\n\\]"),
         "Lemmas 5.3 and 5.1 turn $\\mathbb E_x\\prod F(s_j)$ into $\\mathbb E\\prod F(g_j)$; the tail $j>k$ is negligible by the LLN."),
    ]),
])
edge("PSP44", "PSP45", conf=0.8); edge("PSP50", "PSP58", conf=0.75); edge("PSP51", "PSP52", conf=0.8)
edge("PSP52", "PSP53", conf=0.8); edge("PSP53", "PSP54", conf=0.8); edge("PSP54", "PSP55", conf=0.8)
edge("PSP55", "PSP56", conf=0.8); edge("PSP57", "PSP56", conf=0.75); edge("PSP56", "PSP58", conf=0.8)

# =====================================================================
# 6 Proof of Theorem 3
# =====================================================================
node(id="DP7", type="definition", name="Count N_{k,eps}(x)",
     statement=span("For fixed $k\\in {\\mathbb N}$ and $\\ensuremath{\\varepsilon}>0$ let", "8x^{1/s}] \\Big\\}.\n\\]"),
     confidence=0.85, definiendum="$\\ensuremath{\\mathcal{N}}_{k,\\ensuremath{\\varepsilon}}(x)$",
     statement_short="Number of squarefree $n=q_1\\cdots q_k\\in(x,2x]$ coprime to $\\binom{2n}{n}$ with all $q_i\\ge x^\\varepsilon$ and away from $x^{1/s}$.",
     tags=["coprimality", "counting"])
node(id="LP9", type="lemma", name="Asymptotic for N_{k,eps}(x)", statement=fact("F58"), confidence=1.0,
     assumptions=["For any fixed $k\\geqslant 2$ and $\\ensuremath{\\varepsilon}>0$"],
     conclusions=["where $h(v) = v^{-1} 2^{1-\\fl{1/v}}$."],
     statement_short="$|\\mathcal N_{k,\\varepsilon}(x)|=\\frac{x}{\\log x}\\{\\frac1{k!}\\int h(u_1)\\cdots h(u_k)+O_k(\\varepsilon^2)+o(1)\\}$, the integral over the simplex part of $[\\varepsilon,1]^k$.",
     tags=["coprimality", "asymptotics", "prime_number_theorem"])
node(id="PP11", type="proof", name="Proof of Lemma 6.1", statement=fact("F59"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Apply Proposition 3 with $m=1$ in each dyadic box, count prime tuples by the prime number theorem, and change variables $u_i=\\log y_i/\\log x$. Smoothing $h$ near its jumps lets the integral be rescaled onto the simplex.",
     tags=["prime_number_theorem", "change_of_variables"])
b = F["F59"]["start"]
steps("PP11", [
    ("PSP59", "Order primes and dyadic boxes", "introduce_variable",
     span("Consider $n\\in \\ensuremath{\\mathcal{N}}_{k,\\ensuremath{\\varepsilon}}(x)$", "(1\\leqslant i\\leqslant k)\\}$.", b),
     "Write $n=q_1<\\cdots<q_k$, define $\\mathcal T$ and the dyadic pieces $T(\\mathbf M)$."),
    ("PSP60", "Apply Proposition 3 with m = 1", "apply_lemma",
     span("With $\\mathbf{M}$ fixed, define", "\\end{equation}", b),
     "Proposition 3 with $m=1$, $\\rho=\\varepsilon^3$ gives the factor $2^{-(s_1+\\cdots+s_k)}$ (6.1)."),
    ("PSP61", "Prime number theorem", "apply_lemma",
     span("Using that $\\ensuremath{\\mathcal{T}}$ is $(1/\\ensuremath{\\varepsilon}+2)$-simple,\nrepeated", "\\end{align*}", b),
     "The PNT with classical error counts prime tuples in $T(\\mathbf M)$ by an integral."),
    ("PSP62", "Sum over boxes", "bound_estimate",
     span("Now for any $\\mathbf{y}\\in \\ensuremath{\\mathcal{T}}(\\mathbf{M})$", "\\end{equation}", b),
     "With $s_j=\\lfloor\\log x/\\log y_j\\rfloor-1$, summing over $\\mathbf M$ gives (6.2)."),
    ("PSP63", "Change of variables", "substitute",
     span("Making the change of variables", "\\Big] \\Big\\},\n\\]", b),
     "Substitute $u_i=\\log y_i/\\log x$."),
    ("PSP64", "Symmetrize and drop excluded set", "bound_estimate",
     span("Replacing the condition", "+ \\frac{\\log 2}{\\log x} \\bigg\\}\n\\]", b),
     "Unordering gives $1/k!$; the excluded neighbourhoods of $1/s$ cost $O(\\varepsilon^2x/\\log x)$."),
    ("PSP65", "Smooth the function h", "bound_estimate",
     span("Notice that in the region $\\ensuremath{\\mathcal{V}}$", "\\end{equation}", b),
     "Replace $h$ by a continuous $h_\\varepsilon$, linear near each $1/s$, at cost $O(k\\varepsilon^3/\\log x)$ in measure (6.3)."),
    ("PSP66", "Rescale onto the simplex", "algebraic_manipulation",
     span("Since $h(u)$ has bounded derivative", "+O\\pfrac{\\ensuremath{\\varepsilon}^2 x}{\\log x}.\n\\]", b),
     "The Lipschitz bound on $h_\\varepsilon$ lets $u_i$ be replaced by $u_i/v$, reducing to the simplex $\\sum u_i=1$."),
    ("PSP67", "Restore h and conclude", "conclude",
     span("We conclude by replacing each", "the proof is complete.", b),
     "Swapping $h_\\varepsilon$ back to $h$ costs $O(\\varepsilon^3x/\\log x)$."),
])
edge("PSP59", "PSP60", conf=0.8); edge("PSP60", "PSP62", conf=0.8); edge("PSP61", "PSP62", conf=0.8)
edge("PSP62", "PSP63", conf=0.8); edge("PSP63", "PSP64", conf=0.8); edge("PSP64", "PSP65", conf=0.75)
edge("PSP65", "PSP66", conf=0.8); edge("PSP66", "PSP67", conf=0.8)

node(id="PP12", type="proof", name="Proof of Theorem 3 from Lemma 6.1", statement=fact("F65"), confidence=1.0,
     proof_strategy=["case_analysis", "direct"],
     statement_short="Split $n$ by its number $k$ of prime factors; for each $k$, Lemma 6.1 gives the main term and Proposition 2 plus trivial bounds remove the exceptional $n$. Let $\\varepsilon\\to0$ then $K\\to\\infty$.",
     tags=["coprimality", "summation"])
b = F["F65"]["start"]
steps("PP12", [
    ("PSP68", "Sets N_k", "introduce_variable",
     span("Let $\\ensuremath{\\mathcal{N}}_k$ be the set of", "Fix $\\ensuremath{\\varepsilon}>0$.", b),
     "Let $\\mathcal N_k$ count $n\\in(x,2x]$ with $k$ prime factors and $(n,\\binom{2n}{n})=1$."),
    ("PSP69", "Primes: k = 1", "bound_estimate",
     span("Clearly \n\\[", "\\sim \\frac{x}{\\log x}.\n\\]", b),
     "$\\mathcal N_1\\sim x/\\log x$."),
    ("PSP70", "Four cases for k >= 2", "case_split",
     span("Now let $k\\geqslant 2$.", "4x^{1/s}]$. \n\\end{enumerate}", b),
     "Every $n\\in\\mathcal N_k$ falls in one of four classes.", [
        ("PSP71", "Case (1)", "case_split",
         span("Now let $k\\geqslant 2$.", "\\item[(1)] $n\\in \\ensuremath{\\mathcal{N}}_{k,\\ensuremath{\\varepsilon}}(x)$;", b),
         "$n\\in\\mathcal N_{k,\\varepsilon}(x)$."),
        ("PSP72", "Case (2)", "case_split",
         span("[(2)] $n$ has a prime factor smaller", "$x^{\\ensuremath{\\varepsilon}}$;", b), "$n$ has a prime factor below $x^\\varepsilon$."),
        ("PSP73", "Case (3)", "case_split",
         span("[(3)] $n$ is divisible by the square", "larger than $x^{\\ensuremath{\\varepsilon}}$; or", b), "$n$ has a large square factor."),
        ("PSP74", "Case (4)", "case_split",
         span("[(4)] $n$ has a prime factor in", "4x^{1/s}]$. \n\\end{enumerate}", b), "$n$ has a prime factor near some $x^{1/s}$."),
    ]),
    ("PSP75", "Bound cases (1)-(3)", "apply_lemma",
     span("Lemma \\ref{Nkx} gives the size", "$\\ll x^{1-\\ensuremath{\\varepsilon}/2}$.", b),
     "Lemma 6.1 handles (1); Proposition 2 handles (2); (3) is $\\ll x^{1-\\varepsilon/2}$."),
    ("PSP76", "Bound case (4)", "bound_estimate",
     span("Fixing $s$, the number of", "x}{\\log x}.\n\\]", b),
     "Case (4) contributes $\\ll\\varepsilon(\\log(2/\\varepsilon))^{k-1}x/\\log x$."),
    ("PSP77", "Asymptotic for each N_k", "bound_estimate",
     span("We conclude that\n\n\\[", "for each fixed $k$.", b),
     "Combining and letting $\\varepsilon\\to0$ gives (6.4) for each fixed $k$."),
    ("PSP78", "Many prime factors", "apply_lemma",
     span("On the other hand, if $n$ has more than $K$", "e^{-K/3} \\frac{x}{\\log x} \\).\n\\]", b),
     "By Proposition 2, $n$ with more than $K$ prime factors are $O(e^{-K/3}x/\\log x)$."),
    ("PSP79", "Let K tend to infinity", "conclude",
     span("Again using that $h(u) \\leqslant 2$", "follows.", pos("Again using that $h(u)", b)),
     "$|\\mathcal N_k|\\le 2^k/(k!)^2\\cdot x/\\log x$ is summable; let $K\\to\\infty$."),
])
edge("PSP70", "PSP75", conf=0.8); edge("PSP70", "PSP76", conf=0.8); edge("PSP75", "PSP77", conf=0.8)
edge("PSP76", "PSP77", conf=0.8); edge("PSP69", "PSP79", conf=0.75); edge("PSP77", "PSP79", conf=0.8)
edge("PSP78", "PSP79", conf=0.8)

# =====================================================================
# 7 Numerical estimates of the density
# =====================================================================
node(id="PP14", type="proof", name="Justification of c_l <= rho(l+1)",
     statement=span("It is convenient here to go back to the variables $Y_i$", "for all $i$."),
     confidence=0.7, proof_strategy=["direct"],
     statement_short="A factor of the product vanishes unless $Y_i\\le1/(\\ell+1)$, so $c_\\ell\\le P(\\max Y_i\\le1/(\\ell+1))=\\rho(\\ell+1)$.",
     tags=["upper_bound"])
node(id="ClP6", type="claim", name="Upper bound c_l <= rho(l+1)",
     statement=span("In particular, this shows that", "where $\\rho$ is the Dickman function."),
     confidence=0.75, assumptions=["as $\\ell\\to \\infty$"],
     conclusions=["c_\\ell \\leqslant \\rho(\\ell+1) = e^{-(1+o(1))\\ell \\log \\ell}"],
     tags=["upper_bound", "dickman_function"])
node(id="DP9", type="definition", name="Weight function g(y) and c_l = E prod g(Y_j)",
     statement=span("We have\n\\begin{equation}\\label{clprod}", "\\end{cases}\n\\end{equation}"),
     confidence=0.75, definiendum="$g$",
     statement_short="$c_\\ell=\\mathbb E\\prod_j g(Y_j)$ where $g(y)$ is the binomial tail $1-2^{1-\\lfloor1/y\\rfloor}\\sum_{h<\\ell}\\binom{\\lfloor1/y\\rfloor-1}{h}$ for $y\\le1/(\\ell+1)$, else 0.",
     tags=["probability", "binomial_distribution"])
node(id="TP11", type="theorem", name="Handa's Laplace transform formula for Poisson-Dirichlet functionals",
     statement=fact("F69"), confidence=0.9, origin="external", origin_citation="Handa 2009, Theorem 3.2",
     assumptions=["(\\Re s>0)"],
     conclusions=["F(s) := \\int_0^\\infty e^{-st} \\Big(\\mathbb{E} \\prod_{j=1}^\\infty g(t Y_j) \\Big)\\, dt = \\frac{1}{s} \\exp \\Bigg( \\int_0^\\infty \\frac{g(z)-1}{z} e^{-sz}\\, dz  \\Bigg)"],
     statement_short="The Laplace transform of $t\\mapsto\\mathbb E\\prod g(tY_j)$ is $s^{-1}\\exp\\int_0^\\infty (g(z)-1)z^{-1}e^{-sz}dz$.",
     tags=["laplace_transform", "poisson_dirichlet"])
node(id="ClP7", type="claim", name="Handa's formula extends to Re s > 0",
     statement=span("Theorem 3.2 of \\cite{Handa} is only stated for real $s>0$", "in the full half-plane $\\Re s>0$."),
     confidence=0.75, rigor="semi_formal",
     assumptions=[], conclusions=["the proof gives the result in the full half-plane $\\Re s>0$"],
     tags=["laplace_transform", "analytic_continuation"])
node(id="RP3", type="remark", name="The left side of (7.3) is entire",
     statement=span("The left side of \\eqref{laplace-F} is an entire function", "only well defined for $\\Re s>0$."),
     confidence=0.7,
     statement_short="Since $\\mathbb E\\prod g(tY_j)\\le\\rho(t(\\ell+1))$ decays superexponentially, the transform is entire, unlike the right side.",
     tags=["laplace_transform", "entire_function"])
node(id="DP8", type="definition", name="Exponential integral E_1",
     statement=span("We massage the right side using the standard function", "\\end{equation}", pos("We massage the right side")),
     confidence=0.85, origin="external", origin_citation=EXT_STD, definiendum="$E_1(z)$",
     tags=["special_functions", "foundational"])
node(id="PP13", type="proof", name="Derivation of Proposition 4",
     statement=span("Since \n$g(z)=0$ for $z>\\frac{1}{\\ell+1}$", "we conclude the following:"),
     confidence=0.8, proves="PrP4", proof_strategy=["algebraic_manipulation"],
     statement_short="Split the exponent at $1/(\\ell+1)$, use the jumps $dg(1/k)=-2^{1-k}\\binom{k-2}{\\ell-1}$ (Pascal) and Stieltjes integration by parts, then invert (7.3).",
     tags=["laplace_transform", "integration_by_parts"])
b = pos("Since \n$g(z)=0$ for $z>\\frac{1}{\\ell+1}$")
steps("PP13", [
    ("PSP80", "Split the exponent", "algebraic_manipulation",
     span("Since \n$g(z)=0$", "- E_1\\pfrac{s}{\\ell+1}.\n\\]", b), "Split the integral at $1/(\\ell+1)$, the tail giving $-E_1(s/(\\ell+1))$."),
    ("PSP81", "Jumps of g by Pascal's rule", "invoke_identity",
     span("We next use the fact that $g(z)$ is a", "= -2^{1-k} \\binom{k-2}{\\ell-1}. \n}", b),
     "$g$ is a step function with $dg(1/k)=-2^{1-k}\\binom{k-2}{\\ell-1}$."),
    ("PSP82", "Stieltjes integration by parts", "algebraic_manipulation",
     span("Thus, applying (Stieltjes) integration by parts", "E_1(sz)(g(z)-1)=0$.", b),
     "Integrate by parts to write the exponent as $-\\sum_k 2^{1-k}\\binom{k-2}{\\ell-1}E_1(s/k)$."),
    ("PSP83", "Insert and invert", "conclude",
     span("Inserting this into \\eqref{laplace-F} and inverting", "we conclude the following:", b),
     "Insert into (7.3) and invert the Laplace transform."),
])
edge("PSP80", "PSP82", conf=0.8); edge("PSP81", "PSP82", conf=0.85); edge("PSP82", "PSP83", conf=0.85)
node(id="PrP4", type="proposition", name="Contour integral formula for c_l", statement=fact("F71"), confidence=1.0,
     assumptions=["For  any $\\sigma>0$"],
     conclusions=["c_\\ell = \\frac{1}{2\\pi i} \\int_{\\sigma-i\\infty}^{\\sigma+i\\infty} \\frac{e^{s}}{s} \\exp\\Big\\{ - \\sum_{k\\geqslant \\ell+1} 2^{1-k} \\binom{k-2}{\\ell-1} E_1\\pfrac{s}{k}  \\Big\\} \\, ds."],
     statement_short="$c_\\ell$ is the inverse Laplace transform at 1 of $s^{-1}\\exp\\{-\\sum_{k>\\ell}2^{1-k}\\binom{k-2}{\\ell-1}E_1(s/k)\\}$.",
     tags=["laplace_transform", "contour_integral"])
node(id="ClP8", type="claim", name="Numerical values of c_l by Laplace inversion (Table 3)",
     statement=span("Computing $c_\\ell$ was accomplished with the Python scripts", "more accurate for larger $\\ell$."),
     confidence=0.7, rigor="numerical",
     assumptions=[], conclusions=["The values for $\\ell=1$ are unstable in the 8th decimal place, while the calculations appear more accurate for larger $\\ell$."],
     statement_short="Numerical inversion of Proposition 4 in mpmath at 50/100/200 digits gives $c_1,\\ldots,c_6$ (Table 3); $c_1$ is stable to 7 decimals.",
     tags=["numerics", "laplace_transform"])
node(id="ClP9", type="claim", name="Monte Carlo confirmation of c_l",
     statement=span("As a 2nd check, we estimated $c_\\ell$ an entirely different way", "the calculations in Table \\ref{table:c_ell}."),
     confidence=0.7, rigor="numerical",
     assumptions=[], conclusions=["these do appear to confirm at least the first 4 digits of the calculations in Table \\ref{table:c_ell}"],
     statement_short="Monte Carlo over $10^{10}$ samples of $(U_1,\\ldots,U_{50})$ confirms the first 4 digits of $c_1,c_2,c_3$.",
     tags=["numerics", "monte_carlo"])

# =====================================================================
# 8 Proof of Theorem 2 (whole-section prose proof)
# =====================================================================
node(id="PP15", type="proof", name="Proof of Theorem 2",
     statement=span("We use Proposition \\ref{clJ} and invert using the saddle-point method", "the proof of Theorem \\ref{clasym}."),
     confidence=0.9, proves="TP2", proof_strategy=["direct"],
     statement_short="Saddle-point inversion of Proposition 4, comparing it with the Laplace transform of $\\rho$. With $u=2\\ell+1-\\xi(2\\ell)$ the correction $J(w,u)$ is small near the saddle (Proposition 5), giving $c_\\ell=\\rho(u)(1+o(1))$ and then $\\rho(u)\\sim\\rho(u^*)$.",
     tags=["saddle_point", "laplace_transform", "dickman_function"])
node(id="LP10", type="lemma", name="Tenenbaum's bounds for the Laplace transform of rho on vertical lines",
     statement=fact("F78"), confidence=1.0, origin="external", origin_citation="Tenenbaum 2015, Lemma III.5.12",
     assumptions=["Let $u\\geqslant 2$ and $\\xi=\\xi(u)$.", "For $w=-\\xi+i\\tau$"],
     conclusions=["\\hat{\\rho}(w) = e^{\\gamma-\\mathrm{Ein}(w)}"],
     statement_short="On $\\Re w=-\\xi(u)$, $\\hat\\rho(w)$ has Gaussian decay for $|\\tau|\\le\\pi$, is exponentially smaller beyond, and is $\\approx1/w$ for large $|\\tau|$.",
     tags=["dickman_function", "laplace_transform"])
node(id="LP11", type="lemma", name="Binomial tail bound", statement=fact("F79"), confidence=0.9,
     origin="external", origin_citation="standard (Hoeffding's inequality)",
     assumptions=[], conclusions=["2^{1-k} \\binom{k-2}{\\ell-1} \\ll \\exp \\left\\{ - \\frac{(k-2\\ell)^2}{2k} \\right\\}."],
     tags=["binomial_distribution", "concentration"])
node(id="LP12", type="lemma", name="Moments of the random variable A_l", statement=fact("F80"), confidence=1.0,
     assumptions=["Let $A_\\ell$ be the random variable with", "for $\\ell\\geqslant 4$"],
     conclusions=["$\\mathbb{E} A_\\ell = 2\\ell+1$;", "$\\mathbb{E} |A_\\ell-2\\ell|^{B} \\ll_B \\ell^{B/2}$ for all $B\\geqslant 0$;",
                  "$\\displaystyle \\mathbb{E} A_\\ell^{-1} = \\frac{1}{2\\ell} + O\\pfrac{1}{\\ell^3}$;",
                  "$\\displaystyle \\mathbb{E} A_\\ell^{-2} = \\frac{1}{4\\ell^2} + \\frac{1}{8\\ell^3} + O\\pfrac{1}{\\ell^4}$.",
                  "$\\displaystyle \\mathbb{E} A_l e^{z/A_\\ell} \\ll \\ell e^{z/(2\\ell)}$ uniformly for $0\\leqslant z\\leqslant \\ell^{4/3}$."],
     statement_short="For $P(A_\\ell=k)=2^{1-k}\\binom{k-2}{\\ell-1}$: mean $2\\ell+1$, central moments $\\ll\\ell^{B/2}$, $\\mathbb E A^{-1},\\mathbb E A^{-2}$ asymptotics and an exponential-moment bound.",
     tags=["moments", "negative_binomial"])
node(id="RP4", type="remark", name="A_l is a probability distribution",
     statement=span("The random variables are well-defined since", "= 1$."), confidence=0.85,
     tags=["probability"])
node(id="PP16", type="proof", name="Proof of Lemma 8.3", statement=fact("F81"), confidence=1.0, proves="LP12",
     proof_strategy=["algebraic_manipulation", "direct"],
     statement_short="Shift-of-index identities for $a_{k,\\ell}$ give (a), (c), (d); the binomial tail bound (Lemma 8.2) gives (b) and (e).",
     tags=["moments"])
b = F["F81"]["start"]
steps("PP16", [
    ("PSP84", "Part (a)", "algebraic_manipulation", span("Identity (a) follows from", "= 2\\ell+1.\n\\]", b),
     "$(k-1)a_{k,\\ell}=2\\ell a_{k,\\ell+1}$ gives the mean."),
    ("PSP85", "Part (b)", "apply_lemma", span("The estimate (b) follows from Lemma \\ref{bintail}", "\\ll \\ell^{B/2}.\n\\]", b),
     "Lemma 8.2 gives the central moments."),
    ("PSP86", "Part (c)", "algebraic_manipulation", span("We prove (c) and (d) in a manner similar", "= \\frac{1}{2\\ell} + O\\pfrac{1}{\\ell^3}.\n}", b),
     "Expand $1/k$ in falling factorials of $k-2$ and shift $\\ell$."),
    ("PSP87", "Part (d)", "algebraic_manipulation", span("Similarly,\n\\dalign{\n\\mathbb{E} A_\\ell^{-2}", "O\\pfrac{1}{\\ell^4}.\n}", b),
     "Same method for $\\mathbb E A_\\ell^{-2}$."),
    ("PSP88", "Part (e)", "bound_estimate", span("Finally we prove part (e) using Lemma \\ref{bintail}.", "as required.", b),
     "Split $k$ into ranges around $2\\ell$ and use Lemma 8.2."),
])
node(id="PrP5", type="proposition", name="Estimates for J(w,u) on the line Re w = -xi", statement=fact("F82"), confidence=1.0,
     assumptions=["Suppose that  $u = 2\\ell + O(\\log \\ell)$ and $\\xi=\\xi(u)$.", "on the vertical line $\\Re w = -\\xi$",
                  "if $|w| \\leqslant \\ell^{1/4}$"],
     conclusions=["J(w,u) \\ll \\frac{e^{\\xi}}{|w|} \\ll \\frac{\\ell \\log \\ell}{|w|}.",
                  "J(w,u) = e^{-w} \\left[ \\frac{u-w-1}{2\\ell} - 1 + O(|w|^2 \\ell^{-3/2}) \\right]."],
     parts=[{"assumptions": ["on the vertical line $\\Re w = -\\xi$"],
             "conclusions": ["J(w,u) \\ll \\frac{e^{\\xi}}{|w|} \\ll \\frac{\\ell \\log \\ell}{|w|}."]},
            {"adds_to": 0, "assumptions": ["if $|w| \\leqslant \\ell^{1/4}$"],
             "conclusions": ["J(w,u) = e^{-w} \\left[ \\frac{u-w-1}{2\\ell} - 1 + O(|w|^2 \\ell^{-3/2}) \\right]."]}],
     statement_short="For $u=2\\ell+O(\\log\\ell)$, $J(w,u)\\ll\\ell\\log\\ell/|w|$ on $\\Re w=-\\xi$, and $J=e^{-w}[(u-w-1)/(2\\ell)-1+O(|w|^2\\ell^{-3/2})]$ for $|w|\\le\\ell^{1/4}$.",
     tags=["asymptotics", "exponential_integral"])
node(id="PP17", type="proof", name="Proof of Proposition 5", statement=fact("F85"), confidence=1.0,
     proof_strategy=["direct"],
     statement_short="Integrate by parts to bound $E_1(w)-E_1(wu/k)$, average over $A_\\ell$ with Lemma 8.3 for the crude bound. For small $|w|$, Taylor-expand in $u/k-1$ near $k=2\\ell$ and use the moments of $A_\\ell$.",
     tags=["taylor_expansion", "moments"])
b = F["F85"]["start"]
steps("PP17", [
    ("PSP89", "Integration by parts", "algebraic_manipulation", span("Using integration by parts", "\\end{equation}", b),
     "Bound $E_1(w)-E_1(wu/k)$ by integration by parts (8.9)."),
    ("PSP90", "Crude bound (8.7)", "apply_lemma", span("Apply \\eqref{Jwdef}, followed by", "follows from the bounds on $u$.", b),
     "Average (8.9) over $A_\\ell$ with Lemma 8.3 (a),(e)."),
    ("PSP91", "Discard k far from 2l", "bound_estimate", span("Now suppose that $|w| \\leqslant \\ell^{1/4}$.", "\\end{equation}", b),
     "Terms with $|k-2\\ell|>100(\\ell\\log\\ell)^{1/2}$ contribute $\\ll\\ell^{-100}$ (8.10)."),
    ("PSP92", "Taylor expansion near k = 2l", "algebraic_manipulation",
     span("When $|k-2\\ell| < 100(\\ell \\log \\ell)^{1/2}$", "\\right].\n}", b),
     "Expand $E_1(w)-E_1(wu/k)$ to second order in $1-u/k$."),
    ("PSP93", "Control of the remainder", "apply_lemma", span("By Lemma \\ref{Al_moments} (b),", "\\ll |w|^2 \\ell^{-3/2}$.", b),
     "Lemma 8.3(b) bounds the cubic remainder by $|w|^2\\ell^{-3/2}$."),
    ("PSP94", "Average with moments and conclude", "conclude",
     span("Reintroducing the summands", "This completes the proof of \\eqref{Jwasym}.", b),
     "Lemma 8.3 (c),(d) give the asymptotic (8.8)."),
])
edge("PSP89", "PSP90", conf=0.85); edge("PSP89", "PSP91", conf=0.8); edge("PSP91", "PSP94", conf=0.8)
edge("PSP92", "PSP93", conf=0.8); edge("PSP93", "PSP94", conf=0.8); edge("PSP92", "PSP94", conf=0.8)

b = pos("We use Proposition \\ref{clJ} and invert using the saddle-point method")
steps("PP15", [
    ("PSP95", "Strategy: saddle point", "setup", span("We use Proposition \\ref{clJ} and invert", "z= \\frac{1}{2\\ell}$.", b),
     "Invert Proposition 4 by the saddle-point method; $g$ drops from 1 to 0 near $z=1/(2\\ell)$."),
    ("PSP96", "Define Ein", "introduce_variable", span("Recall the definition \\eqref{E1} of $E_1(z)$", "respresentations in \\eqref{ein}.", b),
     "Define the entire function $\\mathrm{Ein}(s)=\\gamma+\\log s+E_1(s)$ (8.1)."),
    ("PSP97", "Laplace transform of rho", "invoke_identity", span("By  \\cite[Theorem 5.10, \\S III.5]{Tenbook}", "\\end{equation}", b),
     "$\\hat\\rho(s)=e^{\\gamma-\\mathrm{Ein}(s)}$ (8.2)."),
    ("PSP98", "Define J(w,u)", "introduce_variable", span("To bound the integral in Proposition \\ref{clJ}", "\\end{equation}", b),
     "Define the correction $J(w,u)$ (8.3)."),
    ("PSP99", "Rewrite c_l with J", "substitute", span("In this notation, plus \\eqref{ein}", "small when $s\\approx \\sigma$.", b),
     "Proposition 4 becomes (8.4), an inversion integral of $e^{\\gamma-\\mathrm{Ein}(w)+J(w,u)}$."),
    ("PSP100", "Saddle point xi(u)", "introduce_variable", span("Comparing \\eqref{clJ2} with \\eqref{rhohat}", "{\\log^2 u}.\n\\end{equation}", b),
     "Take $\\sigma=-\\xi(u)$ with $e^\\xi=1+u\\xi$; recall the asymptotic (8.6) of $\\xi$."),
    ("PSP101", "Lemma 8.1", "setup", span("We record estimates for $\\hat{\\rho}(s)$", "& \\text{ if } |\\tau| > 1+ u\\xi.\n\\end{cases}\n\\]\n\\end{lem}", b),
     "Record Tenenbaum's bounds for $\\hat\\rho$ (Lemma 8.1)."),
    ("PSP102", "Lemmas 8.2 and 8.3", "setup", span("We also use a standard bound for the binomial distribution", "as required.\n\\end{proof}\n\\end{lem}", b),
     "Binomial tail bound and moments of $A_\\ell$ (Lemmas 8.2, 8.3)."),
    ("PSP103", "Proposition 5", "setup", span("We use the previous two lemmas to estimate $J(w,u)$", "This completes the proof of \\eqref{Jwasym}.\n\\end{proof}", b),
     "Estimates for $J(w,u)$ (Proposition 5)."),
    ("PSP104", "Choice of u", "introduce_variable", span("We now complete the proof of Theorem 2.", "\\end{equation}", b),
     "Set $u=2\\ell+1-\\xi(2\\ell)$ (8.11)."),
    ("PSP105", "u is near 2l + 1 - xi(u)", "bound_estimate", span("Since\n\\[\n\\xi'(u)", "+ O\\pfrac{\\log \\ell}{\\ell}.\n\\]", b),
     "Since $\\xi'\\ll1/u$, $u=2\\ell+1-\\xi(u)+O(\\log\\ell/\\ell)$."),
    ("PSP106", "J is small near the saddle", "substitute", span("Plugging this into \\eqref{Jwasym}", "\\end{equation}", b),
     "With this $u$, $J(-\\xi+i\\tau,u)\\ll|\\tau|\\log\\ell+\\ldots$ for $|\\tau|<\\ell^{1/4}$ (8.12)."),
    ("PSP107", "Split the contour", "setup", span("We now insert the estimates \\eqref{smalltau}", "Write $w=-\\xi + i\\tau$, $\\xi=\\xi(u)$.", b),
     "Split the line at $\\tau_1=100\\sqrt{\\log u/u}$, $\\tau_2=\\pi$, $\\tau_3=1+u\\xi$."),
    ("PSP108", "Large |tau| is negligible", "bound_estimate", span("Our fist task is to show", "\\gg \\xi^{-1} e^{\\xi} \\gg \\ell$.", b),
     "Lemma 8.1 with (8.7), (8.12) shows $|\\tau|>\\tau_1$ contributes $\\ll e^{-u\\xi-\\mathrm{Ein}(-\\xi)}\\ell^{-500}$."),
    ("PSP109", "Central range gives rho(u)", "bound_estimate", span("Finally, we consider $|\\tau| \\leqslant \\tau_1$.", "e^{-u\\xi-\\mathrm{Ein}(-\\xi)}\\).\n\\]", b),
     "Near the saddle $J$ is negligible and the integral is $\\rho(u)$ up to $O(\\log^2\\ell/\\ell)$ relative error."),
    ("PSP110", "Saddle-point asymptotic of rho", "apply_lemma", span("By Theorem 5.13 of \\cite[Ch. III]{Tenbook}", "{\\ell^{1/2}} \\).\n\\end{equation}", b),
     "Tenenbaum's asymptotic for $\\rho(u)$ gives $c_\\ell=\\rho(u)(1+O(\\log^2\\ell/\\ell^{1/2}))$ (8.14)."),
    ("PSP111", "Replace u by u*", "conclude", span("Finally, we estimate the error made by replacing $u$", "the proof of Theorem \\ref{clasym}.", b),
     "$|u-u^*|\\ll(\\log\\log\\ell)^2/\\log^2\\ell$ gives $\\rho(u)\\sim\\rho(u^*)$."),
])
edge("PSP96", "PSP99", conf=0.8); edge("PSP98", "PSP99", conf=0.85); edge("PSP104", "PSP105", conf=0.85)
edge("PSP105", "PSP106", conf=0.85); edge("PSP106", "PSP108", conf=0.8); edge("PSP107", "PSP108", conf=0.8)
edge("PSP107", "PSP109", conf=0.8); edge("PSP108", "PSP109", conf=0.75); edge("PSP109", "PSP110", conf=0.8)
edge("PSP110", "PSP111", conf=0.85); edge("PSP99", "PSP109", conf=0.75)

# =====================================================================
# 9 Numerical computation of c ; Appendix
# =====================================================================
node(id="PP18", type="proof", name="Numerical computation of c",
     statement=span("The terms with $k=1$ and $k=2$ in \\eqref{cdef}", "this gives $c=f(1)=1.526453\\ldots$."),
     confidence=0.85, proves="ClP5", proof_strategy=["other"],
     statement_short="Evaluate the $k=1,2$ terms exactly; express the rest $f(t)$ through the Laplace transform $e^J-1-J^2/2$ with $J=\\sum_m 2^{1-m}E_1(s/m)$ and invert numerically.",
     tags=["numerics", "laplace_transform"])
b = pos("The terms with $k=1$ and $k=2$ in \\eqref{cdef}")
steps("PP18", [
    ("PSP112", "Terms k = 1, 2", "bound_estimate", span("The terms with $k=1$ and $k=2$", "= 0.507833922868438392189041\\ldots$.", b),
     "The $k=1,2$ terms are $1$ and $\\sum_m2^{1-m}\\log(m/(m-1))$."),
    ("PSP113", "Remainder f(t)", "introduce_variable", span("Define\n\\[\nf(t)", "1.507833922868438392189041\\ldots$.", b),
     "Let $f(t)$ be the $k\\ge3$ part of the series at total $t$."),
    ("PSP114", "Extend h", "introduce_variable", span("Extend the definition of $h$ to $(0,\\infty)$", "$C^\\infty$ near $t=1$.", b),
     "Extend $h(u)=1/u$ for $u\\ge1$, smooth near $t=1$."),
    ("PSP115", "Laplace transform", "algebraic_manipulation", span("As in previous sections, define the Laplace transform", "\\sum_{m=2}^\\infty 2^{1-m} E_1(s/m).\n}", b),
     "$F(s)=e^J-1-J^2/2$ with $J=\\sum_{m\\ge2}2^{1-m}E_1(s/m)$."),
    ("PSP116", "Numerical inversion", "conclude", span("Again, we use the Python package", "1.526453\\ldots$.", b),
     "Invert $F$ numerically with mpmath."),
])
edge("PSP113", "PSP115", conf=0.8); edge("PSP114", "PSP115", conf=0.75); edge("PSP115", "PSP116", conf=0.85)
edge("PSP112", "PSP116", conf=0.75)

node(id="PP19", type="proof", name="Proof of Lemma 5.1 (Appendix)",
     statement=span("Recall that for random $\\mathbf{q}=\\mathbf{q}(n)", "the desired result \\eqref{uniform} follows."),
     confidence=0.9, proves="LP6", proof_strategy=["direct"],
     statement_short="Reduce to boxes $a_i\\le X_i\\le b_i$, discard non-prime $q_i$, write the probability as nested sums over primes, and evaluate each by Mertens' estimate.",
     tags=["mertens_theorem", "anatomy_of_integers"])
b = pos("Recall that for random $\\mathbf{q}=\\mathbf{q}(n)")
steps("PP19", [
    ("PSP117", "Recall X_i(n)", "setup", span("Recall that for random", "\\end{equation}", b), "Recall $X_i(n)$ (A.1)."),
    ("PSP118", "Reduce to boxes", "setup", span("It suffices to show that", "and the $a_i,b_i$.", b),
     "It suffices to prove the box probabilities converge to $\\prod(b_i-a_i)$ (A.2)."),
    ("PSP119", "All q_i are prime", "bound_estimate", span("From \\eqref{qiX}, if $X_{i}\\leqslant b_i$", "are all prime.", b),
     "In a box all $q_i>n^c$; non-prime $q_i$ occur for $O(x^{1-c/2})$ values of $n$."),
    ("PSP120", "Nested prime sums", "algebraic_manipulation", span("In this case, $\\log q_=\\Lambda(q_i)$", "interchanged in the logarithms.", b),
     "Write the box probability as nested sums over $q_1,\\ldots,q_k$ and sandwich it."),
    ("PSP121", "Mertens' estimate", "conclude", span("For each fixed $q_1,\\ldots,q_{i-1}$", "\\eqref{uniform} follows.", b),
     "Each inner sum is $b_i-a_i+O(1/\\log x)$ by Mertens."),
])
edge("PSP118", "PSP121", conf=0.8); edge("PSP119", "PSP120", conf=0.8); edge("PSP120", "PSP121", conf=0.85)

# =====================================================================
# Equation nodes (every numbered equation fact not retyped)
# =====================================================================
EQ = {}
retyped = {"F69": "TP11"}
ext_eq = {"F4": EXT_STD, "F5": EXT_STD, "F70": EXT_STD, "F72": "Tenenbaum 2015, Theorem III.5.9",
          "F77": EXT_STD, "F73": "Tenenbaum 2015, Theorem III.5.10", "F90": "Tenenbaum 2015, Theorem III.5.13"}
eq_names = {
    "F2": "Variables g_j", "F4": "Dickman delay-differential equation", "F5": "Dickman decay rate",
    "F7": "Definition of c and h", "F8": "Stick-breaking variables Y_j", "F17": "Phase f(u)", "F18": "Coefficient conditions on beta_r",
    "F19": "Definition of j", "F21": "Range of j", "F22": "Weyl bound for f", "F25": "Vaughan decomposition",
    "F27": "Bound for S_2", "F28": "Bound for S_3", "F29": "Expanded square", "F31": "Bound for S_4",
    "F35": "Count with all q_j^l dividing", "F95": "Count with no q_j dividing", "F37": "Bounds on M_j", "F38": "Size of Q_Sigma",
    "F39": "Selberg sandwich", "F40": "Fourier lower bound", "F41": "Main term plus E", "F42": "Lower bound for P",
    "F43": "Choice of delta and epsilon", "F44": "q_i in terms of X_i", "F50": "Law of large numbers for the product",
    "F51": "Goal of Section 5", "F52": "Reduction to B_n", "F53": "Sum over typical tuples", "F54": "Weights in dyadic boxes",
    "F55": "Dyadic sum", "F56": "Expectation of prod F(s_j)", "F57": "s_j via q_j", "F60": "N_{k,eps} via Proposition 3",
    "F62": "Sum over M", "F63": "Smoothed integral", "F66": "Asymptotic for N_k", "F67": "Upper bound c_l <= rho(l+1)",
    "F68": "c_l as E prod g(Y_j)", "F70": "Exponential integral E_1", "F72": "Entire function Ein", "F73": "Laplace transform of rho",
    "F74": "Definition of J(w,u)", "F75": "c_l via J", "F76": "Saddle point sigma = -xi(u)", "F77": "Asymptotic of xi(u)",
    "F83": "Crude bound for J", "F84": "Asymptotic for J", "F86": "Difference of E_1 values", "F87": "Far-k contribution",
    "F88": "Choice of u", "F89": "J near the saddle", "F90": "Saddle-point asymptotic of rho", "F91": "c_l ~ rho(u)",
    "F92": "Definition of X_i(n)", "F93": "Uniform box limit", "F94": "Lower bound n/(q_1...q_{i-1})",
}
k = 0
for f in facts["facts"]:
    if f["type"] != "equation" or f["id"] in retyped:
        continue
    fid = f["id"]
    if fid == "F73":
        nid, typ = "TP12", "theorem"
    elif fid == "F90":
        nid, typ = "TP13", "theorem"
    else:
        k += 1
        nid, typ = f"EP{k}", "equation"
    kw = dict(id=nid, type=typ, name=eq_names.get(fid, "Equation " + str(f.get("number"))),
              statement=fact(fid), confidence=1.0 if typ == "equation" else 0.9, section=sec_of_fact(fid))
    if fid in ext_eq:
        kw.update(origin="external", origin_citation=ext_eq[fid])
    if typ == "theorem":
        kw["assumptions"] = []
        kw["conclusions"] = [fact(fid)]
        kw["tags"] = ["dickman_function", "laplace_transform"] if fid == "F73" else ["dickman_function", "asymptotics"]
    node(**kw)
    EQ[f.get("number")] = nid
TP11 = "TP11"

# =====================================================================
# Edges (no-\ref dependencies; \ref edges are added by finalize)
# =====================================================================
E = EQ
# proves edges of prose proofs / sketches
edge("PP8", "TP1", "proves", 0.9, "named")            # "Proof of Theorem 1" section
edge("PP15", "TP2", "proves", 0.9, "named")           # "Proof of Theorem 2" section
edge("PP19", "LP6", "proves", 0.9, "named")           # "Proof of Lemma 5.1" appendix
edge("PP13", "PrP4", "proves", 0.8, "inferred")       # "we conclude the following:"
edge("PP14", "ClP6", "proves", 0.7, "inferred")
edge("PP18", "ClP5", "proves", 0.85, "named")         # "(See section 9)"
edge("PP16", "LP12", "proves", 1.0, "inferred")       # proof env inside the lemma env
edge("PP6", "LP5", "proves", 1.0, "inferred")
edge("PP20", "TP2", "proves", 0.7, "inferred", alternative=True)
edge("PP21", "TP1", "proves", 0.7, "named", alternative=True)
edge("PP22", "TP3", "proves", 0.7, "named", alternative=True)
edge("CnjP1", "TP1", "resolves", 0.8, "inferred")      # l=1: positive density

# pass 1/3: named results and results applied
edge("TP8", "ClP4", conf=0.85, basis="named")         # "This is equivalent to"
edge("ClP4", "RP2", conf=0.75)
edge("TP8", "RP2", conf=0.75)
edge("TP8", "PP1", conf=0.9, basis="named")           # "By Kummer's criterion"
edge("TP8", "PP7", conf=0.75)                         # carry criterion in base q_j
edge("TP8", "PP3", conf=0.7)
edge("RP2", "PP21", conf=0.85, basis="named")          # "our heuristic above"
edge("TP10", "PP21", conf=0.85, basis="named")         # "Combining this"
edge("DP3", "TP10", conf=0.8, basis="term")
edge("TP9", "TP10", conf=0.6)
edge("DP3", "TP9", conf=0.85, basis="term")
edge("LP1", "PP2", conf=0.85, basis="named")           # "by Lemma \ref{smallprfact}" (meant Lemma 2.1)
edge("LP1", "PP3", conf=0.8, basis="named")            # "as in the l=1 case of Lemma \ref{smallprfact}"
edge("TP10", "LP6", conf=0.85, basis="named")          # "essentially Theorem 1 of [DG]"
edge("TP3", "ClP5", conf=0.85, basis="term")           # c
edge("TP3", "RP1", conf=0.8, basis="term")
edge("TP7", "TP3", conf=0.7, basis="named", mention=True)   # "We sharpen these results"
edge("ClP3", "TP3", conf=0.7, basis="named", mention=True)
edge("CnjP1", "TP6", conf=0.65, basis="inferred", mention=True)
edge("TP11", "ClP7", conf=0.9, basis="named")
edge("ClP7", "PP13", conf=0.7)
edge("PrP4", "ClP8", conf=0.8)                         # numerically inverting the Laplace transform
edge("ClP8", "ClP9", conf=0.7, mention=True)           # Monte Carlo confirms Table 3
edge("TP1", "ClP9", conf=0.85, basis="term")
edge("ClP6", "RP3", conf=0.6)
edge("PP8", "PP11", conf=0.6, basis="named")           # "due to the arguments used in the previous section"
edge("LP11", "LP12", conf=0.6, mention=True)           # remark-free statement; proof uses it via \ref
edge("TP12", "LP10", conf=0.75, basis="term")          # \hat\rho
edge("TP13", E["8.14"], conf=0.85, basis="named")      # "and thus (8.14)"

# pass 2: defined terms
edge("DP1", "TP2", conf=0.85, basis="term")
edge("DP1", "ClP2", conf=0.85, basis="term")
edge("DP1", "PP20", conf=0.8, basis="term")
edge("DP1", "ClP6", conf=0.85, basis="term")
edge("DP1", "RP3", conf=0.75, basis="term")
edge("DP1", "TP12", conf=0.8, basis="term")
edge("DP1", "LP10", conf=0.75, basis="term")
edge("DP1", "PP15", conf=0.8, basis="term")
edge("DP2", "TP7", conf=0.85, basis="term")
edge("DP2", "ClP3", conf=0.85, basis="term")
edge("DP2", "PP12", conf=0.8, basis="term")
edge("DP3", "DP9", conf=0.8, basis="term")             # Y_j
edge("DP3", "TP11", conf=0.8, basis="term")
edge("DP4", "PP7", conf=0.8, basis="term")
edge("DP5", "PrP3", conf=0.85, basis="term")
edge("DP5", "PP7", conf=0.8, basis="term")
edge("DP5", "LP7", conf=0.85, basis="term")
edge("DP5", "PP11", conf=0.8, basis="term")
edge("DP6", "LP7", conf=0.85, basis="term")
edge("DP6", "LP8", conf=0.85, basis="term")
edge("DP6", "PP9", conf=0.8, basis="term")
edge("DP6", "PP10", conf=0.8, basis="term")
edge("DP6", "PSP49", conf=0.8, basis="term")
edge("PSP44", "LP6", conf=0.8, basis="term")           # X_i(n) defined in the sampling step
edge("PSP44", "LP8", conf=0.8, basis="term")           # q(n)
edge("PSP42", "LP8", conf=0.75, basis="term")          # \overline{o}
edge("PSP47", "LP8", conf=0.75, basis="term")          # P_x
edge("PSP44", "PSP49", conf=0.75, basis="term")
edge("DP7", "LP9", conf=0.85, basis="term")
edge("DP7", "PP11", conf=0.8, basis="term")
edge("DP7", "PP12", conf=0.8, basis="term")
edge("TP1", "TP2", conf=0.85, basis="term")            # c_l
edge("TP1", "DP9", conf=0.8, basis="term")
edge("TP1", "PrP4", conf=0.8, basis="term")
edge("TP1", "PP14", conf=0.8, basis="term")
edge("TP1", "ClP6", conf=0.8, basis="term")
edge("DP9", "PP13", conf=0.85, basis="term")
edge("DP9", "TP11", conf=0.8, basis="term")
edge("DP9", "RP3", conf=0.8, basis="term")
edge("DP9", "RP4", conf=0.75, basis="term")
edge("DP9", "PP15", conf=0.75, basis="term")
edge("DP8", "PP13", conf=0.85, basis="term")
edge("DP8", "PrP4", conf=0.85, basis="term")
edge("DP8", "PP17", conf=0.8, basis="term")
edge("DP8", "PP18", conf=0.8, basis="term")
edge(E["8.1"], "LP10", conf=0.8, basis="term")         # Ein
edge(E["8.5"], "LP10", conf=0.8, basis="term")         # xi(u)
edge(E["8.5"], "PrP5", conf=0.8, basis="term")
edge(E["8.3"], "PrP5", conf=0.85, basis="term")        # J(w,u)
edge(E["8.3"], "PP17", conf=0.8, basis="term")
edge("LP12", "PrP5", conf=0.6, mention=True)           # "We use the previous two lemmas to estimate J"
edge(E["1.4"], "LP9", conf=0.6, basis="term")          # h (redefined)

# ---------------------------------------------------------------------
graph = {
    "metadata": {
        "title": "Divisibility of the central binomial coefficient binom(2n,n)",
        "arxiv_id": "1909.03903", "authors": ["Kevin Ford", "Sergei Konyagin"], "year": 2019,
        "annotator": "agent-extraction", "model": "claude-opus-5-5", "effort": "default",
        "prompt_version": "v7-86dcfbecdc4d78a5-f5c7dfe",
        "extraction_date": datetime.date.today().isoformat(),
        "rigor_nonformal_count": sum(1 for n in nodes if "rigor" in n),
        "paper_style": ["theorem_proof", "computational"],
        "extraction_notes": [
            {"category": "source_problem", "nodes": ["PP2", "PP3", "LP1", "PrP1"],
             "note": "The proofs of Propositions 1 and 2 cite 'Lemma \\ref{smallprfact}', which is Proposition 1 itself; the intended result is Lemma 2.1 (smallprpwr). The ref edge into PP2 is suppressed by finalize (self-reference); the intended LP1 edges were added by hand (basis named)."},
            {"category": "rule_conflict", "nodes": ["PP20", "PP21", "PP22"],
             "note": "The proof-sketch rule asks for rigor semi_formal on sketch proofs, while the rigor rule says never on proofs; the sketch rule was followed, so finalize warns on these three nodes."},
            {"category": "rule_conflict", "nodes": ["DP6", "PSP44", "PSP47", "PSP42"],
             "note": "Section 5 is a whole-section prose proof, so the sampling construction and the P_x / o-bar notation are proof steps (step rule 4); the explicitly labelled 'Definition.' of Y_k(x) was kept as a Level-1 definition because Lemmas 5.2-5.3 are stated with it."},
            {"category": "type_uncertain", "nodes": ["CnjP1"],
             "note": "One sentence holds both Pomerance's conjecture (positive lower density) and his proved upper density bound; nodes never split a sentence, so it is one conjecture node."},
            {"category": "type_uncertain", "nodes": ["DP9"],
             "note": "(7.2) both asserts c_l = E prod g(Y_j) and defines g; typed as a definition of g, since later nodes use g."},
            {"category": "not_extracted", "nodes": [],
             "note": "The numerical tables (counts of n with n^l | binom(2n,n), counts of B up to 10^11, Python listing, Monte Carlo values) and the roadmap paragraphs get no nodes; the numerical claims about them are ClP5, ClP8, ClP9."},
            {"category": "unexpected_construct", "nodes": ["TP11", "TP12", "TP13"],
             "note": "Three numbered equations are cited results named in the text (Handa Thm 3.2; Tenenbaum Thms III.5.10, III.5.13) and were retyped as external theorems."},
        ],
        "extraction_comment": "Possible error in the proof of Theorem 2 (PSP92/PP17): the second-order Taylor term of E_1(w)-E_1(wu/k) lacks a factor 1/2, so (8.8) and (8.12) are off; a numerical check of J(-xi,u) at the paper's u=2l+1-xi(2l) gives about -xi^2/2 (e.g. -27.9 at l=200), not o(1), which puts Theorem 2 as stated in doubt (see AGENT_NOTES.md).",
    },
    "nodes": nodes, "edges": [e for e in edges if e],
}
report = finalize(graph, read_tex(TEX))
for w in report["warnings"]:
    print("WARN", w)
for e in report["errors"]:
    print("ERR", e)
print("errors", len(report["errors"]), "warnings", len(report["warnings"]))
print({k: v for k, v in report.items() if k not in ("errors", "warnings", "ref_uses_added")})
if not report["errors"]:
    json.dump(graph, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("written", OUT)
