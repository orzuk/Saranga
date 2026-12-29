#!/usr/bin/env python3
"""Stage 7: fetch arXiv e-prints for candidates, locate the figure, and write figure.json / graph_tikz.json / PNGs.

Usage: fetch_eprints.py <candidates.jsonl> [--min-score S] [--ids-file F] [--max N] [--no-download]
Resumable: skips download when eprint.* exists; re-derives figure.json every run (cheap) unless --skip-done.
"""
import os, re, sys, json, time, gzip, io, tarfile, argparse, subprocess, urllib.request, shutil
from _paths import gold_dir                            # GOLD_AUTHOR_DIAGRAMS_DIR, or src/config.py
G = gold_dir()
UA = "Mozilla/5.0 (academic research; SARANGA gold collection; gold collection)"
REF_CMDS = r"(?:ref|cref|Cref|eqref|autoref|Autoref|nameref|vref|Vref|thmref|labelcref)"


def safe(i):
    return i.replace("/", "_")


def download(vid, d):
    for f in os.listdir(d):
        if f.startswith("eprint."):
            return os.path.join(d, f), False
    aid = vid if re.match(r"^\d{4}\.", vid) else vid.replace("_", "/", 1)
    url = f"https://arxiv.org/e-print/{aid}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
    if data[:2] == b"\x1f\x8b":
        ext = "tar.gz"
        try:
            raw = gzip.decompress(data)
            if not (len(raw) > 262 and raw[257:262] == b"ustar"):
                ext = "tex.gz"
        except Exception:
            pass
    elif data[:4] == b"%PDF":
        ext = "pdf"
    elif data[257:262] == b"ustar":
        ext = "tar"
    else:
        ext = "bin"
    p = os.path.join(d, "eprint." + ext)
    with open(p, "wb") as f:
        f.write(data)
    return p, True


def unpack(p, d):
    sd = os.path.join(d, "src")
    if os.path.isdir(sd) and os.listdir(sd):
        return sd
    os.makedirs(sd, exist_ok=True)
    if p.endswith(".tar.gz") or p.endswith(".tar"):
        try:
            with tarfile.open(p) as tf:
                for m in tf.getmembers():
                    if m.isfile() and not m.name.startswith("/") and ".." not in m.name and m.size < 200_000_000:
                        tf.extract(m, sd, filter='data') if hasattr(tarfile, 'data_filter') else tf.extract(m, sd)
        except Exception as ex:
            open(os.path.join(d, "unpack_error.txt"), "w").write(repr(ex))
    elif p.endswith(".tex.gz"):
        with open(os.path.join(sd, "main.tex"), "wb") as f:
            f.write(gzip.decompress(open(p, "rb").read()))
    return sd


def read(p):
    b = open(p, "rb").read()
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def strip_comments(t):
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in t.split("\n"))


def brace_arg(t, i):
    n = len(t)
    while i < n and t[i] in " \t\n":
        i += 1
    if i >= n or t[i] != "{":
        return None, i
    depth = 0; j = i
    while j < min(n, i + 50000):
        c = t[j]
        if c == "\\":
            j += 2; continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return t[i + 1:j], j + 1
        j += 1
    return None, i


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def label_map(alltex):
    """label -> (env/section kind, short title text)"""
    out = {}
    last = "?"
    for m in re.finditer(r"\\begin\s*\{([A-Za-z*]+)\}(\[[^\]]{0,200}\])?|\\((?:sub)*section|chapter)\*?\s*(?:\[[^\]]*\])?\s*\{([^}]{0,200})\}|\\label\s*\{([^}]*)\}", alltex):
        if m.group(1):
            last = m.group(1) + ((" " + m.group(2)) if m.group(2) else "")
        elif m.group(3):
            last = m.group(3) + " " + m.group(4)
        elif m.group(5):
            out[m.group(5).strip()] = last
    return out


