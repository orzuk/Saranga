#!/usr/bin/env python3
"""A single-pass LLM baseline for the T3 extractor: one model call per paper, no tools, no agent loop.

The model receives the prepared source of a paper and the nodes that the environment parser found
(empty rule set), and returns (i) the nodes stated in prose, each as a type and two verbatim anchors
(its first and last words), and (ii) the dependencies between all nodes. Anchors are located in the
prepared source, so every statement is a verbatim span. Scored like every other arm of the v7 346-paper
experiment: nodes m1g and Level-1 edge F1 against the v7 silver, and edges against the authors' diagrams.

    single_pass_llm.py prep                       # base parses + prompts for the 68 test papers
    single_pass_llm.py run  --model haiku [-j 3]  # one `claude -p` call per paper (subscription login)
    single_pass_llm.py build --model haiku        # responses -> graphs
    single_pass_llm.py score --model haiku [...]  # tables, with the T3 arms on the same papers

Work dir: alg3/runs/single_pass/ (prompts/, base/, <model>/raw, <model>/graphs).
"""
import argparse, csv, json, os, random, re, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src/LLMVersion"), str(REPO / "src"), str(REPO / "alg3"), str(REPO / "scripts")]
C = REPO / "alg3/cache/v7_346"
W = REPO / "alg3/runs/single_pass"
STEPS = {"proof_step", "algorithm_step"}
TYPES = ["definition", "theorem", "lemma", "proposition", "corollary", "claim", "conjecture", "proof",
         "problem", "open_problem", "remark", "example", "assumption", "algorithm"]

SYSTEM = "You are a careful information-extraction system for mathematical papers. Follow the output format exactly."

INSTR = r"""You are given the LaTeX source of a paper and a list of the nodes that a parser already found in its
LaTeX environments (theorems, definitions, proofs, numbered equations, ...). Produce the rest of the paper's
dependency graph in ONE answer.

PART 1 - nodes stated in running prose. Find the statements that are NOT in the parser's list:
  definition   a sentence that introduces a term or a notation ("is called", "we denote by", "let X be the ...")
  claim        a mathematical assertion made in prose, with or without justification
  theorem / lemma / proposition / corollary   a result stated in prose (rare)
  proof        an argument for a result, written in prose without a proof environment
  assumption   a standing hypothesis ("we assume throughout that ...")
  conjecture / open_problem   a conjecture, or a question the paper leaves open
  problem      a task or optimization problem that is posed
  remark / example / algorithm   as usual
A node is one to a few sentences. A definition or claim made inside a proof is a node of its own. Do not
emit a node for narrative, motivation or related work. Cited prior results that the paper restates count.
Give each new node an id P1, P2, ... and write one line:
N <id> <type> :: <the first 6-10 words of the statement, copied verbatim from the source> :: <its last 6-10 words, verbatim>
Copy the anchors character by character from the source (LaTeX included); they are used to locate the span.

PART 2 - dependencies. An edge A -> B means that B depends on A (A supports B): a definition and a later
node that uses its term or symbol, a result used in a proof, a proof and the result it proves (type proves),
an equation used in a later statement, an assumption and the result that needs it. Use the ids of the
parser's list and your own P ids. Include the dependencies that follow from \ref commands and from proof
environments, and those stated only in words ("by the previous lemma", "using the bound above"). Write one line per edge:
E <source id> -> <target id> <type>
where type is one of uses, proves, generalizes, specializes, illustrates, tests, resolves.

Output only N and E lines, first all N lines, then all E lines. No commentary, no code fences.
"""


def test_pids():
    rows = list(csv.DictReader(open(C / "split_A.csv")))
    return {r["arxiv_id"]: r["source"] for r in rows if r["split"] == "test"}


def source_of(pid):
    import latex_facts as L
    main = L.find_main_tex(C / "tex" / pid / "source")
    tex = L.read_tex(str(main))
    return tex, L.extract_facts(tex)


def _parse(pid):
    import analyze as AN
    out = W / "base" / f"{pid}.json"
    if not out.is_file():
        AN.TEX = C / "tex"
        AN._parse_init(str(REPO / "alg3/cache/_empty_rules"), None)
        AN._parse_one((pid, str(out)))
    return pid


