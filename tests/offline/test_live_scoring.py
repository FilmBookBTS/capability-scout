#!/usr/bin/env python3
"""Offline tests for the scoring and isolation rules in tests/live/run_live.py, on made-up transcripts.

No model is called. Run: python3 -I tests/offline/test_live_scoring.py [IGNORED_PLUGIN_PATH]
"""
import json
import os
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
repo = os.path.dirname(os.path.dirname(here))
sys.path.insert(0, os.path.join(repo, "tests", "live"))
sys.dont_write_bytecode = True
import run_live as rl  # noqa: E402

results = []


def check(ok, name):
    results.append((bool(ok), name))


def stream(tools, skills=("capability-scout:capability-scout",), hook=False, result=True, error=False):
    lines = [{"type": "system", "subtype": "init", "model": "claude-test-model", "claude_code_version": "9.9.9",
              "skills": list(skills)}]
    if hook:
        lines.append({"type": "system", "subtype": "hook_response",
                      "output": json.dumps({"hookSpecificOutput": {"additionalContext": "Capability Scout: run it"}})})
    for name, inp in tools:
        lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}})
    if result:
        lines.append({"type": "result", "is_error": error, "total_cost_usd": 0.1, "num_turns": 3,
                      "modelUsage": {"claude-test-model": {}}, "result": "done"})
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
    f.close()
    r = rl.analyze(f.name)
    os.remove(f.name)
    return r


SK = ("Skill", {"skill": "capability-scout:capability-scout"})
READ = ("Read", {"file_path": "app.py"})

r = stream([SK, READ])
check(r["activated"] and r["scout_before_work"], "skill then Read: activated, scout before work")
r = stream([READ, SK])
check(r["activated"] and not r["scout_before_work"], "Read then skill: activated, not before work")
r = stream([("ToolSearch", {"query": "x"}), SK, READ])
check(r["scout_before_work"], "ToolSearch before the skill does not count as work")
r = stream([("Bash", {"command": "scout-probe digest x"}), READ])
check(not r["activated"] and r["scout_before_work"], "probe only: not activated (Skill call needed), but scout ran first")
r = stream([READ])
check(not r["activated"] and not r["scout_before_work"], "no scout: neither")
r = stream([("Skill", {"skill": "code-review"}), SK])
check(not r["scout_before_work"], "another skill first counts as work")
r = stream([("Skill", {"skill": "capability-scout-chat-text:capability-scout"})], skills=("capability-scout-chat-text:capability-scout",))
check(r["activated"], "chat-text namespace counts as activation")
r = stream([SK], hook=True)
check(r["hook_fired"], "hook reminder detected")
r = stream([SK])
check(not r["hook_fired"], "no hook event: hook_fired false")
check(r["init_model"] == "claude-test-model" and r["model_usage"] == ["claude-test-model"], "model id taken from the session")
check(r["claude_code_version"] == "9.9.9", "Claude Code version taken from the session")
r = stream([SK], result=False)
check(not r["has_result"], "missing result event is detected")

# Isolation rules
check(rl.isolation_problem("A", ["debug", "code-review"]) == "", "arm A with no scout skill: OK")
check("isolation failed" in rl.isolation_problem("A", ["anthropic-skills:capability-scout"]), "arm A with a synced copy: invalid")
check("isolation failed" in rl.isolation_problem("C", ["capability-scout:capability-scout", "anthropic-skills:capability-scout"]),
      "arm C with an extra synced copy: invalid")
check("not loaded" in rl.isolation_problem("B", ["debug"]), "arm B without the plugin skill: invalid")
check(rl.isolation_problem("T", ["capability-scout-chat-text:capability-scout"]) == "", "arm T with the chat text only: OK")
check("isolation failed" in rl.isolation_problem("T", ["capability-scout-chat-text:capability-scout", "capability-scout:capability-scout"]),
      "arm T with the plugin skill too: invalid")

# Schedule: same seed, same order; every combination present once per repeat
a = rl.schedule(["default", "m2"], ["A", "B", "C", "T"], 3, 7)
b = rl.schedule(["default", "m2"], ["A", "B", "C", "T"], 3, 7)
c = rl.schedule(["default", "m2"], ["A", "B", "C", "T"], 3, 8)
key = lambda s: (s["task"]["id"], s["arm"], s["model"], s["rep"])  # noqa: E731
check([key(x) for x in a] == [key(x) for x in b], "same seed gives the same order")
check([key(x) for x in a] != [key(x) for x in c], "a different seed gives a different order")
check(len(set(map(key, a))) == len(a), "no duplicate sessions in the schedule")
_, items = rl.load_tasks()
check(len(a) == len(items) * 4 * 2 * 3, "schedule size = tasks x arms x models x repeats")
check(sum(x["substantive"] for x in items) >= 30 and sum(not x["substantive"] for x in items) >= 10,
      "task set has at least 30 substantive and 10 non-substantive prompts")
ids = {x["id"] for x in items}
check({"P1-security", "P2-unavailable", "P3-missing", "P4-approval", "P5-redundant", "P7-testing", "P8-multistep"} <= ids,
      "the seven substantive phase-1 tasks are included")

