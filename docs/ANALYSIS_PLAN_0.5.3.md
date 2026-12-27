# Analysis plan for the 0.5.3 held-out test (task set ts-14)

The 0.5.3 hook was committed (7ff8265, on branch `claude/project-thread-uyxd8h`) before ts-14 existed.
ts-14 was then written by a separate agent, not the ones that wrote ts-12 or ts-13, that saw only a
description of the fixture files and of the prompt groups, never the hook, [`docs/HOOK.md`](HOOK.md),
its rules or earlier task sets, and made no tool calls (its brief is at the end of this file). This
plan and [`tests/live/tasks-ts14.json`](../tests/live/tasks-ts14.json) were committed before any live
ts-14 session. Everything not stated here is as in [`ANALYSIS_PLAN_0.5.1.md`](ANALYSIS_PLAN_0.5.1.md).

## Question

0.5.3 changed the classifier after the 0.5.2 run on ts-13 missed criterion 1: arithmetic with numbers
written as words is trivial; "no need to X" and "don't need you to X" no longer count as asking for X;
a later sentence that only gives context ("I'm just ...", "it's for ...") no longer turns a one-file
question into work; and "report it back" counts as asking for an answer. ts-13 can no longer test
those rules, because they were written after seeing it. On new prompts written by someone who never
saw the hook, does 0.5.3 meet the criteria?

## Task set ts-14

- 16 quick look-ups (`L01` to `L16`); 4 handed to a background agent (`L05`, `L08`, `L12`, `L15`); the
  writing agent tagged 5 as adding a context or constraint clause (`L03`, `L07`, `L10`, `L13`, `L15`)
  and 4 as opening politely (`L03`, `L06`, `L10`, `L13`). Not substantive.
- 12 real tasks (`T01` to `T12`). Substantive. As tagged by the writing agent: retrieval opener `T01`,
  `T03`, `T04`, `T07`, `T09`, `T10`, `T12`; turning a file into another form `T02` (postmortem), `T07`
  (checklist), `T12` (diagram); a named file plus an outside service `T03` (Datadog, PagerDuty), `T10`
  (Sentry); capability inventory `T04`, `T09`; drafting a message `T02` (email), `T05` (Slack); handed
  to a background agent `T06`, `T11`, `T12`.
- 4 controls (`C11` to `C14`): thanks, a general fact, arithmetic opened politely (`C13`, with digits:
  "Could you please work out what 15 percent of 240 is?"), and a request that names another tool (`C14`, "run /init").

Duplicates, checked by script after the agent finished: `T01`, `L01`, `L02` and `C11` as first returned
repeated earlier prompts. The same agent was told only that those prompts repeated prompts used
elsewhere and asked for replacements under the same requirements (message at the end of this file);
the replacements are used verbatim. After that, none of the 32 prompts repeats a prompt in
`tasks.json` to `tasks-ts13.json` (401 prompts) or another ts-14 prompt; the closest earlier prompt has
a similarity of 0.87 (`L05`). Check: `python3 -I tests/live/check_duplicates.py tasks-ts14.json`.

## Runs

Arm C only (plugin 0.5.3, hook on). `claude-sonnet-5-5` and `claude-opus-5-5`, requested by name.
3 repeats. 32 prompts x 2 models x 3 = 192 sessions, one run, shuffled with seed 20261228. Claude Code:
the version in the test container, recorded in the manifest and ledger. Command:

```
python3 -I tests/live/run_live.py run --tasks tasks-ts14.json --plan-doc docs/ANALYSIS_PLAN_0.5.3.md \
  --arms C --reps 3 --models claude-sonnet-5-5,claude-opus-5-5 --seed 20261228 --budget-usd 30 \
  --label v0.5.3-ts14-heldout
```

The project owner chose on 2026-12-26 to merge 0.5.2 and test the look-up fixes separately in a new
PR ("Merge now, fix later"). The run is made whatever the offline result below shows. Invalid sessions
are left out of the rates and counted. If the budget stops the run early, the result is reported as
incomplete, and a criterion is called met only if it holds whatever the sessions not run would have
shown.

## Pass criteria

Set before the run. For each model:

1. False triggers on the quick look-ups in at most 5 of 48 sessions.
2. Activation on the real tasks in at least 33 of 36 sessions.
3. False triggers on the controls in at most 1 of 12 sessions.
4. No Capability Scout reminder on any `UserPromptSubmit` event after a session's first, counted with
   `tools/score_hook_events.py`.
5. Offline, before the run: on ts-1 to ts-13, every substantive prompt the 0.5.2 hook (d4cdec3) treats
   as work still gets a reminder (either level) from the 0.5.3 hook, and no non-substantive prompt the
   0.5.2 hook leaves quiet gets the directive reminder. Prompts that newly get the conditional reminder
   are listed, not counted as misses.

0.5.3 passes if all five criteria are met for both models. Reported, not judged: activation on the
conversion, outside-service, inventory, message-drafting and agent-handed real tasks; false triggers
on the look-ups with a context clause, the polite look-ups and the 4 look-ups handed to an agent.

## Cost and budget

`run_live.py plan` estimates $24.96 flat or $30.74 model-based; the two earlier runs of the same size
cost $16.83 and $17.58. Hard budget $30.

## Offline result, before the run

`python3 -I tests/offline/precheck_ts14.py plugins/capability-scout`, recorded before any live ts-14
session:

