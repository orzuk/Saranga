"""'Your paper' with an LLM: the v7 agent extraction, run on the user's own Anthropic key.

This is the extraction that built the silver corpus: the v7 prompt
(scripts/opus_extract_prompt_v7.md) given to a Claude Code agent, which runs
latex_facts.py, writes and runs its own build script, calls finalize() until the
graph validates and writes the JSON. Here the agent is the Claude Agent SDK, with
the model the user picks and the key they paste.

The paper is untrusted input, and the agent runs code, so:
  - built-in tools are limited to Read/Write/Edit/Glob/Grep/Bash/TodoWrite;
  - a PreToolUse hook confines reads to the job folder and the repo's src/, and
    writes to the job folder;
  - Bash runs in the SDK sandbox with no network access and cannot leave it;
  - the agent's config dir is inside the job folder, so no host settings,
    credentials or transcripts are used or kept;
  - the key lives only in this job's memory and the agent's environment: it is
    never written to disk, logged, or returned;
  - the server's own secrets (SMTP password, tokens) are blanked in the agent's
    environment, so a prompt-injected paper cannot print them.
Jobs run in background threads; the page polls /yours/llm/status.

Results: the viewer page is built standalone (libraries inlined), so the HTML the
user downloads works offline. If SMTP is configured (SARANGA_SMTP_HOST, _PORT,
_USER, _PASS, _FROM) the user may give an email address: a fixed-text note with a
link to the result page is sent there when the job ends (no attachments, no
paper text, so the sender cannot be used to mail arbitrary content), and the
address is dropped. Emails are rate-limited per address and per day.
"""
from __future__ import annotations

import asyncio
import datetime
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import smtplib
import subprocess
import sys
import threading
import time
from email.message import EmailMessage
from pathlib import Path

import yours

REPO = yours.REPO
SRC = REPO / "src"
PROMPT = REPO / "scripts" / "opus_extract_prompt_v7.md"
MODELS = {                      # what the page offers; the first is the default
    "claude-opus-5-5": "Claude Opus 5.5 (the silver corpus model)",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
    "claude-haiku-5-5": "Claude Haiku 5.5",
}
MAX_BUDGET_USD = 20.0
MAX_JOBS = 2                    # concurrent LLM jobs per server
JOB_TIMEOUT = 60 * 60
TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Bash", "TodoWrite"]
PLACEHOLDERS = ("BID", "TITLE", "AUTHORS", "YEAR", "TEX_SOURCE", "OUTPUT_JSON",
                "REPO", "MODEL", "EFFORT", "PROMPT_VERSION")

SMTP = {k: os.environ.get("SARANGA_SMTP_" + k.upper(), "") for k in ("host", "port", "user", "pass", "from")}
EMAIL_ENABLED = bool(SMTP["host"] and SMTP["from"])
PUBLIC_URL = os.environ.get("SARANGA_PUBLIC_URL", "https://saranga.web.app").rstrip("/")
# Results of the LLM runs are copied here when set (a folder that outlives the container, e.g. a mounted
# bucket): the last KEEP_LAST runs stay served at their /yours_pages/ links after a restart or a deploy.
KEEP_DIR = Path(os.environ["SARANGA_KEEP_DIR"]) if os.environ.get("SARANGA_KEEP_DIR") else None
KEEP_LAST = 5
MAX_EMAILS_PER_DAY = 30         # all addresses together
MAX_EMAILS_PER_ADDRESS = 3      # per address per day
_SALT = secrets.token_bytes(16)  # addresses are counted by salted hash, never stored
_SENT: list[tuple[float, str]] = []
_SECRET_ENV = re.compile(r"^SARANGA_SMTP_|PASS|TOKEN|SECRET|KEY|CREDENTIAL", re.I)
_EMAIL = re.compile(r"[^@\s]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,}")
PRIVATE = ("t0", "email")      # never returned by status()

JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()


def _inside(path: str, roots: list[Path]) -> bool:
    try:
        p = Path(path).expanduser().resolve()
    except (OSError, RuntimeError):
        return False
    return any(p == r or str(p).startswith(str(r) + os.sep) for r in roots)


