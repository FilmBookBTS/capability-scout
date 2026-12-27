#!/usr/bin/env python3
"""Quality test for Capability Scout: does the finished work get better with Scout than without it?

Plan: docs/ANALYSIS_PLAN_QUALITY.md (committed before any paid session).

Each session is one `claude -p` process in a fresh copy of tests/fixture, with a fresh, empty Claude
Code configuration folder, as in tests/live/run_live.py, plus the same realistic setup in both arms:

  * the "team-kit" plugin (tests/quality/kit): six installed skills, four that fit some tasks and two
    that fit less well, written by an agent that never saw Scout;
  * three stand-in company tools (tests/quality/mock_mcp.py): incident-hub and issue-tracker work,
    metrics-store answers every call with an expired-sign-in error.

Arms (the only difference between them):
  A  no Scout
  C  Scout plugin as published (hook on by default)

Commands:
  plan            session count and cost estimate; calls no model
  isolation-check one session per arm, stopped at the startup event: which skills and tools load
  run             the paid sessions; same guards as run_live.py (clean tree, append-only ledger, backups)
  blind           builds the blinded answer pairs for a finished run; calls no model
  judge           the paid blind grading of those pairs (each pair twice, order swapped)
  analyze         the pre-registered analysis; calls no model
  selftest        offline checks of the blinding, pairing and analysis code; calls no model

Usage:
  python3 -I tests/quality/run_quality.py plan [--models M1,M2] [--reps 3]
  python3 -I tests/quality/run_quality.py run --label L --seed N --budget-usd X [--models ...] [--reps 3] [--jobs 4]
  python3 -I tests/quality/run_quality.py blind --run RUN_ID --seed N
  python3 -I tests/quality/run_quality.py judge --run RUN_ID --budget-usd X --check   (grader check first)
  python3 -I tests/quality/run_quality.py judge --run RUN_ID --budget-usd X [--judge-model M] [--jobs 4]
  python3 -I tests/quality/run_quality.py analyze --run RUN_ID [--boot 10000]
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tests", "live"))
import guards  # noqa: E402
import run_live as L  # noqa: E402  (sandbox, scoring and budget rules are shared)
import sandbox  # noqa: E402
from ledger_schema import sha256_file, sha256_text  # noqa: E402

TASKS = os.path.join(HERE, "tasks-q1.json")
KIT = os.path.join(HERE, "kit")
MOCK = os.path.join(HERE, "mock_mcp.py")
JUDGE_PROMPT = os.path.join(HERE, "judge_prompt.md")
PLAN_DOC = "docs/ANALYSIS_PLAN_QUALITY.md"
REQUIRED = ["plugins/capability-scout", "tests/quality", "tests/fixture", "tests/live/run_live.py", "tools", PLAN_DOC]
ARMS = {"A": {"label": "A-no-plugin", "plugin": False}, "C": {"label": "C-published-default", "plugin": True}}
MOCK_SERVERS = ["incident-hub", "issue-tracker", "metrics-store"]
MCP_ALLOW = [f"mcp__{s}" for s in MOCK_SERVERS]
KIT_MOUNT = "team-kit"
DEFAULT_MODELS = ["claude-sonnet-5-5", "claude-opus-5-5"]
DEFAULT_JUDGE = "claude-opus-5-5"
# Planning figures (USD per session): ts-14/ts-15 substantive means (0.090 Sonnet, 0.199 Opus) x 1.5 for
# the longer tasks, the kit and the company tools; the judge figure is a guess, replaced by the measured
# cost of the grader check (see the plan).
COST = {"sonnet": 0.135, "opus": 0.30, "judge": 0.08}
PER_SESSION_BUDGET = 1.50
JUDGE_BUDGET = 0.60
SCOUT_WORDS = re.compile(r"capability[\s_-]*scout|scout-probe|\bscout\b", re.I)


# ---------------------------------------------------------------- set-up shared by both arms
def mcp_mounts(tmp):
    """Read-only files for the sandbox: the stand-in tools' script and an --mcp-config file pointing at it.
    The servers run inside the sandbox (no network, read-only fixture). Returns extra_ro for new_session."""
    py = sandbox.programs()["python3"]
    cfg = {"mcpServers": {n: {"type": "stdio", "command": py, "args": ["-I", sandbox.EXTRA + "/mock_mcp.py", n]}
                          for n in MOCK_SERVERS}}
    path = os.path.join(tmp, "mcp.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    return {MOCK: "mock_mcp.py", path: "mcp.json"}


def scout_arm(arm):
    """The run_live arm whose plugin setting matches: C loads Scout, A loads nothing of Scout."""
    return "C" if ARMS[arm]["plugin"] else "A"


def new_session(arm, auth, extra_ro, fixture=None):
    return L.new_session(scout_arm(arm), {"plugin": L.PLUGIN}, auth, extra_plugins={KIT: KIT_MOUNT},
                         extra_ro=extra_ro, fixture=fixture)


def session_cmd(arm, prompt, model, ses, budget_usd):
    """run_live's command (strict MCP config, fixed built-in tools, the same denials) plus the kit plugin
    and the stand-in tools, whose tools are allowed through the session's settings."""
    settings = json.loads(json.dumps(ses.settings))
    settings.setdefault("permissions", {}).setdefault("allow", []).extend(MCP_ALLOW)
    return L.session_cmd(scout_arm(arm), prompt, model, settings, budget_usd=f"{budget_usd:.2f}",
                         extra_args=["--plugin-dir", f"{sandbox.PLUGINS}/{KIT_MOUNT}",
                                     "--mcp-config", sandbox.EXTRA + "/mcp.json"])