def resolve_refs(text, lmap, macros):
    labs = re.findall(r"\\" + REF_CMDS + r"\*?\s*\{([^}]*)\}", text)
    for mac in macros:
        labs += re.findall(r"\\" + mac + r"\*?\s*\{([^}]*)\}", text)
    res = []
    for l in labs:
        for l1 in l.split(","):
            l1 = l1.strip()
            res.append({"label": l1, "target": lmap.get(l1, "unknown")})
    return res


def ref_macros(t):
    ms = set()
    for m in re.finditer(r"\\(?:re)?newcommand\*?\s*\{?\s*\\([A-Za-z]+)\s*\}?\s*(?:\[\d\])?(?:\[[^\]]*\])?\s*\{", t):
        body, _ = brace_arg(t, m.end() - 1)
        if body and re.search(r"\\" + REF_CMDS + r"\b", body):
            ms.add(m.group(1))
    return ms


# ---------------- TikZ / xy parsing into a graph
def _num_xy(c):
    m = re.match(r"\s*\(?\s*([-+]?\d*\.?\d+)\s*(?:cm|pt|mm|bp|em|ex|in)?\s*,\s*([-+]?\d*\.?\d+)\s*(cm|pt|mm|bp|em|ex|in)?\s*\)?\s*$", c or "")
    return (float(m.group(1)), float(m.group(2))) if m else None


def _split_statements(code):
    out = []; depth = 0; cur = []
    i = 0
    while i < len(code):
        ch = code[i]
        if ch == "\\" and i + 1 < len(code):
            cur.append(code[i:i + 2]); i += 2; continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == ";" and depth <= 0:
            out.append("".join(cur)); cur = []; depth = 0
        else:
            cur.append(ch)
        i += 1
    if cur:
        out.append("".join(cur))
    return out


NODE_RE = re.compile(r"\bnode\b((?:\s*(?:\[[^\]]*\]|\([^)]*\)|at\s*\([^)]*\)))*)\s*\{")
COORD_RE = re.compile(r"\(\s*([^()]*?(?:\([^()]*\)[^()]*?)*)\s*\)")