def _commit() -> str:
    """The code version: git where there is a checkout, else the COMMIT file staging writes."""
    sys.path.insert(0, str(SRC))
    from provenance import code_commit                       # noqa: E402
    return code_commit(7, dirty=False)


def render_prompt(main_tex: Path, out_json: Path, paper_id: str, title: str, model: str) -> str:
    sys.path.insert(0, str(SRC))
    from schema_for_prompts import render_prompt as render   # noqa: E402
    import hashlib
    template = render(PROMPT.read_text())
    sha = hashlib.sha256(template.encode()).hexdigest()[:16]
    commit = _commit()
    values = {"BID": paper_id, "TITLE": title or "(see the source)", "AUTHORS": "(see the source)",
              "YEAR": "(see the source)", "TEX_SOURCE": str(main_tex), "OUTPUT_JSON": str(out_json),
              "REPO": str(REPO), "MODEL": model, "EFFORT": "default",
              "PROMPT_VERSION": f"v7-{sha}-{commit}"}
    text = template
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    left = [k for k in PLACEHOLDERS if "{" + k + "}" in text]
    if left:
        raise yours.YoursError(f"Prompt not fully rendered: {left}")
    return text


def _stage(job: dict, pct: int, text: str) -> None:
    job["pct"] = max(job["pct"], pct)
    job["stage"] = text


READ_PCT, COMPOSE_PCT, SAVE_PCT = 15, 30, 82     # where reading, composing and saving start on the bar


def _on_stream(job: dict, n: int) -> None:
    """Characters the agent has produced (thinking, text, the script it is writing), from the output stream.
    The long step has no tool call until its script is complete, so this is its only sign of progress:
    reading ends and composing starts once the agent writes at length without calling a tool."""
    job["chars"] = job.get("chars", 0) + n
    job["burst"] = job.get("burst", 0) + n
    if READ_PCT <= job["pct"] < SAVE_PCT and job["burst"] > 1500:
        size = job.get("compose_size") or 60000
        frac = 1 - math.exp(-job["burst"] / size)             # never reaches the end before the script is saved
        _stage(job, COMPOSE_PCT + int((SAVE_PCT - 2 - COMPOSE_PCT) * frac),
               f"Composing the graph ({max(1, round(job['burst'] / 1000))}K characters written)")


def _on_tool(job: dict, name: str, inp: dict, out_json: Path) -> None:
    """Map the agent's tool calls to progress milestones (the v7 workflow order)."""
    cmd = inp.get("command", "") if name == "Bash" else ""
    target = inp.get("file_path", "")
    job["burst"] = 0
    if name == "Read" and READ_PCT <= job["pct"] < COMPOSE_PCT and not target.endswith("facts.json"):
        job["reads"] = job.get("reads", 0) + 1                # the paper is read in a few chunks
        _stage(job, min(COMPOSE_PCT - 2, READ_PCT + 3 * job["reads"]), "Reading the paper")
    if "latex_facts.py" in cmd:
        _stage(job, 10, "Reading the LaTeX structure")
    elif name == "Read" and target.endswith("facts.json"):
        _stage(job, READ_PCT, "Reading the paper")
    elif name in ("Write", "Edit") and target.endswith(".py"):
        _stage(job, SAVE_PCT, "Saving the graph (nodes, steps, edges)")
    elif name == "Bash" and re.search(r"python3?\s+\S+\.py", cmd):
        _stage(job, 88, "Checking the graph (finalize) and fixing errors")
    elif name == "Bash" and "python" in cmd:
        _stage(job, READ_PCT, "Reading the paper")
    elif name in ("Write", "Edit") and Path(target).resolve() == out_json.resolve():
        _stage(job, 93, "Writing the JSON")
    job["actions"] += 1


