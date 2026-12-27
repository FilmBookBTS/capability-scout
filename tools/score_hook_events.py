#!/usr/bin/env python3
"""Count Capability Scout reminders on later UserPromptSubmit events (criterion 2 of
docs/ANALYSIS_PLAN_0.4.2.md). Reads the raw transcripts of one run, which are kept in the backup
folders, not in the repository.

Usage: python3 -I tools/score_hook_events.py RUN_FOLDER
RUN_FOLDER holds manifest.json and raw/<seq>/stream.jsonl.
For each session: how many UserPromptSubmit events there were, how many after the first carried a
Capability Scout reminder, and whether a background agent reported back (a task_notification event).
"""
import json
import os
import sys


def session(path):
    ups, later_scout, notified = 0, 0, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("type") != "system":
                continue
            if m.get("subtype") == "task_notification":
                notified += 1
            if m.get("subtype") == "hook_response" and m.get("hook_event") == "UserPromptSubmit":
                ups += 1
                if ups > 1 and "Capability Scout" in (m.get("output") or ""):
                    later_scout += 1
    return ups, later_scout, notified


def main(argv):
    run = argv[1]
    man = json.load(open(os.path.join(run, "manifest.json")))
    order = {str(seq).zfill(4): (task, arm, model) for seq, task, arm, model, _rep in man["order"]}
    totals = {}
    missing = []
    for seq in sorted(order):
        p = os.path.join(run, "raw", seq, "stream.jsonl")
        if not os.path.exists(p):
            missing.append(seq)  # 0.5.1: reported, not silently skipped
            continue
        task, arm, model = order[seq]
        ups, later, notified = session(p)
        t = totals.setdefault(model, [0, 0, 0, 0])
        t[0] += 1
        t[1] += later
        t[2] += max(0, ups - 1)
        # 0.5.1: a session with a background agent is one whose transcript has a task_notification
        # event, whatever its task id; the 0.5.0 version only looked at task ids starting with "B".
        t[3] += notified > 0
        print(f"{seq} {task:<22} {model:<18} prompt-events={ups} later-with-reminder={later} notifications={notified}")
    for model, (n, later, extra, agents) in totals.items():
        print(f"\n{model}: {n} sessions; {extra} later UserPromptSubmit events, {later} with a reminder; "
              f"{agents} sessions had a background agent report back")
    if missing:
        print(f"\nINCOMPLETE: {len(missing)} planned sessions have no raw transcript: {', '.join(missing[:20])}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
