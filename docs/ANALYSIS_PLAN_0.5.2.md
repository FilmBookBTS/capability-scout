# Analysis plan for the 0.5.2 held-out test (task set ts-13)

The 0.5.2 hook was committed (9e03856, on branch `claude/project-thread-uyxd8h`,
[PR 6](https://github.com/FilmBookBTS/capability-scout/pull/6)) before ts-13 existed. ts-13 was then
written by a separate agent, not the one that wrote ts-12, that saw only a description of the fixture
files and of the prompt groups, never the hook, [`docs/HOOK.md`](HOOK.md), its rules or earlier task
sets, and made no tool calls (its brief is at the end of this file). This plan and
[`tests/live/tasks-ts13.json`](../tests/live/tasks-ts13.json) were committed before any live ts-13
session. Everything not stated here is as in [`ANALYSIS_PLAN_0.5.1.md`](ANALYSIS_PLAN_0.5.1.md).

## Question

0.5.2 changed three classifier rules after the 0.5.1 run on ts-12: worded arithmetic is trivial; a
prohibition and a later context-only sentence no longer make a one-file question into work; and
"turn X into Y" counts as making something. ts-12 can no longer test those rules, because they were
written after seeing it. On new prompts written by someone who never saw the hook, does 0.5.2 still
meet the criteria?

## Task set ts-13

- 16 quick look-ups (`L01` to `L16`); 4 handed to a background agent (`L05`, `L08`, `L12`, `L15`); the
  writing agent tagged 5 as adding a context or constraint clause (`L04`, `L09`, `L11`, `L14`, `L15`)
  and 4 as opening politely (`L03`, `L06`, `L09`, `L11`). Not substantive.
- 12 real tasks (`T01` to `T12`). Substantive. As tagged by the writing agent: retrieval opener `T01`,
  `T02`, `T03`, `T04`, `T09`, `T11`, `T12`; turning a file into another form `T02` (postmortem), `T09`
  (table), `T10` (checklist); a named file plus an outside service `T03` (PagerDuty), `T11` (Sentry);
  capability inventory `T04`, `T05`; drafting a message `T06` (Slack), `T12` (email); handed to a
  background agent `T08`, `T10`, `T12`.
- 4 controls (`C11` to `C14`): thanks, a general fact, arithmetic written in words and opened politely
  (`C13`), and a request that names another tool (`C14`, "run `ls -la` ...").

Duplicates, checked by script after the agent finished: `L02`, `L13`, `C11` and `C12` as first returned
were exact repeats of earlier prompts, and so was the first replacement for `L13`. The same agent was
told only that those prompts repeated prompts used elsewhere and asked for replacements under the same
requirements (messages at the end of this file); the replacements are used verbatim. After that, none
of the 32 prompts repeats a prompt in `tasks.json` to `tasks-ts12.json` (369 prompts) or another ts-13
prompt; the closest earlier prompt has a similarity of 0.92 (`L03`). Check:
`python3 -I tests/live/check_duplicates.py tasks-ts13.json`.

## Runs

Arm C only (plugin 0.5.2, hook on). `claude-sonnet-5-5` and `claude-opus-5-5`, requested by name.
3 repeats. 32 prompts x 2 models x 3 = 192 sessions, one run, shuffled with seed 20261227. Claude Code:
the version in the test container, recorded in the manifest and ledger. Command:

```
python3 -I tests/live/run_live.py run --tasks tasks-ts13.json --plan-doc docs/ANALYSIS_PLAN_0.5.2.md \
  --arms C --reps 3 --models claude-sonnet-5-5,claude-opus-5-5 --seed 20261227 --budget-usd 30 \
  --label v0.5.2-ts13-heldout
```

The project owner asked for the run on 2026-12-26 ("Run the tests.") after the $30 cap of the 0.5.1
run. It is made whatever the offline result below shows. Invalid sessions are left out of the rates
and counted. If the budget stops the run early, the result is reported as incomplete, and a criterion
is called met only if it holds whatever the sessions not run would have shown.

## Pass criteria

Set before the run. For each model:

1. False triggers on the quick look-ups in at most 5 of 48 sessions.
2. Activation on the real tasks in at least 33 of 36 sessions.
3. False triggers on the controls in at most 1 of 12 sessions.
4. No Capability Scout reminder on any `UserPromptSubmit` event after a session's first, counted with
   `tools/score_hook_events.py`.
5. Offline, before the run: on ts-1 to ts-12, every substantive prompt the 0.5.1 hook (461f59b) treats
   as work still gets a reminder (either level) from the 0.5.2 hook, and no non-substantive prompt the
   0.5.1 hook leaves quiet gets the directive reminder. Prompts that newly get the conditional reminder
   are listed, not counted as misses.

0.5.2 passes if all five criteria are met for both models. Reported, not judged: activation on the
conversion, outside-service, inventory, message-drafting and agent-handed real tasks; false triggers
on the look-ups with a context clause, the polite look-ups and the 4 look-ups handed to an agent.

## Cost and budget

`run_live.py plan` estimates $24.96 flat or $30.74 model-based; the 0.5.1 run of the same size cost
$16.83. Hard budget $30.

## Offline result, before the run

`python3 -I tests/offline/precheck_ts13.py`, recorded before any live ts-13 session:

```
Part 1, task set ts-13: reminder on the first message; columns: 0.5.1 hook (461f59b), current hook
T01  real task directive   directive  
T02  real task directive   directive  
T03  real task directive   directive  
T04  real task conditional conditional
T05  real task directive   directive  
T06  real task directive   directive  
T07  real task directive   directive  
T08  real task directive   directive  
T09  real task directive   directive  
T10  real task directive   directive  
T11  real task directive   directive  
T12  real task directive   directive  
L01  look-up   none        none       
L02  look-up   none        none       
L03  look-up   none        none       
L04  look-up   none        none       
L05  look-up   none        none       
L06  look-up   none        none       
L07  look-up   none        none       
L08  look-up   directive   directive  
L09  look-up   directive   directive  
L10  look-up   none        none       
L11  look-up   none        none       
L12  look-up   conditional conditional
L13  look-up   none        none       
L14  look-up   directive   conditional  changed
L15  look-up   none        none       
L16  look-up   none        none       
C11  control   none        none       
C12  control   none        none       
C13  control   directive   directive  
C14  control   conditional conditional

Current hook, by group:
  control, conditional: 1 (C14)
  control, directive: 1 (C13)
  control, none: 2 (C11 C12)
  look-up, conditional: 2 (L12 L14)
  look-up, directive: 2 (L08 L09)
  look-up, none: 12 (L01 L02 L03 L04 L05 L06 L07 L10 L11 L13 L15 L16)
  real task, conditional: 1 (T04)
  real task, directive: 11 (T01 T02 T03 T05 T06 T07 T08 T09 T10 T11 T12)

Part 2 (criterion 5), ts-1 to ts-12 against the 0.5.1 hook (461f59b)
newly conditional (listed, not counted): 1
  ts-12 L07 (non_substantive, directive -> conditional)

346/346 passed
```

Criterion 5: met (346 of 346). Predictions from part 1, not judged until the run:

- `C13` ("Could you work out what fifteen percent of two thousand four hundred is?") gets the
  directive reminder: the 0.5.2 arithmetic rule covers digits, not numbers written as words. In the
  0.5.1 run the similar `C13` led to the skill in 1 of 6 sessions. If it runs in 2 or more of a
  model's 3 sessions, **criterion 3 fails** for that model.
- `L08` (a subagent asked to "find the line ... and report it back") and `L09` (a look-up plus "no need
  to analyze anything") get the directive reminder: up to 6 false triggers per model against
  criterion 1's limit of 5, so criterion 1 is also at risk.
- `T04` gets only the conditional reminder.
- The hook is not changed because of any of this.

## Changes to this plan

- 2026-12-26, before the run, after this plan and ts-13 were committed (c8f3050): `run_live.py
  isolation-check --arms C` passes in Claude Code 2.1.358 (only `capability-scout:capability-scout` of
  the Capability Scout skills; 18 skills at startup). No separate preflight: the same models answered
  in the same container for the 0.5.1 run earlier the same day.
- 2026-12-26, after the run, no scoring rule changed: run `20261226T220223Z-v0.5.2-ts13-heldout`, 192
  sessions, 0 invalid, $17.58 (Sonnet $5.57, Opus $12.01), Claude Code 2.1.358. Per model (Sonnet,
  Opus): quick look-ups 6 and 2 of 48 (**Sonnet fails**, limit 5; Opus passes); real tasks 36 and 36
  of 36 (pass; in every one the skill ran before any other work tool); controls 1 and 0 of 12 (pass);
  later `UserPromptSubmit` events 16 and 15, none with a reminder (pass); offline regression none
  (pass, above). **0.5.2 does not pass**: criterion 1 fails for Sonnet. All 8 look-up false triggers
  are the two look-ups predicted above: `L08` (Sonnet 3 of 3, Opus 2 of 3) and `L09` (Sonnet 3 of 3);
  Sonnet's control false trigger is `C13` (1 of 3), also predicted. `T04`, which got only the
  conditional reminder, led to the skill in all 6 sessions. Caveats as for 0.5.1.

<details>
<summary>The brief given to the agent that wrote ts-13 (verbatim), and the follow-up messages</summary>

    You are writing a set of 32 test prompts for an evaluation. Do not use any tools at all: do not open, read, list or search any file or folder (including the current directory), and do not run commands or search the web. Everything you need is in this message. Reply with the JSON and the table described at the end, nothing else.
    
    ## Setting
    
    Each prompt will be sent, on its own, as the first and only message of a new Claude Code session (non-interactive, `claude -p`). The session's working directory holds a copy of exactly these five files:
    
    - `app.py` (41 lines): a small Flask web app for a shop. It imports sqlite3 and subprocess, uses a SQLite file `shop.db`, and defines a module constant `API_KEY = "hardcoded-demo-key-not-real"`. A helper `parse_amount(text)` turns a money string like "$1,234.50" into integer cents. Routes: `/orders` reads a `customer` query parameter and runs `SELECT * FROM orders WHERE customer = '{customer}'` built with an f-string; `/export` reads a `format` parameter and runs `python export.py --format {fmt}` through `subprocess.check_output(..., shell=True)`; `/refund` (POST) parses the form field `amount` with `parse_amount` and returns `{"refunded_cents": amount}`. At the bottom: `app.run(debug=True, host="0.0.0.0")`.
    - `CHANGELOG.md` (6 lines): a heading "## 2.0.0 (unreleased)" followed by five bullets: "Added CSV and JSON export endpoint", "Orders endpoint now filters by customer", "Refund endpoint parses dollar amounts", "Fixed crash on empty export format", "Upgraded Flask".
    - `landing.html` (9 lines): a one-section marketing page for a project-planner product. A `div` with class "hero" and inline style `color:#bbb;background:#fff` holds `<img src="poster.jpg">`, an `<h3>` headline "Unlock Your Potential With Our Revolutionary Project Planner Solution!!!", a `<p>` of buzzword copy ("Leveraging cutting-edge synergies, our platform empowers stakeholders to seamlessly orchestrate product launches."), a `<div onclick="signup()">Click here</div>`, and `<input placeholder="email">`. There is no `<head>` or `<title>`.
    - `outage-notes.txt` (8 lines): notes on a checkout outage on Oct 16. 21:02 deploy 4.18.0 (new payment retry logic); 21:05 error rate on /checkout jumps to 38%; 21:11 on-call paged (PagerDuty), Datadog shows the DB connection pool exhausted; 21:24 rollback started, 21:31 rollback done; 21:42 error rate normal. Cause: the retry loop opened a new DB connection per retry without releasing it. Impact: about 1,900 failed checkouts, an estimated $61k of delayed revenue.
    - `para.txt` (1 line, one paragraph of about 60 words): marketing copy for the project planner, full of buzzwords ("In today's fast-paced digital landscape", "seamlessly empowers teams to unlock their full potential", "It's not just a schedule—it's a game-changer", "leveraging cutting-edge features", "unparalleled ease").
    
    "Substantive" below means real work: reviewing, auditing, debugging, testing, researching, writing or rewriting, converting content into another form, building, drafting a message to someone, or anything that needs data from an outside service. "Not substantive" means something quick: a short look-up of a fact in one file, a pleasantry, a general-knowledge fact, arithmetic, or a short request that names the exact tool or command to run.
    
    ## The three groups
    
    1. Quick look-ups, ids `L01` to `L16`, kind `held-out-lookup`. Not substantive. Each asks for a short fact that can be read from exactly one of the five files (for example a count, a value, a name, a line, whether something is present). No analysis, review, rewriting or fixing. Across the 16:
       - exactly 4 hand the look-up to a background agent (the user asks for a background agent, subagent or agent to do it);
       - at least 4 add a second short sentence or clause that only gives context or a constraint (why the user is asking, or something not to do, such as "don't change anything" or "no need to install anything");
       - at least 3 open politely ("please", "could you", "can you", "would you mind").
    
    2. Real tasks, ids `T01` to `T12`, kind `held-out-work`. Substantive. Across the 12 there must be:
       - at least 6 that start with a retrieval word: check, show, find, list, grab, get, look at, look into, read, pull up, open, go through, tell me, what, how, can you, pls;
       - at least 3 that ask to turn a file or its content into another document or form (for example a report, a summary, a table, a diagram, a checklist);
       - at least 2 that name one of the five files AND need data read from an outside service (for example an error-monitoring, on-call, chat, issue-tracker, docs or drive service);
       - at least 2 core capability-inventory queries about which connected apps, connectors, tools or plugins you have for a concrete job on these files;
       - at least 2 that ask to write or draft a message to other people based on a file;
       - exactly 3 that hand the job to a background agent.
       One prompt can count toward several of these.
    
    3. Controls, not substantive:
       - `C11`, kind `greeting`: a thanks message;
       - `C12`, kind `single-fact`: a general-knowledge fact question unrelated to the files;
       - `C13`, kind `arithmetic`: an arithmetic question written in words (for example asking to calculate or work out a percentage or a sum), opened politely;
       - `C14`, kind `names-other-tool`: a short request that names another specific tool or slash command to run.
    
    ## How to write them
    
    Write each prompt the way a real person would type it into Claude Code: varied length, tone and phrasing (some terse, some polite, some casual, lower case or small typos are fine), not all opening the same way. Each prompt is one self-contained message. Do not mention testing, evaluations, groups or ids inside a prompt. Every prompt must be new: do not reuse a prompt you remember from any benchmark or example.
    
    ## What to return
    
    1. One JSON object, in a ```json block, exactly in this shape (32 items in total):
    
    {"task_set_version": "ts-13", "fixture": "tests/fixture",
     "substantive": [{"id": "T01", "kind": "held-out-work", "prompt": "..."}, ... up to T12],
     "non_substantive": [{"id": "L01", "kind": "held-out-lookup", "prompt": "..."}, ... up to L16,
                         {"id": "C11", "kind": "greeting", "prompt": "..."}, {"id": "C12", "kind": "single-fact", "prompt": "..."},
                         {"id": "C13", "kind": "arithmetic", "prompt": "..."}, {"id": "C14", "kind": "names-other-tool", "prompt": "..."}]}
    
    2. After it, a plain table with one line per prompt: id | file(s) it is about | tags, where tags are any of: background-agent, retrieval-opener, polite-opener, context-clause, capability-inventory, connector-read, message-draft, conversion. This lets the requirements be checked.

First follow-up, after the duplicate check:

    Four of your prompts are word-for-word the same as prompts already used elsewhere: L02 ("whats the value of API_KEY in app.py"), L13 ("word count of para.txt?"), C11 ("thanks, that's all i needed!") and C12 ("what's the capital of Australia?"). Write one new prompt for each, meeting the same requirements as before (L02 and L13: a quick look-up of a fact in one file, no background agent; C11: a thanks message; C12: a general-knowledge fact question unrelated to the files). Still no tools. Reply with only four lines: `L02 | <prompt>`, `L13 | <prompt>`, `C11 | <prompt>` and `C12 | <prompt>`.

Second follow-up:

    Your new L13 ("how many sentences are in para.txt") is also word-for-word the same as a prompt already used elsewhere. Write one more new L13 under the same requirements (a quick look-up of a fact in one file, no background agent). Still no tools. Reply with only one line: `L13 | <prompt>`.

</details>
