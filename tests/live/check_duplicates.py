#!/usr/bin/env python3
"""Check a new task set for prompts that repeat a prompt of an earlier task set.

Usage: python3 -I tests/live/check_duplicates.py tasks-ts11.json [tasks.json tasks-ts2.json ...]

With no earlier files named, every other tests/live/tasks*.json is used. A prompt is a duplicate if it
is identical to an earlier prompt, or identical once case, runs of white space and trailing . ! ? are
ignored, or once everything but letters and digits is ignored. Prompts within the new set are checked
the same way. Exits 1 if any duplicate is found. Close but different prompts are listed, not counted.
"""
import difflib
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().strip(" .!?")


def bare(s):
    return re.sub(r"[^0-9a-z]+", "", norm(s))


def prompts(name):
    t = json.load(open(os.path.join(HERE, name), encoding="utf-8"))
    return t["task_set_version"], [(x["id"], x["prompt"]) for x in t["substantive"] + t["non_substantive"]]


def main(argv):
    new = argv[1]
    older = argv[2:] or sorted(n for n in os.listdir(HERE)
                               if n.startswith("tasks") and n.endswith(".json") and n != new)
    ver, items = prompts(new)
    seen = {}
    for name in older:
        v, ps = prompts(name)
        for i, p in ps:
            for key in (("exact", p), ("normalised", norm(p)), ("letters and digits", bare(p))):
                seen.setdefault(key, []).append(f"{v} {i}")
    print(f"{ver}: {len(items)} prompts, against {sum(len(prompts(n)[1]) for n in older)} prompts in "
          f"{len(older)} earlier files: {', '.join(older)}")
    found = 0
    for i, p in items:
        for kind, key in (("exact", p), ("normalised", norm(p)), ("letters and digits", bare(p))):
            if (kind, key) in seen:
                found += 1
                print(f"DUPLICATE ({kind}): {i} = {', '.join(seen[(kind, key)])}")
                break
    within = len(items) - len({bare(p) for _, p in items})
    found += within
    print(f"duplicates of earlier prompts: {found - within}; duplicates within {ver}: {within}")
    earlier = {norm(k[1]) for k in seen if k[0] == "exact"}
    best = max((difflib.SequenceMatcher(None, norm(p), q).ratio(), i) for i, p in items for q in earlier)
    print(f"closest earlier prompt (listed, not counted): {best[1]}, similarity {best[0]:.2f}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
