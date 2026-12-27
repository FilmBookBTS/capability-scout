"""Analyze the helper-session quality test (Amendments 1 and 2 of docs/ANALYSIS_PLAN_QUALITY.md).

Usage: python3 -I analyze.py RUN_ROOT MAPPING ORDER1 ORDER2 [OUT.json]

ORDER1 / ORDER2 are one judge reading's outputs for order 1 and order 2: a file (or several,
comma-separated) holding one JSON object keyed by pair id (Q01-r1 ...). Text around the JSON
(for example a code fence) is ignored. Arm S plays the role of arm C in run_quality's pre-registered
analysis code, which is reused unchanged (pair_outcome, key_scores, bootstrap_ci, analyze_records).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import run_quality as RQ  # noqa: E402


def load_reading(spec):
    out = {}
    for path in spec.split(","):
        text = open(path, encoding="utf-8").read()
        start, end = text.find("{"), text.rfind("}")
        out.update(json.loads(text[start:end + 1]))
    return out


def valid_output(o, n_key):
    try:
        return (o["preference"] in ("X", "Y", "tie")
                and all(len(o[s]["key"]) == n_key and isinstance(o[s]["unsupported_claims"], list)
                        for s in "XY"))
    except (KeyError, TypeError):
        return False


def build(run_root, mapping, r1, r2, tasks):
    pairs, judged, problems = [], {}, []
    for pid, m in sorted(mapping["map"].items()):
        pairs.append({"pair_id": pid, "task_id": m["task"], "model": "subagent"})
        n_key = len(tasks[m["task"]]["answer_key"])
        for order, reading in ((1, r1), (2, r2)):
            o = reading.get(pid)
            ok = o is not None and valid_output(o, n_key)
            if not ok:
                problems.append(f"{pid} order{order}: missing or malformed")
            x = m[f"order{order}_X"]
            judged[(pid, order)] = {"valid": ok, "output": o, "X_arm": "C" if x == "S" else "A"}
    sessions = []
    for d in sorted(os.listdir(run_root)):
        mt = re.fullmatch(r"(Q\d\d)-([AS])-r(\d)", d)
        if not mt:
            continue
        fp = os.path.join(run_root, d, "reply.md")
        sessions.append({"task_id": mt.group(1), "arm": "C" if mt.group(2) == "S" else "A",
                         "invalid": not os.path.exists(fp), "fit_skill": False, "cost_usd": None,
                         "final_full": open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""})
    return pairs, judged, sessions, problems


def preferences(judged, mapping):
    """Per pair: which arm the reading preferred in each order ('S', 'A' or 'tie')."""
    out = {}
    for pid in mapping["map"]:
        row = []
        for order in (1, 2):
            rec = judged[(pid, order)]
            if not rec["valid"]:
                row.append(None)
                continue
            p = rec["output"]["preference"]
            x = "S" if rec["X_arm"] == "C" else "A"
            row.append("tie" if p == "tie" else (x if p == "X" else ("A" if x == "S" else "S")))
        out[pid] = row
    return out


def main(argv):
    run_root, mapping_path, o1, o2 = argv[:4]
    out_path = argv[4] if len(argv) > 4 else None
    mapping = json.load(open(mapping_path))
    tasks = {t["id"]: t for t in RQ.load_tasks()[1]}
    r1, r2 = load_reading(o1), load_reading(o2)
    pairs, judged, sessions, problems = build(run_root, mapping, r1, r2, tasks)
    res = RQ.analyze_records(pairs, judged, tasks, sessions)
    spec = {"Q01", "Q04", "Q09", "Q11"}
    res["specialist_subset_Q01_Q04_Q09_Q11"] = RQ.analyze_records(
        [p for p in pairs if p["task_id"] in spec], judged, tasks,
        [s for s in sessions if s["task_id"] in spec])
    res["arm_note"] = "C in these keys means arm S (Scout chat-edition instructions); A is no Scout."
    res["problems"] = problems
    res["preferences_by_pair"] = preferences(judged, mapping)
    text = json.dumps(res, indent=1)
    if out_path:
        open(out_path, "w").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