async def _run_agent(job: dict, key: str, model: str, budget: float, work: Path,
                     prompt: str, out_json: Path) -> dict:
    from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, HookMatcher,
                                  ResultMessage, StreamEvent, ToolUseBlock, query)
    read_roots = [work.resolve(), SRC.resolve()]
    write_roots = [work.resolve()]

    def deny(reason):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}

    def allow():
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": "allow"}}

    async def guard(inp, tool_use_id, context):
        name, ti = inp.get("tool_name", ""), inp.get("tool_input", {}) or {}
        if name in ("Read", "Glob", "Grep"):
            path = ti.get("file_path") or ti.get("path") or str(work)
            return allow() if _inside(path, read_roots) else deny("Only the job folder and src/ can be read.")
        if name in ("Write", "Edit"):
            return allow() if _inside(ti.get("file_path", ""), write_roots) else deny("Write only inside the job folder.")
        if name == "Bash":
            return deny("Commands must run in the sandbox.") if ti.get("dangerouslyDisableSandbox") else allow()
        if name == "TodoWrite":
            return allow()
        return deny(f"{name} is not available here.")

    # The SDK starts the agent with the server's environment plus `env`, so every server
    # secret is overridden with "" here: the agent (and a prompt-injected paper) never sees it.
    env = {k: "" for k in os.environ if _SECRET_ENV.search(k)}
    env.update({"ANTHROPIC_API_KEY": key,
                "CLAUDE_CONFIG_DIR": str(work / ".agent"),  # no host settings, logins or transcripts
                "PYTHONDONTWRITEBYTECODE": "1"})
    options = ClaudeAgentOptions(
        model=model, cwd=str(work), env=env, tools=TOOLS, setting_sources=[],
        system_prompt={"type": "preset", "preset": "claude_code"},   # the harness of the in-session runs
        hooks={"PreToolUse": [HookMatcher(hooks=[guard])]},
        sandbox={"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                 "failIfUnavailable": True, "network": {"allowedDomains": []}},
        max_budget_usd=budget, max_turns=400,
        include_partial_messages=True,                       # the output stream, for progress in the long step
    )
    result = {}
    async for msg in query(prompt=prompt, options=options):
        if isinstance(msg, StreamEvent):
            ev = msg.event if isinstance(msg.event, dict) else {}
            if ev.get("type") == "content_block_delta" and not msg.parent_tool_use_id:
                d = ev.get("delta") or {}
                _on_stream(job, len(str(d.get("text") or d.get("thinking") or d.get("partial_json") or "")))
        elif isinstance(msg, AssistantMessage):
            for b in msg.content:
                if isinstance(b, ToolUseBlock):
                    _on_tool(job, b.name, b.input or {}, out_json)
        elif isinstance(msg, ResultMessage):
            result = {"subtype": msg.subtype, "is_error": msg.is_error, "turns": msg.num_turns,
                      "cost": msg.total_cost_usd, "errors": msg.errors}
    return result


def _details(job: dict, title: str, res: dict) -> dict:
    return {"paper": job["paper_id"], "title": title, "model": job["model"],
            "cost_usd": round(res["cost"], 4) if res.get("cost") is not None else None,
            "budget_usd": job["budget"], "agent_turns": res.get("turns"), "agent_actions": job["actions"],
            "minutes": round((time.time() - job["t0"]) / 60, 1),
            "nodes": job.get("n_nodes"), "edges": job.get("n_edges"),
            "prompt_version": job.get("prompt_version"),
            "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}


def keep_result(rid: str, files: list) -> bool:
    """Copy a finished run's page and JSON to KEEP_DIR and drop all but the KEEP_LAST newest runs."""
    if not KEEP_DIR:
        return False
    try:
        d = KEEP_DIR / rid
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            if Path(f).is_file():
                shutil.copyfile(f, d / Path(f).name)
        runs = sorted((x for x in KEEP_DIR.iterdir() if x.is_dir() and re.fullmatch(r"[0-9a-f]{16}", x.name)),
                      key=lambda x: max((f.stat().st_mtime for f in x.iterdir()), default=0), reverse=True)
        # (by the files' times: a mounted bucket gives folders no reliable time of their own)
        for old in runs[KEEP_LAST:]:
            shutil.rmtree(old, ignore_errors=True)
        return True
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"[yours_llm] keeping {rid} failed: {type(e).__name__}: {str(e)[:200]}\n")
        return False


def send_email(to: str, det: dict, url: str, kept: bool = False) -> None:
    """A fixed-text note with the result link: nothing the paper or the requester wrote
    (title, page, JSON) goes into the email."""
    msg = EmailMessage()
    msg["Subject"] = "Your SARANGA graph is ready"
    msg["From"], msg["To"] = SMTP["from"], to
    facts = [f"{k.replace('_', ' ')}: {det[k]}" for k in ("model", "nodes", "edges", "cost_usd", "minutes", "date")
             if det.get(k) is not None]
    msg.set_content("Your SARANGA LLM extraction has finished.\n\n" + "\n".join(facts) +
                    "\n\nOpen the graph (and download it, with its JSON) here"
                    + (f":\n{PUBLIC_URL}{url}\nThe page is kept until newer runs replace it: download it if you need it later.\n\n"
                       if kept else f" soon, the page is temporary:\n{PUBLIC_URL}{url}\n\n") +
                    "The cost was billed to your own Anthropic API key. SARANGA does not keep your email address.\n"
                    "If you did not request this, ignore this email.\n")
    port = int(SMTP["port"] or 587)
    with (smtplib.SMTP_SSL(SMTP["host"], port, timeout=60) if port == 465
          else smtplib.SMTP(SMTP["host"], port, timeout=60)) as srv:
        if port != 465:
            srv.starttls()
        if SMTP["user"]:
            srv.login(SMTP["user"], SMTP["pass"])
        srv.send_message(msg)


def _worker(job: dict, key: str, model: str, budget: float, work: Path, paper_id: str, title: str) -> None:
    out_json = work / f"{paper_id}_llm.json"
    try:
        main = yours.find_main_tex(work / "source")
        title = title or yours._title_from_tex(main) or paper_id
        prompt = render_prompt(main, out_json, paper_id, title, model)
        m = re.search(r"v7-[0-9a-f]{16}-[0-9A-Za-z]+", prompt)
        job["prompt_version"] = m.group(0) if m else None
        try:                                                 # the script the agent writes grows with the paper
            job["compose_size"] = min(max(main.stat().st_size // 2, 30000), 150000)
        except OSError:
            pass
        _stage(job, 3, "Starting the agent")
        res = asyncio.run(asyncio.wait_for(
            _run_agent(job, key, model, budget, work, prompt, out_json), JOB_TIMEOUT))
        job["cost"] = res.get("cost")
        if not out_json.is_file():
            why = {"error_max_budget_usd": f"it reached the ${budget:g} budget",
                   "error_max_turns": "it ran out of turns"}.get(res.get("subtype"), "the agent stopped early")
            raise yours.YoursError(f"No graph was written: {why}.")
        d = json.loads(out_json.read_text())
        d.setdefault("metadata", {}).update({"title": title, "paper_id": paper_id,
                                             "extractor": f"LLM agent (v7 prompt, {model})"})
        out_json.write_text(json.dumps(d))
        _stage(job, 96, "Building the viewer page")
        r = subprocess.run([sys.executable, str(yours.GRAPH_BUILD), str(out_json), "-o", str(work),
                            "--suffix", "", "--standalone"],     # libraries inlined: the download works offline
                           capture_output=True, text=True, timeout=yours.BUILD_TIMEOUT)
        page = work / f"{out_json.stem}.html"
        if r.returncode != 0 or not page.is_file():
            raise yours.YoursError("Building the page failed: " + (r.stderr or "")[-300:])
        job.update(n_nodes=len(d.get("nodes", [])), n_edges=len(d.get("edges", [])))
        det = _details(job, title, res)
        (work / f"{paper_id}_llm_details.json").write_text(json.dumps(det, indent=1))
        kept = keep_result(job["rid"], [page, out_json, work / f"{paper_id}_llm_details.json"])
        if job.get("email"):
            _stage(job, 98, "Emailing the results")
            try:
                send_email(job["email"], det, f"/yours_pages/{job['rid']}/{page.name}", kept)
                job["email_sent"] = True
            except Exception as e:                          # noqa: BLE001
                sys.stderr.write(f"[yours_llm] {job['id']} email failed: {type(e).__name__}: {str(e)[:200]}\n")
                job["email_sent"] = False
        job.update(state="done", pct=100, stage="Done", details=det, kept=kept,
                   url=f"/yours_pages/{job['rid']}/{page.name}",
                   json_url=f"/yours_pages/{job['rid']}/{out_json.name}")
    except yours.YoursError as e:
        job.update(state="error", error=str(e))
    except asyncio.TimeoutError:
        job.update(state="error", error=f"Stopped after {JOB_TIMEOUT // 60} minutes.")
    except Exception as e:                                  # noqa: BLE001
        msg = str(e)
        if key and key in msg:
            msg = msg.replace(key, "[key]")
        if re.search(r"authenticat|invalid x-api-key|401", msg, re.I):
            msg = "The API key was rejected."
        elif re.search(r"credit|billing|402", msg, re.I):
            msg = "The API key has no credit left."
        elif re.search(r"sandbox", msg, re.I):
            msg = "The command sandbox is not available on this server."
        sys.stderr.write(f"[yours_llm] {job['id']} {type(e).__name__}\n")
        job.update(state="error", error=msg[:300] or type(e).__name__)
    finally:
        shutil.rmtree(work / ".agent", ignore_errors=True)
        job["seconds"] = round(time.time() - job["t0"], 1)
        job.pop("email", None)                              # the address is not kept
        del key


def check(key: str, model: str, email: str = "") -> None:
    """Reject a malformed key, unknown model or bad email before any download."""
    if email and (not EMAIL_ENABLED or not _EMAIL.fullmatch(email)):
        raise yours.YoursError("That email address does not look right." if EMAIL_ENABLED
                               else "Email delivery is not available on this server.")
    if not re.fullmatch(r"sk-ant-[A-Za-z0-9_\-]{20,}", key or ""):
        raise yours.YoursError("Paste an Anthropic API key (it starts with sk-ant-).")
    if model not in MODELS:
        raise yours.YoursError("Unknown model.")


def start(key: str, model: str, budget: float, work: Path, rid: str, paper_id: str, title: str,
          email: str = "") -> str:
    check(key, model, email)
    budget = min(max(float(budget or 5), 0.5), MAX_BUDGET_USD)
    with _LOCK:
        running = sum(j["state"] == "running" for j in JOBS.values())
        if running >= MAX_JOBS:
            raise yours.YoursError("The server is busy with other LLM extractions; try again in a few minutes.")
        if email:
            now = time.time()
            _SENT[:] = [s for s in _SENT if now - s[0] < 86400]
            h = hashlib.sha256(_SALT + email.strip().lower().encode()).hexdigest()
            if (len(_SENT) >= MAX_EMAILS_PER_DAY
                    or sum(a == h for _, a in _SENT) >= MAX_EMAILS_PER_ADDRESS):
                raise yours.YoursError("Too many result emails today; leave the email box empty "
                                       "and download the results from the page.")
            _SENT.append((now, h))
        jid = secrets.token_hex(8)
        job = {"id": jid, "rid": rid, "state": "running", "pct": 1, "stage": "Queued", "actions": 0,
               "model": model, "budget": budget, "t0": time.time(), "paper_id": paper_id,
               "email": email or None}
        JOBS[jid] = job
    threading.Thread(target=_worker, args=(job, key, model, budget, work, paper_id, title), daemon=True).start()
    return jid


def status(jid: str) -> dict | None:
    job = JOBS.get(jid)
    if not job:
        return None
    out = {k: v for k, v in job.items() if k not in PRIVATE}
    out["emailing"] = bool(job.get("email")) or "email_sent" in job
    out["elapsed"] = round(time.time() - job["t0"])
    return out