def prep(a):
    import multiprocessing as mp
    (W / "base").mkdir(parents=True, exist_ok=True)
    (W / "prompts").mkdir(parents=True, exist_ok=True)
    pids = sorted(test_pids())
    with mp.Pool(6) as pool:
        for k, _ in enumerate(pool.imap_unordered(_parse, pids), 1):
            print(f"parsed {k}/{len(pids)}", flush=True) if k % 10 == 0 else None
    for pid in pids:
        g = json.loads((W / "base" / f"{pid}.json").read_text())
        _, fx = source_of(pid)
        lines = []
        for n in g["nodes"]:
            if n["type"] in STEPS:
                continue
            head = re.sub(r"\s+", " ", (n.get("raw_latex") or n.get("statement") or ""))[:90]
            lines.append(f"{n['id']} {n['type']}{(' ' + str(n.get('name'))) if n.get('name') else ''} :: {head}")
        prompt = (INSTR + "\n=== PARSER NODES ===\n" + "\n".join(lines) + "\n\n=== SOURCE ===\n" + fx["source"]
                  + "\n=== END OF SOURCE ===\nNow output the N lines and then the E lines.")
        (W / "prompts" / f"{pid}.txt").write_text(prompt, encoding="utf-8")
    sizes = sorted(len((W / "prompts" / f"{p}.txt").read_text()) for p in pids)
    print("prompts", len(pids), "chars median", sizes[len(sizes) // 2], "max", sizes[-1])


def _call(args):
    pid, model = args
    out = W / model / "raw" / f"{pid}.json"
    if out.is_file() and not json.loads(out.read_text()).get("is_error"):
        return pid, "cached"
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}        # subscription login only
    cwd = Path.home() / "saranga_work/single_pass/cwd"
    cwd.mkdir(parents=True, exist_ok=True)
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--tools", "", "--strict-mcp-config",
           "--disable-slash-commands", "--no-session-persistence", "--system-prompt", SYSTEM]
    for attempt in range(3):
        try:
            r = subprocess.run(cmd, input=(W / "prompts" / f"{pid}.txt").read_text(encoding="utf-8"),
                               capture_output=True, text=True, timeout=1800, cwd=cwd, env=env)
            d = json.loads(r.stdout)
            if not d.get("is_error"):
                out.write_text(json.dumps(d), encoding="utf-8")
                return pid, f"ok {d['usage']['output_tokens']} out, ${d['total_cost_usd']:.3f}"
            err = str(d.get("result"))[:200]
        except Exception as e:                                     # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:150]}"
        time.sleep(30 * (attempt + 1))
    out.write_text(json.dumps({"is_error": True, "result": err}), encoding="utf-8")
    return pid, "FAILED " + err


def run(a):
    (W / a.model / "raw").mkdir(parents=True, exist_ok=True)
    pids = sorted(test_pids())[: a.limit or None]
    with ThreadPoolExecutor(a.jobs) as ex:
        for k, (pid, msg) in enumerate(ex.map(_call, [(p, a.model) for p in pids]), 1):
            print(f"{k}/{len(pids)} {pid}: {msg}", flush=True)