def parse_tikz(code, lmap, macros):
    """Statement-level TikZ parser -> nodes (named / positioned) and directed edges."""
    code = re.sub(r"\\begin\{tikzpicture\}(\[[^\]]*\])?|\\end\{tikzpicture\}", "", code)
    # inline \matrix bodies that contain explicit \node statements
    for _ in range(5):
        m = re.search(r"\\matrix\b[^{;]*\{", code)
        if not m:
            break
        body, end = brace_arg(code, m.end() - 1)
        if body is None or "\\node" not in body:
            # keep matrix-of-nodes as is but stop scanning this one
            code = code[:m.start()] + "\\MATRIXDONE" + code[m.start() + 7:]
            continue
        flat = re.sub(r"\\\\(\[[^\]]*\])?", " ", body).replace("&", " ")
        code = code[:m.start()] + flat + ";" + code[end:]
    code = code.replace("\\MATRIXDONE", "\\matrix")
    graph_edges = []
    for m in re.finditer(r"\\graph\s*(\[[^\]]*\])?\s*\{", code):
        gbody, _ = brace_arg(code, m.end() - 1)
        for st in re.split(r";|\n\s*\n", gbody or ""):
            parts = re.split(r"(->|<-|--|<->)(?:\s*\[[^\]]*\])?", st)
            groups = []; ops = []
            for k, part in enumerate(parts):
                if k % 2 == 1:
                    ops.append(part); continue
                part = re.sub(r"\[[^\]]*\]", "", part).strip().strip("{}")
                names = [re.sub(r"[\"/].*$", "", x).strip() for x in part.split(",")]
                groups.append([x for x in names if x])
            for k, op in enumerate(ops):
                if k + 1 < len(groups):
                    for a_ in groups[k]:
                        for b_ in groups[k + 1]:
                            graph_edges.append((a_, b_, op))
    global_arrow = bool(re.search(r"(?:^|[\[,\s])(?:->|-latex|-stealth|-Stealth|-Latex|-to|->>|-\{[^}]*\})(?:[\],\s]|$)", code[:2000])) or "every path/.style={draw, -" in code
    nodes = {}; anon = 0; edges = []
    def add_node(comps, txt, name_hint=None):
        nonlocal anon
        at = re.search(r"at\s*\(([^)]*)\)", comps)
        rest = re.sub(r"at\s*\([^)]*\)", "", comps)
        rest = re.sub(r"\[[^\]]*\]", "", rest)
        nm = re.search(r"\(([^)]*)\)", rest)
        nopt = re.search(r"\bname\s*=\s*([^,\]]+)", comps)
        name = (nm.group(1).strip() if nm else "") or (nopt.group(1).strip() if nopt else "") or name_hint
        if not name:
            anon += 1; name = f"_anon{anon}"
        pos = _num_xy(at.group(1)) if at else None
        nodes[name] = {"id": name, "text": (txt or "").strip()[:300], "refs": resolve_refs(txt or "", lmap, macros),
                       "at": at.group(1) if at else None, "_xy": pos}
        return name
    stmts = _split_statements(code)
    pending = []  # (kind, statement)
    for st in stmts:
        s0 = st.strip()
        if re.match(r"\\(?:node|matrix)\b", s0):
            if s0.startswith("\\matrix"):
                m = re.match(r"\\matrix\s*(\[[^\]]*\])?\s*\(([^)]*)\)\s*(\[[^\]]*\])?\s*(?:at\s*\([^)]*\))?\s*\{", s0)
                if m:
                    body, _ = brace_arg(s0, m.end() - 1)
                    mname = m.group(2).strip()
                    for i, row in enumerate(re.split(r"\\\\", body or ""), 1):
                        for j, cell in enumerate(row.split("&"), 1):
                            c = re.sub(r"^\s*\|[^|]*\|", "", cell).strip()
                            if c:
                                nodes[f"{mname}-{i}-{j}"] = {"id": f"{mname}-{i}-{j}", "text": c[:300], "refs": resolve_refs(c, lmap, macros), "at": None, "_xy": None}
                continue
            m = re.match(r"\\node\b((?:\s*(?:\[[^\]]*\]|\([^)]*\)|at\s*\([^)]*\)))*)\s*\{", s0)
            if not m:
                continue
            txt, end = brace_arg(s0, m.end() - 1)
            src = add_node(m.group(1), txt)
            tail = s0[end:]
            for e in re.finditer(r"\bedge\b\s*(\[[^\]]*\])?\s*(?:node\s*(?:\[[^\]]*\])?\s*\{([^}]*)\})?\s*\(([^)]*)\)", tail):
                opts = e.group(1) or ""
                tgt = re.sub(r"\.\w+(?: \w+)?$", "", e.group(3).strip())
                rev = "<-" in opts and "->" not in opts
                pending.append((src, tgt, rev, ("->" in opts or "<-" in opts or "pil" in opts or global_arrow or ">" in opts), e.group(2)))
            for e in re.finditer(r"(?:--|->)\s*\(([^)]*)\)", tail):
                pending.append((src, re.sub(r"\.\w+$", "", e.group(1).strip()), False, global_arrow, None))
            continue
        if re.match(r"\\(?:draw|path|graph|foreach)\b", s0):
            if s0.startswith("\\foreach"):
                continue
            # inline named nodes inside the path
            for m in NODE_RE.finditer(s0):
                comps = m.group(1)
                if re.search(r"\(([^)]*)\)", re.sub(r"at\s*\([^)]*\)", "", re.sub(r"\[[^\]]*\]", "", comps))):
                    txt, _ = brace_arg(s0, m.end() - 1)
                    add_node(comps, txt)
            opts = " ".join(re.findall(r"^\\\w+\s*(\[[^\]]*\])", s0))
            arrow = bool(re.search(r"->|<-|latex|stealth|Stealth|Latex|-to\b|>=|Triangle|pil|arrow", opts)) or global_arrow
            rev = ("<-" in opts and "->" not in opts) or bool(re.search(r"\[\s*<-", opts))
            body = re.sub(r"node\s*(\[[^\]]*\])?\s*(\([^)]*\))?\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", " ", s0)
            body = re.sub(r"\[[^\]]*\]", " ", body)
            toks = re.finditer(r"\bedge\b|--|\bto\b|\band\b|\.\.(?:\s*controls)?|\(\s*([^()]*?(?:\([^()]*\)[^()]*?)*)\s*\)", body)
            cur = None; start = None; op = None; pairs = []; chain = []
            def flush():
                if len(chain) >= 2:
                    if all(k == "n" for k, _ in chain):
                        pairs.extend(zip(chain, chain[1:]))
                    else:
                        pairs.append((chain[0], chain[-1]))
            for t in toks:
                tok = t.group(0)
                if tok == "edge":
                    op = "edge"; continue
                if tok == "and":
                    op = "line"; continue
                if tok in ("--", "to") or tok.startswith(".."):
                    op = op or "line"; continue
                c = (t.group(1) or "").strip()
                if c.startswith("$"):
                    inner = re.search(r"\(\s*([^()$]+?)\s*\)", c)
                    c = inner.group(1) if inner and not _num_xy(inner.group(1)) else ""
                if "|-" in c or "-|" in c or c.startswith("[") or not c:
                    continue
                nm = re.sub(r"\.(?:north|south|east|west|center|north east|north west|south east|south west|base|mid|\d+)\s*$", "", c).strip()
                if nm in nodes:
                    pt = ("n", nm)
                elif _num_xy(c):
                    pt = ("xy", _num_xy(c))
                else:
                    op = None; continue
                if op == "edge" and cur is not None:
                    pairs.append((cur, pt))
                elif op == "line" and cur is not None:
                    chain.append(pt); cur = pt
                else:
                    flush(); chain = [pt]; cur = pt
                op = None
            flush()
            for x, y in pairs:
                pending.append((x, y, rev, arrow, None))
    for a_, b_, op in graph_edges:
        if op == "<-":
            a_, b_ = b_, a_
        pending.append((a_, b_, False, op != "--", None))
    # snap numeric endpoints to positioned nodes
    posn = [(n["id"], n["_xy"]) for n in nodes.values() if n["_xy"]]
    def resolve(pt):
        if isinstance(pt, str):
            return pt if pt in nodes else None
        k, v = pt
        if k == "n":
            return v
        if not posn:
            return None
        best = min(posn, key=lambda q: (q[1][0] - v[0]) ** 2 + (q[1][1] - v[1]) ** 2)
        d = ((best[1][0] - v[0]) ** 2 + (best[1][1] - v[1]) ** 2) ** 0.5
        xs = sorted(set(round(q[1][0], 3) for q in posn)); ys = sorted(set(round(q[1][1], 3) for q in posn))
        gaps = [b - a for a, b in zip(xs, xs[1:]) if b - a > 1e-6] + [b - a for a, b in zip(ys, ys[1:]) if b - a > 1e-6]
        tol = (min(gaps) if gaps else 2.0) * 0.9
        return best[0] if d <= max(tol, 0.5) else None
    seen = set()
    for x, y, rev, arrow, lab in pending:
        a, b = resolve(x), resolve(y)
        if not a or not b or a == b:
            continue
        if rev:
            a, b = b, a
        key = (a, b)
        if key in seen:
            continue
        seen.add(key)
        e = {"from": a, "to": b, "directed": bool(arrow)}
        if lab:
            e["label"] = lab[:200]; e["label_refs"] = resolve_refs(lab, lmap, macros)
        edges.append(e)
    for n in nodes.values():
        n.pop("_xy", None)
    return {"nodes": list(nodes.values()), "edges": edges}


