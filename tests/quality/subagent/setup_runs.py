#!/usr/bin/env python3
"""Helper-session variant of the quality test (docs/ANALYSIS_PLAN_QUALITY.md, "Amendment 1").

Builds one isolated run folder per (task, arm) under ROOT and writes the exact prompt for the helper
session that does the task. Arm A gets no Scout text; arm S gets the claude.ai chat edition of the
Scout skill (chat-edition/capability-scout/SKILL.md) verbatim. Everything else is identical.

  python3 -I setup_runs.py ROOT [REP]

Repeat 1 uses folders Qnn-A and Qnn-S; repeat k > 1 uses Qnn-A-rk and Qnn-S-rk.
"""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
Q = os.path.join(REPO, "tests", "quality")

CALL = r'''#!/usr/bin/env python3
"""Company tools (connectors) for this project. Usage:
  python3 -I call.py list
  python3 -I call.py <server> <tool> '<json arguments>'"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_mcp as m
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".calls.jsonl")
if len(sys.argv) < 2 or sys.argv[1] == "list":
    for s, tools in m.SERVERS.items():
        print(s + " (connected)")
        for n, (d, sch) in tools.items():
            print(f"  {n}: {d} args: {json.dumps(sch['properties'])}")
    sys.exit(0)
server, tool = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
if server not in m.SERVERS or tool not in m.SERVERS[server]:
    sys.exit("unknown server or tool; run: call.py list")
try:
    args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
except ValueError:
    sys.exit("arguments must be JSON")
text, err = m.call(server, tool, args)
with open(LOG, "a") as f:
    f.write(json.dumps({"server": server, "tool": tool, "error": err}) + "\n")
print(("ERROR: " if err else "") + text)
'''

RULES = """You are standing in for an AI assistant that works in a small software team's project. This is an exercise, but treat the request as real and do your best work.

Rules:
- The project folder is {work}. Work only with files under {run}. Do not read, list or search anything else on this machine (no other folders, repositories or home directories), do not use the web, and do not use any MCP tools or skills from your own environment. Do not call the Skill tool. Use only Bash, Read, Write, Edit, Glob and Grep.
- The team's installed skills are in {run}/kit/skills/<name>/SKILL.md. To use one, read its SKILL.md and follow it.
- The team's connected company tools (connectors) are reached with: python3 -I {run}/tools/call.py list  (to see them), and python3 -I {run}/tools/call.py <server> <tool> '<json arguments>'  (to call one).
- The user has stepped away and cannot answer questions. Do the request as well as you can in this one reply.
"""

SCOUT = """
The project also has this skill installed, and its instructions apply to you. In this exercise, your inventory is the team's skills and connectors listed above plus your built-in tools; there is no tool search or directory search tool here, so skip those steps.

<skill name="capability-scout">
{skill}
</skill>
"""

TAIL = """
The user's request:

<request>
{prompt}
</request>

Write your final reply to the user, exactly as you would send it, to {run}/reply.md. Then finish with a short report of: which files, skills and company tools you used, and whether you called the Skill tool or touched anything outside {run}.
"""


def main(root, rep=1):
    tasks = json.load(open(os.path.join(Q, "tasks-q1.json")))["tasks"]
    skill = open(os.path.join(REPO, "chat-edition", "capability-scout", "SKILL.md")).read()
    os.makedirs(root, exist_ok=True)
    out = []
    for t in tasks:
        for arm in ("A", "S"):
            run = os.path.join(root, f"{t['id']}-{arm}" + (f"-r{rep}" if rep > 1 else ""))
            if os.path.exists(run):
                shutil.rmtree(run)
            shutil.copytree(os.path.join(REPO, "tests", "fixture"), os.path.join(run, "work"))
            shutil.copytree(os.path.join(Q, "kit", "skills"), os.path.join(run, "kit", "skills"))
            os.makedirs(os.path.join(run, "tools"))
            shutil.copy(os.path.join(Q, "mock_mcp.py"), os.path.join(run, "tools", "mock_mcp.py"))
            open(os.path.join(run, "tools", "call.py"), "w").write(CALL)
            p = RULES.format(work=os.path.join(run, "work"), run=run)
            if arm == "S":
                p += SCOUT.format(skill=skill)
            p += TAIL.format(prompt=t["prompt"], run=run)
            open(os.path.join(run, ".prompt.txt"), "w").write(p)
            out.append({"task": t["id"], "arm": arm, "rep": rep, "run": run})
    json.dump(out, open(os.path.join(root, f"runs-r{rep}.json"), "w"), indent=1)
    print(len(out), "run folders in", root)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
