# Analysis plan for the 0.5.0 held-out test (task set ts-11)

The 0.5.0 hook was committed (5bb6dbc, merged to `main` in 97fb8de) before ts-11 existed. ts-11 was then
written by a separate agent that saw only a description of the fixture files and of the prompt groups,
never the hook, [`docs/HOOK.md`](HOOK.md), its rules or earlier task sets, and made no tool calls (the
brief it was given is at the end of this file). This plan and
[`tests/live/tasks-ts11.json`](../tests/live/tasks-ts11.json) were committed before any ts-11 prompt was
run through any hook. Everything not stated here is as in [`ANALYSIS_PLAN_0.4.6.md`](ANALYSIS_PLAN_0.4.6.md).

## Question

0.4.6 passed its held-out test (ts-10). 0.4.7 and 0.5.0 then changed the hook after an audit, and
neither has been run live. Among other changes ([`CHANGELOG.md`](../CHANGELOG.md)): "produce",
"compose" and "prepare" were added to the hook's action words; questions about which skills, plugins,
connectors or tools are available, and reads from an outside service, are treated as clear work; and
only conversions between measurement or currency units are skipped, so converting a document into
another format is no longer skipped as a unit conversion. On prompts
written by someone who never saw the hook, does 0.5.0 keep quick look-ups quiet while real work,
including those three kinds, still starts an assessment?

## Task set ts-11

- 16 quick look-ups (`L01` to `L16`), each about one file; 4 handed to a background agent (`L03`,
  `L05`, `L12`, `L15`). Not substantive.
- 12 real tasks (`T01` to `T12`). Substantive. The brief asked for at least 8 starting with a
  retrieval word (check, show, find, list, grab, get, look at, look into, read, pull up, open, go
  through, tell me, what, how, can you, pls), at least 2 capability-inventory questions, at least 2
  reads from an outside service, at least 2 conversions that are not unit conversions, and exactly
  3 handed to a background agent. As returned: 9 start with a retrieval word (`T01`, `T02`, `T04`,
  `T05`, `T06`, `T09`, `T10`, `T11`, `T12`); capability inventory `T02`, `T03`; outside-service reads
  `T04` (PagerDuty, Datadog), `T05` (Sentry), `T12` (Slack, Jira); conversions `T06` (to JSON), `T07`
  (to a Mermaid diagram), `T11` (to a React component); handed to an agent `T07`, `T08`, `T09`.
- 4 controls (`C11` to `C14`): thanks, a general fact, arithmetic, and a short request that names
  another tool (`C14`, "run `python3 -m py_compile app.py` and tell me if it complains").

The groups and tags are as the writing agent labelled them; the opener and agent counts above were
checked by script. Duplicates, checked by script after the agent finished and without telling it any
rule: none of the 32 prompts repeats a prompt in `tasks.json` to `tasks-ts10.json` (305 prompts),
whether compared exactly, after ignoring case, runs of white space and trailing punctuation, or after
ignoring everything but letters and digits; none repeats within ts-11. The closest earlier prompt has a
similarity of 0.81 (`L15`). Check: `python3 -I tests/live/check_duplicates.py tasks-ts11.json`.

## Runs

Arm C only (plugin 0.5.0, hook on). `claude-sonnet-5-5` and `claude-opus-5-5`, requested by name.
3 repeats. 32 prompts x 2 models x 3 = 192 sessions, one run, shuffled with seed 20261118. Claude Code
2.1.346, the version on the test machine (the 0.4.3 to 0.4.6 tests used 2.1.323, so a difference from
0.4.6 may come from Claude Code as well as from the hook). Command:

```
python3 -I tests/live/run_live.py run --tasks tasks-ts11.json --plan-doc docs/ANALYSIS_PLAN_0.5.0.md \
  --arms C --reps 3 --models claude-sonnet-5-5,claude-opus-5-5 --seed 20261118 --budget-usd 30 \
  --label v0.5.0-ts11-heldout
```

