#!/usr/bin/env python3
"""Offline pre-check for the quality test (no model calls). See docs/ANALYSIS_PLAN_QUALITY.md.

Reports the reminder the published hook gives each q-1 prompt on a session's first message
(directive, conditional or none), and runs the quality harness's own offline self-test (blinding,
pairing, the position-bias rule and the analysis on made-up records).
Run: python3 -I tests/offline/precheck_quality.py [PATH_TO_PLUGIN]
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
plugin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "plugins", "capability-scout")


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


hook = load(os.path.join(plugin, "hooks", "scout-activate"), "scout_activate_q")
tasks = json.load(open(os.path.join(REPO, "tests", "quality", "tasks-q1.json")))["tasks"]
levels = {}
for t in tasks:
    msg, _ = hook.decide(t["prompt"], {})
    levels[t["id"]] = {None: "none", hook.FIRST_MSG: "directive", hook.NEW_TASK_MSG: "directive",
                       hook.MAYBE_MSG: "conditional"}.get(msg, "other")
    print(f"{t['id']}: {levels[t['id']]:11} {t['prompt'][:90]}")
counts = {k: list(levels.values()).count(k) for k in ("directive", "conditional", "none")}
print(f"q-1 first reminders: {counts}")
r = subprocess.run([sys.executable, "-I", os.path.join(REPO, "tests", "quality", "run_quality.py"), "selftest"],
                   capture_output=True, text=True)
print(r.stdout.strip())
sys.exit(r.returncode)