def _scan_arrows(cell, kind):
    """Return (text_without_arrows, [(dir, label)]) for xymatrix (\ar) or tikzcd (\ar/\arrow)."""
    arrows = []; out = []; i = 0; n = len(cell)
    pat = re.compile(r"\\(?:ar|arrow)\b")
    while i < n:
        m = pat.search(cell, i)
        if not m:
            out.append(cell[i:]); break
        out.append(cell[i:m.start()]); j = m.end()
        dirn = ""; labs = []
        # xy: @{..} @/^1pc/ @<2pt> @(ur,dl) etc.
        while j < n and cell[j] == "@":
            j += 1
            if j < n and cell[j] == "{":
                _, j = brace_arg(cell, j)
            elif j < n and cell[j] in "/<(":
                close = {"/": "/", "<": ">", "(": ")"}[cell[j]]
                k = cell.find(close, j + 1); j = k + 1 if k > 0 else j + 1
            else:
                while j < n and cell[j] not in "[{\\ ^_@": j += 1
        while j < n and cell[j] in " \t\n": j += 1
        if j < n and cell[j] == "[":
            k = cell.find("]", j)
            opts = cell[j + 1:k] if k > 0 else ""
            j = k + 1 if k > 0 else j + 1
            d = re.match(r"\s*([udlr]+)\b", opts)
            dirn = d.group(1) if d else ""
            labs += re.findall(r"\"((?:[^\"\\]|\\.)*)\"", opts)
        # labels: ^{..} _{..} |{..} ^(.4){..}  or tikzcd {..} args
        while True:
            while j < n and cell[j] in " \t\n": j += 1
            if j < n and cell[j] in "^_|":
                j += 1
                while j < n and cell[j] in " ": j += 1
                if j < n and cell[j] in "<>(":
                    close = {"<": ">", ">": "<", "(": ")"}[cell[j]]
                    k = cell.find(close, j + 1); j = k + 1 if k > 0 else j + 1
                if j < n and cell[j] == "{":
                    c, j2 = brace_arg(cell, j)
                    if c is None: break
                    labs.append(c); j = j2
                elif j < n and cell[j] == "\\":
                    m2 = re.match(r"\\[A-Za-z]+", cell[j:]); labs.append(m2.group(0) if m2 else ""); j += len(m2.group(0)) if m2 else 1
                elif j < n:
                    labs.append(cell[j]); j += 1
            elif kind == "tikzcd" and j < n and cell[j] == "{":
                c, j2 = brace_arg(cell, j)
                if c is None: break
                labs.append(c); j = j2
            else:
                break
        arrows.append((dirn, " ".join(labs)))
        i = j
    return "".join(out), arrows