def build(a):
    from prose_units import Locator, _sq
    (W / a.model / "graphs").mkdir(parents=True, exist_ok=True)
    tot = Counter()
    for pid in sorted(test_pids()):
        rf = W / a.model / "raw" / f"{pid}.json"
        if not rf.is_file() or json.loads(rf.read_text()).get("is_error"):
            tot["papers_missing"] += 1
            continue
        text = json.loads(rf.read_text())["result"]
        g = json.loads((W / "base" / f"{pid}.json").read_text())
        tex, fx = source_of(pid)
        loc, src = Locator(tex, fx), fx["source"]
        ids = {n["id"] for n in g["nodes"]}
        nodes, k = [], Counter()
        for m in re.finditer(r"^N\s+(\S+)\s+(\w+)\s*::\s*(.*?)\s*::\s*(.*?)\s*$", text, re.M):
            nid, typ, s, e = m.groups()
            tot["n_lines"] += 1
            if typ not in TYPES or nid in ids:
                tot["n_bad_type_or_id"] += 1
                continue
            ks, ke = _sq(s), _sq(e)
            i = loc.norm.find(ks) if ks else -1
            if i < 0 and len(ks) > 24:
                i = loc.norm.find(ks[:24])
            if i < 0:
                tot["n_start_not_found"] += 1
                continue
            j = loc.norm.find(ke, i) if ke else -1
            if j < 0 or j - i > 6000:                                  # end anchor not found: end of the sentence
                tot["n_end_estimated"] += 1
                a0 = loc.idx[i]
                mm = re.search(r"\.\s", src[a0 + 20:a0 + 2000])
                b0 = a0 + 20 + mm.end() if mm else min(len(src), a0 + 400)
            else:
                a0, b0 = loc.idx[i], loc.idx[min(j + len(ke), len(loc.idx)) - 1] + 1
            st = src[a0:b0].strip()
            k[typ] += 1
            nodes.append({"id": nid, "type": typ, "name": None, "statement": st, "raw_latex": st, "origin": "paper",
                          "env_name": "llm_single_pass", "index": str(k[typ]), "_start": a0})
            ids.add(nid)
            tot["n_kept"] += 1
        edges, seen = [], set()
        for m in re.finditer(r"^E\s+(\S+)\s*->\s*(\S+)\s+(\w+)\s*$", text, re.M):
            s, t, typ = m.groups()
            tot["e_lines"] += 1
            if s not in ids or t not in ids or s == t or (s, t) in seen:
                tot["e_dropped"] += 1
                continue
            seen.add((s, t))
            edges.append({"source": s, "target": t, "type": typ if typ in
                          ("uses", "proves", "generalizes", "specializes", "illustrates", "tests", "resolves") else "uses",
                          "confidence": 0.8})
        for n in nodes:
            n.pop("_start")
        base_edges = [e for e in g["edges"] if (e["source"], e["target"]) not in seen]
        for name, ed in (("graphs", edges), ("graphs_union", edges + base_edges)):
            (W / a.model / name).mkdir(exist_ok=True)
            (W / a.model / name / f"{pid}.json").write_text(
                json.dumps({"metadata": dict(g["metadata"], extractor=f"single_pass_{a.model}"),
                            "nodes": g["nodes"] + nodes, "edges": ed}), encoding="utf-8")
        tot["papers"] += 1
    print(dict(tot))


def _f(tp_p, tp_r, n_pred, n_gold):
    p = tp_p / n_pred if n_pred else 0.0
    r = tp_r / n_gold if n_gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def _boot(per, pids, fn, ref=None, n=1000):
    rnd, xs = random.Random(0), []
    for _ in range(n):
        s = [pids[rnd.randrange(len(pids))] for _ in pids]
        v = fn(sum((per[p] for p in s), Counter()))
        if ref is not None:
            v -= fn(sum((ref[p] for p in s), Counter()))
        xs.append(v)
    xs.sort()
    return xs[int(.025 * n)], xs[int(.975 * n) - 1]


