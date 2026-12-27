#!/usr/bin/env python3
"""Build the blinded judging bundle for the helper-session quality test (Amendment 1).

  python3 -I build_judging.py ROOT BUNDLE MAPPING

ROOT holds the run folders from setup_runs.py (each with reply.md). BUNDLE gets only what a judge may
see: judge-inputs/order1/Qnn.md, judge-inputs/order2/Qnn.md (X and Y swapped), the judging and bias
review prompts. MAPPING (kept out of the bundle) records which arm is X in each order."""
import json, os, random, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..", "live"))
import run_quality as RQ  # noqa: E402

SEED = 20261231

JUDGE_ALL = """You are an independent grader. Each file in {dir}/ (named like Q01-r1.md) is a separate grading job: it gives a user's request, the ground truth, an answer key, and two replies, X and Y, from an AI assistant. Grade every file on its own, exactly as its "What to return" section says, and do not let one file influence another. You do not know how the replies were produced, and you should not try to guess.

Your final message must be one JSON object and nothing else, with one entry per file:
{{"Q01-r1": {{"X": {{"key": [true, ...], "unsupported_claims": ["..."]}}, "Y": {{"key": [...], "unsupported_claims": [...]}}, "preference": "X" | "Y" | "tie", "reason": "..."}}, "Q02-r1": {{...}}, ...}}
Each "key" list must have exactly one true/false per answer-key item in that file, in order. Do not modify any file."""

BIAS = """You are reviewing the design of an experiment, not grading replies. The experiment tests whether a skill called Capability Scout makes an AI assistant's finished work better. Scout tells the assistant to first check which skills, connectors and tools actually work, pick the best one for each part of the task, and report a short "Capability plan". Arm S had Scout's instructions; arm A did not. Everything else was the same: the project files in fixture/, six team skills in kit/skills/ (four of them fit tasks Q01, Q04, Q09 and Q11), and three company tools (incident-hub and issue-tracker work; every metrics-store call returns a 401 expired-sign-in error).

Files: tasks-q1.json (the 12 requests and their answer keys), judge_prompt.md (the grading prompt), WRITER_BRIEF.md (the brief given to the agent that wrote the tasks and keys), scout-SKILL.md (Scout's instructions as given to arm S), fixture/ and kit/.

Check for anything that would favour or penalise arm S unfairly: answer-key items that reward Scout's own habits rather than what the user asked for (for example rewarding a mention of tools, or a plan, for its own sake), tasks where only Scout's wording would lead to the keyed answer, ambiguities in the keys, problems in the judge prompt, and anything else that weakens the test. For each issue give the task id or file, what is wrong, which arm it favours, and how serious it is (high, medium, low). End with an overall verdict: is this a fair test of whether Scout improves results? Do not modify any file. Your final message is the review."""


def run_dir(root, tid, arm, rep):
    return os.path.join(root, f"{tid}-{arm}" + (f"-r{rep}" if rep > 1 else ""))


def main(root, bundle, mapping, reps=3):
    tasks = {t["id"]: t for t in json.load(open(RQ.TASKS))["tasks"]}
    rng = random.Random(SEED)
    if os.path.exists(bundle):
        shutil.rmtree(bundle)
    for o in ("order1", "order2"):
        os.makedirs(os.path.join(bundle, "judge-inputs", o))
    maps, problems = {}, []
    for tid, rep in [(t, r) for r in range(1, reps + 1) for t in sorted(tasks)]:
        pid = f"{tid}-r{rep}"
        txt = {}
        for arm in ("A", "S"):
            p = os.path.join(run_dir(root, tid, arm, rep), "reply.md")
            if not os.path.isfile(p):
                problems.append(f"{pid}-{arm}: no reply.md")
                txt[arm] = ""
            else:
                txt[arm] = RQ.blind_text(open(p, encoding="utf-8").read())
            if "capability plan" in txt[arm].lower():
                problems.append(f"{pid}-{arm}: plan text survived blinding")
        x1 = rng.choice("AS")
        y1 = "S" if x1 == "A" else "A"
        maps[pid] = {"task": tid, "rep": rep, "order1_X": x1, "order2_X": y1}
        for o, (x, y) in (("order1", (x1, y1)), ("order2", (y1, x1))):
            with open(os.path.join(bundle, "judge-inputs", o, f"{pid}.md"), "w") as f:
                f.write(RQ.judge_input(tasks[tid], txt[x], txt[y]))
    for o in ("order1", "order2"):
        open(os.path.join(bundle, f"JUDGE-{o.upper()}.md"), "w").write(JUDGE_ALL.format(dir=f"judge-inputs/{o}"))
    br = os.path.join(bundle, "bias-review")
    os.makedirs(br)
    q = os.path.dirname(HERE)
    for n in ("tasks-q1.json", "judge_prompt.md", "WRITER_BRIEF.md"):
        shutil.copy(os.path.join(q, n), br)
    shutil.copy(os.path.join(RQ.REPO, "chat-edition", "capability-scout", "SKILL.md"), os.path.join(br, "scout-SKILL.md"))
    shutil.copytree(os.path.join(RQ.REPO, "tests", "fixture"), os.path.join(br, "fixture"))
    shutil.copytree(os.path.join(q, "kit"), os.path.join(br, "kit"))
    open(os.path.join(bundle, "BIAS-REVIEW.md"), "w").write(BIAS)
    json.dump({"seed": SEED, "map": maps, "problems": problems}, open(mapping, "w"), indent=1)
    leak = [f for d, _, fs in os.walk(bundle) for f in fs
            if "judge-inputs" in d and RQ.SCOUT_WORDS.search(open(os.path.join(d, f)).read())]
    print("problems:", problems, "| inputs naming Scout:", leak)


if __name__ == "__main__":
    main(*sys.argv[1:4], reps=int(sys.argv[4]) if len(sys.argv) > 4 else 3)
