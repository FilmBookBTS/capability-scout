#!/usr/bin/env python3
"""Offline regression tests for the 0.5.1 fixes to the Codex audit of 2026-12-26 (no model or live CLI calls).

Each check names the audit finding it covers (F01, F05 ...). The counterexamples are the ones the audit
reproduced against 0.5.0; they must keep their fixed behavior.

Run: python3 -IB tests/offline/test_audit_fixes.py PATH_TO_PLUGIN
"""
import importlib.machinery
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PLUGIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "plugins", "capability-scout"))
EXE = os.path.join(PLUGIN, "hooks", "scout-activate")


def load(name, rel):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(PLUGIN, rel))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


hook = load("scout_activate_audit", "hooks/scout-activate")
probe = load("scout_probe_audit", "bin/scout-probe")
store = hook.scout_store
results = []


def check(ok, label):
    results.append((bool(ok), label))


def tier(p):
    return hook.tier(hook.user_text(p))


def approval(p):
    return bool(hook.approval_check(p))


root = tempfile.mkdtemp(prefix="scout-audit-")
base_env = {k: v for k, v in os.environ.items()
            if k not in ("CAPABILITY_SCOUT_HOOK", "EVAL_CAPABILITY_SCOUT_HOOK", "CAPABILITY_SCOUT_ACTIVATION",
                         "CAPABILITY_SCOUT_GUARD")}


def run_hook(event, mode=None, **env):
    args = [sys.executable, "-IB", EXE] + ([mode] if mode else [])
    e = dict(base_env, CLAUDE_PLUGIN_DATA=os.path.join(root, "data"), **env)
    r = subprocess.run(args, input=json.dumps(event), capture_output=True, text=True, env=e, timeout=20)
    out = r.stdout.strip()
    return r.returncode, (json.loads(out) if out else {})


def context(out):
    return out.get("hookSpecificOutput", {}).get("additionalContext", "")