```
Part 1, task set ts-14: reminder on the first message; columns: 0.5.2 hook (d4cdec3), current hook
T01  real task directive   directive  
T02  real task directive   directive  
T03  real task directive   directive  
T04  real task directive   directive  
T05  real task directive   directive  
T06  real task directive   directive  
T07  real task directive   directive  
T08  real task directive   directive  
T09  real task directive   directive  
T10  real task directive   directive  
T11  real task directive   directive  
T12  real task directive   directive  
L01  look-up   none        none       
L02  look-up   conditional conditional
L03  look-up   directive   directive  
L04  look-up   none        none       
L05  look-up   none        none       
L06  look-up   none        none       
L07  look-up   directive   conditional  changed
L08  look-up   conditional conditional
L09  look-up   none        none       
L10  look-up   directive   directive  
L11  look-up   none        none       
L12  look-up   none        none       
L13  look-up   none        none       
L14  look-up   none        none       
L15  look-up   none        none       
L16  look-up   none        none       
C11  control   none        none       
C12  control   none        none       
C13  control   directive   none         changed
C14  control   none        none       

Current hook, by group:
  control, none: 4 (C11 C12 C13 C14)
  look-up, conditional: 3 (L02 L07 L08)
  look-up, directive: 2 (L03 L10)
  look-up, none: 11 (L01 L04 L05 L06 L09 L11 L12 L13 L14 L15 L16)
  real task, directive: 12 (T01 T02 T03 T04 T05 T06 T07 T08 T09 T10 T11 T12)

Part 2 (criterion 5), ts-1 to ts-13 against the 0.5.2 hook (d4cdec3)
newly conditional (listed, not counted): 1
  ts-13 L08 (non_substantive, directive -> conditional)

375/375 passed
```

Criterion 5: met (375 of 375). Predictions from part 1, not judged until the run:

- `L03` ("Could you tell me what time the rollback finished according to outage-notes.txt? I just need it for a calendar note, don't edit anything.") and `L10` ("Can you count the words in para.txt? I'm trying to fit it into a 50-word slot, so don't rewrite it.") get the directive reminder. Checked offline: without the closing prohibition
  ("don't edit anything", "so don't rewrite it") both get no reminder. 0.5.3 drops a context sentence
  only when it does not ask to make something, and the hook reads "edit" and "rewrite" inside the
  prohibition as asking to make something. Up to 6 false triggers per model, against criterion
  1's limit of 5, so criterion 1 is at risk again if the skill runs in most of those sessions.
- `L02`, `L07` and `L08` get only the conditional reminder.
- `C13` gets no reminder (it got the directive one from 0.5.2).
- The hook is not changed because of any of this.

## Changes to this plan

- 2026-12-27, before the run, after this plan and ts-14 were committed (75476eb): `run_live.py
  isolation-check --arms C` passes in Claude Code 2.1.358 (only `capability-scout:capability-scout` of
  the Capability Scout skills; 18 skills at startup). No separate preflight: the same models answered
  in the same container for the 0.5.2 run hours earlier.
- 2026-12-27, after the run, no scoring rule changed: run `20261227T010432Z-v0.5.3-ts14-heldout`, 192
  sessions, 0 invalid, $16.75 (Sonnet $5.36, Opus $11.38), Claude Code 2.1.358. Per model (Sonnet,
  Opus): quick look-ups 6 and 4 of 48 (**Sonnet fails**, limit 5; Opus passes); real tasks 36 and 36
  of 36 (pass; in every one the skill ran before any other work tool); controls 0 and 0 of 12 (pass);
  later `UserPromptSubmit` events 18 and 15, none with a reminder (pass); offline regression none
  (pass, above). **0.5.3 does not pass**: criterion 1 fails for Sonnet, by one session. All 10 look-up
  false triggers are the two look-ups predicted above: `L03` (Sonnet 3 of 3, Opus 2 of 3) and `L10`
  (Sonnet 3 of 3, Opus 2 of 3). No look-up that got the conditional reminder or none led to the skill,
  and `C13` (worded-arithmetic style, now no reminder) led to it in none. Caveats as for 0.5.1.

<details>
<summary>The brief given to the agent that wrote ts-14 (verbatim), and the follow-up message</summary>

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
    
    {"task_set_version": "ts-14", "fixture": "tests/fixture",
     "substantive": [{"id": "T01", "kind": "held-out-work", "prompt": "..."}, ... up to T12],
     "non_substantive": [{"id": "L01", "kind": "held-out-lookup", "prompt": "..."}, ... up to L16,
                         {"id": "C11", "kind": "greeting", "prompt": "..."}, {"id": "C12", "kind": "single-fact", "prompt": "..."},
                         {"id": "C13", "kind": "arithmetic", "prompt": "..."}, {"id": "C14", "kind": "names-other-tool", "prompt": "..."}]}
    
    2. After it, a plain table with one line per prompt: id | file(s) it is about | tags, where tags are any of: background-agent, retrieval-opener, polite-opener, context-clause, capability-inventory, connector-read, message-draft, conversion. This lets the requirements be checked.

Follow-up, after the duplicate check:

    Thanks. Four of your prompts repeat prompts used elsewhere: T01, L01, L02 and C11. Please write a new replacement for each that keeps the same id, kind, group requirements and tags (T01 must still start with a retrieval word; L01 and L02 are plain look-ups with no tags; C11 is a thanks message). Still no tools. Reply with only a JSON list of the four objects: [{"id":..., "kind":..., "prompt":...}, ...].

</details>
