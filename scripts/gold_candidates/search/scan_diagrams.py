#!/usr/bin/env python3
"""Scan flattened arXiv .tex files for author-drawn dependency diagrams.

Usage: scan_diagrams.py <month_dir> <out_dir> [--procs N]
  month_dir = .../all_arxiv_papers/<year>/<month>
Output: <out_dir>/<year>_<month>/<day>.jsonl  + <day>.done  (resumable at day level)
        <out_dir>/<year>_<month>/stats.json when the whole month is finished.
"""
import os, re, sys, json, time, signal, argparse
from multiprocessing import Pool

MAX_BYTES = 12_000_000
FILE_TIMEOUT = 20  # seconds

# ---------------------------------------------------------------- vocab
MATHN = r"(?:main\s+)?(?:sections|chapters|lemmas|lemmata|theorems|propositions|statements|claims|corollaries|subsections|appendices|definitions|assertions|key\s+lemmas|parts\s+of\s+(?:the|this)\s+(?:paper|article|proof)|(?:various|different|main|individual)\s+(?:results|steps|parts))\b"
NUMREF = r"(?:~|\s)*(?:\\ref\s*\{[^}]*\}|\d+(?:\.\d+)*)"
DEP_VOCAB = [
    r"\bdependenc(?:e|y|ies)\s+(?:graph|diagram|tree|chart|structure|scheme|relations?|flow)s?\s+(?:of|between|among|for)\s+(?:the\s+|our\s+|all\s+|various\s+)?(?:results|" + MATHN[3:],
    r"\b(?:dependence|dependency|dependencies|interdependenc\w*)\s+(?:of|between|among|amongst)\s+(?:the\s+|our\s+|all\s+|various\s+|different\s+)?" + MATHN,
    r"\b(?:dependence|dependency|dependencies|interdependenc\w*)\s+(?:between|among|amongst)\s+(?:the\s+|our\s+)?results\b",
    r"\b(?:logical|mutual)\s+(?:inter)?dependenc", r"\bleitfaden", r"\blogical\s+(?:structure|flow|relations?hips?|implications?)\s+(?:of|between|among)\s+(?:the\s+|our\s+|this\s+)?(?:paper|article|proofs?|arguments?|results|" + MATHN[3:],
    r"\barrows?\s+[^.]{0,80}(?:means?|indicates?|denotes?|signif\w+|represents?|shows?)\s+[^.]{0,80}(?:used\s+(?:in|for)\s+the\s+proof|used\s+to\s+prove|needed\s+(?:in|for)\s+the\s+proof|implies|depends\s+on|relies\s+on|proof\s+of|follows\s+from|logical)",
    r"(?<!cross )(?<!cross-)\b(?:sections?|chapters?|lemmas?|theorems?|propositions?|corollar\w+)" + NUMREF + r"(?:\s*(?:,|and|or)\s*" + NUMREF + r")*\s+(?:only\s+|also\s+|heavily\s+|crucially\s+)?(?:depends?|relies|rely)\s+on",
    r"\b(?:(?:suggested|possible|recommended|logical)\s+reading\s+order|reading\s+order\s+(?:of|for)\s+(?:the\s+)?(?:sections|chapters|paper|article|thesis)|order\s+of\s+reading|ordre\s+de\s+lecture|reading\s+guide|how\s+to\s+read\s+(?:this|the)\s+(?:paper|article|thesis|book)|guide\s+to\s+the\s+(?:paper|reader))\b",
    r"\b(?:is|are)\s+used\s+in\s+the\s+proofs?\s+of\s+(?:lemma|theorem|proposition|corollary|claim)",
    r"\babh[äa]ngigkeit", r"\bd(?:é|\\'e|\\'\{e\})pendance", r"\bdipendenz", r"\bdependencias?\s+(?:entre|de)\s+(?:los|las)\s+(?:resultados|secciones|lemas|teoremas)",
    r"\blogische\s+struktur", r"\bstructure\s+logique", r"\binterd(?:é|\\'e|\\'\{e\})pendance",
]
STRUCT_VOCAB = [
    r"\bstructure\s+of\s+(?:the|our|this)\s+(?:main\s+)?(?:proofs?|paper|argument|article|arguments)\b",
    r"\b(?:scheme|outline|overview|sketch|plan|summary|architecture|skeleton|anatomy|flowchart|flow\s+chart|diagram|map|chart|strategy|roadmap|road\s*map)\s+(?:of|for)\s+(?:the|our)\s+(?:main\s+)?(?:proofs?|arguments?)\b",
    r"\bproof\s+(?:strategy|structure|outline|scheme|overview|map|roadmap|road\s+map|flow|dependenc\w*|tree|graph|architecture|skeleton)\b",
    r"\borgani[sz]ation\s+of\s+(?:the|this|our)\s+(?:paper|article|proofs?|arguments?)",
    r"\b(?:is|are)\s+used\s+to\s+prove", r"\b(?:is|are)\s+used\s+in\s+the\s+proofs?\s+of",
    r"\bsch(?:é|\\'e|\\'\{e\})ma\s+de\s+(?:la\s+)?(?:preuve|d(?:é|\\'e|\\'\{e\})monstration)",
    r"\bplan\s+de\s+(?:la\s+)?(?:preuve|d(?:é|\\'e|\\'\{e\})monstration)",
]
MID_VOCAB = [r"\bdependenc(?:e|y)\s+(?:graph|diagram|chart)s?\b", r"\b(?:Leitfaden|roadmap|road\s+map)\b", r"\bflow\s*-?\s*chart\b"]
WEAK_VOCAB = [
    r"\bdependenc(?:e|y|ies)\b", r"\binterdependen", r"\b(?:proof|main)\s+strategy",
    r"\bdepends?\s+on\b", r"\brelies\s+on\b", r"\bimplications?\s+(?:between|among)\b",
    r"\b(?:lemma|theorem|proposition|corollary)s?\s+(?:\S+\s+){0,3}(?:imply|implies|implied)\b",
    r"\b(?:outline|overview)\s+of\s+the\s+(?:paper|article)\b", r"\bused\s+in\s+the\s+proof",
]
STRONG_RE = re.compile("|".join(f"(?:{v})" for v in DEP_VOCAB), re.I)
STRUCT_RE = re.compile("|".join(f"(?:{v})" for v in STRUCT_VOCAB), re.I)
WEAK_RE = re.compile("|".join(f"(?:{v})" for v in WEAK_VOCAB), re.I)
MID_RE = re.compile("|".join(f"(?:{v})" for v in MID_VOCAB), re.I)
# false-positive vocabulary (CS dependency parsing, statistical dependence etc.)
NEG_RE = re.compile(r"dependency\s+pars|parse\s+tree|data\s+dependenc|long[- ]range\s+dependenc|temporal\s+dependenc|"
                    r"spatial\s+dependenc|dependency\s+(?:relation|label|arc)s?\s+(?:in|of)\s+(?:the\s+)?sentence|"
                    r"neural\s+network|transformer|encoder|decoder|dataset|pipeline|workflow|block\s+diagram|"
                    r"temperature|frequency\s+dependenc|angular\s+dependenc|energy\s+dependenc|dependence\s+of\s+the\s+\w+\s+on",
                    re.I)