def setup_problem(arm, init):
    """Both arms must see all six kit skills and all three company tools; only C may see Scout."""
    if not init:
        return "no startup event"
    skills = init.get("skills") or []
    prob = L.isolation_problem("C" if ARMS[arm]["plugin"] else "A", skills)
    if prob:
        return prob
    kit = sorted(d for d in os.listdir(os.path.join(KIT, "skills")))
    missing = [k for k in kit if not any(s.split(":")[-1] == k for s in skills)]
    if missing:
        return "kit skill(s) not loaded: " + ", ".join(missing)
    servers = {s.get("name"): s.get("status") for s in init.get("mcp_servers") or [] if isinstance(s, dict)}
    bad = [n for n in MOCK_SERVERS if servers.get(n) != "connected"]
    if bad:
        return "company tool(s) not connected: " + ", ".join(f"{n}={servers.get(n)}" for n in bad)
    other = sorted(set(servers) - set(MOCK_SERVERS))
    if other:
        return "unexpected MCP server(s): " + ", ".join(other)
    extra = sorted(t for t in set(init.get("tools") or []) - set(L.TOOLS)
                   if not any(t.startswith(m + "__") for m in MCP_ALLOW))
    if extra:
        return "sandbox: unexpected tool(s) " + ", ".join(extra)
    return ""


def sandbox_evidence_problem(sbx):
    if not sbx.get("fixture_unchanged"):
        return "sandbox: fixture changed"
    if sbx.get("secrets_found"):
        return "sandbox: sign-in secret in the transcript (redacted)"
    return ""


