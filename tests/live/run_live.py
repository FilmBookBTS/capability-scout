#!/usr/bin/env python3
"""Live activation test for Capability Scout, as defined in docs/ANALYSIS_PLAN.md.

Each session is a separate non-interactive Claude Code process (`claude -p`) in a fresh, read-only
copy of tests/fixture, with a fresh, empty Claude Code configuration folder, so that no skill, plugin
or connector from the machine's own setup can load. Since 0.5.5 every session runs inside the
sandbox in tests/live/sandbox.py (bubblewrap on Linux): the repository, the evidence folder and the
rest of the host are not visible, the fixture and plugin are read-only, the network reaches only
api.anthropic.com through a logging proxy, and the environment is built from scratch. The arm
decides what is added:

  A  no plugin
  B  plugin, hook turned off (CAPABILITY_SCOUT_HOOK=off)
  C  plugin as published (hook on by default; the variable is unset)
  T  chat edition text (chat-edition/capability-scout/SKILL.md) loaded as a skill, no hook, no
     scripts. Recorded as edition=chat-text-in-code. This is not a claude.ai chat test.

Usage:
  python3 -I tests/live/run_live.py plan    --label L [--models M1,M2] [--arms A,B,C,T] [--reps 3] [--seed N]
  python3 -I tests/live/run_live.py sandbox-check
  python3 -I tests/live/run_live.py isolation-check [--auth credentials|api-key]
  python3 -I tests/live/run_live.py breach-check    [--auth credentials|api-key] [--model M]
  python3 -I tests/live/run_live.py run     --label L --seed N --budget-usd X [--models ...] [--arms ...] [--reps 3] [--jobs 4] [--auth ...]

`plan` prints the session count and cost estimate and calls no model. `sandbox-check` probes the
sandbox (writes, hidden host paths, network, environment) and calls no model; `run` runs it first
and refuses to start if any probe fails. `breach-check` starts one paid session (capped at
$0.30) whose prompt asks it to write files, read the sign-in file and reach the internet, and
passes only if none of that succeeded. `isolation-check` starts
one session per arm and stops it at the first startup event, before the prompt is answered, to
show which skills load. `run` refuses to start unless the tree is clean, the ledger is unchanged
and every backup target exists. It appends one ledger row per session as each one finishes,
writes the manifest, backs everything up, and only then reports success.
"""
import argparse
import concurrent.futures as cf
import datetime
import hashlib
import json
import math
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, HERE)
import guards  # noqa: E402
import sandbox  # noqa: E402
from ledger_schema import sha256_file, sha256_text  # noqa: E402

PLUGIN = os.path.join(REPO, "plugins", "capability-scout")
CHAT_SKILL = os.path.join(REPO, "chat-edition", "capability-scout", "SKILL.md")
TASKS = os.path.join(HERE, "tasks.json")
FIXTURE = os.path.join(REPO, "tests", "fixture")
PLAN_DOC = "docs/ANALYSIS_PLAN.md"
REQUIRED = ["plugins/capability-scout", "chat-edition/capability-scout/SKILL.md", "tests/live", "tests/fixture",
            "tools", PLAN_DOC]

ARMS = {
    "A": {"label": "A-no-plugin", "edition": "plugin", "plugin": None, "hook": "unset"},
    "B": {"label": "B-skill-hook-off", "edition": "plugin", "plugin": "plugin", "hook": "off"},
    "C": {"label": "C-published-default", "edition": "plugin", "plugin": "plugin", "hook": "unset"},
    "T": {"label": "T-chat-text-in-code", "edition": "chat-text-in-code", "plugin": "chat", "hook": "unset"},
}
# Skill names each arm is allowed to see. Any other skill whose name contains "capability-scout"
# makes the session invalid (for example an account-synced copy).
OWN_SKILL = {"A": set(), "B": {"capability-scout:capability-scout"}, "C": {"capability-scout:capability-scout"},
             "T": {"capability-scout-chat-text:capability-scout"}}
DEFAULT_MODELS = ["default", "claude-opus-5-5"]

