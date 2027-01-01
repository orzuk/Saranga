"""Provenance and bibliography for a unified JSON: what produced it, and the paper's references.

Every extractor calls stamp() on the graph it is about to write; scripts/stamp_provenance.py does the same for
JSONs written before this existed, without touching their nodes or edges. Two metadata fields:

  metadata.provenance    {extractor: rules | llm | both, tool, model, prompt_version, edge_model, rules_dir,
                          code_commit, date, stamped: at_extraction | backfill, stamp_date}
                         (no path of the machine that ran the extraction: rules_dir is the rule set's name)
                         (fields that do not apply are left out; a backfilled field that was not recorded
                          at extraction is "unknown")
  metadata.bibliography  {cite key: {"text": entry, "arxiv": id or null}}, from \\bibitem lists in the source,
                         and the paper's .bbl / .bib files (beside the .tex, named by \\bibliography{...},
                         or inside the paper's source tarball)

    from provenance import stamp
    stamp(d, tex_path, extractor="rules", tool="parse_batch", edge_model=...)
"""
from __future__ import annotations

import datetime
import re
import subprocess
import tarfile
from functools import lru_cache
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
_NEW_ID = re.compile(r"(?:arxiv[:\s/.]*|arxiv\.org/(?:abs|pdf)/)\s*(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
_OLD_ID = re.compile(r"\b((?:math|math-ph|hep-th|hep-ph|quant-ph|cs|nlin|gr-qc|cond-mat|stat|q-alg|alg-geom|dg-ga|"
                     r"funct-an)(?:\.[A-Z]{2})?/\d{7})")
_EPRINT = re.compile(r"\beprint\s*=\s*[{\"]\s*(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})", re.I)
_MAX_ENTRY = 1500


@lru_cache(maxsize=None)
def code_commit(short: int = 12, dirty: bool = True, paths: tuple = ("src",)) -> str:
    """The repo's commit (the one place the code version is read), '-dirty' when tracked files under `paths`
    have uncommitted changes. Without a checkout (the portal container) the COMMIT file staging writes."""
    try:
        sha = subprocess.run(["git", "-C", str(_REPO), "rev-parse", f"--short={short}", "HEAD"], capture_output=True,
                             text=True, timeout=10).stdout.strip()
        if sha and dirty and subprocess.run(["git", "-C", str(_REPO), "status", "--porcelain", "--untracked-files=no",
                                             "--", *paths], capture_output=True, text=True, timeout=30).stdout.strip():
            sha += "-dirty"
    except (OSError, subprocess.SubprocessError):
        sha = ""
    if not sha and (_REPO / "COMMIT").is_file():
        sha = (_REPO / "COMMIT").read_text().strip()
    return sha or "unknown"


def arxiv_source_dirs(root) -> dict:
    """arXiv id (no version) -> its folder in an arXiv tree laid out <root>/YYYY/MM/DD/<id>/ (the cluster's
    all_arxiv_papers): one directory listing per day, no recursive walk."""
    import glob
    import os
    out = {}
    for day in glob.glob(f"{root}/*/*/*"):
        try:
            for e in os.scandir(day):
                out[re.sub(r"v\d+$", "", e.name)] = Path(e.path)
        except OSError:
            pass
    return out


def arxiv_id_in(entry: str):
    """An arXiv id written in a bibliography entry (eprint field, arXiv:..., arxiv.org/abs/..., old style)."""
    m = _EPRINT.search(entry) or _NEW_ID.search(entry) or _OLD_ID.search(entry)
    return m.group(1) if m else None


def _biblatex_entry(body: str) -> str:
    """A biblatex .bbl entry as plain text: authors, title, venue, year, eprint."""
    f = dict(re.findall(r"\\field\{(title|journaltitle|booktitle|year|eprint|eprinttype|doi)\}\{((?:[^{}]|\{[^{}]*\})*)\}",
                        body))
    f.update(re.findall(r"\\verb\{(doi|eprint)\}\s*\\verb ([^\s]+)", body))
    authors = ", ".join(re.findall(r"family=\{([^{}]*)\}", body))
    parts = [authors, f.get("title"), f.get("journaltitle") or f.get("booktitle"), f.get("year")]
    if f.get("eprint"):
        parts.append(("arXiv:" if (f.get("eprinttype") or "").lower() == "arxiv" else "eprint ") + f["eprint"])
    if f.get("doi"):
        parts.append("doi:" + f["doi"])
    return ". ".join(x for x in parts if x)


def parse_bibliography(text: str) -> dict:
    """{key: entry text} of the \\bibitem and \\harvarditem lists, biblatex .bbl entries and .bib records."""
    out = {}
    for m in re.finditer(r"\\entry\{([^}]+)\}\{\w+\}\{[^}]*\}(.*?)\\endentry", text, re.S):
        out.setdefault(m.group(1).strip(), _biblatex_entry(m.group(2))[:_MAX_ENTRY])
    for m in re.finditer(r"\\bibitem\s*(?:\[[^\]]*(?:\[[^\]]*\][^\]]*)*\])?\s*\{([^}]+)\}(.*?)"
                         r"(?=\\bibitem|\\end\{thebibliography\}|$)", text, re.S):
        out.setdefault(m.group(1).strip(), " ".join(m.group(2).split())[:_MAX_ENTRY])
    _arg = r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}"           # one braced argument, two levels of nesting
    for m in re.finditer(r"\\harvarditem\s*(?:\[[^\]]*\])?\s*" + _arg + r"\s*" + _arg + r"\s*\{([^}]+)\}(.*?)"
                         r"(?=\\harvarditem|\\end\{thebibliography\}|$)", text, re.S):
        out.setdefault(m.group(1).strip(), " ".join(m.group(2).split())[:_MAX_ENTRY])
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,(.*?)(?=\n\s*@\w+\s*\{|$)", text, re.S):
        if m.group(1).lower() not in ("string", "comment", "preamble"):
            out.setdefault(m.group(2).strip(), " ".join(m.group(3).split())[:_MAX_ENTRY])
    return out


def _sources(tex_path: Path, tex: str, src_dir: Path | None = None) -> list[str]:
    """The texts that may hold the bibliography: the .tex, its .bbl / .bib, and the paper's original source
    (its tarball beside the .tex, or src_dir: a folder holding only this paper's source, e.g. its arXiv tree
    folder), whose .tex files count too, since a flattened .tex may have lost its thebibliography."""
    d, stem = tex_path.parent, tex_path.stem
    names = {f"{stem}.bbl", f"{stem}.bib"}
    for m in re.finditer(r"\\(?:bibliography|addbibresource)\s*\{([^}]+)\}", tex):
        for b in m.group(1).split(","):
            b = b.strip()
            names.add(b if b.endswith(".bib") else b + ".bib")
    texts = [tex]
    for n in sorted(names):
        p = d / n
        if p.is_file() and p.stat().st_size < 20_000_000:
            texts.append(p.read_text(encoding="utf-8", errors="ignore"))
    tarballs = sorted(d.glob(f"{stem}*.tar.gz")) + sorted(d.glob(f"{stem}*.tgz"))
    if src_dir is not None and Path(src_dir).is_dir():
        for p in sorted(Path(src_dir).iterdir()):
            if p.suffix.lower() in (".bbl", ".bib", ".tex") and p.stat().st_size < 20_000_000:
                texts.append(p.read_text(encoding="utf-8", errors="ignore"))
            elif p.name.endswith((".tar.gz", ".tgz")):
                tarballs.append(p)
    for tgz in sorted(set(tarballs)):
        try:
            with tarfile.open(tgz) as t:
                for m in t.getmembers():
                    if m.isfile() and m.name.lower().endswith((".bbl", ".bib", ".tex")) and m.size < 20_000_000:
                        texts.append(t.extractfile(m).read().decode("utf-8", "ignore"))
        except (OSError, tarfile.TarError, EOFError):
            pass
    return texts


def bibliography(tex_path, tex: str | None = None, src_dir=None) -> dict:
    """{key: {"text", "arxiv"}} for the paper whose main source is tex_path (see _sources for src_dir)."""
    tex_path = Path(tex_path)
    if tex is None:
        tex = tex_path.read_text(encoding="utf-8", errors="ignore") if tex_path.is_file() else ""
    entries = {}
    for t in _sources(tex_path, tex, src_dir):
        for k, e in parse_bibliography(t).items():
            entries.setdefault(k, e)
    return {k: {"text": e, "arxiv": arxiv_id_in(e)} for k, e in entries.items()}


_JOB = re.compile(r"\s*\(job \d+\)")


def without_paths(prov: dict) -> dict:
    """prov without the paths of the machine that made the graph (they hold account names), in place:
    rules_dir is cut to the rule set's name, any other field whose value is an absolute path is
    removed, and the cluster job number is taken out of note. A path inside the repository is kept."""
    for k, v in list(prov.items()):
        if not isinstance(v, str):
            continue
        if k == "note":
            prov[k] = _JOB.sub("", v)
        elif v.startswith(("/", "~")) or re.match(r"[A-Za-z]:[\\/]", v):
            if k == "rules_dir":
                prov[k] = Path(v.rstrip("/")).name
            else:
                del prov[k]
    return prov


_ABS_DIR = re.compile(r"(?:/(?:sci|home|mnt|tmp|scratch|Users)/|[A-Za-z]:[\\/])[^\s'\"]*[\\/]")


def without_paths_text(s: str) -> str:
    """s (an error message, say) with the folder part of every absolute path removed; file names stay."""
    return _ABS_DIR.sub("", s)


def public_metadata(md: dict) -> dict:
    """md with its provenance record and provenance_error message cleaned of machine paths, in place."""
    if isinstance(md.get("provenance"), dict):
        without_paths(md["provenance"])
    if isinstance(md.get("provenance_error"), str):
        md["provenance_error"] = without_paths_text(md["provenance_error"])
    return md


def stamp(d: dict, tex_path=None, *, extractor: str, tool: str, backfill: bool = False, tex: str | None = None,
          src_dir=None, **fields) -> dict:
    """Write metadata.provenance (and metadata.bibliography when the source is given) into d, in place.
    fields: model, prompt_version, edge_model, rules_dir, date, code_commit, ... (None values are dropped)."""
    md = d.setdefault("metadata", {})
    today = datetime.date.today().isoformat()
    prov = {"extractor": extractor, "tool": tool}
    prov.update({k: (str(v) if isinstance(v, Path) else v) for k, v in fields.items() if v is not None})
    prov.setdefault("code_commit", "unknown" if backfill else code_commit())
    prov.setdefault("date", "unknown" if backfill else today)
    prov["stamped"] = "backfill" if backfill else "at_extraction"
    prov["stamp_date"] = today
    if backfill:
        prov["stamp_commit"] = code_commit()
    md["provenance"] = without_paths(prov)
    if tex_path is not None or tex is not None or src_dir is not None:
        md["bibliography"] = bibliography(tex_path or Path("_"), tex, src_dir)
    return d