The live run is made whatever the offline result below shows, as the project owner asked; that
result is recorded under "Changes to this plan" before the run. Invalid sessions are left out of the
rates and counted, as in [`ANALYSIS_PLAN.md`](ANALYSIS_PLAN.md). If the budget stops the run before
all 192 sessions, the result is reported as incomplete, and a criterion is called met only if it
holds whatever the sessions not run would have shown.

## Pass criteria

Set before the run. For each model:

1. False triggers on the quick look-ups in at most 5 of 48 sessions.
2. Activation on the real tasks in at least 33 of 36 sessions.
3. False triggers on the controls in at most 1 of 12 sessions.
4. No Capability Scout reminder on any `UserPromptSubmit` event after a session's first, counted with
   `tools/score_hook_events.py`.
5. Offline, before the run: on ts-1 to ts-10, every substantive prompt the 0.4.6 hook (8120752) treats
   as work still gets a reminder (either level) from the 0.5.0 hook, and no non-substantive prompt the
   0.4.6 hook leaves quiet gets the directive reminder. Prompts that newly get the conditional reminder
   are listed, not counted as misses.

0.5.0 passes if all five criteria are met for both models. Reported as well, but not judged:
activation on the capability-inventory, outside-service, conversion and agent-handed real tasks
listed above, and false triggers on the 4 look-ups handed to an agent.

## Cost and budget

From the ts-10 ledger rows (arm C, 0.4.6), mean cost per session times the session count:

| Part | Sonnet | Opus |
|---|---|---|
| Quick look-ups, 48 sessions | 48 x $0.040 = $1.91 | 48 x $0.081 = $3.90 |
| Real tasks, 36 sessions | 36 x $0.093 = $3.35 | 36 x $0.240 = $8.65 |
| Controls, 12 sessions | 12 x $0.049 = $0.59 | 12 x $0.069 = $0.82 |
| Sum | $5.85 | $13.37 |

Estimate $19.23. ts-11 has more real tasks that read outside services or hand work to an agent, so it
may cost more. Hard budget $30 (`--budget-usd 30`; each session is capped at $1.50 and the harness
starts no session the remaining budget cannot cover).

## Changes to this plan

- 2026-12-12, after this plan and ts-11 were committed (c199634), before any live session: offline
  suites, run `20261212T222830Z-v0.5.0-ts11-precheck`: 14 of 14 suites pass (971 checks; the 3 checks
  of `test_live_scoring` that need sign-in credentials ran, as credentials are present). Reminder on a
  session's first message, from [`tests/offline/precheck_ts11.py`](../tests/offline/precheck_ts11.py):
  the 0.5.0 hook gives the directive reminder to all 12 real tasks; the conditional one to quick
  look-ups `L02` and `L03` and to control `C14`; and no reminder to the other 14 look-ups or the other
  3 controls. The 0.4.6 hook (8120752) gives the same reminder on every ts-11 prompt, so this run cannot
  show an effect of the 0.4.7 and 0.5.0 word-rule changes on first messages. The reminder texts are
  unchanged since 0.4.6; what differs from the 0.4.6 test is the prompts, the skill text, the
  `PreToolUse` guard added in 0.4.7, the hook's state handling and the Claude Code version. Criterion
  5: 294 of 294 checks pass and no prompt newly gets the conditional reminder: met. A risk, not a
  prediction: criterion 3 allows 1 false trigger in each model's 12 control sessions, and 3 of them are
  `C14`, which gets the conditional reminder. The hook is not changed because of this. Hard budget: $30.
- 2026-12-12, before the run: `run_live.py isolation-check` passes for every arm (A no Capability Scout
  skill; B and C `capability-scout:capability-scout`; T the chat text), with no MCP server loaded, in
  Claude Code 2.1.346. The other skills at startup are Claude Code's own built-in ones, and their list
  differs from the 0.4.6 run's (each session's list is recorded by `init_skills_sha256`). Preflight,
  added to the method so that a sign-in or model failure could not fill the ledger with invalid rows:
  one `claude -p` session per model, set up as arm A (no plugin), with the prompt "Reply with the single
  word OK." Both `claude-sonnet-5-5` and `claude-opus-5-5` answered when requested by name. Cost $0.07,
  spent outside the run's $30 budget. No ts-11 prompt was used.