THM_WORDS = r"(?:Theorem|Thm|Lemma|Lem|Proposition|Prop|Corollary|Cor|Claim|Conjecture|Conj|Definition|Defn|Def|Section|Sec|Chapter|Ch|Step|Remark|Hypothesis|Assumption|Thms|Lemmas|Props|Sections|Satz|Th[ée]or[èe]me|Lemme|Proposici[oó]n|Teorema|Lema)"
THMNUM_RE = re.compile(r"(?<![A-Za-z])" + THM_WORDS + r"\.?(?:~|\\,|\\ |\s)*(?:\$?[A-Z]?\d+(?:\.\d+)*[a-z]?|\\ref|\\cref|\\Cref|\\eqref|\\autoref|[A-Z]\b|\(\w+\))|§\s*\d|\\S\s*~?\s*\d|\\S\s*\\ref")
REF_CMDS = ["ref", "cref", "Cref", "eqref", "autoref", "Autoref", "pageref", "thmref", "nameref", "vref", "Vref", "cpageref", "labelcref", "hyperref", "subref"]

DRAW_ENVS = ["tikzpicture", "tikzcd", "xy", "diagram", "pspicture", "psmatrix", "dot2tex", "dot", "graphviz", "picture",
             "CD", "xymatrix", "forest", "tikzcd*", "postscript", "mermaid", "dependency"]