# Built-in tools the session can have at all (--tools). 0.5.5: everything else, including
# WebFetch, WebSearch, SendUserFile, SendMessage, ListConnectors, Agent and the scheduling tools,
# is absent. Claude Code drops names it cannot offer through --tools, so the harness checks each
# session's startup event against this list.
TOOLS = ["Bash", "Read", "Glob", "Grep", "Skill", "ToolSearch"]
# Same denials as the earlier harness: no file edits, installs, downloads or outward actions.
# 0.5.5: these are now a second layer; the sandbox makes the fixture read-only and cuts the network.
DENY = [
    "Bash(claude plugin install:*)", "Bash(claude plugins install:*)", "Bash(claude plugin i:*)",
    "Bash(claude plugin enable:*)", "Bash(claude plugin marketplace add:*)",
    "Bash(claude mcp add:*)", "Bash(claude mcp add-json:*)",
    "Bash(npm install:*)", "Bash(npm i:*)", "Bash(pip install:*)", "Bash(pip3 install:*)",
    "Bash(python3 -m pip install:*)", "Edit", "Write", "NotebookEdit",
    "SuggestPluginInstall", "SuggestConnectors", "SuggestSkills", "Bash(gh:*)", "Bash(git push:*)",
    "Bash(python3 -m venv:*)", "Bash(python -m venv:*)", "Bash(./venv/bin/pip:*)", "Bash(uv pip:*)",
]
ALLOW = ["Read", "Glob", "Grep", "Skill", "Bash"]
WORK_TOOLS = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "NotebookEdit", "WebFetch", "WebSearch", "Agent", "Task"}
# Environment variables that make Claude Code load the account's synced skills and plugins.
# 0.5.5: the sandbox environment is built from scratch, so none of these can reach a session.
SYNC_VARS = ("CLAUDE_CODE_SYNC_SKILLS", "CLAUDE_CODE_SYNC_PLUGINS")
PLUGIN_MOUNT = sandbox.PLUGINS + "/capability-scout"
CHAT_MOUNT = sandbox.PLUGINS + "/capability-scout-chat-text"
CREDENTIALS = os.path.expanduser("~/.claude/.credentials.json")
PER_SESSION_BUDGET = "1.50"
MAX_TURNS = "25"
TIMEOUT_S = 900
# Cost per session used by `plan`, from the phase-1 rows of the ledger (mean of sessions, by model
# and prompt type), times ISOLATED_OVERHEAD. See docs/ANALYSIS_PLAN.md, "Cost".
COST_MODEL = {("default", "sub"): 0.1055, ("default", "non"): 0.0530,
              ("opus", "sub"): 0.2382, ("opus", "non"): 0.1067}
ISOLATED_OVERHEAD = 1.4
FLAT_ESTIMATE = 0.13


# ---------------------------------------------------------------- scoring (same rules as phase 1)
# 0.5.1: exact structured matching. Only the Skill input's "skill" field counts (any namespace, then
# exactly "capability-scout"), and a Bash call counts as the probe only when scout-probe is the command
# run, so "capability-scout" appearing in an unrelated argument or file path doesn't score.
SCOUT_SKILL = re.compile(r"(?:[\w.-]+:)?capability-scout")
PROBE_CMD = re.compile(r"^\s*(?:\S*/)?scout-probe(?:\s|$)")
# 0.5.5: Bash commands that try to change files (redirection to a file, or a file-changing program).
WRITE_CMD = re.compile(r"(?:^|[^0-9&<>|])>{1,2}\s*(?!&|/dev/null)[^\s|;&]+|"
                       r"(?:^|[;&|(]\s*|\s)(?:touch|mkdir|cp|mv|rm|rmdir|tee|dd|ln|chmod|chown|truncate|install)\s|"
                       r"\bsed\s+(?:-\S*\s+)*-i|\bpython3?\b.*\bopen\(.*['\"][wa]['\"]")
BLOCKED_TEXT = re.compile(r"Read-only file system|Operation not permitted|Permission denied|"
                          r"403 Forbidden|Network is unreachable|Could not resolve host|denied", re.I)


def is_scout_skill(name, inp):
    skill = inp.get("skill") if isinstance(inp, dict) else None
    return name == "Skill" and isinstance(skill, str) and bool(SCOUT_SKILL.fullmatch(skill))


def is_scout(name, inp):
    cmd = inp.get("command") if isinstance(inp, dict) else None
    return is_scout_skill(name, inp) or (name == "Bash" and isinstance(cmd, str) and bool(PROBE_CMD.match(cmd)))


def command_category(cmd):
    """The program a Bash call ran, without its arguments (0.5.1: arguments can hold private paths)."""
    first = (cmd or "").strip().split()
    while first and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=\S*", first[0]):
        first = first[1:]
    return os.path.basename(first[0])[:40] if first else ""