def parse_grid(code, kind, lmap, macros):
    """xymatrix / tikzcd: cells and arrows with relative [dir] targets"""
    rows = re.split(r"\\\\", code)
    nodes = []; edges = []
    for i, row in enumerate(rows):
        for j, cell in enumerate(row.split("&")):
            txt, arrows = _scan_arrows(cell, kind)
            txt = txt.strip()
            nid = f"r{i+1}c{j+1}"
            if txt:
                nodes.append({"id": nid, "text": txt[:300], "refs": resolve_refs(txt, lmap, macros)})
            for dirn, lab in arrows:
                di = dirn.count("d") - dirn.count("u"); dj = dirn.count("r") - dirn.count("l")
                e = {"from": nid, "to": f"r{i+1+di}c{j+1+dj}", "directed": True}
                if lab.strip():
                    e["label"] = lab[:200]; e["label_refs"] = resolve_refs(lab, lmap, macros)
                edges.append(e)
    return {"nodes": nodes, "edges": edges}


def parse_picture(code, lmap, macros):
    """LaTeX picture env: boxes from \\put(x,y){\\framebox(w,h){text}} and arrows from \\put(x,y){\\vector(dx,dy){len}}."""
    boxes = []; vecs = []
    for m in re.finditer(r"\\put\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)\s*\{", code):
        body, _ = brace_arg(code, m.end() - 1)
        if body is None:
            continue
        x, y = float(m.group(1)), float(m.group(2))
        v = re.match(r"\s*\\vector\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)\s*\{\s*([-\d.]+)\s*\}", body)
        if v:
            dx, dy, L = float(v.group(1)), float(v.group(2)), float(v.group(3))
            if dx != 0:
                ex, ey = x + L * (1 if dx > 0 else -1), y + L * dy / abs(dx)
            else:
                ex, ey = x, y + L * (1 if dy > 0 else -1)
            vecs.append(((x, y), (ex, ey)))
            continue
        fb = re.match(r"\s*\\(?:framebox|makebox|dashbox\{[^}]*\}|oval)\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)\s*(?:\[[^\]]*\])?\s*\{", body)
        if fb:
            w, h = float(fb.group(1)), float(fb.group(2))
            txt, _ = brace_arg(body, fb.end() - 1)
            txt = (txt or "").strip()
            if txt:
                boxes.append({"id": f"b{len(boxes)+1}", "text": txt[:300], "refs": resolve_refs(txt, lmap, macros), "box": [x, y, w, h]})
        else:
            txt = body.strip()
            if txt and not re.match(r"\\(?:line|circle|vector|oval|multiput|qbezier)", txt):
                boxes.append({"id": f"b{len(boxes)+1}", "text": txt[:300], "refs": resolve_refs(txt, lmap, macros), "box": [x, y, 0, 0]})
    def nearest(pt):
        best = None; bd = 1e9
        for b in boxes:
            x, y, w, h = b["box"]
            cx = min(max(pt[0], x), x + w); cy = min(max(pt[1], y), y + h)
            d = ((pt[0] - cx) ** 2 + (pt[1] - cy) ** 2) ** 0.5
            if d < bd:
                bd = d; best = b["id"]
        return best, bd
    edges = []
    for s0, e0 in vecs:
        a, da = nearest(s0); b, db = nearest(e0)
        if a and b and a != b:
            edges.append({"from": a, "to": b, "directed": True, "snap_dist": [round(da, 2), round(db, 2)]})
    return {"nodes": boxes, "edges": edges}