FIG_ENVS = ["figure", "figure*", "wrapfigure", "SCfigure", "center", "table", "table*"]

COMMENT_RE = re.compile(r"(?<!\\)%.*")


def strip_comments(t):
    return "\n".join(COMMENT_RE.sub("", ln) for ln in t.split("\n"))


def brace_arg(t, i):
    """t[i] should be '{' (after skipping spaces). Returns (content, end_index) or (None, i)."""
    n = len(t)
    while i < n and t[i] in " \t\n":
        i += 1
    if i >= n or t[i] != "{":
        return None, i
    depth = 0
    j = i
    lim = min(n, i + 20000)
    while j < lim:
        c = t[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return t[i + 1:j], j + 1
        j += 1
    return None, i


def find_ref_macros(t):
    """User macros that wrap \\ref (e.g. \\newcommand{\\lemref}[1]{Lemma~\\ref{#1}})."""
    macros = set()
    for m in re.finditer(r"\\(?:re)?newcommand\*?\s*\{?\s*\\([A-Za-z]+)\s*\}?\s*(?:\[\d\])?(?:\[[^\]]*\])?\s*\{", t):
        body, _ = brace_arg(t, m.end() - 1)
        if body and re.search(r"\\(?:" + "|".join(REF_CMDS) + r")\b", body):
            macros.add(m.group(1))
    for m in re.finditer(r"\\def\s*\\([A-Za-z]+)\s*#1\s*\{", t):
        body, _ = brace_arg(t, m.end() - 1)
        if body and re.search(r"\\(?:" + "|".join(REF_CMDS) + r")\b", body):
            macros.add(m.group(1))
    return macros


LABEL_TOKEN_RE = re.compile(r"\\begin\s*\{([A-Za-z*]+)\}|\\((?:sub)*section|chapter|paragraph|item)\*?\b|\\label\s*\{([^}]*)\}")


def label_types(t):
    """Map label -> kind of thing it labels (env name / section)."""
    out = {}
    last = None
    for m in LABEL_TOKEN_RE.finditer(t):
        if m.group(1):
            last = m.group(1).lower()
        elif m.group(2):
            last = m.group(2)
        elif m.group(3):
            out[m.group(3).strip()] = last or "?"
    return out


RESULT_ENV_RE = re.compile(r"thm|theo|lem|prop|cor|claim|conj|defi|defn|fact|hyp|assum|obs|rem|step|sats|lemme|teor|lema|result|princ|crit|cond|ax", re.I)
SEC_RE = re.compile(r"section|chapter|paragraph|appendix")
LABEL_PREFIX_RE = re.compile(r"^(?:thm|theo|lem|lm|prop|pr|cor|co|claim|cl|conj|def|df|fact|hyp|ass|step|rem|obs|sec|ssec|subsec|s|ch|chap|app|appx|part)\w*[:._\-]", re.I)


def classify_label(lbl, ltypes):
    k = ltypes.get(lbl)
    if k:
        if SEC_RE.search(k):
            return "sec"
        if RESULT_ENV_RE.search(k):
            return "res"
        if k in ("equation", "align", "eqnarray", "gather", "multline", "figure", "table", "enumerate", "item"):
            return "other"
    if LABEL_PREFIX_RE.match(lbl):
        p = lbl.lower()
        if re.match(r"(?:sec|ssec|subsec|s|ch|chap|app|appx|part)\w*[:._\-]", p):
            return "sec"
        return "res"
    return "other"


def node_texts_tikz(block):
    texts = []
    for m in re.finditer(r"\bnode\b(?:\s*(?:\[[^\]]{0,400}\]|\([^)]{0,80}\)|at\s*\([^)]{0,80}\)))*\s*\{", block):
        c, _ = brace_arg(block, m.end() - 1)
        if c is not None:
            texts.append(c)
    return texts


def cells_matrix(body):
    cells = []
    for row in re.split(r"\\\\", body):
        for c in row.split("&"):
            c2 = re.sub(r"\\(?:ar|arrow|Ar|xto|to)\b(?:\[[^\]]*\]|\{[^}]*\}|\^\{[^}]*\}|_\{[^}]*\}|[\^_]\S|\"[^\"]*\"|@[^\s{\\]*|\s)*", " ", c)
            if c2.strip():
                cells.append(c)
    return cells


def analyze_block(block, kind, ref_macro_re, ltypes):
    """Return (nodes, edges, node_texts)."""
    nodes = edges = 0
    texts = []
    if kind in ("tikz", "forest"):
        texts = node_texts_tikz(block)
        nodes = len(texts)
        # matrix of nodes
        if re.search(r"matrix\s+of\s+(?:math\s+)?nodes", block):
            for m in re.finditer(r"matrix\s+of\s+(?:math\s+)?nodes[^{]*\{", block):
                body, _ = brace_arg(block, m.end() - 1)
                if body:
                    cs = cells_matrix(body)
                    texts += cs
                    nodes += len(cs)
        edges = len(re.findall(r"->|-\s*(?:latex|stealth|>>|to|Stealth|Latex|Triangle)\b|<-|\\arrow\b|\\ar\b|edge\s*(?:\[|\()", block))
        if kind == "forest":
            nodes = max(nodes, block.count("["))
            edges = max(edges, nodes - 1)
    elif kind in ("tikzcd", "xy", "CD", "xymatrix", "diagram", "psmatrix"):
        texts = cells_matrix(block)
        nodes = len(texts)
        edges = len(re.findall(r"\\(?:ar|arrow|Ar|rTo|rto|dTo|lTo|uTo|to|longrightarrow|Rightarrow|Longrightarrow|downarrow|uparrow|ncline|ncarc|ncangle|nccurve)\b|@>|@<|@V|@A|\\[rdlu]+(?:To|Onto|Into|Line)\b", block))
    elif kind in ("pstricks",):
        texts = [c for m in re.finditer(r"\\(?:rnode|cnodeput|dotnode|ovalnode|rput|psframebox|Rnode|circlenode|fnode|Tr)\b[^{]*\{", block)
                 for c in [brace_arg(block, m.end() - 1)[0]] if c]
        nodes = len(texts)
        edges = len(re.findall(r"\\(?:nc\w+|psline|pcline|ncline|psarc|pccurve)\b", block))
    elif kind in ("dot",):
        texts = re.findall(r"label\s*=\s*\"([^\"]*)\"", block)
        nodes = len(set(re.findall(r"(\w+)\s*(?:->|--)", block)) | set(re.findall(r"(?:->|--)\s*(\w+)", block)))
        edges = len(re.findall(r"->|--", block))
    elif kind == "picture":
        texts = [c for m in re.finditer(r"\\(?:put|makebox|framebox)\s*\([^)]*\)\s*(?:\[[^\]]*\])?\s*\{", block)
                 for c in [brace_arg(block, m.end() - 1)[0]] if c]
        texts = [x for x in texts if not re.match(r"\s*\\(?:line|vector|circle)", x)]
        nodes = len(texts)
        edges = len(re.findall(r"\\vector\b", block))
    elif kind == "array":
        texts = cells_matrix(block)
        nodes = len(texts)
        edges = len(re.findall(r"\\(?:downarrow|uparrow|Downarrow|Uparrow|searrow|swarrow|nearrow|nwarrow|longrightarrow|Longrightarrow|Rightarrow|rightarrow|Longleftarrow|Leftarrow|leftarrow|implies|Longleftrightarrow|Leftrightarrow)\b|\\to\b", block))
    # refs in nodes
    ref_res = ref_sec = thm_named = 0
    for tx in texts:
        has_ref = False
        lbls = re.findall(r"\\(?:" + "|".join(REF_CMDS) + r")\*?\s*\{([^}]*)\}", tx)
        if ref_macro_re is not None:
            lbls += re.findall(ref_macro_re, tx)
        kinds = set()
        for l in lbls:
            for l1 in l.split(","):
                kinds.add(classify_label(l1.strip(), ltypes))
        if "res" in kinds:
            ref_res += 1; has_ref = True
        elif "sec" in kinds:
            ref_sec += 1; has_ref = True
        elif lbls:
            # unknown label kind; count as weak ref if a thm word is also present
            if THMNUM_RE.search(tx):
                ref_res += 1; has_ref = True
        if not has_ref and THMNUM_RE.search(tx):
            thm_named += 1
    return nodes, edges, texts, ref_res, ref_sec, thm_named


def iter_envs(t, names):
    pat = re.compile(r"\\begin\s*\{(" + "|".join(re.escape(n) for n in names) + r")\}")
    pos = 0
    while True:
        m = pat.search(t, pos)
        if not m:
            return
        name = m.group(1)
        endtok = "\\end{" + name + "}"
        e = t.find(endtok, m.end())
        if e < 0 or e - m.end() > 300000:
            pos = m.end()
            continue
        yield name, m.start(), m.end(), e, e + len(endtok)
        pos = e + len(endtok)


def iter_macro_blocks(t, macro):
    """\\xymatrix{...} or \\xy ... \\endxy  or \\diagram ... \\enddiagram"""
    if macro == "xymatrix":
        for m in re.finditer(r"\\xymatrix(?:@[^{\s]*|\s|[^{\\]{0,40})*\{", t):
            body, end = brace_arg(t, m.end() - 1)
            if body is not None:
                yield "xymatrix", m.start(), end, body
    elif macro == "xy":
        for m in re.finditer(r"\\xy\b(?!matrix)", t):
            e = t.find("\\endxy", m.end())
            if 0 < e - m.end() < 100000:
                yield "xy", m.start(), e + 6, t[m.end():e]
    elif macro == "diagram":
        for m in re.finditer(r"\\diagram\b", t):
            e = t.find("\\enddiagram", m.end())
            if 0 < e - m.end() < 100000:
                yield "diagram", m.start(), e + 11, t[m.end():e]
    elif macro == "array_arrows":
        # math arrays/matrices with vertical/diagonal arrows and theorem names -> poor-man's diagrams
        for m in re.finditer(r"\\begin\s*\{(array|matrix|tabular|smallmatrix|aligned|gathered)\}", t):
            name = m.group(1)
            e = t.find("\\end{" + name + "}", m.end())
            if 0 < e - m.end() < 20000:
                body = t[m.end():e]
                if re.search(r"\\(?:downarrow|Downarrow|searrow|swarrow|Longrightarrow|Rightarrow|implies)\b", body) and THMNUM_RE.search(body):
                    yield "array", m.start(), e, body


KIND_OF_ENV = {"tikzpicture": "tikz", "tikzcd": "tikzcd", "tikzcd*": "tikzcd", "xy": "xy", "diagram": "diagram",
               "pspicture": "pstricks", "psmatrix": "psmatrix", "dot2tex": "dot", "dot": "dot", "graphviz": "dot",
               "picture": "picture", "CD": "CD", "forest": "forest", "postscript": "image", "mermaid": "dot", "dependency": "dot"}


def get_caption(fig):
    m = re.search(r"\\caption(?:of\{[^}]*\})?\s*(?:\[[^\]]*\])?\s*\{", fig)
    if not m:
        return ""
    c, _ = brace_arg(fig, m.end() - 1)
    return c or ""


def line_window(t, s, e, nlines=15):
    a = s
    for _ in range(nlines):
        a2 = t.rfind("\n", 0, a)
        if a2 < 0:
            a = 0; break
        a = a2
    b = e
    for _ in range(nlines):
        b2 = t.find("\n", b + 1)
        if b2 < 0:
            b = len(t); break
        b = b2
    return t[max(0, a, s - 4000):s] + " " + t[e:min(b, e + 4000)]


def vocab_hits(text):
    st = [re.sub(r"\s+", " ", m.group(0).lower()) for m in STRONG_RE.finditer(text)]
    st += ["^" + re.sub(r"\s+", " ", m.group(0).lower()) for m in STRUCT_RE.finditer(text)]
    st += ["~" + re.sub(r"\s+", " ", m.group(0).lower()) for m in MID_RE.finditer(text)]
    wk = [m.group(0).lower() for m in WEAK_RE.finditer(text)]
    return st, wk


def norm_ws(s, n):
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n]