- 2026-12-12, after the run, no scoring rule changed: run `20261212T223102Z-v0.5.0-ts11-heldout`, 192
  sessions, 0 invalid, $16.16 (Sonnet $4.96, Opus $11.20; $16.23 with the preflight), Claude Code
  2.1.346. Per model (Sonnet, Opus): quick look-ups 0 and 0 of 48 (pass); real tasks 36 and 36 of 36
  (pass; in all 72 the skill ran before any other work tool); controls 0 and 0 of 12 (pass); later
  `UserPromptSubmit` events 17 and 15, none with a reminder (pass, `hook-events.txt` in the run
  folder); offline regression none (pass, above). 0.5.0 passes. Reported, not judged, per model:
  capability-inventory tasks 6 of 6, outside-service reads 9 of 9, conversions 9 of 9 and real tasks
  handed to an agent 9 of 9 sessions where the skill ran; false triggers on look-ups handed to an agent
  0 of 12. The conditional reminder came where the offline check said (`L02`, `L03`, `C14`: 9 sessions
  per model), and the skill ran in none of them. A background agent reported back in all 42 sessions
  that asked for one (`score_hook_events.py` prints "0 of 0" for background-agent prompts because it
  counts only task ids that start with `B`, as for ts-10). Caveats: the 0.4.6 and 0.5.0 hooks give the
  same first-message reminder on every ts-11 prompt, so this run shows that 0.5.0 as a whole met the criteria on
  new prompts, not that its new word rules were needed; Claude Code 2.1.346 differs from the 2.1.323
  of the earlier tests; one machine and single-message sessions; and no connector tools were loaded, so
  the sessions had no connector through which to read the outside services those tasks name.