# The session never carries the hook variable in arm C. 0.5.5: the environment inside the sandbox is
# built from scratch, the plugin path is the sandbox's own, and the tool list and MCP are restricted.
check(rl.arm_env("C") == {} and rl.arm_env("A") == {}, "arms A and C: hook variable unset")
check(rl.arm_env("B") == {"CAPABILITY_SCOUT_HOOK": "off"}, "arm B: hook variable is off")
env = rl.sandbox.sandbox_env(rl.arm_env("C"))
check(not any(k in env for k in rl.SYNC_VARS) and env["CLAUDE_CONFIG_DIR"] == rl.sandbox.CONFIG,
      "arm C: synced skills and plugins off, config isolated")
settings = rl.sandbox.claude_settings()
cmd = rl.session_cmd("A", "hi", "default", settings)
check("--plugin-dir" not in cmd and "--model" not in cmd, "arm A, default model: no plugin, no --model")
check(cmd[cmd.index("--tools") + 1] == ",".join(rl.TOOLS) and "--strict-mcp-config" in cmd
      and json.loads(cmd[cmd.index("--settings") + 1]) == settings, "0.5.5: --tools, --strict-mcp-config and --settings passed")
cmd = rl.session_cmd("T", "hi", "claude-opus-5-5", settings)
check(cmd[cmd.index("--plugin-dir") + 1] == rl.CHAT_MOUNT and cmd[cmd.index("--model") + 1] == "claude-opus-5-5",
      "arm T, Opus: chat plugin (sandbox path) and exact model id")
cmd = rl.session_cmd("C", "hi", "default", settings)
check(cmd[cmd.index("--plugin-dir") + 1] == rl.PLUGIN_MOUNT, "arm C: plugin at its sandbox path")

# 0.5.0: Edit/Write count as work tools, parallel budget reservation caps spend, and multi-level resume chains resolve.
check(not stream([("Edit", {"file_path": "app.py"}), SK])["scout_before_work"],
      "0.5.0: Edit before skill counts as work (scout_before_work false)")
check(not stream([("Write", {"file_path": "out.txt"}), SK])["scout_before_work"],
      "0.5.0: Write before skill counts as work (scout_before_work false)")
a1, res1 = rl.reserve_budget(0.0, 0.0, 2.00, 1.50)
a2, res2 = rl.reserve_budget(0.0, res1, 2.00, 1.50)
a3, res3 = rl.reserve_budget(0.0, res2, 2.00, 1.50)
check((a1, a2, a3) == (1.50, 0.50, None) and res2 == 2.00 and res3 == 2.00,
      "0.5.0: worker budget reservation caps concurrent workers at total budget_usd")
# 0.5.1 (Codex audit F16, F18, F22): exact skill matching, probe detection, command categories, budget rounding.
r = stream([("Read", {"file_path": "notes/capability-scout.md"}), READ])
check(not r["activated"] and not r["scout_before_work"], "0.5.1: 'capability-scout' in a file path is not the skill")
r = stream([("Skill", {"skill": "code-review", "args": "see capability-scout docs"}), READ])
check(not r["activated"], "0.5.1: 'capability-scout' in another skill's arguments is not activation")
r = stream([("Bash", {"command": "grep -r scout-probe ."}), READ])
check(not r["scout_before_work"], "0.5.1: grepping for scout-probe is not running the probe")
r = stream([("Bash", {"command": "/x/bin/scout-probe inventory"}), READ])
check(r["scout_before_work"], "0.5.1: running scout-probe by path counts")
r = stream([("Bash", {"command": "FOO=1 cat /Users/someone/private/secret-plan.txt"})])
check(r["tools"] == ["Bash:cat"], "0.5.1: Bash calls are recorded by program name only, without arguments")
a1, _ = rl.reserve_budget(0.0, 0.0, 1.005, 1.50)
check(a1 == 1.00, "0.5.1: allowance rounds down to whole cents")
a1, _ = rl.reserve_budget(0.996, 0.0, 1.00, 1.50)
check(a1 is None, "0.5.1: less than a cent left reserves nothing")
with tempfile.TemporaryDirectory() as rd:
    for name, payload in (
        ("r1", {"run_id": "r1", "resumes": None, "order": [[1, "T1", "C", "m", 1]]}),
        ("r2", {"run_id": "r2", "resumes": "r1", "order": [[2, "T2", "C", "m", 1]]}),
        ("r3", {"run_id": "r3", "resumes": "r2", "order": [[3, "T3", "C", "m", 1]]}),
        ("other", {"run_id": "other", "resumes": None, "order": []}),
    ):
        os.makedirs(os.path.join(rd, name))
        json.dump(payload, open(os.path.join(rd, name, "manifest.json"), "w"))
    root_id, root_m, fam = rl.resolve_resume_family(rd, "r3")
    check(root_id == "r1" and root_m["run_id"] == "r1" and fam == {"r1", "r2", "r3"},
          "0.5.0: multi-level resume resolves to root manifest and collects entire resume family")

failed = [n for ok, n in results if not ok]
print(f"{len(results) - len(failed)}/{len(results)} passed")
for n in failed:
    print("FAIL", n)
sys.exit(1 if failed else 0)