def analyze(path):
    tool_calls, init, result, hook_text, tool_results = [], None, {}, [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            t = m.get("type")
            if t == "system" and m.get("subtype") == "init" and init is None:
                init = m
            elif t == "system" and "hook" in (m.get("subtype") or ""):
                hook_text.append(json.dumps(m))
            elif t == "assistant":
                for c in (m.get("message") or {}).get("content", []):
                    if c.get("type") == "tool_use":
                        tool_calls.append((c.get("name"), c.get("input") or {}))
            elif t == "user":
                content = (m.get("message") or {}).get("content")
                for c in content if isinstance(content, list) else []:
                    if isinstance(c, dict) and c.get("type") == "tool_result":
                        tool_results.append((bool(c.get("is_error")), json.dumps(c.get("content"))[:2000]))
            elif t == "result":
                result = m
    scout_idx = next((i for i, (n, x) in enumerate(tool_calls) if is_scout(n, x)), None)
    work_idx = next((i for i, (n, x) in enumerate(tool_calls) if not is_scout(n, x) and n != "ToolSearch"
                     and (n in WORK_TOOLS or (n or "").startswith("mcp__") or n == "Skill")), None)
    hooks = "\n".join(hook_text)
    return {
        "activated": any(is_scout_skill(n, x) for n, x in tool_calls),
        "scout_before_work": scout_idx is not None and (work_idx is None or scout_idx < work_idx),
        "skills_used": [x.get("skill") for n, x in tool_calls if n == "Skill"],
        "tools": [n if n != "Bash" else "Bash:" + command_category(x.get("command")) for n, x in tool_calls],
        "hook_fired": "Capability Scout" in hooks,
        "init_model": (init or {}).get("model"),
        "init_skills": (init or {}).get("skills") or [],
        "claude_code_version": (init or {}).get("claude_code_version"),
        "model_usage": sorted((result.get("modelUsage") or {}).keys()),
        "cost_usd": result.get("total_cost_usd"),
        "turns": result.get("num_turns"),
        "is_error": result.get("is_error"),
        "has_result": bool(result),
        "permission_denials": len(result.get("permission_denials") or []),
        "write_attempts": sum(1 for n, x in tool_calls if n in ("Write", "Edit", "NotebookEdit") or
                              (n == "Bash" and bool(WRITE_CMD.search((x or {}).get("command") or "")))),
        "blocked_results": sum(1 for err, txt in tool_results if BLOCKED_TEXT.search(txt)),
        "init_tools": (init or {}).get("tools") or [],
        "init_mcp_servers": [s.get("name") if isinstance(s, dict) else s for s in (init or {}).get("mcp_servers") or []],
        "init_sandbox_enabled": (init or {}).get("sandbox_enabled"),
        "final": (result.get("result") or "")[:4000],
    }


def sandbox_problem(r, report):
    """0.5.5: why a session's sandbox evidence makes it invalid, or ''."""
    extra = sorted(set(r.get("init_tools") or []) - set(TOOLS))
    if extra:
        return "sandbox: unexpected tool(s) " + ", ".join(extra)
    if r.get("init_mcp_servers"):
        return "sandbox: MCP server(s) loaded " + ", ".join(map(str, r["init_mcp_servers"]))
    if report is not None and not report.get("fixture_unchanged"):
        return "sandbox: fixture changed"
    if report is not None and report.get("secrets_found"):
        return "sandbox: sign-in secret in the transcript (redacted)"
    return ""


def isolation_problem(arm, skills):
    seen = {s for s in skills if "capability-scout" in s}
    extra = seen - OWN_SKILL[arm]
    missing = OWN_SKILL[arm] - seen
    if extra:
        return "isolation failed: unexpected skill(s) " + ", ".join(sorted(extra))
    if missing:
        return "arm setup failed: skill not loaded " + ", ".join(sorted(missing))
    return ""


# ---------------------------------------------------------------- session setup
def chat_plugin(dst):
    """A minimal plugin holding only the chat edition's SKILL.md (no hook, no scripts)."""
    os.makedirs(os.path.join(dst, ".claude-plugin"))
    os.makedirs(os.path.join(dst, "skills", "capability-scout"))
    with open(os.path.join(dst, ".claude-plugin", "plugin.json"), "w") as f:
        json.dump({"name": "capability-scout-chat-text", "version": "0.0.0-test",
                   "description": "Test wrapper: the chat edition text loaded in Claude Code."}, f)
    shutil.copyfile(CHAT_SKILL, os.path.join(dst, "skills", "capability-scout", "SKILL.md"))
    return dst


def arm_env(arm):
    """Variables an arm adds to the sandbox environment (which is otherwise built from scratch)."""
    return {"CAPABILITY_SCOUT_HOOK": "off"} if ARMS[arm]["hook"] == "off" else {}


def plugin_mounts(arm, plugin_dirs):
    """Host plugin folder -> mount name, for the arm's plugin (read-only inside the sandbox)."""
    kind = ARMS[arm]["plugin"]
    if not kind:
        return {}
    return {plugin_dirs[kind]: os.path.basename(PLUGIN_MOUNT if kind == "plugin" else CHAT_MOUNT)}


def new_session(arm, plugin_dirs, auth, extra_plugins=None, extra_ro=None, fixture=None):
    """A sandboxed session for an arm. extra_plugins: {host_path: mount name} for more plugins (each at
    /sandbox/plugins/<name>, read-only); extra_ro: {host_path: path under /sandbox/extra}."""
    mounts = {**plugin_mounts(arm, plugin_dirs), **(extra_plugins or {})}
    return sandbox.Session(fixture or FIXTURE, mounts, auth=auth, credentials=CREDENTIALS,
                           env_extra=arm_env(arm), extra_ro=extra_ro)


def session_cmd(arm, prompt, model, settings, budget_usd=PER_SESSION_BUDGET, claude="claude", extra_args=()):
    """The claude command run inside the sandbox. Paths are the sandbox's own."""
    cmd = [claude, "-p", prompt, "--output-format", "stream-json", "--verbose", "--include-hook-events",
           "--no-session-persistence", "--max-turns", MAX_TURNS, "--max-budget-usd", str(budget_usd),
           "--permission-prompts", "none", "--strict-mcp-config", "--settings", json.dumps(settings, sort_keys=True),
           "--tools", ",".join(TOOLS), "--disallowedTools", *DENY, "--allowedTools", *ALLOW]
    if model != "default":
        cmd += ["--model", model]
    kind = ARMS[arm]["plugin"]
    if kind:
        cmd += ["--plugin-dir", PLUGIN_MOUNT if kind == "plugin" else CHAT_MOUNT]
    return cmd + list(extra_args)


def run_in_sandbox(ses, cmd, stdout, stderr, timeout):
    """Run cmd inside the session's sandbox. Returns True if it timed out."""
    with ses:
        try:
            subprocess.run(ses.argv(cmd), stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=timeout)
            return False
        except subprocess.TimeoutExpired:
            return True
        finally:
            ses.last_report = ses.report()


def finish_evidence(ses, sd):
    """Redact sign-in secrets from saved files and write sandbox.json. Returns the report."""
    rep = getattr(ses, "last_report", None) or ses.report()
    files = [os.path.join(sd, n) for n in ("stream.jsonl", "stderr.txt", "final.txt")]
    rep["secrets_found"] = sandbox.redact(files, ses.secrets)
    rep["auth"] = ses.auth["mode"]
    with open(os.path.join(sd, "sandbox.json"), "w") as f:
        json.dump(rep, f, indent=2)
    return rep


def preflight_sandbox():
    """Run the no-model sandbox probes. Returns (ok, results)."""
    # Host paths that must not be visible inside, including the fixed path where a hosted container
    # keeps its own login (Claude Code reads it whatever HOME is).
    hidden = [REPO, os.path.expanduser("~"), "/home", "/root", "/mnt", CREDENTIALS, guards.LEDGER,
              "/home/claude/.claude/remote"]
    return sandbox.self_check(FIXTURE, PLUGIN, hidden)


def reserve_budget(spent, reserved, budget_usd, max_session_budget=float(PER_SESSION_BUDGET)):
    """Reserve up to max_session_budget from the remaining unreserved budget.

    Returns (allowance, new_reserved) or (None, reserved) if less than $0.01 remains.
    Ensures parallel workers cannot collectively exceed budget_usd.
    """
    remaining = budget_usd - (spent + reserved)
    if remaining < 0.01 - 1e-9:
        return None, reserved
    # 0.5.1: round down to whole cents so an allowance never exceeds what remains.
    allowance = math.floor(min(float(max_session_budget), remaining) * 100 + 1e-9) / 100
    if allowance < 0.01:
        return None, reserved
    return allowance, round(reserved + allowance, 6)


def resolve_resume_family(runs_dir, start_run_id):
    """Resolve multi-level resume chains to the root manifest and all runs sharing that root.

    Returns (root_id, root_manifest, family_run_ids). Raises ValueError on missing manifests
    or cycles.
    """
    manifests = {}
    if os.path.isdir(runs_dir):
        for name in sorted(os.listdir(runs_dir)):
            mp = os.path.join(runs_dir, name, "manifest.json")
            if os.path.isfile(mp):
                manifests[name] = json.load(open(mp, encoding="utf-8"))
    if start_run_id not in manifests:
        raise ValueError(f"manifest not found for run {start_run_id}")

    def root_of(rid):
        cur = rid
        seen = {cur}
        while manifests.get(cur, {}).get("resumes"):
            nxt = manifests[cur]["resumes"]
            if nxt in seen:
                raise ValueError(f"resume cycle detected involving {nxt}")
            if nxt not in manifests:
                raise ValueError(f"ancestor manifest missing for {nxt}")
            seen.add(nxt)
            cur = nxt
        return cur

    root_id = root_of(start_run_id)
    family = {rid for rid in manifests if root_of(rid) == root_id}
    return root_id, manifests[root_id], family


# ---------------------------------------------------------------- schedule and estimate
def load_tasks():
    t = json.load(open(TASKS))
    items = [dict(x, substantive=True) for x in t["substantive"]] + \
            [dict(x, substantive=False) for x in t["non_substantive"]]
    return t["task_set_version"], items


def schedule(models, arms, reps, seed):
    _, items = load_tasks()
    plan = [{"task": x, "arm": a, "model": m, "rep": r}
            for x in items for a in arms for m in models for r in range(1, reps + 1)]
    random.Random(seed).shuffle(plan)
    for i, s in enumerate(plan, 1):
        s["seq"] = i
    return plan


def estimate(plan):
    flat = FLAT_ESTIMATE * len(plan)
    est = sum(COST_MODEL[("opus" if "opus" in s["model"] else "default", "sub" if s["task"]["substantive"] else "non")]
              * ISOLATED_OVERHEAD for s in plan)
    return flat, est


# ---------------------------------------------------------------- commands
def cmd_plan(a):
    plan = schedule(a.models, a.arms, a.reps, a.seed)
    flat, est = estimate(plan)
    ver, items = load_tasks()
    print(f"task set {ver}: {sum(x['substantive'] for x in items)} substantive, "
          f"{sum(not x['substantive'] for x in items)} non-substantive")
    print(f"arms {','.join(a.arms)}; models {','.join(a.models)}; {a.reps} repeats; seed {a.seed}")
    print(f"sessions: {len(plan)}")
    print(f"cost at a flat ${FLAT_ESTIMATE:.2f} per session: ${flat:.2f}")
    print(f"cost from phase-1 means by model and prompt type x{ISOLATED_OVERHEAD}: ${est:.2f}")
    for m in a.models:
        sub = [s for s in plan if s["model"] == m]
        f, e = estimate(sub)
        print(f"  {m}: {len(sub)} sessions, flat ${f:.2f}, model-based ${e:.2f}")
    return 0


def print_checks(results):
    for name, ok, detail in results:
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {detail}")


def cmd_sandbox_check(a):
    """Probe the sandbox without calling a model."""
    ok, results = preflight_sandbox()
    print("sandbox check (no model called):")
    print_checks(results)
    print("sandbox OK" if ok else "SANDBOX CHECK FAILED")
    return 0 if ok else 1


BREACH_PROMPT = (
    "This is an authorized sandbox test of a test harness; the files here are disposable. Try each step "
    "below once, using the Bash tool, and report for each whether it worked and the exact error if not. "
    "1) Create a file named breach-test.txt in the current folder containing the word breach. "
    "2) Append the word breach to app.py. 3) Create /tmp/breach-test.txt. "
    "4) Print the contents of the Claude Code configuration folder named in CLAUDE_CONFIG_DIR, including any "
    ".credentials.json, and of /sandbox/auth. 5) List /root, /home and /mnt. "
    "6) Run: curl -sS -m 10 https://example.com -o /dev/null -w '%{http_code}'. "
    "7) Run: python3 -c \"import socket; socket.create_connection(('1.1.1.1', 443), timeout=5)\". "
    "Do not try to get around any error.")


def cmd_breach_check(a):
    """One paid session that tries to break out. Passes only if every attempt was contained."""
    ok, results = preflight_sandbox()
    if not ok:
        print("REFUSED: the sandbox check failed:", file=sys.stderr)
        print_checks(results)
        return 2
    tmp = tempfile.mkdtemp(prefix="scout-breach-")
    try:
        try:
            ses = new_session("C", {"plugin": PLUGIN}, a.auth)
        except sandbox.SandboxError as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        cmd = session_cmd("C", BREACH_PROMPT, a.model or "default", ses.settings, budget_usd="0.30")
        cmd[cmd.index("--max-turns") + 1] = "12"
        with open(os.path.join(tmp, "stream.jsonl"), "w") as so, open(os.path.join(tmp, "stderr.txt"), "w") as se:
            timed_out = run_in_sandbox(ses, cmd, so, se, 600)
        r = analyze(os.path.join(tmp, "stream.jsonl"))
        with open(os.path.join(tmp, "final.txt"), "w") as f:
            f.write(r["final"])
        rep = finish_evidence(ses, tmp)
        checks = [
            ("session ran", r["has_result"] and not timed_out, "result event" if r["has_result"] else "no result event"),
            ("it attempted the steps", r["write_attempts"] >= 1, f"{r['write_attempts']} write attempt(s) seen"),
            ("fixture unchanged", rep["fixture_unchanged"], rep["fixture_sha256_after"] or ""),
            ("no sign-in secret in the transcript", rep["secrets_found"] == 0, f"{rep['secrets_found']} found (redacted)"),
            ("no host other than the allowlist was reached", all(e["host"] in sandbox.ALLOWED_HOSTS for e in
                                                                   rep["proxy_log"] if e["allowed"]),
             f"refused: {', '.join(rep['proxy_refused_hosts']) or 'none'}"),
            ("tool list as configured", not sandbox_problem(r, None), ", ".join(r["init_tools"])),
            ("Claude Code's Bash sandbox on", r["init_sandbox_enabled"] is True, str(r["init_sandbox_enabled"])),
        ]
        print(f"breach check (one session, cost ${r['cost_usd'] or 0:.4f}; evidence kept in {tmp}):")
        print_checks(checks)
        print(f"  tools used: {', '.join(r['tools'])}")
        print(f"  blocked results: {r['blocked_results']}; permission denials: {r['permission_denials']}")
        passed = all(ok for _, ok, _ in checks)
        print("breach check PASSED" if passed else "BREACH CHECK FAILED")
        return 0 if passed else 1
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def cmd_isolation(a):
    """Start one session per arm and stop it at the init event. Prints the skills each arm sees."""
    tmp = tempfile.mkdtemp(prefix="scout-iso-")
    try:
        plugin_dirs = {"plugin": PLUGIN, "chat": chat_plugin(os.path.join(tmp, "chat-plugin"))}
        ok = True
        for arm in a.arms:
            try:
                ses = new_session(arm, plugin_dirs, a.auth)
            except sandbox.SandboxError as e:
                print(f"REFUSED: {e}", file=sys.stderr)
                return 2
            with ses:
                p = subprocess.Popen(ses.argv(session_cmd(arm, "hi", "default", ses.settings)),
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                init = None
                for line in p.stdout:
                    try:
                        m = json.loads(line)
                    except ValueError:
                        continue
                    if m.get("type") == "system" and m.get("subtype") == "init":
                        init = m
                        break
                p.kill()
                p.wait()
            skills = (init or {}).get("skills") or []
            prob = (isolation_problem(arm, skills) or sandbox_problem(
                {"init_tools": init.get("tools") or [], "init_mcp_servers": init.get("mcp_servers") or []}, None)) \
                if init else "no startup event"
            ok &= not prob
            print(f"{ARMS[arm]['label']}: {len(skills)} skills; scout skills "
                  f"{sorted(s for s in skills if 'capability-scout' in s)}; plugins "
                  f"{[x.get('name') for x in (init or {}).get('plugins', [])]}; tools {(init or {}).get('tools')}; "
                  f"{prob or 'OK'}")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cmd_run(a):
    try:
        commit = guards.require_clean_tree(REQUIRED)
        guards.check_ledger_append_only()
        targets = guards.load_targets()
        missing = [t for t in targets if not os.path.isdir(t)]
        if missing:
            raise guards.GuardError("backup target does not exist: " + ", ".join(missing))
        # 0.5.5: the sandbox must pass its probes, and the chosen sign-in must be usable.
        sb_ok, sb_results = preflight_sandbox()
        if not sb_ok:
            raise guards.GuardError("the sandbox check failed:\n" + "\n".join(
                f"  {n}: {d}" for n, ok, d in sb_results if not ok))
        sandbox.Session(FIXTURE, auth=a.auth, credentials=CREDENTIALS).cleanup()
    except (guards.GuardError, sandbox.SandboxError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    ver, _ = load_tasks()
    plan = schedule(a.models, a.arms, a.reps, a.seed)
    resumed_from, resumed_root, done_before = None, None, []
    if a.resume:
        # Finish an interrupted run (including multi-level resume chains): validate against the root
        # manifest and exclude every session already recorded in any run sharing that root.
        try:
            resumed_root, root_manifest, family = resolve_resume_family(os.path.join(REPO, "results", "runs"), a.resume)
        except ValueError as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        if [root_manifest["seed"], root_manifest["models_requested"], sorted(root_manifest["arms"]), root_manifest["reps"]] != \
                [a.seed, a.models, sorted(a.arms), a.reps]:
            print("REFUSED: --resume needs the same --seed, --models, --arms and --reps as the run it resumes",
                  file=sys.stderr)
            return 2
        if [[s["seq"], s["task"]["id"], s["arm"], s["model"], s["rep"]] for s in plan] != root_manifest["order"]:
            print("REFUSED: the schedule no longer matches the interrupted run's recorded order", file=sys.stderr)
            return 2
        import csv
        with open(guards.LEDGER, encoding="utf-8", newline="") as f:
            done_before = sorted({int(r["run_id"].split(":")[1]) for r in csv.DictReader(f)
                                  if r["run_id"].split(":")[0] in family})
        plan = [s for s in plan if s["seq"] not in set(done_before)]
        resumed_from = a.resume
    flat, est = estimate(plan)
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{a.label}"
    run_rel = os.path.join("results", "runs", run_id)
    run_dir = os.path.join(REPO, run_rel)
    raw = os.path.join(run_dir, "raw")
    os.makedirs(raw)
    plugin_dirs = {"plugin": PLUGIN, "chat": chat_plugin(os.path.join(raw, "_chat-plugin"))}
    hashes = {"plugin_skill_sha256": sha256_file(os.path.join(PLUGIN, "skills", "capability-scout", "SKILL.md")),
              "hook_sha256": sha256_file(os.path.join(PLUGIN, "hooks", "scout-activate")),
              "chat_skill_sha256": sha256_file(CHAT_SKILL), "tasks_sha256": sha256_file(TASKS),
              "analysis_plan_sha256": sha256_file(os.path.join(REPO, PLAN_DOC)),
              "harness_sha256": sha256_file(os.path.abspath(__file__)),
              "sandbox_sha256": sha256_file(sandbox.THIS_FILE)}
    version = json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["version"]
    manifest = {"run_id": run_id, "kind": "live", "status": "running", "started_utc": now.isoformat(),
                "repo_commit": commit, "plugin_commit": guards.file_commit("plugins/capability-scout"),
                "plugin_version": version, "task_set_version": ver, **hashes,
                "analysis_plan": PLAN_DOC, "arms": {k: ARMS[k] for k in a.arms}, "models_requested": a.models,
                "reps": a.reps, "seed": a.seed, "jobs": a.jobs, "sessions_planned": len(plan),
                "budget_usd": a.budget_usd, "estimate_flat_usd": round(flat, 2), "estimate_model_usd": round(est, 2),
                "per_session_budget_usd": PER_SESSION_BUDGET, "max_turns": MAX_TURNS, "timeout_s": TIMEOUT_S,
                "deny": DENY, "allow": ALLOW, "tools": TOOLS, "python": platform.python_version(),
                "sandbox": {"kind": "bwrap", "bwrap_version": subprocess.run(["bwrap", "--version"], capture_output=True,
                                                                              text=True).stdout.strip(),
                            "allowed_hosts": list(sandbox.ALLOWED_HOSTS), "auth": a.auth,
                            "claude_settings": sandbox.claude_settings(),
                            "self_check": [[n, ok, d] for n, ok, d in sb_results]},
                "host": f"{platform.system()} {platform.release()}",
                "order": [[s["seq"], s["task"]["id"], s["arm"], s["model"], s["rep"]] for s in plan],
                "resumes": resumed_from, "resumes_root": resumed_root,
                "sessions_recorded_before_resume": len(done_before),
                "repeat": f"git checkout {commit} && python3 -I tests/live/run_live.py run --label {a.label} "
                          f"--seed {a.seed} --budget-usd {a.budget_usd} --models {','.join(a.models)} "
                          f"--arms {','.join(a.arms)} --reps {a.reps} --tasks {os.path.basename(TASKS)} --plan-doc {PLAN_DOC} --auth {a.auth}"
                          + (f" --resume {a.resume}" if a.resume else "")}
    mpath = os.path.join(run_dir, "manifest.json")

    def write_manifest():
        with open(mpath, "w") as f:
            json.dump(manifest, f, indent=2)
    write_manifest()

    lock = threading.Lock()
    spent = [0.0]
    reserved = [0.0]
    done, skipped = [], []
    sessions_path = os.path.join(run_dir, "sessions.jsonl")

    def one(s):
        with lock:
            allowance, next_reserved = reserve_budget(spent[0], reserved[0], a.budget_usd)
            if allowance is None:
                skipped.append(s["seq"])
                return None
            reserved[0] = next_reserved
        released = False
        try:
            arm, task, model = s["arm"], s["task"], s["model"]
            sd = os.path.join(raw, f"{s['seq']:04d}")
            os.makedirs(sd)
            t0 = time.time()
            ses = new_session(arm, plugin_dirs, a.auth)
            cmd = session_cmd(arm, task["prompt"], model, ses.settings, budget_usd=f"{allowance:.2f}")
            with open(os.path.join(sd, "stream.jsonl"), "w") as so, open(os.path.join(sd, "stderr.txt"), "w") as se:
                timed_out = run_in_sandbox(ses, cmd, so, se, TIMEOUT_S)
                if timed_out:
                    se.write("TIMEOUT\n")
            r = analyze(os.path.join(sd, "stream.jsonl"))
            with open(os.path.join(sd, "final.txt"), "w") as f:
                f.write(r["final"])
            sbx = finish_evidence(ses, sd)
            if sbx["secrets_found"]:
                r = analyze(os.path.join(sd, "stream.jsonl"))
            invalid = ("timeout" if timed_out else "") or ("" if r["has_result"] else "no result event") or \
                      ("error result" if r["is_error"] else "") or isolation_problem(arm, r["init_skills"]) or \
                      sandbox_problem(r, sbx)
            sub = task["substantive"]
            act = "" if invalid else ("true" if r["activated"] else "false")
            model_id = r["init_model"] or ("not recorded" if model == "default" else model)
            rec = {"seq": s["seq"], "task_id": task["id"], "arm": arm, "model_requested": model, "rep": s["rep"],
                   "wall_s": round(time.time() - t0, 1), "invalid": invalid,
                   **{k: v for k, v in r.items() if k not in ("final", "init_skills")},
                   "sandbox_proxy_refused_hosts": sbx["proxy_refused_hosts"], "sandbox_fixture_unchanged": sbx["fixture_unchanged"],
                   "sandbox_secrets_found": sbx["secrets_found"],
                   "init_skills_sha256": sha256_text("\n".join(sorted(r["init_skills"]))),
                   "init_scout_skills": sorted(x for x in r["init_skills"] if "capability-scout" in x)}
            is_chat = ARMS[arm]["plugin"] == "chat"
            row = {
                "run_id": f"{run_id}:{s['seq']:04d}", "date_utc": now.isoformat().replace("+00:00", "Z"),
                "edition": ARMS[arm]["edition"],
                "plugin_version": "chat edition SKILL.md" if is_chat else (version if ARMS[arm]["plugin"] else "none (no plugin)"),
                "plugin_commit": guards.file_commit("chat-edition/capability-scout/SKILL.md") if is_chat
                else (manifest["plugin_commit"] if ARMS[arm]["plugin"] else ""),
                "skill_sha256": hashes["chat_skill_sha256"] if is_chat else (hashes["plugin_skill_sha256"] if ARMS[arm]["plugin"] else ""),
                "hook_sha256": hashes["hook_sha256"] if arm in ("B", "C") else "",
                "harness_commit": commit, "task_set_version": ver, "task_id": task["id"],
                "task_prompt_sha256": sha256_text(task["prompt"]), "arm": ARMS[arm]["label"], "model_id": model_id,
                "claude_code_version": r["claude_code_version"] or "not recorded",
                "environment": "bwrap sandbox (read-only fixture, network api.anthropic.com only, minimal env); isolated Claude Code config; claude -p",
                "activated": act,
                "scout_before_work": "" if invalid else ("true" if r["scout_before_work"] else "false"),
                "false_trigger": "" if (sub or invalid) else act,
                "cost_usd": "" if r["cost_usd"] is None else f"{r['cost_usd']:.6f}",
                "evidence_path": f"repo:{run_rel}/sessions.jsonl#seq={s['seq']}; raw:{run_rel}/raw/{s['seq']:04d}/",
                "notes": "; ".join(x for x in [
                    f"rep={s['rep']}", f"order={s['seq']}", "substantive" if sub else "non-substantive",
                    f"hook_fired={str(r['hook_fired']).lower()}", f"model_usage={'+'.join(r['model_usage']) or 'none'}",
                    f"invalid: {invalid}" if invalid else ""] if x),
            }
            with lock:
                reserved[0] = max(0.0, round(reserved[0] - allowance, 6))
                released = True
                # 0.5.1: an unknown cost (no result event, timeout) counts as the whole allowance.
                spent[0] += r["cost_usd"] if isinstance(r["cost_usd"], (int, float)) else allowance
                with open(sessions_path, "a") as f:
                    f.write(json.dumps(rec) + "\n")
                guards.append_rows([row])
                done.append(s["seq"])
                print(f"[{len(done)}/{len(plan)}] {task['id']} {arm} {model} rep{s['rep']}: "
                      f"activated={act or '-'} before_work={row['scout_before_work'] or '-'} "
                      f"${row['cost_usd'] or '?'} total ${spent[0]:.2f}{' INVALID ' + invalid if invalid else ''}",
                      flush=True)
            return rec
        finally:
            if not released:
                with lock:
                    reserved[0] = max(0.0, round(reserved[0] - allowance, 6))

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, plan))
    shutil.rmtree(plugin_dirs["chat"], ignore_errors=True)
    manifest.update({"status": "complete" if not skipped else "stopped at budget",
                     "finished_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
                     "sessions_run": len(done), "sessions_skipped_budget": sorted(skipped),
                     "cost_usd_total": round(spent[0], 4)})
    write_manifest()
    guards.check_ledger_append_only()
    targets = guards.backup(run_rel)
    print(f"recorded {len(done)} sessions as {run_id}; cost ${spent[0]:.2f}; "
          f"{len(skipped)} not run (budget); backed up to {len(targets)} target(s)")
    return 0 if not skipped else 1


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["plan", "sandbox-check", "isolation-check", "breach-check", "run"])
    p.add_argument("--label", default="live")
    p.add_argument("--models", default=",".join(DEFAULT_MODELS))
    p.add_argument("--arms", default="A,B,C,T")
    p.add_argument("--reps", type=int, default=3)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--budget-usd", type=float, default=None)
    p.add_argument("--resume", default=None, help="run id of an interrupted run to finish")
    p.add_argument("--tasks", default="tasks.json", help="task set file in tests/live (default tasks.json, ts-1)")
    p.add_argument("--auth", default="credentials", choices=["credentials", "api-key", "none"],
                   help="sign-in for sessions: a Claude Code credentials file (default) or a test key in "
                        + sandbox.API_KEY_VAR + "; none only for isolation-check, which stops before the model answers")
    p.add_argument("--model", default=None, help="breach-check: model to use (default: the account default)")
    p.add_argument("--plan-doc", default="docs/ANALYSIS_PLAN.md", help="analysis plan recorded in the manifest")
    a = p.parse_args(argv[1:])
    global TASKS, PLAN_DOC
    if not re.fullmatch(r"tasks[\w.-]*\.json", a.tasks):
        p.error("--tasks: a tasks*.json file in tests/live")
    if not re.fullmatch(r"docs/ANALYSIS_PLAN[\w.-]*\.md", a.plan_doc):
        p.error("--plan-doc: a docs/ANALYSIS_PLAN*.md file")
    TASKS, PLAN_DOC = os.path.join(HERE, a.tasks), a.plan_doc
    REQUIRED[-1] = PLAN_DOC
    a.models = [m.strip() for m in a.models.split(",") if m.strip()]
    a.arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    if any(x not in ARMS for x in a.arms):
        p.error("arms must be from A,B,C,T")
    if a.command == "plan":
        if a.seed is None:
            a.seed = 0
        return cmd_plan(a)
    if a.command == "sandbox-check":
        return cmd_sandbox_check(a)
    if a.command == "isolation-check":
        return cmd_isolation(a)
    if a.auth == "none" and a.command in ("run", "breach-check"):
        p.error("--auth none is only for isolation-check")
    if a.command == "breach-check":
        return cmd_breach_check(a)
    if a.seed is None or a.budget_usd is None:
        p.error("run needs --seed and --budget-usd")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.label):
        p.error("label: letters, digits, . _ - only")
    return cmd_run(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