def score(a):
    import compare_distillers as CD
    import edge_metrics as EM
    import graph_score as GS
    import node_metrics as NM
    import node_similarity as NS
    import importlib.util
    cfg = CD.load_config(str(REPO / "alg3/experiments/v7_346/v7_346_alg3.json"))
    cfg["out"] = W / "_score"
    NS.set_match_metric(cfg["match_metric"])
    gold = CD.load_gold(cfg)
    split = test_pids()
    arms = {"base parser": W / "base", "T3 released (tagger + all-pairs, acyclic)": REPO / "alg3/runs/v7_346/graphs/T-A+allpairs_acyclic"}
    for m in a.model.split(","):
        arms[f"single pass {m}, LLM edges"] = W / m / "graphs"
        arms[f"single pass {m}, LLM + parser edges"] = W / m / "graphs_union"
    pids = sorted(p for p in split if all((d / f"{p}.json").is_file() for d in arms.values()))
    print(f"papers scored: {len(pids)} of {len(split)}")
    nodes, edges = {}, {}
    for arm, d in arms.items():
        nodes[arm], edges[arm] = {}, {}
        for p in pids:
            g = json.loads((d / f"{p}.json").read_text())
            preds = [(n["type"], raw) for n in g["nodes"]
                     if n["type"] in CD.TYPES and (raw := n.get("raw_latex") or n.get("statement") or "").strip()]
            golds = [(t, x) for t in CD.TYPES for x in gold[t].get(p, [])]
            pc, gc = NM.score(preds, golds, "m1g", cfg["threshold"], cfg["cover"])
            nodes[arm][p] = Counter(tp=sum(pc), tp_recall=sum(gc), n_pred=len(preds), n_gold=len(golds))
            c = EM.score_paper(d / f"{p}.json", C / "silver" / f"{p}.json")
            edges[arm][p] = Counter({k: c[k] for k in ("tp", "pred", "ref")})
    nf = lambda c: _f(c["tp"], c["tp_recall"], c["n_pred"], c["n_gold"])            # noqa: E731
    ef = lambda c: EM.prf(c)                                                         # noqa: E731
    ref = "T3 released (tagger + all-pairs, acyclic)"
    for title, per, fn in (("Nodes (m1g, pooled) vs v7 silver", nodes, nf), ("Level-1 edges vs v7 silver", edges, ef)):
        print(f"\n### {title}\n| arm | P | R | F1 [95% CI] | minus T3 [95% CI] |\n|---|---|---|---|---|")
        for arm in arms:
            p, r, f = fn(sum((per[arm][x] for x in pids), Counter()))
            lo, hi = _boot(per[arm], pids, lambda c: fn(c)[2])
            d = f - fn(sum((per[ref][x] for x in pids), Counter()))[2]
            dl, dh = _boot(per[arm], pids, lambda c: fn(c)[2], per[ref])
            print(f"| {arm} | {p:.3f} | {r:.3f} | {f:.3f} [{lo:.3f}, {hi:.3f}] | {d:+.3f} [{dl:+.3f}, {dh:+.3f}] |")
    spec = importlib.util.spec_from_file_location("ge", REPO / "docs/v7_handoff/gold_eval_v7.py")
    ge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ge)
    dp = [p for p in pids if split[p] == "gold_author"]
    papers = REPO / "corpus/gold_candidates/papers"
    print(f"\n### Edges vs the authors' diagrams ({len(dp)} test diagram papers)\n| arm | node R | edge P | edge R | edge F1 [95% CI] |\n|---|---|---|---|---|")
    for arm, d in list(arms.items()) + [("LLM extractor (silver)", C / "silver")]:
        cs = [GS.score(json.loads((d / f"{p}.json").read_text()), ge.gold_of(papers / p), **GS.PRESETS["author"]) for p in dp]
        s, ci = GS.pooled(cs), ge.boot(cs)
        print(f"| {arm} | {s['node_R']:.3f} | {s['edge_P']:.3f} | {s['edge_R']:.3f} | {s['edge_F1']:.3f} [{ci['edge_F1'][0]:.3f}, {ci['edge_F1'][1]:.3f}] |")
    print("\n### Cost per paper (list API prices as reported by the client; run on the subscription)")
    for m in a.model.split(","):
        us = [json.loads((W / m / "raw" / f"{p}.json").read_text()) for p in pids]
        cost = sorted(u["total_cost_usd"] for u in us)
        tin = sorted(sum(u["usage"].get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")) for u in us)
        tout = sorted(u["usage"]["output_tokens"] for u in us)
        sec = sorted(u["duration_ms"] / 1000 for u in us)
        md = lambda x: x[len(x) // 2]                                                # noqa: E731
        print(f"{m}: cost median ${md(cost):.3f} mean ${sum(cost)/len(cost):.3f} total ${sum(cost):.2f}; input tokens median {md(tin)}, "
              f"output median {md(tout)}; seconds median {md(sec):.0f} max {sec[-1]:.0f}; turns {Counter(u['num_turns'] for u in us)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["prep", "run", "build", "score"])
    ap.add_argument("--model", default="haiku")
    ap.add_argument("-j", "--jobs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"prep": prep, "run": run, "build": build, "score": score}[a.cmd](a)