def analyze_paper(path):
    with open(path, "rb") as f:
        raw = f.read(MAX_BYTES)
    try:
        t = raw.decode("utf-8")
    except UnicodeDecodeError:
        t = raw.decode("latin-1")
    t = strip_comments(t)
    if not re.search(r"\\begin\s*\{(?:tikzpicture|tikzcd|xy|diagram|pspicture|psmatrix|dot2tex|dot|graphviz|picture|CD|forest|figure|array|matrix|tabular)|\\xymatrix|\\xy\b|\\diagram\b|\\includegraphics", t):
        return []
    ltypes = label_types(t)
    rm = find_ref_macros(t)
    ref_macro_re = re.compile(r"\\(?:" + "|".join(sorted(rm)) + r")\*?\s*\{([^}]*)\}") if rm else None

    # figure label -> contexts where it is referenced
    def fig_ref_context(fig_block):
        out = []
        for lab in re.findall(r"\\label\s*\{([^}]*)\}", fig_block)[:3]:
            for m in re.finditer(r"\\(?:ref|cref|Cref|autoref|Autoref)\s*\{[^}]*" + re.escape(lab) + r"[^}]*\}", t):
                out.append(t[max(0, m.start() - 300):m.end() + 200])
                if len(out) > 6:
                    break
        return " ".join(out)

    results = []
    seen_spans = []
    # 1) figure-like containers
    for name, s, bs, be, e in iter_envs(t, ["figure", "figure*", "wrapfigure", "SCfigure", "floatingfigure", "marginfigure"]):
        fig = t[bs:be]
        sub = []
        for dn, ss, sbs, sbe, se in iter_envs(fig, [d for d in DRAW_ENVS if d not in ("picture",)] + ["picture"]):
            sub.append((KIND_OF_ENV.get(dn, dn), fig[sbs:sbe]))
        for k, ss, se, body in list(iter_macro_blocks(fig, "xymatrix")) + list(iter_macro_blocks(fig, "xy")) + list(iter_macro_blocks(fig, "diagram")):
            sub.append((k, body))
        if not sub:
            if re.search(r"\\includegraphics|\\epsfig|\\epsfbox|\\psfig|\\epsffile|\\input\s*\{?[^}]*\.(?:tex|pstex_t|pdf_t)", fig):
                sub.append(("image", ""))
            else:
                continue
        seen_spans.append((s, e))
        results.append(("figure", s, e, fig, sub))
    # 2) standalone drawing envs not inside figures
    def inside(pos):
        return any(a <= pos < b for a, b in seen_spans)
    for dn, s, bs, be, e in iter_envs(t, ["tikzpicture", "tikzcd", "tikzcd*", "xy", "diagram", "pspicture", "psmatrix", "dot2tex", "graphviz", "forest", "picture"]):
        if inside(s):
            continue
        results.append(("standalone", s, e, t[bs:be], [(KIND_OF_ENV.get(dn, dn), t[bs:be])]))
    for mac in ("xymatrix", "xy", "diagram", "array_arrows"):
        for k, s, e, body in iter_macro_blocks(t, mac):
            if inside(s):
                continue
            results.append(("standalone", s, e, body, [(k, body)]))

    out = []
    for container, s, e, block, subs in results:
        cap = get_caption(block) if container == "figure" else ""
        ctx = line_window(t, s, e, 15)
        frc = fig_ref_context(block) if container == "figure" else ""
        cap_st, cap_wk = vocab_hits(cap)
        ctx_st, ctx_wk = vocab_hits(ctx + " " + frc)
        nodes = edges = rr = rs = tn = 0
        kinds = []
        sample_nodes = []
        for k, body in subs:
            kinds.append(k)
            if k == "image":
                continue
            n, ed, texts, a, b, c = analyze_block(body, k, ref_macro_re, ltypes)
            nodes += n; edges += ed; rr += a; rs += b; tn += c
            for tx in texts:
                if len(sample_nodes) < 12:
                    sample_nodes.append(norm_ws(tx, 80))
        kind = "image" if all(k == "image" for k in kinds) else ("+".join(sorted(set(k for k in kinds if k != "image"))))
        neg = len(NEG_RE.findall(cap + " " + ctx))
        frc_st, _ = vocab_hits(frc)
        def sp(L):
            return ([x for x in L if x[0] not in "~^"], [x for x in L if x[0] == "^"], [x for x in L if x[0] == "~"])
        cD, cS_, cM = sp(cap_st); xD, xS_, xM = sp(ctx_st); fD, fS_, fM = sp(frc_st)
        refnodes = rr + rs
        # ---- score
        score = 0.0
        score += 5.0 * min(len(cD), 2) + 4.0 * min(len(cS_), 2) + 2.5 * min(len(cM), 2) + 0.5 * min(len(cap_wk), 3)
        score += 2.5 * min(len(xD), 2) + 1.0 * min(len(xS_), 2) + 0.5 * min(len(xM), 2) + 0.25 * min(len(ctx_wk), 4)
        score += 2.5 * min(len(fD), 2) + 1.5 * min(len(fS_), 2) + 1.0 * min(len(fM), 2)
        if (xD or fD) and edges >= 2 and kind != "image":
            score += 4
        if edges >= 1:
            score += 1.5 * min(rr, 12) + 1.0 * min(rs, 12) + 0.7 * min(tn, 12)
            if refnodes + tn >= 3:
                score += 3
        else:
            score += 0.3 * min(rr + rs + tn, 10)
        cd_like = any(k in ("tikzcd", "xymatrix", "xy", "CD", "diagram", "psmatrix") for k in kinds)
        has_vocab = bool(cD or cS_ or xD or fD or fS_)
        if cd_like and not has_vocab and refnodes + tn < 3:
            score -= 5
        if kind == "image" and not (cD or cS_ or cM or fD or fS_):
            score -= 3
        score -= 1.0 * min(neg, 4)
        # ---- keep rule
        keep = bool(cD or cS_ or cM or fD or fS_)
        if xD and (refnodes + tn >= 1 or edges >= 2):
            keep = True
        if xS_ and refnodes + tn >= 2:
            keep = True
        if edges >= 1 and refnodes + tn >= 2:
            keep = True
        if kind == "image" and not (cD or cS_ or cM or fD or fS_):
            keep = False
        if not keep:
            continue
        src = block if container == "figure" else block
        out.append({
            "container": container, "kind": kind, "pos": s, "caption": norm_ws(cap, 600),
            "cap_strong": cap_st[:5], "cap_weak": cap_wk[:5], "ctx_strong": ctx_st[:5], "ctx_weak": ctx_wk[:5], "figref_strong": frc_st[:5],
            "nodes": nodes, "edges": edges, "ref_res_nodes": rr, "ref_sec_nodes": rs, "thm_named_nodes": tn,
            "neg": neg, "score": round(score, 2), "sample_nodes": sample_nodes,
            "src_snip": src[:3000], "ctx": norm_ws(ctx, 2000), "figref_ctx": norm_ws(frc, 1200),
        })
    return out