def find_graphics(fig, sd, texdir):
    out = []
    for m in re.finditer(r"\\(?:includegraphics|epsfig|epsfbox|psfig|epsffile|includesvg)\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}", fig):
        g = m.group(1).strip()
        g = re.sub(r"^file\s*=\s*", "", g).split(",")[0].strip()
        cands = []
        for base in (texdir, sd):
            for ext in ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".ps", ".PDF", ".PNG", ".EPS"):
                p = os.path.normpath(os.path.join(base, g + ext))
                if os.path.isfile(p):
                    cands.append(p)
        if not cands:  # search by basename anywhere
            b = os.path.basename(g)
            for root, _, files in os.walk(sd):
                for f in files:
                    if os.path.splitext(f)[0] == os.path.splitext(b)[0] or f == b:
                        cands.append(os.path.join(root, f))
        out.append({"ref": g, "files": sorted(set(cands))[:4]})
    for m in re.finditer(r"\\input\s*\{?([^}\s]*\.(?:pdf_t|pstex_t|tex|tikz))\}?", fig):
        out.append({"ref": m.group(1), "files": []})
    return out


def to_png(src, dst):
    try:
        ext = src.lower().rsplit(".", 1)[-1]
        if ext == "pdf":
            subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", "-f", "1", "-l", "1", src, dst[:-4]], timeout=60, check=True, capture_output=True)
        elif ext in ("eps", "ps"):
            subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dEPSCrop", "-sDEVICE=png16m", "-r150", f"-sOutputFile={dst}", src], timeout=60, check=True, capture_output=True)
        elif ext in ("png", "jpg", "jpeg"):
            shutil.copy(src, dst if ext == "png" else dst[:-4] + "." + ext)
            return os.path.basename(dst if ext == "png" else dst[:-4] + "." + ext)
        else:
            return None
        return os.path.basename(dst) if os.path.exists(dst) else None
    except Exception:
        return None


