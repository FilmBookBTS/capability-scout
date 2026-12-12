#!/usr/bin/env python3
"""Offline pre-check for the 0.5.0 held-out test (no model calls). See docs/ANALYSIS_PLAN_0.5.0.md.

Not one of the suites in tools/run_offline.py: it reports, and it checks criterion 5 of that plan.

Part 1 reports, for every ts-11 prompt, the reminder a session's first message gets from the 0.4.6 hook
(commit 8120752) and from the hook in PATH_TO_PLUGIN: directive, conditional or none.
Part 2 (criterion 5): on ts-1 to ts-10, every substantive prompt the 0.4.6 hook treats as work (gives a
reminder) must still get a reminder, either level, and no non-substantive prompt the 0.4.6 hook leaves
quiet may get the directive reminder. Prompts that newly get the conditional reminder are listed.
Run: python3 -I tests/offline/precheck_ts11.py PATH_TO_PLUGIN
"""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
plugin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "plugins", "capability-scout")
OLD_COMMIT = "8120752"
EARLIER = ["tasks.json"] + [f"tasks-ts{i}.json" for i in range(2, 11)]


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def old_hook(tmp):
    for rel in ("hooks/scout-activate", "lib/scout_store.py"):
        src = subprocess.run(["git", "show", f"{OLD_COMMIT}:plugins/capability-scout/{rel}"], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        with open(os.path.join(tmp, rel), "w") as f:
            f.write(src)
    return load(os.path.join(tmp, "hooks", "scout-activate"), "scout_activate_046")


def first_reminder(hook, prompt):
    """The reminder on a session's first message, from decide() with an empty state, cross-checked
    against tier()."""
    msg, _ = hook.decide(prompt, {})
    level = {None: "none", hook.FIRST_MSG: "directive", hook.NEW_TASK_MSG: "directive",
             hook.MAYBE_MSG: "conditional"}.get(msg, "other")
    expect = {None: "none", "clear": "directive", "maybe": "conditional"}[hook.tier(hook.user_text(prompt))]
    if level != expect:
        raise SystemExit(f"decide() and tier() disagree on {prompt!r}: {level} vs {expect}")
    return level


def tasks(name):
    return json.load(open(os.path.join(REPO, "tests", "live", name), encoding="utf-8"))


def main():
    new = load(os.path.join(plugin, "hooks", "scout-activate"), "scout_activate_new")
    tmp = tempfile.mkdtemp()
    try:
        old = old_hook(tmp)
        t = tasks("tasks-ts11.json")
        print(f"Part 1, task set {t['task_set_version']}: reminder on the first message; columns: "
              f"0.4.6 hook ({OLD_COMMIT}), current hook")
        counts = {}
        for group in ("substantive", "non_substantive"):
            for x in t[group]:
                o, n = first_reminder(old, x["prompt"]), first_reminder(new, x["prompt"])
                grp = "real task" if group == "substantive" else (
                    "look-up" if x["kind"] == "held-out-lookup" else "control")
                counts.setdefault((grp, n), []).append(x["id"])
                print(f"{x['id']:<4} {grp:<9} {o:<11} {n:<11}{'  changed' if o != n else ''}")
        print("\nCurrent hook, by group:")
        for (grp, n), ids in sorted(counts.items()):
            print(f"  {grp}, {n}: {len(ids)} ({' '.join(ids)})")
        print(f"\nPart 2 (criterion 5), ts-1 to ts-10 against the 0.4.6 hook ({OLD_COMMIT})")
        checks, newly_conditional = [], []
        for name in EARLIER:
            t = tasks(name)
            for group in ("substantive", "non_substantive"):
                for x in t[group]:
                    o, n = first_reminder(old, x["prompt"]), first_reminder(new, x["prompt"])
                    label = f"{t['task_set_version']} {x['id']}"
                    if group == "substantive" and o != "none":
                        checks.append((n != "none", f"{label} still gets a reminder ({o} -> {n})"))
                    if group == "non_substantive" and o == "none":
                        checks.append((n != "directive", f"{label} gets no directive reminder (none -> {n})"))
                    if n == "conditional" and o != "conditional":
                        newly_conditional.append(f"{label} ({group}, {o} -> conditional)")
        for ok, what in checks:
            if not ok:
                print(f"FAIL {what}")
        print(f"newly conditional (listed, not counted): {len(newly_conditional)}")
        for s in newly_conditional:
            print(f"  {s}")
        passed = sum(ok for ok, _ in checks)
        print(f"\n{passed}/{len(checks)} passed")
        return 0 if passed == len(checks) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
