"""How sure the hook is (0.4.5): 'clear' work gets the directive reminder, 'maybe' gets a conditional
one that lets Claude skip a quick look-up, None gets nothing. No model calls.
Run: python3 -I test_hook_tiers.py PATH_TO_PLUGIN
"""
import importlib.machinery
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
plugin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(HERE)), "plugins", "capability-scout")
loader = importlib.machinery.SourceFileLoader("hook", os.path.join(plugin, "hooks", "scout-activate"))
spec = importlib.util.spec_from_loader("hook", loader)
hook = importlib.util.module_from_spec(spec)
loader.exec_module(hook)

CASES = [
    ("Review utils.py for security issues.", "clear"),
    ("Write pytest tests for the parser in utils.py.", "clear"),
    ("Have a background agent refactor db.py into one module.", "clear"),
    ("Open a PR with these changes.", "clear"),
    ("Send the outage summary to the team.", "clear"),
    ("Check server.py for SQL injection.", "clear"),
    ("find the config loader in main.py and tell me why it's slow", "clear"),
    ("Get the error logs from the staging server.", "maybe"),
    ("Show me the failing tests in CI.", "maybe"),
    # 0.5.2: "turn X into Y" makes something; it was "maybe", and Sonnet skipped the skill on ts-12 T06.
    ("grab report.txt and turn it into a summary of the root cause", "clear"),
    ("Check whether utils.py imports re.", None),
    ("have a subagent check whether verbose is set to True in cli.py and report back", None),
    ("how many functions are in utils.py?", None),
    ("thanks!", None),
    ("what port does server.py listen on?", None),
    ("Can you rewrite utils.py so the parser is pure? Keep the API the same.", "clear"),
    ("do a full review of server.py and report back with patches", "clear"),
    ("pull up notes.md and turn it into a status update for execs", "clear"),
    ("Morning! Hope you're well.", None),
    ("Explain what a hook is in one sentence.", None),
    # 0.4.6: a slash command after a verb names its tool; "pls" is a polite opener. Not ts-9 prompts.
    ("run /simplify on utils.py", None),
    ("try /review-pr 42", None),
    ("pls have an agent count the lines in notes.txt", None),
    ("plz write tests for utils.py", "clear"),
    # 0.4.7: produce is a production verb; explicit self-invocation always runs.
    ("get a background agent to look into para.txt and CHANGELOG.md and produce a short launch announcement for 2.0 based on them", "clear"),
    ("Use capability-scout skill on app.py", "clear"),
    ("run /capability-scout on app.py", "clear"),
    # 0.5.0: prioritized inventory queries, external connector reads, and restricted CONVERSION.
    ("Which plugins are available?", "clear"),
    ("What tools can you use?", "clear"),
    ("List my unread Slack messages", "clear"),
    ("Get the latest Sentry events", "clear"),
    ("Convert 3 pages to markdown", "clear"),
    ("Convert 100 USD to EUR", None),
    ("Convert 5 miles to kilometers.", None),
]


def main():
    import time
    fails = 0
    for prompt, want in CASES:
        got = hook.tier(prompt)
        if got != want:
            fails += 1
            print(f"FAIL {prompt!r}: {got} (want {want})")
    # 0.4.7: filenames whose stem matches LOOKUP_START / QUESTION_WORD must never crash file_lookup().
    crash_inputs = ["read.me please", "show.py is here", "list.txt values",
                    "check whether.py works", "have a background agent to check whether.py works"]
    for p in crash_inputs:
        try:
            got = hook.tier(p)
            if got not in (None, "maybe", "clear"):
                fails += 1
                print(f"FAIL unexpected tier for {p!r}: {got}")
        except Exception as e:
            fails += 1
            print(f"FAIL crash on {p!r}: {e}")
    msg, st = hook.decide("Get the error logs from the staging server.", {})
    t0 = time.perf_counter()
    _ = hook.decide("what is " + "1 + " * 1500 + "a", {})
    redos_ms = (time.perf_counter() - t0) * 1000
    checks = [
        (msg == hook.MAYBE_MSG, "maybe gets the conditional reminder"),
        (hook.decide("Now get the error logs from the staging server again.", st)[0] is None,
         "no retry reminder after a conditional one"),
        (hook.decide("Fix the errors on the staging server.", st)[0] == hook.FIRST_MSG,
         "0.4.7: clear work after a tentative lookup escalates once to directive reminder"),
        (hook.decide("Review utils.py for security issues.", {})[0] == hook.FIRST_MSG, "clear gets the directive"),
        (hook.decide(12345, {})[0] is None, "0.4.7: non-string prompt does not crash"),
        (redos_ms < 200, f"0.4.7: TRIVIAL linear-time check ({redos_ms:.1f} ms < 200 ms)"),
    ]
    for ok, label in checks:
        if not ok:
            fails += 1
            print("FAIL", label)
    n = len(CASES) + len(crash_inputs) + len(checks)
    print(f"{n - fails}/{n} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