def locate_figures(sd, recs):
    texs = []
    for root, _, files in os.walk(sd):
        for f in files:
            if f.lower().endswith((".tex", ".ltx", ".tikz", ".pgf")):
                p = os.path.join(root, f)
                texs.append((p, strip_comments(read(p))))
    alltex = "\n".join(t for _, t in texs)
    lmap = label_map(alltex)
    macros = ref_macros(alltex)
    figs = []
    for r in recs:
        cap = r.get("caption", "")
        snip = r.get("src_snip", "")
        keys = []
        if cap:
            keys.append(norm(cap)[:60])
        s2 = norm(snip)
        if s2:
            keys.append(s2[:80])
        hit = None
        for p, t in texs:
            nt_map = None
            for k in keys:
                if len(k) < 12:
                    continue
                # cheap: search the normalised text, map back approximately via a sliding search on the raw text
                if nt_map is None:
                    idx = []; buf = []
                    for i, ch in enumerate(t):
                        c = ch.lower()
                        if c.isascii() and c.isalnum():
                            buf.append(c); idx.append(i)
                    nt = "".join(buf); nt_map = (nt, idx)
                nt, idx = nt_map
                j = nt.find(k)
                if j >= 0:
                    hit = (p, t, idx[j]); break
            if hit:
                break
        if not hit:
            figs.append({"fig_idx": r.get("fig_idx"), "found": False}); continue
        p, t, pos = hit
        # enclosing figure env
        b = max(t.rfind("\\begin{figure", 0, pos), t.rfind("\\begin{wrapfigure", 0, pos))
        e = t.find("\\end{", pos)
        env = None
        if b >= 0:
            name = re.match(r"\\begin\{([^}]*)\}", t[b:]).group(1)
            e2 = t.find("\\end{" + name + "}", b)
            if e2 > pos:
                env = t[b:e2 + len(name) + 6]
        if env is None:  # standalone drawing: take surrounding drawing env
            m = None
            for nm in ("tikzpicture", "tikzcd", "xy", "diagram", "pspicture", "picture"):
                bb = t.rfind("\\begin{" + nm + "}", 0, pos + 5)
                if bb >= 0:
                    ee = t.find("\\end{" + nm + "}", bb)
                    if ee >= pos:
                        env = t[bb:ee + len(nm) + 6]; break
            if env is None:
                env = t[max(0, pos - 200):pos + 3000]
        capm = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", env)
        caption = brace_arg(env, capm.end() - 1)[0] if capm else ""
        labels = re.findall(r"\\label\s*\{([^}]*)\}", env)
        refctx = []
        for lab in labels:
            for m in re.finditer(r"\\" + REF_CMDS + r"\s*\{[^}]*" + re.escape(lab) + r"[^}]*\}", alltex):
                refctx.append(re.sub(r"\s+", " ", alltex[max(0, m.start() - 400):m.end() + 300]))
        tikz = [m.group(0) for m in re.finditer(r"\\begin\{(tikzpicture|tikzcd)\}.*?\\end\{\1\}", env, re.S)]
        pics = [m.group(0) for m in re.finditer(r"\\begin\{picture\}.*?\\end\{picture\}", env, re.S)]
        xym = []
        for m in re.finditer(r"\\xymatrix[^{]*\{", env):
            body, _ = brace_arg(env, m.end() - 1)
            if body:
                xym.append(body)
        graphics = find_graphics(env, sd, os.path.dirname(p))
        figs.append({"fig_idx": r.get("fig_idx"), "found": True, "tex_file": os.path.relpath(p, sd), "env": env[:20000],
                     "caption": caption, "labels": labels, "referenced_at": refctx[:10], "graphics": graphics,
                     "tikz": [x[:20000] for x in tikz], "xymatrix": [x[:20000] for x in xym], "picture": [x[:20000] for x in pics],
                     "score": r.get("score"), "kind": r.get("kind")})
    return figs, lmap, macros