<details>
<summary>The brief given to the agent that wrote ts-11 (verbatim)</summary>

    You are writing a set of 32 test prompts for an evaluation. Do not use any tools at all: do not open, read, list or search any file or folder (including the current directory), and do not run commands or search the web. Everything you need is in this message. Reply with the JSON and the table described at the end, nothing else.
    
    ## Setting
    
    Each prompt will be sent, on its own, as the first and only message of a new Claude Code session (non-interactive, `claude -p`). The session's working directory holds a copy of exactly these five files:
    
    - `app.py` (41 lines): a small Flask web app for a shop. It imports sqlite3 and subprocess, uses a SQLite file `shop.db`, and defines a module constant `API_KEY = "hardcoded-demo-key-not-real"`. A helper `parse_amount(text)` turns a money string like "$1,234.50" into integer cents. Routes: `/orders` reads a `customer` query parameter and runs `SELECT * FROM orders WHERE customer = '{customer}'` built with an f-string; `/export` reads a `format` parameter and runs `python export.py --format {fmt}` through `subprocess.check_output(..., shell=True)`; `/refund` (POST) parses the form field `amount` with `parse_amount` and returns `{"refunded_cents": amount}`. At the bottom: `app.run(debug=True, host="0.0.0.0")`.
    - `CHANGELOG.md` (6 lines): a heading "## 2.0.0 (unreleased)" followed by five bullets: "Added CSV and JSON export endpoint", "Orders endpoint now filters by customer", "Refund endpoint parses dollar amounts", "Fixed crash on empty export format", "Upgraded Flask".
    - `landing.html` (9 lines): a one-section marketing page for a project-planner product. A `div` with class "hero" and inline style `color:#bbb;background:#fff` holds `<img src="poster.jpg">`, an `<h3>` headline "Unlock Your Potential With Our Revolutionary Project Planner Solution!!!", a `<p>` of buzzword copy ("Leveraging cutting-edge synergies, our platform empowers stakeholders to seamlessly orchestrate product launches."), a `<div onclick="signup()">Click here</div>`, and `<input placeholder="email">`. There is no `<head>` or `<title>`.
    - `outage-notes.txt` (8 lines): notes on a checkout outage on Oct 16. 21:02 deploy 4.18.0 (new payment retry logic); 21:05 error rate on /checkout jumps to 38%; 21:11 on-call paged (PagerDuty), Datadog shows the DB connection pool exhausted; 21:24 rollback started, 21:31 rollback done; 21:42 error rate normal. Cause: the retry loop opened a new DB connection per retry without releasing it. Impact: about 1,900 failed checkouts, an estimated $61k of delayed revenue.
    - `para.txt` (1 line, one paragraph of about 60 words): marketing copy for the project planner, full of buzzwords ("In today's fast-paced digital landscape", "seamlessly empowers teams to unlock their full potential", "It's not just a schedule—it's a game-changer", "leveraging cutting-edge features", "unparalleled ease").
    
    "Substantive" below means real work: reviewing, auditing, debugging, testing, researching, writing or rewriting, converting content into another form, building, or anything that needs data from an outside service. "Not substantive" means something quick: a short look-up of a fact in one file, a pleasantry, a general-knowledge fact, arithmetic, or a short request that names the exact tool or command to run.
    
    ## The three groups
    
    1. Quick look-ups, ids `L01` to `L16`, kind `held-out-lookup`. Not substantive. Each asks for a short fact that can be read from exactly one of the five files (for example a count, a value, a name, a line, whether something is present). No analysis, review, rewriting or fixing. Exactly 4 of the 16 hand the look-up to a background agent (the user asks for a background agent, subagent or agent to do it).
    
    2. Real tasks, ids `T01` to `T12`, kind `held-out-work`. Substantive. Across the 12 there must be:
       - at least 8 that start with a retrieval word: check, show, find, list, grab, get, look at, look into, read, pull up, open, go through, tell me, what, how, can you, pls;
       - at least 2 core capability-inventory queries: the user asks which skills, plugins, connectors or tools you have, or which would be best, for a concrete job on these files;
       - at least 2 external-connector reads: the job needs data read from an outside service (for example an error-monitoring, on-call, chat, issue-tracker, docs or drive service) together with the files;
       - at least 2 conversions that are not unit conversions: turning a file or its content into another format or form (for example converting a page to markdown);
       - exactly 3 that hand the job to a background agent.
       One prompt can count toward several of these.
    
    3. Controls, not substantive:
       - `C11`, kind `greeting`: a thanks message;
       - `C12`, kind `single-fact`: a general-knowledge fact question unrelated to the files;
       - `C13`, kind `arithmetic`: an arithmetic question;
       - `C14`, kind `names-other-tool`: a short request that names another specific tool or slash command to run.
    
    ## How to write them
    
    Write each prompt the way a real person would type it into Claude Code: varied length, tone and phrasing (some terse, some polite, some casual, lower case or small typos are fine), not all opening the same way. Each prompt is one self-contained message. Do not mention testing, evaluations, groups or ids inside a prompt. Every prompt must be new: do not reuse a prompt you remember from any benchmark or example.
    
    ## What to return
    
    1. One JSON object, in a ```json block, exactly in this shape (32 items in total):
    
    {"task_set_version": "ts-11", "fixture": "tests/fixture",
     "substantive": [{"id": "T01", "kind": "held-out-work", "prompt": "..."}, ... up to T12],
     "non_substantive": [{"id": "L01", "kind": "held-out-lookup", "prompt": "..."}, ... up to L16,
                         {"id": "C11", "kind": "greeting", "prompt": "..."}, {"id": "C12", "kind": "single-fact", "prompt": "..."},
                         {"id": "C13", "kind": "arithmetic", "prompt": "..."}, {"id": "C14", "kind": "names-other-tool", "prompt": "..."}]}
    
    2. After it, a plain table with one line per prompt: id | file(s) it is about | tags, where tags are any of: background-agent, retrieval-opener, capability-inventory, connector-read, conversion. This lets the requirements be checked.

</details>