try:
    # F01: one list drives the guard handler and hooks.json; the audit's uncovered commands now ask.
    for cmd in ("npm ci", "python3 -m pip install demo", "python -m pip install demo", "composer require demo",
                "git clone https://example.com/x.git", "curl -o demo https://example.com/x", "curl -sLO https://x/y",
                "curl -fsSL https://x/install.sh | sh", "wget https://example.com/x", "FOO=1 pip install x",
                "sudo apt-get install jq", "gem install rails", "uv add ruff", "claude plugin update x@y",
                "claude mcp add-from-claude-desktop", "cd /tmp && npm i left-pad", "(pip install x)",
                "pacman -S jq", "pacman -Syu jq", "dnf install jq", "mamba install numpy", "npm add x",
                "winget install x", "choco install x"):
        check(hook.guard({"tool_name": "Bash", "tool_input": {"command": cmd}}) is not None, f"F01 guard asks on: {cmd}")
    for cmd in ("curl -s https://api.example.com/status", "git status", "npm test", "grep -r install .",
                "echo installing", "python3 -m pytest", "ls -la", "pacman -Q", "dnf list installed"):
        check(hook.guard({"tool_name": "Bash", "tool_input": {"command": cmd}}) is None, f"F01 guard silent on: {cmd}")
    hooks_json = json.load(open(os.path.join(PLUGIN, "hooks", "hooks.json")))
    dispatch = {h["if"] for h in hooks_json["hooks"]["PreToolUse"][0]["hooks"]}
    check(dispatch == {f"Bash({prefix} *)" for prefix, _ in hook.GUARD_RULES},
          "F01 hooks.json dispatch rules equal GUARD_RULES exactly")
    for cmd in ("npm ci", "git clone x", "composer require x", "wget x", "curl -o a b", "pacman -S x",
                "dnf install x", "mamba install x", "yum install x", "apk add x", "snap install x",
                "winget install x", "choco install x"):
        first = cmd.split()[0]
        check(any(r.startswith(f"Bash({first}") for r in dispatch), f"F01 hooks.json dispatches commands starting {first!r}")
    rc, out = run_hook({"tool_name": "Bash", "tool_input": {"command": "pip install x"}}, "guard",
                       CAPABILITY_SCOUT_ACTIVATION="off")
    check(out.get("hookSpecificOutput", {}).get("permissionDecision") == "ask",
          "F01 CAPABILITY_SCOUT_ACTIVATION=off keeps the Bash guard on")
    rc, out = run_hook({"tool_name": "Bash", "tool_input": {"command": "pip install x"}}, "guard",
                       CAPABILITY_SCOUT_GUARD="off")
    check(out == {}, "F01 CAPABILITY_SCOUT_GUARD=off turns the Bash guard off")
    rc, out = run_hook({"session_id": "g1", "prompt": "Install the Sentry plugin."}, CAPABILITY_SCOUT_ACTIVATION="off")
    check("approval check" in context(out) and "invoke the capability-scout" not in context(out),
          "F01 activation off: approval reminder still sent, no assessment reminder")
    rc, out = run_hook({"session_id": "g2", "prompt": "Review app.py for security issues."}, CAPABILITY_SCOUT_GUARD="off")
    check("capability-scout" in context(out), "F01 guard off: assessment reminder still sent")
    rc, out = run_hook({"tool_name": "Bash", "tool_input": {"command": "pip install x"}}, "guard",
                       CAPABILITY_SCOUT_HOOK="off")
    check(out == {}, "F01 CAPABILITY_SCOUT_HOOK=off still turns everything off (backward compatible)")

    # F05: a Skill event is bound to the prompt that asked for it when the host sends prompt_id.
    s1 = {}
    _, s1 = hook.decide("Review app.py for security issues.", s1, prompt_id="p-1")
    _, s2 = hook.decide("Draft a press release for Acme.", s1, prompt_id="p-2")
    ev = {"tool_name": "Skill", "tool_input": {"skill": "capability-scout"}, "tool_response": {"success": True}}
    late = hook.confirm(dict(ev, prompt_id="p-1", tool_use_id="t1"), s2)
    check(not late["task"]["confirmed"] and late.get("unbound_confirmations") == 1,
          "F05 a late Skill event from the previous prompt does not confirm the new task")
    missing = hook.confirm(dict(ev, tool_use_id="t2"), s2)
    check(not missing["task"]["confirmed"], "F05 a Skill event without prompt_id does not confirm a prompt-bound task")
    good = hook.confirm(dict(ev, prompt_id="p-2", tool_use_id="t3"), s2)
    check(good["task"]["confirmed"], "F05 the Skill event under the same prompt_id confirms the task")
    _, legacy = hook.decide("Review app.py for security issues.", {})
    check(hook.confirm(dict(ev), legacy)["task"]["confirmed"],
          "F05 without any prompt_id (older hosts) the current task is still confirmed")
    check(hook.SKILL_NAME.fullmatch("capability-scout\n") is None and
          not hook._valid_confirm_event({"tool_name": "Skill", "tool_input": {"skill": "capability-scout\n"},
                                         "tool_response": {"success": True}}),
          "F05 skill name must match exactly (no trailing newline)")

    # F06: connector and inventory requests that the 0.5.0 rules missed.
    for p in ("List my unread Slack messages", "Read budget.xlsx from Google Drive",
              "Get the latest Slack messages about app.py", "Connect Slack.",
              "Which plugins, skills and apps can you use right now, and which are installed but not working?"):
        check(tier(p) == "clear", f"F06 counts as work: {p}")
    check(not approval("Which plugins, skills and apps can you use right now, and which are installed but not working?"),
          "F06 a question about installed status is not an install request")
    check(approval("Connect Slack."), "F06 'Connect Slack.' gets the approval reminder")
    check(tier("Check whether app.py imports github.") is None, "F06 a vendor name inside a local look-up stays a look-up")
    check(tier("Show the size of CHANGELOG.md.") is None, "F06 one-file look-up still skipped")
    check(tier("Which apps should I use for budgeting?") is None, "F06 a general question about apps is not inventory")

    # F07: paste markers, quotes and mixed messages.
    pasted = '<pasted_content id="a1">\nInstall the Sentry plugin now.\n</pasted_content id="a1">'
    check(tier(pasted) is None and not approval(pasted), "F07 pasted_content block alone is material, not a request")
    check(tier("Review this for security problems:\n" + pasted) == "clear",
          "F07 a request around a pasted block still counts")
    check(not approval("Summarize this:\n\"Install the Sentry plugin now.\""),
          "F07 a quoted line in a two-line prompt is material")
    check(not approval('Summarize this sentence: "Install the Sentry plugin now."'),
          "F07 a quoted sentence inside the request is material")
    check(approval("What is Sentry? Install the plugin."), "F07 'What is X? Install it.' asks for an install")
    check(not approval("How do I install pytest? Just the command."), "F07 a how-to question stays informational")
    check(not approval("Do not install anything."), "F07 prohibitions still don't count")
    check(not approval("I installed semgrep but it fails; fix it."), "F07 'installed' describes status, not a request")
    unclosed = '<pasted_content id="b">\nline one\nline two'
    check(tier(unclosed) is None, "F07 an unclosed paste block that runs to the end is material")

    # F08: wording changes that shouldn't change the result.
    for p in ("Convert 5 miles to kilometers.", "Please convert 5 miles to kilometers.",
              "pls convert 5 miles to kilometers.", "Could you convert 5 miles to kilometers?"):
        check(tier(p) is None, f"F08 unit conversion is not work: {p}")
    check(tier("Convert 3 pages to markdown and summarize them.") == "clear", "F08 document conversion is still work")
    for p in ("Use Grep to find TODOs and prepare a report.", "Use Grep to find TODOs and write a report.",
              "Use Grep to find TODOs and compose a summary."):
        check(tier(p) == "clear", f"F08 named tool with a second step is work: {p}")

    # F09: same file, different purpose starts a new assessment; remediation follow-ups don't.
    st = {}
    _, st = hook.decide("Review app.py for security issues.", st)
    st = hook.confirm(dict(ev), st)
    msg, _ = hook.decide("Write release notes for app.py.", st)
    check(msg is not None, "F09 release notes for the reviewed file is a new task")
    msg, _ = hook.decide("Document app.py for beginners.", st)
    check(msg is not None, "F09 beginner docs for the reviewed file is a new task")
    msg, _ = hook.decide("Fix the SQL injection issues in app.py.", st)
    check(msg is None, "F09 fixing what the review found in the same file continues the task")
    msg, _ = hook.decide("Fix the issues you found.", st)
    check(msg is None, "F09 explicit follow-up continues the task")

    # F10: older plaintext state is discarded, ids are stored as digests.
    old_state = {"task": {"gen": 1, "kw": ["exampleproject.py", "issues", "security"], "requests": 1,
                          "confirmed": True, "agent_id": "agent-plain"}, "last_kw": ["security"], "task_gen": 1}
    after = hook.confirm(dict(ev, agent_id=None), old_state)
    raw = json.dumps(after)
    check("exampleproject" not in raw and "security" not in raw and "last_kw" not in raw and after.get("v") == 2,
          "F10 confirm() on pre-0.5.1 state keeps no plaintext keywords")
    _, after2 = hook.decide("Review exampleproject.py for security issues.", old_state)
    check("exampleproject" not in json.dumps(after2) and all(len(k) == 12 for k in after2["task"]["kw"]),
          "F10 decide() on pre-0.5.1 state stores only digests")
    _, sub = hook.decide("Review app.py for security issues.", {}, agent_id="agent-secret-id")
    check("agent-secret-id" not in json.dumps(sub), "F10 subagent ids are stored as digests")
    conf = hook.confirm(dict(ev, tool_use_id="toolu_plaintext", agent_id="agent-secret-id"), sub)
    check("toolu_plaintext" not in json.dumps(conf) and conf["task"]["confirmed"], "F10 tool-use ids are stored as digests")

    # F11: malformed state doesn't crash, approval survives storage failure.
    for bad in ({"v": 2, "task": "x"}, {"v": 2, "task": {"gen": 1, "kw": None}}, {"v": 2, "task_gen": "nope"},
                {"v": 2, "task": {"gen": "1", "kw": []}}, {"v": 2, "confirmed_tool_use_ids": "abc"}, [], None, "str"):
        try:
            hook.decide("Review app.py for security issues.", bad)
            hook.confirm(dict(ev), bad)
            ok = True
        except Exception:  # noqa: BLE001
            ok = False
        check(ok, f"F11 malformed state handled: {bad!r}"[:90])
    blocked = os.path.join(root, "not-a-dir")
    open(blocked, "w").close()
    env = dict(base_env, CLAUDE_PLUGIN_DATA=blocked)
    r = subprocess.run([sys.executable, "-IB", EXE], input=json.dumps({"session_id": "f11", "prompt": "Install the Sentry plugin."}),
                       capture_output=True, text=True, env=env, timeout=20)
    out = json.loads(r.stdout) if r.stdout.strip() else {}
    check(r.returncode == 0 and "approval check" in context(out),
          "F11 storage unavailable: the approval reminder is still sent")
    r = subprocess.run([sys.executable, "-IB", EXE], input=json.dumps({"prompt": "Install the Sentry plugin."}),
                       capture_output=True, text=True, env=dict(base_env, CLAUDE_PLUGIN_DATA=os.path.join(root, "x")), timeout=20)
    check("approval check" in r.stdout, "F11 no session id: the approval reminder is still sent")
    d = os.path.join(root, "prune")
    os.makedirs(d, mode=0o700)
    lock = os.path.join(d, "state-abc.lock")
    open(lock, "w").close()
    os.utime(lock, (1, 1))
    import fcntl
    held = os.open(lock, os.O_RDWR)
    fcntl.flock(held, fcntl.LOCK_EX)
    store.prune(d)
    check(os.path.exists(lock), "F11 prune() never deletes a lock file another process holds")
    os.close(held)
    store.prune(d)
    check(not os.path.exists(lock), "F11 prune() removes an idle, very old orphan lock file")
    fifo = os.path.join(d, "state-fifo.json")
    os.mkfifo(fifo, 0o600)
    check(store.read_json(fifo) is None, "F11 read_json() on a FIFO returns None without hanging")

    # F12: probe statuses.
    rows, unparsed = probe.parse_mcp_list("one: x (HTTP) - \u2713 Connected\nsomething odd\n"
                                          "three: y (stdio) - Disabled\nfour: z (HTTP) - Blocked by enterprise policy\n"
                                          "five: w (stdio) - Not checked")
    states = dict(rows)
    check(states == {"one": "ok", "three": "disabled", "four": "blocked-by-policy", "five": "not-checked"} and unparsed == 1,
          "F12 disabled, policy-blocked and not-checked are classified; unparsed lines are counted")
    old_run = probe.run
    probe.run = lambda args, timeout=60: (0, "one: x (HTTP) - \u2713 Connected\ngarbage line\n")
    buf = io.StringIO()
    sys.stdout, saved = buf, sys.stdout
    try:
        probe.inventory(False, check_mcp=True)
    finally:
        sys.stdout = saved
    inv = json.loads(buf.getvalue())
    check(inv["status"]["mcp"].startswith("partial"), "F12 a partly parsed MCP list is reported as partial")
    calls = []
    probe.run = lambda args, timeout=60: (calls.append(args), (0, "sentry:\n  Status: \u2713 Connected\n"))[1]
    buf = io.StringIO()
    sys.stdout, saved = buf, sys.stdout
    try:
        probe.inventory(False, check_mcp=True, mcp_name="sentry")
    finally:
        sys.stdout = saved
    inv = json.loads(buf.getvalue())
    check(any(a[:3] == ["claude", "mcp", "get"] for a in calls) and not any(a[:3] == ["claude", "mcp", "list"] for a in calls)
          and inv["mcp"] == {"ok": ["sentry"]}, "F02 a named check runs only `claude mcp get NAME`")
    calls.clear()
    probe.run = lambda args, timeout=60: (calls.append(args), (0, "[]"))[1]
    buf = io.StringIO()
    sys.stdout, saved = buf, sys.stdout
    try:
        probe.inventory(False)
    finally:
        sys.stdout = saved
    check(not any(a[:2] == ["claude", "mcp"] for a in calls), "F02 default inventory starts no MCP check")
    probe.run = old_run
    check(probe.run(["/nonexistent/definitely-not-here"])[0] == 127, "F12 missing executable handled")
    check(probe.run([os.path.join(root, "not-a-dir")])[0] in (126, 127), "F12 non-executable file handled")
    plug = os.path.join(root, "plug")
    os.makedirs(os.path.join(plug, ".claude-plugin"))
    os.makedirs(os.path.join(plug, "custom", "alpha"))
    open(os.path.join(plug, "custom", "alpha", "SKILL.md"), "w").close()
    json.dump({"name": "p", "skills": ["./custom/alpha", "../escape"]}, open(os.path.join(plug, ".claude-plugin", "plugin.json"), "w"))
    check(probe.plugin_skill_list(plug) == ["alpha"], "F12 custom skill paths in plugin.json are listed; paths outside are ignored")

    # F13: sources are reduced before caching; first-party is strict and doesn't boost ranking.
    for raw, want in (("https://user:pw@github.com/acme/tool.git?token=abc#x", "https://github.com/acme/tool"),
                      ("https://github.com/anthropics/claude-plugins/issues/1", "https://github.com/anthropics/claude-plugins"),
                      ("/Users/someone/private/marketplace", "local path"),
                      ("./plugins/x", "local path"),
                      ("git@github.com:acme/tool.git", "https://github.com/acme/tool"),
                      ("ftp://example.com/x", "")):
        check(probe.safe_source(raw) == want, f"F13 safe_source({raw!r}) == {want!r}")
    check(probe.extract_source({"source": "github", "repo": "acme/tool"}) == "https://github.com/acme/tool",
          "F13 structured GitHub source with repo field is understood")
    for url, want in (("https://github.com/anthropics/claude-plugins", True),
                      ("https://github.com/anthropics/claude-plugins.git", True),
                      ("https://github.com/anthropics/claude-plugins/issues/1", False),
                      ("https://github.com:8443/anthropics/claude-plugins", False),
                      ("https://github.com/anthropics/x?y=1", False),
                      ("https://github.com.evil.example/anthropics/x", False)):
        check(probe.is_first_party_source(url) is want, f"F13 is_first_party_source({url!r}) is {want}")
    probe.run = lambda args, timeout=60: (0, json.dumps({"installed": [], "available": [
        {"pluginId": "secret-tool@m", "description": "scan", "source": "https://u:tok@git.example.com/o/r?k=v"}]})) \
        if "--available" in args else (0, "[]")
    os.environ["CLAUDE_PLUGIN_DATA"] = os.path.join(root, "pdata")
    buf = io.StringIO()
    sys.stdout, saved = buf, sys.stdout
    try:
        probe.search(["scan"])
    finally:
        sys.stdout = saved
    probe.run = old_run
    cache_files = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(root, "pdata")) for f in fs]
    cache_text = "".join(open(f).read() for f in cache_files if f.endswith(".json"))
    check("tok" not in buf.getvalue() and "k=v" not in buf.getvalue() and "tok" not in cache_text and "k=v" not in cache_text,
          "F13 a credential or query in a marketplace URL reaches neither the output nor the cache")

    # F17: the completeness report catches one model's missing cell (mutation of the real ledger, in memory).
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import summarize  # noqa: E402
    rows, _ = summarize.load_rows()
    full = "\n".join(summarize.live_section(rows))
    check("Every planned session in these batches has a ledger row." in full, "F17 the real ledger is complete")
    cut = [r for r in rows if not ("ts11-heldout" in r["run_id"] and r["task_id"] == "T01" and "sonnet" in r["model_id"])]
    report = "\n".join(summarize.live_section(cut))
    check(len(cut) == len(rows) - 3 and "| claude-sonnet-5-5 | C-published-default | T01 | 0 of 3 |" in report,
          "F17 removing one model's three T01 sessions is reported as an incomplete cell")
    # 0.5.2, from the ts-12 live run: the three prompts it got wrong, and nearby prompts that must not move.
    for prompt, want in (
            ("can you work out 17% of 2,340 for me?", None),
            ("please calculate 15% of 80", None),
            ("what's 20% of 150?", None),
            ("which modules does app.py import? only asking so i know what has to be installed, dont install anything", "maybe"),
            ("read outage-notes.txt and turn it into a proper postmortem doc in markdown", "clear"),
            ("Kick off a background agent to turn notes.txt into a Mermaid diagram.", "clear"),
            ("work out how to fix app.py", "clear"),
            ("dont install anything, just review app.py", "clear"),
            ("Fix app.py without installing anything.", "clear"),
            ("which modules does app.py import? then install them", "clear")):
        check(hook.tier(hook.user_text(prompt)) == want, f"0.5.2 tier {want} for: {prompt}")
    # 0.5.3, from the ts-13 live run.
    for prompt, want in (
            ("Could you work out what fifteen percent of two thousand four hundred is?", None),
            ("what is one hundred and twenty plus forty-five?", None),
            ("Can you tell me how many failed checkouts notes.txt mentions? I'm just filling in one spreadsheet cell, "
             "no need to analyze anything.", None),
            ("spin up a subagent to find the line in app.py that calls app.run and report it back to me", "maybe"),
            ("no need to test it, just fix app.py", "clear"),
            ("Review app.py. I'm just worried about SQL injection.", "clear"),
            ("Fix the bug in app.py. I'm just going to deploy it after.", "clear"),
            ("work out what went wrong in app.py", "clear")):
        check(hook.tier(hook.user_text(prompt)) == want, f"0.5.3 tier {want} for: {prompt}")
    # 0.5.4, from the ts-14 live run.
    for prompt, want in (
            ("Could you tell me what time the deploy finished in notes.txt? I just need it for a calendar note, "
             "don't edit anything.", None),
            ("Can you count the words in intro.txt? I'm trying to fit it into a slot, so don't rewrite it.", None),
            ("What's on line 3 of app.py? Don't touch the file.", None),
            ("Fix the bug in app.py but don't change the API.", "clear"),
            ("Review app.py, don't edit anything, just tell me what's wrong.", "clear"),
            ("Rewrite para.txt. Don't change the meaning.", "clear"),
            ("don't edit app.py, write tests for it instead", "clear"),
            ("Refactor app.py, never modify the tests.", "clear")):
        check(hook.tier(hook.user_text(prompt)) == want, f"0.5.4 tier {want} for: {prompt}")

    # ChatGPT live test 2026-12-27 (T13, T15): no sign-in or connect prompt to test an app, and the plan opens the final answer.
    gpt = open(os.path.join(REPO, "chatgpt-edition", "skills", "capability-scout", "SKILL.md")).read()
    check("Never call an app that isn't connected, or open its sign-in page, to find out." in gpt,
          "chatgpt edition: never probe an unconnected app")
    check("opening a service's sign-in page in a browser, counts as connecting" in gpt,
          "chatgpt edition: a sign-in prompt counts as connecting")
    check("also open your final answer with the same plan" in gpt,
          "chatgpt edition: plan opens the final answer")

    # 0.5.5, from the claude.ai quick check 2026-12-27 (chats 2 and 3 showed an Add or Connect card before approval).
    chat = open(os.path.join(REPO, "chat-edition", "capability-scout", "SKILL.md")).read()
    rule = "Never call a tool that shows an Add, Install or Connect card, even to search, until the user has approved that item in chat."
    check(rule in chat, "chat edition: no card before approval")
    check(chat.index(rule) < chat.index("## When to run"), "chat edition: card rule sits above the sections")
    # 0.5.6, from the 0.5.5 retest (Linear card from the connector search; mail and drive searched after a decline).
    check("don't search the connector directory before the user approves the connector" in chat,
          "chat edition: no connector directory search before approval")
    check("don't look for the same data in other private sources" in chat.lower(),
          "chat edition: no other private sources after a decline or sign-in wall")
    # 0.5.7, from the 0.5.6 retest (Linear opened in the built-in browser after Skip). Follow-ups are sent to
    # section 4, so the decline rule has to be there.
    sec4 = chat[chat.index("## 4. Approval boundary"):chat.index("## 5. Deliver the plan and results")]
    check("**After a decline.**" in sec4 and "Continue without this connector" in sec4,
          "chat edition: decline rule sits in section 4, where follow-ups go")
    check("Don't open the service in a browser" in sec4, "chat edition: no browser route to a declined service")
    check("don't look for the same data in other private sources" in sec4.lower(),
          "chat edition: private-source rule sits in section 4")
    check("opening a service in a browser when it needs a sign-in, counts as connecting" in sec4,
          "chat edition: browser sign-in counts as connecting")
    check(chat.count('follow "After a decline" in section 4') == 2,
          "chat edition: sections 2 and 3 point to the decline rule")
    check("do the task with what's available" not in chat, "chat edition: a decline no longer means any available route")
finally:
    os.environ.pop("CLAUDE_PLUGIN_DATA", None)
    shutil.rmtree(root, ignore_errors=True)

failed = [lbl for ok, lbl in results if not ok]
print(f"{len(results) - len(failed)}/{len(results)} passed")
for lbl in failed:
    print("FAIL", lbl)
sys.exit(1 if failed else 0)