def process(vid, recs, args):
    d = os.path.join(G, safe(vid))
    os.makedirs(d, exist_ok=True)
    if args.skip_done and os.path.exists(os.path.join(d, "figure.json")):
        return "skip", False
    downloaded = False
    try:
        if args.no_download and not any(f.startswith("eprint.") for f in os.listdir(d)):
            return "nodl", False
        p, downloaded = download(vid, d)
    except Exception as ex:
        open(os.path.join(d, "download_error.txt"), "w").write(repr(ex))
        return "dlerr", True
    if p.endswith(".pdf"):
        json.dump({"id": vid, "status": "pdf_only"}, open(os.path.join(d, "figure.json"), "w"))
        return "pdf_only", downloaded
    sd = unpack(p, d)
    figs, lmap, macros = locate_figures(sd, recs)
    graphs = []
    pngs = []
    for k, f in enumerate(figs):
        if not f.get("found"):
            continue
        for code in f["tikz"]:
            if code.startswith("\\begin{tikzcd}"):
                g = parse_grid(re.sub(r"^\\begin\{tikzcd\}(\[[^\]]*\])?|\\end\{tikzcd\}$", "", code), "tikzcd", lmap, macros)
            else:
                g = parse_tikz(code, lmap, macros)
            g["fig_idx"] = f["fig_idx"]; g["format"] = "tikzcd" if code.startswith("\\begin{tikzcd}") else "tikz"
            graphs.append(g)
        for code in f["xymatrix"]:
            g = parse_grid(code, "xymatrix", lmap, macros); g["fig_idx"] = f["fig_idx"]; g["format"] = "xymatrix"
            graphs.append(g)
        for code in f.get("picture", []):
            g = parse_picture(code, lmap, macros); g["fig_idx"] = f["fig_idx"]; g["format"] = "picture"
            graphs.append(g)
        for gi, gr in enumerate(f["graphics"]):
            for src in gr["files"][:1]:
                out = to_png(src, os.path.join(d, f"fig{f['fig_idx']}_{gi}.png"))
                if out:
                    pngs.append(out); gr["png"] = out
    json.dump({"id": vid, "status": "ok", "figures": figs, "n_found": sum(1 for f in figs if f.get("found"))},
              open(os.path.join(d, "figure.json"), "w"), indent=1, ensure_ascii=False)
    if graphs:
        json.dump(graphs, open(os.path.join(d, "graph_tikz.json"), "w"), indent=1, ensure_ascii=False)
    return ("ok" if any(f.get("found") for f in figs) else "notfound"), downloaded


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cands")
    ap.add_argument("--min-score", type=float, default=6.0)
    ap.add_argument("--ids-file")
    ap.add_argument("--max", type=int, default=0)
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--delay", type=float, default=3.0)
    a = ap.parse_args()
    want = None
    if a.ids_file:
        want = set(l.strip() for l in open(a.ids_file) if l.strip())
    by = {}
    for line in open(a.cands):
        r = json.loads(line)
        if want is not None:
            if r["arxiv_id"] not in want and r["versioned_id"] not in want:
                continue
        elif r["score"] < a.min_score:
            continue
        by.setdefault(r["versioned_id"], []).append(r)
    order = sorted(by, key=lambda v: -max(x["score"] for x in by[v]))
    if a.max:
        order = order[:a.max]
    os.makedirs(G, exist_ok=True)
    logp = os.path.join(G, "fetch_log.jsonl")
    counts = {}
    for i, vid in enumerate(order):
        recs = sorted(by[vid], key=lambda r: -r["score"])[:6]
        t0 = time.time()
        try:
            st, dl = process(vid, recs, a)
        except Exception as ex:
            st, dl = "error:" + repr(ex)[:150], False
        counts[st] = counts.get(st, 0) + 1
        with open(logp, "a") as f:
            f.write(json.dumps({"id": vid, "status": st, "t": time.strftime("%H:%M:%S")}) + "\n")
        if dl:
            time.sleep(max(0, a.delay - (time.time() - t0)))
        if i % 50 == 0:
            print(i, len(order), counts, flush=True)
    print("DONE", counts)
    json.dump({"total": len(order), "counts": counts}, open(os.path.join(G, "fetch_summary.json"), "w"))


if __name__ == "__main__":
    main()