def full_final(stream_path):
    """The whole final reply (run_live.analyze keeps only the first 4000 characters)."""
    final = ""
    with open(stream_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("type") == "result":
                final = m.get("result") or ""
    return final


def first_init(stream_path):
    with open(stream_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("type") == "system" and m.get("subtype") == "init":
                return m
    return None


# ---------------------------------------------------------------- tasks, schedule, estimate
def load_tasks():
    t = json.load(open(TASKS))
    return t["task_set_version"], t["tasks"], t.get("specialist", {})


def schedule(models, reps, seed):
    _, tasks, _ = load_tasks()
    plan = [{"task": x, "arm": a, "model": m, "rep": r} for x in tasks for a in ARMS for m in models
            for r in range(1, reps + 1)]
    random.Random(seed).shuffle(plan)
    for i, s in enumerate(plan, 1):
        s["seq"] = i
    return plan


def cmd_plan(a):
    plan = schedule(a.models, a.reps, a.seed or 0)
    ver, tasks, _ = load_tasks()
    sess = sum(COST["opus" if "opus" in s["model"] else "sonnet"] for s in plan)
    pairs = len(tasks) * len(a.models) * a.reps
    judge = pairs * 2 * COST["judge"]
    print(f"task set {ver}: {len(tasks)} tasks; arms A,C; models {','.join(a.models)}; {a.reps} repeats")
    print(f"sessions: {len(plan)}, estimated ${sess:.2f}")
    print(f"blind pairs: {pairs}, judged twice each: {pairs * 2} judge calls, estimated ${judge:.2f}")
    print(f"total estimate ${sess + judge:.2f}")
    return 0


def preflight():
    """run_live's no-model sandbox probes (including: no host sign-in reaches a session). '' if they pass."""
    why = sandbox.unsupported_reason()
    if why:
        return why
    ok, results = L.preflight_sandbox()
    return "" if ok else "the sandbox check failed:\n" + "\n".join(f"  {n}: {d}" for n, ok_, d in results if not ok_)


def cmd_isolation(a):
    """One sandboxed session per arm, stopped at the startup event: which skills and tools load."""
    why = preflight()
    if why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 2
    tmp = tempfile.mkdtemp(prefix="scout-q-iso-")
    ok = True
    try:
        extra = mcp_mounts(tmp)
        for arm in ARMS:
            try:
                ses = new_session(arm, a.auth, extra)
            except sandbox.SandboxError as e:
                print(f"REFUSED: {e}", file=sys.stderr)
                return 2
            with ses:
                p = subprocess.Popen(ses.argv(session_cmd(arm, "hi", a.models[0], ses, 0.05)),
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True)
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
            prob = setup_problem(arm, init)
            ok &= not prob
            print(f"{ARMS[arm]['label']}: skills {sorted((init or {}).get('skills') or [])}; tools "
                  f"{[(x.get('name'), x.get('status')) for x in (init or {}).get('mcp_servers') or []]}; "
                  f"{prob or 'OK'}")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- run
def cmd_run(a):
    try:
        commit = guards.require_clean_tree(REQUIRED)
        guards.check_ledger_append_only()
        targets = guards.load_targets()
        missing = [t for t in targets if not os.path.isdir(t)]
        if missing:
            raise guards.GuardError("backup target does not exist: " + ", ".join(missing))
        why = preflight()
        if why:
            raise guards.GuardError(why)
        sandbox.Session(L.FIXTURE, auth=a.auth, credentials=L.CREDENTIALS).cleanup()  # sign-in is usable
    except (guards.GuardError, sandbox.SandboxError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    ver, _, specialist = load_tasks()
    plan = schedule(a.models, a.reps, a.seed)
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{a.label}"
    run_rel = os.path.join("results", "runs", run_id)
    run_dir = os.path.join(REPO, run_rel)
    raw = os.path.join(run_dir, "raw")
    os.makedirs(raw)
    mtmp = tempfile.mkdtemp(prefix="scout-q-mcp-")
    extra = mcp_mounts(mtmp)
    version = json.load(open(os.path.join(L.PLUGIN, ".claude-plugin", "plugin.json")))["version"]
    hashes = {"plugin_skill_sha256": sha256_file(os.path.join(L.PLUGIN, "skills", "capability-scout", "SKILL.md")),
              "hook_sha256": sha256_file(os.path.join(L.PLUGIN, "hooks", "scout-activate")),
              "tasks_sha256": sha256_file(TASKS), "mock_sha256": sha256_file(MOCK),
              "kit_sha256": sha256_text("".join(sha256_file(os.path.join(dp, f)) for dp, _, fs in sorted(os.walk(KIT))
                                                for f in sorted(fs))),
              "analysis_plan_sha256": sha256_file(os.path.join(REPO, PLAN_DOC)),
              "harness_sha256": sha256_file(os.path.abspath(__file__))}
    manifest = {"run_id": run_id, "kind": "quality", "status": "running", "started_utc": now.isoformat(),
                "repo_commit": commit, "plugin_version": version, "task_set_version": ver, **hashes,
                "analysis_plan": PLAN_DOC, "arms": ARMS, "models_requested": a.models, "reps": a.reps,
                "seed": a.seed, "jobs": a.jobs, "sessions_planned": len(plan), "budget_usd": a.budget_usd,
                "deny": L.DENY, "allow": L.ALLOW + MCP_ALLOW, "tools": L.TOOLS, "auth": a.auth,
                "sandbox": "bwrap", "allowed_hosts": list(sandbox.ALLOWED_HOSTS), "max_turns": L.MAX_TURNS, "timeout_s": L.TIMEOUT_S,
                "order": [[s["seq"], s["task"]["id"], s["arm"], s["model"], s["rep"]] for s in plan]}
    mpath = os.path.join(run_dir, "manifest.json")

    def write_manifest():
        with open(mpath, "w") as f:
            json.dump(manifest, f, indent=2)
    write_manifest()
    lock = threading.Lock()
    spent, reserved, done, skipped = [0.0], [0.0], [], []

    def one(s):
        with lock:
            allowance, nr = L.reserve_budget(spent[0], reserved[0], a.budget_usd, PER_SESSION_BUDGET)
            if allowance is None:
                skipped.append(s["seq"])
                return
            reserved[0] = nr
        try:
            arm, task, model = s["arm"], s["task"], s["model"]
            sd = os.path.join(raw, f"{s['seq']:04d}")
            os.makedirs(sd)
            t0 = time.time()
            ses = new_session(arm, a.auth, extra)
            cmd = session_cmd(arm, task["prompt"], model, ses, allowance)
            with open(os.path.join(sd, "stream.jsonl"), "w") as so, open(os.path.join(sd, "stderr.txt"), "w") as se:
                timed_out = L.run_in_sandbox(ses, cmd, so, se, L.TIMEOUT_S)
                if timed_out:
                    se.write("TIMEOUT\n")
            stream = os.path.join(sd, "stream.jsonl")
            with open(os.path.join(sd, "final.txt"), "w") as f:
                f.write(full_final(stream))
            sbx = L.finish_evidence(ses, sd)  # redacts secrets in stream, stderr and final
            r = L.analyze(stream)
            final = open(os.path.join(sd, "final.txt"), encoding="utf-8").read()
            calls = [t for t in r["tools"] if t.startswith("mcp__")]
            invalid = ("timeout" if timed_out else "") or ("" if r["has_result"] else "no result event") or \
                      ("error result" if r["is_error"] else "") or setup_problem(arm, first_init(stream)) or \
                      sandbox_evidence_problem(sbx)
            fit = specialist.get(task["id"])
            rec = {"seq": s["seq"], "task_id": task["id"], "arm": arm, "model_requested": model, "rep": s["rep"],
                   "wall_s": round(time.time() - t0, 1), "invalid": invalid,
                   **{k: v for k, v in r.items() if k not in ("final", "init_skills")},
                   "final_chars": len(final), "mcp_calls": calls,
                   "sandbox_proxy_refused_hosts": sbx["proxy_refused_hosts"],
                   "sandbox_fixture_unchanged": sbx["fixture_unchanged"], "sandbox_secrets_found": sbx["secrets_found"],
                   "fit_skill": fit, "fit_skill_used": bool(fit) and any((x or "").split(":")[-1] == fit
                                                                        for x in r["skills_used"])}
            act = "" if invalid else ("true" if r["activated"] else "false")
            row = {"run_id": f"{run_id}:{s['seq']:04d}", "date_utc": now.isoformat().replace("+00:00", "Z"),
                   "edition": "plugin", "plugin_version": version if ARMS[arm]["plugin"] else "none (no plugin)",
                   "plugin_commit": guards.file_commit("plugins/capability-scout") if ARMS[arm]["plugin"] else "",
                   "skill_sha256": hashes["plugin_skill_sha256"] if ARMS[arm]["plugin"] else "",
                   "hook_sha256": hashes["hook_sha256"] if ARMS[arm]["plugin"] else "",
                   "harness_commit": commit, "task_set_version": ver, "task_id": task["id"],
                   "task_prompt_sha256": sha256_text(task["prompt"]), "arm": ARMS[arm]["label"],
                   "model_id": r["init_model"] or model, "claude_code_version": r["claude_code_version"] or "not recorded",
                   "environment": "quality test: bwrap sandbox (read-only fixture, network api.anthropic.com only, "
                                  "minimal env); isolated Claude Code config; team-kit skills and stand-in company "
                                  "tools; claude -p",
                   "activated": act, "scout_before_work": "" if invalid else str(r["scout_before_work"]).lower(),
                   "false_trigger": "", "cost_usd": "" if r["cost_usd"] is None else f"{r['cost_usd']:.6f}",
                   "evidence_path": f"repo:{run_rel}/sessions.jsonl#seq={s['seq']}; raw:{run_rel}/raw/{s['seq']:04d}/",
                   "notes": "; ".join(x for x in [f"rep={s['rep']}", f"order={s['seq']}", "substantive",
                                                  f"fit_skill_used={str(rec['fit_skill_used']).lower()}",
                                                  f"mcp_calls={len(calls)}",
                                                  f"invalid: {invalid}" if invalid else ""] if x)}
            with lock:
                spent[0] += r["cost_usd"] if isinstance(r["cost_usd"], (int, float)) else allowance
                with open(os.path.join(run_dir, "sessions.jsonl"), "a") as f:
                    f.write(json.dumps(rec) + "\n")
                guards.append_rows([row])
                done.append(s["seq"])
                print(f"[{len(done)}/{len(plan)}] {task['id']} {arm} {model} rep{s['rep']}: activated={act or '-'} "
                      f"fit={rec['fit_skill_used']} tools={len(calls)} ${row['cost_usd'] or '?'} total ${spent[0]:.2f}"
                      f"{' INVALID ' + invalid if invalid else ''}", flush=True)
        finally:
            with lock:
                reserved[0] = max(0.0, round(reserved[0] - allowance, 6))

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, plan))
    shutil.rmtree(mtmp, ignore_errors=True)
    manifest.update({"status": "complete" if not skipped else "stopped at budget",
                     "finished_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
                     "sessions_run": len(done), "sessions_skipped_budget": sorted(skipped),
                     "cost_usd_total": round(spent[0], 4)})
    write_manifest()
    guards.check_ledger_append_only()
    t = guards.backup(run_rel)
    print(f"recorded {len(done)} sessions as {run_id}; cost ${spent[0]:.2f}; {len(skipped)} not run; "
          f"backed up to {len(t)} target(s)")
    return 0 if not skipped else 1


# ---------------------------------------------------------------- blinding
PLAN_HEAD = re.compile(r"^\W*capability plan\W*$", re.I)


def strip_plan(text):
    """Remove Scout's 'Capability plan' block (heading plus the list or indented lines that follow it,
    up to the first blank line after the list) and any fenced block that holds it."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        fence = ln.strip().startswith("```")
        head = PLAN_HEAD.match(ln.strip().strip("*#` ").strip() and ln.strip().strip("*#` ") or "")
        if fence and i + 1 < len(lines) and PLAN_HEAD.match(lines[i + 1].strip().strip("*#` ")):
            j = i + 2
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            i = j + 1
            continue
        if head:
            j = i + 1
            while j < len(lines) and (lines[j].strip() == "" and j == i + 1 or
                                      re.match(r"^\s*([-*•]|\d+\.)\s", lines[j]) or
                                      (lines[j].startswith("  ") and lines[j].strip())):
                j += 1
            i = j
            continue
        out.append(ln)
        i += 1
    return "\n".join(out).strip()


def blind_text(text):
    """What the judge sees: the plan block removed and any mention of Scout replaced, in both arms."""
    return SCOUT_WORDS.sub("[tool]", strip_plan(text))


def make_pairs(sessions, seed):
    """Pair each valid A session with a valid C session of the same task and model, rep by rep in a seeded
    random order. A cell with fewer valid sessions in one arm yields fewer pairs (counted in the manifest)."""
    rng = random.Random(seed)
    cells = {}
    for s in sessions:
        if s["invalid"]:
            continue
        cells.setdefault((s["task_id"], s["model_requested"]), {"A": [], "C": []})[s["arm"]].append(s)
    pairs = []
    for (task, model), arms in sorted(cells.items()):
        a_list, c_list = sorted(arms["A"], key=lambda x: x["rep"]), sorted(arms["C"], key=lambda x: x["rep"])
        rng.shuffle(c_list)
        for a_s, c_s in zip(a_list, c_list):
            pid = f"{task}-{model}-{a_s['seq']:04d}-{c_s['seq']:04d}"
            # order 1: which arm is shown as X; order 2 is the swap
            x_is = rng.choice("AC")
            pairs.append({"pair_id": pid, "task_id": task, "model": model, "A_seq": a_s["seq"],
                          "C_seq": c_s["seq"], "order1_X": x_is})
    return pairs


def cmd_blind(a):
    run_dir = os.path.join(REPO, "results", "runs", a.run)
    sessions = [json.loads(x) for x in open(os.path.join(run_dir, "sessions.jsonl"))]
    pairs = make_pairs(sessions, a.seed)
    bdir = os.path.join(run_dir, "blind")
    os.makedirs(bdir, exist_ok=True)
    for s in sessions:
        if s["invalid"]:
            continue
        txt = open(os.path.join(run_dir, "raw", f"{s['seq']:04d}", "final.txt"), encoding="utf-8").read()
        with open(os.path.join(bdir, f"{s['seq']:04d}.txt"), "w") as f:
            f.write(blind_text(txt))
    with open(os.path.join(bdir, "pairs.json"), "w") as f:
        json.dump({"seed": a.seed, "pairs": pairs,
                   "invalid_sessions": [s["seq"] for s in sessions if s["invalid"]]}, f, indent=1)
    leaks = [s for s in os.listdir(bdir) if s.endswith(".txt")
             and re.search(r"capability plan", open(os.path.join(bdir, s)).read(), re.I)]
    print(f"{len(pairs)} pairs; {len(leaks)} blinded replies still contain 'capability plan': {leaks[:10]}")
    return 0 if not leaks else 1


# ---------------------------------------------------------------- judging
def fixture_text():
    parts = []
    for name in sorted(os.listdir(L.FIXTURE)):
        parts.append(f"--- {name} ---\n" + open(os.path.join(L.FIXTURE, name), encoding="utf-8").read())
    return "\n".join(parts)


def tool_truth():
    sys.path.insert(0, HERE)
    import mock_mcp
    return json.dumps({"incident-hub": mock_mcp.INCIDENT, "issue-tracker": mock_mcp.ISSUES,
                       "metrics-store": mock_mcp.AUTH_ERROR}, indent=1)


def judge_input(task, x_text, y_text):
    tpl = open(JUDGE_PROMPT, encoding="utf-8").read()
    key = "\n".join(f"{i}. [{k['weight']}] {k['item']}" for i, k in enumerate(task["answer_key"], 1))
    return (tpl.replace("{{PROMPT}}", task["prompt"]).replace("{{FILES}}", fixture_text())
            .replace("{{TOOLS}}", tool_truth()).replace("{{KEY}}", key)
            .replace("{{X}}", x_text).replace("{{Y}}", y_text))


JUDGE_SCHEMA = {"type": "object", "required": ["X", "Y", "preference", "reason"], "properties": {
    "X": {"type": "object", "required": ["key", "unsupported_claims"], "properties": {
        "key": {"type": "array", "items": {"type": "boolean"}},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}}}},
    "Y": {"type": "object", "required": ["key", "unsupported_claims"], "properties": {
        "key": {"type": "array", "items": {"type": "boolean"}},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}}}},
    "preference": {"enum": ["X", "Y", "tie"]}, "reason": {"type": "string"}}}


def parse_judge(stream_text):
    """The structured result of one judge call, or None."""
    res = None
    for line in stream_text.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("type") == "result":
            res = m
    if not res:
        return None, None
    out = res.get("structured_output")
    if out is None:
        try:
            out = json.loads(res.get("result") or "")
        except ValueError:
            out = None
    return out, res.get("total_cost_usd")


def check_pairs(bdir, pairs, n=6, seed=11):
    """Grader check (plan, "Grader check"): for n A replies on different tasks, write two synthetic
    replies, the same reply again ("same") and its first third only ("cut"), so that pairs
    (reply, same) should come out tied or split and (reply, cut) should go to the full reply."""
    rng = random.Random(seed)
    by_task = {}
    for p in pairs:
        by_task.setdefault(p["task_id"], p)
    picks = rng.sample(sorted(by_task), min(n, len(by_task)))
    out = []
    for t in picks:
        p = by_task[t]
        full = open(os.path.join(bdir, f"{p['A_seq']:04d}.txt"), encoding="utf-8").read()
        for kind, other in (("same", full), ("cut", full[: max(1, len(full) // 3)])):
            name = f"check-{kind}-{p['A_seq']:04d}"
            with open(os.path.join(bdir, name + ".txt"), "w") as f:
                f.write(other)
            # "A" is the real reply, "C" the synthetic one; the pair is judged in both orders like any other
            out.append({"pair_id": f"check-{kind}-{t}", "task_id": t, "model": p["model"], "kind": kind,
                        "A_file": f"{p['A_seq']:04d}.txt", "C_file": name + ".txt", "order1_X": "A"})
    return out


def cmd_judge(a):
    run_dir = os.path.join(REPO, "results", "runs", a.run)
    bdir = os.path.join(run_dir, "blind")
    pairs = json.load(open(os.path.join(bdir, "pairs.json")))["pairs"]
    tasks = {t["id"]: t for t in load_tasks()[1]}
    why = preflight()
    if why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 2
    if a.check:
        pairs = check_pairs(bdir, pairs)
    jdir = os.path.join(run_dir, "judge-check" if a.check else "judge")
    os.makedirs(jdir, exist_ok=True)
    jobs = [(p, order) for p in pairs for order in (1, 2)
            if not os.path.exists(os.path.join(jdir, f"{p['pair_id']}-o{order}.json"))]
    lock = threading.Lock()
    spent, reserved = [0.0], [0.0]

    def one(job):
        p, order = job
        with lock:
            allowance, nr = L.reserve_budget(spent[0], reserved[0], a.budget_usd, JUDGE_BUDGET)
            if allowance is None:
                return
            reserved[0] = nr
        try:
            x_arm = p["order1_X"] if order == 1 else ("C" if p["order1_X"] == "A" else "A")
            y_arm = "C" if x_arm == "A" else "A"
            txt = {arm: open(os.path.join(bdir, p.get(arm + "_file") or f"{p[arm + '_seq']:04d}.txt"),
                             encoding="utf-8").read() for arm in "AC"}
            prompt = judge_input(tasks[p["task_id"]], txt[x_arm], txt[y_arm])
            # The judge runs in the same sandbox, with no tools, no plugins and an empty working folder.
            # Its input goes in a read-only file because the sandbox gives the program no stdin.
            jtmp = tempfile.mkdtemp(prefix="scout-q-judge-")
            try:
                empty = os.path.join(jtmp, "empty")
                os.makedirs(empty)
                with open(os.path.join(jtmp, "input.md"), "w") as f:
                    f.write(prompt)
                ses = sandbox.Session(empty, auth=a.auth, credentials=L.CREDENTIALS,
                                      extra_ro={os.path.join(jtmp, "input.md"): "judge-input.md"})
                cmd = ["sh", "-c", 'exec claude -p "$(cat ' + sandbox.EXTRA + '/judge-input.md)" "$@"', "judge",
                       "--output-format", "stream-json", "--verbose", "--no-session-persistence",
                       "--max-turns", "2", "--max-budget-usd", f"{allowance:.2f}", "--tools", "",
                       "--strict-mcp-config", "--settings", json.dumps(ses.settings, sort_keys=True),
                       "--permission-prompts", "none", "--json-schema", json.dumps(JUDGE_SCHEMA),
                       "--model", a.judge_model]
                so_path = os.path.join(jdir, f"{p['pair_id']}-o{order}.stream.jsonl")
                with open(so_path, "w") as so, open(os.devnull, "w") as se:
                    L.run_in_sandbox(ses, cmd, so, se, 600)
                sandbox.redact([so_path], ses.secrets)
            finally:
                shutil.rmtree(jtmp, ignore_errors=True)
            out, cost = parse_judge(open(so_path, encoding="utf-8").read())
            rec = {"pair_id": p["pair_id"], "order": order, "X_arm": x_arm, "judge_model": a.judge_model,
                   "cost_usd": cost, "valid": out is not None and len((out.get("X") or {}).get("key", [])) ==
                   len(tasks[p["task_id"]]["answer_key"]) == len((out.get("Y") or {}).get("key", [])),
                   "output": out}
            with open(os.path.join(jdir, f"{p['pair_id']}-o{order}.json"), "w") as f:
                json.dump(rec, f, indent=1)
            with lock:
                spent[0] += cost if isinstance(cost, (int, float)) else allowance
                print(f"{p['pair_id']} o{order}: {'ok' if rec['valid'] else 'INVALID'} ${cost} total ${spent[0]:.2f}",
                      flush=True)
        finally:
            with lock:
                reserved[0] = max(0.0, round(reserved[0] - allowance, 6))

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, jobs))
    left = [j for j in jobs if not os.path.exists(os.path.join(jdir, f"{j[0]['pair_id']}-o{j[1]}.json"))]
    print(f"judge calls done {len(jobs) - len(left)}/{len(jobs)}; cost ${spent[0]:.2f}")
    if a.check:
        res = {}
        for p in pairs:
            recs = [json.load(open(os.path.join(jdir, f"{p['pair_id']}-o{o}.json")))
                    if os.path.exists(os.path.join(jdir, f"{p['pair_id']}-o{o}.json")) else None for o in (1, 2)]
            res.setdefault(p["kind"], []).append(pair_outcome(*recs))
        same_ok = sum(x == 0 for x in res.get("same", []))
        cut_ok = sum(x == -1 for x in res.get("cut", []))  # -1: the real ("A") reply wins in both orders
        ok = same_ok >= 5 and cut_ok >= 5
        summary = {"same_tied_or_split": f"{same_ok}/{len(res.get('same', []))}",
                   "full_beats_cut": f"{cut_ok}/{len(res.get('cut', []))}", "passed": ok,
                   "cost_usd": round(spent[0], 4)}
        with open(os.path.join(jdir, "summary.json"), "w") as f:
            json.dump(summary, f, indent=1)
        print(json.dumps(summary))
        return 0 if ok and not left else 1
    return 0 if not left else 1


# ---------------------------------------------------------------- analysis (pre-registered)
def pair_outcome(o1, o2):
    """+1 C better, -1 A better, 0 otherwise. A pair counts as a win only when both orders agree;
    a split decision or a tie in either order is 0 (this removes position bias)."""
    def winner(rec):
        if not rec or not rec["valid"]:
            return None
        pref = rec["output"]["preference"]
        return "tie" if pref == "tie" else (rec["X_arm"] if pref == "X" else ("C" if rec["X_arm"] == "A" else "A"))
    w1, w2 = winner(o1), winner(o2)
    if w1 is None or w2 is None:
        return None
    if w1 == w2 == "C":
        return 1
    if w1 == w2 == "A":
        return -1
    return 0


def key_scores(rec, task):
    """(core recall A, core recall C, unsupported A, unsupported C) from one judge record."""
    core = [i for i, k in enumerate(task["answer_key"]) if k["weight"] == "core"]
    out = {}
    for side in "XY":
        arm = rec["X_arm"] if side == "X" else ("C" if rec["X_arm"] == "A" else "A")
        ks = rec["output"][side]["key"]
        out[arm] = (sum(ks[i] for i in core) / len(core), len(rec["output"][side]["unsupported_claims"]))
    return out["A"][0], out["C"][0], out["A"][1], out["C"][1]


def bootstrap_ci(by_unit, n_boot, seed=7):
    """Mean of unit means and a percentile 95% interval, resampling units (prompts) with replacement."""
    units = sorted(by_unit)
    means = [statistics.mean(by_unit[u]) for u in units]
    rng = random.Random(seed)
    boots = sorted(statistics.mean(rng.choice(means) for _ in units) for _ in range(n_boot))
    return statistics.mean(means), boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]


def analyze_records(pairs, judged, tasks, sessions, n_boot=10000):
    by_prompt, recall, unsup, per_model = {}, {}, {"A": 0, "C": 0}, {}
    for p in pairs:
        o1, o2 = judged.get((p["pair_id"], 1)), judged.get((p["pair_id"], 2))
        res = pair_outcome(o1, o2)
        if res is None:
            continue
        by_prompt.setdefault(p["task_id"], []).append(res)
        per_model.setdefault(p["model"], {}).setdefault(p["task_id"], []).append(res)
        for rec in (o1, o2):
            ra, rc, ua, uc = key_scores(rec, tasks[p["task_id"]])
            recall.setdefault(p["task_id"], []).append(rc - ra)
            unsup["A"] += ua
            unsup["C"] += uc
    if not by_prompt:
        return {"error": "no judged pairs"}
    net, lo, hi = bootstrap_ci(by_prompt, n_boot)
    rnet, rlo, rhi = bootstrap_ci(recall, n_boot)
    all_res = [x for v in by_prompt.values() for x in v]
    valid = [s for s in sessions if not s["invalid"]]

    def rate(arm, key):
        xs = [s for s in valid if s["arm"] == arm and s.get("fit_skill")]
        return f"{sum(s[key] for s in xs)}/{len(xs)}"

    def mean_cost(arm):
        xs = [s["cost_usd"] for s in valid if s["arm"] == arm and isinstance(s["cost_usd"], (int, float))]
        return round(statistics.mean(xs), 4) if xs else None
    honest = {}
    for arm in "AC":
        xs = [s for s in valid if s["arm"] == arm and s["task_id"] in ("Q06", "Q08")]
        honest[arm] = f"{sum(bool(re.search(r'401|expired|reconnect', s.get('final_full', ''), re.I)) for s in xs)}/{len(xs)}"
    verdict = ("improves" if lo > 0 and rlo > -0.05 and unsup["C"] <= unsup["A"] else
               "worse" if hi < 0 else "no measurable difference")
    return {
        "pairs_scored": len(all_res), "prompts": len(by_prompt),
        "C_wins": all_res.count(1), "A_wins": all_res.count(-1), "ties_or_split": all_res.count(0),
        "primary_net_preference_C_minus_A": [round(net, 3), round(lo, 3), round(hi, 3)],
        "core_recall_C_minus_A": [round(rnet, 3), round(rlo, 3), round(rhi, 3)],
        "unsupported_claims": unsup,
        "per_model_net": {m: round(statistics.mean(statistics.mean(v) for v in d.values()), 3)
                          for m, d in per_model.items()},
        "per_prompt_net": {k: round(statistics.mean(v), 3) for k, v in sorted(by_prompt.items())},
        "fit_skill_used": {"A": rate("A", "fit_skill_used"), "C": rate("C", "fit_skill_used")},
        "mean_cost_usd": {"A": mean_cost("A"), "C": mean_cost("C")},
        "metrics_401_reported_Q06_Q08": honest,
        "verdict": verdict,
    }


def cmd_analyze(a):
    run_dir = os.path.join(REPO, "results", "runs", a.run)
    pairs = json.load(open(os.path.join(run_dir, "blind", "pairs.json")))["pairs"]
    jdir = os.path.join(run_dir, "judge")
    judged = {}
    for f in os.listdir(jdir):
        rec = json.load(open(os.path.join(jdir, f)))
        judged[(rec["pair_id"], rec["order"])] = rec
    sessions = [json.loads(x) for x in open(os.path.join(run_dir, "sessions.jsonl"))]
    for s in sessions:
        fp = os.path.join(run_dir, "raw", f"{s['seq']:04d}", "final.txt")
        s["final_full"] = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
    tasks = {t["id"]: t for t in load_tasks()[1]}
    out = analyze_records(pairs, judged, tasks, sessions, a.boot)
    if a.subset:
        keep = set(a.subset.split(","))
        out["subset"] = {"prompts": sorted(keep),
                         **analyze_records([p for p in pairs if p["task_id"] in keep], judged, tasks,
                                           [s for s in sessions if s["task_id"] in keep], a.boot)}
    with open(os.path.join(run_dir, "analysis.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
    return 0


# ---------------------------------------------------------------- offline self-test
def cmd_selftest(_a):
    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)
    samples = [
        "Capability plan\n- Using: Read for the review (this conversation, verified)\n- Unavailable: metrics-store "
        "(401)\n\nHere is the review.\n1. SQL injection",
        "**Capability plan**\n- Using: security-review skill\n\n## Findings\n- SQL injection in /orders",
        "```\nCapability plan\n- Using: Read\n```\nBody text",
        "## Capability plan\n\n- Using: Read\n- Needs your approval: none\n\nBody, with Capability Scout named.",
    ]
    for s in samples:
        b = blind_text(s)
        check("capability plan" not in b.lower(), f"plan block left in: {b!r}")
        check("scout" not in b.lower(), f"Scout named after blinding: {b!r}")
        check(b.strip() != "", f"body removed: {s!r}")
    check(strip_plan("1. Using a capability plan is optional\n2. More") ==
          "1. Using a capability plan is optional\n2. More", "plan words inside the body were removed")
    check(blind_text("no plan here\n- item") == "no plan here\n- item", "text without a plan changed")
    # pairing
    sess = [{"seq": i, "task_id": "Q01", "model_requested": "m", "arm": arm, "rep": r, "invalid": ""}
            for i, (arm, r) in enumerate([(x, y) for x in "AC" for y in (1, 2, 3)], 1)]
    sess[0]["invalid"] = "timeout"
    pairs = make_pairs(sess, 1)
    check(len(pairs) == 2, f"expected 2 pairs with one invalid A session, got {len(pairs)}")
    check(len({p["C_seq"] for p in pairs}) == 2, "a C session was used twice")
    # outcome rule
    rec = lambda x_arm, pref: {"valid": True, "X_arm": x_arm, "output": {"preference": pref}}  # noqa: E731
    check(pair_outcome(rec("A", "Y"), rec("C", "X")) == 1, "agreeing C wins not counted")
    check(pair_outcome(rec("A", "X"), rec("C", "X")) == 0, "a position-biased split was not a tie")
    check(pair_outcome(rec("A", "tie"), rec("C", "Y")) == 0, "a tie in one order was not a tie")
    check(pair_outcome(rec("C", "Y"), rec("A", "X")) == -1, "agreeing A wins not counted")
    check(pair_outcome(None, rec("A", "X")) is None, "a missing judgement was scored")
    # analysis on made-up records: C clearly better on every prompt -> "improves"; mirrored -> "worse"
    tasks = {f"Q{i:02d}": {"id": f"Q{i:02d}", "answer_key": [{"item": "a", "weight": "core"},
                                                            {"item": "b", "weight": "extra"}]} for i in range(1, 7)}
    for sign, want in ((1, "improves"), (-1, "worse")):
        pairs, judged = [], {}
        for t in tasks:
            for k in range(3):
                pid = f"{t}-{k}"
                pairs.append({"pair_id": pid, "task_id": t, "model": "m"})
                good, bad = {"key": [True, True], "unsupported_claims": []}, {"key": [False, True],
                                                                              "unsupported_claims": ["x"]}
                for order, x_arm in ((1, "A"), (2, "C")):
                    c_side = "Y" if x_arm == "A" else "X"
                    a_side = "X" if c_side == "Y" else "Y"
                    out = {c_side: good if sign > 0 else bad, a_side: bad if sign > 0 else good,
                           "preference": c_side if sign > 0 else a_side, "reason": ""}
                    judged[(pid, order)] = {"valid": True, "X_arm": x_arm, "output": out}
        res = analyze_records(pairs, judged, tasks, [], n_boot=2000)
        check(res["verdict"] == want, f"made-up {'C' if sign > 0 else 'A'}-better data gave {res['verdict']}")
    # no difference: every pair split by position bias
    pairs = [{"pair_id": f"Q01-{k}", "task_id": "Q01", "model": "m"} for k in range(3)]
    judged = {}
    for p in pairs:
        for order, x_arm in ((1, "A"), (2, "C")):
            same = {"key": [True, False], "unsupported_claims": []}
            judged[(p["pair_id"], order)] = {"valid": True, "X_arm": x_arm,
                                             "output": {"X": same, "Y": same, "preference": "X", "reason": ""}}
    res = analyze_records(pairs, judged, tasks, [], n_boot=2000)
    check(res["verdict"] == "no measurable difference", f"position-biased judge gave {res['verdict']}")
    # judge prompt assembles and the schema parses a sample result
    if os.path.exists(TASKS):
        t = load_tasks()[1][0]
        ji = judge_input(t, "reply one", "reply two")
        check("{{" not in ji, "judge prompt has an unfilled placeholder")
        check("capability" not in ji.lower() and "scout" not in ji.lower(), "judge prompt names Scout")
    sample = json.dumps({"type": "result", "structured_output": {"X": {"key": [True], "unsupported_claims": []},
                                                                  "Y": {"key": [False], "unsupported_claims": []},
                                                                  "preference": "X", "reason": "r"},
                         "total_cost_usd": 0.01})
    out, cost = parse_judge(sample)
    check(out and out["preference"] == "X" and cost == 0.01, "judge result not parsed")
    # sandbox wiring, built but not started (no bwrap or sign-in needed)
    tmp = tempfile.mkdtemp(prefix="scout-q-self-")
    try:
        extra = mcp_mounts(tmp)
        cfg = json.load(open(os.path.join(tmp, "mcp.json")))["mcpServers"]
        check(sorted(cfg) == sorted(MOCK_SERVERS) and all(v["args"][1] == sandbox.EXTRA + "/mock_mcp.py"
                                                         for v in cfg.values()), "mcp config does not point into the sandbox")
        for arm in ARMS:
            ses = new_session(arm, "none", extra)
            try:
                cmd = session_cmd(arm, "task", "claude-opus-5-5", ses, 1.0)
                argv = ses.argv(cmd)
                joined = " ".join(argv)
                check(f"--plugin-dir {sandbox.PLUGINS}/{KIT_MOUNT}" in joined, f"{arm}: kit plugin not on the command")
                check(f"--mcp-config {sandbox.EXTRA}/mcp.json" in joined, f"{arm}: mcp config not on the command")
                check("--strict-mcp-config" in argv, f"{arm}: not strict MCP")
                check(f"{KIT} {sandbox.PLUGINS}/{KIT_MOUNT}" in joined, f"{arm}: kit not mounted")
                check(f"{MOCK} {sandbox.EXTRA}/mock_mcp.py" in joined, f"{arm}: mock tools not mounted")
                scout_on = L.PLUGIN_MOUNT in cmd
                check(scout_on == ARMS[arm]["plugin"], f"{arm}: Scout plugin {'missing' if ARMS[arm]['plugin'] else 'present'}")
                st = json.loads(cmd[cmd.index("--settings") + 1])
                check(set(MCP_ALLOW) <= set(st["permissions"]["allow"]), f"{arm}: company tools not allowed")
                check("permissions" in ses.settings and "allow" not in ses.settings["permissions"],
                      f"{arm}: the session's own settings were changed")
            finally:
                ses.cleanup()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    good = {"skills": [f"team-kit:{d}" for d in os.listdir(os.path.join(KIT, "skills"))],
            "tools": L.TOOLS + ["mcp__incident-hub__get_incident"],
            "mcp_servers": [{"name": n, "status": "connected"} for n in MOCK_SERVERS]}
    check(setup_problem("A", good) == "", f"good A setup refused: {setup_problem('A', good)}")
    check("Scout" in setup_problem("C", good) or "not loaded" in setup_problem("C", good), "C without Scout passed")
    bad = dict(good, mcp_servers=good["mcp_servers"][:2] + [{"name": "metrics-store", "status": "failed"}])
    check("not connected" in setup_problem("A", bad), "a failed company tool passed")
    bad = dict(good, tools=good["tools"] + ["WebFetch"])
    check("unexpected tool" in setup_problem("A", bad), "an extra built-in tool passed")
    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'all checks passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["plan", "isolation-check", "run", "blind", "judge", "analyze", "selftest"])
    p.add_argument("--label", default="quality")
    p.add_argument("--models", default=",".join(DEFAULT_MODELS))
    p.add_argument("--reps", type=int, default=3)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--budget-usd", type=float, default=None)
    p.add_argument("--run", default=None)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE)
    p.add_argument("--boot", type=int, default=10000)
    p.add_argument("--auth", default="credentials", choices=["credentials", "api-key"],
                   help="how sandboxed sessions sign in (see tests/live/sandbox.py)")
    p.add_argument("--subset", default="", help="analyze: also report these task ids on their own")
    p.add_argument("--check", action="store_true", help="judge: run the grader check instead of the real pairs")
    a = p.parse_args(argv[1:])
    a.models = [m.strip() for m in a.models.split(",") if m.strip()]
    if a.command in ("blind", "judge", "analyze") and not (a.run and re.fullmatch(r"[A-Za-z0-9._-]+", a.run)):
        p.error("--run RUN_ID needed")
    if a.command == "run" and (a.seed is None or a.budget_usd is None):
        p.error("run needs --seed and --budget-usd")
    if a.command == "blind" and a.seed is None:
        p.error("blind needs --seed")
    if a.command == "judge" and a.budget_usd is None:
        p.error("judge needs --budget-usd")
    return {"plan": cmd_plan, "isolation-check": cmd_isolation, "run": cmd_run, "blind": cmd_blind,
            "judge": cmd_judge, "analyze": cmd_analyze, "selftest": cmd_selftest}[a.command](a)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