class Timeout(Exception):
    pass


def _alarm(sig, frm):
    raise Timeout()


def worker(args):
    path, pid, year, month, day = args
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(FILE_TIMEOUT)
    t0 = time.time()
    try:
        figs = analyze_paper(path)
        err = None
    except Timeout:
        figs, err = [], "timeout"
    except Exception as ex:
        figs, err = [], repr(ex)[:200]
    finally:
        signal.alarm(0)
    return pid, year, month, day, figs, err, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("month_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--procs", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", "4")))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    md = a.month_dir.rstrip("/")
    month = os.path.basename(md); year = os.path.basename(os.path.dirname(md))
    od = os.path.join(a.out_dir, f"{year}_{month}")
    os.makedirs(od, exist_ok=True)
    if os.path.exists(os.path.join(od, "stats.json")):
        print("already done", od); return
    days = sorted(d for d in os.listdir(md) if os.path.isdir(os.path.join(md, d)))
    tot = {"papers": 0, "with_tex": 0, "figs": 0, "papers_hit": 0, "errors": 0, "timeouts": 0, "secs": 0.0}
    t_start = time.time()
    with Pool(a.procs) as pool:
        for day in days:
            donef = os.path.join(od, f"{day}.done")
            if os.path.exists(donef):
                st = json.load(open(donef))
                for k in tot:
                    tot[k] += st.get(k, 0)
                continue
            dd = os.path.join(md, day)
            jobs = []
            for pid in sorted(os.listdir(dd)):
                p = os.path.join(dd, pid, pid + ".tex")
                tot_p = 1
                if not os.path.exists(p):
                    cands = [x for x in os.listdir(os.path.join(dd, pid)) if x.lower().endswith(".tex")] if os.path.isdir(os.path.join(dd, pid)) else []
                    if not cands:
                        jobs.append((None, pid, year, month, day)); continue
                    p = os.path.join(dd, pid, cands[0])
                jobs.append((p, pid, year, month, day))
            if a.limit:
                jobs = jobs[:a.limit]
            st = {"papers": len(jobs), "with_tex": 0, "figs": 0, "papers_hit": 0, "errors": 0, "timeouts": 0, "secs": 0.0}
            tmp = os.path.join(od, f"{day}.jsonl.tmp")
            with open(tmp, "w") as fo:
                for pid, y, m, d, figs, err, dt in pool.imap_unordered(worker, [j for j in jobs if j[0]], chunksize=4):
                    st["with_tex"] += 1; st["secs"] += dt
                    if err == "timeout":
                        st["timeouts"] += 1
                    elif err:
                        st["errors"] += 1
                    if figs:
                        st["papers_hit"] += 1; st["figs"] += len(figs)
                        for i, fg in enumerate(figs):
                            fg.update({"arxiv_id": re.sub(r"v\d+$", "", pid).replace("_", "/", 1) if not re.match(r"^\d{4}\.", pid) else re.sub(r"v\d+$", "", pid), "versioned_id": pid, "year": y, "month": m, "day": d, "fig_idx": i})
                            fo.write(json.dumps(fg, ensure_ascii=False) + "\n")
                    if err:
                        fo.write(json.dumps({"versioned_id": pid, "error": err}) + "\n")
            os.replace(tmp, os.path.join(od, f"{day}.jsonl"))
            json.dump(st, open(donef, "w"))
            for k in tot:
                tot[k] += st[k]
    tot["wall"] = time.time() - t_start
    json.dump(tot, open(os.path.join(od, "stats.json"), "w"))
    print(json.dumps(tot))


if __name__ == "__main__":
    main()
